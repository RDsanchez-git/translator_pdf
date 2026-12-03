# HITO_0.1_RUTA_EFECTIVA_ADMISION_EXTRACCION.md

**Estado:** FROZEN v1.0.0 (cierre forense local del mandato delimitado; pendiente de incorporación a Git)  
**Fecha de emisión:** 2026-12-02 ART  
**Fecha de congelamiento:** 2026-12-02 ART  
**Fase:** R5 — R5.0 (auditoría forense de transición)  
**Tipo de artefacto:** Forensic Flow Audit / Reconciliation HITO  
**Naturaleza:** Read-only. Sin propuesta de código productivo ni decisión de implementación.  
**Baseline:** `pipeline-professionalization@887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5` (PR98 integrado).  
**Evidencia forense vinculante:** PROJECT_SCOPE v2.0.0, ENGINEERING_PRINCIPLES, roadmap v4.0.0, metodología general v1.3.0 y de HITOs v1.2.0; Atlas v1.0.2, informe de investigación v1.0.0 §§16.1–16.11,17.30–31,17.42–43; código identificado en §4. NADR-FPPPR-01/04 en sus ámbitos respectivos.  
**Mandato:** ¿Cuál es la ruta efectiva desde la admisión del PDF hasta la entrega durable del AST/plan a G3, qué capacidades existentes aporta y cuáles son sus fronteras frente a la prioridad condicionada de MinerU?  
**Síntesis:** La composición de ambos lanzadores selecciona el mismo parser PyMuPDF. Hay puntos de extensión, pero su contrato, mapper, guardas y entrega durable no acreditan integración de MinerU. El grafo estático orienta la identificación de consumidores y requiere comprobación de DI.  

## CHANGELOG

| Versión | Fecha ART | Cambio |
|---|---|---|
| 0.1.0 | 2026-12-02 | Apertura y primer incremento forense: identidad del grafo, ruta y guardas de extracción, consumidores y frontera durable. No cierre. |
| 1.0.0 | 2026-12-02 | Cierre del mandato estático autorizado: reconciliación de consumidores indexados y wiring, perfilado→G5, launchers versionados, testigos PPPR y antecedentes. E-001…012 preservadas; E-013…019 nuevas. Hipótesis terminales y destinos explícitos; sin ejecución ni diseño. |

## 1. RESUMEN EJECUTIVO

El código de la ruta de admisión/extracción coincide con la baseline utilizada en la investigación R4 y el grafo aportado, salvo cambios no productivos en CI y un test documental eliminado. Las dos modalidades de entrada (admisión para daemon y foreground `--run`) utilizan la misma factoría de extracción y el mismo OCR Router. El único proveedor construible mediante esa factoría es PyMuPDF. No hay configuración de modalidad MinerU en el contrato actual. La salida del parser es `list[ASTNode]`, no evidencia nativa del proveedor. El router además perfila, persiste y prepara contexto/plan; no constituye sólo un wrapper OCR.

Hallazgo central: la frontera de composición es localizable, pero la sustitución de proveedor no resuelve por sí sola las garantías físicas, semánticas, de clasificación y de entrega durable. Las guardas actuales acreditan rechazo de pérdidas observables específicas, no equivalencia científica. No se propone retirar esas guardas ni mantener necesariamente sus implementaciones específicas. Veredicto: mandato forense estático cerrado, con no verificabilidad delimitada de runtime/host. La prioridad de MinerU sigue condicionada. El perfil tiene un consumidor obligatorio en G5; la selección de doble columna depende de diagnóstico físico, no sólo de etiqueta. La sustitución de la factoría afecta también evaluación y tests. Ninguna de estas observaciones implica decisión de implementación o certificación.

## 2. LÍMITE EPISTEMOLÓGICO Y MÉTODO FORENSE

- **Observed:** fuente versionada, conexiones efectivamente contrastadas y registros de evidencia ya disponibles.
- **Required:** alcance aprobado, principios y normas PPPR aplicables por sujeto; las condiciones de adopción del informe son requisitos para la futura integración, no mandato de una implementación particular.
- **Decision:** prioridad condicionada E3 Basic/medium, perfiles txt y ocr, T2 principal condicionado y dirección B+C. Sin diseño aprobado ni garantía de adopción.
- Lectura estática dirigida al mandato delimitado, complementada al cierre por reconciliación de todas las llamadas directas indexadas a tres factorías. Grafo CSV/JSON utilizado para localizar productores/consumidores; la DI se contrasta leyendo el composition root y las llamadas. Sin ejecución de código, modelos, tests, instalaciones o inspección del host. CI PR98 es evidencia técnica histórica del HEAD previo al merge de árbol idéntico, no prueba nueva ni E2E científico.
- El Atlas está pinneado a PR46 `6818e86e21b14e77a606f0c863e9c199b4627601`; su descripción no constituye prueba automática de la baseline actual. El informe de investigación se consultó por secciones decisionales/contractuales, no se reauditaron sus artefactos primarios ni se releyó íntegramente toda su extensión histórica en esta auditoría.

## 3. ALCANCE AUDITADO

| Frontera | Cobertura de este incremento |
|---|---|
| CLI, admisión y foreground | Lectura directa de funciones relevantes |
| OCR Router: selección de parser, ingesta, perfil, entrega durable | Lectura directa del módulo |
| Factorías, configuración, puerto, parser, mapper y validator | Lectura directa de contratos y wiring relevantes |
| PyMuPDF: extracción, guardas, activos, matemática visual | Lectura directa focal del proveedor y completa de tres guardas/helpers |
| Consumidores alternativos | 31 llamadas/23 archivos de extracción, 6/4 de perfilado, 3/2 de selección: todas las llamadas indexadas contrastadas con fuentes. No censo exhaustivo de consumidores externos o dispatch arbitrario. |
| Perfil, store y consumidor G5 | Lectura completa de profiler, adaptador geométrico/sampler, detectores, puerto/store, servicio y RenderContextFactory; alcance causal del perfil, no auditoría integral de G5. |
| Launchers Compose | Roots CLI, Dockerfile y cinco YAML versionados: lectura focal de selección y configuración; Compose efectivo/instalación del host NO VERIFICABLE sin ejecutar. |
| Tests de frontera | Inspección estática de llamadas y aserciones pertinentes (ver §6); resultados nuevos NOT_RUN. |
| Modelo representacional interno, normalización, protección | Límite de interfaz en este HITO; auditoría profunda HITO 0.2 |
| Plan lingüístico, contrato de inferencia | Límite de entrega en este HITO; auditoría profunda HITO 0.3 |
| Persistencia, recuperación y topología operacional | Límite de entrega en este HITO; auditoría profunda HITO 0.4 |
| Reconstrucción, publicación y reconciliación global | HITO 0.5/0.6 propuestos |

## 4. FUENTES DE EVIDENCIA

Repositorio `RDsanchez-git/translator_pdf`, rutas relativas al commit fijado en metadata. Los siguientes blobs identifican fuentes consultadas (cobertura según §3):

| Fuente | Blob SHA Git |
|---|---|
| apps/cli/main.py | d437a4cd416b7edf2ee8802bc5e506b8682cf1b2 |
| apps/cli/pdf_inbox.py | 24eff38dd2750f39022f42d7ae155f4123c4852f |
| apps/cli/pdf_product.py | 7477cbfaa0d287577b24d17cd9a2d5fe991f1df8 |
| apps/ocr_router/__main__.py | 3911bd306f8de3e9e2c8b0cfb5a32cf7a29c0907 |
| apps/bootstrap/pipeline_factory.py | 806e73896663b5b3656e0241ae3fbb1b3bd811cf |
| apps/bootstrap/provider_factory.py | 86d50720d0b111b10615b6524d081b81879a1f43 |
| apps/bootstrap/extraction_config.py | fced170d99ca2875e87dcde09ccda61f79cd3423 |
| core/extraction/provider.py | 58cd5597180335bea459fc8e99e8e0ce2cc896f3 |
| infra/adapters/pdf_parser.py | 498e93f03c2eb815a528dc2c0ad737a732e08e63 |
| core/layout/validator.py | 489dfebbdfc90b08f11612d671ce1dcde288abbb |
| infra/extraction/providers/pymupdf_provider.py | 8695c02f210d05c9e627888eef1baf724976099a |
| infra/extraction/providers/pymupdf_integrity.py | 2e40fc0f462bed41c108c6c654350b15efc16672 |
| infra/extraction/providers/pymupdf_image_assets.py | e74bcf8fb9226daa7525a871081057a7b057086f |
| infra/extraction/providers/pymupdf_math_visual.py | f4b1fc922392129c35d2fc53cc968087cc85be51 |
| pyproject.toml | eb879608e13931506a623be791b9d28b47a59183 |
| Informe investigación | 24ded37200314c4d2c8eada4137c983f764d47de |
| Atlas ruta única | da432d67c43cd8d5ead6018f66e4ac988e4cdca2 |
| Metodología HITOs | 8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4 |
| NADR-FPPPR-01 | 1328e0264ad3b24a452a6c7bf9ad23cec6b5971c |
| NADR-FPPPR-04 | 08cd3a2bdd2d4fb502dcf19def6227d23bd16e5a |

### 4.1 Fuentes adicionales de la reconciliación final

| Fuente | Blob SHA Git |
|---|---|
| docs/architecture/PROJECT_SCOPE.md | a5a141fd9604e0fd01ffe50b254c2ce0c2101cd5 |
| docs/architecture/ENGINEERING_PRINCIPLES.md | 6f2a2733e9b028673504ec4a7f77e36d33944f84 |
| core/document_profile/profiler.py | caa1746485e2b756e2ee0a5d235380c6b5832dd5 |
| core/document_profile/ports.py | bb9f12307b145c9906a55e6e1011146daa1de609 |
| infra/adapters/ast_profiling.py | e76a104e2b60a76adcecdf5f5ac6eca759dc343a |
| core/document_profile/detectors/layout.py | 1cf0cae4ccb1c574f3e0ed7e175da796af7dd557 |
| core/document_profile/detectors/semantic.py | ade4a7ff85fc456365c7966ebbfab63565be2332 |
| infra/db/profile_store.py | 66e2be54403eebe6b31564850b2cd8799af0e253 |
| core/compiler/service.py | 141b6aa110fae3899337f592f420333bdbe5b3a5 |
| core/compiler/rendering/context.py | 8a2b9af54b977d6c316f8f09d119a3b527abb423 |
| apps/compiler/__main__.py | 05738f0a967eca266fee0207821b8efec276d99b |
| apps/cli/legacy_translate_async.py | 7a5af887b39cb69b954723aea4060d3133373f29 |
| infra/extraction/providers/docling_provider.py | 67ac62bfe4017482b1977a26545af1fb9c2da160 |
| Dockerfile | da0a35f60abd571a1a24bb594e35cdbca00ca112 |
| docker-compose.yml | 07d1fc1a8f31e4c10ffe52b4882e5303604f72c5 |
| docker-compose.runtime.yml | 103fa62f73a3acc31df0d6dc3efe38b01b260a1a |
| docker-compose.convergence-lab.yml | b249f4a1af931c32c813827e80ecb7271728b47c |
| docker-compose.local.yml | 1453f8321ef25dfae8da9960b224132f7de2f055 |
| docker-compose.golden.yml | 27e1a11b6969f606abe9f78099fa984225693f14 |
| tools/pppr_local_preflight.py | fa5692a5e535d382355c76a0253778427a7f9038 |
| PPPR/00-foundation/HITO_PPPR.0.2_INGESTA_Y_EXTRACCION_PDF.md | 82ccd7e27ec1e1bc4ca265fd2418c05c94c3f0f7 |
| PPPR/00-foundation/HITO_PPPR.0.6_G5_ENSAMBLADO_Y_PDF_SALIDA.md | d9324c6ac538529329810a2f2fc5d988ee89ded0 |
| PPPR/00-foundation/HITO_PPPR.0.9_RECONCILIACION_GLOBAL_Y_PRIORIZACION.md | 8f7587c80a6b19809c6a21ee8991738df1db612c |
| PPPR/ADR/ADR_PPPR_MASTER.md | 99495fcee5780b0b6a13e439db6d58bdeadab6ee |
| PPPR/reviews/FASE_PPPR_DEFERRED_FINDINGS_REGISTER.md | faf26a401146de3a489d4515a5b9d01f6717757e |

PPPR = `docs/architecture/adr/pdf-pdf-product-readiness`. Antecedentes consultados focalmente por causas, contratos y consumidores, no reedición del expediente. Las normas históricas retiradas se consultan mediante checkpoint `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`; no se presume su aplicación universal. El ADR Maestro PPPR DC-07 y NADR-FPPPR-01/04 son autoridad por sujeto; la metodología y el alcance actual gobiernan esta auditoría. El informe de investigación §17.43 fija condiciones prospectivas, no un contrato de implementación. DF-01/02 y issue #34 mantienen su disposición; PR95 no integrado (HEAD histórico `00b27caa6b3d35a3a42808298646efe93bcc2b93`). No importar su trabajo por analogía.

**Fuente auxiliar proporcionada por owner:** `grafo_ruta.rar`, SHA-256 `58c11e355fa79de46ccdf066a4b68623978263cf1584f6eeb34a66f72c307e1d`. Seis miembros regulares extraídos y verificados por tamaño y CRC. JSON y CSV coinciden registro a registro (115 `literal_arg` null del JSON equivalen a celdas vacías CSV). No se atribuye autoridad productiva por esta coherencia interna.

| Miembro | Bytes | SHA-256 |
|---|---:|---|
| graph_dynamic.csv | 360024 | 796c0a2ef7f944efda62666059f0aea9aaaa1cc591ebd1972a6c643f83c9da3e |
| graph_edges.csv | 1681049 | 7a026bd23dd399f7012103fa249e4af0638c1c018767f26910934afd674184c0 |
| graph_inventory.json | 6821413 | 5ef0c3f4dd8001c0458dd79361bf1530c468f3844da4e6957b341257e6f5de8f |
| graph_resolved.mmd | 6776 | 5d6bb98156de03452964fd6fb8382dec5d780d1d1748d3694e2b9373440f0688 |
| graph_summary.md | 1570 | 0accfc6bed9879c603df2433657990880b27b8e12ae39733339d41ef1e9f7958 |
| graph_unresolved.csv | 1391032 | bd9b867ceece1568d0ae365fb8fde4e72cfce05c9854d1cb8a607ab4038fb9dc |

Grafo: 610 módulos, 5121 símbolos, 7595 aristas (4389 inter-módulo), 8869 llamadas no resueltas, 1405 sitios dinámicos, 69 declaraciones de entrypoint/configuración. HEAD histórico `8abc38cfae526fd5b748ab985d53d1807d2304d6`, workspace con un PDF versionado eliminado. Comparación Git: 7 commits ahead, 0 behind hasta PR98; únicos cambios no documentales workflow CI y test de enforcement retirado. Rama actual idéntica a baseline al inicio. No se acredita completitud del grafo ni ausencia de consumidores externos.

## 5. MAPA DE FLUJOS OBSERVADOS

```mermaid
flowchart TD
    CLI[CLI handle_translate] --> IN[submit_pdf_to_inbox / SHA-256]
    IN -->|admisión sin run| POLL[OCRRouterDaemon.run]
    IN -->|run| FG[run_admitted_pdf / _ingest]
    FG --> R[OCRRouterDaemon._process_document]
    POLL --> R
    FAC[build_extraction_pipeline] --> PA[PdfParserAdapter]
    FAC --> PF[ExtractionProviderFactory.create]
    PF --> PY[PyMuPDFProvider + HeuristicLayoutClassifier]
    R --> PA
    PA --> PY
    PY --> DL[DocumentLayout]
    DL --> VAL[DocumentLayoutValidator]
    VAL --> DRAFT[LayoutBlockDraft / Collection]
    DRAFT --> AST[FlatASTBuilder / raw AST]
    AST --> PROF[ProfileInput / profile_store]
    AST --> PLAN[compute_ast_hash / prepare_contextual_plan]
    PLAN --> REG[ASTRegistry / relectura verificada]
    REG --> FSM[initialize / CREATED / PARSING]
    FSM --> Q[enqueue_verified]
    Q --> PROC[StartProcessing / CAS / PROCESSING]
    PROC --> G3[G3 consumidor]
```

Flechas de composición y transformación conceptual, no todas llamadas directas. La preflight `--run` ocurre antes de admisión. Perfil se guarda antes de preparar plan. El primer parse ocurre antes de inicializar FSM nueva; AST/queue/FSM no comparten transacción. El caso de documento previo puede evitar parse. Los consumidores G3/G5 no se han reauditorado íntegramente; se contrastó el perfil→G5 en §6.2.

## 6. INVENTARIO DE DIMENSIONES / COMPONENTES

Los 10 archivos focales del grafo contienen 199 aristas resueltas, 219 llamadas no resueltas y 23 sitios dinámicos; no son totales de la ruta transitiva. Los enlaces directos a `build_extraction_pipeline` incluyen CLI foreground, OCR daemon, `build_pipeline` histórico, benchmark y herramientas/tests. Se acredita la presencia de llamadas indexadas, no su ejecución. `self.parser.parse`, `self._provider.extract`, `self._layout_to_ast_mapper`, `self._classifier.classify` y persistencia por interfaces quedan no resueltos en el grafo; las primeras cuatro se reconcilian estáticamente por inyección explícita, no por invocación runtime observada.

### 6.1 Consumidores directos indexados y contrastados

Se reextrajeron los seis miembros regulares y se comprobaron tamaño/CRC; hash del RAR coincide con §4. El grafo indexa 31 llamadas en 23 archivos a `build_extraction_pipeline`, 6 en 4 archivos a `build_document_profiler` y 3 en 2 archivos a `ExtractionProviderFactory.create`. Todos estos sitios se contrastaron por lectura focal de fuente exacta; no se afirma que las llamadas se ejecuten ni que no existan otros consumidores indirectos.

| Archivo | Líneas de llamadas de extracción | Blob SHA Git |
|---|---|---|
| apps/benchmark/__main__.py | 78 | db1ca95b05784cecc9cfb0af8890c98338a83fb6 |
| apps/bootstrap/pipeline_factory.py | 125 | 806e73896663b5b3656e0241ae3fbb1b3bd811cf |
| apps/cli/pdf_product.py | 108 | 7477cbfaa0d287577b24d17cd9a2d5fe991f1df8 |
| apps/ocr_router/__main__.py | 250 | 3911bd306f8de3e9e2c8b0cfb5a32cf7a29c0907 |
| tests/helpers/bootstrap_translation_golden.py | 22 | bf11caf99b0eaa963684daa56d678a4e8869f6a6 |
| tests/integration/test_b023_raster_image_pipeline.py | 52,111,122 | 89534f808666e2b416cdf7c33a6365a5e8171aed |
| tests/integration/test_b025_math_visual_preservation.py | 43 | 4547122193225079bfd979726d77860c8bbeb613 |
| tests/integration/test_golden_parser.py | 34 | e2208f73ddcdbe17dd6576b7e6de164d6c64b352 |
| tests/integration/test_pipeline_orchestration.py | 100 | 240840fefdaccfd36ac7268a46ddfb98c402a427 |
| tests/integration/test_pppr_g2_physical_ingestion.py | 26 | 643757d6bb8a7b33cf1ee0a22ff49f072acf43b6 |
| tests/integration/test_pppr_g2_semantic_pdf_chain.py | 24,55,80 | 32bcecc138b6dbabc53399d3419593d6fe1d762e |
| tests/integration/test_pppr_g4_physical_pdf.py | 272 | 5b19e36bd9cdf0357576a4894cd25b632c971466 |
| tests/integration/test_real_e2e.py | 118 | 5c0ddb770f330a60c02dde88414691be814f8f62 |
| tests/integration/test_real_paper.py | 33 | 5c490742c4fbebf1251e3b4c8633901d816bcb40 |
| tests/integration/test_real_parser_pipeline.py | 35 | f60ee6015c10d008abd5727e8deaa1b61c663e09 |
| tests/integration/test_translation_semantics.py | 69 | acfd14f8adcb0da09dc86eb65a5537f68f99ff65 |
| tests/integration/test_translation_structure.py | 41 | cd891f23cdfd8f55f01e97b597060b1af1b7bda8 |
| tests/integration/test_translation_technical.py | 41 | 891eff7455b4e38c4508d6a20dfc62af56b4e66b |
| tests/integration/test_verification_pipeline_connection.py | 61,71,93,102,115 | cc1f16782b5172016392e734293e33bbe1e41ed5 |
| tools/evaluation/generate_golden_draft.py | 63 | 47a42d723a2c6d6564f00a4b293b4dfc394b3171 |
| tools/evaluation/run_df04_benchmark.py | 120 | 320f77dc7a310bfedaad1935eda153ee2af0f51d |
| tools/evaluation/run_regression.py | 403 | 6bdcca805a18e78a85228ff686ed6bb96cb73ff5 |
| tools/evaluation/waste_t1_wrapper.py | 430 | c173190887ba8323f054391c18d5b2d3b67fb97b |

Perfilador: `pdf_product.py:106`; OCR main L236/246; `test_g3_b4_2_ocr_router_durable_plan.py:281` (blob `91883ccbf59e3658ebd568e0d4dab5c11bfb7368`, leído en apertura y llamada indexada); `waste_t1_wrapper.py:438/451`. Selección: `pipeline_factory.py:183`, `tests/unit/test_pipeline_factory.py:13/26` (blob `403aa5f13b495170ea68279044c2416d36478845`). `tests/unit/test_verification_boundary.py` (blob `781f86e24e4903edf6ae08d7252984f9c89d7568`) exige por análisis estático que `run_regression.py` importe e invoque la factoría; no es una llamada runtime adicional. El legacy R1 está bloqueado en CLI pero `build_pipeline` lo conserva para otros usos; `DoclingProvider` existe sin wiring de fábrica. La dependencia de evaluación no autoriza recalibrar golden/CV, ni conservar dos rutas productivas. Ausencias en el índice no prueban código muerto.

### 6.2 Perfilado y consumidores G5

`build_document_profiler` compone `NodeGeometryAdapter`, `NodeSemanticAdapter`, `FirstPagesSamplingPolicy` (por defecto 5 páginas), detectores de layout y tipo. El perfil usa el AST, no el PDF directo. `NodeGeometryAdapter.extract` L29–58 exige una única región y referencia válida; si coordenadas absolutas requiere ancho de página real, si normalizadas no divide otra vez. `FirstPagesSamplingPolicy.sample_with_report` L110–169 utiliza identidades físicas; omite del muestreo nodos que cruzan el límite con PARTIAL y nodos sin procedencia con INDETERMINATE; no omite esos nodos del documento completo por ese acto. Detectores agrupan por página y reportan UNKNOWN si hay layouts mixtos; inferencia del tipo depende de layout y ontología, no hay evidencia de beneficio semántico en corpus nuevo. `HeuristicDocumentProfiler.profile` L39–63 conserva diagnósticos. `SQLiteProfileStore.save/get` L138–210 guarda hash de perfil y evidencia, rechaza conflicto y tampering; la PK es document_id, no ast_hash. No demostrar replay de nueva generación por analogía; destino 0.4.

```mermaid
flowchart LR
  A[raw AST] --> P[Profiler y sampling]
  P --> S[SQLiteProfileStore.save]
  S --> D[documents.db]
  D --> G[CompilationService.get]
  G --> R[RenderContextFactory]
  R --> C[Configuración global y floats]
```

`CompilationService.compile_document_with_assets` L95–97 rechaza perfil ausente; L128–143 crea contexto y rechaza imagen de ancho no acreditado en dos columnas. `RenderContextFactory.create` L32–45 sólo habilita doble columna con DOUBLE_COLUMN, evidencia presente, STRICT_SCOPE y ausencia de geometry_reasons; de otro modo usa configuración conservadora y registra warning si evidencia no acreditada. No consume document_type ni usa confianza como umbral en esta función; no se demuestra que esos campos carezcan de todo consumidor. El perfilador es necesario en el wiring actual, no necesariamente en la arquitectura futura. No evaluar fidelidad física por esta comprobación.

### 6.3 Launchers versionados

| Root | Observación | Límite |
|---|---|---|
| CLI empaquetada / foreground | `pyproject.toml` → `apps.cli.main:main`; `--run` usa Router y G3/G5; preflight exige workspace/inbox/DB/Tectonic. | No acredita ejecución en Windows. |
| Base + runtime Compose | OCR main, `runtime/engine.py`, compiler main; base `IS_BENCHMARK=1`, runtime override 0 y perfiles lab. | No tratar base aislada como producto validado. |
| Local overlay PPPR | base+runtime+local: `docker-compose.local.yml` L73–113; OCR/G3/G5 seleccionados explícitamente, fuentes RO `/workspace`, `/app` estado, red interna, pull never. | Parser efectivo, imagen, volúmenes y red host no reejecutados. No confundir con laboratorio. |
| Convergence lab | Override instrumental, fake interno y fuentes RO. | Evidencia histórica C2/T07, no producto real. |
| Golden | `docker-compose.golden.yml` L33–45 modifica entorno LLM y assembler; incluye URL Gemini. | No es root canónico aprobado; no inferir arranque de R3 ni ejecutarlo. |
| Dockerfile / R1/R3 | Dockerfile L30 arranca `runtime/engine.py`; CLI bloquea R1; launchers soportados inspeccionados no seleccionan R3. | Posibles launchers externos NO VERIFICABLE. No retirar bibliotecas por ausencia de arista. |

El Atlas anterior al PR66 no describe local overlay PPPR; reconciliado por evidencia versionada. `tools/pppr_local_preflight.py` comprueba la configuración efectiva, `test_pppr_local_compose_parser.py` L12–41 llama parser real, no levanta contenedores. Su ejecución depende de disponibilidad/flag; no se ejecutó aquí ni se atribuye un PASS individual a partir del CI general.

### 6.4 Testigos existentes y límites

| Testigo (bajo tests/) | Comprobación inspeccionada | Blob SHA Git |
|---|---|---|
| integration/test_pdf_inbox_submission.py | Identidad SHA, colisión, hard link, archivo vacío, bloqueo R1 | d0db61b7e8ab855b8cf76d4e82dadd87fef19b69 |
| integration/test_pymupdf_extraction_integrity.py | PDF sintético texto/raster/vector; rechaza vector | fd584c0a3e520fe7898ed93003b11a7ac4b5ef60 |
| integration/test_g3_b4_2_ocr_router_durable_plan.py | Replays, AST, encolado, diagnóstico físico | 91883ccbf59e3658ebd568e0d4dab5c11bfb7368 |
| integration/test_w08_ocr_g3_context_wiring.py | Contextos, fake, relecturas SQLite/AST | 097666ad2562a57158405f3f81df57e3a9c7eb2e |
| integration/test_w08_cli_foreground_single_generation_offline.py | Misma generación, fake traducción/compilación | f82774e0bcc312b5d33f679492f9775535d02051 |
| unit/test_pppr_g2_physical_provenance.py | Ancho real, región, no fallback, muestreo y layout incierto | a0b0adf7ab401b577c906bcf97ad2d068881a2fe |
| integration/test_g3_b4_4_profile_projection_assembly.py | Perfil durable, conflicto, hash, incertidumbre y consumidor render | 7df7a4c9b22cbd1a7e5c70b29e5124428f82c712 |
| unit/test_c4_t06_supported_roots.py | Análisis AST de CLI y selección de launchers | c445d342b61a94aa1a2d029493db493eb61e5006 |
| integration/test_pppr_local_compose_parser.py | Compose config efectivo y negativos de mounts/build | 4316f63f4a1a320535e195587652fea79954df4b |

También B02.3, B02.5 y PPPR G2/G4 del inventario §6.1. Todos NOT_RUN en esta auditoría. Sus aserciones demuestran intención y cobertura estática focal, no ejecución, ni que sustituyan un testigo científico. PR98 tuvo CI técnico SUCCESS sobre HEAD `60ee96fbdc8112cb94ce0a9238a9ff9a5cb2588f`, árbol idéntico al merge; ejecución 46986163256. Se conserva ese antecedente, no se recalifica CV.

## 7. MATRIZ OBSERVED / REQUIRED / DECISION

| Frontera | Observed | Required | Decision / límite |
|---|---|---|---|
| Admisión | SHA de bytes, extensión/no vacío, router consulta generación | Scope §2: admisión por fiabilidad de capa y capacidad acreditada; identidad | E3 dos perfiles condicionados; selector no diseñado ni acreditado. La admisión al inbox no equivale a aceptación por modalidad. |
| Extracción | PyMuPDF, layout y mapper heredados; B02/B025 | Scope §§2–4, principios: cobertura, procedencia y cero pérdida silenciosa | B+C, N inmutable; representación por decidir en 0.2/R5.1. |
| Perfil | Muestreo con diagnóstico, store durable, G5 lo consume | NADR-FPPPR-04 R1–10 por ámbito; reflujo legítimo | No conservar obligatoriamente heurísticas ni dos columnas; decisión pendiente 0.2/0.5/R5.1. |
| Entrega | AST y plan durable, CAS separado y estimador cl100k | Identidad, cobertura, recuperación, contrato efectivo | T2 nativo condicionado, no adoptar contrato legado como suficiente. 0.3/0.4. |
| Validación | Testigos técnicos y CI histórico | NADR-FPPPR-01, Scope §4: PDF final, evidencia prospectiva separada | No hay producto acreditado; 0.6/R5.3. |

## 10. REGISTRO DE EVIDENCIA FORENSE

Severidad provisional por consecuencia demostrada; evidencias de garantías existentes no son defectos por sí mismas. Los riesgos de integración no se clasifican como infracción actual por no existir todavía contrato sucesor.

| ID | Sev | Fuente / símbolo / líneas | Observed | Required / Decision y consecuencia |
|---|---|---|---|---|
| E-0.1-001 | P2 | pyproject.toml; apps/cli/main.py::handle_translate L41–107 | Entrada empaquetada `apps.cli.main:main`; default admite, `--run` ejecuta ruta foreground; R1 bloqueada L36–38 | Ruta única, no confundir admisión con producto. Dos lanzadores no implican dos pipelines productivos. |
| E-0.1-002 | P2 | apps/cli/pdf_inbox.py::submit_pdf_to_inbox L37–99 | Copia por bloques, SHA de bytes copiados, fsync, enlace duro sin overwrite, verifica colisión, falla sin soporte hard link | Identidad de fuente y publicación íntegra son capacidades necesarias; implementación por filesystem sujeta a host. |
| E-0.1-003 | P2 | apps/cli/pdf_product.py::preflight_product_run L41–75; _ingest L85–112; run_admitted_pdf L202–256; OCR main L223–261 | Preflight exige workspace/inbox, DB y Tectonic; ambos lanzadores usan misma factoría y clase Router; reconsulta estado | No diseñar otra orquestación. Host y topología efectiva no acreditados por inspección. |
| E-0.1-004 | P1 | extraction_config.py L15–36; provider_factory.py::create L17–30; pipeline_factory.py::build_extraction_pipeline L176–185; core/extraction/provider.py L5–33 | Enum declara tres proveedores, sólo PYMUPDF construible. Config posee provider_id, no modalidad. Puerto devuelve DocumentLayout. | E3 txt/ocr es prioridad condicionada; mecanismo de selección no decidido. Incompatibilidad de configuración objetivo, no defecto probado del alcance previo. |
| E-0.1-005 | P1 | infra/adapters/pdf_parser.py::parse L25–49; pipeline_factory.py L187–245 | Parser obtiene layout, mapper transforma normalized y algunos metadatos a Draft/Collection/AST. Rechaza layout/nodos vacíos. Relaciones y variantes completas no se trasladan en este mapper. | HITO 0.2 debe verificar suficiencia para N, spans, procedencia y relaciones. No inferir pérdida global de rutas no inspeccionadas ni imponer nuevo AST. |
| E-0.1-006 | P0 | pymupdf_provider.py::extract/_build_page L75–221; pymupdf_integrity.py::validate_pymupdf_page_coverage L18–64; pymupdf_math_visual.py L28–79 | Rechazo de bloques no representados, U+FFFD/U+FFFF, trazos vectoriales, matemática/prosa mixta de fuentes dedicadas; recorte de matemática visual identificada. | Bloqueos observables de cobertura limitan producto científico; no son prueba de detección universal. No retirar sin justificar preservación/verificación sucesora. |
| E-0.1-007 | P2 | pymupdf_image_assets.py::persist_png_asset L17–61 | PNG por SHA, referencia relativa a APP_ROOT, fsync + link, compara bytes preexistentes | Custodia de activos es relevante. Identidad PNG no prueba correspondencia física con región fuente. |
| E-0.1-008 | P1 | pymupdf_provider.py L248–329; core/layout/validator.py L19–69 | Concatena spans, strip y limpieza; column_index=0 y confidence ocr/layout=1.0 asignados; relaciones vacías; validator comprueba unicidad, secuencia monótona y bbox positiva | Geometría/procedencia verificable NADR-FPPPR-04; confianza no oráculo. No acreditar semántica ni orden correcto por esos campos. Efecto downstream pendiente. |
| E-0.1-009 | P2 | OCRRouterDaemon._process_document L80–129, L196–221 | SHA por f.read() completo; consulta generación antes de parser, evita parse para activos/terminados; fallos en try se registran y mueven a error si existe PDF; lectura inicial fuera de try | Identidad, reanudación y fallo explícito relevantes. Memoria y errores iniciales requieren alcance HITO 0.4; sin afirmar fallo host. |
| E-0.1-010 | P1 | OCRRouterDaemon._process_document L100–190 | Perfil derivado de raw_ast guardado; ExactBPEEstimator antes de plan; registro AST/relectura en implementación real; FSM y enqueue separados; archivo se mueve a archive después de PROCESSING | Handover a G3 conserva identidad/autoridad, pero mecanismo acoplado a AST/plan/estimador legado. HITOs 0.2–0.4 deben reconciliar garantías. No confundir estado con certificación. |
| E-0.1-011 | P2 | OCRRouterDaemon main L233–246 | Doble construcción de ASTRegistry y profiler en root daemon | Redundancia de composición observada, impacto/coste no medido. No requiere remediación dentro del HITO. |
| E-0.1-012 | P2 | graph_edges.csv / graph_unresolved.csv y los roots comprobados | El grafo no resuelve llamadas de interfaces, pero wiring confirma los destinos principales; factoría tiene otros consumidores | No inferir código muerto ni cambiar factoría sin inventario de consumidores. |

| E-0.1-013 | P2 | `ast_profiling.py` L29–75,110–169; `detectors/layout.py` L29–74; `profiler.py` L39–63 | Muestreo por página real; incertidumbre explícita, no ancho 612 ni página 0 de respaldo; bimodalidad por página | Reconciliación PPPR GAP-0.2-01/02; NADR-FPPPR-04. Corrección estática del mecanismo, no cierre retroactivo ni exactitud general. |
| E-0.1-014 | P2 | `profile_store.py` L33–40,138–210; `service.py` L95–97,128–143; `rendering/context.py` L29–45; roots OCR/G5 | Perfil guardado por document_id, conflicto y hash; G5 exige perfil y decide dos columnas según evidencia | Preservar diagnóstico y suficiencia para render; no eliminar productor sin resolver consumidor. Nueva generación/identidad: 0.4; perfil y renderer: 0.5. |
| E-0.1-015 | P2 | `graph_edges.csv`, §6.1, `test_verification_boundary.py` L106–134,172–190 | 31/23 extracción, 6/4 perfil, 3/2 selección; llamadas cotejadas; evaluación y tests reutilizan factory | Preservar atribución de referencias y tests, no sustituir sin reconciliar; 0.6/R5.1. No censo universal. |
| E-0.1-016 | P2 | `docker-compose.local.yml` L73–113; otros YAML §6.3; Dockerfile L30; `tools/pppr_local_preflight.py` | Local PPPR posterior al Atlas, root selecciona OCR/G3/G5; golden distinto | Ruta única; selección estática, no acreditación host. 0.4 y R5.5 para operación efectiva. |
| E-0.1-017 | P2 | Testigos §6.4 y §6.1 | Positivos y negativos de identidad, custodia, geometría, perfil, wiring; fakes/fixtures distintos de PDF científico | No repetir sin necesidad. Mantener responsabilidades al suceder testigos; 0.6/R5.3. |
| E-0.1-018 | P1 | `apps/cli/pdf_inbox.py` L52–76; `provider_factory.py` L17–30; `OCRRouterDaemon` L80–100; `extraction_config.py` L15–36 | Ruta admite bytes por extensión/no vacío, selecciona único PyMuPDF sin política de fiabilidad de capa previa ni perfil E3; no equivale a admisión científica | GAP-0.1-01 de capacidad objetivo frente a Scope §2; no afirmar que una fase anterior violó regla posterior. 0.2/R5.1. |
| E-0.1-019 | P2 | `pymupdf_integrity.py` L18–64; `pymupdf_math_visual.py` L28–79; `pymupdf_image_assets.py` L17–61; informe §§17.42–43 | Guardas ligadas a representación PyMuPDF, API y fuentes; custodia PNG separable como responsabilidad, no verificada para N | Falsadores E3 no cubiertos en general; no adoptar por sustitución del proveedor ni trasladar guardas literalmente. 0.2/0.5/R5.1. |

### 10.1 Fichas de evidencias P0/P1 (complemento de tabla)

- **E-0.1-004 (P1, frontera objetivo):** `ExtractionProviderFactory.create` L22–29 sólo devuelve PyMuPDF para `PYMUPDF`, caso restante Raise. Required: Scope §2 y prioridad condicionada del informe. Decision: E3 txt/ocr no implementados. Consecuencia: configuración y contrato sucesor por deliberar. No violación retroactiva. Estado: observado, DC 0.1-A.
- **E-0.1-005 (P1, compatibilidad):** mapper L202–214 usa `content=block.content.normalized` y subset de metadata; L239–245 entrega Draft→AST. Required: linaje inmutable, relaciones verificables y una autoridad lógica. Decision: B+C no fija IR. Consecuencia: no demostrar mapping fiel de N con contrato actual. Estado: observado, DQ 0.1-B.
- **E-0.1-006 (P0, bloqueo de alcance científico):** `validate_pymupdf_page_coverage` L60–64 rechaza cualquier trazo vectorial; B025 bloquea mezcla de fuentes dedicadas y prosa L147–156 del proveedor. Required: preservar activos y prosa, utilidad sin rechazo sistemático. Decision: guardas históricas legítimas fail-closed. Consecuencia: limitación demostrada de admisión para objetos presentes; no tasa de fallo ni nueva certificación. Estado: observado, DC 0.1-C.
- **E-0.1-008 (P1, metadatos):** proveedor L284–309 fija columna 0, confianza 1.0 y relaciones vacías. Required: no presentar supuestos como hechos, NADR-FPPPR-04. Decision: no usar etiquetas/confianza como oráculo. Consecuencia: mapper propaga columna y confianza, no demuestra que un consumidor las interprete como certificación. Efecto ulterior DQ 0.1-B (0.2), no GAP adicional sin evidencia causal.
- **E-0.1-010 (P1, frontera acoplada):** router L132–139 crea `ExactBPEEstimator` y prepara plan; L146–187 persiste AST y encola antes de PROCESSING. Required: contrato efectivo del traductor, trazabilidad y recuperación. Decision: T2 nativo condicionado. Consecuencia: adaptar proveedor sólo en G3 no resuelve estimación del plan; preservar garantías, no prometer transacción global. Estado: observado; DQ 0.1-D (0.3/0.4).
- **E-0.1-018 (P1, gap objetivo):** configuración actual sólo provider_id y admisión al inbox por bytes; no selección de perfil por fiabilidad. Required: Scope §2. Decision: §17.43 exige perfiles explícitos sin detector acreditado. Consecuencia: falta capacidad necesaria para adopción de E3; no se resuelve por añadir un enum ni usar auto. Estado: GAP-0.1-01 OPEN para R5.1.

## 14. GAPS CONSOLIDADOS

Separar brecha de capacidad del nuevo producto de incumplimiento normativo histórico. Un único GAP de capacidad demostrado; no se multiplican gaps por propagación ni se reabren los de PPPR.

| ID / severidad / scope | Observación y obligación | Evidencia | Destino |
|---|---|---|---|
| GAP-0.1-01 / P1 / CROSS-CUTTING | Ausencia de admisión explícita según fiabilidad de capa y configuración de perfiles E3 frente a PROJECT_SCOPE v2 §2 y condiciones de adopción §17.43. No adjudica defecto de fase histórica ni prueba inviabilidad. | E-004/018 | R5.1, con HITO 0.2 y 0.6; OPEN como brecha de capacidad, no tarea aprobada. |

### 14.1 Decision Candidates y Deferred Questions

| ID | Evidencia | Pregunta / razón de no resolución | Destino |
|---|---|---|---|
| DC-0.1-A | E-003/004/018 | Frontera y modalidad explícita: contrato sucesor aún no diseñado; no detector acreditado. | 0.2,0.6→R5.1 |
| DQ-0.1-B | E-005/008/013/019 | Suficiencia de N, mapper, fragmentos, asociaciones, confianza y regiones; no se auditaron todos los consumidores de representación. | 0.2→R5.1 |
| DC-0.1-C | E-006/007/019 | Preservación/controles frente a B02 y STEM; no extrapolar guardas PyMuPDF a N ni resolver por segunda extracción. | 0.2,0.5→R5.1 |
| DQ-0.1-D | E-009/010/014 | Custodia fuente tras archive, memoria f.read, errores antes del try, atomicidad, clave perfil/generación; presupuesto nativo y plan. | 0.3/0.4→R5.1 |
| DQ-0.1-E | E-013/014 | Necesidad del perfilador, tipo documental y formato de salida; G5 exige perfil hoy, no se acredita redundancia futura. | 0.2/0.5→R5.1 |
| DC-0.1-F | E-012/015/017 | Atribución de CV/golden/benchmarks/testigos al cambiar factory; preservar evidencia histórica, no modificar GT ni recalificar. | 0.6→R5.1 |
| DQ-0.1-G | E-003/016 | Compose efectivo, filesystem, launchers externos y host: no verificables por lectura; no se necesita ejecución para mandato estático. | 0.4/0.6; validación posterior autorizada |

## 15. ESTADO DE HIPÓTESIS

| ID | Disposición terminal | Fundamento |
|---|---|---|
| H-0.1-001 | CONFIRMADA | Wiring de foreground y daemon usa misma clase y factoría; equivalencia host NO VERIFICABLE, DQ-G. |
| H-0.1-002 | RECHAZADA | Cambio de proveedor por sí solo insuficiente: modalidad, mapper y consumidor AST/plan. Viabilidad de adaptación proporcionada no verificable aún (DC-A, DQ-B). |
| H-0.1-003 | RECHAZADA | Ausencia de arista no prueba código muerto; DI y límites del índice. E-012/015. |
| H-0.1-004 | RECHAZADA como reutilización integral directa | Guardas específicas de API, raw_blocks, trazos y fuentes PyMuPDF; preservar finalidad de integridad y verificar sucesor. E-019, DC-C. No afirmar que ningún helper sea reutilizable. |
| H-0.1-005 | NO VERIFICABLE respecto a redundancia futura | G5 consume perfil y diagnósticos; no es componente muerto actual. Suficiencia de proveedor/representación y renderer no acreditadas. E-014, DQ-E. |

Cero hipótesis abiertas del mandato. Las preguntas no verificables quedan transferidas, no convertidas en afirmaciones positivas.

## 16. RESPUESTAS A PREGUNTAS DEL MANDATO

1. Ruta real versionada: CLI/inbox → OCR Router con `PdfParserAdapter` y PyMuPDF → mapper/AST → perfil y plan → AST durable/queue/FSM → G3. Los dos roots comparten la composición; no se confirma ejecución host.
2. Capacidades existentes: identidad bytes, admisión atómica, guardas negativas, custodia de activos, perfilado con incertidumbre, validación layout, identidad/entrega durable. Necesidad de conservar mecanismos concretos no decidida.
3. Frontera MinerU: puerto de extracción/composition root y transformación posterior. No soportado hoy; N y perfil de modalidad requieren contrato explícito. No basta cambiar clase ni habilitar Docling histórico por analogía.
4. Consumidores y límites: todos los sitios de las tres factorías indexados cotejados; G5 consume perfil; testigos, benchmarks y evaluación dependen del wiring. Dependencias externas, runtime dinámico no resuelto y host no verificables.
5. Incertidumbre principal: suficiencia de representación y controles científicos sin segundo extractor ni reparación por traductor. Se transfiere a 0.2/0.6 y decisiones R5.1.

## 17. RECONCILIACIÓN CON EVIDENCIA PREVIA

| Antecedente | Observación actual y disposición |
|---|---|
| Atlas PR46 | Misma ruta lógica; local overlay posterior en PPPR. No elevar Atlas a prueba del HEAD. G5 actual rechaza DEGRADED en `CompilationService`, no confundir con tolerancia del assembler legado. |
| PPPR.0.2 GAP-0.2-01/02 y PPPR.0.6 E-010/028 | Código actual corrige muestreo y ancho supuesto en perfilado; incertidumbre llega al store y G5. No se declara cerrado todo impacto físico en G5 (0.5), ni se reescriben registros FROZEN. |
| PPPR register, G2/W2.1 | Corrobora implementación y verificación histórica de falsadores físicos y perfil; CI histórica no implica ciencia. |
| Informe §16 y cierre §17.43 | Código productivo sin cambio desde baseline R4; evidencia de compatibilidad focal reutilizada. Prioridad E3 Basic dual/T2 no acreditada, no nueva campaña. |
| DF-01/02, issue #34, Gate6 | No resueltos por este HITO, CV no recalificada. Mantener atribución histórica, recuperar sólo si justificado. |

## 21. CIERRE DEL HITO 0.1

**FROZEN v1.0.0 — mandato estático delimitado cerrado con limitaciones explícitas.** La autorización del owner de completar este HITO se materializa en el presente documento local; no se atribuye revisión independiente formal, merge, ni aprobación de un diseño. No se inicia HITO 0.2 en esta intervención.

### 21.1 Control de cierre según metodología §8.1–8.3

| Criterio | Disposición |
|---|---|
| Metadata, changelog, límite y fuentes | Completos en §§1–4; referencias exactas y nivel de lectura indicado. |
| Cobertura del mandato y módulos | Fronteras y consumidores indexados contrastados; pruebas leídas focalmente. Referencias no re-auditadas: internals de AST, inferencia, persistencia, G5 y demás consumidores dinámicos; fuera del mandato o NO VERIFICABLE según §§3,6,14. No se afirma 100% del repositorio. |
| Evidencias, severidad y separación epistemológica | 19 E-IDs estables; severidad por consecuencia, fichas P0/P1, §7. Sin cambios retroactivos de IDs. |
| Gaps y destinos | GAP-0.1-01 vinculado y dirigido a R5.1; preguntas y candidatos con destino. No se exige resolverlos para el mandato estático. |
| Hipótesis | 5 terminales, cero abiertas; hipótesis no verificable con destino. |
| Contradicciones / reutilización | §17 documenta delta PPPR/Atlas; no reescribe expedientes ni duplica gaps históricos. |
| Veredicto, garantías y siguiente paso | Frontera, consumers, perfil, testigos y límites identificados; secuencia auditoría → ADR Maestro/NADR → plan → código intacta. |

**Garantía exacta del cierre:** el mapa estático y los contratos observados son atribuibles al commit fijado. El perímetro es el de la ruta de entrada, composición de extracción y handover; no el de toda la arquitectura. Este cierre no demuestra ausencia de consumidores dinámicos/externos, identidad efectiva de recursos en Windows, suficiencia de MinerU, exactitud científica ni rendimiento integral. No se ejecutaron tests, modelos, Compose ni instalaciones. No se modificó GitHub; se preserva v0.1.0 original y se entrega una nueva versión local congelada. La ubicación versionada bajo iniciativa R5 y la ratificación de incorporación documental serán decisiones separadas; no se crea estructura nueva por este cierre.

**Siguiente paso:** HITO 0.2 — representación documental, normalización y protección, usando E-005/006/007/008/013/014/018/019 y DQ-B, DC-C, DQ-E, sin volver a repetir la extracción ni comenzar el diseño. R5.0 sigue IN_PROGRESS; los HITOs 0.2–0.6 NOT_RUN. R5.1–R5.5 NOT_RUN. PRODUCT_READINESS NOT_CERTIFIED, SCIENTIFIC_AUTHORITY NOT_ACCREDITED, SCIENTIFIC_APPROVAL ABSENT, PERSONAL_ACCEPTANCE NOT_EVALUATED.
