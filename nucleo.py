"""Nucleo del proyecto: carga del grafo RDF, consultas SPARQL locales,
consumo del endpoint SPARQL de Wikidata e integracion de resultados.

No depende de ninguna interfaz grafica: lo usan app.py y app_consola.py.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests
from rdflib import Graph

BASE = Path(__file__).resolve().parent
RUTA_TTL = BASE / "turismo_arequipa.ttl"
RUTA_CORRESP = BASE / "correspondencias.ttl"
RUTA_CONSULTAS = BASE / "consultas"
RUTA_CONSULTA_EXTERNA = BASE / "consulta_externa_wikidata.rq"
RUTA_CACHE_WIKIDATA = BASE / "datos_externos" / "wikidata_respuesta.json"

WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "TurismoArequipaSemantica/1.0 (proyecto academico; contacto: local)"


def cargar_grafo(incluir_correspondencias: bool = True) -> Graph:
    """Carga el grafo RDF local (ontologia + datos) y, opcionalmente, las correspondencias."""
    g = Graph()
    g.parse(RUTA_TTL, format="turtle")
    if incluir_correspondencias and RUTA_CORRESP.exists():
        g.parse(RUTA_CORRESP, format="turtle")
    return g


def listar_consultas() -> list[Path]:
    """Devuelve las consultas .rq locales ordenadas por nombre."""
    if not RUTA_CONSULTAS.exists():
        return []
    return sorted(RUTA_CONSULTAS.glob("*.rq"))


def leer_consulta(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def ejecutar_consulta(g: Graph, consulta: str):
    """Ejecuta una consulta SPARQL y devuelve el resultado de RDFLib."""
    return g.query(consulta)


def resultado_a_filas(resultado) -> tuple[list[str], list[dict[str, str]]]:
    """Convierte un resultado SELECT/ASK a (columnas, filas como dicts de strings)."""
    # ASK
    if getattr(resultado, "type", None) == "ASK" or isinstance(result := resultado, bool):
        val = bool(resultado)
        return ["resultado"], [{"resultado": str(val)}]

    vars_ = [str(v) for v in resultado.vars] if resultado.vars else []
    filas: list[dict[str, str]] = []
    for row in resultado:
        fila = {}
        for v in vars_:
            valor = row[v] if v in row.labels else None  # type: ignore[attr-defined]
            # rdflib rows support access by variable name
            try:
                valor = row[resultado.vars[vars_.index(v)]]
            except Exception:
                valor = None
            if valor is None:
                fila[v] = "Sin dato"
            else:
                s = str(valor)
                fila[v] = s if s.strip() != "" else "Sin dato"
        filas.append(fila)
    # Fallback si vars_ vacio pero hay filas (poco comun)
    if not vars_ and filas:
        vars_ = list(filas[0].keys())
    return vars_, filas


def resultado_construct_a_turtle(resultado) -> str:
    """Serializa el grafo resultado de un CONSTRUCT a Turtle."""
    g = Graph()
    # resultado.graph es el grafo construido por RDFLib
    g_res = getattr(resultado, "graph", None)
    if g_res is None:
        return "# (sin grafo)"
    return g_res.serialize(format="turtle")


def obtener_ids_wikidata(g: Graph) -> list[dict[str, str]]:
    """Ejecuta la consulta 06 para obtener (sitio, wikidata, qid) de cada enlace."""
    ruta = RUTA_CONSULTAS / "06_sitios_con_wikidata.rq"
    if not ruta.exists():
        return []
    res = ejecutar_consulta(g, leer_consulta(ruta))
    cols, filas = resultado_a_filas(res)
    for f in filas:
        uri = f.get("wikidata", "")
        f["qid"] = uri.rsplit("/", 1)[-1] if uri else ""
    return filas


def construir_consulta_wikidata(qids: list[str]) -> str:
    """Inserta los QIDs en la plantilla de consulta externa."""
    plantilla = leer_consulta(RUTA_CONSULTA_EXTERNA)
    valores = " ".join(f"wd:{q}" for q in qids if q)
    # reemplaza la linea VALUES ... { ... }
    import re

    patron = r"VALUES\s+\?item\s*\{[^}]*\}"
    reemplazo = f"VALUES ?item {{ {valores} }}"
    if re.search(patron, plantilla):
        return re.sub(patron, reemplazo, plantilla)
    return plantilla


def consultar_wikidata(qids: list[str], timeout: int = 20) -> tuple[dict[str, Any], str]:
    """Consulta el endpoint SPARQL de Wikidata.

    Devuelve (respuesta_json, origen) donde origen es 'wikidata' o 'cache'.
    Si falla la red, usa la copia guardada en datos_externos/wikidata_respuesta.json.
    """
    consulta = construir_consulta_wikidata(qids)
    headers = {
        "Accept": "application/sparql-results+json",
        "User-Agent": USER_AGENT,
    }
    params = {"query": consulta, "format": "json"}
    try:
        resp = requests.get(WIKIDATA_ENDPOINT, params=params, headers=headers, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        guardar_cache_wikidata(data)
        return data, "wikidata"
    except Exception:
        cache = cargar_cache_wikidata()
        if cache is not None:
            return cache, "cache"
        raise


def guardar_cache_wikidata(data: dict[str, Any]) -> None:
    RUTA_CACHE_WIKIDATA.parent.mkdir(parents=True, exist_ok=True)
    RUTA_CACHE_WIKIDATA.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def cargar_cache_wikidata() -> dict[str, Any] | None:
    if not RUTA_CACHE_WIKIDATA.exists():
        return None
    try:
        return json.loads(RUTA_CACHE_WIKIDATA.read_text(encoding="utf-8"))
    except Exception:
        return None


def _valor(binding: dict[str, Any], clave: str) -> str:
    obj = binding.get(clave)
    if not obj:
        return ""
    return str(obj.get("value", ""))


def procesar_respuesta_wikidata(data: dict[str, Any]) -> dict[str, dict[str, str]]:
    """Convierte el JSON SPARQL de Wikidata en un dict indexado por QID."""
    bindings = data.get("results", {}).get("bindings", [])
    out: dict[str, dict[str, str]] = {}
    for b in bindings:
        item_uri = _valor(b, "item")
        qid = item_uri.rsplit("/", 1)[-1] if item_uri else ""
        if not qid:
            continue
        coord_raw = _valor(b, "coord")
        lat, lon = "", ""
        # formato WKT: "Point(lon lat)"
        if coord_raw.startswith("Point(") and coord_raw.endswith(")"):
            try:
                partes = coord_raw[len("Point(") : -1].strip().split()
                if len(partes) == 2:
                    lon, lat = partes[0], partes[1]
            except Exception:
                pass
        inicio = _valor(b, "inicio")
        # quedarse con el año si viene como fecha completa
        if inicio and "T" in inicio:
            inicio = inicio.split("T")[0]
        out[qid] = {
            "qid": qid,
            "item": item_uri,
            "nombre": _valor(b, "itemLabel"),
            "descripcion": _valor(b, "itemDescription"),
            "coordenadas": coord_raw,
            "latitud": lat,
            "longitud": lon,
            "inicio_wikidata": inicio,
            "proteccion": _valor(b, "proteccionLabel"),
            "estilo": _valor(b, "estiloLabel"),
            "articulo_es": _valor(b, "articuloES"),
        }
    return out


def obtener_sitios_locales(g: Graph) -> list[dict[str, str]]:
    """Devuelve los sitios culturales con sus datos locales (incluye QID por sameAs)."""
    consulta = r"""
    PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    SELECT DISTINCT ?sitio ?tipo ?ciudad ?anio ?periodo ?gestor ?wikidata WHERE {
      ?s a ?tipo ;
         rdfs:label ?sitio .
      ?tipo rdfs:subClassOf* tc:SitioCultural .
      FILTER (?tipo != tc:SitioCultural)
      OPTIONAL { ?s tc:tieneUbicacion/tc:ciudad ?ciudad }
      OPTIONAL { ?s tc:anioReferencia ?anio }
      OPTIONAL { ?s tc:perteneceA/rdfs:label ?periodo }
      OPTIONAL { ?s tc:gestionadoPor/rdfs:label ?gestor }
      OPTIONAL { ?s owl:sameAs ?wikidata . FILTER(STRSTARTS(STR(?wikidata), "http://www.wikidata.org/entity/")) }
    }
    ORDER BY ?sitio
    """
    res = ejecutar_consulta(g, consulta)
    cols, filas = resultado_a_filas(res)
    # simplificar tipo a nombre local
    for f in filas:
        t = f.get("tipo", "")
        f["tipo"] = t.rsplit("#", 1)[-1] if "#" in t else t
        wd = f.get("wikidata", "")
        f["qid"] = wd.rsplit("/", 1)[-1] if wd and wd != "Sin dato" else ""

    # agrupar por sitio (puede haber varias filas por multiples tipos/periodos)
    agrupado: dict[str, dict[str, str]] = {}
    for f in filas:
        nombre = f["sitio"]
        if nombre not in agrupado:
            base = f.copy()
            base["tipos"] = {f["tipo"]} if f.get("tipo") and f["tipo"] != "Sin dato" else set()
            base["periodos_set"] = {f["periodo"]} if f.get("periodo") and f["periodo"] != "Sin dato" else set()
            agrupado[nombre] = base
        else:
            a = agrupado[nombre]
            if f.get("tipo") and f["tipo"] != "Sin dato":
                a["tipos"].add(f["tipo"])
            if f.get("periodo") and f["periodo"] != "Sin dato":
                a["periodos_set"].add(f["periodo"])
            for k in ("qid", "wikidata", "gestor", "anio", "ciudad"):
                if a.get(k, "Sin dato") in ("", "Sin dato") and f.get(k, "Sin dato") not in ("", "Sin dato"):
                    a[k] = f[k]

    salida = []
    for nombre, f in agrupado.items():
        tipos = sorted(x for x in f.get("tipos", set()) if x)
        periodos = sorted(x for x in f.get("periodos_set", set()) if x)
        f["tipo"] = ", ".join(tipos) if tipos else "Sin dato"
        f["periodos"] = ", ".join(periodos) if periodos else "Sin dato"
        f.pop("tipos", None)
        f.pop("periodos_set", None)
        f.pop("periodo", None)
        salida.append(f)
    salida.sort(key=lambda x: x.get("sitio", ""))
    return salida


def integrar_local_wikidata(g: Graph) -> tuple[list[dict[str, str]], str]:
    """Integra datos locales de sitios con la informacion de Wikidata.

    Devuelve (lista_integrada, origen) donde origen es 'wikidata' o 'cache'.
    Cada elemento combina campos locales y campos externos.
    """
    locales = obtener_sitios_locales(g)
    qids = [s["qid"] for s in locales if s.get("qid")]
    try:
        data, origen = consultar_wikidata(qids)
    except Exception:
        data, origen = {}, "sin_conexion"
    externos = procesar_respuesta_wikidata(data) if data else {}

    integrados: list[dict[str, str]] = []
    for s in locales:
        qid = s.get("qid", "")
        ext = externos.get(qid, {})
        integrados.append(
            {
                "sitio": s.get("sitio", ""),
                "tipo_local": s.get("tipo", ""),
                "ciudad": s.get("ciudad", ""),
                "periodos_local": s.get("periodos", ""),
                "anio_local": s.get("anio", ""),
                "gestor_local": s.get("gestor", ""),
                "qid": qid,
                "wikidata_nombre": ext.get("nombre", ""),
                "descripcion_wikidata": ext.get("descripcion", ""),
                "coordenadas_wikidata": ext.get("coordenadas", ""),
                "latitud": ext.get("latitud", ""),
                "longitud": ext.get("longitud", ""),
                "inicio_wikidata": ext.get("inicio_wikidata", ""),
                "proteccion_wikidata": ext.get("proteccion", ""),
                "estilo_wikidata": ext.get("estilo", ""),
                "articulo_wikipedia": ext.get("articulo_es", ""),
            }
        )
    return integrados, origen


def resumen_grafo(g: Graph) -> dict[str, int]:
    """Conteos basicos para mostrar en la app."""
    from rdflib import RDF, RDFS, OWL

    clases = set(g.subjects(RDF.type, OWL.Class)) | set(g.subjects(RDF.type, RDFS.Class))
    # contar solo clases de nuestro namespace
    clases_tc = [c for c in clases if str(c).startswith("http://example.org/ontologia/turismoArequipa#")]
    obj_props = set(g.subjects(RDF.type, OWL.ObjectProperty))
    data_props = set(g.subjects(RDF.type, OWL.DatatypeProperty))
    individuos = set(g.subjects(RDF.type, OWL.NamedIndividual))
    return {
        "triples": len(g),
        "clases_tc": len(clases_tc),
        "propiedades_objeto": len(obj_props),
        "propiedades_dato": len(data_props),
        "individuos": len(individuos),
    }
