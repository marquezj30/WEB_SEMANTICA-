# Turismo cultural de Arequipa – Web Semántica y Ontologías

## Equipo
- Johan Marquez Zuñiga
- Diego Nova Rosas
- Renzo Murrillo Alvarez

## Qué es este proyecto
Aplicación académica (examen final de Web Semántica y Ontologías) que representa sitios culturales de Arequipa mediante una ontología OWL y datos RDF, los consulta con SPARQL y los integra con información externa obtenida desde **Wikidata** (endpoint SPARQL).

El objetivo es demostrar cómo las tecnologías de Web Semántica permiten representar conocimiento, establecer relaciones entre recursos, consultar información e integrar datos provenientes de distintas fuentes.

## Problema / necesidad que busca resolver
Un visitante o guía quiere saber, de cada sitio cultural de Arequipa:

- dónde está (ciudad/distrito),
- a qué periodo histórico pertenece,
- quién lo gestiona,
- qué actividades/eventos ocurren en él,

y además completar esa información con datos de una fuente abierta (descripción, coordenadas, fecha de inicio, protección patrimonial, estilo arquitectónico y artículo de Wikipedia en español) **sin copiarlos a mano**.

La solución no se limita a mostrar registros: modela el conocimiento en una ontología, lo consulta con SPARQL y lo enriquece con datos externos vinculados semánticamente.

## Dominio
Turismo cultural de Arequipa (sitios patrimoniales/culturales de la ciudad).

Sitios representados en el catálogo actual:
- Monasterio de Santa Catalina
- Catedral de Arequipa
- Casa del Moral
- Iglesia de la Compañía de Jesús
- Museo Santuarios Andinos

## Qué contiene el proyecto (estructura)

```text
WEB_SEMANTICA-/
├── app.py                         # Aplicación web (Streamlit)
├── app_consola.py                 # Interfaz de consola interactiva
├── nucleo.py                      # Lógica central: carga RDF, SPARQL, Wikidata e integración
├── ejecutar_consultas.py          # Ejecuta las consultas y genera la evidencia
├── convertir_owl.py               # Regenera el .owl desde el .ttl y verifica isomorfismo
├── turismo_arequipa.ttl           # Ontología + datos RDF (Turtle), fuente principal
├── turismo_arequipa.owl           # Misma ontología/datos en RDF/XML (OWL)
├── correspondencias.ttl           # Alineación con Wikidata/schema.org y enlaces owl:sameAs
├── consulta_externa_wikidata.rq   # Consulta SPARQL enviada al endpoint de Wikidata
├── requirements.txt               # Dependencias Python
├── README.md
├── resultados_consultas.md        # Evidencia de ejecución de consultas SPARQL
├── consultas/                     # Consultas SPARQL locales (.rq)
│   ├── 01_sitios_ciudad_periodo.rq
│   ├── 02_sitios_anteriores_1700.rq
│   ├── 03_sitios_por_periodo.rq
│   ├── 04_museo_gestionado_ucsm.rq
│   ├── 05_construct_schema_org.rq
│   ├── 06_sitios_con_wikidata.rq
│   └── 07_eventos_y_sede.rq
├── datos_externos/
│   └── wikidata_respuesta.json    # Respuesta real de Wikidata (caché/fallback sin conexión)
├── evidencias/
│   └── resultados_consultas.md    # Copia de la evidencia generada
└── Informe final  (1).pdf
```

## Cómo funciona la solución

### 1. Modelo semántico (ontología + RDF)
- La ontología y los datos se definen en `turismo_arequipa.ttl` (formato Turtle).
- `turismo_arequipa.owl` contiene la misma representación en RDF/XML (se regenera desde el TTL con `convertir_owl.py`, que además comprueba que ambos grafos sean isomorfos).
- `correspondencias.ttl` define la alineación/vinculación con vocabularios y recursos externos.

### 2. Consultas locales (SPARQL)
- Las consultas se almacenan en `consultas/*.rq`.
- `nucleo.py` carga el grafo con RDFLib (`turismo_arequipa.ttl` + `correspondencias.ttl`) y ejecuta las consultas SPARQL.
- `ejecutar_consultas.py` ejecuta todas las consultas y genera la evidencia en `resultados_consultas.md` y `evidencias/resultados_consultas.md`.

### 3. Integración con fuente externa (Wikidata)
- La consulta local `06_sitios_con_wikidata.rq` obtiene, desde el grafo local, los `owl:sameAs` que enlazan cada sitio con su entidad en Wikidata.
- Con esos identificadores (QIDs) `nucleo.py` construye la consulta externa (`consulta_externa_wikidata.rq`) usando una cláusula `VALUES`.
- La consulta se envía por HTTP GET al endpoint SPARQL de Wikidata: `https://query.wikidata.org/sparql` (respuesta en JSON `application/sparql-results+json`).
- La respuesta se procesa y se integra con los datos locales por sitio (enlace por `sameAs`).
- Si no hay conexión, la aplicación usa automáticamente la copia guardada en `datos_externos/wikidata_respuesta.json` e indica que son datos guardados (fallback).

### 4. Aplicación
- `app.py` (Streamlit) y `app_consola.py` (consola) consumen `nucleo.py` y permiten:
  - ver el resumen del grafo y los sitios culturales (datos locales),
  - ejecutar consultas SPARQL (las preparadas y, en la web, consultas editables),
  - consultar Wikidata y ver los datos externos,
  - ver la integración de datos propios + externos por sitio.

## Ontología (resumen)
Namespace: `http://example.org/ontologia/turismoArequipa#` (`tc:`)

### Clases (15)
`SitioCultural` (clase central), `Museo`, `Monumento`, `Iglesia`, `Monasterio`, `Casona`, `SitioArqueologico`, `Ubicacion`, `PeriodoHistorico`, `EventoCultural`, `Institucion`, `Persona`, `Obra`, `Fuente`, `RecursoExterno`.

### Propiedades de objeto
`tieneUbicacion`, `perteneceA`, `seRealizaEn`, `gestionadoPor`, `disenadoPor`, `exhibidaEn`, `creadaPor`, `obtenidoDe`, `describeA`.

### Propiedades de dato
`ciudad`, `distrito`, `fechaInicio`, `fechaFin`, `anioReferencia`, `identificadorExterno`, `urlEndpoint`.

### Individuos (ejemplos)
- 5 sitios: `SantaCatalina`, `CatedralArequipa`, `CasaDelMoral`, `IglesiaCompania`, `MuseoSantuariosAndinos`.
- 2 periodos: colonial y republicano.
- Instituciones/persona: UCSM, Arquidiócesis de Arequipa, Lucas Poblete.
- 1 evento simulado (`VisitaDePrueba`) para modelar la agenda.
- Fuente `Wikidata` y 5 recursos externos (entidades Q de Wikidata) enlazados a los sitios locales.

> Nota: `SitioArqueologico`, `Obra`, `exhibidaEn` y `creadaPor` están modelados para ampliar el catálogo, pero no tienen individuos todavía.

## Alineación de esquemas y vinculación de datos
Definidas en `correspondencias.ttl` (con justificación semántica):

- `owl:equivalentClass`: `tc:Monasterio` ≡ `wd:Q44613`; `tc:Museo` ≡ `wd:Q33506` y `schema:Museum`.
- `owl:equivalentProperty`: `tc:fechaInicio` ≡ `schema:startDate`; `tc:fechaFin` ≡ `schema:endDate`.
- `owl:sameAs` (vinculación de recursos): cada sitio local se enlaza con su entidad Wikidata equivalente:
  - Santa Catalina → `Q1538957`
  - Catedral de Arequipa → `Q2942282`
  - Casa del Moral → `Q5047944`
  - Iglesia de la Compañía de Jesús → `Q5912363`
  - Museo Santuarios Andinos → `Q16609845`

También se documentan correspondencias **no** establecidas (por ejemplo `Iglesia`/`Casona` frente a clases de Wikidata) para evitar equivalencias incorrectas por similitud de nombre.

## Consultas SPARQL (locales)
Las consultas están en `consultas/` y su evidencia de ejecución en `resultados_consultas.md`:

1. **01_sitios_ciudad_periodo.rq** (SELECT + OPTIONAL): lista sitios con ciudad y periodo(s); conserva sitios sin periodo.
2. **02_sitios_anteriores_1700.rq** (SELECT + FILTER): sitios con año de referencia <= 1700.
3. **03_sitios_por_periodo.rq** (GROUP BY + COUNT): cantidad de sitios por periodo histórico.
4. **04_museo_gestionado_ucsm.rq** (ASK): comprueba si existe un museo gestionado por la UCSM.
5. **05_construct_schema_org.rq** (CONSTRUCT): genera un grafo con vocabulario `schema.org` a partir de los sitios y sus `sameAs`.
6. **06_sitios_con_wikidata.rq** (SELECT + FILTER sobre `owl:sameAs`): obtiene los QIDs de Wikidata para la integración externa.
7. **07_eventos_y_sede.rq** (SELECT con recorrido de propiedades): eventos con sede, periodo y gestor.

## Fuente externa: Wikidata (endpoint SPARQL)
- **Fuente:** Wikidata (base de conocimiento abierta).
- **Endpoint:** `https://query.wikidata.org/sparql`.
- **Acceso:** público, **no requiere clave de acceso**.
- **Información que aporta:** nombre/etiqueta, descripción, coordenadas (P625), fecha de inicio (P571), protección patrimonial (P1435), estilo arquitectónico (P149) y artículo de Wikipedia en español.
- **Cómo se consulta:** HTTP GET con parámetro `query` y cabecera `Accept: application/sparql-results+json` (ver `consulta_externa_wikidata.rq` y `nucleo.py`).
- **Cómo se integra:** el QID viene del `owl:sameAs` local (consulta 06); los campos externos se combinan con los datos locales (tipo, periodo, año de referencia, gestor) en la aplicación.
- **Resiliencia:** si falla la conexión, se usa `datos_externos/wikidata_respuesta.json` como copia local.

## Cómo ejecutar

### Requisitos
- Python 3.10 o superior.

### Instalación
```bash
pip install -r requirements.txt
```

### Ejecución
```bash
# Interfaz web (recomendada para la demo)
streamlit run app.py

# Interfaz de consola (alternativa)
python app_consola.py

# Regenerar evidencia de consultas SPARQL
python ejecutar_consultas.py

# Regenerar el .owl desde el .ttl y verificar isomorfismo
python convertir_owl.py
```

## Decisiones de diseño y límites
- **Sin razonador externo:** las consultas usan `a/rdfs:subClassOf*` para incluir subclases, por lo que funcionan en RDFLib sin inferencia OWL.
- **Sin datos inventados:** si no hay fuente para un dato, se deja sin dato (ej. el Museo Santuarios Andinos no tiene periodo histórico asignado; la consulta 1 lo muestra como “Sin dato”).
- **Catedral en dos periodos:** la catedral colonial se completó en 1656, se incendió en 1844 y fue reconstruida después (periodo colonial y republicano).
- **Clases/propiedades reservadas:** `Obra`, `exhibidaEn`, `creadaPor` y `SitioArqueologico` están modeladas para ampliar el catálogo, pero aún no tienen individuos.
- **Evento simulado:** `VisitaDePrueba` tiene fechas de demostración (no reales) para ejemplificar el modelo de agenda/eventos.
- **Codificación:** los archivos del proyecto se manejan en UTF-8.

## Tecnologías usadas
- **OWL / RDF / Turtle** para el modelado y representación semántica.
- **SPARQL** para consultas locales y consulta al endpoint externo.
- **Python + RDFLib** para carga y consulta del grafo.
- **Requests** para consumo HTTP del endpoint SPARQL de Wikidata.
- **Streamlit** para la interfaz web (y una interfaz de consola alternativa).


## Video de demostraci?n

En el siguiente enlace se encuentra el video de demostraci?n del proyecto:  
https://drive.google.com/drive/folders/1h97-iH91tScoUpsdqUwXb_lLyh5D4OBS?usp=sharing

**Resumen de lo explicado en el video:**
- **Problema y objetivo:** se presenta la necesidad de consultar informaci?n de sitios culturales de Arequipa (ubicaci?n, periodo hist?rico, gestor y actividades) y completarla con datos abiertos sin copiarlos manualmente. El objetivo del proyecto es representar, consultar e integrar esta informaci?n usando tecnolog?as de Web Sem?ntica.
- **Ontolog?a:** se explica brevemente la ontolog?a desarrollada (clase central `SitioCultural`, subclases como Museo/Monumento/Iglesia/Monasterio/Casona, propiedades de objeto y de dato, e individuos que representan los sitios y recursos del dominio).
- **Representaci?n RDF:** se muestra c?mo se modelan los datos en RDF/Turtle (`turismo_arequipa.ttl`) mediante URIs, tipos y triples sujeto?predicado?objeto.
- **Consultas SPARQL:** se ejecutan consultas SPARQL sobre el grafo local (por ejemplo SELECT+OPTIONAL, GROUP BY/COUNT, ASK y CONSTRUCT) para recuperar informaci?n relevante.
- **Aplicaci?n:** se demuestra el funcionamiento de la aplicaci?n (web/consola), que permite visualizar los sitios del dominio y ejecutar consultas SPARQL.
- **Integraci?n externa:** se explica c?mo se consume el endpoint SPARQL de Wikidata (sin clave) usando los enlaces `owl:sameAs`, c?mo se procesan los resultados en JSON y c?mo se integran con los datos locales (descripci?n, coordenadas, protecci?n patrimonial, estilo y Wikipedia).
- **Conclusiones:** se concluye que la soluci?n modela conocimiento, permite consultarlo e integra datos propios con datos externos de forma funcional y extensible.

## Evidencia y entregables
- Ontología y datos: `turismo_arequipa.ttl`, `turismo_arequipa.owl`.
- Alineación/vinculación: `correspondencias.ttl`.
- Consultas: `consultas/*.rq` y `consulta_externa_wikidata.rq`.
- Evidencia de ejecución: `resultados_consultas.md` (y `evidencias/`).
- Fuente externa (respuesta guardada): `datos_externos/wikidata_respuesta.json`.
- Aplicación: `app.py` / `app_consola.py`.
- Informe técnico: `Informe final  (1).pdf`.
