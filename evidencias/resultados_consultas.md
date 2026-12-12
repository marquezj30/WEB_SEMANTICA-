# Evidencia de ejecución de las consultas SPARQL locales

Ejecutado el 2026-12-12 08:57 con RDFLib. Grafo cargado: 263 triples (`turismo_arequipa.ttl` + `correspondencias.ttl`).


## 01_sitios_ciudad_periodo

**Propósito:** CONSULTA 1 - SELECT + OPTIONAL Proposito: listar cada sitio con su ciudad y el/los periodos historicos registrados. OPTIONAL conserva los sitios aun sin periodo (Museo Santuarios Andinos).

```sparql
# CONSULTA 1 - SELECT + OPTIONAL
# Proposito: listar cada sitio con su ciudad y el/los periodos historicos
# registrados. OPTIONAL conserva los sitios aun sin periodo (Museo Santuarios Andinos).
PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?sitio ?ciudad (GROUP_CONCAT(?periodo; separator=", ") AS ?periodos) WHERE {
  ?s tc:tieneUbicacion/tc:ciudad ?ciudad ;
     rdfs:label ?sitio .
  OPTIONAL { ?s tc:perteneceA/rdfs:label ?periodo }
}
GROUP BY ?sitio ?ciudad
ORDER BY ?sitio
```

**Resultado (SELECT):**

| sitio | ciudad | periodos |
|---|---|---|
| Casa del Moral | Arequipa | Periodo colonial |
| Catedral de Arequipa | Arequipa | Periodo colonial, Periodo republicano |
| Iglesia de la Compañía de Jesús | Arequipa | Periodo colonial |
| Monasterio de Santa Catalina | Arequipa | Periodo colonial |
| Museo Santuarios Andinos | Arequipa | Sin dato |


## 02_sitios_anteriores_1700

**Propósito:** CONSULTA 2 - SELECT + FILTER Proposito: sitios con anio historico de referencia anterior o igual a 1700, ordenados del mas antiguo al mas reciente. Util para rutas de "origen colonial".

```sparql
# CONSULTA 2 - SELECT + FILTER
# Proposito: sitios con anio historico de referencia anterior o igual a 1700,
# ordenados del mas antiguo al mas reciente. Util para rutas de "origen colonial".
PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?sitio ?anio WHERE {
  ?s rdfs:label ?sitio ;
     tc:anioReferencia ?anio .
  FILTER (?anio <= 1700)
}
ORDER BY ?anio
```

**Resultado (SELECT):**

| sitio | anio |
|---|---|
| Monasterio de Santa Catalina | 1579 |
| Catedral de Arequipa | 1656 |
| Iglesia de la Compañía de Jesús | 1698 |


## 03_sitios_por_periodo

**Propósito:** CONSULTA 3 - GROUP BY + COUNT Proposito: cuantos sitios del catalogo pertenecen a cada periodo historico. Un sitio con dos periodos (la Catedral) cuenta en ambos. a/rdfs:subClassOf* recorre las subclases, asi no hace falta un razonador.

```sparql
# CONSULTA 3 - GROUP BY + COUNT
# Proposito: cuantos sitios del catalogo pertenecen a cada periodo historico.
# Un sitio con dos periodos (la Catedral) cuenta en ambos.
# a/rdfs:subClassOf* recorre las subclases, asi no hace falta un razonador.
PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?periodo (COUNT(DISTINCT ?s) AS ?cantidad) WHERE {
  ?s a/rdfs:subClassOf* tc:SitioCultural .
  ?s tc:perteneceA/rdfs:label ?periodo .
}
GROUP BY ?periodo
ORDER BY DESC(?cantidad)
```

**Resultado (SELECT):**

| periodo | cantidad |
|---|---|
| Periodo colonial | 4 |
| Periodo republicano | 1 |


## 04_museo_gestionado_ucsm

**Propósito:** CONSULTA 4 - ASK Proposito: comprobar si existe un museo gestionado por la Universidad Catolica de Santa Maria. Responde true/false.

```sparql
# CONSULTA 4 - ASK
# Proposito: comprobar si existe un museo gestionado por la Universidad Catolica
# de Santa Maria. Responde true/false.
PREFIX tc: <http://example.org/ontologia/turismoArequipa#>

ASK {
  ?m a tc:Museo ;
     tc:gestionadoPor tc:UCSM .
}
```

**Resultado (ASK):**

| resultado |
|---|
| True |


## 05_construct_schema_org

**Propósito:** CONSULTA 5 - CONSTRUCT Proposito: generar un grafo nuevo con el vocabulario schema.org (nombre, tipo y enlace de identidad) a partir de los sitios locales, para publicarlo o intercambiarlo con sistemas que entienden schema.org. Requiere cargar correspondencias.ttl (usa owl:sameAs hacia Wikidata).

```sparql
# CONSULTA 5 - CONSTRUCT
# Proposito: generar un grafo nuevo con el vocabulario schema.org (nombre, tipo
# y enlace de identidad) a partir de los sitios locales, para publicarlo o
# intercambiarlo con sistemas que entienden schema.org.
# Requiere cargar correspondencias.ttl (usa owl:sameAs hacia Wikidata).
PREFIX tc:     <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs:   <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>
PREFIX schema: <https://schema.org/>

CONSTRUCT {
  ?s a schema:TouristAttraction ;
     schema:name ?nombre ;
     schema:sameAs ?wd .
}
WHERE {
  ?s a/rdfs:subClassOf* tc:SitioCultural ;
     rdfs:label ?nombre ;
     owl:sameAs ?wd .
}
```

**Resultado (CONSTRUCT):**

```turtle
@prefix schema: <https://schema.org/> .

<http://example.org/ontologia/turismoArequipa#CasaDelMoral> a schema:TouristAttraction ;
    schema:name "Casa del Moral" ;
    schema:sameAs <http://www.wikidata.org/entity/Q5047944> .

<http://example.org/ontologia/turismoArequipa#CatedralArequipa> a schema:TouristAttraction ;
    schema:name "Catedral de Arequipa" ;
    schema:sameAs <http://www.wikidata.org/entity/Q2942282> .

<http://example.org/ontologia/turismoArequipa#IglesiaCompania> a schema:TouristAttraction ;
    schema:name "Iglesia de la Compañía de Jesús" ;
    schema:sameAs <http://www.wikidata.org/entity/Q5912363> .

<http://example.org/ontologia/turismoArequipa#MuseoSantuariosAndinos> a schema:TouristAttraction ;
    schema:name "Museo Santuarios Andinos" ;
    schema:sameAs <http://www.wikidata.org/entity/Q16609845> .

<http://example.org/ontologia/turismoArequipa#SantaCatalina> a schema:TouristAttraction ;
    schema:name "Monasterio de Santa Catalina" ;
    schema:sameAs <http://www.wikidata.org/entity/Q1538957> .
```


## 06_sitios_con_wikidata

**Propósito:** CONSULTA 6 - SELECT sobre el enlace de identidad (owl:sameAs) Proposito: obtener, para cada sitio local, la entidad equivalente en Wikidata. La aplicacion usa este resultado para construir la consulta al endpoint externo (integracion de datos propios y externos). Requiere cargar correspondencias.ttl.

```sparql
# CONSULTA 6 - SELECT sobre el enlace de identidad (owl:sameAs)
# Proposito: obtener, para cada sitio local, la entidad equivalente en Wikidata.
# La aplicacion usa este resultado para construir la consulta al endpoint externo
# (integracion de datos propios y externos).
# Requiere cargar correspondencias.ttl.
PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>

SELECT DISTINCT ?sitio ?wikidata WHERE {
  ?s a/rdfs:subClassOf* tc:SitioCultural ;
     rdfs:label ?sitio ;
     owl:sameAs ?wikidata .
  FILTER (STRSTARTS(STR(?wikidata), "http://www.wikidata.org/entity/"))
}
ORDER BY ?sitio
```

**Resultado (SELECT):**

| sitio | wikidata |
|---|---|
| Casa del Moral | http://www.wikidata.org/entity/Q5047944 |
| Catedral de Arequipa | http://www.wikidata.org/entity/Q2942282 |
| Iglesia de la Compañía de Jesús | http://www.wikidata.org/entity/Q5912363 |
| Monasterio de Santa Catalina | http://www.wikidata.org/entity/Q1538957 |
| Museo Santuarios Andinos | http://www.wikidata.org/entity/Q16609845 |


## 07_eventos_y_sede

**Propósito:** CONSULTA 7 - SELECT con recorrido de propiedades Proposito: eventos culturales con su sede, la institucion que la gestiona (si existe) y el periodo de la sede.

```sparql
# CONSULTA 7 - SELECT con recorrido de propiedades
# Proposito: eventos culturales con su sede, la institucion que la gestiona
# (si existe) y el periodo de la sede.
PREFIX tc:   <http://example.org/ontologia/turismoArequipa#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?evento ?sede ?inicio ?periodo ?gestor WHERE {
  ?e a tc:EventoCultural ;
     rdfs:label ?evento ;
     tc:fechaInicio ?inicio ;
     tc:seRealizaEn ?s .
  ?s rdfs:label ?sede .
  OPTIONAL { ?s tc:perteneceA/rdfs:label ?periodo }
  OPTIONAL { ?s tc:gestionadoPor/rdfs:label ?gestor }
}
```

**Resultado (SELECT):**

| evento | sede | inicio | periodo | gestor |
|---|---|---|---|---|
| Visita de prueba (actividad simulada) | Monasterio de Santa Catalina | 2026-12-01T10:00:00 | Periodo colonial | Sin dato |
