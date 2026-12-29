# Agente de research: revision critica de literatura

Tema de prueba: image facial -> modelo 3D facial. Paper semilla: TOPOS (arXiv 2605.14594).

## Estructura

```
agente-research/
  tools/       herramientas que el agente puede usar (verify, search, ...)
  agent/       el harness (el while True) y luego el coordinador
  skills/      instrucciones de como razonar (extraccion de 8 campos, ...)
  evals/       las 4 evals y sus datos
  outputs/     el LaTeX final
  .env         GEMINI_API_KEY (nunca se sube a git)
```

## Estado

- [x] Guardia de referencias (tools/verify.py)
- [x] Eval 3 (evals/test_fake_ids.py), falta tu lista de IDs falsos
- [x] Herramienta de busqueda (tools/search.py, Semantic Scholar)
- [ ] Filtro con las reglas
- [x] Harness con Gemini + hook de 3 candados (agent/harness.py)
- [x] Skill de busqueda (skills/busqueda.md)
- [ ] Skill de extraccion (8 campos)
- [ ] Evals 1, 2 y 4
- [ ] Escritor LaTeX (redaccion-tesis-utec + humanizer)

## Setup

```
pip install requests google-genai
python -m evals.test_fake_ids
python -m agent.harness
```
