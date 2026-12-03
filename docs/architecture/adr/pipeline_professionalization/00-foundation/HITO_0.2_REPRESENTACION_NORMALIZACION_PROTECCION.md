# HITO 0.2 — Representación documental, normalización y protección

**Estado:** FROZEN v1.0.0 — cierre forense local del mandato estático; pendiente de incorporación y revisión en GitHub.  
**Fecha de corte:** 2026-12-03 ART.  
**Preimagen del cierre:** v0.3.0 local SHA-256 `bf33aba79e385772d433c40189e99976cf1a900647267b8f4eff4d4b4f1c982b`; se conservan literalmente las 42 filas de evidencia anteriores. El cierre no equivale a aprobación del diseño ni merge.  
**Fase:** R5.0 — auditoría forense de transición.  
**Ubicación canónica prevista:** `docs/architecture/adr/pipeline_professionalization/00-foundation/HITO_0.2_REPRESENTACION_NORMALIZACION_PROTECCION.md` (artefacto local, no incorporado a Git).  
**Baseline productiva:** `pipeline-professionalization@887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5` (PR98).  
**Autoridad de alcance ampliado:** PROJECT_SCOPE v2.1.0 aprobado por owner, presente en PR99 HEAD `b2bad3c93709390ba3e73743239d50adccc0547c`, aún no integrado. PR99 sólo añade HITO 0.1 y modifica PROJECT_SCOPE; código productivo idéntico. CI 3/3 SUCCESS, run 47015457040; no autoriza merge.  
**Predecesor:** HITO 0.1 FROZEN v1.0.0, blob `dec81194e6eb3db518d7f0074a0af4beb525d09e`.  
**Naturaleza:** Auditoría estática y recotejo de evidencia primaria existente. Sin ejecución de producto, modelos, tests, instalación, diseño aprobado o modificación de GitHub.  
**Mandato:** establecer qué información produce el extractor, qué transformaciones aplica, qué conserva o pierde la ruta real, qué garantías consumen G3/G5 y qué brechas deben resolverse para una frontera genérica independiente de proveedores. No decidir todavía DTO, AST sucesor, algoritmos ni implementación.

## CHANGELOG

| Versión | Fecha ART | Cambio |
|---|---|---|
| 0.1.0 | 2026-12-02 | Fijación de upstream exacto, contraste de siete casos Basic, mapa N→representación actual→consumidores, evidencias E-001…020, dos gaps iniciales, transferencias y pendientes de cierre. |
| 0.2.0 | 2026-12-03 | Lectura causal Basic TXT/OCR, span interno→N, propiedad de texto/tabla/visual, normalización y jerarquía upstream; recotejo focal E1/E4 D06 (120/120 hashes), censo inicial de consumidores y contraste directo. E-021…032; se conservan los dos GAP y sus IDs. Sin nuevas ejecuciones ni congelamiento. |
| 0.3.0 | 2026-12-03 | Composición de capacidades: contrato regional E1 exacto, límites SDK/backend E3, procedencia de reconocimiento compuesto, evidencia de scripts/estilos/enlaces y extensión geométrica DocVortex; consumidores productivos adicionales y reconciliación PPPR por sujeto. E-033…042; DC-G y DQ-D nuevos. Sin nuevas ejecuciones, sin selección híbrida ni congelamiento. |

| 1.0.0 | 2026-12-03 | Cierre del censo estático de frontera, reconciliación histórica por sujeto, correcciones editoriales y distinción entre mecanismos heredados y efectivos; E-043…050. DQ-C resuelta para el perímetro estático; incertidumbres externas y científicas transferidas. FROZEN local, no adopción ni merge. |

## 1. Resumen ejecutivo

La extensión actual de extracción no es suficiente por sí sola para adoptar MinerU. El SDK 4.2.0 produce `MiddleJson`, mediante DocVortex 0.6.21, con bloques jerárquicos, spans tipados, geometría normalizada, asociaciones y marcadores de continuidad. Es una representación posprocesada, no una verdad física ni un oráculo científico. El producto conserva un contrato plano útil para ciertas responsabilidades, pero el mapper y el AST actuales no transportan sin pérdidas varias dimensiones nativas necesarias. Se demuestra además una incompatibilidad interna de construcción del tipo CAPTION y se identifican defaults de confianza/origen que no deben convertirse en afirmaciones sobre otro proveedor.

Se releyeron siete resultados históricos Basic (13 páginas, 154 bloques superiores, 114 spans matemáticos inline recursivos); 104/104 artefactos declarados por los workers coinciden en tamaño y SHA-256. El middle oficial coincide en estructura con el nativo en esos siete casos, salvo la materialización de 34 referencias de activos directas en cinco casos; dos son idénticos en bytes. Ninguno de los 114 spans tiene bbox individual. La proyección Structured Content deja de representar estos spans como objetos tipados. No se demuestra que toda fórmula sea correcta, que todo contenido físico haya sido extraído, ni que toda imagen exportada represente fielmente el original.

Dirección conservada B+C: una autoridad lógica documental independiente del proveedor, evidencia nativa y física inmutable, adaptadores específicos y capacidades explícitas, sin duplicar el extractor. No se fija si la autoridad será AST nuevo, AST adaptado u otra representación, ni se prescribe almacenar cada intermediario interno del proveedor. La condición de no adopción de §17.43 sigue vinculante cuando la detección/resolución proporcionada de errores silenciosos no pueda acreditarse.

La investigación solicitada por el owner sobre MinerU + MiniCPM confirma una interfaz soportada de reconocimiento regional E1 independiente del SDK documental. No se encontró una interfaz pública equivalente de inyección de reconocedor/layout externo en MinerU Basic 4.2.0. La composición selectiva es técnicamente plausible, no acreditada: no transfiere automáticamente ventajas del pipeline integrado, ni resuelve cobertura/propiedad, adjudicación científica o coste. Una ruta lógica puede consumir múltiples productores, sin convertir esto en autorización de ensemble o fallback rutinario. La procedencia por fragmento y por transformación adquiere importancia adicional; el merger actual colapsa identificador nativo y origen aunque conserva las regiones físicas.

**Veredicto de cierre:** RECHAZADA la suficiencia de un reemplazo transparente del proveedor sobre Layout→Draft→AST actual. Se acreditan oportunidades de reutilización por capacidad, no selección de implementación. El reconocimiento regional MiniCPM constituye una extensión candidata soportada; la composición previa dentro de MinerU no tiene API pública de sustitución acreditada. La combinación permanece NOT_RUN. El censo final cubre las fronteras relevantes de los 29 módulos propios del grafo y 27 archivos consumidores no-test indexados; 78 archivos de test quedan inventariados, con testigos focales ya contrastados y sin ejecutar. La búsqueda global de GitHub devolvió resultados incompletos; no se afirma exhaustividad de dependencias por atributo o dispatch externo. Se explicitan los límites y destinos no verificables en §§7.14–7.16 y 14. Los dos GAP permanecen abiertos para R5.1/R5.2, sin reabrir el HITO 0.1 ni la investigación R0–R4.5.

## 2. Límite epistemológico y autoridad

- **Observed (O):** fuente exacta versionada, transformaciones estáticamente demostrables, registros/bytes de salidas ya existentes. Un test leído no es un test ejecutado. Una incompatibilidad de contrato no acredita que se haya ejecutado una integración inexistente.
- **Required (R):** PROJECT_SCOPE v2.1.0, ENGINEERING_PRINCIPLES y reglas PPPR aplicables por sujeto, con sucesión explícita de contratos. Conservar títulos, prosa, notas/captions relevantes, matemática inline, activos y asociaciones; identidad, procedencia, recuperación, una ruta y una autoridad lógica. No afirmar exactitud si la evidencia no permite medirla.
- **Decision (D):** elección configurable de proveedor/perfil soportado, prioridad condicionada MinerU Basic txt/ocr, Index-Translate T2; B+C y límites de §17.43. No se decide el diseño de representación en este HITO. 
- CI de PR99 es técnico y no cubre integración MinerU ni conformidad científica. No se vuelve a adjudicar R0–R4.5; las observaciones históricas se citan como tales. No se dispone aquí de una nueva ejecución host, fuente física original completa de D06 ni equivalencia byte a byte del código instalado con el tag upstream. Los registros de versión permiten orientar la lectura, no atestar instalación futura.
- No se extrapola cobertura D06 a escaneo puro, orientación o mixtos reales. La capa de D06 es degradada; S es sintético. Los 114 spans son instancias estructurales, no fórmulas distintas ni aciertos.

## 3. Alcance y cobertura efectiva

| Frontera | Estado de lectura |
|---|---|
| SDK MinerU, entrada local, perfiles y análisis por ventanas | Directa, flujo Basic y productores principales, no pesos/ejecución ni todos los modelos y rutas de bajo nivel |
| DocVortex esquema y posprocesamiento de páginas | Directa, tipos, validadores, productores de spans, continuidad, agrupaciones visuales y normalización; lectura focal de evidencia nativa, no toda la implementación Rust/modelos ni renderizadores (0.5) |
| N/official/Structured Content y activos Basic | Siete casos contrastados; RAR y hashes declarados verificados; sin re-render físico ni nueva inferencia |
| Puerto, Layout, Draft, mapper, constructor, cross-page, estrategias, AST/hash/registry | Lectura directa de contratos y funciones relevantes |
| Normalización y protección | Scanner, máscara/restauración, DNL y root alternativo; censo de atributos y consumidores directos de frontera completado en §7.14, usos externos/dinámicos no verificables explicitados |
| G3 y G5 | Consumidores inmediatos y garantías de frontera contrastados; profundidad de planificación/inferencia y reconstrucción diferidas a 0.3/0.5 |
| Grafo | Censo reproducible de 29 módulos propios y 105 archivos consumidores externos indexados (27 no-test, 78 tests); lectura focal de 27 no-test, testigos seleccionados y dispatch productivo conocido. No exhaustividad global; §7.14 y apéndice A |
| Fuente física original, modelo/host efectivo, rendimiento, evaluación científica futura | NO VERIFICABLE con esta auditoría estática; destinos 0.4/0.6 y validación posterior autorizada |

## 4. Fuentes de evidencia y reproducción

### 4.1 Fuentes canónicas del proyecto

Repositorio `RDsanchez-git/translator_pdf`. Para código, usar el [árbol fijo 887b003](https://github.com/RDsanchez-git/translator_pdf/tree/887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5). Para alcance ampliado y HITO 0.1, usar [HEAD de PR99](https://github.com/RDsanchez-git/translator_pdf/tree/b2bad3c93709390ba3e73743239d50adccc0547c). R0–R4.5 cerrado en PR97; informe de investigación v1.0.0 §§16.11 y 17.43 reabiertos y contrastados, no releído íntegramente todo el historial. Metodología general v1.3.0 FROZEN blob `280871847dba0289cb7e1ef2ea7eaff11fb0c45d`; metodología HITOs v1.2.0 FROZEN blob `8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4` §8 y §9.4; HITO PPPR.0.3 histórico blob `c02aec5241e2ad1ea3749a9ca76300d822237ebe`; NADR-FPPPR-01, 02 y 04 consultados focalmente, no se crea autoridad normativa adicional. El Atlas es orientador y se reconcilia con código actual, no se usa como prueba autónoma.

### 4.2 Upstream exacto

- [MinerU 4.2.0](https://github.com/opendatalab/MinerU/tree/57fd9d073d0b14e3b15d6d203089fc96191ca149), tag anotado `mineru-4.2.0-released` objeto `010839613315966c61c8b4f5582761811a29740b` → commit `57fd9d073d0b14e3b15d6d203089fc96191ca149`. `pyproject.toml`: `docvortex>=0.6.21,<0.7`; el rango no fija todas las versiones posibles. `docs/en/reference/output_files.md` y fuente SDK leídos en este tag, no documentación flotante. El texto de documentación relativo al mínimo 0.6.16 no sustituye la dependencia efectiva declarada en pyproject.
- [DocVortex 0.6.21](https://github.com/myhloli/DocVortex/tree/ed94b092fcd73ce23f460932aaf442c1622f852c), tag `v0.6.21`. Versión específica reportada por workers. Esquema `src/docvortex/schema.py` blob `98f790365e91ba57d5e9a9679248442aff692e88`; posprocesamiento `pages.py` blob `e6eaa0ba3960bd3ec9a6275cfc049e21999f697d`.
- Registros históricos: MinerU 4.2.0, DocVortex 0.6.21, `onnxruntime-directml` 1.24.4, `pypdfium2` 5.15.2. Declaración CPU/ONNX local, Basic/medium, `image_analysis=true`, asistencia LLM desactivada. Distinguir parámetros solicitados, configuración efectiva reportada y observación de ejecución; no deducir uso de GPU de una lista de providers instalados.

- [MiniCPM-OCR SDK 1.0.4](https://github.com/OpenBMB/MiniCPM-OCR/tree/f7d893a8d2e6e3887cfcabe4613b19f19e6694a9), tag anotado `sdk-v1.0.4` objeto `a85da83aa45b54d0a0a7ab44dd92126fbf85702b` → commit `f7d893a8d2e6e3887cfcabe4613b19f19e6694a9`. Consulta anterior específica de composición y recotejo en este incremento de conclusiones con código P y D; documentación de reconocimiento regional blob `bff02bf2d70049d37162de93d70a6d6ca5e827e1` L49–72, prompts blob `d9fc82007d8ae0125b1a56968f4781013ca33a28`, dialectos blob `7a027454ca1276590ea72d23dfc8b64573998d90`, cliente blob `6beab02564f29e17e49e83974a486b6adac1beca`, guía llama.cpp blob `2464136f0fddc903f99aa8f3723a96665274f328`. Identidad host reportada E1 b11901 Q8_0; no equiparar con T2 b12024. No se instaló ni ejecutó ninguna variante.

### 4.3 Cadena de evidencia primaria

Paquete V6: 58/58 entradas de `SHA256SUMS.txt` verificadas. Lectura del RAR del grafo y de los RAR Basic mediante libarchive y contraste CRC32/tamaño de cada archivo con inventario RAR. Sin extraer datos fuera de la sesión ni ejecutar los scripts históricos del motor. Tres RAR Basic analizados (incluido RAR E3 interior del wrapper D06):

| Archivo lógico | Archivos regulares | SHA-256 |
|---|---:|---|
| Basic campaña común | 58 | `2c393905b635a0558efb63489968b0efd65f5d6d06de84e75ec8a4c53b97cd4e` |
| Basic multipágina | 45 | `a1169db71aece18c729285ca88351226b1fa7e3a12658926b2f563b7a916e973` |
| Wrapper D06 | 4 RAR | `a75578527647c94b28ee8efa051166242501d77c143ded44d4a8fc54923c52d8` |
| E3 D06 interior | 25 | `0467057ca1c47395480ec9726c5e1a717b1243831e1e19f0a43e0fc87a533379` |

Se comparan `native_middle.json`, `official/middle_json.json`, `official/structured_content.json` y `worker_result.json` de cada caso; 104/104 entradas declaradas en `artifacts` concuerdan en longitud y digest. Conteo recursivo de dicts `type=equation_inline`; comprobación de bbox superior 0≤x0<x1≤1 y 0≤y0<y1≤1; unicidad de index dentro de página; diff JSON recursivo por clave/posición y existencia de archivo para cada `image_path` directo. No se generaliza a referencias en HTML no auditadas ni a semántica del recorte. Esta receta permite reproducir el recotejo sin invocar MinerU.

| Caso | Modo | Páginas | Bloques superiores | Spans inline matemáticos recursivos | Rutas de activos añadidas | SHA-256 N |
|---|---|---:|---:|---:|---:|---|
| P | txt | 1 | 11 | 1 | 0 | `3b783fabf52a6f94c65c7f3867c3f4936a93f3bda9f5602b86311a69e9fe7eb8` |
| G | txt | 1 | 16 | 3 | 4 | `d65288cd6c1cd122d9107c875a0527c60581e5dd81468b725ab0106870c2d19f` |
| T | txt | 1 | 4 | 6 | 1 | `9aae64c33397ee1a05b762ed3d10b7effd459f0dbf78b617f26b05d6122a54b6` |
| S | ocr | 1 | 4 | 0 | 0 | `f0ba40f2ddbc2f9b33681f5101373132ddecd2f54745bc4e6455fc8908d6b39e` |
| D01 | txt | 3 | 37 | 19 | 8 | `696cb605ed601472545d3aae29d3994a2b520f3b07f91cad4cdd49dbf070f642` |
| D14 | txt | 3 | 36 | 39 | 10 | `f7b6356f868a73f512dab18947b7959606547a65df63be781b73f0661737ea26` |
| D06 | ocr | 3 | 46 | 46 | 11 | `0be3e425e3d2c7eff692a6039179812c4d271dbbf90dcbe4c6820dd1de88c35e` |
| Total | | 13 | 154 | 114 | 34 | |

107 spans directamente contenidos en bloques superiores y siete anidados. Ninguno posee bbox individual. Todos los bloques superiores de estos resultados presentan bbox normalizado válido y no se encontraron colisiones de índices superiores por página. Estos son controles estructurales, no cobertura física ni fidelidad científica.

## 5. Mapa de flujos observados

### 5.1 MinerU Basic (upstream, no integración productiva)

```text
PDF preparado → SDK parse / MinerUParser → doc_analyze
 → analyze_pdf: preparación de PDFDocument, modo txt/ocr, ventanas
 → layout + MFR + OCR/texto nativo + tablas + números de fórmula
 → imágenes/regiones visuales y ModelJson (raw de análisis)
 → DocVortex model_json_to_middle_json
 → process_page_blocks → ordenar por index → marcar continuidad / tablas
 → eliminar campos privados de análisis → validación tipada
 → MiddleJson / ParseResult
 → to_json (PDF sin image_base64) o save (copia, activos, formatos derivados)
```

`mineru/parser/__init__.py` L29–42: función pública `ocr_mode` → constructor `parse_mode`, default standard/auto. `mineru/parser/mineru_parser.py` L52–89,115–127,219–263: entrada local y remapeo de páginas retenidas/dañadas; puede insertar `PageInfo` vacío para página rota. `mineru/backend/analysis/pdf/pipeline.py` L44–62: clasifica automáticamente sólo en modo auto; txt/ocr explícitos no acreditan por sí mismos fiabilidad de capa. `window.py` L188–319,529–649: medium ejecuta reconocimiento matemático local y tablas antes de llenar texto; rec OCR cuando ocr+medium; generación de activos. La rama VLM high/xhigh no equivale al trabajo Basic, e `image_analysis` sólo se propaga a xhigh en `_inference_options` L604–616. No se infiere exhaustivamente el uso del flag fuera de esa función.

`mineru/backend/analyze.py` L32–92,154–180 compone ModelJson con metadata/extension de modo efectivo; `backend/postprocess/document.py` delega a DocVortex y asistencia LLM opcional. `integrations/docvortex.py` valida extensión de producto, no reescribe productor. `parser/base.py` L21–101 separa formato nativo, representaciones derivadas y activos. `save()` valida activos y luego escribe archivos; no se acredita transacción atómica global de publicación.

### 5.2 Ruta productiva actual (baseline)

```text
ExtractionProvider.extract → DocumentLayout (páginas / bloques / metadata)
 → DocumentLayoutValidator → LayoutBlockDraft[]
 → FlatASTBuilder (tipo/payload/metadata → CrossPageNormalizer → topología/estrategia)
 → list[ASTNode] → OCR Router: perfil, hash, contexto y plan
 → ASTRegistry (artefacto durable) / ChunkPlan
 → G3: miembros, máscara matemática, respuesta vinculada y proyección
 → G5: contexto de ensamblado, RenderUnit y render por tipo/geom/activo/nivel
```

La autoridad de cobertura de ChunkPlan comienza en el AST suministrado, no en el PDF ni en N. La autoridad de la máscara matemática comienza en los delimitadores reconocidos en el texto del miembro, no en la fórmula física ni en el span del proveedor. La identidad durable es una propiedad necesaria y distinta de fidelidad científica.

## 6. Inventario de dimensiones y matriz Observed / Required / Decision

| Dimensión | N Basic observado / upstream | Contrato o consumidor actual | Required / decisión pendiente |
|---|---|---|---|
| Identidad de fuente y página | `page_idx` cero-based, `page_index_map` de análisis, `is_full_document` de entrada analizada | `page_number` uno-based; `source_document`, PhysicalRegion; `get_page()` indexa lista | Conservar correspondencia con original, no confundir sub-PDF con original; ausencia/daño no es página blanca acreditada. DC-0.2-A |
| Geometría | bbox superior normalizado; `docvortex_layout` dimensiones/rotaciones | bbox y dimensiones por Draft/PhysicalRegion; G5 depende de atribución real | Transformación con unidades, origen y orientación verificables, sin inventar bbox de span. DC-0.2-A |
| Spans | text, equation_inline, code_inline, hyperlink y estilos | RawContent y Draft string; ParagraphPayload string; scanner de delimitadores | Conservar fronteras semánticas y literal/protegido; no reducir riqueza al mínimo común denominador. DC-0.2-B |
| Jerarquía | doc_title nivel 1, paragraph_title niveles 2–6 | HeadingLevel H1–H3/UNKNOWN; mapper no transporta level; regex SECTION | Mantener función y nivel acreditados, no equivalencia numérica supuesta; G3 conserva desconocido y G5 puede rechazar. DC-0.2-C |
| Relaciones/activos | padres visuales con body y annotations; caption puede pertenecer a conjunto | Layout tiene relaciones, Draft/AST no las pasan como asociación; CAPTION sin factory | Separar propiedad física/lógica y traducción de prosa; no confiar sólo en etiqueta. GAP-01/02 |
| Continuidad | `continues_prev` heurístico (mismo o siguiente page_idx) | normalizador actual fusiona por tipo/página/puntuación y altera guion | No doble sutura; preservar fragmentos e identidad; acreditar unión o incertidumbre. DC-0.2-D |
| Procedencia de proveedor | producer, versión, modo/perfil, index y tipos | ProviderMetadata tiene nombre/index; Draft sólo index; origen por defecto PDF_TEXT | Declaración verificable del método por unidad; configuración y perfil no equivalen a prueba física. GAP-02 |
| Confianza | score privado puede desaparecer del Middle | fallback 1.0; confidence numérica no calibrada | Unknown no es 100%; no oráculo científico. GAP-02 |
| Tablas/código/display | árbol de cuerpos/annotations, imágenes y texto/HTML | políticas por tipo; table_simple parcial, complejo/código/ecuación preserve | Preservar interiores y activos según nuevo Scope, traducir prosa pertinente sin destruir fronteras. DC-0.2-B/E |
| Identidad semántica | schema y producer; no identidad productiva propia | hash V2 + artefacto durable + manifest | Mantener identidad semántica, física/durable y generación diferenciadas; revisar preimage sólo en R5.1. DC-0.2-F |
| Cobertura | estructura válida, no garantiza PDF completo | plan verifica miembros y recomposición de AST, no pérdidas previas | Evidencia de cobertura bidireccional y detección de alteraciones silenciosas antes de adopción. DQ-0.2-A |

## 7. Hallazgos detallados

### 7.1 Semántica y límites del esquema N

`src/docvortex/schema.py` L342–392 tipa texto con estilos (incluidos sub/superscript), ecuación inline sin delimitadores exteriores, código inline literal y enlaces con hijos. No hay bbox de span. L464–511 valida bbox de bloque normalizado finito y contenido tipado. L524–536 distingue título documental nivel 1 de título de párrafo 2–6: no es equivalente sin más al H1 relativo de nuestro AST. L652–738 distingue listas, índices y contenedores visuales; el body comparte índice y, cuando ambos existen, bbox con padre, pero el caption tiene su propia región. `PageInfo`/`MiddleJson` L1040–1087 exigen orden y unicidad de índices, bbox de bloques PDF superiores y ausencia de marcadores de continuación anidados. No exigen contigüidad de page_idx ni acreditan exhaustividad física. Los tipos son estrictos con `extra=forbid`, `strict=True`, `validate_assignment=True`; no confundir validación de asignación con inmutabilidad del dominio.

`postprocess/pages.py` L27–45 elimina líneas, score, angle, label y campos privados de cálculo; L82–112 copia y transforma páginas, aplica continuidad y tablas antes de validar. `postprocess/document.py` L9–17 conserva metadata y extensions por copia. Esto importa para el alcance de lo que N permite verificar: no es un volcado de cada señal del reconocimiento. No se deduce que capturar ModelJson sea obligatorio; su suficiencia/coste y exposición deben evaluarse. El SDK devuelve MiddleJson y no ModelJson como resultado público. `document/pdf/layout.py` L20–29,57–111 remapea índices y dimensiones y valida geometría, con diagnósticos de indisponibilidad. No sustituye atribución a páginas originales de un PDF preparado externamente.

### 7.2 Continuidad y asociaciones: testigos reales

Se observaron cinco marcadores superiores `continues_prev=true`: G página 0 índice 8 (misma página, no adjudicado científicamente aquí), D01 páginas locales 1 y 2 índice 0 (dos positivos según informe), D14 ninguno, D06 páginas locales 1 y 2 índice 0 (dos falsos según informe). Los folios originales D06 son 1,3,12, pero el sub-PDF tiene page_idx 0,1,2 e `is_full_document=true`. Una página consecutiva en la entrada procesada no acredita continuidad en la fuente original. `postprocess/paragraphs.py` L42–140,173–231 implementa la hipótesis de continuidad por métricas y fronteras; `continues_prev` no es una unión físicamente adjudicada. Los fragmentos se mantienen separados en N. Contrastar positivos y negativos, no promover regla por documento ni concatenar por mera adyacencia.

D06 página local 1: tres charts índices 4,5,6, cuerpos con bbox x aproximado .149–.361, .388–.599, .618–.836. El caption índice 7 está anidado sólo en el tercer chart, con bbox x .142–.851, abarcando aproximadamente el ancho del conjunto. El informe §17.43 ya identifica asociación conjunta problemática. La lectura nueva confirma la estructura, no una segunda evaluación física. `postprocess/page_blocks.py` L66–119,182–217 transforma tipos y aplica fallbacks/agrupación de captions; agrupación recorrida focalmente en §7.7; causalidad del caso no demostrada. No se debe decidir propiedad de prosa exclusivamente a partir de tipo/padre del proveedor.

D06: los 46 spans inline carecen de bbox propio. La ecuación de centrado `mu_p` aparece fragmentada en dos spans consecutivos según §17.43; no equivalen a dos fórmulas ni acreditan una regla de fusión universal. Se mantienen los falsadores históricos de clasificación bulk/So, autor* omitido y alteraciones STEM (raíces, barras, símbolos y otros); no se re-adjudican las tasas ni los valores físicos. Un resultado válido del esquema puede contener estos defectos.

### 7.3 Pérdidas demostrables en la transformación actual

`core/domain/document.py` L53–57,92–146: el Layout expresa tres variantes de texto, metadata de tipografía/espacio/confianza/proveedor y relaciones. `core/layout/models.py` L5–28: Draft usa una sola cadena, una caja, nivel 0–3, origen documental/página y native ID, no campo semantic_origin. `apps/bootstrap/pipeline_factory.py` L187–214,226–240: pasa únicamente `block.content.normalized`; pierde relación padre/hijo/anchor, `provider_name`, tipografía, rotación y nivel nativo; el parámetro reading_order no se usa y rige el orden de listas. Confidence ausente → 1.0; columna ausente → 0. Native ID se reduce a string del índice, sin contexto nativo suficiente por sí solo para garantizar unicidad global. No se confunde con `block_id`, que se conserva aparte. `infra/adapters/pdf_parser.py` L25–49 sólo comprueba no vacío y traduce a AST, no demuestra persistencia de N. `core/layout/validator.py` L19–69 comprueba no vacío, orden/IDs/cajas, no reconcilia `total_pages` con páginas ni relaciones. `DocumentLayout.get_page` L192–196 indexa lista mediante `page_number-1`; esto requiere considerar explícitamente páginas discontinuas antes de reutilizarlo.

`core/ast/builder.py` L53–85 colapsa AUTHOR/FOOTNOTE/REFERENCE_ENTRY/PAGE_NUMBER/UNKNOWN a PARAGRAPH, HEADER a HEADING; tipos no mapeados degradan con warning, no todos los tipos conocidos conservan función. L24–44 el registro no tiene CAPTION, pese al mapeo L66: se lanza `[AST-003]` al construir un Draft CAPTION; `PdfParserAdapter.parse` convierte el error a ASTMappingError. Esto es una inconsistencia de código real, condicionada a entrada con ese tipo, no un fallo de ejecución observado de MinerU. L118–137 produce región física de bloque y semantic_origin por `getattr` que cae a PDF_TEXT con Draft actual; no transporta origen OCR. L154–177 sólo admite niveles 1–3 y aplica regex de numeración SECTION. L180–210 vuelve a resolver profundidad y estrategia por tipo. `core/ast/models.py` L13–40 admite tupla PhysicalRegion, pero no un mapa de posiciones de spans; `parent_node_id` es referencia de fragmentación de nodo, no asociación visual genérica. No usar control_plane libre como segunda autoridad lógica para esconder estas pérdidas.

### 7.4 Continuidad propia y normalización

`core/ast/cross_page.py` L29–48,53–68,73–101,107–146: exige páginas consecutivas y tipos iguales, decide por puntuación y abreviaturas, elimina guion ante minúscula, conserva una sola native ID en metadata (m1 o m2), concatena regiones. Ejemplo deducido estáticamente: `T-` + `cell` se transforma en `Tcell` si las demás condiciones se cumplen; no es resultado experimental. No conserva fronteras textuales reversibles por fragmento; tampoco contrasta `source_document` en la política de unión, ni admite relación nativa de continuidad, ni acredita asociación. La unión de regiones físicas multipágina es una capacidad útil ya presente; conservar su garantía no obliga a mantener el algoritmo de sutura. `FlatASTBuilder.build` siempre aplica este normalizador. Reusar sin reconciliar la continuidad nativa puede introducir una segunda decisión independiente de unión. El HITO no ordena retirar el normalizador.

DNL `core/normalization/pipeline.py`, bootstrap y fixers existen; el HITO PPPR.0.3 histórico ya delimitó que DNL completa no estaba conectada al root OCR. En la ruta actual se contrastó OCR→`prepare_contextual_plan`→enriquecedor, no se acredita una etapa general DNL previa a la producción del AST. El orquestador alternativo y usos de normalizadores/fixers se contrastan inicialmente en §7.9; aún necesitan inventario final; ausencia en la ruta principal no demuestra código muerto. No reemplazar símbolos científicos mediante NFKC ni corregir semántica mediante reglas genéricas sin evidencia.

### 7.5 Protección y política semántica

`core/ast/strategy.py` L8–25: tipo determina TRANSLATE/PASSTHROUGH; TABLE_SIMPLE traducible, TABLE_COMPLEX/IMAGE/CODE/MATH preservados, COMPOSITE protegido. `core/chunking/manifest_contract.py` L30–72 deriva tareas: preserve por estrategia/tipos protegidos, partial por tipos parciales. El nuevo alcance no exige interpretar interiores de tablas/figuras/código/display; sí conservarlos y traducir prosa científica pertinente. Ni etiqueta del proveedor ni etiqueta de AST son prueba suficiente de propiedad científica.

`core/normalization/explicit_math.py` y `latex_sanitizer.py`: protección literal de spans con delimitadores explícitos. `apps/llm_workers/sync_bridge.py` L150–224: máscara por miembro, namespace global del chunk, colisión/rechazo de ambiguos y contrato de retorno vinculado. `core/compiler/rendering/implementations.py` L64–75 consume el mismo scanner para escapar prosa y dejar fórmulas; L111–133 render literal CODE/TABLE sin activar sintaxis; L136–140 rechaza compuesto sin clasificación acreditada. Son garantías útiles de transporte y render, no reconocimiento matemático. MinerU `equation_inline.content` carece de delimitadores exteriores; aplanar y redetectar puede perder una frontera ya disponible. No adoptar un esquema fijo de tokens para T2 antes del HITO 0.3. El caso DF02/B024 sigue sin resolución científica general.

### 7.6 Consumidores, identidad y cobertura

`core/ast/hashing.py` V2 vincula tipo, contenido en orden, profundidad y nivel heading; usa NFC conservador (no colapsar símbolo si su codepoint es inestable); no incluye IDs de nodo, metadata o estrategia por diseño. Esto corrige las omisiones jerárquicas y de canonización de la auditoría PPPR.0.3 en ese mecanismo, no permite cerrar retrospectivamente el register histórico. `ASTRegistry` L84–135 publica sin sobrescritura, calcula digest independiente de artefacto completo; L150–202 verifica datos al leer. `apps/ocr_router/__main__.py` L104,127,135,146,152 enlaza perfil/hash/plan/registro; `runtime/engine.py` L178,192 y `core/compiler/context_resolver.py` L70 resuelven el lector verificado dinámicamente. No cambiar preimage ni asumir que hash semántico identifica proveedor/perfil/configuración efectiva. Identidad de generación y custodia se concilian con 0.4.

`core/chunking/contextual_plan.py` L35–55,61–90: garantiza no deriva semántica, heading acreditado recibe contexto de padre; UNKNOWN mantiene preserve, no inventa H1. `manifest_contract.py` L75–143 verifica identidad, miembros y recomposición exacta por AST; `result_contract.py` exige respuesta completa y ligada a miembro/fuente. Garantía de cobertura interna ≠ cobertura de PDF. `core/compiler/rendering/mapper.py` L38–62 consume tipo, texto, geometría, activo y nivel; en producto el servicio llama por nodo. `implementations.py` L84–102 rechaza heading no acreditado para render estructural. Es incorrecto interpretar preserve en G3 como aceptación automática de G5. Perfil sigue necesario en ruta actual, conforme 0.1; necesidad de perfil futuro aún no acreditada.


### 7.7 Segundo incremento: productores internos y pérdida de señales de análisis

Se revalidó directamente PR99 OPEN, HEAD `b2bad3c93709390ba3e73743239d50adccc0547c`, base `887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5`; comparación de la rama general contra esa base idéntica (0 ahead/behind). No se ha actualizado CI en esta intervención: 3/3 SUCCESS es comprobación anterior del mismo HEAD. Se leyó v0.1.0 local completo, sin reabrir FROZEN 0.1 ni cambiar sus IDs.

**Cadena causal Basic.** En MinerU `backend/analysis/pdf/pipeline.py` L44–70 se resuelve modo y se obtiene contexto de modelos locales; sólo high/xhigh solicita predictor VLM. `window.py` L404–468 detecta layout, orientación de tablas, y en medium/high TXT aplica prioridad de tabla nativa. L188–319 ejecuta MFR en medium y OCR detection en ambos modos; `need_rec_img` es verdadero en medium OCR. `text/content.py` L557–655 completa spans desde caracteres PDF en TXT, utiliza recuperación localizada y luego `apply_text_evidence`. El perfil TXT no equivale a extracción textual pura; no acredita origen por span. En las fuentes se distingue fallback interno de un perfil de proveedor (parte de su implementación) de un fallback automático entre proveedores del producto (no aprobado).

**Matemática inline.** `formulas.py` L106–140 selecciona bbox y score de detección inline/display y separa resultados; L143–172 exige correspondencia única de bbox para display válido; L55–103 incorpora numeración por adyacencia, o degrada número sin par a texto. `text/models.py` L12–30 define span privado con bbox, content, score, metadata. `text/content.py` L108–148 lo construye desde sidecars; L242–261 agrupa por bloque; `text/native.py` L429–452 consume una vez los spans cuyo solapamiento sobre área del span supera 0.5, por orden de bloque. L402–437 de content.py compone cadenas y envuelve fórmulas en delimitadores, con unión de líneas. `normalization.py` L99–118,121–177 reconstruye spans naturales por delimitadores, retira angle/score y merge_prev; `pipeline.py` L147–164 conserva por separado dimensiones y ciertas rotaciones. En DocVortex el esquema público no contiene bbox/score inline, y pages.py L27–45 limpia datos privados. Conclusión: el bbox existe internamente, pero no está disponible por contrato de EquationInlineSpan; no prometer su recuperación mediante ParseResult. Ni siquiera capturar ModelJson garantiza preservar todos los sidecars anteriores a normalización. No se decide capturar estados privados ni modificar upstream. Caso mu_p fragmentado sigue siendo testigo histórico, no causalidad atribuida a una función concreta.

**Omisión/transformación antes de N.** `ocr.py` L189–267 elimina elementos por confianza insuficiente, geometría ausente o conjunto acotado de ruido vertical; comprueba cantidad de resultados de rec. `text/content.py` L357–399 hace post-OCR en spans con crop, acepta resultado sobre umbral, restaura fallback si disponible o vacía el span. L418–424 y `text/native.py` L896–965 reemplazan PUA residual por espacio y eliminan metadata de fallback. `normalization.py` L155–175 descarta ciertos bloques de texto vacíos o sin geometría útil, emitiendo warning agregado por página; sustituye líneas ausentes por caja del bloque si existe. `layout.py` L25–48 ignora etiquetas no mapeadas/cajas inválidas (no adjudicar que cada una sea contenido perdido; fórmulas inline se tratan por otro sidecar). Estos mecanismos impiden tratar N como evidencia completa de todas las señales internas. No se atribuye automáticamente una raíz, autor* o símbolo omitido a una rama particular del código. Detectar la omisión semántica requiere evidencia independiente proporcionada; no se promete detector universal.

**Propiedad tabular y visual.** `tables.py` L203–359 intenta HTML nativo en medium/high TXT y elimina fórmulas internas y bloques de texto seleccionados por geometría una vez aceptado. `_NATIVE_TABLE_INTERNAL_BLOCK_COVERAGE=0.9` (L70); L131–160 retira texto cuando el solapamiento con la tabla propietaria supera o iguala ese umbral. En medium L898–947 reconoce tablas pendientes con clasificación y modelos, registra fallos y admite HTML no vacío. Se preservan los assets de tabla según ruta visual, no se acredita correspondencia semántica de HTML. DocVortex `document/pdf/visuals.py` L25–50,128–179,202–231 colapsa `image_block` si existe (umbral 0.8 de constants.py), genera crop JPEG de página con rotación y falla explícitamente ante crop inválido. El colapso es condicional; no se acredita que Basic haya generado ese tipo en un caso concreto. No confundir bytes del crop con PDF vectorial original. La preservación de activos debe distinguir region original, derivado materializado, referencia y suficiencia. Analizar en 0.5; no desarrollar reconocimiento de celdas por cuenta propia.

**Asociaciones y jerarquía.** DocVortex `postprocess/visual.py` L81–110 y L358–380 puede reclasificar fragmentos de text/footnote a caption por vecindad. L383–486 asigna cada hijo a un padre elegido, genera contenedor con cuerpo y annotations, padre conserva bbox del cuerpo. L489–598 prioriza señales internas de padre cuando hay match único entre vecinos válidos, luego índice efectivo, distancia y otros desempates. `page_blocks.py` L182–216 vuelve a text los hijos no asignados. Es compatible con la limitación de caption colectivo D06, no acredita la rama causal que se ejecutó. `page_blocks.py` L93–102 fuerza doc_title=1 y paragraph_title por defecto 2 si falta nivel entero, acotado 2..6. Por tanto nivel nativo puede ser default y no acreditación de jerarquía física. `content/inline.py` L13–45 une TextSpan consecutivos de igual estilo y enlaces de igual URL; los spans públicos son unidades de representación, no unidades físicas. `analyzers/native/pdf/visual_annotations.py` L1336–1433 fue consultado como mecanismo de evidencia nativa posible; su pertenencia exacta a todas las ramas Basic no se da por probada hasta resolver llamada `apply_text_evidence` (pendiente). No diseñar grafo de relaciones de cardinalidad arbitraria por anticipación; requerir expresar asociaciones pertinentes y sus incertidumbres.

**Normalización superpuesta.** D `foundation/_text.py` L49–150 resuelve joins de líneas con guiones, URL, espacios y ciertas excepciones de compuestos; no es la misma política que HyphenResolver de Traductor. `content/normalization.py` L62–185 aplica mapeos de caracteres de ancho completo por whitelist y protección por clase en texto visible/HTML; no aplica NFKC global. Fórmulas y código tipados quedan fuera de transformaciones de hojas textuales. Si la clasificación previa es incorrecta, la garantía de esa frontera no acredita semántica. D `postprocess/content.py` L11–22 elimina cercos exteriores de código y strip; L37–50 normaliza spans y colapsa saltos de títulos. Diferenciar transformaciones nativas (registrar evidencia, no repetir por defecto), normalización necesaria del contrato común y protección en traducción/reconstrucción. No prescribir eliminación de todos los normalizadores ni cambiar su implementación ahora.

Fuentes adicionales fijadas (blob Git, consultadas funciones/rangos relevantes; no afirmar lectura exhaustiva de cada archivo largo):

| Repo | Archivo (prefijo M `mineru/backend/analysis/pdf/`; D `src/docvortex/`) | Blob |
|---|---|---|
| M | `text/content.py` | `b6469d3a7214a0e0195e6b6e473c860757c9431a` |
| M | `text/native.py` | `3a87a610bd83eb2bdb0d92192cbf0696e4c127a6` |
| M | `text/models.py` | `f4c6e7ceac07c697ead7794f0deae09d8e279f91` |
| M | `ocr.py` | `7be5b6d875083be1920c8cc3894a135f5d4d4dc3` |
| M | `formulas.py` | `9d70b5d92da991c59a049bc79d34a37d667dd31d` |
| M | `layout.py` | `5a273a5240fc650c51721db054dc0db8f4a1a025` |
| M | `normalization.py` | `0e0d04f8a89662d2e7dd7412ccd5136205a2b1a2` |
| M | `tables.py` | `8532c6cabe4e9a9cb1a775af8a232a201b68b17a` |
| M | `window.py` | `79417b137b15d920e8ea59abd3d499ce13210fdb` |
| M | `pipeline.py` | `01cd1b4ce161cb6536f77864f717d4e1de74a691` |
| D | `postprocess/visual.py` | `da970936c3c5743ea6f6e3d2cfd59814439fe335` |
| D | `postprocess/page_blocks.py` | `76ce1d665e4d899f4f7151990b9aa299cdfad311` |
| D | `document/pdf/visuals.py` | `01e945da8b4ad2048580ac0d41c2aae268cf39bd` |
| D | `content/inline.py` | `c923bfa78c263d4aa741d7a363ca2b250a569e09` |
| D | `content/normalization.py` | `bbf6ff73f4b92e00c64b5d06f065d66204964f7a` |
| D | `foundation/_text.py` | `a5d0ad96f61001442cccc4874ec879223d44f127` |
| D | `postprocess/content.py` | `ff42672978d272f069a9312fd6c25fba80f18976` |
| D | `analyzers/native/pdf/visual_annotations.py` | `337d61e4188049f22db2c35f48017e36387a551b` |

### 7.8 Contraste focal de contratos heterogéneos: E1/E4 D06

Se reabrió el RAR conjunto D06 del V6 por libarchive en memoria, comprobando rutas, tamaños y CRC de los cuatro RAR internos; se inspeccionaron dos RAR adicionales (E1/E4) con verificación de archivos regulares y SHA/tamaño de cada entrada de `worker_result.json:artifacts`. No se abrió nueva campaña, no se renderizó ni re-adjudicó calidad. La comparación de E3 se apoya en el recotejo del primer incremento (§4.3). Estas cifras no son resultados nuevos de inferencia.

| RAR interno | SHA-256 | Archivos CRC/tamaño | Artefactos SHA/tamaño |
|---|---|---:|---:|
| `pprof_r45_e1_selective_ocr_D06_v1.rar` | `0f7eda3144638a4bd7e4b212f60d21c5d6358e5751902058d9de060ad9dd2269` | 103/103 | 98/98 |
| `pprof_r45_e4_fullpage_ocr_D06_v1.rar` | `7a6fce21e8f4ccbd42322d3cd8182b577e88f21b2380495608a625d7d5bfc102` | 26/26 | 22/22 |
| Total | | 129/129 | 120/120 |

- E4 `D06/native_document.json` SHA-256 `ce4481c4a535b0c5cc185bb5f0fe523b9f871332c72ddc69e0f725ac922c7d8a`: árbol de referencias, 69 textos, 1 picture, 1 group, 3 páginas, `prov` con bbox BOTTOMLEFT y charspan. Dos textos multipágina: `#/texts/9` (p1 0:178, p2 179:233), `#/texts/52` (p2 0:171, p3 172:289). La imagen tiene captions por referencia `#/texts/17` y otros hijos. Estos son índices de la entrada D06 preparada; no equivalen a folios originales. Los dos empalmes espurios permanecen hallazgos históricos, no nuevos juicios. Conservar las procedencias permite identificar fronteras, no garantiza corrección de unión.
- E1 `D06/E1.native.json` SHA-256 `7b08fe1d5c71c9e07b895befb3e30e5709e09abb1a9ccc04e26f6f653b2f43eb`: metadata de páginas, choices, ocr, usage y markdown. En `D06/runs/doc_06_johnstone/results_json/doc_06_johnstone_page_00{1,2,3}.json` se observan 14+19+20 crop_blocks=53, con label, order, bbox, crop_filename, status, content/raw_content cuando presentes, inline_formula_mixed, output_token_count cuando presentes. El informe §17.43 registra 53/53 inline_formula_mixed=false, no usar como detector. No atribuir coordenadas de crop en imagen procesada a PDF original sin transformación acreditada.

| Dimensión | E3 Basic N | E4 nativo | E1 selective (salidas focales) | Implicación predecisional |
|---|---|---|---|---|
| Página/región | cero-based, bbox normalizado, extensión dimensiones | uno-based en prov, BOTTOMLEFT | page_index y bbox de imagen procesada | Preservar identidad, unidades, orientación y transformación verificable |
| Fragmentos | spans tipados, bloque/orden | texto y orig, charspan por prov | crop_blocks raw/content y estado | Expresar capacidades y ausencia de granularidad, no fingir equivalencia |
| Continuidad | continues_prev sin fusión inmediata | texto fusionado con prov múltiple | bloques de página; sin relación general acreditada aquí | Separar evidencia y unión lógica, no repetir normalizador automáticamente |
| Asociaciones | visual body/hijos | referencias, captions, children | labels/crops; no árbol equivalente acreditado aquí | Mantener las relaciones pertinentes disponibles sin exigir equivalencia total |
| Activos | export materializado y bbox | image/picture y prov | crop_filename y estado | Custodia y propiedad de prosa, no convertir toda región visual en passthrough |

Contraste con Traductor `infra/extraction/providers/docling_provider.py` blob `67ac62bfe4017482b1977a26545af1fb9c2da160`, L81–135,172–194: itera items y omite los sin prov; selecciona provs[0] sin transportar resto ni charspan; pasa l,t,r,b como x0,y0,x1,y1 sin convertir origen, y repara coordenadas degeneradas con +0.01. Para los bbox BOTTOMLEFT observados (por ejemplo E4 text0 t=681.8225809733073,b=665.0564473470052) la altura se transformaría artificialmente en 0.01, no en la altura observada. Deducción estática, no ejecución del adaptador con E4. `TextItem` aporta texto strip; otros items string vacío; relaciones vacías; pierde nivel. La factoría actual no construye Docling, por lo que esto es candidato de revisión, no defecto ejecutado en ruta canónica ni autorización de habilitarlo. Refuerza GAP-02: el modelo no debe asumir propiedades del primer proveedor. No agregar un adaptador por cada alternativa histórica.

### 7.9 Reconciliación inicial de consumidores: censo dirigido

Se reabrió `grafo_ruta.rar`, seis archivos verificados tamaño/CRC, y se consultó `graph_edges.csv` (CSV UTF-8 BOM). Receta: para cada prefijo de símbolo completamente cualificado, contar filas cuyo callee comienza por ese prefijo y caller no empieza por ese mismo prefijo; número de archivos distintos de esas filas. Son llamadas **externas al símbolo**, incluyen construcción y métodos de clases, no exclusivamente consumidores de producción ni total de dependencias. No equivale a grep exhaustivo ni análisis de atributos. La baseline del grafo es `8abc38cfae526fd5b748ab985d53d1807d2304d6`, identidad productiva reconciliada en 0.1; se revalidó la rama general hoy.

| Símbolo | Aristas externas | Archivos | Reconciliación |
|---|---:|---:|---|
| `core.normalization.pipeline.NormalizationPipeline` | 0 | 0 | no llamada externa resuelta; NO prueba de ausencia global |
| `core.normalization.bootstrap.bootstrap_normalization_layer` | 1 | 1 | `apps/bootstrap/pipeline_factory.py` L97 (build_pipeline, no build_extraction_pipeline) |
| `core.normalization.enrichers.context_enricher.HierarchicalContextEnricher` | 6 | 5 | contextual_plan, plan_context_contract, orchestrator alternativo y 2 tests |
| `core.normalization.latex_sanitizer.InlineMathProtector` | 16 | 5 | sync_bridge y cuatro archivos test |
| `core.normalization.explicit_math.find_explicit_math_spans` | 4 | 3 | G5 rendering, latex_sanitizer, test |
| `core.ast.cross_page.CrossPageNormalizer` | 1 | 1 | FlatASTBuilder.build L99 |
| `core.ast.builder.PayloadRegistry` | 6 | 4 | builder y tres archivos test |
| `core.ast.builder.FlatASTBuilder` | 13 | 6 | factory, tests y dos herramientas de evaluación |

Lectura directa complementaria en P (blob/rangos):
- `apps/bootstrap/pipeline_factory.py` `806e73896663b5b3656e0241ae3fbb1b3bd811cf` L81–97/176–245: bootstrap DNL en build_pipeline, no en factory OCR. Bootstrap no equivale a ejecutar NormalizationPipeline.
- `core/normalization/bootstrap.py` `545c995861b253d88713bf9fb0a51595b0427f82` L10–43 registra ParagraphNormalizer y MathDomainNormalizer y congela el registry; rutas de tipos históricas. `core/pipeline/orchestrator.py` `5af4c5c450e9a013f2874d3acc44fd6e4e316530` L115–184 usa classifier, placeholder fixer, validación estructural y contexto; no extrapolar a OCR productivo. No afirmar que toda DNL sea código muerto.
- `core/context/plan_context_contract.py` `d38c6158f66bbb23d2a5deb1fa8b5ced1cf0f149` L18–33 reconstruye plan/contexto y usa enriquecedor: consumidor real de garantías de contexto que deben examinarse en 0.3.
- `tools/evaluation/generate_pymupdf_candidate.py` `abda6764215f03824810d282077f2468433b20a6` L39–68 y `tools/evaluation/services/candidate_generator.py` `50cfdde35105a1c6d80a6975d6f580192faeec55` L48–112 tienen mappers distintos del productivo; el segundo usa `cleaned`, no `normalized`, y fallback bbox degenerado (0,0,0,0) que BoundingBox rechaza si llega sin bbox. No se ejecutó ni se afirma frecuencia/impacto en evaluaciones antiguas. Transferir atribución de comparabilidad y necesidad de herramientas a 0.6 (DC-0.1-F), sin modificar GT ni reabrir campañas.

Pendientes del segundo incremento (reconciliados en §7.14): usos de atributos `provider_native_id`, `confidence`, `semantic_origin`, relaciones, estilos, `layout_reading_order`, niveles y regiones; llamadas indirectas/no resueltas, consumidores de serialización/normalización y tests asociados. No se declara completitud de DQ-0.2-C. No se extiende el mandato a auditoría global de cada módulo de G3/G5; esas decisiones se transfieren con evidencia a 0.3/0.5.


### 7.10 Composición modular: posibilidad, fronteras y restricciones (tercer incremento)

**Mandato adicional:** el owner pidió investigar si pueden consumirse capacidades de diferentes motores sin repetir el recorrido documental completo; autorizó continuar la auditoría. No autorizó inferencias, implementación, modificación de R4.5, promoción de E1 ni integración de PR99. Se incorpora como candidato dentro de 0.2, no como nueva fase o decisión tomada.

**Observed — E1, contrato independiente.** En el SDK fijado, `docs/minicpm_ocr_1dot0_en.md` L49–72 separa layout/crop/ensamblado de reconocimiento e indica acceso directo al servicio con región previamente identificada. La guía llama.cpp L86–92 especifica endpoint `/v1/chat/completions`, CPU permitido y restricciones contextuales. `sdk/minicpmvocr/prompts.py` distingue `display_formula` (Formula Recognition) de `inline_formula` (Text Recognition; salida configurada latex); texto/caption/nota usan Text Recognition. `backends/dialects.py` L40–91,154–167,262–269 muestra payload de imagen PNG base64, normalización de respuesta y dialecto llama.cpp. `backends/client.py` L128–134,142–229 contiene clamp de tokens, esperas y reintentos, incluido ajuste por overflow. No delegar a un cliente genérico garantías que su respuesta no demuestra: contenido, terminación y trazabilidad del intento importan. El acceso directo elimina necesidad de layout/orientación/ensamblado E1 completo, pero exige acreditar región, preprocesamiento, prompt, contrato efectivo de runtime y salida. `finish_reason=length` exige tratar truncamiento; ausencia de length no acredita exactitud. No copiar automáticamente las políticas de retry del SDK ni inventar una API de inline con bbox.

**Observed — E3, tres fronteras.** `mineru/parser/__init__.py` L29–42 y `mineru_parser.py` L52–89/115–127 exponen perfil/mode/image_analysis/vlm_config, sin parámetro público de layout externo, reconocedor arbitrario ni política por bloque. El constructor público ejecuta análisis y desecha el segundo resultado al devolver ParseResult(middle_json). `backend/analyze.py` L32–42,85–92,154–179 (blob `de139b601f4b989ee8b2a9da50682996bdd1282d`) devuelve (MiddleJson, ModelJson), y exporta doc_analyze/aio_doc_analyze. `backend/postprocess/document.py` L5–16 (blob `7bb657f10750387d5641e68299d51da199872e35`) delega postprocesamiento a DocVortex, con asistencia LLM opcional. Esto es una frontera de código accesible y tipada, no garantía de API SDK estable ni de aceptación de cualquier ModelJson externo. `window.py` L188–319 encadena fórmulas, tablas, OCR y relleno; `hybrid.py` L165–181,206–258,422–527 (blob `6de72771e8dd716b99cff0b458826f51fb704025`) muestra modelos atómicos, gestión compartida y getters. No se acredita sustitución de módulos por simple configuración ni una ruta sólo-layout con los mismos resultados. Acceder al ModelJson después del análisis completo no ahorra reconocimiento ya ejecutado. El PP-DocLayoutV2 independiente de PaddleOCR es antecedente de interfaz especializada, no equivalencia con el wrapper, pesos o resultado E3 fijado.

| Alternativa analítica (no confundir con dirección B+C del informe) | Observed | Required / límite | Decision pendiente |
|---|---|---|---|
| A. Extractor integrado seleccionable | Contratos públicos E3/E1; perfiles históricos | Admisión, identidad, cobertura, una autoridad lógica; acreditación propia | Dirección actualmente priorizada E3 dual; E1 alternativa condicionada |
| B. E3 completo + E1 regional focal | E1 tiene API independiente; E3 ofrece regiones superiores | Recorte atribuible a fuente, región elegible, motivo y resolución fundada; no promover por desacuerdo | DC-G: factibilidad estática favorable, resultado NOT_RUN; duplicación focal inevitable si E3 ya reconoció |
| C. Asignación previa a reconocimiento | E3 separa modelos internamente; E1 servicio regional | Layout/orden/propiedad acreditados, conservar capacidades organizativas, evitar fork o segundo extractor | DC-G: no acreditada interfaz soportada de composición exacta, mayor coste de adaptación |
| D. Dos extractores completos | Posibilidad conceptual, no ensayo híbrido | Incompatible con dirección de evitar ensemble rutinario si se usa indiscriminadamente | No recomendar; no convertir en opción productiva aprobada |

Precedentes públicos consultados en la investigación anterior: [OAR-OCR](https://github.com/GreatV/oar-ocr), [VLM OCR Pipeline](https://github.com/NoUnique/vlm-ocr-pipeline), [MinerU discussion 4900](https://github.com/opendatalab/MinerU/discussions/4900), [PaddleOCR-VL](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html). Son referencias de patrones de composición, no pruebas de la combinación exacta, ni dependencias recomendadas. Discussion 4900 refiere monkey-patching de otra versión: no copiar como solución de producción. No se reauditaron esos proyectos completos en este incremento. No se propone Jev ni otros modelos.

**Límites científicos y operativos.** Informe v1.0.0 §§17.37,17.42–43: E1 conserva `bulk`, `So`, marcador de autor y fronteras, pero introduce `sak` y no exporta nota en Markdown; E3 tiene ventajas de estructura y coste. No se atribuye continuidad/selectividad/propiedad exclusivamente al modelo de reconocimiento. E1 D06: 42 llamadas, 11 skip, extract_infer445.333884 s, parse/export500.328 s (razón descriptiva ~89.0%), supervisado510.406 s; E3 82.969 s, suma 593.375 s no ejecución híbrida. Los relojes reportados no aíslan coste por modelo ni predicen proporción por regiones. E1 pico Job5.656 GiB, E3 3.396 GiB: no sumar picos de campañas seriales como prueba de residencia. Un bloque omitido por layout E3 no se recupera enviando exclusivamente sus cajas a E1; una discrepancia no adjudica verdad y coincidencia no acredita verdad. Los 114 spans de N no tienen bbox individual; no enviar recorte de fórmula inventado. Resolver proporcionalidad, región/propiedad, cobertura bidireccional, aceptación/rechazo y recursos antes de adoptar, sin heurística por PDF ni reparación científica por traductor. Identidad de perfil y procedencia de cada productor/transformación deben conservarse en evidencia relevante, no se prescribe persistir todos los datos internos. No se reabrió la campaña ni se midió combinación alguna.

### 7.11 DocVortex: entrada de evidencia inline y geometría pública

- `M: mineru/backend/analysis/pdf/text/content.py` L11,655 importa y llama `apply_text_evidence` tras construcción del contenido. `D: src/docvortex/analyzers/pdf.py` blob `fa15e7072bfcf4058c0c3f5179f5b7332c97d8be` L57–145 obtiene geometría de caracteres (o snapshot validado), líneas, vectores y enlaces; construye evidencia de estilos, links y scripts, agrupa líneas y permite excluir scripts por región. L148–164 delega a materialize. Esto no supone detección científica infalible ni procedencia tipográfica acreditada en imágenes sin texto fiable.
- `D: src/docvortex/analyzers/native/pdf/inline/materialize.py` blob `8e96eb15ec60b56a8b6d6ef9f30fef9cc0277e55` L430–504,521–534 aplica enlaces, estilos, scripts y materializa spans, incluidas fórmulas y contenido anidado de hipervínculos. Por tanto el contrato de N incorpora decisiones de transformación adicionales a OCR/MFR; la salida no es transcripción directa de caracteres físicos. No deducir que el motor native completo de DocVortex se ejecuta por el mero uso de estas funciones.
- `D: postprocess/pages.py` L27–45,82–112 construye páginas según resolved_page_indices, aplica continuidad y tablas, retira metadata privada (lines, score, angle, referencias internas) antes de validar tipos. `paragraphs.py` blob `e8182246e8d668647f365621c582f8b6ca6df0fb` L42–140,317–319 marca continuidad con reglas de texto/lista y adyacencia de índices. La fuente prueba mecanismo, no validez de cada asociación; el caso D06 conserva su falsador.
- `D: src/docvortex/document/pdf/layout.py` blob `5daacd1ba004c6cd17344ac75650087455f0a7ef` L57–71 conserva dimensiones en puntos por página e informa diagnóstico si no son acreditables; L74–111 `read_layout_geometry` valida extensión `docvortex_layout` v1, dimensiones, índices, rotaciones y presencia de bbox superior. Es un contrato consumible para convertir coordenadas, no oráculo de pertenencia de bbox ni correspondencia a folios anteriores a un sub-PDF. `M: pipeline.py` L147–164 captura ángulos antes de normalizar y adjunta rotaciones en extensión. La conservación de esa extensión evita inventar dimensiones; no garantiza anclajes de spans. Renderizadores exactos y viabilidad G5 a 0.5.

### 7.12 Reconciliación adicional de consumidores reales (P, lectura directa)

| Dimensión | Productor / consumidor contrastado | Consecuencia | Destino |
|---|---|---|---|
| Origen, native ID, confianza | `pipeline_factory.py` L210–213; `builder.py` L129–136; `cross_page.py` L54–67 | Draft/AST arrastra default y sólo un ID; merger concatena regiones y conserva un ID (`m1` o `m2`), origen de m1 y confianza mínima. No hay mapa suficiente de productor por fragmento; min no acredita comparación de scores heterogéneos | GAP-02, DC-A/F/G |
| Identidad semántica | `hashing.py` L1–10,40–65; `registry.py` L11–20,84–106,150–201 | V2 excluye metadata/IDs/operación, incluye tipo, contenido, depth y nivel explícito. Digest del artefacto cubre nodos serializados; integridad de bytes no prueba verdad ni recupera procedencia perdida upstream | DC-F, 0.4/0.6 |
| Regiones físicas | `infra/adapters/ast_profiling.py` L29–75,110–169 | Usa una sola región acreditada para geometría; multirregión se declara no acreditada como geometría unitaria. Muestreo detecta fuentes múltiples y cobertura incierta, no inventa ancho | DC-A, 0.5 |
| Jerarquía y contexto | `context_enricher.py` L26–58, `contextual_plan.py` L35–85 | UNKNOWN produce warning y limpia ancestry; productor actual conserva encabezado incierto en chunk aislado PRESERVE, no equivale a H1 ni traducción conforme del encabezado. Distinguir comentario histórico de comportamiento efectivo | DC-C, 0.3/0.5 |
| Tipos y segmentación | `semantic_chunking.py` L29–33,130–165,193–213 | Tipo/estrategia gobiernan aislamiento, protección, miembros y división; copia metadata de nodo a segmentos, no demuestra geometría individual por fragmento lingüístico | DC-B/E, 0.3 |
| Tipo, activo y geometría de render | `core/compiler/rendering/mapper.py` L15–62 | Escoge un nodo primario por prioridad de tipo y extrae de éste geometría/activo/nivel; no representa automáticamente toda envolvente 1:N. Suficiencia debe evaluarse según uso en G5, no confundir TODO con fallo de PDF observado | DC-E, 0.5 |

Blobs P cotejados: mapper `806e73896663b5b3656e0241ae3fbb1b3bd811cf`; builder `2928fd3e6090ee1e87095e7bf2127632cc35e2b0`; cross_page `cebae871430522f16d6e7d9d5d3a3617bc3ca684`; hashing `e6293cfb4b7327e69779b03f8738b89dd7debc8d`; registry `eb9ecf46ea252dbf3d2bd7bee3bef48e819dae2b`; profiling `e76a104e2b60a76adcecdf5f5ac6eca759dc343a`; contextual_plan `22f1dd250a861974b605d8977861a0508d37de7c`; context_enricher `d96bf539b49dc444d113b2e942b83ddd09f0afef`; semantic_chunking `81cd1285a40df4e89c26284a7c9029bc7231c504`; rendering mapper `9b178269c0cb758a583cecaa8b0361e086ac1615`.

Testigos leídos (no ejecutados): test_pppr_g2_physical_provenance.py blob `a0b0adf7ab401b577c906bcf97ad2d068881a2fe` L57–115,144–182,224–263 verifica pairing, rechazo de dimensiones/atribuciones inventadas, límite de muestreo; test_pppr_g2_semantic_identity.py blob `d5fcc0c52d1fc191604207911832cec82cf631a2` L33–66,142–160 verifica exclusión de metadata de hash e identidad/nivel UNKNOWN y plan. No cubren composición híbrida. El censo de este tercer incremento era dirigido. El cierre amplía la revisión en §7.14 sin afirmar escaneo de todos los blobs ni resolver todo dispatch. No declarar confianza/native ID sin consumidores adicionales sólo por falta de arista.

### 7.13 Reconciliación normativa por sujeto (no sucesión todavía)

| Fuente FROZEN reabierta en P | Obligación aplicable y evidencia | Límite / destino |
|---|---|---|
| NADR-FPPPR-01, blob `1328e0264ad3b24a452a6c7bf9ad23cec6b5971c`, §5 reglas 1–11 L88–116 | Identidad exacta de PDF/generación, evidencia suficiente de dimensiones científica/lingüística/estructural, referencia independiente y criterios previos; no autovalidación ni equivalencia por hash/CI; no DEGRADED conforme | Contrato de afirmación científica, no obliga doble OCR ni algoritmo de adjudicación. R5.1/0.6 |
| NADR-FPPPR-02, blob `28c0183a05cd3e9f456e48b8a3ed34214b200137`, §5 reglas 1–9 L96–116 | Clasificación trazable, límites literal/activo, jerarquía válida, incertidumbre explícita, correspondencia verificable en reconstrucción | Contrato G5, no exige preservar AST histórico. 0.5/R5.1 |
| NADR-FPPPR-04, blob `08cd3a2bdd2d4fb502dcf19def6227d23bd16e5a`, §5 reglas 1–10 L141–165 | Atribución documento/página/región, unidades, dimensión acreditada, multirregión, cobertura de muestreo, limitación explícita y linaje | No obliga bbox a todo span si decisión no lo requiere; no identidad semántica ni veredicto científico. 0.4/0.5/R5.1 |

El README aprobado en PR98 preserva los contratos históricos por referencia al árbol `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`. PPPR 02 y 04 delimitan referencias F17BIS-01/02/03/05/09/16, F18 en sus ámbitos y F17BIS-04 APPROVED (no FROZEN), F17BIS-06 PROPOSED; no importar reglas por cita ni declarar sucesión ejecutada. Cotejo focal de reglas históricas pertinentes completado en §7.15; sucesión transversal sigue pendiente en R5.1. No crear reglas nuevas en HITO. Mantener DC-F y transferir reconciliación transversal 0.6/R5.1.


### 7.14 Censo residual y discriminación de consumidores (cierre)

Se revalidó PR99 OPEN, no merge, HEAD `b2bad3c93709390ba3e73743239d50adccc0547c`, base `887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5`; comparación con `pipeline-professionalization` IDENTICAL. Se reabrió RAR original, seis archivos regulares contrastados CRC32 y tamaño contra inventario RAR. `graph_inventory.json` incluye 610 módulos, 5121 definiciones, 7595 edges, 8869 unresolved y 1405 dynamic_sites. No se generó un nuevo grafo ni se ejecutó el repositorio. La búsqueda `search/code` de GitHub para provider_native_id, semantic_origin, physical_regions, layout_reading_order, BlockRelationships, NormalizationPipeline, heading_level, relationships y typography retornó 0/incomplete=true en los nueve casos, incluso términos presentes en código leído. No es evidencia negativa. Se sustituyó por censo reproducible del grafo y lectura focal de los blobs fijados. Receta: seleccionar edges cuyo callee comienza por `core.ast.`, `core.normalization.`, `core.layout.` o `core.domain.document.` y cuyo caller no comienza por ninguno de esos prefijos. 665 filas/105 archivos: 118/27 no-test, 547/78 tests. Este perímetro no contiene todas las lecturas de atributos. Se añaden explícitamente consumidor G5 (service, mapper, geometría/activos), perfil, parser, roots y contratos de persistencia/plan ya leídos. Apéndice A inventaría los 29 módulos propios y los 105 archivos externos indexados. Todos los 29/27 se contrastaron por sus fronteras y funciones pertinentes, no se afirma lectura exhaustiva de todos los cuerpos. Los tests no seleccionados son sólo inventario, no verificación de su comportamiento.

| Campo/capacidad | Consumidor efectivo y consecuencia | Disposición predecisional |
|---|---|---|
| Native ID, origen, orden, confianza | Mapper L210–213, builder L129–136, cross_page L54–67; serialización completa registry L101–106, 183–201. No se comprobó umbral productivo general de confianza ni lectura universal por reflexión. | Conservar linaje atribuible, no score arbitrario; el esquema actual no acredita productor por fragmento. GAP-02. |
| Tipografía/columna/rotación/relaciones | Layout L92–145 las admite; Draft L12–28 no transporta relaciones, estilo, rotación u origen; column_index llega a Draft, no a metadata construida L129–136. PyMuPDF/Docling producen relaciones vacías. | No adjudicar necesidad por mero campo ni imponer retención indiscriminada. Asociaciones, función y límites científicos requieren evidencia. |
| PhysicalRegion | Profiling L29–75 y L110–169; G5 RenderGeometryAdapter L183–224 valida una región, normalización x/y y dimensiones; service L113–124 registra incertidumbre, L129–135+ controla imágenes en multicolumna. | Reutilización favorable de pairing y rechazo de geometría fabricada; criterio por consumidor, no requerir bbox individual para toda unidad. |
| Jerarquía y orden | Builder, hash, enricher, plan y manifest verifican tipo/nivel y secuencia; service renderiza un nodo por vez L103–113. El proxy 1:N del mapper existe pero no es la llamada canónica actual. | No convertir UNKNOWN en H1, no confundir profundidad y nivel; transferencia 0.3/0.5. |
| Normalización DNL | Bootstrap se invoca en build_pipeline alternativo; NormalizationPipeline L43–137 depende de policy y cambia payload/metadata de control; no hay arista externa resuelta del pipeline integral. Classifier y ASTIntegrityValidator sí tienen consumidores en orquestador alternativo; classifier L93–140 puede reclasificar nodos completos por señales matemáticas, validador L58–78 usa proximidad de ±3 nodos como lint de caption, no prueba asociación. | No aplicar DNL automáticamente ni eliminar por falta de aristas. Identificar uso real antes de retirar. |
| NFKC heredada | TextNormalizer L10–19,29–33 decodifica HTML, NFKC y remueve controles; apps/llm_workers/__main__.py L392, core/execution/handlers.py L145–158 son dos llamadas indexadas y confirmadas. El handler bloquea tareas G3 identificadas como tales antes de rematerialización legacy. | No reutilizar NFKC indiferenciada para STEM; no afirmar regresión productiva G3. Verificación de rutas externas y recovery 0.4, inferencia 0.3. |
| Protección por delimitadores | sync_bridge L178–203/386–405 y G5 rendering; máscara/restauración/validación literal no reconocen por sí mismas el significado. | Conservar capacidad, evitar repetir reconocimiento; DC-B, 0.3/0.5. |
| Activos | RenderAssetAdapter L227–244 sólo IMAGE, mime PNG; image_assets L18–68 exige ruta relativa content-addressed, MIME, firma PNG y hash, rechaza symlinks; N Basic usa JPEG en ruta revisada. | Incompatibilidad de frontera, no fallo de integración ejecutada. Mantener custodia y evidencia física; conversión de formato no restaura información. GAP-02, 0.5. |
| Identidad semántica vs artefacto | ASTRegistry L84–135 usa (document_id, ast_hash), atomic link y rechazo de payload distinto para misma clave; hash V2 excluye metadata física, por diseño. Misma semántica y diferente procedencia de proveedor puede colisionar en esa clave y ser rechazada. | Conservar no-clobber, no desactivar para soportar selección; reconciliar generación/configuración y artefacto en 0.4/R5.1. Contraejemplo estático, no ejecución. |
| Evaluación | OracleValidityContract usa ASTValidator, indexer usa AST para topología; apps/benchmark y herramientas candidatas tienen responsabilidades distintas; TesseractProvider L26–36 devuelve Layout sin páginas y no está habilitado. | No declarar alternativas habilitadas por clase o configuración ni sustituir silenciosamente los productores de evidencia histórica. 0.6. |

Censo adicional por símbolo (aristas externas, archivos): TextNormalizer 2/2; SemanticNodeClassifier 3/2; NormalizationPipeline 0/0; NormalizationPolicyRegistry 2/2; MathDomainNormalizer 2/2; ParagraphNormalizer 7/2; ASTIntegrityValidator 3/2; ASTValidator 2/2; ContextAwareSemanticGrouper 1/1; MarkdownSegmenter 0/0; ASTRegistry 51/12; DocumentLayoutValidator 3/3; compute_ast_hash 50/18. No deducir ausencia de consumidores por cero. Un filtro dirigido de expresiones/callee/literal_arg sobre los campos y símbolos anteriores localizó 181 aristas/49 archivos, 1 unresolved y 18 sitios dinámicos/6 archivos; estos últimos corresponden a expresiones de tests y no prueban ausencia de otras dependencias. El censo no pretende demostrar todas las llamadas de 610 módulos. El grafo se usa como índice; el código fijado prevalece.

Fuentes nuevas P (blobs y rangos):
- `core/normalization/normalizer.py` `3f335b0b40393f7b8ffad9119dbfaca1f7e9fdd5` L1–33; `apps/llm_workers/__main__.py` `ea0bdcd4ed334499c21d8e6e020697fdac06342c` L17,392; `core/execution/handlers.py` `abf6f1e732039882f02a9a2704f80191736f7100` L136–188. NFKC ilustrativo con caracteres x², x₁, Ⅲ, K, no prueba ejecutada del producto.
- `core/normalization/pipeline.py` `135c37daa2d5682697b56856dd637cbb0449347b` L43–137; `classifier.py` `ccb2ba3acd8241b17f4c54962fda0df3d994ef58` L81–160; `validators/ast_integrity.py` `cacd2890bc6464f710d3de308fcf69b80b3eb20e` L16–80; `core/ast/segmenter.py` `1879ca698a38cd437c1c410a87fc3de8de8d073d` L1–137; `core/ast/grouper.py` `42b92c424813d2b77ba53f13129e33bb94b88014` L13–46. Los blobs `core/ast/__init__.py`, `core/normalization/html_decoder.py`, `core/normalization/unicode.py` son vacíos (`e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`), no fallos de lectura.
- `apps/compiler/__main__.py` `05738f0a967eca266fee0207821b8efec276d99b` L183–244/262–279; `core/compiler/rendering/image_assets.py` `9efb48a199cfae50c64b756104ed4084afb0805a` L18–69; `core/compiler/service.py` `141b6aa110fae3899337f592f420333bdbe5b3a5` L80–135; `core/compiler/context_resolver.py` `69f33fbd879d73633692a221a063db2baa44c538` L66–105; `core/ast/registry.py` `eb9ecf46ea252dbf3d2bd7bee3bef48e819dae2b` L84–135/150–202.
- `core/benchmark/ground_truth/validity.py` `4e2bc9372f1b5d01770361efa77330df77d6433d` L20–22; `core/benchmark/topology/engines/zhang_shasha/indexer.py` `c8c6a09c1e810badeb7679b04fb8a75574bdb439` L19–108; `infra/extraction/providers/tesseract_provider.py` `e42027a51234a78356291dfcb2764912f42fd796` L1–36; `apps/benchmark/__main__.py` `db1ca95b05784cecc9cfb0af8890c98338a83fb6` L68–78. `core/ast/strategy.py` L8–25 asigna TABLE_SIMPLE TRANSLATE en nodo; `semantic_chunking.py` L50–68/130–165 y manifest gobiernan tarea efectiva. No confundir estrategia con tipo de tarea.

### 7.15 Reconciliación histórica residual por sujeto

Se reabrieron las reglas §5 de los siguientes documentos en el árbol inmutable pre-PR98 `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`. Se preservan los estados publicados, incluso cuando son distintos de FROZEN. No se declara una sucesión normativa mediante este HITO.

| Documento / blob | Estado y reglas pertinentes | Disposición |
|---|---|---|
| F17BIS-01 `NADR_01_Canonical_AST_Representation.md` `12781a3573477d8f3e0ca95dbc28b423f7aedfb5` | APPROVED—FROZEN; §5 L62–104: unicidad de contrato AST, validación tipada, determinismo, inmutabilidad, persistencia atómica, cambios incompatibles por ADR | N inmutable del proveedor no es un AST canónico paralelo; mantener una autoridad lógica y suceder explícitamente el contrato si cambia. |
| F17BIS-02 `NADR_02_Hexagonal_Ingestion_Purity.md` `b2b728b0728a0638e35051333a07c466bd36093e` | APPROVED—FROZEN; §5 L50–62: puertos, pureza de dominio, selección explícita, capacidades declaradas | Compatible con perfil compuesto explícito, no obligación de descomponer cada modelo. |
| F17BIS-03 `NADR_03_Semantic_Hashing_Chunking_Segregation.md` `15a4628ac22750ecf024f06794fbc033a1ab84c0` | APPROVED—FROZEN; §5 L65–88: identidad semántica excluye datos incidentales, reproducibilidad, linaje exacto, separación firma/empaquetado | No sobrecargar hash V2 con cada dato operacional; definición sucesora por propósito en 0.4/R5.1. |
| F17BIS-04 `NADR_04_Validation_Wiring_Legacy_Retirement.md` `b3dc5d0b39f3ef255dce63bf5ddf00e0a4543ca7` | APPROVED, formalización FROZEN pendiente; §5 L65–91: validación oficial previa, física y estructural, wiring | No atribuir estado FROZEN, ni declarar wiring vigente sólo por existencia de clases; armonización con PPPR y nueva arquitectura en 0.3/0.6/R5.1. |
| F17BIS-05 `NADR_05_Real_Context_Resolution.md` `3727afba43c4e621093d1338ab608611c53357e4` | APPROVED—FROZEN; §5 L64–80: contexto real, fallo explícito, identidad contextual, DI | Preservar garantía; contrato nativo T2 y necesidad del mecanismo a 0.3. |
| F17BIS-06 `NADR_06_Token_Estimation_Compilation_Governance.md` `4bcaf32f1b47cb6ed4a69e3d4ac0edb47dcae9b7` | PROPOSED; §5 L64–84 | Referencia de contraste, no autoridad FROZEN. PPPR-02 sí gobierna literal/activo por su sujeto. |
| F17BIS-09 `NADR_09_FSM_Event_Integrity_Compiler .md` `b4a499ed45cc80ed6de511d5af1b4d1ed9b87400` | APPROVED—FROZEN; §5 L67–82: ciclo e aislamiento artefactos compilación | Transferir a 0.4/0.5; no convertir HITO 0.2 en rediseño runtime. |
| F17BIS-16 `NADR-F17BIS-16_Cryptographic_Identity_Semantics_&_Chaining.md` `123deb76fdfb3b4111b269f09f30a8cbff0eb202` | FROZEN; §5 L69–97: identidades por propósito, baseline/oráculo, no colapsar dimensiones | No equiparar identidad de oráculo con AST productivo; DC-F, 0.4/0.6. |
| F17BIS-11 `NADR_11_Composition_Root_Hexagonal_Boundaries.md` `e193f80a41cc0a2d265e4d16231a70a820c4601a` | DRAFT en el árbol consultado; §5 L78–107 | Contraste, no regla congelada. El alcance y ENGINEERING_PRINCIPLES sí exigen ruta única y fronteras explícitas. |

En conjunto con PPPR-01/02/04 (§7.13), no se identifica una prohibición de consumir capacidades de más de un proveedor bajo un contrato lógico único. Esto no constituye permiso para ensemble rutinario ni sustitución automática, prohibidos por la disposición ratificada §17.43. Los sujetos históricos de evaluación/oráculo, F18, contradicciones o dependencias normativas transversales y sucesión se mantienen en 0.6/R5.1. No se reinterpretan obligaciones como prescripción de implementación.

### 7.16 Matriz final de capacidades y límites (sin diseño)

| Capacidad | Reutilización/delegación candidata | Límite o condición |
|---|---|---|
| Identidad de documento, artefacto, evidencia y validación | General, existente parcialmente | Separar identidad semántica y generación; no inferir calidad de hash. |
| Modalidad, layout y reconocimiento especializado | Delegar a proveedor/perfil acreditado; E3 prioridad condicionada, E1 alternativa y reconocimiento focal candidato | No usar presencia de texto/score como oráculo; alcance OCR general y selección regional NOT_RUN. |
| Texto, spans, tipos y protección | Capacidad transversal, conservar evidencia nativa y fronteras relevantes | No obligar bbox inexistente, ni aplanar o reclasificar sin fundamento. |
| Orden, continuidad, propiedad, asociación | Aprovechar capacidades del proveedor, resolver por única autoridad lógica | No doble sutura, heurística por PDF ni segundo extractor; conflictos no resueltos como limitación. |
| Normalización | Reutilizar sólo transformaciones justificadas y conservadoras | No NFKC indiferenciada ni doble normalización. |
| Geometría y custodia | Reutilizar pairing físico, validación, activos direccionados por contenido; considerar extensión verificada del proveedor | Formatos y preservación física a 0.5; no equiparar JPEG/PNG ni caja de bloque con fórmula. |
| Perfil, jerarquía y contexto | Mantener garantías hoy consumidas por G3/G5; evaluar simplificación | G5 requiere perfil; no nivel inventado ni falso contexto. |
| Composición de reconocedores | DC-G: fronteras soportadas, selección explícita por capacidad, una autoridad | E1 regional confirmado, E3 reemplazo público no acreditado, integración, costo, cobertura y adjudicación no verificables. |
| Evaluación científica y aceptación | Garantía transversal independiente | Criterios prospectivos, evidencia atribuible, no adopción si la adaptación no es proporcionada o falla utilidad/calidad. |

El cierre no prescribe AST sucesor, DTO, registro general de plugins, detector, modo de render, nuevo pipeline, número de proveedores ni experimentos. Se mantiene YAGNI: sólo capacidades justificadas por evidencia y objetivo. La modularidad no equivale a obligación de construir la alternativa C (distribución previa). La alternativa B (reconocimiento regional posterior) conserva menor intervención potencial pero duplicación focal y riesgo de omisiones; ninguna tiene rendimiento/fidelidad acreditados.

## 8. Consumidores indexados y testigos existentes

Grafo base `8abc38cfae526fd5b748ab985d53d1807d2304d6`, compatible en código productivo con baseline según contraste 0.1. Se reabrieron los seis archivos y se consultó `graph_edges.csv`. 610 módulos, 5121 símbolos, 7595 conexiones resueltas, 8869 llamadas no resueltas, 1405 sitios dinámicos/efecto: no es censo completo de ejecución. Inventario dirigido actual:

| Símbolo | Llamadas indexadas / archivos | Reconciliación |
|---|---|---|
| `FlatASTBuilder.build` | 5 / 3 | No incluye `mapper.build()` en factory L240; conexión resuelta directamente por instanciación |
| `CrossPageNormalizer.execute` | 1 / 1 | Constructor de AST |
| `resolve_strategy` | 1 / 1 | Constructor de AST |
| `compute_ast_hash` | 50 / 18 | OCR, registry, contexto, runtime, orquestador, testigos; aún no todo consumidor reconciliado |
| `ASTRegistry.get_verified_document_ast` | 8 / 2 | Tests directos; OCR/engine/G5 con DI o dispatch requieren lectura directa |
| `find_explicit_math_spans` | 4 / 3 | G5, protector y tests |

Testigos leídos sin ejecución: `tests/unit/test_pppr_g2_physical_provenance.py` L57–140 (dimensiones reales, normalizados, regiones múltiples, pairing tras merge); `test_pppr_g2_semantic_identity.py` L33–118 (orden, jerarquía, Unicode, nivel Draft); `test_b024_explicit_math_spans.py` L18–50 y `tests/integration/test_b024_g3_g5_math_roundtrip.py` L18–27 (máscara/restauración/render de delimitadores). No acreditan extracción de MinerU ni fidelidad de T2, ni sustituyen verificación de PDF final.

## 9. Registro de evidencia forense

Los IDs quedan estables para incrementos siguientes. P1: impacto material en capacidad de producto o frontera crítica; P2: observación/limitación/transferencia de relevancia delimitada, sin afirmar defecto demostrado. Clasificación de cierre revisada por alcance: P1 cuando compromete capacidad científica/representacional o frontera crítica; P2 para inventario, contraste o incertidumbre acotada. Ninguna evidencia demuestra P0 ejecutado. Las 42 filas previas se preservan literalmente; el significado y límites se precisan en las secciones de reconciliación. No se reclasifican matrices experimentales.

| ID | Severidad | Observed / fuente fija | Required / Decision / consecuencia |
|---|---|---|---|
| E-0.2-001 | P2 | MinerU release tag y dependencia DocVortex, versiones workers, §4.2 | Fijar versión y configuración efectiva; rango no es lock. |
| E-0.2-002 | P2 | SDK local, alias ocr_mode/parse_mode y default auto, §5.1 | Adaptador específico; no adoptar default ni servidor por inercia; GAP-0.1-01 heredado. |
| E-0.2-003 | P2 | Basic medium: MFR, tabla, OCR según modo, assets; window.py L188–319,529–649 | Delimitar capacidades utilizadas; no atribuir VLM por flag. |
| E-0.2-004 | P1 | DocVortex schema L342–392,464–536,652–738: spans, títulos, relaciones, bbox bloque | Richness necesaria no cabe intacta en contrato actual; GAP-0.2-02. |
| E-0.2-005 | P1 | 7 N / 13p / 154 bloques / 114 spans; 0 bbox span; 104/104 hashes | No prometer anclaje físico fino ni equivalencia científica; DQ-A. |
| E-0.2-006 | P2 | P/S bytes idénticos; otros 5 difieren sólo por 34 image_path existentes; Structured Content sin dicts equation_inline | N+activos y fuente física; no elegir Markdown/flatten como autoridad. |
| E-0.2-007 | P1 | D06 sub-PDF local consecutivo, folios no consecutivos; D01/D06 flags, §17.43 | No confundir continuidad ni full_document con original; DC-A/D. |
| E-0.2-008 | P1 | D06 chart parent 6/caption 7 y bbox del conjunto; clasificación/omisión históricas | Propiedad no demostrada por tipo; DC-E, DQ-A. |
| E-0.2-009 | P1 | Mapper L187–214,226–240 y Draft: cadenas, metadatos omitidos, defaults | Pérdida representacional demostrable; GAP-02. |
| E-0.2-010 | P1 | builder L24–44,66,139–143: CAPTION mapeado, factory ausente | Inconsistencia local alcanzable al recibir CAPTION; GAP-01. |
| E-0.2-011 | P1 | builder L118–137, Draft sin semantic_origin, default PDF_TEXT | No afirmar OCR como texto digital; GAP-02. |
| E-0.2-012 | P1 | builder L154–177 y enums vs schema título 1/2–6; contextual_plan/G5 UNKNOWN | Jerarquía relativa requiere correspondencia acreditada; GAP-02, DC-C. |
| E-0.2-013 | P1 | cross_page.py L29–48,53–68,73–101: fusión y dehyphenation, sin mapa fragmento | Evitar duplicación y corrupción de continuidad; GAP-02, DC-D. |
| E-0.2-014 | P2 | validator L19–69, domain get_page L192–196 | No demuestra completitud de página ni relaciones; DC-A. |
| E-0.2-015 | P1 | strategy L8–25, manifest L30–72: tipo gobierna preserve/partial | Revisar política ante objetos protegidos y prosa; DC-B/E. |
| E-0.2-016 | P1 | explicit_math, latex_sanitizer, sync_bridge L150–224, G5 render L64–75 | Protección de delimitadores no reconocimiento; preservar fronteras nativas; DC-B, 0.3/0.5. |
| E-0.2-017 | P2 | hash V2 + registry L84–135,150–202 | Conservar garantías y distinguir identidad de generación, sin rediseño aún; DC-F. |
| E-0.2-018 | P1 | manifest L75–143 y result_contract; AST de entrada como universo de cobertura | No detecta omisiones anteriores; DQ-A y condición no adopción. |
| E-0.2-019 | P2 | Grafo, DI, router/context y tests §8; DNL no demostrada como etapa integral OCR | Completar reconciliación, no inferir código muerto. |
| E-0.2-020 | P2 | DocVortex pages.py elimina señales privadas; SDK base.py omite image_base64 en JSON PDF | N posprocesado no oráculo; acreditar custodia suficiente sin duplicar autoridad; DQ-B. |

### 9.1 Evidencias añadidas — segundo incremento (IDs estables)

| ID | Severidad | Observed / fuente exacta | Required / Decision / consecuencia |
|---|---|---|---|
| E-0.2-021 | P1 | M `pipeline.py` L57–70; `window.py` L188–319,404–468; `text/content.py` L557–655: TXT usa layout/MFR y post-OCR selectivo; OCR+medium rec general de spans seleccionados. | Perfil global ≠ método individual. No inventar origen PDF_TEXT/OCR por unidad. GAP-02/DC-A. |
| E-0.2-022 | P1 | M `text/models.py` L12–30, `text/content.py` L108–148,402–437,459–483; `normalization.py` L99–118,121–177: span privado bbox/score → string delimitado → spans públicos. | Preservar tipado/orden y declarar anclaje desconocido; no equiparar segmento nativo con unidad matemática física. GAP-02/DC-B/DQ-B. |
| E-0.2-023 | P1 | M `text/native.py` L387–452; `text/content.py` L242–261: span se consume una vez por orden y solapamiento >0.5. | Unicidad de consumo no acredita propiedad; no trasladar etiqueta a política de exclusión automáticamente. GAP-02/DC-E. |
| E-0.2-024 | P1 | M `ocr.py` L189–267 y `text/content.py` L357–399,418–424; `text/native.py` L896–965; `normalization.py` L155–175: filtro de OCR, fallback, PUA→espacio, descarte de bloques vacíos/sin geometría útil. | Controles/detección proporcionados; diagnóstico de incertidumbre y omisiones; no inferir defectos específicos sin evidencia. DQ-A, no adopción. |
| E-0.2-025 | P1 | M `tables.py` L131–200,203–359,898–947; `window.py` L428–462: aceptación HTML nativo TXT, consumo de fórmulas/texto por propiedad geométrica (texto ≥0.9); fallback modelado interno. | Interior de tabla protegido no autoriza exclusión de prosa; no exigir AST tabular ni atribuir pérdida observada sin testigo. GAP-02/DC-E. |
| E-0.2-026 | P1 | D `document/pdf/visuals.py` L25–50,128–179,202–231: colapsa image_block si presente, umbral 0.8; recorta/rota y codifica JPEG. M `window.py` L595–601 llama esta ruta. | Activo derivado ≠ fuente física; conservar custodia, verificar suficiencia y límites; no afirmar que rama condicional explica D06. DC-E/DQ-B/0.5. |
| E-0.2-027 | P1 | D `postprocess/visual.py` L81–110,358–486,489–598 y `page_blocks.py` L182–216: fallback text→caption; selección de un padre, agrupación body/hijos, unmatched→text. | Asociación nativa útil pero no autoridad universal de propiedad; D06 colectivo como falsador ya registrado. GAP-02/DC-E. |
| E-0.2-028 | P2 | D `postprocess/page_blocks.py` L66–110 asigna doc_title=1, paragraph_title default 2 y rango 2..6; `content/inline.py` L13–45 fusiona texto de igual estilo y enlaces de igual URL. | Nivel emitido y frontera de span no acreditan nivel físico ni átomo. No inventar equivalencia H1–H3. DC-C/B. |
| E-0.2-029 | P1 | D `foundation/_text.py` L49–150 y `content/normalization.py` L62–185: joins, guiones, transformación whitelist de texto visible; payload fórmula/código protegido según tipo. | Evitar segunda normalización indistinta, conservar transformación y límites; ni normalizador proveedor ni propio son oráculo. DC-D/B. |
| E-0.2-030 | P1 | E1/E4 D06 recotejo §7.8, 120/120 artefactos; E4 2 TextItems con charspan/prov múltiple, E1 53 crop_blocks con bbox/estado/raw. | Abstracción por capacidades heterogéneas, no mínimo común denominador; mantener referencias nativas específicas. GAP-02/DC-A/B/E. |
| E-0.2-031 | P1 | P `docling_provider.py` L81–135,172–194: sólo provs[0], BOTTOMLEFT no convertido, reparación 0.01, TextItem→string, relaciones vacías. | Incompatibilidad estática con geometría/procedencia E4, no habilitar adaptador actual sin sucesión; Docling no construible por factory productiva. GAP-02/DC-A. |
| E-0.2-032 | P2 | P censo de llamadas §7.9, `pipeline_factory.py` L81–97,176–245, `orchestrator.py` L115–184, `candidate_generator.py` L70–96, `plan_context_contract.py` L18–33. | Distinguir garantías productivas de herramientas/legacy, conservar comparabilidad; no retirar código por ausencia de arista; completar DQ-C/0.6. |

M = MinerU commit `57fd9d073d0b14e3b15d6d203089fc96191ca149`; D = DocVortex commit `ed94b092fcd73ce23f460932aaf442c1622f852c`; P = Traductor baseline `887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5`. Rige §2: Required es obligación de producto, Decision es ratificación existente o candidato pendiente, nunca diseño aprobado. Las severidades clasifican impacto potencial material de la evidencia de frontera; no son calificaciones experimentales ni tasas de errores.

### 9.2 Evidencias añadidas — tercer incremento (IDs estables)

| ID | Severidad | Observed (fuente) | Required / Decision (candidato, no diseño) |
|---|---|---|---|
| E-0.2-033 | P1 | E1 sdk-v1.0.4, docs L49–72, prompts.py, dialects.py L154–167/262–269, client.py L128–229: reconocimiento regional independiente, contrato/prompt y retry específicos | Atribuir región e intento, no asumir exactitud por respuesta; DC-G/DQ-D |
| E-0.2-034 | P2 | M SDK L52–89, analyze.py L85–92, hybrid.py L422–527: backend retorna ModelJson pero SDK descarta; atómicos sin inyección pública observada | No confundir accesibilidad con contrato estable; DC-G |
| E-0.2-035 | P1 | Informe §§17.37/42/43: ventajas complementarias, 42 reconocimientos/11 skips, tiempos históricos; composición NOT_RUN | No adjudicar por discrepancia/score ni asumir ventajas aisladas; DQ-A/D, DC-G |
| E-0.2-036 | P1 | D analyzers/pdf.py L57–164 y inline/materialize.py L430–504/521–534; M text/content.py L655 | Evidencia de estilo/link/script se materializa en spans; conservar distinción semántica sin imponer datos internos; DC-B/E |
| E-0.2-037 | P1 | D pages.py L27–45/82–112, paragraphs.py L42–140/317–319, layout.py L57–111; M pipeline.py L147–164 | Geometría acreditable según extensión y mapping, no por bbox supuesto; continuidad no infalible; DC-A/D |
| E-0.2-038 | P1 | P mapper/builder/cross_page L54–67: regiones concatenadas, único native ID/origen, min confidence | Linaje por productor/fragmento no preservado suficientemente; GAP-02, DC-A/F/G |
| E-0.2-039 | P1 | P hashing L1–10/40–65, registry L84–106/150–201, test identidad L59–66 | Separar identidad semántica, integridad de artefacto y procedencia; DC-F |
| E-0.2-040 | P1 | P profiling L29–75/110–169, test físico L57–115/224–263 | Conservar correspondencia regional y tratamiento de incertidumbre; DC-A, 0.5 |
| E-0.2-041 | P1 | P enricher L39–58, contextual_plan L35–85, semantic_chunking L130–165/193–213, rendering mapper L15–62 | Jerarquía/tipo afectan planificación y G5; no confundir proxy 1:N con geometría completa; DC-B/C/E |
| E-0.2-042 | P1 | PPPR01/02/04 §5 cotejados por sujeto, §8 metodología HITO | Mantener garantías sin importar implementaciones ni reglas ajenas; reconciliar normas históricas en 0.6/R5.1; no declarar cierre científico |

E1 = OpenBMB/MiniCPM-OCR SDK1.0.4 commit `f7d893a8d2e6e3887cfcabe4613b19f19e6694a9`. P/M/D conservan el significado previo. E-033…035 documentan la consulta de composición anterior, recotejada contra fronteras y disposiciones del presente HITO; las otras siete añaden lectura directa de este incremento. No se modificaron IDs previos.


### 9.3 Evidencias añadidas — cierre (IDs estables)

| ID | Severidad | Observed / fuente fija | Required / Decision / consecuencia |
|---|---|---|---|
| E-0.2-043 | P2 | Grafo SHA/CRC cotejado; 665 aristas/105 archivos (118/27 no-test, 547/78 test); 29 módulos propios; búsqueda GitHub 9/9 incompleta; §7.14/apéndice A. | Censo de frontera y no prueba de ausencia global. Cerrar DQ-C estática, transferir usos externos/dinámicos no verificables a 0.4/0.6. |
| E-0.2-044 | P1 | TextNormalizer L10–19/29–33 aplica NFKC; worker alternativo L392 y handlers L145–158 (bloqueo G3). | No trasladar NFKC a STEM, no declarar regresión de G3 canónico; DQ/0.3/0.4, GAP-02 por capacidad. |
| E-0.2-045 | P2 | DNL L43–137, classifier L81–160, ASTIntegrityValidator L16–80, ASTValidator L114–137, censo de símbolos §7.14. | Distinción entre normalizador, clasificador y validación; no inferir código muerto, no doble transformación. Evaluar retirada en R5.1 tras resolver dependencias. |
| E-0.2-046 | P1 | D visual JPEG (E-026), G5 RenderAssetAdapter L227–244 y image_assets L18–69: PNG/hash/ruta obligatorios. | Incompatibilidad estática de contrato, no fallo ejecutado; conservar custodia y fuente física. GAP-02/DC-E/0.5. |
| E-0.2-047 | P1 | ASTRegistry L84–135/150–202 y hashing L40–65: misma clave semántica admite sólo artefacto idéntico; metadata diferente puede provocar conflicto. | No-clobber necesario; separar generaciones y procedencia configurable. GAP-02/DC-F/0.4. |
| E-0.2-048 | P1 | G5 RenderGeometryAdapter L183–224; service L103–135 y mapper L38–62. Servicio actual invoca con [node], advierte geometría no verificable. | No atribuir defecto 1:N al servicio actual; conservar correspondencia regional y control de imágenes. DC-A/E/0.5. |
| E-0.2-049 | P2 | Históricos 01/02/03/04/05/06/09/11/16 §5, estados y blobs §7.15; PPPR-01/02/04 §7.13. | Contrato lógico único, pureza/identidad/validación por sujeto; no importar DRAFT/PROPOSED ni declarar sucesión. 0.6/R5.1. |
| E-0.2-050 | P2 | Censo reconciliado: Tesseract L26–36 no produce páginas, benchmark factory L68–78, OracleValidityContract L20–22, diferencias de mappers E-032; §7.16. | No confundir declaración de capacidades con proveedor soportado; no recalificar referencias ni activar alternativas por inercia. 0.6/R5.1. |

## 10. Gaps reconciliados (no tareas aprobadas)

| ID | Tipo | Evidencia | Descripción y alcance | Destino |
|---|---|---|---|---|
| GAP-0.2-01 | P1 LOCAL | E-010 | Contradicción interna CAPTION→PayloadRegistry. La construcción falla si recibe el tipo mapeado; no se ha ejecutado integración ni se afirma frecuencia de aparición en PyMuPDF. Incompatible con la capacidad objetivo de captions pertinentes. | R5.1 decisión de representación y reglas; R5.2 sólo por plan aprobado. No reparación aislada ahora. |
| GAP-0.2-02 | P1 CROSS-CUTTING | E-004/009/011/012/013/016/018/020/021–031 | Insuficiencia de la cadena actual para transportar sin pérdida las dimensiones necesarias de N y de proveedores alternativos (spans, asociaciones, identidad/origen, niveles, fronteras y evidencia). No es afirmación de que la antigua ruta incumpliera retrospectivamente todo el Scope nuevo ni de que una integración ya haya fallado. | 0.2 reconciliación → 0.3/0.5/0.6 fronteras → R5.1 decisión y sucesión normativa. |

El tercer incremento añade E-038/041 como soporte de GAP-0.2-02; el cierre incorpora E-044/046/047/048 como limitaciones de frontera (sin afirmar que la ruta vigente ejecute NFKC en G3, JPEG o multiproveedor). Pérdida de linaje y proyección parcial relevantes si la representación futura incorpora productores heterogéneos. No se abre otro GAP por una composición hipotética que no forma parte de la ruta vigente. GAP-0.1-01 permanece heredado: admisión explícita por fiabilidad de capa/perfiles, no se duplica aquí. No se abre un gap por cada campo o cada falsador histórico sin demostrar una obligación material distinta. El criterio de no adopción sigue abierto y no se cierra con los gaps de software.

## 11. Decision Candidates / Deferred Questions (no diseño aprobado)

| ID | Evidencias | Pregunta o decisión pendiente | Destino |
|---|---|---|---|
| DC-0.2-A | E-002/007/011/014/040/048 | ¿Cómo expresar página/origen/modalidad, regiones verificadas y ausencia de geometría preservando índice de fuente original? | R5.1, GAP-0.1-01 y GAP-0.2-02 |
| DC-0.2-B | E-004/006/009/015/016 | ¿Qué mínima representación de spans y unidades protegidas conserva capacidades útiles sin convertir el esquema de un proveedor en dominio? | 0.2/0.3/0.5 → R5.1 |
| DC-0.2-C | E-004/012 | ¿Cómo mantener función documental y nivel acreditado, sin inventar título ni jerarquía y sin excluir prosa traducible? | 0.2/0.5 → R5.1 |
| DC-0.2-D | E-007/013 | ¿Qué responsabilidad de continuidad puede delegarse y cuál requiere control? ¿Cómo conservar fragmentos, evitar doble sutura y tratar conflictos? | 0.2 → R5.1 |
| DC-0.2-E | E-008/010/015 | ¿Cómo preservar activos y asociaciones de conjuntos, notas/captions y propiedad de prosa sin diseñar un segundo extractor? | 0.2/0.5 → R5.1 |
| DC-0.2-F | E-017/018 | ¿Qué identidad semántica, de artefacto y generación debe suceder o conservarse al cambiar proveedor/representación? | 0.4/0.6 → R5.1 |
| DQ-0.2-A | E-005/007/008/018 | ¿Es viable acreditar controles de alteraciones silenciosas y cobertura bidireccional con adaptación proporcionada, en particular OCR sin capa fiable? No existe solución general demostrada. | 0.2/0.6 → decisión R5.1; validación posterior autorizada; no adopción si insuficiente |
| DQ-0.2-B | E-006/020 | ¿Qué evidencia nativa, activos y metadata son suficientes para reconstrucción y recuperación? ¿Es necesario algún dato interno descartado y accesible por interfaz soportada? | 0.2/0.4/0.5 → R5.1 |
| DQ-0.2-C | E-019/032/043–050 | RESUELTA en el mandato estático delimitado: censo de productores/consumidores relevantes y límites en §7.14/apéndice A; no prueba exhaustiva de uso dinámico. | Cierre 0.2; residual externo/dispatch/ejecución NO VERIFICABLE, transferido a 0.4/0.6 y R5.1 |
| DC-0.2-G | E-033/034/035/038 | ¿Es proporcionado admitir perfiles compuestos de capacidades especializadas bajo una sola autoridad lógica, por interfaces soportadas, con asignación explícita y sin ensemble/fallback rutinarios? Comparar A/B/C de §7.10 con no adopción; no diseñar plugin general ni fork por anticipado. | 0.4/0.6 → R5.1 |
| DQ-0.2-D | E-033/035/036/037/038 | ¿Cómo acreditar elegibilidad de regiones, cobertura, adjudicación científica y recursos de una composición focal o previa sin construir otro extractor? API regional confirmada; beneficios, aceptación, compatibilidad exacta y coste NOT_RUN. | 0.4/0.6 y R5.1; posible validación prospectiva separadamente autorizada |

## 12. Hipótesis de auditoría y estado

| Hipótesis | Estado | Fundamento |
|---|---|---|
| H-A: sustituir únicamente el provider conserva las dimensiones nativas necesarias | RECHAZADA | E-004/009/011/012/013 |
| H-B: Structured Content o Markdown equivalen a N para preservar spans | RECHAZADA | E-005/006; proyección pierde estructura tipada |
| H-C: bbox de bloque e inline type acreditan anclaje individual y exactitud | RECHAZADA | E-005/008/020 |
| H-D: continuidad nativa resuelve toda necesidad de normalización | RECHAZADA en sentido universal | E-007/013; relación incorrecta ya observada. Alcance útil concreto candidato DC-D para R5.1 |
| H-E: garantías actuales de identidad y cobertura son reutilizables a nivel de capacidad | CONFIRMADA en alcance estático | E-017/018; no decide código/preimage final |
| H-F: basta máscara literal para detectar error científico | RECHAZADA | E-016/018 y falsadores históricos |
| H-G: perfil y DNL son prescindibles sin afectar consumidores | RECHAZADA como proposición conjunta sobre la ruta actual; dependencia futura NO VERIFICABLE | G5 exige perfil hoy (HITO 0.1). DNL integral no aparece como etapa OCR; censo focal de usos §7.9. La retirada global y necesidad futura son NO VERIFICABLES en el mandato estático; DQ-C resuelta en su perímetro, residual a 0.4/0.5/0.6. No se deducen de ausencia de aristas. |
| H-H: adaptación proporcionada generalizable al alcance OCR | NO VERIFICABLE con evidencia actual | §17.43, DQ-A; no forzar solución; decisión R5.1 y validación prospectiva autorizada, no bloquea cierre estático |
| H-I: E1 puede consumir una región sin ejecutar el layout y SDK documental completos | CONFIRMADA por contrato público | E-033, no prueba de ejecución de E3→E1 |
| H-J: la API pública de E3 Basic expone sustitución arbitraria del reconocedor o layout externo | RECHAZADA para las firmas públicas inspeccionadas | E-034; no niega composición por adaptaciones internas o APIs de componentes independientes |
| H-K: la combinación hereda todas las ventajas de ambos y mejora coste/calidad | NO VERIFICABLE | E-035, DQ-D; no se ejecutó ni se acredita decisión |

## 13. Reconciliación con HITO 0.1 y fases anteriores

- DC-0.1-A / GAP-0.1-01: SDK admite elección explícita; falta política acreditada de admisión. Reutilizar referencia, no cerrar por existencia de parámetro. DQ-0.1-B: evidencia nueva de N, pérdida por mapper, limitación de bbox y productores principales; censo de frontera reconciliado en §7.14, suficiencia futura transferida. DC-0.1-C: protección nativa vs guardas, seguir a 0.5. DQ-0.1-E: no afirmar perfil redundante, G5 es consumidor obligatorio actual. DQ-0.1-D/G corresponden principalmente a 0.3/0.4 y 0.6; DC-0.1-F a 0.6. No alterar HITO congelado.
- PPPR.0.3 GAP-0.3-01/02 históricos: V2 incluye jerarquía y NFC conservador; delimitar corrección del mecanismo, no recalificar ni resolver register histórico. PPPR Gate6 sigue suspendido, PR95 no integrado, DF01/DF02/issue34 preservados. 
- Investigación §17.43: prioridad condicionada E3 dual y T2, D06 no pure scan, no ensemble ni fallback automático, preservar N y fuente física; no reabrir selección. Las observaciones de 0.2 amplían entendimiento estático del contrato y ratifican límites, no modifican adjudicación científica ni matrices históricas.
- Upstream ofrece render PDF en DocVortex/MinerU (referencia `docs/en/reference/output_files.md` del tag). Constituye candidato de investigación 0.5, no evidencia de reconstrucción conforme ni elección de sustituto de G5. Licencia MinerU exacta `LICENSE.md`: Apache 2.0 con términos adicionales, no declarar Apache puro ni suficiencia de redistribución; licencias de modelos/activos/dependencias y configuración de instalación a 0.6.

- Nuevo candidato DC-G compatible con PROJECT_SCOPE v2.1.0, sin obligación de ofrecer mezcla arbitraria de proveedores. No reabrir 0.1 ni modificar evidencia FROZEN. La prioridad E3 y E1 alternativa conservan su autoridad; si R5.1 modifica disposición se requiere decisión explícita fundada del owner y validación posterior. El usuario pidió continuar investigación, no aprobar perfil híbrido.

## 14. Cierre del mandato y transferencias explícitas

La auditoría forense estática no debe transformarse en una investigación indefinida. La decisión de suficiencia se limita a las interfaces y funciones relevantes al mandato 0.2; no a la corrección de todo código ni a cada algoritmo upstream. Inventario reproducible §7.14 y apéndice A: módulos propios 29/29 y consumidores externos no-test indexados 27/27 contrastados focalmente, incluyendo cuerpos pertinentes, no todos los caminos de ejecución; 78 tests indexados, sólo testigos expresamente señalados contrastados, ninguno ejecutado. El conjunto de productores/consumidores adicionales conocidos (parser, dominio, G5/normalización/contexto/identidad) consta en §§4–8. Fuentes exactas y límites explicitados.

| Elemento no verificable en este mandato | Razón | Destino y condición |
|---|---|---|
| Usos de atributos fuera de módulos examinados, reflexión, DI/launchers externos y dispatch no resuelto | Búsqueda global incompleta, grafo estático no modela todo runtime; no acceso a workspace host | 0.4/0.6: reconciliar si una decisión de retirada o configuración depende de ello; no declarar código muerto. |
| Todos los tests indexados y paths internos excepcionales | Censo de referencias no equivale a ejecución, lectura focal no cubre toda suite; mandato de representación, no certificación integral | 0.6 y R5.2/3: establecer testigos por obligación antes de cambios; CI histórico no valida E3/E1. |
| Pesos, inferencia interna neuronal, Rust/PDFium, equivalencia de versión instalada y uso de recursos | No se requiere inspección integral de cada implementación de tercero para delimitar contrato; host no accesible, no experimento autorizado | 0.4/0.6 y validación posterior: identificar versiones, licencias, offline, recursos y configuración efectiva; estudiar sólo frontera necesaria si se decide usarla. |
| Cobertura física, errores silenciosos, modalidad general, exactitud matemática, asociación completa | N y controles internos no son evidencia independiente suficiente; R0–R4.5 cerrada con limitaciones | DQ-A, 0.6/R5.1; criterios prospectivos, pruebas separadas autorizadas, no adopción o alcance limitado si insuficiente. |
| Elegibilidad, selección y adjudicación híbrida, coste/beneficio de B/C, suficiencia de fronteras públicas | No se ejecutó composición; detección previa y reconocimiento no son automáticamente sustituibles | DC-G/DQ-D, 0.4/0.6/R5.1; no perfil híbrido aprobado ni fork. |
| Planificación nativa T2, protección/restauración, límites y contexto efectivos | Fuera del mandato 0.2 tras identificar frontera | 0.3 → R5.1; no aplicar JSON/G3 ni tokenizer actual a T2 por defecto. |
| Identidad de generación, concurrencia, publicación durable, recuperación | Requisitos identificados, runtime no auditado íntegramente | 0.4 → R5.1; no diseñar clave nueva ni levantar rechazo de conflicto. |
| G5, activos y reconstrucción, perfil, render nativo | Frontera examinada, resultado PDF no evaluado | 0.5 → R5.1; preservar obligaciones y decidir mecanismo con evidencia. |
| Dependencias normativas transversales restantes, licencias y sucesión | Cotejo focal por sujeto no es reemplazo de la gobernanza histórica | 0.6 y R5.1, ADR Maestro/NADR según autoridad; no importar DRAFT/PROPOSED. |

DQ-C queda RESUELTA para el mandato estático delimitado. Los residuos no verificables no impiden concluir que las capacidades y restricciones principales están identificadas; sí impiden aprobar retirada de componentes, adopción de proveedor, composición híbrida o conformidad científica. No se fuerza su resolución por especulación. Se corrige referencia editorial DC-A a GAP-0.1-01 y GAP-0.2-02 (no existe GAP-0.1-02 en 0.1 FROZEN). Las evidencias anteriores mantienen los IDs y textos íntegros. Se mantiene la clasificación de dos gaps propios P1, no se duplica el heredado. H-A/B/C/D/F/J RECHAZADAS; H-E/I CONFIRMADAS en alcance; H-G rechazada en su proposición conjunta actual y necesidad futura NO VERIFICABLE; H-H/K NO VERIFICABLES con destino. Cero hipótesis abiertas dentro del mandato estático.

## 15. Control metodológico §8 y declaración de cierre

| Criterio | Resultado de revisión local |
|---|---|
| Metadata y changelog | Completos; preimagen v0.3.0 identificada y v1.0.0 fechada. |
| Límite epistemológico | §2, §14; no pruebas de ejecución, ni inventario exhaustivo global. |
| Alcance auditado y 100% del perímetro delimitado | 29/29 módulos propios y 27/27 consumidores no-test indexados contrastados focalmente; apéndice A, testigos y productores/consumidores adicionales en §§4–8. Resto no verificable motivado §14, sin fingir cobertura de todo repositorio. |
| Fuentes listadas | Commit P, historial, upstream, hashes de artefactos y RAR, rangos; §4 y registros. |
| IDs y severidad | 50 filas E consecutivas (42 anteriores preservadas + 8 nuevas); todos P1/P2; dos GAP con evidencia y destino. |
| Observed / Required / Decision | §§2,6,7,9,11; diferenciar incompatibilidad demostrada de ejecución y candidato de decisión. |
| Hipótesis | 11 terminales, cero abiertas; límites y destinos §12/14. |
| Contradicciones previas | HITO 0.1 intacto; PPPR y R4.5 reconciliados, referencia GAP errónea corregida, perfil G5 y proxy 1:N delimitados. Sin nuevas contradicciones no documentadas dentro del mandato. |
| Gobernanza y pendientes | PROJECT_SCOPE v2.1.0 autorizado en PR99 aún abierto; metodologías FROZEN, B+C y §17.43 intactos; no sucesión automática. DQ/ DC trasladadas con razón y destino. |
| Resumen ejecutivo y siguiente paso | §1; 0.3 una vez revisado el cierre local, sin arrancar en este acto. |
| Declaración de suficiencia | Emitida sólo para mandato forense estático delimitado. NO certifica producto, ejecución, cobertura científica ni solución definitiva. |

**Dictamen Board:** FROZEN v1.0.0 local, favorable al cierre del HITO 0.2 en su alcance forense, con limitaciones y transferencias explícitas. Este congelamiento documental no es una revisión independiente formal ni una integración de GitHub. Se preserva íntegramente el HITO 0.1. No se aprueba ningún perfil compuesto, representación, algoritmo, cambio productivo, test, experimento, instalación, merge ni nuevo proveedor. Se recomienda continuar con HITO 0.3 — Planificación lingüística e inferencia, tras revisión del owner; estudiar Index-Translate y llama.cpp exactos y las fronteras de protección/planificación, no implementar.

**Estado final:** R5.0 IN_PROGRESS; 0.1 FROZEN en PR99 abierto, 0.2 FROZEN local pendiente de incorporación, 0.3–0.6 NOT_RUN. R5.1–R5.5 NOT_RUN. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED. No mutaciones de GitHub ni ejecución de modelos/tests. PR99 sigue sin merge. La aprobación científica y operativa futura no se presume.

## Apéndice A — Inventario reproducible de frontera

Se enumeran los módulos del grafo por alcance, no toda la base de código. Cotejo focal significa que se consultó el código exacto relevante al mandato (incluye incrementos anteriores); no que se verificó cada función, prueba o rama. Los 78 tests se listan como referencias, sin promesa de lectura completa ni de cobertura ejecutada. Los consumidores adicionales que no forman parte de esta consulta del grafo constan en §§4–8 y 14.

### A.1 Módulos propios (29)

- `core/ast/__init__.py` — contraste focal.
- `core/ast/builder.py` — contraste focal.
- `core/ast/cross_page.py` — contraste focal.
- `core/ast/enums.py` — contraste focal.
- `core/ast/grouper.py` — contraste focal.
- `core/ast/hashing.py` — contraste focal.
- `core/ast/models.py` — contraste focal.
- `core/ast/registry.py` — contraste focal.
- `core/ast/segmenter.py` — contraste focal.
- `core/ast/strategy.py` — contraste focal.
- `core/ast/validator.py` — contraste focal.
- `core/layout/classification.py` — contraste focal.
- `core/layout/models.py` — contraste focal.
- `core/layout/validator.py` — contraste focal.
- `core/normalization/base.py` — contraste focal.
- `core/normalization/bootstrap.py` — contraste focal.
- `core/normalization/classifier.py` — contraste focal.
- `core/normalization/enrichers/context_enricher.py` — contraste focal.
- `core/normalization/explicit_math.py` — contraste focal.
- `core/normalization/fixers/asset_placeholder.py` — contraste focal.
- `core/normalization/fixers/math_pipeline.py` — contraste focal.
- `core/normalization/fixers/paragraph_normalizer.py` — contraste focal.
- `core/normalization/html_decoder.py` — contraste focal.
- `core/normalization/latex_sanitizer.py` — contraste focal.
- `core/normalization/normalizer.py` — contraste focal.
- `core/normalization/pipeline.py` — contraste focal.
- `core/normalization/registry.py` — contraste focal.
- `core/normalization/unicode.py` — contraste focal.
- `core/normalization/validators/ast_integrity.py` — contraste focal.

### A.2 Consumidores externos no-test indexados (27; 118 aristas)

| Archivo | Aristas | Clase de revisión |
|---|---:|---|
| `apps/benchmark/__main__.py` | 1 | Contraste focal de frontera |
| `apps/bootstrap/pipeline_factory.py` | 3 | Contraste focal de frontera |
| `apps/bootstrap/provider_factory.py` | 1 | Contraste focal de frontera |
| `apps/cli/pdf_product.py` | 2 | Contraste focal de frontera |
| `apps/compiler/__main__.py` | 1 | Contraste focal de frontera |
| `apps/llm_workers/__main__.py` | 2 | Contraste focal de frontera |
| `apps/llm_workers/dispatcher.py` | 13 | Contraste focal de frontera |
| `apps/llm_workers/sync_bridge.py` | 2 | Contraste focal de frontera |
| `apps/ocr_router/__main__.py` | 3 | Contraste focal de frontera |
| `core/benchmark/ground_truth/validity.py` | 1 | Contraste focal de frontera |
| `core/benchmark/topology/engines/zhang_shasha/indexer.py` | 2 | Contraste focal de frontera |
| `core/chunking/contextual_plan.py` | 6 | Contraste focal de frontera |
| `core/chunking/manifest_contract.py` | 3 | Contraste focal de frontera |
| `core/chunking/semantic_chunking.py` | 12 | Contraste focal de frontera |
| `core/compiler/rendering/implementations.py` | 1 | Contraste focal de frontera |
| `core/context/plan_context_contract.py` | 2 | Contraste focal de frontera |
| `core/execution/handlers.py` | 1 | Contraste focal de frontera |
| `core/pipeline/orchestrator.py` | 13 | Contraste focal de frontera |
| `infra/adapters/ast_profiling.py` | 1 | Contraste focal de frontera |
| `infra/db/profile_store.py` | 1 | Contraste focal de frontera |
| `infra/extraction/providers/docling_provider.py` | 12 | Contraste focal de frontera |
| `infra/extraction/providers/pymupdf_provider.py` | 18 | Contraste focal de frontera |
| `infra/extraction/providers/tesseract_provider.py` | 2 | Contraste focal de frontera |
| `runtime/engine.py` | 3 | Contraste focal de frontera |
| `tools/evaluation/benchmark_sync_bridge.py` | 2 | Contraste focal de frontera |
| `tools/evaluation/generate_pymupdf_candidate.py` | 5 | Contraste focal de frontera |
| `tools/evaluation/services/candidate_generator.py` | 5 | Contraste focal de frontera |

### A.3 Testigos indexados (78; 547 aristas)

Listado del grafo; estado común INDEXED / NOT_RUN. Sólo los testigos citados con rangos en §§7–8 fueron contrastados focalmente. No se presume lectura o verificación de los restantes.

- `tests/helpers/fakes.py` (4)
- `tests/integration/test_b023_raster_image_pipeline.py` (1)
- `tests/integration/test_b024_g3_g5_math_roundtrip.py` (2)
- `tests/integration/test_b025_math_visual_preservation.py` (2)
- `tests/integration/test_baseline_gt_preconditions.py` (2)
- `tests/integration/test_c3_t05_process_boundary.py` (6)
- `tests/integration/test_canonicalize_gt_hardening.py` (3)
- `tests/integration/test_chunker_snapshot.py` (4)
- `tests/integration/test_e2e_walking_skeleton.py` (1)
- `tests/integration/test_freeze_gt_curation_gate.py` (5)
- `tests/integration/test_g3_b1_policy_guardrails.py` (5)
- `tests/integration/test_g3_b2_sqlite_plan_contract.py` (8)
- `tests/integration/test_g3_b3_2_fenced_receipts.py` (4)
- `tests/integration/test_g3_b3_3a_staged_publication.py` (4)
- `tests/integration/test_g3_b3_3b_finalization.py` (4)
- `tests/integration/test_g3_b3_structured_result_contract.py` (2)
- `tests/integration/test_g3_b4_1_worker_coexistence.py` (4)
- `tests/integration/test_g3_b4_2_ocr_router_durable_plan.py` (15)
- `tests/integration/test_g3_b4_3a_engine_staging.py` (17)
- `tests/integration/test_g3_b4_3b_publication_recovery.py` (6)
- `tests/integration/test_g3_b4_4_profile_projection_assembly.py` (5)
- `tests/integration/test_g3_b4_7b_sqlite_quota_thread_owner.py` (2)
- `tests/integration/test_g3_b4_8_preserve_engine.py` (4)
- `tests/integration/test_g3_b4_9_reconciler_fencing.py` (3)
- `tests/integration/test_g3_chunk_identity_contract.py` (10)
- `tests/integration/test_g5_assembler_worker_integration.py` (7)
- `tests/integration/test_pipeline_orchestration.py` (6)
- `tests/integration/test_pppr_g2_semantic_pdf_chain.py` (3)
- `tests/integration/test_pppr_g2_semantic_registry.py` (48)
- `tests/integration/test_pppr_g4_physical_pdf.py` (2)
- `tests/integration/test_pppr_g5_recovery_integration.py` (1)
- `tests/integration/test_pymupdf_extraction_integrity.py` (3)
- `tests/integration/test_real_e2e.py` (1)
- `tests/integration/test_real_paper.py` (2)
- `tests/integration/test_regression_entry_point.py` (2)
- `tests/integration/test_translation_layer.py` (3)
- `tests/integration/test_translation_semantics.py` (2)
- `tests/integration/test_validation_integration.py` (6)
- `tests/integration/test_w06_g3_uncertain_effect_offline.py` (2)
- `tests/integration/test_w08_cli_foreground_single_generation_offline.py` (10)
- `tests/integration/test_w08_durable_context_boundary.py` (8)
- `tests/integration/test_w08_ocr_g3_context_wiring.py` (16)
- `tests/test_math_protector.py` (2)
- `tests/test_pipeline_fidelity.py` (4)
- `tests/unit/test_assembler.py` (2)
- `tests/unit/test_asset_placeholder.py` (1)
- `tests/unit/test_ast_integrity.py` (7)
- `tests/unit/test_ast_models.py` (22)
- `tests/unit/test_b023_raster_asset_contract.py` (4)
- `tests/unit/test_b024_explicit_math_spans.py` (9)
- `tests/unit/test_context_enricher.py` (17)
- `tests/unit/test_corpus_port_asymmetry.py` (2)
- `tests/unit/test_criticality_costs.py` (6)
- `tests/unit/test_criticality_verdict.py` (7)
- `tests/unit/test_dispatcher.py` (1)
- `tests/unit/test_dispatcher_validation.py` (3)
- `tests/unit/test_framing_injectivity.py` (6)
- `tests/unit/test_ground_truth_lifecycle.py` (2)
- `tests/unit/test_ground_truth_models.py` (2)
- `tests/unit/test_ground_truth_ports.py` (2)
- `tests/unit/test_ground_truth_sealed_protection.py` (2)
- `tests/unit/test_ground_truth_sealing_atomicity.py` (2)
- `tests/unit/test_ground_truth_validity.py` (4)
- `tests/unit/test_layout_validator.py` (14)
- `tests/unit/test_math_normalizer.py` (1)
- `tests/unit/test_oracle_identity.py` (6)
- `tests/unit/test_paragraph_idempotency.py` (6)
- `tests/unit/test_pipeline_fsm_emission.py` (1)
- `tests/unit/test_pppr_g2_physical_provenance.py` (34)
- `tests/unit/test_pppr_g2_semantic_identity.py` (30)
- `tests/unit/test_pppr_g4_heading_rendering.py` (16)
- `tests/unit/test_pppr_g4_image_width.py` (11)
- `tests/unit/test_prompt_builder.py` (1)
- `tests/unit/test_regression_adapter.py` (2)
- `tests/unit/test_semantic_chunker.py` (4)
- `tests/unit/test_semantic_classifier.py` (25)
- `tests/unit/test_structural_metric.py` (42)
- `tests/unit/test_zhang_shasha.py` (2)
