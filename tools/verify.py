# tools/verify.py
# Guardia de referencias: codigo puro, el modelo no puede saltarselo.
# Regla: si alguno de los IDs que da no existe, o existe pero es de otro paper, se rechaza.

import re
import requests
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher

ATOM = "{http://www.w3.org/2005/Atom}"


def get_arxiv_title(arxiv_id):
    """Devuelve el titulo real del paper en arXiv, o None si no existe."""
    url = "http://export.arxiv.org/api/query"
    r = requests.get(url, params={"id_list": arxiv_id}, timeout=15)
    if r.status_code != 200:
        return None

    root = ET.fromstring(r.text)
    entry = root.find(ATOM + "entry")
    if entry is None:
        return None

    title = entry.find(ATOM + "title").text or ""
    title = " ".join(title.split())  # arXiv mete saltos de linea en los titulos
    if title == "" or title == "Error":
        return None
    return title


def get_doi_title(doi):
    """Devuelve el titulo real del paper en Crossref, o None si el DOI no existe."""
    url = "https://api.crossref.org/works/" + doi
    r = requests.get(url, timeout=15)
    if r.status_code != 200:
        return None

    titles = r.json()["message"].get("title", [])
    if len(titles) == 0:
        return None
    return titles[0]


def normalize(title):
    """minusculas, sin puntuacion, sin espacios dobles"""
    title = title.lower()
    title = re.sub(r"[^a-z0-9 ]", " ", title)
    return " ".join(title.split())


def titles_match(claimed, real, threshold=0.9):
    """True si los dos titulos son el mismo paper (se parecen al menos un 90%)."""
    similarity = SequenceMatcher(None, normalize(claimed), normalize(real)).ratio()
    return similarity >= threshold


def verify_reference(ref):
    """
    ref = {"title": "...", "arxiv_id": "2605.14594" o None, "doi": "10.xxxx/..." o None}
    Devuelve {"ok": True/False, "reason": "..."}
    """
    ids = []
    if ref.get("arxiv_id"):
        ids.append(("arxiv", ref["arxiv_id"]))
    if ref.get("doi"):
        ids.append(("doi", ref["doi"]))

    if len(ids) == 0:
        return {"ok": False, "reason": "no tiene DOI ni arXiv ID"}

    for kind, value in ids:
        if kind == "arxiv":
            real_title = get_arxiv_title(value)
        else:
            real_title = get_doi_title(value)

        if real_title is None:
            return {"ok": False, "reason": kind + " " + value + " no existe"}

        if not titles_match(ref["title"], real_title):
            return {"ok": False, "reason": kind + " " + value + " existe, pero es de otro paper: " + real_title}

    return {"ok": True, "reason": "verificado"}
