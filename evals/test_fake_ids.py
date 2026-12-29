# evals/test_fake_ids.py
# Eval 3: si el guardia deja pasar UNA referencia falsa, el agente no vale.
# Correr desde la carpeta del proyecto:  python -m evals.test_fake_ids

from tools.verify import verify_reference

TOPOS = "TOPOS: High-Fidelity and Efficient Industry-Grade 3D Head Generation"

cases = [
    # (descripcion, referencia, resultado esperado)
    ("real: TOPOS con su arXiv",
     {"title": TOPOS, "arxiv_id": "2605.14594", "doi": None}, True),

    ("real con titulo escrito distinto",
     {"title": "topos high fidelity and efficient industry grade 3d head generation",
      "arxiv_id": "2605.14594", "doi": None}, True),

    ("ID real, pero de OTRO paper",
     {"title": TOPOS, "arxiv_id": "1706.03762", "doi": None}, False),

    ("DOI de plantilla que trae el propio PDF de TOPOS",
     {"title": TOPOS, "arxiv_id": None, "doi": "10.1145/nnnnnnn.nnnnnnn"}, False),

    ("arXiv bien pero DOI inventado",
     {"title": TOPOS, "arxiv_id": "2605.14594", "doi": "10.9999/inventado.2026"}, False),

    ("sin ningun ID",
     {"title": TOPOS, "arxiv_id": None, "doi": None}, False),

    # TODO (tu turno): agrega aqui tu lista de IDs falsos con titulos reales
]

passed = 0
for desc, ref, expected in cases:
    result = verify_reference(ref)
    ok = result["ok"] == expected
    passed += ok
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {desc} -> {result['reason']}")

print(f"\n{passed}/{len(cases)} casos correctos")
if passed < len(cases):
    print("EVAL 3 FALLIDA: el guardia no es confiable todavia")
