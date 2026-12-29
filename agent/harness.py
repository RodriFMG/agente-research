# agent/harness.py
# El bucle agentico: modelo elige -> hook revisa -> herramienta ejecuta -> resultado -> repite.
# Correr desde la carpeta del proyecto:  python -m agent.harness

import json
import os

from dotenv import load_dotenv
load_dotenv()  # lee GEMINI_API_KEY del archivo .env

from google import genai
from google.genai import types

from tools.search import search_papers, get_related
from tools.verify import verify_reference

MODEL = "gemini-2.5-flash"   # si Google lo retira, cambia al modelo flash vigente en AI Studio
MAX_STEPS = 15               # guardrail: el agente no puede dar vueltas para siempre
MIN_YEAR = 2024              # regla: ultimos 3 anos
OUT = "outputs"

TASK = (
    "Tema: reconstruccion o generacion 3D de rostros o cabezas a partir de una sola imagen facial. "
    "Paper semilla: TOPOS, arXiv 2605.14594. "
    "Encuentra y guarda los papers mas relevantes de 2024 en adelante."
)

# ---------- 1. Herramientas que el modelo puede ver (solo su descripcion) ----------

TOOLS = [types.Tool(function_declarations=[
    {
        "name": "search_papers",
        "description": "Busca papers por palabras clave. Devuelve titulo, ano, arxiv_id, doi y abstract.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"query": {"type": "STRING", "description": "palabras clave en ingles"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_related",
        "description": "Papers que cita un paper (references) o que lo citan (citations).",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "arxiv_id": {"type": "STRING"},
                "direction": {"type": "STRING", "enum": ["references", "citations"]},
            },
            "required": ["arxiv_id", "direction"],
        },
    },
    {
        "name": "save_paper",
        "description": "Guarda un paper relevante. Solo funciona con papers que devolvio una busqueda.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {"type": "STRING"},
                "arxiv_id": {"type": "STRING"},
                "doi": {"type": "STRING"},
                "why": {"type": "STRING", "description": "una frase: por que es relevante"},
            },
            "required": ["title", "why"],
        },
    },
])]

# ---------- 2. Memoria de la sesion ----------

seen = {}    # papers que REALMENTE devolvieron las herramientas (clave: arxiv_id o doi)
saved = []   # papers que pasaron el hook


def remember(papers):
    """Anota todo lo que devolvio una herramienta, para que el hook sepa que es real."""
    for p in papers:
        for key in (p["arxiv_id"], p["doi"]):
            if key:
                seen[key.lower()] = p
    return papers


# ---------- 3. El hook: el modelo propone, este codigo decide si se permite ----------

def hook_save(args):
    key = (args.get("arxiv_id") or args.get("doi") or "").lower()

    # Candado 1: solo papers que salieron de una herramienta (bloquea papers inventados)
    if key not in seen:
        return "BLOQUEADO: ese paper no salio de ninguna busqueda. Solo guarda papers que te devolvieron las herramientas."

    paper = seen[key]

    # Candado 2: la regla de anos, con el ano que dio la API (no el que diga el modelo)
    if paper["year"] is None or paper["year"] < MIN_YEAR:
        return f"BLOQUEADO: es de {paper['year']}, la regla pide {MIN_YEAR} o despues."

    # Candado 3: el ID existe y es de ese paper
    check = verify_reference({"title": args["title"], "arxiv_id": args.get("arxiv_id"), "doi": args.get("doi")})
    if not check["ok"]:
        return "BLOQUEADO: " + check["reason"]

    if any(s["title"] == paper["title"] for s in saved):
        return "Ya estaba guardado."

    saved.append({**paper, "why": args.get("why", "")})
    return f"GUARDADO ({len(saved)} papers en total)."


def run_tool(name, args):
    if name == "search_papers":
        return remember(search_papers(args["query"]))
    if name == "get_related":
        return remember(get_related(args["arxiv_id"], args.get("direction", "references")))
    if name == "save_paper":
        return hook_save(args)
    return "Herramienta desconocida: " + name


def summarize(result):
    if isinstance(result, list):
        return f"{len(result)} papers"
    return str(result)[:100]


# ---------- 4. El harness: el while True (con limite) ----------

def main():
    client = genai.Client()  # lee GEMINI_API_KEY del entorno
    skill = open("skills/busqueda.md", encoding="utf-8").read()
    config = types.GenerateContentConfig(system_instruction=skill, tools=TOOLS)
    contents = [types.Content(role="user", parts=[types.Part(text=TASK)])]

    os.makedirs(OUT, exist_ok=True)
    trace = open(OUT + "/trace.jsonl", "w", encoding="utf-8")   # tracing: cada paso queda registrado

    for step in range(1, MAX_STEPS + 1):
        resp = client.models.generate_content(model=MODEL, contents=contents, config=config)
        calls = resp.function_calls

        if not calls:   # el modelo ya no pide herramientas: termino
            print(f"[{step}] FIN\n{resp.text}")
            break

        contents.append(resp.candidates[0].content)
        parts = []
        for fc in calls:
            args = dict(fc.args or {})
            result = run_tool(fc.name, args)
            print(f"[{step}] {fc.name}({json.dumps(args, ensure_ascii=False)[:100]}) -> {summarize(result)}")
            trace.write(json.dumps({"step": step, "tool": fc.name, "args": args, "result": result}, ensure_ascii=False) + "\n")
            parts.append(types.Part.from_function_response(name=fc.name, response={"result": result}))
        contents.append(types.Content(role="user", parts=parts))
    else:
        print(f"Limite de {MAX_STEPS} pasos alcanzado.")

    trace.close()
    with open(OUT + "/papers.json", "w", encoding="utf-8") as f:
        json.dump(saved, f, ensure_ascii=False, indent=2)
    print(f"\n{len(saved)} papers guardados en {OUT}/papers.json")


if __name__ == "__main__":
    main()
