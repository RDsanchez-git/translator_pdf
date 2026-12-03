# HITO 0.5 — Reconstrucción y publicación PDF

## METADATA

**Estado:** FROZEN v1.0.0 (cierre forense local; incorporación sujeta a autorización independiente).
**Fecha de emisión:** 2026-12-03 ART.
**Fecha de congelamiento:** 2026-12-03 ART (local).
**Fase:** R5.0 — HITO 0.5 de pipeline_professionalization.
**Tipo de artefacto:** Forensic Discovery / Flow Audit, reconciliación de contratos de representación, activos y publicación.
**Naturaleza:** Read-only; no implementación, adopción, nueva campaña experimental ni modificación normativa.
**Baseline:** P = `fbceedb074e9f35217a86b23d4c73c81da15f27e` (PR101 MERGED); `main` = `3aee1bc0a4c1d17f4c668b46fa28745436bd0648`. Consulta directa 2026-12-03: 0 PR abiertos, rama temporal `pprof/r5-foundation-hito-04` ausente. G = `8abc38cfae526fd5b748ab985d53d1807d2304d6` (grafo del owner).
**Ubicación futura candidata:** `docs/architecture/adr/pipeline_professionalization/00-foundation/HITO_0.5_RECONSTRUCCION_PUBLICACION_PDF.md`; no se crea en Git en esta intervención.
**Evidencia Forense Vinculante:** Scope v2.1.0, Engineering Principles, metodología general y especializada, continuidad V7 §2–4, HITOs 0.1–0.4 FROZEN integrados (PR99/100/101), informe R0–R4.5 y evidencia previa referenciada, NADR-FPPPR-02/04; código G5 en P y revisiones upstream M/D de §4. Las obligaciones de 0.1–0.4 se reciben según §3.2; ninguna se modifica.
**Mandato:** G5, representación/render, activos/anclas/math/legibilidad, Tectonic y publicación completa independiente de particularidades del proveedor. Estudiar reutilización de renderers nativos y alternativas de preservación física bajo una autoridad lógica, sin confundir PDF compilable con conformidad.
**Síntesis:** El G5 vigente verifica cobertura interna, proyecciones, integridad de bytes de imágenes y promoción autorizada; el contrato renderizado no conserva explícitamente todas las asociaciones y el runner modifica TeX tras el render. DocVortex expone alternativas nativas que merecen investigación, pero admite degradaciones que no son aceptación conforme del Traductor.

## CHANGELOG

| Versión | Fecha | Cambio |
|---|---|---|
| 0.1.0-IN_PROGRESS (primer checkpoint de la línea 1.0.0) | 2026-12-03 | Inventario y flujo G5, contraste de normativa, primera lectura focal de 18 módulos propios, revisión focal de cuatro archivos de tests, 24 E-IDs, 3 GAPs provisionales y DC/DQ. No cierre. |
| 0.2.0-IN_PROGRESS | 2026-12-03 | Profundización API pública D, planner, diagnóstico, fórmula, geometría, anclas, paginación, assets y fuentes; contraste directo de tres native_middle/official MiddleJson históricos, R3.5, raíces G5 y seis testigos adicionales. E025–040, 24 filas previas intactas. No adopción ni cierre. |
| 1.0.0-FROZEN local | 2026-12-03 | Tercer incremento: precisión owner, plantilla genérica T vs D REFLOW/D-T, tablas/layout D, E1/E0/E4, publicación y 8 testigos residuales; E041–054, 40 anteriores intactas; cierre estático con DQ justificadas. |

Convención incremental mantenida de 0.3/0.4; 1.0.0 constituye cierre forense local, no integración autorizada. Los IDs no se reasignarán. La estructura externa aplica §§3–4 y 11.3 de la metodología desde la primera emisión, sin un cuerpo histórico anidado.

## 1. RESUMEN EJECUTIVO

Se auditó el camino efectivo de G5 desde AST/proyecciones hasta el PDF publicado, incluidas las entradas CLI/daemon, perfiles, estrategias TeX, activos, runner y frontera durable. Se cotejó la semántica de representación vigente contra PPPR y Scope, y se abrió el análisis de fachadas y renderer nativo DocVortex.

**Hallazgo central:**

> Cobertura de nodos, hash válido y compilación exitosa no garantizan que el contenido protegido, las relaciones documentales y las propiedades de la fuente se preserven en el PDF final. Podemos reutilizar capacidades de G5 o de un renderer nativo, pero sólo bajo un contrato verificable común de representación y publicación.

**Defectos dominantes observados:** (i) frontera G5 sin asociaciones explícitas caption–grupo de activos ni tratamiento de lista estructural (E-006/007/010/011; GAP01); (ii) transformación global del TeX después del render, sin distinción de contenido protegido (E-015; GAP02); (iii) modo productivo Tectonic no exige cache-only, aunque existe en laboratorio (E-016; GAP03). Persisten las brechas heredadas de identidad, procedencia, protección y autoridad de 0.2–0.4, no se multiplican por propagación.

**Delta del segundo incremento:** la API pública `docvortex.render_artifact` sí retorna diagnósticos estructurados (E025/026); el render REFLOW fusiona continuaciones y excluye auxiliares, incluso `aside_text`, sin verificar su pertinencia científica (E027/028/035/036). ORIGINAL puede ajustar texto por debajo de 6 pt (E029), y las fórmulas inline pueden reducirse por ancho sin diagnóstico en esa rama (E030). Los registros históricos muestran asociaciones y funciones que un renderer no puede reparar automáticamente.

**Delta del tercer incremento:** criterio explícito del owner: plantilla genérica, no réplica editorial; `article` existente y testigo de una columna sin ancho acreditado de imagen permiten estudiar simplificación. Se contrastan T y D REFLOW sin imponer ambos; se completa lectura focal del censo y se delimita E1/E0/E4, recuperación y evidencia científica.

**Veredicto:** favorable al cierre estático delimitado con límites. 54 evidencias, 3 gaps P1, 13 hipótesis terminales. No se acredita elección de renderer, composición, recursos ni fidelidad física/científica. DQ-A–D justificadas y transferidas; R5.1 decide y R5.3 valida, 0.6 reconcilia viabilidad. No se declara conformidad por CI.

## 2. LÍMITE EPISTEMOLÓGICO Y MÉTODO FORENSE

### 2.1 Límite epistemológico

Lectura estática de Git en P y de fuentes upstream exactas M/D, inspección del inventario del owner, consulta de registros ya disponibles. Sin ejecución de código de producto, compilación, inferencia, tests, instalación, descarga de pesos, modificación de Git ni experimentos. Los tests se leen como contratos/testigos, no como nuevos resultados. Las afirmaciones sobre casos R1–R4.5 se heredan de HITOs previos; no se reevalúan visualmente los PDFs aquí. No se reclama toda llamada dinámica ni todas las funciones de módulos focalmente consultados. No se estima rendimiento end-to-end a partir de un renderer o fragmento.

### 2.2 Método forense

1. Revalidar baseline y Scope/Principles; consultar metodología forense §8 y aplicar plantilla Discovery §11.3, siguiendo precedencia general §12.
2. Recibir transferencias explícitas sin editar HITOs FROZEN.
3. Cotejar G vs P: no cambios productivos Python; sí eliminación de `tests/unit/test_enforcement_contract.py`, documentación y CI. Grafo útil para rutas productivas, no idéntico a P en todo el árbol. Inventario 610 archivos, 0 errores de parseo, 7.595 aristas resueltas, 8.869 llamadas sin resolver, 1.405 sitios dinámicos. Ausencia de arista no demuestra código muerto.
4. Leer módulos y símbolos de ruta efectiva, distinguir proveedor, dominio, representación y publicación. Contrastar normas por sujeto; retirar fases activas históricas no equivale a derogar garantías.
5. Registrar Observed / Required / Decision (disposición forense, no resolución normativa), severidad P0/P1/P2, gaps con causa distinta, hipótesis falsables y destinos explícitos. No duplicar brechas heredadas.
6. Mantener censo de inspección focal y pendientes; completar verificación estática y explicitar no verificabilidad antes de FROZEN. R5.1 resuelve DC y sucesión; R5.2–5.5 requieren autorizaciones y artefactos propios.

## 3. ALCANCE AUDITADO

| Superficie | Categoría / alcance | Estado al cierre v1.0.0 |
|---|---|---|
| `core/compiler/`, `apps/compiler/` | 18 módulos propios en grafo G | Primera lectura focal de 18/18 incluyendo inicializador vacío y sandbox con extracto; NO equivale a auditoría exhaustiva. Censo §6. |
| `apps/cli/pdf_product.py`, `infra/db/materialized_repo.py`, `infra/db/assembly_recovery.py` | Consumidores/autoridad efectiva | Lectura directa focal, rangos §4/10. |
| `infra/db/staged_publication.py`, `core/ast/registry.py`, `core/chunking/result_contract.py`, parser, profile store, reconciler | Referenciados por 0.1–0.4; no re-auditados íntegramente | Transferencias y lectura previa; deltas de publicación/repositorio en §10.13; consumidores dinámicos NO VERIFICABLE. |
| M/D nativos | ParseResult, export, fachadas PDF/TeX, renderer interno reflow, opciones y metadatos de dependencias | Lectura directa focal. Ampliado a API de artefactos, ORIGINAL, planner, anclas, paginación, fórmulas, fonts, assets y diagnósticos; submódulos de tabla/font/layout complementados en §10.11; compatibilidad física NO VERIFICABLE. |
| Tests G5 | 18 archivos consumidores del grafo | 18/18 lectura focal de contratos/aserciones; suite no ejecutada. |
| Host, PDFs físicos, bundle/fonts/licencias, efectos reales | No verificable por lectura estática | DQ-0.5-A/B/C/D; no se solicita ensayo en este HITO. |
| Implementación de adaptadores, adopción renderer, migraciones SQL, build EXE, nueva comparación de modelos | Fuera de scope | R5.1–5.5 y 0.6; no crear otro pipeline ni fork especulativo. |

### 3.2 Obligaciones transferidas

| Origen | Obligación para 0.5 | Disposición inicial |
|---|---|---|
| DC-0.1-C, DQ-0.1-E (§14.1) | Controles B02/STEM y necesidad del perfil de documento | G5 exige perfil incluso con reflow; estudiar necesidad real, no trasladar detección de PyMuPDF indiscriminadamente. |
| DC-0.2-A/B/C/E, GAP-0.2-01/02 (§11) | Procedencia de páginas/regiones, spans, jerarquía acreditada, captions/activos/relaciones | Causas upstream conservadas; GAP01 de este HITO se limita a la pérdida en contrato de representación G5 aun si upstream aporta vínculo. |
| DC-0.2-G y DQ-D | Composición de capacidades sin segunda autoridad ni ensemble | Contrato de renderer debe admitir sólo perfiles compatibles y acreditados; no Cartesian product. |
| DC-0.3-C y GAP-0.3-02 (§17.9) | Protección previa y correspondencia de objetivo a ancla física | No reparar OCR/semántica durante render. Sintaxis no es ciencia. |
| DC-0.4-D/E, DQ-0.4-E; GAP-0.4-03/04 (cierre §18.3–4 cuerpo v1.0.0) | Manifest/receipt→proyección→contexto, publicación física/generación, coherencia de autoridad | Examinar última lectura y confirmación de salida, no reabrir persistencia general. Heredar gaps, no duplicarlos por path de salida. |

## 4. FUENTES DE EVIDENCIA

| Clase | Fuente / revisión | Uso y límites |
|---|---|---|
| Normativa | P `docs/architecture/PROJECT_SCOPE.md` v2.1.0 APPROVED blob `3b4e597e7a61b3e91be98acb976ce50f98daaec2` §§1–4 | Legibilidad, cobertura, contenido protegido, reflow permitido, operación offline, perfil seleccionable, una ruta. |
| Normativa | P `docs/architecture/ENGINEERING_PRINCIPLES.md` `6f2a2733e9b028673504ec4a7f77e36d33944f84` | Calidad/YAGNI, ports/adapters, core puro, DTOs, explicitud, trazabilidad. |
| Normativa | P `docs/architecture/1.2_METH_FOR_FORENSIC_HITOs.md` v1.2.0 `8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4`; `1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md` v1.3.0 `280871847dba0289cb7e1ef2ea7eaff11fb0c45d` | Marco canónico; §§3–4,8–9,11.3,12 consultadas antes de abrir 0.5 y §8 reconsultada en P. |
| Forense | Continuidad V7 `06_REANUDACION_R5.md` §§2–4, `05_REFERENCIA_HISTORICA_PPPR.md`; HITOs 0.1/0.2 del ZIP; 0.3 y 0.4 locales congelados | Mandato/transferencias; V7 checkpoint superado por PR101. Cuerpo local 0.4 v1.0.0 integrado sin alterar E en v1.0.1; referencias documentales no reevalúan experimentos. |
| Histórica normativa por sujeto | P `docs/architecture/adr/pdf-pdf-product-readiness/NADR/NADR_02_Fidelidad_Representacional_G5.md` FROZEN `28c0183a05cd3e9f456e48b8a3ed34214b200137` L90–116 | Literal/activo, niveles, pérdidas, correspondencia; no exige TeX. |
| Histórica normativa por sujeto | P mismo prefijo `NADR_04_Integridad_Procedencia_Fisica_Geometria_Verificable.md` FROZEN `08cd3a2bdd2d4fb502dcf19def6227d23bd16e5a` L135–165,237–252 | Geometría válida, no falsa certeza, no exigencia de pixel-perfect. |
| Histórica referenciada | PPPR Maestro DC05/06/12, NADR01; F17BIS-06 PROPOSED, F17BIS-09 FROZEN según NADR02 §4.2/8; F18 por 0.4 | Recotejo directo Maestro, NADR01 y F17BIS06/09 en §§10.8/17; F18 y HITO_PPPR.0.6 referenciados por sujeto, no re-auditados integralmente. No reiniciar Gate6 ni restaurar fases retiradas. |
| Runtime estático | P módulos y blobs de §6 y E-IDs | Código, no ejecución. |
| Inventario forense | G `graph_inventory.json` extraído de `grafo_ruta.rar` | Censo focal, delta P validado con compare GitHub. |
| Forense upstream | M `opendatalab/MinerU@57fd9d073d0b14e3b15d6d203089fc96191ca149`, `mineru/parser/base.py` blob `a51043ef9a6a12d72f26a74120d6b9af8d7ffbd5` | ParseResult y export de MiddleJson y assets. |
| Forense upstream | D `myhloli/DocVortex@ed94b092fcd73ce23f460932aaf442c1622f852c` | APIs PDF/LaTeX/HTML, renderer reflow y export; revisión exacta heredada 0.2/0.4, no instalación. |
| Tests existentes | P cuatro testigos §10.5; CI PR101 anterior | No tests ejecutados; sin atribución científica al CI. |

Todos los paths de código P se resuelven en `https://github.com/RDsanchez-git/translator_pdf/blob/fbceedb074e9f35217a86b23d4c73c81da15f27e/<path>`. M/D usan sus respectivos commits. No se consultó web pública para documentos privados. Documentación pública contextual LaTeX y Tectonic en §10.10; no sustituye código exacto ni bundle del host. No se presume contenido de fuentes no accesibles.

## 5. MAPA DE FLUJOS OBSERVADOS

### 5.1 Ruta efectiva y barreras

```text
Fuente física → admisión → extracción → AST/perfil/manifest/contexto
  → G3 receipts → proyecciones → finalización queue → READY_FOR_ASSEMBLY
  → AssemblerWorkerDaemon._process_assembly_task [también CLI foreground]
  → AssemblyLeaseRepository.claim + heartbeat
  → CQRSAssemblyContextResolver.resolve
       AST lectura verificada si puerto la expone; orden 1..N antes de OMIT
       MaterializedPlaneRepository.get_assemblable_chunks
  → DocumentAssembler.assemble [política de cobertura]
  → CompilationService.compile_document_with_assets [sólo SUCCESS]
       profile_store.get(document_id)
       cada nodo + proyección → DefaultRenderUnitMapper
       → RenderContextFactory → TexBuilder + AssetReference[]
  → lease.advance READY_FOR_COMPILATION / COMPILING
  → HostTectonicRunner.compile [dir temporal privado; assets; TeX; PDF]
  → .assembly_<uuid>.pdf [staging privado en directorio destino]
  → AssemblyLeaseRepository.publish [fence + os.replace + COMMIT]
  → FSM COMPLETED / CLI _verify_published_pdf
```

No se amplía la ruta de producción al sandbox HTTP, a una ruta de renderer alterna ni a una segunda extracción. `_run_g5` de CLI construye el mismo assembler/mapper/resolver/runner y llama al worker sin daemon loop. Dos roots de construcción no equivalen necesariamente a dos motores. `CompilationService` no tiene autoridad de publicar. `COMPLETED` es operacional (PDFProductResult declara `scientific_status=NOT_CERTIFIED`).

### 5.2 Contratos de cobertura y proyecciones

Resolver ordena sequence_id, valida unicidad y secuencia completa antes de filtrar OMIT. Eso evita confundir huecos legales de OMIT con falta de nodos. No prueba que OMIT sea correcto desde la fuente ni que prosa excluida no deba traducirse (0.2). Proyecciones exactas por document_id, ast_hash, versión y expected_node_ids; hash de normalized_response se recalcula. La fila se retorna como `ProjectionRecord(node_id,normalized_response,projection_version)`, no incluye manifest, receipt ni generación. El barrier G3 sí verifica filas y digest del conjunto antes de avanzar FSM (0.4 E-052), pero G5 vuelve a leer y no verifica ese digest global en este consumidor. Cambiar contenido y su hash juntos es contraejemplo de insuficiencia del chequeo de integridad, no incidente probado ni modelo de atacante privilegiado. Filtrar por expected_ids significa que las filas extra no llegan al resolver; no hay comprobación bidireccional de conjunto en esta lectura. Conservar la barrera de origen al consolidar persistencia, no duplicar una autoridad semántica. GAP-0.4-03, DC-0.5-D.

`DocumentAssembler.assemble` verifica faltantes y política; `is_accepted` incluye DEGRADED, pero `CompilationService` rechaza todo distinto a SUCCESS. CLI usa tolerance_ratio 0.05 y allow_fallback True; no implica fallback en producto porque el servicio lo bloquea. No confundir la intención del DTO histórico con comportamiento. `compile_document` text-only rechaza bundle de imágenes. El repositorio de payloads se conserva en constructor por compatibilidad; no se usa para materialización efectiva. Es candidato de reducción, no eliminar hasta censo de callers. `AssemblyReport` frozen con dict mutable y timestamp de reloj; no usarlo como identidad semántica. `core/compiler/service.py` importa `apps.compiler.tex_builder`: dependencia desde core hacia aplicación a examinar según Hexagonal; no cambiar por estética ni inferir ruptura efectiva de import-linter sin revisar contrato.

### 5.3 Activos y procedencia

`RenderGeometryAdapter` acepta exactamente una región acreditable, valida valores normalizados o absolutos con dimensiones reales; no vuelve a usar Letter fijo. Multi-región queda None. Perfil físico estricto + ausencia de geometry_reasons permite doble columna; en incertidumbre emite warning y utiliza una columna. Reflow legítimo permitido: no exigir geometría que la decisión no necesita. Para figuras de doble columna, ancho desconocido bloquea servicio. `AdaptiveFloatStrategy` decide figure/figure* con ancho relativo >0.6 y escala a linewidth. No fija coordenadas ni captions, por lo que geometría de origen no es ubicación final. No hay en RenderUnit identificación de grupos o relación n-aria de activos, ni relación a span protegido/objetivo; un comentario `% [NODE_ID...]` del TeX no llega como ancla semántica en PDF.

`RenderAssetAdapter` extrae sólo IMAGE, path y alt_text, label=None y MIME PNG fijo. `stage_image_assets` sólo admite `data/assets/<sha256>.png`, rechaza symlinks y bytes sin cabecera PNG/hash igual. Deduplica por nombre dentro del staging, no necesariamente ocurrencias del documento. Hash prueba bytes, no región correcta, legibilidad del contenido ni atribución a fuente. Se carga cada PNG completo en RAM; tamaño/volumen de assets y almacenamiento temporal pendientes DQ-C. No extrapolar a JPEG/SVG/vector/recorte PDF de extractores nuevos ni acreditar decodificación por firma. Mantener contrato de custodia aunque formato cambie; no convertir todo a raster si es innecesario ni traducir interiores por rutina.

### 5.4 Representación textual y compilador

Registro de estrategias diferencia PARAGRAPH/LIST/CAPTION (mismo texto), HEADING con H1/H2/H3, ecuaciones passthrough, literal CODE/TABLE, IMAGE flotante y COMPOSITE_BLOCK rechazo. Texto escapa caracteres reservados pero conserva spans detectados por delimitadores; clasificación de matemática proviene de upstream y de recognizer compartido, no un oráculo. No hay tratamiento de lista estructurada en esa estrategia, ni vínculo caption→figura. Ecuación independiente cruda presupone legitimidad de marcado; no infiere que todo TeX de OCR sea correcto. Literal escapa macros y preserva saltos/espacios, tabs aproximados a 4em; no demuestra estructura de celdas, dimensiones ni legibilidad de tablas anchas. Heading starred evita numeración nueva y nivel desconocido rechaza; no inventar jerarquía.

El preámbulo es article A4 11pt, single/double global, amsmath/amssymb/graphicx/hyperref; no obligación de mantener columnas del original. `TexBuilder` omite contenido renderizado vacío y agrega comentario por unidad no vacía. Verificar desde fuentes no por conteo de comentarios ni hash TeX. En runner se aplica regex global de controles y `replace('&lt;', '<').replace('&gt;', '>')` DESPUÉS de clasificación y escape. Ejemplo estático, literal `&lt;` previamente escapado como `\&lt;` no coincide con patrón por el backslash anterior al ampersand (el substring `&lt;` sí sigue presente), pasa a `\<`; no presupone significado TeX concreto, pero cambia secuencia del marcado ya emitido. El mismo reemplazo puede actuar en matemática legítima y cualquier literal; la purga de controles también es indiferenciada. No se ejecutó compilación de ese contraejemplo. GAP02 no presupone que todos los documentos usen esas entidades.

Runner ejecuta tectonic por PATH, `--untrusted`, timeout 120 s, `cwd` privado, captura stdout/stderr. Sólo inyecta `--only-cached` y recursos/fuentes explícitos si `CachedTectonicResources` recibido. CLI productiva pasa None; preflight prueba presencia PATH, no versión, bundle o cobertura de fuentes. stderr con retorno 0 se registra sólo en modo cached (warning); sin cached no hay inspección de warnings en ruta mostrada. `--untrusted` no prueba ausencia de egress. No se afirma descarga real ni que no exista control externo; contrato offline explícito insuficiente para una instalación local nativa sin depender de sandbox. `LogParser` tiene tipado de errores, no está conectado en este runner; no se auto-repara LaTeX mediante LLM. PDF se copia a staging; no constituye publicación. Recursos Tectonic exactos y licencia/operación host quedan DQ-C.

### 5.5 Promoción física

G5 lease por document_id/ast_hash, heartbeat separado; claim, advance, compilación y promoción sólo autoridad vigente. `publish` comprueba paths hermanos y no symlink, nombre por document_id, firma `%PDF-`, tamaño >=8; cambia FSM/queue bajo writer lock y `os.replace` antes de COMMIT. La ventana archivo→commit es conocida en 0.4, no atomicidad cross-files ni prueba de power-loss. El runner no certifica PDF completo por copiarlo; el CLI devuelve ruta si FSM COMPLETED y existencia, tamaño/cabecera. No compara digest del PDF publicado con resultado confirmado, no comprueba estructura/EOF/abribilidad ni propiedades del PDF; un archivo de >=8 bytes y cabecera satisface el predicado superficial sin demostrar que sea PDF completo. No se fabricó ni ejecutó un archivo. Es frontera heredada de GAP-0.4-03, DQ-0.4-E: identidad de salida y publicación reconciliable. No declarar una nueva brecha separada por el mismo problema de generación/atribución. HITO 0.5 debe precisar comprobación de integridad física y diferencia con ciencia. La confirmación operativa de una generación no convierte a un resultado diagnóstico en conforme.

## 6. INVENTARIO DE DIMENSIONES / COMPONENTES

### 6.1 Censo propio (G → P)

| Módulo | Blob P | Lectura |
|---|---|---|
| `apps/compiler/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | Vacío comprobado |
| `apps/compiler/__main__.py` | `05738f0a967eca266fee0207821b8efec276d99b` | Focal directa L1–309, raíces/worker/adaptadores |
| `apps/compiler/log_parser.py` | `83bc65df9b23094a9791be6169dd9e46bd957287` | Focal directa |
| `apps/compiler/sandbox/server.py` | `4a6b78da14d5dc21fd9e8dcb6d76d40105faa549` | Lectura directa L1–79; wiring externo/dinámico NO VERIFICABLE; §10.13 |
| `apps/compiler/tectonic_runner.py` | `54d5116193df5916c1ae6543b9646d6f297c3ba3` | Focal directa |
| `apps/compiler/tex_builder.py` | `e2a99e0471fb3cd25145a54de7696f7cbee40887` | Focal directa |
| `core/compiler/assembler.py` | `99ec0e813c6fb6760c60b5ef3f154856b14865ae` | Focal directa |
| `core/compiler/assembly_context.py` | `5344c942ead6e236ad51f3aae37533f6584f4172` | Focal directa |
| `core/compiler/context_resolver.py` | `69f33fbd879d73633692a221a063db2baa44c538` | Focal directa |
| `core/compiler/exceptions.py` | `26236c1d80f0be9820316fb802e121bf98b506ab` | Focal directa |
| `core/compiler/ports.py` | `85650e31eab9b789c0f311a9e766fa30b63879f9` | Focal directa |
| `core/compiler/rendering/context.py` | `8a2b9af54b977d6c316f8f09d119a3b527abb423` | Focal directa |
| `core/compiler/rendering/image_assets.py` | `9efb48a199cfae50c64b756104ed4084afb0805a` | Focal directa |
| `core/compiler/rendering/implementations.py` | `faed498713f6b8c4e426a6332c875d279455535b` | Focal directa |
| `core/compiler/rendering/mapper.py` | `9b178269c0cb758a583cecaa8b0361e086ac1615` | Focal directa |
| `core/compiler/rendering/models.py` | `60360f17cd759fc545da120679675e0e389bee46` | Focal directa |
| `core/compiler/rendering/policies.py` | `3cb6898b3d0328228c320a79055ec274a571002a` | Focal directa |
| `core/compiler/service.py` | `141b6aa110fae3899337f592f420333bdbe5b3a5` | Focal directa |

Censo focal: 18 módulos, 265 aristas resueltas a prefijos propios, 32 archivos consumidores (167 aristas tests y 98 no tests). No incluye llamadas dinámicas ni prueba de alcance real.

| Caller (archivo) | Aristas resueltas | Lectura del consumidor |
|---|---:|---|
| `apps/cli/pdf_product.py` | 10 | Focal |
| `apps/compiler/__main__.py` | 13 | Focal (propio) |
| `apps/compiler/log_parser.py` | 13 | Focal (propio) |
| `apps/compiler/sandbox/server.py` | 2 | Focal (propio) |
| `apps/compiler/tectonic_runner.py` | 1 | Focal (propio) |
| `apps/lab/pppr_offline_compiler.py` | 9 | Focal L1–160; recursos y oráculo sintético |
| `core/compiler/assembler.py` | 8 | Focal (propio) |
| `core/compiler/context_resolver.py` | 7 | Focal (propio) |
| `core/compiler/rendering/context.py` | 9 | Focal (propio) |
| `core/compiler/rendering/image_assets.py` | 1 | Focal (propio) |
| `core/compiler/rendering/implementations.py` | 8 | Focal (propio) |
| `core/compiler/rendering/mapper.py` | 2 | Focal (propio) |
| `core/compiler/service.py` | 12 | Focal (propio) |
| `infra/db/document_repository.py` | 3 | Focal directa §10.13 |
| `tests/integration/test_b022_image_staging.py` | 6 | Focal de aserciones v0.2 |
| `tests/integration/test_b023_raster_image_pipeline.py` | 7 | Focal de aserciones v0.2 |
| `tests/integration/test_b024_g3_g5_math_roundtrip.py` | 4 | Focal de aserciones v0.2 |
| `tests/integration/test_b025_math_visual_preservation.py` | 4 | Focal de aserciones |
| `tests/integration/test_g3_b4_4_profile_projection_assembly.py` | 8 | Focal de aserciones §10.14 |
| `tests/integration/test_g5_assembler_lease_recovery.py` | 6 | Focal de aserciones v0.2 |
| `tests/integration/test_g5_assembler_worker_integration.py` | 14 | Focal de aserciones v0.2 |
| `tests/integration/test_pppr_g2_semantic_registry.py` | 3 | Focal de aserciones §10.14 |
| `tests/integration/test_pppr_g4_physical_pdf.py` | 10 | Focal de aserciones |
| `tests/integration/test_translation_layer.py` | 1 | Focal de aserciones §10.14 |
| `tests/unit/test_assembler.py` | 4 | Focal de aserciones §10.14 |
| `tests/unit/test_b022_image_rendering.py` | 21 | Focal de aserciones §10.14 |
| `tests/unit/test_pppr_g4_heading_rendering.py` | 25 | Focal de aserciones §10.14 |
| `tests/unit/test_pppr_g4_image_width.py` | 26 | Focal de aserciones §10.14 |
| `tests/unit/test_pppr_g4_protected_rendering.py` | 18 | Focal de aserciones |
| `tests/unit/test_pppr_offline_compiler.py` | 4 | Focal de aserciones v0.2 |
| `tests/unit/test_tectonic_runner.py` | 1 | Focal de aserciones |
| `tests/unit/test_text_render_strategy.py` | 5 | Focal de aserciones §10.14 |

### 6.2 Capacidades y fronteras candidatas

| Dimensión | Observado en G5 | Capacidad necesaria | No prescribir todavía |
|---|---|---|---|
| Cobertura | Nodos no-OMIT y proyecciones | Correspondencia bidireccional fuente→objetivos→render→salida | AST histórico, una fila por nodo |
| Protección | Texto/TeX/literal, PNG | Clasificación acreditada y conservación por elemento; evitar traducción de interiores | Rasterizar todo o reinterpretar fórmulas |
| Estructura | heading levels, secuencia | Jerarquía, listas, notas/captions, relaciones; reflow legítimo | Columnas originales o pixel-perfect |
| Activos | PNG digest, una referencia | Custodia, atribución, legibilidad, reutilización de bytes o representación fiel | PNG como formato universal, recortar prosa por proximidad |
| Render | TeX actual | Representación conforme y trazable, sin degradación aceptada | Tectonic obligatorio o renderer por proveedor |
| Publicación | lease, staging, promoción | Resultado íntegro y atribuible a perfil/generación, recuperable | Múltiples bases/daemon como requisito |

### 6.3 Perfiles compuestos y preservación física

No se adopta una composición específica. Ejemplo analítico: E3 aporta layout/orden y prosa; E1 puede reconocer una región elegible; E0 o capacidad física nativa de E3 puede proveer un activo original. Una unidad de documento conserva evidencia de cada capacidad, coordenadas/página de referencia y decisión explícita de qué contenido se traduce, preserva o rechaza. Ni renderer ni traductor arbitran cuál reconocimiento gana. Una única autoridad lógica no exige un formato monolítico, pero sí que cualquier vista nativa adaptada sea derivada, no fuente alternativa independiente. El caption colectivo debe aparecer una vez y conservar relación con todos los cuerpos a los que refiere; si falta relación fiable no fabricarla. El recorte debe excluir prosa traducible y no confundir bbox de conjunto con propiedad semántica. No se impone PNG: si el original vectorial puede preservarse con calidad y coste acreditados, comparar; si raster, exigir resolución/legibilidad suficiente y conservar evidencia original. No se impone copiar páginas enteras ni conservar paginación exacta. Ejemplos no ejecutados.

Evidencia heredada de 0.2 §7.3/§7.7/§10: D06 tres charts índices 4–6 y caption 7 anidado sólo al tercero, pero bbox cubre el conjunto; ausencia de asociación demostrable en renderer no se soluciona con un caption duplicado. E-0.2-008/027 establecen limitación nativa previa, no error observado nuevo del G5 con MinerU (no integrado). E-0.2-010 registra inconsistencia factory CAPTION upstream. La re-representación de una tabla protegida a partir de HTML reconocido no necesariamente conserva valores originales; su hash nativo sólo prueba bytes de la representación obtenida. Si una leyenda o etiqueta es prosa pertinente debe seleccionarse para traducción y mantener vínculo, aunque el resto de activo permanezca original. El flujo no debe reextraer para reparar rutinariamente OCR.

## 7. MATRIZ OBSERVED / REQUIRED / DECISION

| Observed | Required | Decision (forense, no normativa) |
|---|---|---|
| G5 revalida AST/filas y SUCCESS | Integridad local y cobertura de fuente | Conservar capacidad; no confundir nodos con universo pertinente; DC-A/D. |
| Perfil de columnas condiciona floats y warning | Decisión física sólo con evidencia; reflow permitido | Investigar si perfil necesario para decisiones efectivas, no duplicar clasificador nativo; DC-B. |
| RenderUnit single geometry/asset + text | Relaciones y regiones conservadas | GAP01 en frontera G5; herencia GAP-0.2-02/0.3-02. |
| TeX global post-render cambia marcado | No mutación indiferenciada de protegido/activo | GAP02; estudiar renderer y transformación legítima, no reparación sintáctica global. |
| Tectonic cache-only explícito sólo lab | Producto offline sin servicios externos | GAP03 contrato, no incidente de red. |
| PDF header + FSM | Atribución generación e integridad física, no ciencia por firma | Refinar GAP-0.4-03 y DQ-E; no gap duplicado. |
| D nativo admite PDF/TeX y degradaciones | Reutilizar capacidades sin aceptar parcial | DC-C, DQ-A/B; no adopción. |

## 10. REGISTRO DE EVIDENCIA FORENSE

IDs estables, severidad P1 = defecto estructural demostrado en el contrato observado o discrepancia condicionada con alcance; P2 = garantía parcial, riesgo controlado o límite de evidencia. No se atribuye P0 sin demostración de violación concreta que bloquee certificación en sujeto acreditado. Las referencias E-XXX abreviadas en este documento significan E-0.5-XXX. Las fuentes P de módulos propios y blobs están en §6.1, las fuentes externas se precisan abajo. Observed/Required/Decision separan hecho, obligación y disposición, no votación de arquitectura.

| ID | Sev | Fuente / símbolo / rango | Observed | Required | Decision / destino |
|---|---|---|---|---|---|
| E-0.5-001 | P2 | P `apps/cli/pdf_product.py::_run_g5` L123–173; `apps/compiler/__main__.py::_process_assembly_task` L107–181 | CLI construye y llama al mismo worker G5 | Ruta común, no duplicación | DC-D; preservar capacidad, evaluar roots |
| E-0.5-002 | P2 | P `core/compiler/context_resolver.py::resolve/_validate_full_topology` L66–176 | Verifica AST si método expuesto, secuencia completa antes OMIT, duplicados | Integridad y cobertura bidireccional, no sólo AST | DC-A/D; no acreditar selección de OMIT |
| E-0.5-003 | P1 | P `infra/db/materialized_repo.py::get_assemblable_chunks` L45–71 blob `462bd05343747042bd883a3c4da7c9775d381f65` | Filtra por nodos y versión, hash texto; DTO sin receipt/generación ni prueba conjunto global | Linaje y resultado de generación atribuibles | Hereda GAP-0.4-03/DC-D; no nuevo GAP |
| E-0.5-004 | P2 | P `assembler.py::assemble` L92–136; `service.py::compile_document_with_assets` L78–92; CLI L156–158 | Política permite DEGRADED, servicio sólo SUCCESS | No publicar parcial conforme | Preservar barrera; candidato reducir política obsoleta, DC-A |
| E-0.5-005 | P2 | P `service.py` L27,47–66,94–113; `assembly_context.py` L8–14,22–56 | Constructor retiene payload repo, perfil obligatorio, import apps, docstring fallback histórico | Hexagonal/explicitud/YAGNI; perfil sólo si necesario | DC-B/D; no retiro todavía |
| E-0.5-006 | P1 | P `rendering/models.py::RenderUnit` L20–36; `mapper.py::map_to_unit` L38–62; `service.py` L103–125 | Unidad aplana a texto/una geometría/un activo; no asociación n-aria ni spans tipados | Representar relaciones recibidas y protegido, Scope §2, FPPPR02 R1/4/9 | GAP01/DC-A; pérdida contractual local, no repetir GAP02 upstream |
| E-0.5-007 | P1 | P `rendering/context.py::create` L55–75; `implementations.py::TextRenderStrategy` L64–75 | LIST/CAPTION iguales a párrafo, fallback texto | Función/estructura y relación verificable | GAP01/DC-A; no afirmar toda lista perdió marcadores |
| E-0.5-008 | P2 | P `implementations.py::HeadingRenderStrategy` L78–102 | H1/H2/H3 comandos sin número automático; falta nivel rechaza | Preservar sólo nivel acreditado y texto seleccionado | FPPPR02 R5–7; no inventar título, DC-A |
| E-0.5-009 | P2 | P `implementations.py::TextRenderStrategy/PassthroughRenderStrategy/LiteralProtectedRenderStrategy` L57–133 | Escapa prosa, conserva spans explícitos y math activa; literal con tabs 4em | Clasificación válida, literal significativo, no ciencia por sintaxis | DC-A/B; conservar distinción y validar representación |
| E-0.5-010 | P1 | P `implementations.py::AdaptiveFloatStrategy` L164–187; `context.py` L55–75 | Cada imagen produce float propio, no vínculo a caption/grupo | Asociaciones y anclas conservadas con reflow | GAP01/DC-A/B; no fallo físico observado |
| E-0.5-011 | P1 | P `apps/compiler/__main__.py::RenderAssetAdapter.extract` L227–244; `image_assets.py::canonical_image_name` L19–31 | Sólo IMAGE, label None, MIME/path PNG | Formatos/capacidades acreditados y propiedad del activo | DC-B; refuerza GAP01 en relaciones; no exigir todos los MIME |
| E-0.5-012 | P2 | P `apps/compiler/__main__.py::RenderGeometryAdapter.extract` L183–224; `implementations.py::usable_image_width` L143–161 | Rechaza regiones múltiples/medidas inválidas; sin dimensiones ficticias | FPPPR04 R4–6/9–10 | DC-B; no extrapolar geometría única a conjunto |
| E-0.5-013 | P2 | P `rendering/context.py::create` L32–45; `service.py` L128–143 | Columna única si incertidumbre; doble con imagen ancho desconocido rechaza | Reflow permitido, incertidumbre atribuible | DC-B; no equiparar reflow a fallback extractor |
| E-0.5-014 | P2 | P `image_assets.py::stage_image_assets` L34–69 | Path/hash/firma/symlinks, copia una vez por digest | Bytes y origen físico, uso acotado de recursos | DC-B/C; hash no prueba decodificación/crop/legibilidad |
| E-0.5-015 | P1 | P `tectonic_runner.py::compile` L111–114 | Purga controles y reemplaza entidades globalmente tras render | FPPPR02 R1–4/8; no transformación indiferenciada | GAP02/DC-A/C; mutación estática, no compilación probada |
| E-0.5-016 | P1 | P `tectonic_runner.py::compile` L130–163; CLI L72–75,142–145,170 | Sólo cached_resources agrega --only-cached; normal PATH/--untrusted; warning stderr 0 sólo cached | Scope offline, dependencias identificadas, diagnósticos | GAP03/DC-C; no afirmar egress ocurrido |
| E-0.5-017 | P2 | P `tectonic_runner.py::compile` L115–172; `CachedTectonicResources` L32–67 | Temp dir, assets, fontconfig condicional, timeout, copia PDF | Aislamiento, lifecycle y recursos efectivos | DC-C/D; DQ-C, Windows no acreditado |
| E-0.5-018 | P1 | P `tex_builder.py::build` L16–33; `implementations.py` L33–41 | TeX comments sólo unidades no vacías; preámbulo fijo A4; no mapa físico | Cobertura y legibilidad verificables | DC-A/B/D; no confundir comentario con ancla, GAP01 |
| E-0.5-019 | P2 | P `apps/compiler/__main__.py` L107–181; `infra/db/assembly_recovery.py::publish` L153–194 blob `9db48090e349bf5e3ca4cdb719ffa24a3eccb319` | Lease, staging privado, rename antes commit | Publicación atribuible y recuperación | Hereda DC-0.4-D/E; no atomicidad filesystem/DB |
| E-0.5-020 | P1 | P `apps/cli/pdf_product.py::_verify_published_pdf` L176–187,202–256 blob `7477cbfaa0d287577b24d17cd9a2d5fe991f1df8` | Sólo firma/tamaño/ruta por fuente y FSM, no digest ni parsing | Integridad de PDF y generación, no salida parcial | Hereda GAP-0.4-03/DQ-E; DC-D, no duplicar |
| E-0.5-021 | P2 | M `mineru/parser/base.py::ParseResult.save/markdown/structured_content` L60–101 | Export de copia MiddleJson, materialize/validate assets, outputs y bytes; writes sucesivos | Evidencia nativa intacta, derivadas atribuibles | DC-B/C; reutilizar contrato, no presumir atomicidad de save |
| E-0.5-022 | P2 | D `render/pdf.py`, `render/contracts.py::PdfLayout/PdfRenderOptions`, `_internal/pdf/renderer.py::render_pdf` L733–772 | API PDF bytes, ORIGINAL/REFLOW/AUTO; AUTO cae reflow si geometría ValueError | Selección explícita de representación y conformidad | DC-C/DQ-A, no adopción; reflow no es necesariamente pérdida |
| E-0.5-023 | P1 | D `_internal/pdf/renderer.py::_render_equation/_render_table_block/_image_or_placeholder` L325–360/435–465/630–659 | Formula fallback a imagen/texto/placeholder; tabla fallback y placeholder; asset error diagnóstico | No presentar degradado como conforme | DC-C/DQ-A; obstáculo de adopción sin nuevo GAP repo |
| E-0.5-024 | P2 | D `_internal/latex/renderer.py` L56,118–145,179–186,248–395; `export/files.py` L17–70 | TeX ctexart, listas/anclas/annotations; fallback y placeholders; materialización explícita | Aprovechar capacidades sin asumir compatibilidad Tectonic/offline ni pérdida aceptada | DC-B/C; DQ-A/C; comparar nativo frente G5 |

| E-0.5-025 | P2 | D `src/docvortex/__init__.py` L3–7; `api.py::render` L218–273; `result.py::RenderArtifact` L49–63 | API pública render_artifact materializa copia, PDF recoge diagnostics, retorna bytes y metadata sin escribir salida | Aprovechar interfaz soportada, separar render de publicación | DC-C/D; DQ-A parcialmente resuelta, no fork ni adoptar |
| E-0.5-026 | P2 | D `_internal/pdf/diagnostics.py` L14–35; `result.py::DocumentResult.export` L75–86 | Diagnósticos code/message/page_index opcional; debug fuera de collector; export encadena write sin devolver diagnósticos | Pérdidas atribuibles y aceptación independiente | DC-C; usar como candidato render_artifact antes de write, no equiparar ausencia de diagnóstico a conformidad |
| E-0.5-027 | P2 | D `_internal/common/planner.py::build_render_plan/_merge_continued_text_blocks/_merge_continued_list_blocks/_merge_continued_table_blocks` L39–174 | Plan DEFAULT fusiona continuaciones y tablas; source map opt-in; copia salvo ownership | No aplicar continuidad no acreditada ni perder relaciones | DC-A/B; contrastar E035/036; condición de adopción, no GAP del repo |
| E-0.5-028 | P1 | D `_internal/pdf/renderer.py::render` L191–214; `schema.py` L218–229 | Reflow salta HEADER/FOOTER/PAGE_NUMBER/ASIDE_TEXT por tipo y puede emitir página sin story sustantiva | Pertinencia no equivale a etiqueta; cobertura bidireccional | DC-A/C, DQ-B; obstáculo de adopción no nuevo GAP productivo |
| E-0.5-029 | P2 | D `document/pdf/layout.py::read_layout_geometry` L74–111; `_internal/pdf/original.py::_prepare_block/_fit_block/_draw_fitted` L185–232/397–445 | ORIGINAL exige tamaños y bbox; grupo sin bbox hijo usa aproximación; fit puede bajar de 6 pt con diagnóstico | Legibilidad, geometría sólo cuando acreditada | DC-B/C; no imponer layout original; DQ-A/C |
| E-0.5-030 | P2 | D `_internal/pdf/inline.py::_render_span` L255–314; `_internal/pdf/formula.py::FormulaRenderer` L66–96; L197–205 | Inline tipado convierte TeX a vector, reduce a max_width, fallback LaTeX visible; cache por documento, hasta 512; display avisa bajo 6 pt | Matemática íntegra y legible, no ciencia por render exitoso | DC-A/C; faltan falsadores físicos y cobertura de diagnósticos |
| E-0.5-031 | P2 | D `_internal/pdf/inline.py::PdfAnchorRegistry` L28–76 y L304–313; `common/anchors.py` L30–54 | Destino PDF asignado por anchor; duplicado ignora segundo con diagnóstico; link interno sin destino queda texto | Asociación verificable y sin destino inventado | DC-A/B; distinguir enlace clicable de relación científica |
| E-0.5-032 | P2 | D `_internal/pdf/pagination.py::protect_images/protect_tables` L71–121/124–193 | Mantiene grupos cortos; si exceden página puede dividir por cuerpo/nota, tablas partidas con anotaciones extremas | Legibilidad y asociaciones, reflow legítimo | DC-B/C; no garantía n-aria por KeepTogether |
| E-0.5-033 | P2 | D `_internal/pdf/assets.py` L49–161; `export/_images.py` L36–63/99–147; `export/files.py` L33–58 | Resuelve bytes, valida formatos, no descarga URLs, WebP/SVG fallback PNG; export copia y nombra por región, no digest universal | Identidad y procedencia del activo, no egress | DC-B/C/D; validar materialización y bytes, sin imponer PNG universal |
| E-0.5-034 | P2 | D `_internal/pdf/styles.py` L16–54/173–189; `_internal/pdf/renderer.py` L182–256 | Estilos base Helvetica/Courier, CID y DejaVuSans desde ziafont; story y PDF bytes completos en RAM | Recursos y fuentes efectivas, legibilidad | DC-C/DQ-C; no extrapolar memoria de extracción al render ni afirmar cobertura Unicode |
| E-0.5-035 | P2 | V7 R4.5 D06 `native_middle.json` SHA256 `0be3e425e3d2c7eff692a6039179812c4d271dbbf90dcbe4c6820dd1de88c35e`, pages[1]/[2] | Caption 7 del chart 6 abarca tres; continuación p2 idx0 tras p1 idx15 une asuntos distintos si planner confía en flag | Una autoridad, relación colectiva, continuidad comprobada | DC-A/B, hereda GAP-0.2-02/0.3-02; predicción estática, no nuevo PDF |
| E-0.5-036 | P2 | V7 R4.5 D14 `native_middle.json` SHA256 `f7b6356f868a73f512dab18947b7959606547a65df63be781b73f0661737ea26`, pages[0–2] | Explicación con fórmulas como image_caption; título 3.9.1 como chart_caption; términos aside_text | Función y prosa pertinente no determinadas sólo por tipo nativo | DC-A/B/C; no reparar mediante renderer; evidencia de contrato insuficiente, no nuevo experimento |
| E-0.5-037 | P2 | V7 R4.5 official/middle_json de D01/D14/D06; hashes §10.7 | JSON oficial tiene refs JPEG de cuerpos/ecuaciones (8/10/11); geometría docvortex_layout presente | Conservar assets y evidencia completa, comprobar custodia y atribución | DC-B/D; cantidad de referencias no certifica bytes ni calidad |
| E-0.5-038 | P2 | V7 R3.5 `r3_5_extract_summary_v1.json` y `pretranslation_boundary.json` hashes §10.7 | BabelDOC 0.8.1 captura cinco etapas hasta styles, no traducción ni PDF final | No atribuir éxito al writer ni repetir campaña | DC-B/C; referencia útil, no alternativa acreditada |
| E-0.5-039 | P2 | P `apps/compiler/__main__.py` L60–106/246–309; `apps/compiler/sandbox/server.py` L22–79; `apps/lab/pppr_offline_compiler.py` L16–81/95–149 | Roots daemon/foreground separadas, sandbox fragmentario distinto, lab verifica 294 archivos/43.350.180 B y cuatro fuentes | Una ruta productiva; conservar control de recursos e identidad, no infraestructura redundante | DC-C/D; GAP03 reforzado, wiring sandbox pendiente |
| E-0.5-040 | P2 | P seis testigos adicionales §10.8 | Tests de bytes/asset, duplicado de activo vs ocurrencias, math roundtrip, fencing y cache-only | Distinguir verificación focal de acreditación PDF | DC-A–D; DQ-D parcial, tests no ejecutados |
| E-0.5-041 | P2 | Owner 2026-12-03 ART; P Scope L15–20/26–38 y Principles L5–23 | Precisión explícita: reconstrucción fiel de estructura, no plantilla gráfica; LaTeX genérico admisible si proporcionado | Legibilidad, función, cobertura, no layout exacto | DC-A/B/C; criterio de evaluación, no adopción |
| E-0.5-042 | P2 | P `core/compiler/rendering/implementations.py` L33–52/78–103; `tex_builder.py` L16–33 | article estándar ya separa preámbulo y cuerpo; H1–3 sin numeración automática | Plantilla genérica según función acreditada, sin clasificador editorial | DC-A/C; reutilizar o simplificar según necesidad |
| E-0.5-043 | P2 | P `service.py` L95–150; `test_pppr_g4_image_width.py` L188–231; `implementations.py` L164–188 | Perfil exigido; span de imagen requerido para doble columna, no en una; floats delegan ubicación | No imponer geometría para decisiones no necesarias; conservar relaciones | DC-B/C; plantilla de una columna candidata, no medición |
| E-0.5-044 | P2 | D `table.py` L60–81/104–218/279–318; `table_content.py` L109–203/225–243, blobs §10.11 | Grid y spans de tabla, repeatRows/split, caches de medidas | Preservar valores/unidades/estructura y legibilidad; no reconstruir interiores innecesariamente | DC-B/C; DQ-A/C, no prueba física |
| E-0.5-045 | P2 | D `table_layout.py` L143–190/271–320; `font_plan.py` L100–153; `title_layout.py` L69–177; `formula_layout.py` L25–99 §10.11 | Mecanismos de fit, colisión, zonas seguras, fallback para ORIGINAL | Reflow sin layout exacto, no copiar mecanismos en core | DC-B/C; DQ-A, no elegir ORIGINAL por inercia |
| E-0.5-046 | P2 | E1 SDK exacto `__init__.py` L9–35; `_blocks.py` L41–98/201–266/439–620; `_response.py` L64–85/98–119 §10.12 | Export JSON/MD, contenido/raw y regiones/estado; Success por conteo de páginas, no ciencia | Una autoridad, elegibilidad y cobertura de objetivos/activos | DC-A/B/C; DQ-B, no renderer PDF acreditado en fachada |
| E-0.5-047 | P2 | P `infra/extraction/providers/pymupdf_image_assets.py` L17–61; E037 | Custodia PNG por digest, fsync y hard-link; E3 usa JPEG | Conservar bytes y procedencia; formatos no impuestos por historia | DC-B/D; DQ-B/C, FS real no probado |
| E-0.5-048 | P2 | R4.5 E4 registros exactos §10.12 | Manifiesto export JSON/HTML/MD/PNG, quality NOT_EVALUATED; no PDF traducido | No equiparar export con reconstrucción científica | DC-B/C; E4 reducido, DQ-B/C, no re-ranking |
| E-0.5-049 | P2 | P `assembly_recovery.py` L153–194/229–298 | CAS/lease/leader; rename antes de commit, reencola sólo no terminal; sin digest final | Protocolo recuperable y resultado vinculado a generación/render | DC-D, GAP-0.4-03/04 heredados, DQ-D |
| E-0.5-050 | P2 | P `document_repository.py` L17–74; `service.py` L47–150; G §6.1 | Repositorio original_chunks con hash/replace, constructor G5 no lo usa para materializar | Eliminar redundancia sólo con consumidores acreditados | DC-D, 0.4/R5.1; no retiro aprobado |
| E-0.5-051 | P2 | P 8 testigos §10.14 | 18/18 archivos censo focal; legacy fake test sólo índices; no acreditación de PDF científico | Testigos por contrato y sujeto, no extrapolar CI | DC-A–D, DQ-D; NO RUN |
| E-0.5-052 | P2 | G aristas §6.1; P sandbox L34–79/log_parser L21–100 | Aristas resueltas a sandbox/log_parser sólo internas, HTTP/dinámicas residuales | Una ruta, no duplicar compilador/diagnóstico | DC-C/D; DQ-D/R5.1/4; no declarar dead code |
| E-0.5-053 | P2 | P NADR-FPPPR-01 blob `1328e0264ad3b24a452a6c7bf9ad23cec6b5971c` L88–116 | 11 reglas sobre sujeto, criterios, independencia y vigencia; PDF nuevo no hereda dictamen | Atribución y evaluación física/científica independiente | DC-D, 0.6/R5.1/3, no reabrir PPPR |
| E-0.5-054 | P2 | D API y TeX E024–034; P runner E015–017/039; comparación §10.10 | T y D tienen capacidades reutilizables y límites distintos; D-T añade frontera de compilación | YAGNI y no compensación de defectos; selección por evidencia | DC-C; H-J NO VERIFICABLE, R5.1/0.6 |

### 10.2 Detalle de hallazgos de severidad P1 prioritarios

**E-006/007/010 (GAP01).** La forma concreta de `RenderUnit` tiene `node_id`, `node_type`, `content`, `geometry`, `asset`, `heading_level`. `DefaultRenderUnitMapper` selecciona un primary_node y devuelve una única unidad; `CompilationService` pasa `[node]`. `AdaptiveFloatStrategy.render` devuelve figure/figure* con includegraphics, sin asociación de caption. `RenderContextFactory` asigna CAPTION y LIST a TextRenderStrategy. No hay contrato en esta frontera para una relación colectiva acreditada, aun si un extractor la entrega. La mera secuencia no conserva por sí sola vínculo explícito en presencia de floats. Consecuencia: no se puede afirmar fidelidad de la relación en salida. Se separa de la falta upstream de asociación; aquí el consumidor debe representar la relación cuando existe. El problema se formula como capacidad ausente, no incidente de D06 ejecutado en G5.

**E-015 (GAP02).** `tex_content = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', tex_content)` y `tex_content = tex_content.replace("&lt;", "<").replace("&gt;", ">")` en runner L112–113. Observed: transformación global de documento ya renderizado. Required: NADR02 R1–4/8 y Scope literal/activo; codificación permitida sólo si conserva significado y atribución. Decision: investigar si eliminar/situar en frontera tipada o delegar al renderer, no implementar ahora. Consecuencia: puede modificar secuencia protegida sin evidencia de preservación; testigo estático por semántica de replace, no se afirma resultado XeTeX concreto. Estado OPEN.

**E-016 (GAP03).** `cmd=["tectonic","--untrusted","doc.tex"]` y sólo rama `if self._cached_resources is not None: cmd.insert(2,"--only-cached")`. CLI `_run_g5` inicializa resources=None, únicamente scope lab exige recursos. Required: operación íntegramente offline en host objetivo y control explícito de dependencias. Decision: delimitar contrato offline de renderer/recursos, no imponer Tectonic. Consecuencia: no existe exigencia positiva cache-only en la rama normal observada. Un control externo podría bloquear egress, y no se observó tráfico. Estado OPEN.

**E-003/020 (heredados de GAP-0.4-03).** Lectura de proyecciones sin digest de conjunto ni binding de generación y publicación/retorno sin digest del PDF. No se reclama que la barrera G3 sea inútil ni que se haya corrompido una base. El contrato compartido debe preservar atribución hasta entrega. DQ-0.4-E se refina con esta evidencia, no se crea un ID GAP adicional por el mismo origen. La verificación estructural de PDF y su relación con aceptación requiere contraste del resto de G5 y el plan de validación. No imponer parser adicional como solución aún.

### 10.3 Estudio inicial del render nativo D/M

Fachadas leídas en D:

| Path | Blob | Observación |
|---|---|---|
| `src/docvortex/render/__init__.py` | `2adbfeb98638fcad672b5484958d22940963db86` | Exporta PDF, LaTeX, HTML, docx, epub, markdown y structured. No exigir todos formatos. |
| `src/docvortex/render/pdf.py` | `8557cc91b045df74258ac7d7f1628a84ee39fcde` | `render_pdf(MiddleJson, asset_resolver, document_title, layout)` bytes. |
| `src/docvortex/render/contracts.py` | `aa09ee186745342efe9a08bd0f6a5c7f4a89433a` | Opciones tipadas/frozen, AUTO/ORIGINAL/REFLOW. |
| `src/docvortex/render/api.py` | `2f5edc3fccdee53b7da2f55ca686e9b2b7eb40d3` | Fachada render estricta sobre MiddleJson y opciones por formato. Lectura focal L15–140. |
| `src/docvortex/render/_internal/pdf/renderer.py` | `0a22b3c82e4b028971e6c62a05bce1c2106b6dff` | Implementación ReportLab, planner y subrenderers, fórmulas ZiaMath, tipos/diagnósticos y fallback. Rangos E022/023. |
| `src/docvortex/render/latex.py` | `14a5cf4e311d023271d136f993a4b665cf36ac1d` | TeX Live source, no compilación. |
| `src/docvortex/render/_internal/latex/renderer.py` | `0be3cf83fdff7c848bde6c46bde1676e1b64d2f9` | Preamble ctexart (fontset=fandol), jerarquía, tablas, annotations, anchors, fórmulas y fallbacks. |
| `src/docvortex/export/__init__.py` | `7d6af969f5015f1ddb49f16921f1b7fdd739bc3b` | Fachada materialize/validate. |
| `src/docvortex/export/files.py` | `826eacf14649e09ac4a77694c6da9c2d15922700` | materialize_middle/validate_materialized_assets; no afirmar validación científica. |
| `pyproject.toml` | `1b887eb8d9d1e19acadb49f2f3ea78db62be5ae8` | Python >=3.11,<3.15; ReportLab, PDFium, dependencias; licencia compuesta declarada, no auditada completamente. |

D no es sólo un formato de salida de MinerU: tiene capacidad explícita de renderizar la representación intermedia tipada. El reflow recorre PlannedBlock, usa tipos para image/table/chart/code, anotaciones, listas y fórmulas. Esto permite investigar reutilización de trabajo existente en vez de convertir todo a un AST plano incompleto para después reconstruir estructura. La implementación de PDF reflow usa ReportLab; no necesita pasar por nuestro TexBuilder por definición de su fachada. Esto NO prueba que el conjunto de subdependencias de fórmula/fonts/activos esté disponible offline ni que preserve STEM. No asumir que llamar `render_pdf` sobre original produce traducción; sólo consume el MiddleJson recibido. La transformación lingüística deberá producir derivada compatible con una única autoridad, conservar objetivos/protección y no mutar evidencia nativa.

Hallazgos de comportamiento nativo observados en fuente: `render_pdf` con layout AUTO intenta geometría original, ante ValueError emite diagnóstico y usa reflow; ORIGINAL explícito repropaga error; REFLOW omite branch original. Reflow es permitido por Scope y la diferencia debe ser explícita en configuración y evidencia si afecta propiedades. No confundir fallback de layout con cambio de extractor; no aprobar AUTO sin estudiar consecuencias. `_render_equation` intenta vector y ante PdfFormulaError puede caer en imagen, texto LaTeX o placeholder; `_render_table_block` puede caer en imagen, texto espacial y placeholder; `_image_or_placeholder` emite placeholder y captura error de asset. Estos son comportamientos útiles para una biblioteca general, incompatibles con considerar cualquier retorno bytes como producto conforme. La pregunta es si la API pública permite observar pérdidas de forma completa y bloquearlas sin fork o reimplementar renderer. Se observaron diagnósticos internos, no se acreditó su captura/autoridad en fachada. No extrapolar estas ramas a OriginalPdfRenderer, todavía no estudiado. LaTeX nativo también puede retornar placeholders, verbatim o links; no se acredita compatibilidad ctexart/Fandol con bundle histórico de Tectonic.

### 10.4 Alternativas de representación para estudio (no decisión)

| Alternativa | Beneficio potencial | Condición / falsador |
|---|---|---|
| A. Adaptar G5 actual | Reutiliza separación de estrategias, custodia y lease, compilación conocida | Debe representar spans, activos/relaciones y comprobar salida; eliminar transformaciones indiferenciadas y acreditar offline; medir coste de mantener lógica propia. |
| B. Renderer PDF de DocVortex por derivada MiddleJson | Tipos, annotations, tablas, listas, anclas y reflow nativos; evita TexBuilder en esa ruta candidata | Debe controlar placeholders/diagnósticos, clasificación, preservación y compatibilidad de perfiles compuestos; verificar Original/Reflow y recursos. No entregar original ni duplicar autoridad. |
| C. Renderer LaTeX/HTML de DocVortex + compilación controlada | Reutiliza representación especializada y separación de tipos | Compatibilidad real de fuentes/paquetes, ruta de activos, diagnóstico, matemática y marcado; no cadena Markdown→HTML→TeX especulativa. |
| D. Preservación física focal + render de prosa | Mantener contenido de activos sin reconocer interiores; legibilidad potencial de vector/imagen | Anclas y regiones fiables, evitar prosa absorbida y duplicada, resolución y clipping; no rasterizar PDF completo ni segundo extractor. Es capacidad transversal combinable, no necesariamente renderer autónomo. |
| E. No adopción / alcance condicionado | Evita falsa conformidad si capacidades no alcanzan | Rechazo sistemático tampoco satisface producto; escalar evidencia y alternativas a 0.6/R5.1. |

No seleccionar por cantidad de funciones o por cercanía a tecnología de preferencia. Comparar suficiencia, coste de adaptación, cobertura, complejidad y recursos; R5.1 fija solución y reglas, no este documento. No obligación de crear interfaz universal de todas las salidas ni que renderer de un proveedor deba aceptar todos otros formatos nativos. Si varias combinaciones acreditadas comparten la misma representación/renderer, no multiplicar adaptadores; si no, explicitar adaptación de su frontera sin duplicar dominio o autoridad.

### 10.5 Testigos existentes (lectura focal; NO RUN)

| Test P / blob | Alcance de aserciones consultado | Límite |
|---|---|---|
| `tests/integration/test_pppr_g4_physical_pdf.py` `5b19e36bd9cdf0357576a4894cd25b632c971466` L41–47,124–251 | Requiere Tectonic en PATH, usa fuente sintética y proveedor seleccionado/fake, heading sizes, texto, imagen y aspect ratio; prueba literal/math simple. | Skip si Tectonic falta, no documento científico general, no evidencia nueva de ejecución ni de símbolos complejos. |
| `tests/integration/test_b025_math_visual_preservation.py` `4547122193225079bfd979726d77860c8bbeb613` L39–92 | Math font preservado como IMAGE, PRESERVE, path, staging; no visual fallback si deshabilitado. | No generalizar detector ni acreditar PDF final real por staging. |
| `tests/unit/test_pppr_g4_protected_rendering.py` `fd57f349ff0044986185c0e7f17dfa331f10afe0` L20–141 | Literal no activa macros, espacios/line boundaries, math activa, mixed rechazo y comentarios seguros. | Test de representación TeX, no de todas las transformaciones post-render ni ciencia. |
| `tests/unit/test_tectonic_runner.py` `70a8355a39f02c16479a0397f275d4d5fdab4800` L27–129 | subprocess mock, cwd privado, error y timeout. | Mock no certifica recursos, red ni PDF físico. |

El resto de tests del censo se inspeccionará focalmente donde necesario antes de cierre, con su atribución exacta. No atribuir a CI éxito de tests posiblemente omitidos.

### 10.6 Segundo incremento: contrato público D y degradaciones observables

Las constataciones de §§10.3–10.5 se conservan como primer checkpoint; las incertidumbres parciales allí descritas se actualizan aquí.

**Fuentes exactas D** (commit ya fijado en §4; rangos de E025–034):

| Archivo relativo a `src/docvortex/` | Blob |
|---|---|
| `__init__.py` | `5a5cf8ce140673f62052016488010dabde3e58e7` |
| `api.py` | `04f236bca30b515049676dee0147e843ae0f51c9` |
| `result.py` | `366e21d7734d000edcbd1d6dab74e96379acd956` |
| `render/_internal/pdf/diagnostics.py` | `d9a5beba9f550f54c28fd6668e3e9c5f18e296ac` |
| `render/_internal/common/planner.py` | `e08e65bfec5a933f2ca68ecc0fa42f7b4a2adffa` |
| `render/_internal/common/context.py` | `ceb346f3976f82ea2e6801ce4ababaf5ea117329` |
| `render/_internal/common/anchors.py` | `42e53f20bac9a98909ead7052c1359e68d3194e2` |
| `render/_internal/pdf/original.py` | `75d2c868ebbff78abbd0852393d72b72435b93e3` |
| `render/_internal/pdf/formula.py` | `3dc4b0fd78f753ec3ece5592cd5a761c66306b8c` |
| `render/_internal/pdf/inline.py` | `e0f0df8ee313971ac422e6da9b780b43bae2a2fc` |
| `render/_internal/pdf/styles.py` | `46f82f4255683b9b7f8c32b721f480ff750c3a23` |
| `render/_internal/pdf/assets.py` | `d400b092add4cbbfadfea38d34c01c47706f3860` |
| `render/_internal/pdf/pagination.py` | `344da5f4d1c488cf49c82e82fe5d340f68b8e94b` |
| `document/pdf/layout.py` | `5daacd1ba004c6cd17344ac75650087455f0a7ef` |
| `export/_images.py` | `704449da4c8beec8166bd4500f5012506fb693ad` |
| `schema.py` | `98f790365e91ba57d5e9a9679248442aff692e88` |

**Corrección de incertidumbre del primer incremento (no se cambia E022/023).** `docvortex.render_artifact` es el alias público de `api.render`. Materializa una copia con assets, instala resolver en opciones PDF si falta, usa ownership aislado y `collect_pdf_diagnostics` antes de llamar al renderer; devuelve `RenderArtifact(content, output_format, mime_type, assets, diagnostics)`. La API inferior `docvortex.render.render_pdf` devuelve bytes, y `DocumentResult.export` llama `.write` de inmediato y devuelve `ExportResult` con paths, no los diagnósticos. Por tanto no es necesario inventar capturador ni depender de un método privado para obtener los diagnósticos existentes. No está demostrado que sean exhaustivos. `Diagnostic` no tiene severidad ni ID de objetivo/activo, sólo code/message/page_index (opcional); el adaptador podría clasificar consecuencias según contrato, no según prioridad DEBUG de biblioteca. La API pública no publica automáticamente al retornar el artefacto. No llamar `.write` como prueba de autoridad: el commit de biblioteca no sabe qué generación del Traductor está autorizada. No acreditar atomicidad cross-files por docstring. Verificar activos exigidos por el perfil antes del render y evidencia final después, sin replicar layout ni hacer segunda extracción rutinaria.

**Reflow vs original.** `read_layout_geometry` exige extensión version 1, tamaños positivos y finitos, sin índices duplicados, dimensiones para todas las páginas y bbox de todo bloque top-level. ORIGINAL explícito propaga errores; AUTO puede cambiar a reflow por ValueError de geometría. ORIGINAL expande hijos con bbox; si falta alguno ajusta grupo en bbox del padre y emite `pdf_layout_approximate`. `_fit_block` usa reducción de escala hasta un umbral y después permite bajar de 6 puntos; `_draw_fitted` informa `pdf_layout_small_text`/`pdf_layout_scaled`. No hay garantía de legibilidad por conservar paginación. REFLOW no requiere geometría de página para ese camino; construye story A4, 20 mm de margen, renderiza tipos, aplica KeepTogether y puede dividir grupos. No equivale a pegar texto sobre el PDF original. Preferencia de investigación: REFLOW explícito primero cuando su semántica pueda respetar el documento; ORIGINAL sólo si sus propiedades necesarias están acreditadas. No selección definitiva. No exigir perfil global de columnas de G5 a todo renderer (H-C rechazada en su universalidad).

**Continuaciones y exclusiones.** Planner DEFAULT puede fusionar párrafos, referencias, listas, y tablas multipágina; en `build_render_plan` source map es opt-in, no solicitado por reflow PDF. No supone validación científica del flag `continues_prev`. Reflow omite `PAGE_AUXILIARY_BLOCK_TYPES` (header/footer/page_number/aside_text), no page_footnote. El renderer no debe decidir por sí mismo qué contenido es pertinente según Scope. No se propone traducir folios decorativos, sí asegurar que un término/nota sustantiva no desaparezca por la categoría. Tampoco duplicar bloques para impedir su exclusión. El caso D14 y el error de continuidad D06 (§10.7) son falsadores de una integración ingenua que entregue directamente la derivada sin reconciliar relaciones. No se ejecutó esa integración.

**Matemática y anclas.** `EquationInlineSpan` se despacha por tipo, no por regex de apariencia. FormulaRenderer convierte LaTeX con ZiaMath; limita fórmula a 20.000 caracteres, cache de 512 entradas por documento, límites SVG de nodos y path. Display y tags se convierten a vectores; fallback puede ser imagen, texto o placeholder. Inline reduce vector a max_width si necesario y en excepción devuelve LaTeX delimitado visible con diagnóstico; esa rama de reducción no registra diagnóstico explícito. No confundir vector con texto extraíble: comparar sólo extracción textual del PDF no acredita fórmula. Se requieren evidencias por tipo: identidad de expresión protegida, representación físicamente legible, posición relativa y significado, sin prometer oráculo automático universal. Los destinos PDF de anchors se asignan con nombres estables; duplicado produce diagnóstico e ignora segundo, link interno desconocido se vuelve texto con diagnóstico. La existencia de hyperlink no prueba relación caption-cuerpo y viceversa. No exigir convertir cada referencia textual en enlace clickable si fuente no lo acredita.

**Activos, tipografía y paginación.** D acepta resolución local de referencias, datos embebidos; `prepare_block_image` no descarga URLs remotas, `prepare_image_bytes` valida decodificación y límites, WebP a PNG, SVG exige fallback PNG generado validado. El exportador nombra por página/tipo/índice y sufijo de conflicto; no sustituye digest ni identidad física fuente. `validate_materialized_assets` es API pública separada; no asumir que la llamada render_artifact la invoca (api.py no lo hace explícitamente). Las formas de persistencia de bytes pueden cambiar conservando evidencia, no debe forzarse PNG por compatibilidad histórica. Paginación agrupa notas breves e imágenes, divide conjuntos grandes y tablas; no garantiza relación colectiva n-aria ni que cada nota quede junto al cuerpo correcto. Font base Helvetica/Courier, CID asiático, DejaVuSans desde recursos ziafont; familia fallback usa misma fuente para bold/italic. No asumir cobertura matemática completa ni disponibilidad del paquete en EXE. Reflow materializa story completo y BytesIO PDF; no es streaming demostrado, no trasladar picos RAM de extracción. La viabilidad de 500 páginas sigue DQ-C→0.6/R5.3. No se copian fuentes ni binarios.

| Diagnóstico/condición observada | Interpretación forense (no política final) |
|---|---|
| `pdf_formula_fallback`, `pdf_table_fallback`, `pdf_table_source`, `pdf_content_placeholder`, `pdf_image_unavailable` | Requiere evaluar si se sustituyó contenido exigido; placeholder faltante no conforme. Imagen original acreditada puede ser representación válida, no todo fallback físico implica pérdida. |
| `pdf_layout_reflow_fallback`, `pdf_layout_approximate`, `pdf_layout_scaled` | Cambio de geometría o estrategia, no necesariamente pérdida; exigir decisión atribuible, no confundir con fallback de extractor. |
| `pdf_layout_small_text`, `pdf_layout_font_exception`, `pdf_title_geometry_conflict` | Señal de legibilidad/estructura; no fijar 6 pt como umbral normativo propio por ser parámetro nativo. |
| `pdf_duplicate_anchor`, `pdf_unmatched_link` | Resolver significado de relación y destino; no aceptar inventar anchors ni exigir enlace si no corresponde. |
| Ausencia de diagnóstico | No es prueba de ausencia de omisión, pérdida semántica, glifo faltante o asociación errónea; E028/030/035/036. |

### 10.7 Contraste directo con evidencia privada ya disponible

Lectura de registros existentes, no ejecutar auxiliares de R3/R4 ni renderizar nuevos PDFs. Se extrajeron focalmente miembros JSON de los RAR con libarchive; no se hizo auditoría de todos los bytes de assets ni examen visual nuevo de los PDFs. Los hashes siguientes se calcularon sobre los JSON recuperados. RAR y procedencia en `04_EVIDENCIA_PRIVADA/INDICE_EVIDENCIA.md` de V7.

| Caso / archivo (ruta relativa al caso dentro del RAR) | SHA256 | Observación |
|---|---|---|
| D06 `native_middle.json` | `0be3e425e3d2c7eff692a6039179812c4d271dbbf90dcbe4c6820dd1de88c35e` | Basic OCR, 3 páginas, 612×792 pt; índices de página 0-based. |
| D06 `official/middle_json.json` | `35722002706e1692e6fb09724666c72644a783bd93267d7ba5d742513bf121a2` | 11 refs JPEG: 8 ecuaciones y 3 charts. |
| D01 `native_middle.json` | `696cb605ed601472545d3aae29d3994a2b520f3b07f91cad4cdd49dbf070f642` | Basic txt, 3 páginas 612×792; flags de continuidad. |
| D01 `official/middle_json.json` | `69c541af94f7e1f549816b252378be9a692f12de1917cd00df3fe48b5599164b` | 8 refs JPEG de ecuaciones. |
| D14 `native_middle.json` | `f7b6356f868a73f512dab18947b7959606547a65df63be781b73f0661737ea26` | Basic txt, 3 páginas 595.276×841.890 pt. |
| D14 `official/middle_json.json` | `af1e6789dab15fb3639d02ffeb269b050ce44e5bcc5c4014babe8b50e0cf5` | 10 refs JPEG: 6 ecuaciones, 3 imágenes, 1 chart. |

**D06** proviene de `R4.5_OCR/pprof_r45_e_D06_v1.rar` → `pprof_r45_e3_basic_ocr_D06_v1.rar`. Page_idx=1, charts indices 4,5,6 con bboxes horizontales distintos, caption 7 sólo en chart 6 con bbox [0.142,0.469,0.851,0.501], abarca conjunto. No inferir que conservar ese árbol mantiene asociación de tres cuerpos. Page_idx=1 text idx15 acaba `the spread of the empirical`; page_idx=2 text idx0 comienza `through for Gaussian Hermitian Wigner matrices` y `continues_prev=true`. El algoritmo DEFAULT de D fusionaría esos contenidos según flag al no haber anchor; no se ejecutó. Esto refuerza la evidencia de continuidad incorrecta de 0.2, no nuevo fallo científico adjudicado. Conservar bytes de región y estructura de la fuente sin delegar arbitraje al renderer.

**D14** proviene de `R4.5_MULTIPAGINA/pprof_r45_e3_basic_multipage_v1.rar`. Page_idx=0 bloque image idx2 incluye caption idx4 con frase explicativa `These steps are illustrated in Figures 3.12(b) and (c). We immediately see that` y tres spans de fórmula, incluido producto escalar igual a 0. Page_idx=2 chart idx4 incluye caption idx5 `3.9.1 Rotations in` y fórmula R²; la forma textual sugiere encabezado, no adjudicar nueva verdad científica de función sin original. Page_idx=1 idx12 `aside_text` contiene `rotation`; page_idx=2 idx3 `aside_text` contiene `rotation matrix`. El código D omite ambos en reflow por tipo; no se declara salida observada. Page footnote, footer y header también requieren política de pertinencia, no traducción sistemática de decoraciones. Se mantiene lección de 0.2: etiqueta nativa no autoriza excluir prosa ni convertirla en otro rol sin evidencia.

**Conservación física:** JPEG oficial de ecuación/cuerpo es referencia útil para considerar preservación sin reinterpretación. No significa que JPEG sea mejor que vector, ni que el recorte sea fiel o corresponda al conjunto correcto; no se revisaron bytes/píxeles aquí. Una derivada de render debe mantener asociación con región acreditada y objetivo traducido. Distinguir (a) identificador de fuente/región, (b) identidad de bytes, (c) ocurrencia lógica, (d) representación física de salida. Reutilizar mismo activo en dos ocurrencias no permite eliminar una ocurrencia. Si el renderer prioriza HTML/LaTeX por encima de imagen original, la política de preservación debe quedar explícita en la derivada compatible, no mediante alteración de la evidencia original. Verificar si esquema permite esa derivación sin falsificar procedencia ni inventar campos. No se aprueba usar crops por rutina ni recortar prosa en el interior de figuras.

**R3.5:** `R3.5/r3_5_extract_cp01_v1.rar` SHA256 `fef962a3d2d6d130356f21b6dd8da6390d72e6a42f00009cb485202352edac64`. `r3_5_extract_summary_v1.json` SHA256 `335a19a8965d5964a6141b76a68b612ac32a0b612a775b990ef57d54d2286298`; `pretranslation_boundary.json` `d067813d8bc457b6d65a9382b70717fa12a0f1fb8e0fa7b7ec2c5556cdbc6e48`. Registro de BabelDOC 0.8.1, captura parser/scan/layout/paragraph/styles, 3 páginas, 21.531 s, pico Job commit 1.708.691.456 B, 182 assets verificados en preflight, child return 73 intencional en frontera anterior a traducción según registro; no final PDF, no T2, no generación LLM. No se descomprimieron ni readjudicaron los cinco IR .zst aquí. El ensayo integral previo C-P01 no llegó al writer según investigación heredada; su RAR integral no está en V7. No considerar este tiempo medida de reconstrucción ni descartar BabelDOC por fallo del escritor no observado. C-P02 sigue reservado NOT_RUN. Sólo referencia de separación entre IR, traducción y salida, no candidato ya acreditado de producto.

### 10.8 Consumidores y testigos adicionales P (lectura focal, NO RUN)

| Test / blob | Aserciones y alcance focal |
|---|---|
| `tests/integration/test_b022_image_staging.py` `3a1976600883437e43ca5906a3fda91d7c9a3be6` | L30–94 digest/dedup, bytes alterados o ausentes, no invocación de mock al fallar. No compilación real. |
| `tests/integration/test_b023_raster_image_pipeline.py` `89534f808666e2b416cdf7c33a6365a5e8171aed` | L49–123 raster→AST→PRESERVE→staging, activo deduplicado con 2 nodos distintos, vector bloqueado. No prueba de generalidad. |
| `tests/integration/test_b024_g3_g5_math_roundtrip.py` `0d4285dbae7667bc36e11e31148c717294a02b60` | L18–28 preservación exacta de bytes al render y error por delimitador sin cerrar; no PDF físico ni equivalencia visual. |
| `tests/integration/test_g5_assembler_lease_recovery.py` `8988d8ba4b40ec4491edbf23b5e171ac2594009b` | L101–213 claim/heartbeat, recuperación, fencing, expiración, presupuesto de retry, condición de cabecera; no power-loss real. |
| `tests/integration/test_g5_assembler_worker_integration.py` `96867fdfa479b1bd4e5a528f83dc674e9f59857d` | L35–57,77–227,242–346 método real, compiler fake, proyecciones completas, autoridad y failure. No evidencia científica. |
| `tests/unit/test_pppr_offline_compiler.py` `a73b6ad014fab4ed2bf3b284c3e02e7a8971155e` | L14–93 identidad fonts/cache, comando --only-cached frente a default; salida mock `%PDF-1.4`. |

`apps/lab/pppr_offline_compiler.py` blob `499747f3edbf3d2ba7d02c59f62f7923ca269cf6` L16–81 verifica 294 archivos y 43.350.180 B del cache más 4 OTF (1 en cache, 3 extras); L95–149 oráculo PyMuPDF de texto, tamaño/jerarquía de tres headings, fuentes exactas y raster 80×40, aspect ratio. Es testigo sintético de compilación y no licencia ni bundle de cobertura científica. No se puede extrapolar a disponibilidad de ctexart/Fandol de D LaTeX, ni a Windows actual. La alternativa D PDF evita requerir Tectonic en esa ruta, pero introduce/retiene dependencias ReportLab/ZiaMath/fonts y su coste debe ser acreditado. No hay razón para mantener dos renderers productivos si uno satisface todas las combinaciones acreditadas; si no, evaluar coste marginal y alcance antes de agregar otro.

`apps/compiler/__main__.py` L60–87 daemon polling, L89–106 `_fail_document_safely` histórico, L246–309 composition root duplica construcción CLI; no atribuir ejecución del helper histórico sin caller. `apps/compiler/sandbox/server.py` L22–79 compila fragmentos con plantilla, subprocess sin flags --untrusted/--only-cached, timeout 5 s y remueve sólo temp_tex. No es ruta de publicación G5, no se acredita exposición activa; wiring estático recotejado §10.13, HTTP/dinámico residual no verificable y necesidad de chequeo sintáctico por decidir R5.1. No conectar healing/LLM a errores de compilación por rutina. Checkpoint v0.2.0: censo propio 18/18 con lectura directa o vacío; lectura focal de 10/18 archivos de tests. Completado el residual estático focal en §§10.13–14; no confundir cobertura del censo con acreditación física.

### 10.9 Comparación de fronteras y falsadores adicionales (NO RUN)

| Alternativa | Capacidad positiva constatada | Falsador antes de adopción |
|---|---|---|
| D REFLOW explícito + render_artifact | Tipos, notas, listas, grupos, anchors, diagnóstico; no TeX externo en fachada | D14 aside_text y funciones, D06 falsa continuidad/caption colectivo, inline extenso, tabla ancha; preservar significado y relaciones sin reimplementar planner. |
| D ORIGINAL explícito | Geometría nativa y ajuste, conserva distribución de página cuando válida | Español más extenso, textos <6 pt, bbox hijo ausente, varios cuerpos; no shrink como éxito por defecto. |
| D LaTeX + compilador | Tipos y marcado estructurado | ctexart/fontset=fandol y paquetes, activos y fallbacks; coste/offline y compatibilidad real, no presumir Tectonic. |
| G5 adaptado | Fencing/receipt/asset custody/estrategias de tipos | GAP01–03 y frontera física, mantener sólo capacidades necesarias, no duplicar D. |
| Activos físicos focales junto a representación de prosa | Evita reinterpretación de interiores cuando recorte válido | Activo con prosa pertinente, caption colectivo, símbolo fino, vector/raster; comprobar legibilidad y procedencia. |

Criterio de decisión futuro: (1) integridad/alcance científico no compensable; (2) compatibilidad explícita de entrada y salida; (3) atribución de fallos y recursos; (4) coste de adaptación comparado con mantener implementación; (5) licencia/offline/host. No ponderar a favor de D por ser upstream ni a favor de G5 por inversión histórica. Si el único modo de adecuar D exige reconstruir su planner/render, reconsiderar. Si mantener G5 requiere recrear capacidades que D ya acredita, reconsiderar G5. No mantener ambas por una supuesta necesidad futura. Perfiles compuestos: no traducir por formato de render, ni elegir renderer por origen de cada bloque de manera implícita. Una representación derivada con relaciones verificadas, no otra autoridad independiente. Aún no hay integración de composición acreditada.

### 10.10 Tercer incremento: mandato de reconstrucción semántica y plantillas genéricas

**Precisión expresa del owner, 2026-12-03 ART:** reconstruir no significa reproducir gráficamente el PDF ni la plantilla editorial; la salida debe ser coherente, fiel y respetar estructura interna. Se permite estudiar plantillas genéricas LaTeX por tipo (paper/libro/etc.) si no introducen complejidad desproporcionada. Esto confirma Scope v2.1.0 L15–20, 26–30, 34–38 (P, blob de §4), no cambia Scope, no aprueba Tectonic ni ninguna clase o plantilla concreta. No se otorga preferencia absoluta al renderer D por disponer de ORIGINAL; esa capacidad deja de ser criterio determinante. El objetivo es reducir complejidad del ensamblado, no afirmar menor coste medido. Principles P L5–23: cero sesgo, YAGNI, pureza core, DTOs inmutables, explicitud, no fallos silenciosos y trazabilidad.

**Diferenciar tres órdenes:** (a) orden lógico de lectura y jerarquía acreditados, (b) correspondencia física fuente→región y (c) posición/página de salida. Sólo (c) es libre en reflow, dentro de legibilidad y asociación. No copiar folios ni referencias de página como si apuntaran automáticamente a páginas nuevas; conservar identificadores científicos originales, permitir remapeo trazable cuando correspondan a navegación interna; no inventar vínculos o numeración. Un título de capítulo conocido debe mantener función, no convertirse en texto indiferenciado; cuando no hay nivel acreditado, no inventar capítulo a partir del tipo documental. La numeración aportada por la fuente no se duplica mediante contadores automáticos. No exige conservar índices editoriales ajenos a la función, ni autoriza descartarlos por tipo sin adjudicar pertinencia. Las referencias bibliográficas no se renumeran automáticamente, ni se inventan entradas. Preservar captions colectivos una vez con todos los cuerpos asociados, notas de tabla con tabla, footnotes con su referente, fórmulas inline con prosa y referencias explícitas. Los activos protegidos deben poder leerse; identidad de bytes no garantiza legibilidad al reducir escala.

**Candidato T (TeX genérico, reutilización parcial de G5).** P `core/compiler/rendering/implementations.py` blob §6 L33–52 ya usa `article` de 11pt A4 con amsmath/amssymb/graphicx/hyperref y dblfloatfix sólo si multi-columna. No recupera la clase original. `HeadingRenderStrategy` L78–103 emite niveles conocidos H1–3 en macros con asterisco; `AdaptiveFloatStrategy` L164–188 delega ubicación a floats y elige ancho por geometría; `CompilationService` L95–150 exige perfil y, para doble columna, ancho acreditado de imagen. El test `test_pppr_g4_image_width.py` L188–200 demuestra el contrato sintético de una columna sin esa decisión; L210–231 distingue rechazo en dos columnas. Por tanto no exigir el detector histórico de columnas para una plantilla que no utiliza esa propiedad. Esto no autoriza descartar física fuente, dimensiones del activo ni validación de escala. `TexBuilder` L16–33 ya separa inicio, cuerpo y fin; no hace falta inventar motor tipográfico. Los tres templates article/report/book son clases estándar (documentación contextual, no pin de instalación: https://tug.ctan.org/info/latex2e-help-texinfo/latex2e.html, sección Document classes). `report`/`book` permiten capítulos; `article` se organiza por secciones. Empezar con una clase común podría ser suficiente; añadir variante sólo si una función acreditada no se expresa adecuadamente. Selección por configuración/estructura válida, no por heurísticas de editorial. No crear tres pipelines. La plantilla NO es traductor ni clasificador científico. En TeX el orden de inserción no asegura orden físico de floats; un grupo visual debe mantener relación perceptible y anclas; no requerir la misma página de origen ni imponer un paquete concreto. Para texto largo, dejar composición a TeX; verificar overfull, glifos, literal, fórmulas y páginas finales; retorno 0 no basta. Evitar rerun de inferencia por defecto ante un fallo de compilación. Mantener `--only-cached`/`--untrusted` y recursos versionados si se conserva Tectonic (documentación contextual https://tectonic-typesetting.github.io/book/latest/ref/v1cli.html; comportamiento exacto del runner P E015–017/039; no acredita bundle, host ni seguridad absoluta).

**Candidato D (PDF REFLOW).** Usar `render_artifact` público con elección explícita REFLOW, no AUTO ni ajuste de regiones originales como requisito. Puede delegar composición, tabla estructurada, imágenes, notas, listas, anclas y fórmula vectorial; no se presupone preservación de toda entrada. E027–036 muestran omisiones, continuidades, placeholders y cambios de escala. Si los controles para acreditar salida requieren reconstruir visitor, planner o motor matemático, no forzar D. Se podría preparar derivada acreditada, sin mutar MiddleJson fuente ni fabricar tipo/relación por conveniencia. No introducir un fork ni leer private internals en ejecución por rutina.

**Candidato D-T (LaTeX nativo D → compilador).** Sólo si el renderer PDF nativo resulta insuficiente y la conversión LaTeX aporta una capacidad que el G5 simplificado no puede cubrir con menor coste. En D `render/_internal/latex/renderer.py` E024, preámbulo ctexart/Fandol, verbatim, tabla fallback, anclas, posibles placeholders; el bundle histórico Tectonic no acredita esos recursos. Sería incorrecto adoptar D→TeX→Tectonic únicamente por continuidad histórica. No se propone motor adicional (HTML u otro) sin necesidad demostrada.

| Dimensión no compensatoria | T: LaTeX genérico adaptado | D: PDF REFLOW | D-T: TeX nativo |
|---|---|---|---|
| Función y relaciones acreditadas | Requiere ampliar frontera G5, no clases por proveedor | Requiere derivada válida y controlar planner | Requiere derivada y export sin pérdida |
| Matemática y activos | Aprovecha TeX y custodia actual; requiere distinguir región activa/visual | ZiaMath, posibles fallback/escala; conservar activo cuando esté acreditado | Sintaxis y dependencias del TeX generado; no prueba fidelidad |
| Legibilidad y orden | Una columna, flujo; floats, anclas y tablas anchas deben verificarse | Reflow nativo, omisiones por tipo y paginación de grupos | Igual exigencia sobre TeX final |
| Control de fallos | stderr/exit status insuficientes; GAP02/03 abiertos | RenderArtifact.diagnostics útil pero no exhaustivo | Diagnósticos export/compilación y custodia |
| Complejidad | Reutilizar estrategias realmente útiles; retirar perfil de columnas si no necesario | Evitar duplicar el renderer, controlar adaptador | Añade frontera extra; justificar valor |
| Host/offline | Bundle de laboratorio focal, no 500 páginas | Story/assets/PDF en RAM, fonts y librerías nativas | Ambos conjuntos de dependencias |
| Evidencia | Testigos sintéticos, no integración E3/E1/T2 | Contrato fuente D, no PDF traducido | Contrato fuente D, no compilación de esa salida |

No hay ganador acreditado; candidatos T y D se comparan prioritariamente sin mantener ambos por precaución. La precisión del owner justifica elevar T a alternativa de igual rango investigativo, no una preferencia estética ni adopción. ORIGINAL sólo queda como contraste y capacidad potencial si una propiedad acreditada excepcional la exige; no como objetivo de reproducción. Coste de integración, consumo real y aceptación de documentos representativos son DQ-A/B/C, no datos medidos. No construir abstracción para renderer por modelo, ni usar una salida secundaria como fallback automático.

### 10.11 DocVortex: tablas, tipografía y layout residual (lectura focal directa D exacto)

Prefijo `src/docvortex/render/_internal/pdf/` en D de §4. `table.py` blob `e607fd63f93296677b09e2a568cae86012bd5632` L60–81/104–218/279–318: parseo a grids, rowspan/colspan como SPAN, repeatRows, splitByRow/splitInRow, anchos de columna y nesting acotado; no acredita que HTML reconocido coincida con tabla original. `table_content.py` `f703d7c965c42d9463fcfe7a101dfd00efed3056` L109–203/225–243: caches de celdas/medición, altura mínima condicional, liberación templates; no asumir memoria constante. `table_layout.py` `6a6c0cf15efc2db4e007b022c24114eaf76a3d1a` L143–190/271–320: prueba tamaño y alternativas en espacio disponible, fallback y diagnóstico; útil para ORIGINAL, no obligación de reimplementar si REFLOW basta. `font_plan.py` `6c808c5277790883b2978776da103921bd28132d` L100–153 agrupa tipografía de títulos con referencia a cuerpos y mediana; `title_layout.py` `83e102f57f47cc1e3f07a911ff8eb29f25861312` L69–177 trata colisión/áreas seguras; `formula_layout.py` `c116ec436d67773e435f546d4fb3d54f6453ecbf` L25–99 identifica columna y zonas seguras. Son mecanismos de layout físico de ORIGINAL; no trasladar a nuestro core. Para REFLOW permanece evidencia E029–034 sobre tamaño, glifos y paginación: verificar fórmulas vectoriales, acentos, super/subíndices, cantidad, ancho, signos, celdas y texto traducido, sin comparar píxeles ni imponer extracción textual como oráculo de dibujo. El contenido nativo puede conservar un activo sin reconstrucción de tabla; la elección debe ser atribuida y evitar absorber prosa. No se realizó render ni se demuestra que diagnósticos cubran cada degradación. DQ-A/C justificada: los casos límite físicos y dependencias efectivas no son resolubles estáticamente.

### 10.12 Otros proveedores y frontera física; lectura de fuentes y evidencia disponible

E1 = OpenBMB/MiniCPM-OCR `f7d893a8d2e6e3887cfcabe4613b19f19e6694a9`. `sdk/minicpmvocr/__init__.py` `20f182257f229cd9f56cfd5008c6885f6e0d9b64` L9–35 y `pipeline/__init__.py` `52fc1d044f0a7468d3560e20630cda4efee2b11b` L3–25 exponen `assemble_document_json`, `assemble_markdown`, cross-page merge, conversion OTSL→HTML. No aparece renderer PDF en esa fachada; no afirmar ausencia global en repositorio. `pipeline/_blocks.py` `af71d536e8bafa422c1767b50ebf57b8ee763270` L41–98/201–266/439–476/559–620: raw_content, content postprocesado, bbox y estado; asocia imágenes, exporta JSON/MD incluso partial_failed. `pipeline/_response.py` `2d9c5c4bc886e89ef8ac3ff6d4e1bf25c31e85dd` L64–85/98–119: respuesta de página incluye bbox/regions/status, metadata page_index con respaldo 0; agregación ordena por page_index, Success depende de conteo de respuestas igual a tareas. No acredita todos los bloques, regiones, traducción, ciencia ni unicidad física. No usar Markdown concatenado como autoridad única. `postprocess/__init__.py` `ea4774159f3ceb04a088784b058af45e27d5e46e` L1–10 confirma interfaces. E1 regional puede aportar texto/formula y procedencia, no clase de presentación ni nueva autoridad. Registro R4.5 D14 layout_raw/page_001 SHA256 `5fc2dfda0eccbcd22cc3bf706dfb11a4455c116d3c24167cc3a37aa09f41b938` (ruta bajo `pprof_r45_e1_selective_D14_v2/D14/runs/doc_14_fig_math/runtime/intermediate/layout_raw/doc_14_fig_math_page_001.json`): boxes label/score/order/coordinate/polygon_points; incluye figure_title y varias inline_formula, no prueba que estas regiones sean unidades disjuntas ni que sus asociaciones sean correctas. Traslación/rotación/escala deben conservar procedencia; la composición no exige convertir todos los proveedores a MiddleJson.

E0/P PyMuPDF: `infra/extraction/providers/pymupdf_image_assets.py` blob `e74bcf8fb9226daa7525a871081057a7b057086f` L17–61 verifica firma, digest, bytes preexistentes, `fsync` y hard-link create-once; no copia página ni acredita PDF final, no asumir que el FS Windows real permite el hard-link. E0 focal candidato a extraer/recortar activo acreditado, no nuevo extractor propio. R4.5 E3 activos JPEG E037 no deben recodificarse todos por inercia de G5 PNG; formato compatible, calidad legible, identidad y pertenencia a región/ocurrencia son distintas. Si se usa un recorte físico o vectorial, mantener transformación y límites de cobertura; ni bytes nativos ni detección de región garantizan significado. H-I no verificable: composición, precisión y legibilidad no han sido ensayadas.

E4 contraste reducido, no promover ni cambiar ranking R4.5: `pprof_r45_e4_reduced_v1/r45_e4_summary.json` SHA256 `abf0f44e6290bab322532327b34640d1837124816a8ce70c5f44b0be38233992`, caso T registra native_document.json, official/document.html/json/md e item_000.png con manifiesto de hashes y `quality=NOT_EVALUATED`; D06 fullpage `D06/case_summary.json` SHA256 `c1a7df61a2f3d8382beedf61af09205840d7adbfa49b8b67af3e716fde17f1f6`, status COMPLETE, 3 páginas, quality NOT_EVALUATED. Estos son registros de exportación, no lectura nueva del contenido físico, no evidencia de PDF reconstruido. No atribuir renderer PDF de versión exacta E4 sin fuente inspeccionada. E4 es alternativa reducida no prioritaria; HITO 0.6 debe reconciliar alcance y costes sin nueva campaña. E5 referencia ligera, E2 excluido, Flash/Standard relegados y BabelDOC referencia histórica (E038): no reabrir ranking ni writer C-P02 reservado. No afirmar que otros exportadores son equivalentes a un renderer científico completo. Los detalles nativos adicionales de candidatos no prioritarios sólo serán necesarios si R5.1 evalúa su adopción; no verificables en esta intervención, DQ-B/C.

### 10.13 Publicación, recuperación y consumidores residuales

P `infra/db/assembly_recovery.py` blob `9db48090e349bf5e3ca4cdb719ffa24a3eccb319` L153–194/229–298: publicación con CAS/lease y `os.replace` antes de commit; recuperación verifica leader/epoch, snapshot de owner/attempt/expiry/version y FSM no terminal, incrementa retry_count, reencola o cuarentena. No vincula digest final ni lee el archivo para reconciliarlo; `COMPLETED` terminal no es elegible. Una caída después de rename antes de COMMIT puede dejar PDF visible con estado no confirmado; regenerar por G5 con resultados durables puede ser válido, no repetir G3 automáticamente. Distinguir (1) render privado, (2) verificación de representación y bytes, (3) promoción autorizada, (4) confirmación durable atribuible y (5) lectura final que confirma identidad. No se exige transacción distribuida FS/SQL; sí protocolo recuperable con límites de crash. No afirmar durabilidad frente a pérdida de energía por rename solo. Testigos de leases existentes no acreditan un ensayo físico Windows ni estado de SQLite tras power loss. La identidad de render (versión de renderer, opciones/plantilla, assets y recursos efectivos) puede diferir sin cambiar traducción, pero el PDF nuevo no hereda certificación científica por identidad de texto; no exigir fórmula criptográfica concreta aún. Hereda GAP-0.4-03/04, no nuevo GAP por misma causa.

P `infra/db/document_repository.py` `d5c3f89f0fc20eacfd1a27b5cf9557ec6cb00cc3` L17–74: guarda original_chunks con INSERT OR REPLACE y lee hash esperado/real; G5 service actual no usa repositorio para materializar, aunque se conserva constructor. No borrar hasta resolver consumidores legacy; revisar 0.4 consolidación. G edges focales §6.1: sólo aristas internas resueltas hacia `apps.compiler.log_parser` (13) y `apps.compiler.sandbox.server` (2); no acreditar ausencia de invocación HTTP/dinámica. Sandbox procesa un fragmento por FastAPI y Tectonic separado, no publicación; LogParser no es barrera G5. Candidato a no conservar en ruta productiva salvo consumidor efectivo acreditado; residual wiring externo NO VERIFICABLE con grafo, DQ-D, R5.1/R5.4. Ningún componente se elimina aquí.

### 10.14 Ocho testigos pendientes: lectura focal P, NO RUN

| Archivo | Blob | Alcance de aserciones / límite |
|---|---|---|
| tests/integration/test_g3_b4_4_profile_projection_assembly.py | `7df7a4c9b22cbd1a7e5c70b29e5124428f82c712` | L56–163/166–248: perfiles replay/idempotencia, corrupción, proyección y ast_hash/version, reanudación TeX sin servicios; no perfiles E3/E1/T2. |
| tests/integration/test_pppr_g2_semantic_registry.py | `8ff79e3da28a0f720281e2f16677555a74645211` | L30–225: registry persistente y drift incluso en hot cache; create-once y conflictos; no ciencia final. |
| tests/integration/test_translation_layer.py | `8b380dff242dec39b5bd3b92d5c24fac8afeb288` | L20–32/53–93/95–129: FakeLLM, AsyncDispatcher y mock assembler repo; sólo afirma índices de outcomes, mock_decision no es ensayo de ensamblado ni G5 real. |
| tests/unit/test_assembler.py | `e3a42ebe5c15b27baee32b857fd393f438fbbcd1` | L50–85: SUCCESS/DEGRADED/REJECTED, no publicación. |
| tests/unit/test_b022_image_rendering.py | `ac6a560e1f583061d936c8a7aa46f45feee5ab7d` | L26–68: figuras single/double, ruta canónica, MIME y rechazo. |
| tests/unit/test_pppr_g4_heading_rendering.py | `49bb6a0fb6aeeffdbcc9837b9b0774528758b361` | L39–95/100–190: nivel y texto traducido, no fabricar geometría, prosa independiente puede seguir. |
| tests/unit/test_pppr_g4_image_width.py | `fd3ef3b925f775febb9c1bde5e25076535ca789e` | L71–132/176–252: ancho conocido, warning, una columna no exige span, dos columnas inciertas bloquean, prosa independiente. |
| tests/unit/test_text_render_strategy.py | `b7f96318e9b3d40a94c6b0ac73a2c39ebf794740` | L24–117/131–158: escapado y delimitadores, determinismo de string, no PDF ni ciencia. |

18/18 archivos de tests del censo focal leídos por contratos/testigos; no se ejecutan, ni se afirma que se inspeccionó cada función. 14 consumidores no-test del censo cubiertos por módulos propios, CLI, lab o lectura directa de repositorio. 265 aristas conservadas; no extrapolar a consumers externos/dinámicos. 18/18 módulos propios con lectura focal relevante (incl. vacío); método §8.1 no exige estudiar código ajeno al mandato. Residuos de comportamiento dinámico/entorno explícitamente NO VERIFICABLE; no equivalen a módulos productivos no revisados. Los mecanismos estáticos relevantes al mandato se han cotejado; la suficiencia física no puede establecerse sin nueva autorización. No se ejecuta falsador.


## 11. OBSERVACIONES COMPLEMENTARIAS

OBS-0.5-01 (P2): `apps/compiler/log_parser.py` L21–100 clasifica errores TeX por strings; runner productivo inspeccionado no llama LogParser. No implica código muerto; consumidores dinámicos del sandbox/healing no verificables (§10.13). `apps/compiler/sandbox/server.py` extracto L34–66 expone `/compile` y llama tectonic sin el `--untrusted` de G5; ruta distinta, no afirmar accesible en producto. Wiring estático focal recotejado en §10.13; HTTP/dinámico residual NO VERIFICABLE. Decisión de aislamiento en R5.1/4. No usar sandbox como vía de publicación ni conectar healing automáticamente.

OBS-0.5-02 (P2): no exigir coincidencia píxel a píxel ni un detector de layout global si el renderer de reflow puede conservar relaciones sin él. No descartar perfil actual sólo porque exista modo nativo, pues puede seguir gobernando decisiones físicas de G5. DQ-B.

## 12. MATRIZ DE TRIAJE

| Clase | Cantidad / disposición |
|---|---|
| Registro E | 54 filas, 11 P1 y 43 P2; 40 anteriores preservadas literalmente. |
| GAPs nuevos consolidados | 3 (P1) consolidados; causa local G5, no propagación de mismo gap heredado. |
| Heredados | GAP-0.2-01/02, GAP-0.3-02, GAP-0.4-03/04; conservar causa y trazabilidad. |
| Hipótesis | 13 terminales; 0 abiertas. G/I/J NO VERIFICABLE con DQ justificadas. |
| DQ/DC | DC-A–D y DQ-A–D con destino, no decisión normativa; R5.1 no iniciado. |

## 13. MATRIZ DE PILARES

| Pilar | Observación / evidencia | Estado |
|---|---|---|
| Fidelidad de contenido y relaciones | E006–011/015/018/023; heredados 0.2/0.3 | Parcial, GAP01/02; ciencia NO ACCREDITED |
| Procedencia geométrica y activos | E011–014/021 | Garantías parciales, composición NO VERIFICABLE |
| Operación offline y recursos | E016/017/022–024 | GAP03, host y licencias pendientes |
| Autoridad de publicación | E001–005/019/020 | Garantías locales parciales, GAP-0.4-03/04 heredados |

## 14. GAPS CONSOLIDADOS

| GAP | Descripción | Evidencia | Pilar / contrato | Scope | Fase destino | Estado |
|---|---|---|---|---|---|---|
| GAP-0.5-01 | Contrato de representación G5 no puede transportar explícitamente relaciones acreditadas de captions/grupos, regiones tipadas y función de lista | E-0.5-006/007/010/011/018 | Scope §2/4, FPPPR02 R1/4/9 | CROSS-CUTTING | R5.1 → R5.2/3; 0.6 viabilidad | OPEN P1 |
| GAP-0.5-02 | Transformación global post-render no distingue literal, marcado activo y contenido protegido | E-0.5-015 | FPPPR02 R1–4/8, Scope §2/4 | LOCAL | R5.1 → R5.2/3 | OPEN P1 |
| GAP-0.5-03 | Contrato normal de compilación no impone condición offline/cache-only ni inventario de recursos, a diferencia de lab | E-0.5-016/017 | Scope §3/4, explicitud | CROSS-CUTTING | R5.1 → R5.2/3/5; 0.6 viabilidad | OPEN P1 |

GAP01 no se funda sólo en que AST actual ya pierda información; se funda en campos y estrategias locales de renderer incapaces de conservar explícitamente vínculo incluso si la entrada futura lo acredita. No se afirma incumplimiento científico de D06 integrado. GAP03 es insuficiencia positiva de contrato local, no afirmación de conexión remota real. Pueden refinarse con evidencias sin reasignar IDs. GAP-0.4-03 recibe E003/020, GAP-0.4-04 recibe frontera de autoridad, sin añadir otro por la misma raíz. No convertir fallbacks de una biblioteca aún no adoptada en GAP del repositorio.

## 15. ESTADO DE HIPÓTESIS

| ID | Hipótesis | Estado | Evidencia / siguiente paso |
|---|---|---|---|
| H-0.5-A | Todo DEGRADED aceptado por assembler se publica conforme | RECHAZADA | E004, service exige SUCCESS. |
| H-0.5-B | G5 actual acredita todo contenido de la fuente por cobertura AST | RECHAZADA | E002/003/006/018 y 0.2. |
| H-0.5-C | Perfil y geometría de origen son requisito universal de cualquier renderer | RECHAZADA (universalidad) | E022/029/034: REFLOW explícito no exige geometría de página ni InferredDocumentProfile histórico; suficiencia científica concreta no acreditada, H-G. |
| H-0.5-D | Renderer D expone una fachada PDF independiente de TexBuilder | CONFIRMADA (estática) | E022, API y ReportLab; no compatibilidad física. |
| H-0.5-E | Cualquier retorno PDF bytes de D basta para conformidad | RECHAZADA | E023, placeholders/fallbacks reflow. |
| H-0.5-F | TeX generado conserva literalmente el marcado hasta compilación | RECHAZADA | E015, transformaciones globales. |
| H-0.5-G | Reflow puede conservar toda propiedad necesaria de perfiles acreditados sin layout original exacto | NO VERIFICABLE | Scope y owner permiten reflow; suficiencia física/científica de perfiles concretos no probada, DQ-A/B → 0.6/R5.1/R5.3. |
| H-0.5-H | Publicación actual identifica inequívocamente salida de perfil/generación | RECHAZADA (contrato) | E003/019/020, GAP-0.4-03 heredado. |
| H-0.5-I | Preservación física focal de activos puede evitar reconstrucción de interiores sin pérdida de prosa/relaciones | NO VERIFICABLE | E037/047, 0.2/R3.5 y §10.12; recorte/procedencia/legibilidad y composición requieren evidencia física DQ-B/C → 0.6/R5.1/R5.3. |
| H-0.5-J | Es proporcionado reutilizar renderer D o TeX sin mantener un pipeline propio duplicado | NO VERIFICABLE | §10.10 y E054: alternativas estáticamente fundadas; coste y suficiencia integral no acreditados, DQ-A/B/C → 0.6/R5.1/R5.3/5. |

**Hipótesis adicionales:** H-0.5-K (la API pública PDF no permite obtener diagnósticos estructurados sin APIs privadas) RECHAZADA, E025/026. H-0.5-L (ausencia de diagnósticos asegura cobertura de la entrada) RECHAZADA, E028: omisiones por tipo sin diagnóstico en ese bucle. H-0.5-M (REFLOW de entrada nativa no requiere reconciliación de continuaciones y funciones) RECHAZADA, E027/035/036. Se conserva D como candidato; estas hipótesis sólo evalúan contratos, no ciencia. G/I/J ahora terminales NO VERIFICABLE; 13/13 disposiciones terminales. No adoptar solución por cierre estático.

## 16. RESPUESTAS A PREGUNTAS DEL MANDATO

**¿Conservar el ensamblador actual?** Capacidad de validar integridad, resolver evidencia y producir resultado completo debe conservarse o sucederse formalmente. Clase, DTO, política de tolerancia, repositorios y TeX no son obligatorios por existir. Comparación de candidatos T/D/D-T en §10.10; elección no acreditada.

**¿Conservar activos originales o reconstruirlos?** Scope prioriza significado y preservación, no traducción indiscriminada de interiores. Preservación física focal es candidata para regiones correctamente separadas, con relación a caption/anclas y legibilidad suficiente; no decidir por tipo OCR solo. Si una representación estructurada acreditada preserva mejor el contenido, comparar sin reinferir por rutina.

**¿Reproducir columnas y páginas originales?** No exigido; precisión expresa owner registrada §10.10. Reflow legítimo permitido, plantillas genéricas por función como candidato. Lo obligatorio es cobertura, jerarquía, orden y relaciones, contenido protegido legible. La geometría necesaria depende de decisión efectiva, no de una aspiración a copia pixel-perfect.

**¿Renderer nativo resuelve todo?** No. D tiene capacidades aprovechables de PDF/LaTeX/HTML, pero políticas de degradación nativas y falta de acreditación de composición/traducción impiden adopción automática. No mutar MiddleJson original ni renderizar dos autoridades alternativas.

**¿Cómo atribuir PDF final?** La salida debe corresponder al perfil/generación efectivamente solicitado, al conjunto de resultados y a evidencia de representación. Preservar staging/fencing/recuperación; distinguir comprobación física de la científica. Forma concreta de confirmación y comprobadores corresponde a R5.1/3.

## 17. RECONCILIACIÓN DE CUMPLIMIENTO ADR/NADR

| Contrato | Regla / evidencia | Disposición provisional |
|---|---|---|
| FPPPR02 R1–4 | Tipos literal/activo; E009/015/023 | Distinción G5 útil, GAP02; nativo no acreditado, R5.1 |
| FPPPR02 R5–7 | Jerarquía; E008 | Nivel acreditado renderizado, no inventar; conservar capacidad y tratar niveles desconocidos según Scope |
| FPPPR02 R8–9 | Pérdida y correspondencia; E002/004/006/010/018/020 | Barrera SUCCESS no basta para cobertura fuente; GAP01, heredados |
| FPPPR04 R1–6/9–10 | Geometría; E012/013 | Corrección de Letter fijo observada, región múltiple no verificada; no global reject por incertidumbre irrelevante |
| F17BIS06 PROPOSED | H `NADR_06_Token_Estimation_Compilation_Governance.md` blob `4bcaf32f1b47cb6ed4a69e3d4ac0edb47dcae9b7` L9/73–82 | Recotejo directo; no obligación FROZEN, ni se reabre GAP histórico retirado |
| F17BIS09 FROZEN / F18 | H `NADR_09_FSM_Event_Integrity_Compiler .md` blob `b4a499ed45cc80ed6de511d5af1b4d1ed9b87400` L70–80; F18 por 0.4 | Recotejo directo 09: aislamiento y efecto terminal; Event Log como autoridad histórica requiere sucesión explícita, no reactivar journal legado. F18 residual por sujeto, R5.1. |
| Scope v2.1 | Local, simple, ciencia y perfiles | G5 actual no acredita todos los perfiles ni operación offline; no incumplimiento retrospectivo artificial |

No es Exit Review de PPPR, no se actualizan NADRs históricos, no se repite Gate6. ADR Maestro PPPR recotejado en P blob `99495fcee5780b0b6a13e439db6d58bdeadab6ee` L69/81/133–140: DC05/06/12 preservan función, clasificación y prohibición de parcial conforme. NADR-FPPPR-01 recotejado directamente P `NADR_01_Conformidad_Cientifica_PDF_EN_ES.md` blob `1328e0264ad3b24a452a6c7bf9ad23cec6b5971c` L88–116: R1–3 sujeto/dimensiones, R4–6 autoridad/independencia/criterios previos, R7–9 atribución/vigencia, R10–11 invalidez y no conformidad de parcial. La reconstrucción por plantilla genérica no altera estas garantías. Reconciliar sucesión por sujeto en R5.1, no reabrir PPPR. No atribuir cumplimiento científico. No declarar cumplimiento de reglas que aún no se leyeron en su totalidad en este HITO.

## 18. MATRIZ DE TRAZABILIDAD DC

| DC | Tema / pregunta | E/GAP | Estado operativo | Destino |
|---|---|---|---|---|
| DC-0.5-A | Contrato mínimo de representación, protección, objetivos, función y relaciones verificables | E002/004/006–010/015/018, GAP01/02, DC-0.2-B/C/E, DC-0.3-C | Parcial, insuficiente para composición | R5.1; 0.6 y R5.3 |
| DC-0.5-B | Activos físicos/nativos, anclas, regiones y perfil sólo si necesario | E005/011–014/021/024, GAP01, DC-0.1-C/DQ-E, DC-0.2-A/E/G | PNG y geometría focal; alternativas no acreditadas | R5.1, 0.6/R5.3 |
| DC-0.5-C | Renderer y runtime offline: G5 adaptado vs PDF/TeX nativo, política de degradación y diagnósticos | E015–017/021–024, GAP02/03 | G5 condicional, D fachada existente; TO BE VERIFIED | R5.1, 0.6, R5.3/5 |
| DC-0.5-D | Confirmación/lectura/publicación atribuible, autoridad única y recuperación | E001–005/018–020, GAP-0.4-03/04, DC-0.4-D/E | Parcial, identidad física insuficiente | R5.1/2/3, 0.6 |

**Delta de trazabilidad:** DC-A incorpora E027/028/030/031/035/036; DC-B E029/031–033/035–038; DC-C E025–030/032–034/038–040; DC-D E025/026/033/037/039/040. No cambia destino ni resuelve DC.

**Delta final de trazabilidad:** DC-A E041/042/046/051; DC-B E041/043–048; DC-C E041–046/048/051/052/054; DC-D E047/049–053. Plantillas genéricas T y D REFLOW prioritarias de contraste, D-T condicionado; no obligación de mantener múltiples motores.

### 18.2 Deferred Questions

| DQ | Razón de no resolución | Evidencia necesaria / destino |
|---|---|---|
| DQ-0.5-A | NO VERIFICABLE: API pública y submódulos focales examinados; suficiencia de controles/diagnósticos, cobertura, legibilidad y fórmulas vectoriales en salida real no demostrable sin ensayos | 0.6 reconciliar viabilidad, R5.1 elegir contrato/renderer, R5.3 falsadores físicos autorizados. H-G/J; no bloquea cierre estático. |
| DQ-0.5-B | NO VERIFICABLE: derivada compatible E3/E1/E0, relaciones n-arias, regiones, evidencia/activos y prosa; no nueva evaluación visual, E4 sólo registros y alternativa reducida | 0.6/R5.1 delimitar perfiles, R5.3 comprobar cobertura/fidelidad; estudiar fuente exacta adicional de E4 sólo si adopción considerada. H-G/I/J; no bloquea cierre estático. |
| DQ-0.5-C | NO VERIFICABLE: Windows real, bundle/fonts/licencias, memoria y disco, duración y coste comparado de T/D/D-T; no acceso al host ni autorización de instalación/compilación | 0.6/R5.1 evaluación integral, R5.3/5 validación/distribución; H-I/J. No bloquea mandato forense. |
| DQ-0.5-D | NO VERIFICABLE: crash/FS físico y binding de generación/salida, consumidores dinámicos/HTTP; código, censo y testigos focales ya revisados | R5.1/2/3/4; 0.6 reconciliación global; no inferir muerte de código ni garantía de durabilidad. No bloquea mandato estático. |

Según metodología §9.5, E-IDs permanecen como evidencia vinculante para Evidence Log; GAPs al Deferred Findings Register con traza finding→batch→commit; DC al ADR/NADR, DQ al register/plan. No crear esos documentos anticipadamente. HITO no decide implementación. 

## 19. APÉNDICE NO NORMATIVO — RIESGOS Y FALSADORES

Falsadores candidatos (NO RUN, no plan aprobado): (1) caption colectivo con tres activos y prosa dentro de envolvente pero fuera de cuerpos; exigir traducción de prosa, un caption y relaciones completas, ningún interior alterado. (2) Código literal con entidades y macros, ecuación con negación/barra/índice; comprobar preservación final, no sólo TeX. (3) Tabla ancha con celdas fusionadas, unidades, números, notas; no clipping ni reinterpretación. (4) Reflow con español más largo y páginas/columnas distintas, anclas, referencias y continuidad legibles; no exigir mismos folios. (5) Activo inexistente en renderer D, fórmula no soportada, fuente ausente: diagnóstico atribuible sin salida conforme, no retry de traducción. (6) Perfil alternativo sobre mismo PDF y resultado anterior: no devolver salida ajena. (7) Caída tras promover archivo antes de confirmar estado: recuperación verificable, no re-inferencia innecesaria. (8) Recursos offline incompletos: no egress ni descarga implícita. (9) Gran documento con assets voluminosos: preservar integridad sin agotar host, límites no acreditados. No construir scripts ni ejecutar corpus en este HITO. Verificar en 0.6/R5.1/3 alcance y proporción de cada falsador.

## 20. APÉNDICE NO NORMATIVO — PREGUNTAS PARA ADR

¿Es viable usar renderer nativo de D como capacidad común para perfiles compatibles, conservando una derivada trazable sin imponer formato D al dominio? ¿Qué representación de relaciones/objetivos es necesaria sin duplicar estructuras? ¿Qué datos requiere realmente un perfil de render? ¿Cómo distinguir reflow permitido de pérdida de propiedades? ¿Qué evidencia de fallbacks es observable mediante API soportada sin fork? ¿Qué activos conviene conservar físicos vs representar estructurados? ¿Qué garantiza publicación física y selección de resultado sin volver a traducir? ¿Puede retirarse compilación TeX de la ruta productiva si alternativa acredita todas las propiedades? ¿Qué coste introduce cada alternativa en host objetivo y distribución? Se trasladan como DC/DQ, no decisión.

## 21. CIERRE DEL HITO 0.5 — FROZEN LOCAL

**Estado:** FROZEN v1.0.0 local. **Fecha de congelamiento:** 2026-12-03 ART. Baseline P recotejada al cierre: pipeline-professionalization `fbceedb074e9f35217a86b23d4c73c81da15f27e`, main `3aee1bc0a4c1d17f4c668b46fa28745436bd0648`, 0 PR abiertos. No escritura Git.
**Checklist canónico §8.1 (recotejado P L826–871):** metadata/changelog y resumen ejecutivo actualizados; alcance y límite epistemológico declarados; fuentes y censo focal completos para mandato estático (18/18 propios, 18/18 testigos, 14 no-test consumidores, 265 aristas; residual dinámico/físico no verificable); 54 E únicos, 11 P1/43 P2, 40/40 filas previas preservadas; 3 GAP P1 con causa, evidencia, contrato y destino; 13 hipótesis terminales (G/I/J NO VERIFICABLE), cero abiertas; DQ-A–D con motivo/destino y no bloqueantes del cierre estático; 4 DC trazables, sin resolución normativa; contradicciones y garantías explicitadas. No acreditar exhaustividad de toda función, HTTP, dependencias dinámicas, E4 fuera de prioridad, ni comportamiento físico. No sustituir lectura de código por inventario. No se agrega GAP por biblioteca no adoptada.
**Reconciliación:** el owner precisa Scope §2/4, no lo modifica. El preferir estudiar D en checkpoint previo no implica seleccionar D ni descartar T; §10.10 mantiene ambas alternativas de primer orden, por suficiencia y coste, y D-T sólo condicionado. Reflow permitido no significa degradación, ni obligación de replicar formato original. No hay contradicción material no documentada que exija reabrir 0.1–0.4. La autoridad de publicación y el linaje de generación heredados no se duplican como nuevos GAPs. FPPPR01/02/04 y Maestro, F17BIS06 PROPOSED/09 FROZEN y F18 por sujeto, sucesión R5.1. No reactivar PPPR.
**Cadena:** Scope/Principles → metodología → R5.0 HITOs → evidencia/gaps/DC/complexity → R5.1 ADR/NADR/plan autorizado → R5.2/3 → Evidence Log/Findings Register/Handoff → R5.4/5. No se resuelve DC ni se aprueba renderer/plantilla, SQL, proceso o perfil. E/GAP/OBS/H permanecen estables. §§18–20 y checklist conservan DQ y falsadores NO RUN.
**Transferencias a 0.6:** DC-0.5-A/B/C/D, DQ-A/B/C/D, GAP-0.5-01/02/03 y sus causas heredadas: integrar elegibilidad de perfiles y composición, coste real/recursos/licencias de reconstrucción, alternativas T/D y condiciones de no adopción, cobertura integral y autoridad científica; no repetir campañas. 0.6 deberá conciliar todos los HITOs y emitir dictamen de viabilidad con límites, no elegir ni implementar sin R5.1.
**Siguiente paso:** revisión owner y autorización separada de incorporación de este documento a `pipeline-professionalization`, CI y merge; después HITO 0.6. No iniciar 0.6 ni R5.1 por cierre local.
**Garantías explícitas:** no modificación Git, código, modelos, dependencias, datos productivos, tests ni compilaciones. Sin certificación de ciencia, perfil compuesto, renderer, operación offline o empaquetado. R5.0 IN_PROGRESS, 0.1–0.4 FROZEN integrados, 0.5 FROZEN local pendiente incorporación, 0.6 NOT_RUN, R5.1–5.5 NOT_RUN. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED.
