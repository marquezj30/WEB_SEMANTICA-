"""Ejecuta todas las consultas SPARQL locales y escribe la evidencia en
resultados_consultas.md (y una copia en evidencias/).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from rdflib import Graph

from nucleo import (
    RUTA_CONSULTAS,
    cargar_grafo,
    ejecutar_consulta,
    leer_consulta,
    listar_consultas,
    resultado_a_filas,
    resultado_construct_a_turtle,
)

BASE = Path(__file__).resolve().parent
RUTA_SALIDA = BASE / "resultados_consultas.md"
RUTA_SALIDA_EVID = BASE / "evidencias" / "resultados_consultas.md"


def _md_tabla(columnas: list[str], filas: list[dict[str, str]]) -> str:
    if not columnas:
        return "_(sin columnas)_"
    header = "| " + " | ".join(columnas) + " |"
    sep = "|" + "|".join(["---"] * len(columnas)) + "|"
    lineas = [header, sep]
    for f in filas:
        lineas.append("| " + " | ".join(f.get(c, "") for c in columnas) + " |")
    return "\n".join(lineas)


def main() -> None:
    g = cargar_grafo(incluir_correspondencias=True)
    consultas = listar_consultas()
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")

    partes: list[str] = []
    partes.append("# Evidencia de ejecución de las consultas SPARQL locales\n")
    partes.append(
        f"Ejecutado el {ahora} con RDFLib. Grafo cargado: {len(g)} triples "
        f"(`turismo_arequipa.ttl` + `correspondencias.ttl`).\n"
    )

    for ruta in consultas:
        nombre = ruta.stem
        consulta = leer_consulta(ruta)
        # extraer proposito de las primeras lineas de comentario
        proposito = []
        for linea in consulta.splitlines():
            l = linea.strip()
            if l.startswith("#"):
                proposito.append(l.lstrip("#").strip())
            elif l == "":
                if proposito:
                    continue
            else:
                break
        proposito_txt = " ".join(proposito) if proposito else "(sin descripción)"

        partes.append(f"\n## {nombre}\n")
        partes.append(f"**Propósito:** {proposito_txt}\n")
        partes.append("```sparql\n" + consulta.rstrip() + "\n```\n")

        resultado = ejecutar_consulta(g, consulta)
        tipo = getattr(resultado, "type", "")

        if str(tipo) == "CONSTRUCT" or (hasattr(resultado, "graph") and resultado.graph is not None and str(tipo) != "SELECT"):
            # CONSTRUCT
            ttl = resultado_construct_a_turtle(resultado)
            partes.append("**Resultado (CONSTRUCT):**\n")
            partes.append("```turtle\n" + ttl.rstrip() + "\n```\n")
        elif str(tipo) == "ASK" or isinstance(bool(resultado) if tipo == "ASK" else False, bool) and str(tipo) == "ASK":
            val = bool(resultado)
            partes.append("**Resultado (ASK):**\n")
            partes.append(_md_tabla(["resultado"], [{"resultado": str(val)}]) + "\n")
        else:
            # SELECT
            try:
                cols, filas = resultado_a_filas(resultado)
            except Exception:
                # puede ser ASK representado distinto
                if str(tipo) == "ASK":
                    cols, filas = ["resultado"], [{"resultado": str(bool(resultado))}]
                else:
                    raise
            # detectar ASK por tipo
            if str(tipo) == "ASK":
                partes.append("**Resultado (ASK):**\n")
            else:
                partes.append("**Resultado (SELECT):**\n")
            partes.append(_md_tabla(cols, filas) + "\n")

    contenido = "\n".join(partes).rstrip() + "\n"
    RUTA_SALIDA.write_text(contenido, encoding="utf-8")
    RUTA_SALIDA_EVID.parent.mkdir(parents=True, exist_ok=True)
    RUTA_SALIDA_EVID.write_text(contenido, encoding="utf-8")
    print(f"OK - {len(consultas)} consultas ejecutadas. Evidencia en:")
    print(f"  - {RUTA_SALIDA}")
    print(f"  - {RUTA_SALIDA_EVID}")


if __name__ == "__main__":
    main()
