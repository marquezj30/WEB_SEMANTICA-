"""Aplicación web (Streamlit) para el proyecto de Web Semántica.

Demuestra:
- visualización de información del dominio (grafo RDF local)
- ejecución de consultas SPARQL sobre el grafo
- consumo de información externa desde Wikidata (endpoint SPARQL)
- integración de datos propios + datos externos
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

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

st.set_page_config(page_title="Turismo cultural de Arequipa", page_icon="🏛️", layout="wide")


@st.cache_resource(show_spinner=False)
def get_grafo():
    return cargar_grafo(incluir_correspondencias=True)


def mostrar_resultado(resultado):
    tipo = str(getattr(resultado, "type", ""))
    if tipo == "CONSTRUCT" or (hasattr(resultado, "graph") and tipo not in ("SELECT", "ASK")):
        ttl = resultado_construct_a_turtle(resultado)
        st.caption("Resultado CONSTRUCT (grafo RDF generado, en Turtle)")
        st.code(ttl, language="turtle")
        return
    cols, filas = resultado_a_filas(resultado)
    if tipo == "ASK":
        st.caption("Resultado ASK (booleano)")
    else:
        st.caption(f"Resultado SELECT ({len(filas)} fila(s))")
    if filas:
        st.dataframe(pd.DataFrame(filas, columns=cols), use_container_width=True, hide_index=True)
    else:
        st.info("La consulta no devolvió filas.")


g = get_grafo()
resumen = resumen_grafo(g)

st.title("Turismo cultural de Arequipa")
st.write(
    "Aplicación de Web Semántica y Ontologías. Representa sitios culturales de Arequipa "
    "en RDF/OWL, los consulta con SPARQL y los integra con datos externos de Wikidata."
)

# --- barra lateral: resumen ---
st.sidebar.header("Resumen del grafo")
st.sidebar.metric("Triples", resumen["triples"])
st.sidebar.metric("Clases (tc:)", resumen["clases_tc"])
st.sidebar.metric("Prop. objeto", resumen["propiedades_objeto"])
st.sidebar.metric("Prop. dato", resumen["propiedades_dato"])
st.sidebar.metric("Individuos", resumen["individuos"])
st.sidebar.markdown("---")
st.sidebar.caption(
    "Fuente externa: Wikidata (endpoint SPARQL). "
    "Si no hay conexión se usa la copia local en `datos_externos/`."
)

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Sitios (datos locales)",
        "Consultas SPARQL",
        "Wikidata (fuente externa)",
        "Integración local + externa",
    ]
)

# ---------- TAB 1: datos locales ----------
with tab1:
    st.subheader("Sitios culturales del grafo local")
    st.write(
        "Datos cargados desde `turismo_arequipa.ttl` + `correspondencias.ttl`. "
        "La información (tipo, ciudad, periodos, año de referencia, gestor) proviene del grafo RDF propio."
    )
    sitios = obtener_sitios_locales(g)
    if sitios:
        df = pd.DataFrame(sitios)
        # ordenar/renombrar columnas para mostrar
        cols_show = ["sitio", "tipo", "ciudad", "periodos", "anio", "gestor", "qid"]
        cols_show = [c for c in cols_show if c in df.columns]
        df = df[cols_show].rename(
            columns={
                "sitio": "Sitio",
                "tipo": "Tipo(s)",
                "ciudad": "Ciudad",
                "periodos": "Periodo(s) (local)",
                "anio": "Año ref. (local)",
                "gestor": "Gestor (local)",
                "qid": "Wikidata QID (sameAs)",
            }
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.warning("No se encontraron sitios en el grafo.")

    st.markdown("#### Detalle por sitio")
    nombres = [s.get("sitio", "") for s in sitios]
    if nombres:
        sel = st.selectbox("Selecciona un sitio", nombres)
        s = next((x for x in sitios if x.get("sitio") == sel), None)
        if s:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Datos locales (RDF propio)**")
                st.write(f"- Tipo: {s.get('tipo','')}")
                st.write(f"- Ciudad: {s.get('ciudad','')}")
                st.write(f"- Periodo(s): {s.get('periodos','')}")
                st.write(f"- Año de referencia: {s.get('anio','')}")
                st.write(f"- Gestor: {s.get('gestor','')}")
            with c2:
                st.markdown("**Enlace externo (owl:sameAs)**")
                qid = s.get("qid", "")
                if qid:
                    st.write(f"- Wikidata: [{qid}](http://www.wikidata.org/entity/{qid})")
                else:
                    st.write("- Sin enlace Wikidata")

# ---------- TAB 2: consultas SPARQL ----------
with tab2:
    st.subheader("Consultas SPARQL sobre el grafo local")
    st.write(
        "Las consultas se ejecutan con RDFLib sobre el grafo cargado. "
        "Puedes ejecutar las consultas preparadas o escribir una propia."
    )
    consultas = listar_consultas()
    nombres_q = [p.name for p in consultas]
    opcion = st.selectbox("Consulta preparada", ["(elige una consulta)"] + nombres_q)

    consulta_texto = ""
    if opcion != "(elige una consulta)":
        ruta = next(p for p in consultas if p.name == opcion)
        consulta_texto = leer_consulta(ruta)
    else:
        # mostrar una por defecto
        if consultas:
            consulta_texto = leer_consulta(consultas[0])

    consulta_edit = st.text_area("Código SPARQL (editable)", consulta_texto, height=260)
    col_a, col_b = st.columns([1, 5])
    with col_a:
        ejecutar = st.button("Ejecutar consulta", type="primary")
    with col_b:
        st.caption("Sugerencia: prueba 06 (enlaces sameAs) y 05 (CONSTRUCT schema.org).")

    if ejecutar:
        if not consulta_edit.strip():
            st.warning("Escribe una consulta SPARQL.")
        else:
            try:
                resultado = ejecutar_consulta(g, consulta_edit)
                mostrar_resultado(resultado)
            except Exception as e:
                st.error(f"Error al ejecutar la consulta: {e}")

# ---------- TAB 3: Wikidata ----------
with tab3:
    st.subheader("Fuente externa: Wikidata (endpoint SPARQL)")
    st.write(
        "Se consulta el endpoint SPARQL de Wikidata (`https://query.wikidata.org/sparql`) "
        "usando los identificadores enlazados por `owl:sameAs` (consulta 06). "
        "No requiere clave de acceso. Si no hay conexión, se usa la copia local guardada."
    )

    if st.button("Consultar Wikidata / cargar datos externos", type="primary"):
        with st.spinner("Consultando Wikidata..."):
            try:
                integrados, origen = integrar_local_wikidata(g)
                st.session_state["integrados"] = integrados
                st.session_state["origen_externo"] = origen
            except Exception as e:
                st.error(f"No se pudo obtener información externa: {e}")

    integrados = st.session_state.get("integrados")
    origen = st.session_state.get("origen_externo")

    if integrados is not None:
        if origen == "wikidata":
            st.success("Datos obtenidos en vivo desde Wikidata (endpoint SPARQL).")
        elif origen == "cache":
            st.warning("Sin conexión o error de red: mostrando la copia local guardada en `datos_externos/wikidata_respuesta.json`.")
        else:
            st.error("No se pudo obtener datos externos ni hay caché disponible.")

        # tabla solo con campos externos
        cols_ext = [
            "sitio", "qid", "wikidata_nombre", "descripcion_wikidata",
            "coordenadas_wikidata", "inicio_wikidata", "proteccion_wikidata",
            "estilo_wikidata", "articulo_wikipedia",
        ]
        df_ext = pd.DataFrame(integrados)
        cols_ext = [c for c in cols_ext if c in df_ext.columns]
        df_ext = df_ext[cols_ext].rename(
            columns={
                "sitio": "Sitio (local)",
                "qid": "QID",
                "wikidata_nombre": "Nombre (Wikidata)",
                "descripcion_wikidata": "Descripción",
                "coordenadas_wikidata": "Coordenadas (P625)",
                "inicio_wikidata": "Inicio (P571)",
                "proteccion_wikidata": "Protección (P1435)",
                "estilo_wikidata": "Estilo (P149)",
                "articulo_wikipedia": "Wikipedia ES",
            }
        )
        st.dataframe(df_ext, use_container_width=True, hide_index=True)
    else:
        st.info("Pulsa el botón para consultar Wikidata y ver los datos externos.")

# ---------- TAB 4: integración ----------
with tab4:
    st.subheader("Integración: datos propios + datos externos")
    st.write(
        "Esta vista combina, por cada sitio, la información del grafo local (periodo, año de referencia, gestor, tipo) "
        "con la información obtenida desde Wikidata (descripción, coordenadas, protección, estilo, artículo). "
        "El enlace entre ambos es `owl:sameAs`."
    )

    if "integrados" not in st.session_state:
        with st.spinner("Consultando Wikidata..."):
            try:
                integrados, origen = integrar_local_wikidata(g)
                st.session_state["integrados"] = integrados
                st.session_state["origen_externo"] = origen
            except Exception as e:
                st.error(f"No se pudo obtener información externa: {e}")
                integrados, origen = [], "sin_conexion"

    integrados = st.session_state.get("integrados", [])
    origen = st.session_state.get("origen_externo", "sin_conexion")

    if origen == "wikidata":
        st.success("Fuente externa: Wikidata (en vivo).")
    elif origen == "cache":
        st.warning("Fuente externa: copia local guardada (sin conexión).")
    else:
        st.error("Fuente externa no disponible.")

    for item in integrados:
        with st.expander(f"{item['sitio']}  ({item.get('qid','')})", expanded=False):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Datos locales (grafo RDF propio)**")
                st.write(f"- Tipo: {item.get('tipo_local','')}")
                st.write(f"- Ciudad: {item.get('ciudad','')}")
                st.write(f"- Periodo(s): {item.get('periodos_local','')}")
                st.write(f"- Año de referencia: {item.get('anio_local','')}")
                st.write(f"- Gestor: {item.get('gestor_local','')}")
            with c2:
                st.markdown("**Datos externos (Wikidata)**")
                st.write(f"- Nombre: {item.get('wikidata_nombre','')}")
                st.write(f"- Descripción: {item.get('descripcion_wikidata','')}")
                st.write(f"- Coordenadas: {item.get('coordenadas_wikidata','')}")
                st.write(f"- Fecha de inicio: {item.get('inicio_wikidata','')}")
                st.write(f"- Protección patrimonial: {item.get('proteccion_wikidata','')}")
                st.write(f"- Estilo: {item.get('estilo_wikidata','')}")
                art = item.get("articulo_wikipedia", "")
                if art and art != "Sin dato":
                    st.write(f"- Wikipedia ES: {art}")
                else:
                    st.write("- Wikipedia ES: (no disponible)")

    st.markdown("---")
    st.caption(
        "Nota: el periodo, año de referencia y gestor provienen del grafo local; "
        "la descripción, coordenadas, protección y estilo provienen de Wikidata. "
        "La relación se establece mediante `owl:sameAs` (ver `correspondencias.ttl` y consulta 06)."
    )
