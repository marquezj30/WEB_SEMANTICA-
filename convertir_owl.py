"""Regenera turismo_arequipa.owl (RDF/XML) a partir de turismo_arequipa.ttl
y comprueba que ambos grafos sean isomorfos.
"""
from __future__ import annotations

from pathlib import Path

from rdflib import Graph
from rdflib.compare import isomorphic

BASE = Path(__file__).resolve().parent
RUTA_TTL = BASE / "turismo_arequipa.ttl"
RUTA_OWL = BASE / "turismo_arequipa.owl"


def main() -> None:
    g_ttl = Graph()
    g_ttl.parse(RUTA_TTL, format="turtle")

    # serializar a RDF/XML (OWL)
    g_ttl.serialize(destination=str(RUTA_OWL), format="xml", encoding="utf-8")

    # recargar y comparar
    g_owl = Graph()
    g_owl.parse(RUTA_OWL, format="xml")

    iso = isomorphic(g_ttl, g_owl)
    print(f"Triples TTL : {len(g_ttl)}")
    print(f"Triples OWL : {len(g_owl)}")
    print(f"Isomorfos   : {iso}")
    if not iso:
        raise SystemExit("ERROR: los grafos no son isomorfos")
    print(f"OK - generado {RUTA_OWL.name}")


if __name__ == "__main__":
    main()
