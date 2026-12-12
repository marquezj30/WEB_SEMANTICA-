"""Interfaz de consola interactiva para explorar el proyecto.

Permite:
- ver el resumen del grafo y los sitios culturales (datos locales)
- ejecutar las consultas SPARQL locales
- consultar Wikidata (fuente externa) y ver la integracion local+externa
"""
from __future__ import annotations

from nucleo import (
    cargar_grafo,
    integrar_local_wikidata,
    listar_consultas,
    leer_consulta,
    ejecutar_consulta,
    obtener_sitios_locales,
    resumen_grafo,
    resultado_a_filas,
    resultado_construct_a_turtle,
)


def mostrar_tabla(columnas: list[str], filas: list[dict[str, str]]) -> None:
    if not filas:
        print("(sin resultados)")
        return
    anchos = {c: len(c) for c in columnas}
    for f in filas:
        for c in columnas:
            anchos[c] = max(anchos[c], len(str(f.get(c, ""))))
    # limitar anchos para consola
    for c in columnas:
        anchos[c] = min(anchos[c], 60)
    cab = " | ".join(c.ljust(anchos[c])[: anchos[c]] for c in columnas)
    sep = "-+-".join("-" * anchos[c] for c in columnas)
    print(cab)
    print(sep)
    for f in filas:
        print(" | ".join(str(f.get(c, "")).ljust(anchos[c])[: anchos[c]] for c in columnas))


def opcion_resumen(g):
    r = resumen_grafo(g)
    print("\n=== Resumen del grafo RDF ===")
    print(f"Triples totales        : {r['triples']}")
    print(f"Clases (tc:)           : {r['clases_tc']}")
    print(f"Propiedades de objeto  : {r['propiedades_objeto']}")
    print(f"Propiedades de dato    : {r['propiedades_dato']}")
    print(f"Individuos nombrados   : {r['individuos']}")


def opcion_sitios(g):
    sitios = obtener_sitios_locales(g)
    print("\n=== Sitios culturales (datos locales del grafo) ===")
    cols = ["sitio", "tipo", "ciudad", "periodos_local" if False else "periodos", "anio", "gestor", "qid"]
    # normalizar nombre de columna
    filas = []
    for s in sitios:
        filas.append({
            "sitio": s.get("sitio", ""),
            "tipo": s.get("tipo", ""),
            "ciudad": s.get("ciudad", ""),
            "periodos": s.get("periodos", ""),
            "anio": s.get("anio", ""),
            "gestor": s.get("gestor", ""),
            "qid": s.get("qid", ""),
        })
    mostrar_tabla(["sitio", "tipo", "ciudad", "periodos", "anio", "gestor", "qid"], filas)


def opcion_consultas(g):
    consultas = listar_consultas()
    if not consultas:
        print("No se encontraron consultas en /consultas.")
        return
    while True:
        print("\n=== Consultas SPARQL locales ===")
        for i, ruta in enumerate(consultas, 1):
            print(f"  {i}. {ruta.name}")
        print("  0. Volver")
        op = input("Elige una consulta: ").strip()
        if op == "0":
            return
        if not op.isdigit() or not (1 <= int(op) <= len(consultas)):
            print("Opción no válida.")
            continue
        ruta = consultas[int(op) - 1]
        consulta = leer_consulta(ruta)
        print(f"\n--- {ruta.name} ---")
        print(consulta)
        try:
            resultado = ejecutar_consulta(g, consulta)
            tipo = str(getattr(resultado, "type", ""))
            if tipo == "CONSTRUCT" or (hasattr(resultado, "graph") and tipo != "SELECT" and tipo != "ASK"):
                print("\nResultado (CONSTRUCT, Turtle):")
                print(resultado_construct_a_turtle(resultado))
            else:
                cols, filas = resultado_a_filas(resultado)
                etiqueta = "ASK" if tipo == "ASK" else "SELECT"
                print(f"\nResultado ({etiqueta}):")
                mostrar_tabla(cols, filas)
        except Exception as e:
            print(f"Error al ejecutar la consulta: {e}")


def opcion_wikidata(g):
    print("\n=== Integración con Wikidata (fuente externa) ===")
    print("Consultando endpoint SPARQL de Wikidata (o usando caché local si no hay conexión)...")
    try:
        integrados, origen = integrar_local_wikidata(g)
    except Exception as e:
        print(f"No se pudo obtener información externa: {e}")
        return

    if origen == "wikidata":
        print("Origen de datos externos: Wikidata (respuesta en vivo).")
    elif origen == "cache":
        print("Origen de datos externos: copia local guardada (sin conexión / fallback).")
    else:
        print("Origen de datos externos: no disponible.")

    print("\n-- Vista integrada (local + Wikidata) --")
    for item in integrados:
        print(f"\n* {item['sitio']}  [{item['qid']}]")
        print(f"  - (local) tipo      : {item['tipo_local']}")
        print(f"  - (local) ciudad    : {item['ciudad']}")
        print(f"  - (local) periodos  : {item['periodos_local']}")
        print(f"  - (local) año ref.  : {item['anio_local']}")
        print(f"  - (local) gestor    : {item['gestor_local']}")
        print(f"  - (wikidata) nombre : {item['wikidata_nombre']}")
        print(f"  - (wikidata) descr. : {item['descripcion_wikidata']}")
        print(f"  - (wikidata) coord. : {item['coordenadas_wikidata']}")
        print(f"  - (wikidata) inicio : {item['inicio_wikidata']}")
        print(f"  - (wikidata) protec.: {item['proteccion_wikidata']}")
        print(f"  - (wikidata) estilo : {item['estilo_wikidata']}")
        print(f"  - (wikidata) wiki ES: {item['articulo_wikipedia']}")


def main():
    g = cargar_grafo(incluir_correspondencias=True)
    print("==============================================")
    print("  Turismo cultural de Arequipa - Web Semántica")
    print("==============================================")
    print(f"Grafo cargado: {len(g)} triples.")
    while True:
        print("\nMenú:")
        print("  1. Ver resumen del grafo")
        print("  2. Ver sitios culturales (datos locales)")
        print("  3. Ejecutar consultas SPARQL locales")
        print("  4. Ver integración con Wikidata (fuente externa)")
        print("  0. Salir")
        op = input("Opción: ").strip()
        if op == "1":
            opcion_resumen(g)
        elif op == "2":
            opcion_sitios(g)
        elif op == "3":
            opcion_consultas(g)
        elif op == "4":
            opcion_wikidata(g)
        elif op == "0":
            print("Hasta luego.")
            break
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()
