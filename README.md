# Turismo cultural de Arequipa – Web Semántica y Ontologías

## Equipo

 **Johan Marquez Zuñiga**  , 
 **Diego Nova Rosas**  , 
 **Renzo Murrillo Alvarez** . 


Aplicación que representa sitios culturales de Arequipa con una ontología OWL y datos RDF, los consulta con SPARQL y los integra con **Wikidata** (endpoint SPARQL externo).

**Necesidad que resuelve:** un visitante o guía quiere saber, de cada sitio, dónde está, a qué periodo histórico pertenece, quién lo gestiona y qué actividades ocurren en él, y completar esa información con datos de una fuente abierta (coordenadas, protección patrimonial, estilo, artículo de Wikipedia) sin copiarlos a mano.

## Contenido

| Archivo | Qué es |
|---|---|
| `turismo_arequipa.ttl` | Ontología (clases y propiedades) + datos (individuos) en Turtle |
| `turismo_arequipa.owl` | La misma ontología y datos en RDF/XML, generada con `convertir_owl.py` (grafos isomorfos) |
| `correspondencias.ttl` | Alineación de esquemas (`owl:equivalentClass`, `owl:equivalentProperty`) y vinculación de datos (`owl:sameAs`) con Wikidata y schema.org, con justificación |
| `consultas/*.rq` | 7 consultas SPARQL locales (SELECT+OPTIONAL, FILTER, GROUP BY, ASK, CONSTRUCT, `owl:sameAs`, recorrido de propiedades) |
| `consulta_externa_wikidata.rq` | Consulta enviada al endpoint de Wikidata |
| `nucleo.py` | Carga del grafo, ejecución de consultas, consumo de Wikidata e integración |
| `app.py` | Aplicación web (Streamlit) |
| `app_consola.py` | Interfaz de consola interactiva (alternativa sin navegador) |
| `ejecutar_consultas.py` | Ejecuta todas las consultas y escribe `evidencias/resultados_consultas.md` |
| `datos_externos/wikidata_respuesta.json` | Última respuesta real de Wikidata, usada solo si no hay conexión |

## Cómo ejecutar

Requiere Python 3.10 o superior.

```bash
pip install -r requirements.txt
streamlit run app.py          # interfaz web
python app_consola.py         # o interfaz de consola
python ejecutar_consultas.py  # regenera la evidencia de las consultas
python convertir_owl.py       # regenera el .owl desde el .ttl y comprueba isomorfismo
```

Wikidata es un servicio público: **no requiere clave de acceso** y no hay credenciales que configurar. Si no hay conexión, la aplicación usa la copia guardada en `datos_externos/` e indica en pantalla que son datos guardados.

## Fuente externa: Wikidata

- **Qué es:** base de conocimiento abierta; su endpoint SPARQL es `https://query.wikidata.org/sparql`.
- **Qué información da:** descripción, coordenadas (P625), fecha de inicio (P571), protección patrimonial (P1435), estilo arquitectónico (P149) y artículo de Wikipedia en español.
- **Cómo se consulta:** la consulta local 06 obtiene los `owl:sameAs` hacia Wikidata; con esos identificadores se arma una cláusula `VALUES` y se envía por HTTP GET (`requests`) pidiendo `application/sparql-results+json`.
- **Cómo se procesan los resultados:** `procesar_respuesta` convierte el JSON SPARQL en un diccionario por entidad; `integrar` lo une con los datos locales.
- **Relación con los datos propios:** cada sitio local es `owl:sameAs` de su entidad en Wikidata. Periodo, año de referencia y gestor vienen del grafo local; descripción, coordenadas, protección y estilo vienen de Wikidata.

Entidades vinculadas (verificadas por nombre y coordenadas): Santa Catalina `Q1538957`, Catedral `Q2942282`, Casa del Moral `Q5047944`, Iglesia de la Compañía `Q5912363`, Museo Santuarios Andinos `Q16609845`.

## Decisiones de diseño y límites

- **Sin razonador:** las consultas usan `a/rdfs:subClassOf*` para incluir subclases, así funcionan con RDFLib sin inferencia.
- **Datos sin fuente se dejan sin dato.** El Museo Santuarios Andinos no tiene periodo histórico asignado porque no se encontró una fuente que lo fije; la consulta 1 lo muestra con `OPTIONAL`.
- **La Catedral pertenece a dos periodos:** la catedral colonial se completó en 1656, se incendió en 1844 y fue reconstruida después.
- **Clases `Obra` y propiedades `exhibidaEn` / `creadaPor`:** están definidas para ampliar el catálogo con colecciones, pero aún no tienen individuos.
- **El evento `VisitaDePrueba` es simulado** (sus fechas no son reales); sirve para demostrar el modelo de agenda.
- **Correspondencias no establecidas:** `Iglesia` y `Casona` no se declaran equivalentes a clases de Wikidata porque estas son más específicas o más generales (justificación en `correspondencias.ttl`).
