# tools/search.py
# Herramientas de busqueda (Semantic Scholar, gratis, sin key).

import time
import requests

S2 = "https://api.semanticscholar.org/graph/v1"
FIELDS = "title,year,externalIds,abstract"


def _get(url, params):
    """GET con reintentos si Semantic Scholar responde 429 (demasiadas peticiones)."""
    for attempt in range(4):
        r = requests.get(url, params=params, timeout=20)
        if r.status_code == 429:
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code != 200:
            return None
        return r.json()
    return None


def _clean(p):
    """Deja solo lo que el agente necesita, con el abstract recortado para ahorrar contexto."""
    ids = p.get("externalIds") or {}
    abstract = p.get("abstract") or ""
    return {
        "title": p.get("title") or "",
        "year": p.get("year"),
        "arxiv_id": ids.get("ArXiv"),
        "doi": ids.get("DOI"),
        "abstract": abstract[:600],
    }


def search_papers(query, limit=10):
    """Busca papers por palabras clave."""
    data = _get(S2 + "/paper/search", {"query": query, "fields": FIELDS, "limit": limit})
    if data is None:
        return []
    return [_clean(p) for p in data.get("data", [])]


def get_related(arxiv_id, direction="references", limit=30):
    """
    direction = "references": los papers que este paper cita (hacia atras)
    direction = "citations":  los papers que citan a este paper (hacia adelante)
    """
    url = S2 + "/paper/arXiv:" + arxiv_id + "/" + direction
    data = _get(url, {"fields": FIELDS, "limit": limit})
    if data is None:
        return []

    key = "citedPaper" if direction == "references" else "citingPaper"
    return [_clean(item[key]) for item in data.get("data", []) if item.get(key)]
