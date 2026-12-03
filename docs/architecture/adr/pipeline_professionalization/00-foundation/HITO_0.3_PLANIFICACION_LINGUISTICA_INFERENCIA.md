# HITO 0.3 — Planificación lingüística e inferencia

**Estado:** FROZEN v1.0.0 — cierre forense estático local con limitaciones; no diseño, adopción ni integración aprobados.  
**Fecha:** 2026-12-03 ART.  
**Iniciativa:** R5.0 / pipeline_professionalization.  
**Baseline P:** `1dfd0d5a7525ed0f5cff99e6ef4c6116ef8991ce`, PR99 MERGED; árbol `e399df0aec4474e267a662e9298c6d2e1a231b58`.  
**Scope:** PROJECT_SCOPE v2.1.0 APPROVED, blob `3b4e597e7a61b3e91be98acb976ce50f98daaec2`.  
**Predecesores:** HITO 0.1 FROZEN blob `dec81194e6eb3db518d7f0074a0af4beb525d09e`; HITO 0.2 FROZEN blob `d170933b145e0c84bd3b42b406305b987cc11418`, ambos integrados.  
**Ubicación prevista:** `docs/architecture/adr/pipeline_professionalization/00-foundation/HITO_0.3_PLANIFICACION_LINGUISTICA_INFERENCIA.md`; no se abrió PR100 ni se modificó GitHub.  
**Autoridad:** Architecture/Audit Board; metodología forense 1.2 v1.2.0 FROZEN, metodología ordenada v1.3.0 FROZEN, ENGINEERING_PRINCIPLES y Scope.  
**Permiso:** lectura, contraste, análisis estático y relectura de evidencia existente. Sin generación, descargas de pesos, instalación, tests productivos ni modificación de código. Los scripts históricos se leen, no se importan/ejecutan.

## Changelog

| Versión | Fecha | Cambio |
|---|---|---|
| 0.1.0 | 2026-12-03 | Apertura, contrato T2/llama.cpp, instTrans, recotejo R3.4, contraste principal G3, composición por capacidades, inventario inicial, hipótesis y residuales. |

| 0.2.0 | 2026-12-03 | Segundo incremento: contexto efectivo, recotejo R3.3, plantilla histórica, EOG/gramática/tokenización, validación y consumidores focales. E-027–040; §15–16. |
| 1.0.0 | 2026-12-03 | Cierre estático: identidad, caché, autoridad, consumidores, normas, evidencia E-041–054, censo A y transferencias; §§17–22 prevalecen sobre checkpoints intermedios. |

## 1. Resumen ejecutivo

**Actualización de cierre v1.0.0:** 54 evidencias (40 preservadas, 14 nuevas), dos gaps P1, cinco DC, tres DQ dispuestas, diez hipótesis terminales. El contrato nativo de T2 es una alternativa fundada al prompting G3 histórico; no se acredita instTrans exacto ni composición híbrida. Se distingue identidad de esquema, petición, generación e intento; no se reactiva caché/replay legacy ni se pierde autoridad al simplificar cuotas. El censo A y §§17–22 cierran el mandato estático y transfieren las decisiones a 0.4–0.6/R5.1. Las secciones intermedias preservan el estado de cada incremento.

T2 es un traductor especializado con contrato propio, no simplemente un LLM generalista que deba recibir el JSON de G3. La familia declara traducción condicionada mediante instTrans, glosarios y contexto; existen implementaciones de clientes oficiales. Su capacidad de obedecer esas restricciones en el GGUF Q8_0 fijado no se ha acreditado. El patrón histórico simple sí tiene testigos operacionales directos, junto con falsadores científicos. No abandonar ni ampliar selección R4.5.

La ruta G3 vigente impone un modelo remoto histórico, tokenizer cl100k, presupuestos y envoltorios destinados a otro modelo. No basta cambiar una URL. Las garantías de cobertura, identidad, protección, resultado completo y recuperación no son equivalentes a esos mecanismos. La planificación previa a protección puede dividir unidades científicas; además, el presupuesto medido no es el prompt tokenizado efectivo de T2. Los perfiles compuestos de extracción exigen conservar procedencia relevante y resolver admisión antes de traducir, sin hacer del traductor un adjudicador OCR. Se propone estudiar las fronteras mínimas, no construirlas todavía.

## 2. Perímetro y epistemología

- Entrada: evidencia admitida y autoridad documental de 0.1/0.2; origen de unidades y contenido protegido. Salida: resultado de traducción atribuible por unidad/segmento, entrega a staging y reconstrucción. Recursos, persistencia, leases/recuperación completos → 0.4; geometría/TeX/publicación → 0.5; validación global, licencias y compatibilidad → 0.6/R5.1.
- Diferenciar Observed (lectura exacta, artefacto o antecedente), Required (garantía de Scope/autoridad pertinente), Decision (candidato sin aprobación). No afirmar conformidad científica por CI, tokenización, sintaxis, hashes o métricas del desarrollador.
- V7 íntegro: 69/69 hashes del manifiesto recalculados. Grafo del owner SHA256 `58c11e355fa79de46ccdf066a4b68623978263cf1584f6eeb34a66f72c307e1d` seis archivos regulares leídos con libarchive, tamaño conforme, sin instalar. Baseline grafo `8abc38cfae526fd5b748ab985d53d1807d2304d6` y borrado PDF dirty declarado. Comparación Git hasta P: 11 commits ahead, 0 behind; no cambios productivos, fuera de docs sólo CI y retiro del test documental. Grafo índice conservador (610 módulos, 7595 aristas resueltas, 8869 no resueltas, 1405 sitios dinámicos); no prueba de ejecución ni ausencia de consumidores.
- Lectura de V7/06 y HITO 0.2 §§11–15, informe focal (no 3746 líneas completas); lectura dirigida upstream y código P. Censo residual no completo. No afirmar inspección física de pesos, tokenizador ejecutado ni host disponible.
- PPPR obsoleta como iniciativa por owner; preservar evidencia y garantías por sujeto, no reactivar plan ni importar normas no aprobadas. Sucesión normativa R5.1.

## 3. Transferencias recibidas

| ID anterior | Disposición en 0.3 |
|---|---|
| DQ-0.1-D | Presupuesto efectivo por traductor y efectos de preparación; custodia fuente/identidad durable a 0.4. |
| DC-0.2-B | Protección y unidades mínimas; no tratar spans del extractor como unidad científica o unidad lingüística atómica. |
| DC-0.2-G / DQ-0.2-D | Incorporar composición modular a contrato de entrada; no decidir layout/reconocedor ni ejecución híbrida. Elegibilidad y viabilidad a 0.4/0.6/R5.1. |
| DC-0.2-F | Separar identidad de contenido de artefacto y generación; contexto/modelo/template/plan y productor efectivo atribuibles; persistencia a 0.4. |
| GAP-0.1-01 / GAP-0.2-02 | No duplicar gaps de admisión y representación. El traductor no corrige por sí mismo omisión, error OCR, asociación o continuidad. |
| DC-0.2-C / E | Jerarquía acreditada, captions/notas traducibles, protección de objetos y asociaciones; frontera a 0.5. |

## 4. Fuentes fijadas y autoridad

### 4.1 Proyecto

Repositorio `RDsanchez-git/translator_pdf`, todos los paths de código siguientes relativos a P. Enlaces base: https://github.com/RDsanchez-git/translator_pdf/tree/1dfd0d5a7525ed0f5cff99e6ef4c6116ef8991ce . Informe `docs/architecture/adr/pipeline_professionalization/INFORME_INVESTIGACION_Y_HOJA_DE_RUTA.md`, blob `24ded37200314c4d2c8eada4137c983f764d47de`; focal §§12.77–80 L1993–2023 (pines de investigación, también reconsultados en preparación V7), §15.11 L2498–2514, §15.34 L2735–2752, §15.53–54 L2853–2873, §16.11 L3115–3122, §17.43 L3723–3746. Matrices y otros rangos 12.95/14/15.24–35 requieren reconciliación residual. Atlas `docs/architecture/adr/pipeline-stabilization/handoff/ATLAS_RUTA_OPERATIVA_UNICA_PDF_PDF.md` blob `da432d67c43cd8d5ead6018f66e4ac988e4cdca2`, L12,28–49,75–87 y censo posterior; contraste focal, no reauditoría completa. Metodología `docs/architecture/1.2_METH_FOR_FORENSIC_HITOs.md` blob `8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4`, L827–858. NADR-FPPPR-03 `docs/architecture/adr/pdf-pdf-product-readiness/NADR/NADR_03_Coherencia_Contractual_Inferencia_G3.md` blob `0dc019069100b1638784dd0cfd79a5cc52bd7a7b` L90–118, FROZEN: intención, compatibilidad, medición de petición efectiva y límites, identidad, rechazo previo; egress y coste aplican a ese sujeto remoto, no prescribir FinOps al local. F17BIS-06 PROPOSED no obligatorio. F18 incertidumbre y autoridad a 0.4; sucesión formal pendiente.

### 4.2 Modelo, runtime y fuentes externas

- T2: `IndexTeam/Index-Translate-9B-GGUF`, revisión `99b61b5438972ce145b1393da1591f9a864b9da8`, `Index-Translate-9B.Q8_0.gguf`, 9.786.060.224 B, SHA256 `21c65d2f8402ee03cb90135b29d8b9eceba7d6ed4ef680c8fcede2def77b5184`, Git oid `a3a9d53ba911406ec8b141c5ac11b5cdaa7cca11`; fuente histórica informe 12.77–80. Revisión exacta README no recuperada por web; no afirmar igualdad con main. Tarjeta pública base fijada `4e06279e62352dab96bbeb6fa0579bca5e822d75`: https://huggingface.co/IndexTeam/Index-Translate-9B/blob/4e06279e62352dab96bbeb6fa0579bca5e822d75/README.md ; GGUF público https://huggingface.co/IndexTeam/Index-Translate-9B-GGUF . Apache-2.0 declarada; revisar licencias de todos componentes 0.6. Sin descargar pesos/mmproj.
- I = `bilibili/Index-Translate@614c73cba3889a62defbab6c1a816bb00f7b17b2` (main resuelto al consultar, no vinculado criptográficamente a GGUF histórico): https://github.com/bilibili/Index-Translate/tree/614c73cba3889a62defbab6c1a816bb00f7b17b2 . `docs/prompts.md` blob `0e29f7ba67c55fa89e93ae5b3fecdc65c353e1c3`; `inference/llm/translate.py` `95b90a10e22ca13f9a6f4ba497bebbacc2e00549`; `inference/llm/call_api.py` `d80a4fd8a6e1409857f575fb1717e5a85c301d80`; `inference/llm/doc_translate.py` `cc4ce6fe96334c5a50e858488ff1f1709805ab1c`; `benchmarks/insttrans/README.md` `26ae216e9aa4f2eee71b19d04e87f9fde7ffbb29`.
- L = llama.cpp b12024 commit `ddf48f85c933c1f438212a02eb21e7b001d2d37d` https://github.com/ggml-org/llama.cpp/tree/ddf48f85c933c1f438212a02eb21e7b001d2d37d . `tools/server/README.md` `66a34ff84d77aa8826567ff68fe59e31f65ee4ec`; `server-context.cpp` `9377e3c1757ae55046bc08c78eaa5ec187a6e7cf`; `server-task.cpp` `1a0d434a1f3169bd591a662874de5d8096fa94e3`; `server-common.cpp` `311eb4f12fb4c5f1d3efd5e455997735fb3a59bf`; `server.cpp` `8b1d426506fdeb0f46b6a5ac225c08766d546399`; `src/models/qwen35.cpp` `8a4e434117faf2dbb819b874b682f764d9dd7f34`.
- Paper autores, arXiv v2 12 Oct 2026, HTML (no PDF): https://arxiv.org/html/2609.40181v2 , §5.3 tabla20, §3.3/B.4 y tabla1. Diferenciar resultados de autores, modelo base/familia, cuantización/perfil exactos y nuestros casos. Estudio independiente Karpinska/Iyyer WMT2023 (resumen web) https://aclanthology.org/2023.wmt-1.41/ : párrafos literarios vs frases, mejoras y errores críticos; no extrapolar a PDF STEM ni T2. Búsquedas públicas también en GitHub Issues y Reddit, sin testigo independiente localizado de configuración exacta Q8_0/b12024 EN→ES STEM híbrida; no inferir ausencia universal. No incorporar nuevas tecnologías por tendencias.

## 5. T2: frontera de traducción nativa

### 5.1 Hechos históricos comprobables

Qwen3.5, traducción textual sin mmproj; plantilla efectiva histórica SHA256 `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715`, perfil CPU6/GPU0/ctx4096/slot1, seed42/greedy, reserva2048, sin context shift ni cache prompt. Son condiciones observadas, no constantes universales. T2 use único rol user, instrucción china con destino 西班牙语, dos LF y fuente, sufijo assistant con think vacío cerrado. `/props` reportó EOS 248044/endoftext; terminación observada 248046/im_end. No confundir metadato EOS y token efectivo EOG. No reintroducir T3; T1 alternativo con colisión EOS3 `$` y EOT127960, preservada. No aplicar su stop a T2. L qwen35 L97–132,159–215,495–508 diferencia bloques MTP y normales; warnings históricos no acreditan fallo de capa principal. No activar MTP ni editar GGUF. Recurso/gestión procesos → 0.4.

R3.1 T2: 654/642/655/630/621/652 tokens efectivos de E0–E5, sin necesidad de segmentar; recortes terminales CRLF/LF E0/E5, originales intactos. Diferenciar fuente canónica y efectiva, registrar recortes, no strip destructivo general.

### 5.2 InstTrans: oportunidad y límite

I `translate.py` L162–274 construye fuente, destino, género, lista ordenada de restricciones, mapeos terminológicos y salida sólo traducción; si el input es objeto JSON y se solicita preservar JSON puede pedir mismas keys/valores traducidos. Distinguir eso de G3 anidado con hashes y miembros. L271–274 aplica `.strip()` incluso en prompt simple, L247–265 en restringido. El prompt histórico del testigo coincide con modalidad simple sin restricciones (puntuación efectiva `。`, no copiar ejemplo README que usa otra). L382–389 usa chat.completions y desactiva thinking. El ejemplo CLI extrae texto, no acredita cobertura ni termina con validación científica. I `call_api.py` L213–280 elimina pensamiento, streaming tolera JSON inválido y UTF8 replacement, imprime sin verificar identidad de miembro, completitud ni terminación. Reusar conocimiento del contrato, no importar wrapper de ejemplo como producción. I `docs/prompts.md` L61–112 recomienda restricciones/identity mapping y placeholders; su formulación de certeza no es prueba de cumplimiento. El propio benchmark separa formato, terminología, calidad; matemática académica es soft/judge, no prueba literal. I benchmark L66–102 incluye 412 anotaciones academic_format_preserve, no equivalentes a 412 aciertos; corpus 3000. Paper §5.3 tabla20: 9B weighted IF single 0.8894, combined 0.8560 (autores, no nuestro perfil). No usar como probabilidad de éxito en nuestro corpus. Cualquier variante instTrans, glosario o JSON para T2 requiere validación prospectiva de compatibilidad, protección y coste. No ejecutar nuevas solicitudes.

Index-NativeLong es variante especializada en documento largo, no sinónimo de T2. I `doc_translate.py` L5–11,46–69 y paper tabla1 distinguen contrato, contexto y perfil. Incluso si modelo base admite gran contexto, host ctx4096 fue efectivo. No promover Nailong, no descargar ni repetir ranking. Contexto vecino puede ayudar; no concatenar por rutina párrafos ajenos, encabezados o traducciones previas al texto objetivo sin distinguir su función. Precedente WMT2023 literatura apoya estudiar unidad discursiva, no acredita método científico.

### 5.3 Runtime exacto y garantías

L server.cpp L171–205 expone /health, /props, /completion, /chat/completions, /tokenize, /apply-template, y ruta input_tokens; nombres no prueban equivalencia de contratos. L server-common.cpp L991–1024 distingue strings y IDs en arrays, sólo agrega especiales al primer string según flags; L1480–1515 mezcla kwargs, requiere boolean enable_thinking y genera prompt. Históricamente usamos render y tokenizer efectivos, IDs en /completion para evitar retemplating y doble BOS; no es mandato universal HTTP. Especificar idioma y perfil, validar prompt efectivo antes de generar. Comparar /completion con /chat/completions y medición input_tokens pendiente; no asumir que mismas strings/JSON producen IDs idénticos. Estudiar metadata GGUF, tokenizer y template exactos sin descarga de pesos; limitación README exacto no accesible.

L server-context.cpp L2137–2263: acumulación texto y tokens, retención de UTF8 incompleto, stop string puede eliminar sufijo; `ctx_shift` desactivado impone truncamiento al límite (incluye condición +1), límite n_predict, EOG termina. No asumir `input+reserve<=ctx` suficiente en toda semántica de frontera; respetar margen/guardas efectivos. L2348–2369 cada parcial asigna un ID del token actual y contador acumulado; L2403–2435 final streaming content/tokens vacíos, contadores separados. L server-task.cpp L332–354 emite stop_type, stopping_word, truncated, tokens_evaluated/predicted/cached y timings; finish_reason genérico no equivale a todos ellos. UTF8 puede generar diferencia de contadores; no inventar IDs ni aceptar pérdida de transporte por analogía. T1 E0 diferencia histórica 965 vs 967 (informe 15.15); explicación compatible no causa acreditada sin transporte. Valorar no-stream frente a stream por completitud y coste; no ejecutar. Grammar/JSON schema podrían limitar sintaxis, no semántica ni asociación; lectura de esas fronteras pendiente.

## 6. Recotejo primario local (sin ejecutar auxiliares)

V7 `04_EVIDENCIA_PRIVADA/R3.4/r3_4_t2_translate_v1.rar`: 14294 B SHA256 `6bfb23692c6cdf2cb49a4e602b107f25722bfae355073f4f6935d02e2f040864`; 16 miembros regulares leídos por libarchive con tamaño verificado. `r3_4_summary.json` 10116 B SHA `1693a2df3d215fba9030c2c4a82f73b061f8336a2b45e0e84f82f279133d88b5`. Comparación nueva directa del transporte con N/X, token_ids, terminal, request y resumen. Solicitud literal tiene prompt array 37 IDs, n_predict2048, temp0, seed42, top_k0/top_p1/min_p0, neutral penalties, ignore_eos=false, stop im_end, cache_prompt=false, stream/return_tokens=true, n_cmpl1/id_slot0. Texto renderizado contiene user, fuente 33 B, turnos y think cerrado. 10 eventos JSON válidos, 9 parciales con IDs y final vacío; concatenación exacta de content = N.txt = X.txt (37 B), concatenación IDs = token_ids.json 9 IDs, terminal igual último evento, 37 evaluados/9 predichos, stop_type=eos, stopping_word im_end, último ID248046, truncated=false. 4/4 hashes prompt/N/X/transporte iguales a resumen. Restaurado 1334 B SHA `d03768f4a42e1f7ca52f431fedf44efd49cbda2a6e345316dd82ec79cbe13dfd` igual a resumen. No se imprimen claves del servidor ni archivos privados de credenciales.

Protección sidecar: fuente E3 Markdown T y PDF identificados, label offset UTF8 [198,231) dentro del original 1330 B; prefijo/sufijo hash disponibles. El informe §15.34 documenta cotejo previo físico de 72 valores, 12 encabezados, 6 filas y restauración idéntica al histórico directo; no se rehizo adjudicación física en este incremento. Ahorro focal: entrada 860→37, salida 832→9, 362.609→4.812 s (75.36x), NO E2E, no presupuesto universal. Ilustra seleccionar sólo prosa pertinente y preservar resto, no obligación de traducir interiores tabulares. Original Markdown se usó en prueba histórica; no cambiar preferencia por N de 0.2.

T1 R3.4: RAR 30863 B SHA `6e39b6cf11b31f10c120478f9192de8a02a210e64e50a85061ca37273c927d9a`, 16 regulares; resumen 17824 B SHA `d12eb3b1c531bbc82e5bba519154c3126d2cdfb71065b4ddf05f008874e9e339`, 373/613 tokens, EOS127960, complete pending scientific review, no truncamiento. Informe R3.4: tres marcadores restaurados no preservaron asociación científica. No atribuirlo a T2 ni a B02.4 directamente. R3.5 integral C-P01 RAR ausente de V7, informe §15.53–54 registra U4 pérdida de marcador de nota, U3 error relación financiera, 4/4 terminación/fit, guard fail-closed, no PDF final. No rehash transporte ausente ni afirmar causa writer. R3.5 extract CP01 está disponible pero no equivalente al integral.

Control de identidad: `R3.2/r3_p_summary.rar` de V7 SHA `ad8b6eec127aebcfdc301d07aa1438ba5a3fcfbc822c7ad130705c4086ca592c` contiene resumen T3 STOPPED, no T2 §15.11. `R3_ANTECEDENTES_RECUPERADOS/r3_3_summary.rar` SHA `a369100941ac9c449d6f47d9e5bfef759a2468af5628a6e61f1d3632ebbf883a` es T1 con terminación defectuosa; `r3_3_summary t1.rar` es T1 STOPPED. No atribuir por nombre. Helpers recuperados `pprof_r3_p_v4.py` L165–241,334,389–413 y `pprof_r3_3_focal_v2.py` L131,224–227 leídos como evidencia, no ejecutados. Los resúmenes T2 completos R2/R3.1/R3.3 faltantes y transportes históricos ausentes se delimitan; no repetir campaña para recuperarlos. Los resultados históricos documentados conservan su autoridad y limitaciones.

## 7. Contraste actual del pipeline

### 7.1 Entrada, planificación y presupuesto

P `apps/ocr_router/__main__.py` L127–146 instancia `ExactBPEEstimator()` y `prepare_contextual_plan` antes de registrar plan/AST; `core/validation/estimators.py` L8–16 default cl100k_base. VerifiedHarmonyEstimator L78–112 mide texto ordinario o200k verificado, no template real ni tokenizador T2. No basta ajustar window=4096. P `contextual_plan.py` L35–55 verifica hash, L60–109 agrupa contexto acreditado y heading H1–H3, UNKNOWN se preserva, L115–129 default ChunkPolicy. Mantener jerarquía semántica/contexto atribuible; UNKNOWN no equivale a excluir todo título del alcance futuro (0.2/0.5). Context snapshots derivan del mismo AST (`plan_context_contract.py` L18–97), verificación valiosa, no demuestra que contexto efectivamente enviado sea adecuado al T2.

P `semantic_chunking.py` L29–45 miembros con node/seq/segment/text/type/strategy, no spans ni productores relevantes; L69–81 split regex y 1500−100=1400 tokens; L174–230 cuando overflow divide por `(?<=[.!?])(?=\s+[A-Z0-9])`, conserva bytes al concatenar pero no comprueba protección antes de partir; L232–240 suma conteos por fragmento, no count de solicitud efectiva. Ejemplo analítico: texto largo con fórmula que contiene `\text{A. B}` puede dividirse dentro si coincide patrón; un miembro queda sin cierre y el bridge lo rechaza. No prueba ejecutada, ni frecuencia. Se necesita presupuesto dependiente de proveedor y atomicidad de unidades protegidas antes de split, no simple cambio regex. Ninguna obligación de un único tokenizer ni de dividir siempre por oración.

P `manifest_contract.py` L41–72 concatena miembros y decide TRANSLATE/PRESERVE/PARTIAL por tipo/strategy/nivel; L75–143 comprueba unicidad, orden, secuencia, hash y reconstrucción literal fuente por miembro. No comprueba cobertura PDF→AST, exactitud OCR ni pertenencia científica. `PRESERVE` evita I/O; `PARTIAL` por tipo no acredita selección granular real. En R5, protección puede expresarse por capacidad y evidencia de contenido admitido, no por etiqueta nativa solamente.

### 7.2 Prompt y admission efectivos

P `sync_bridge.py` L150–241 exige EN→ES, máscara de LaTeX explícito por miembro con namespace global y rechazo colisión/fragmento sin cierre, construye G3_CHUNK_RESPONSE_V1, modelo copia hashes/IDs. L242–282 verifica contexto y usa factor expansión2, rechaza fallback no acreditado. L287–351 exige admisión y generación atribuible. L364–405 obtiene resultado y parsea JSON, valida placeholders por conjunto/contaje y restaura literal; no verifica asociación dentro del mismo miembro. L406–411 timeout cancela future, no acredita efecto no iniciado. `core/normalization/explicit_math.py` L22–82 reconoce sólo delimitadores explícitos, no OCR; `latex_sanitizer.py` L16–28 usa scanner, L31–42 restaurador tolerante no equivale al bridge estricto. No usar máscara literal como oráculo ni dividir dentro de expresiones. Heredar NFKC no es requisito (0.2).

P `prompt_builder.py` L63–131 schema lógico + compresión y fallback lógico, `core/prompting/measurement_adapter.py` L10–26 mide JSON canónico del esquema; `core/finops/measurement.py` L36–49 mide string por partes y overhead, no secuencia renderizada del modelo. `core/validation/budget.py` L54–111 usa ventana 8192/1048576 y reserva clamp256–4096, factor; lógica no garantiza input/output/context efectivo T2. `apps/llm_workers/g3_admission.py` L147–210 mide JSON de request Groq y límites, autoriza egress/coste, configura controles comerciales específicos. Garantía valiosa de admisión previa, no implementación transferible literal al producto offline.

### 7.3 Wiring y resultado

P `runtime/engine.py` L58–72 config fija groq/json/v1.0/llama3-70b-8192; L75–151 create processor exige GROQ_API_KEY incluso en rama fake observada, cl100k y ventanas 8192/1048576; construye quota SQLite y provider stack con cache_db_path=None, pre_effect_admission sólo offline_scope. L173–198 verificación AST/plan/snapshots; L251–282 sólo instancia processor si necesita inferencia. P `sync_bridge.py` L287–299 bloquea modelo retirado y falta admisión. No afirmar ejecución real Groq. `provider_stack_factory.py` L36–96 Groq/Gemini/override explícito, CB→cache opcional→quota→provider, no T2 local seleccionado; L98–151 witness free no product root. No habilitar llamadas de red ni levantar guardas. Retiro de quota comercial, CB/cache/concurrencia se decide en 0.4/R5.1 según garantías, no mera limpieza.

P `core/prompting/dialects/openai_compatible.py` L18–28 system/user y json_object; L30–61 parsea outer, extrae expected_key, proyecta finish_reason y usage (0 si ausente). P `apps/llm_workers/adapters.py` L78–133 control específico free/permit exige único choice/stop (L122–123), otras rutas no se acreditan como validación universal. P `InferenceResult` L4–12 content + counts + latency + finish_reason. `sync_bridge` L369–405 no consulta finish_reason después de retorno; en ruta inspeccionada validación de forma no exige terminación nativa universal. No imputar regresión runtime de camino bloqueado: incompatibilidad a considerar en GAP-0.3-01, no romper validación free específica. P `result_contract.py` L73–147 exige exact keys y miembros no vacíos, hash fuente/orden, L150–175 conserva whitespace de borde, completa cobertura de respuestas antes de recomposición. Garantías se pueden mantener sin exigir que el modelo recopie identificadores si se vincula resultado por solicitud verificada a una unidad; candidato, no diseño. `runtime/chunk_staging.py` L50–119 PRESERVE raw_response=None, revalida lease antes de efecto, entrega respuesta al staging. No diseñar ahora recovery/caches ni DB. 

## 8. Perfiles compuestos de extracción: implicación lingüística

Un solo recorrido soportado no significa único motor ni mezcla arbitraria. El producto puede eventualmente admitir perfil integrado o composición acreditada de capacidades, con una sola autoridad lógica, datos nativos inmutables, roles explícitos y sin fallback/ensemble rutinario. No aprobar E3+E1, no nueva ejecución. Antes de planificar, contenido debe tener cobertura y condición de admisión conocida; no obligar al traductor a reparar conflictos u omisiones. La selección del traductor se mantiene independiente del extractor, pero la compatibilidad efectiva del perfil compuesto y las capacidades entregadas es no compensatoria. No generar matriz cartesiana de adaptadores por proveedor.

| Situación | Observed / Required / Decision candidata |
|---|---|
| Prosa digital E3, fórmula E1 en mismo párrafo (hipotético) | Procedencia de cada unidad y orden/relación acreditados; no separar por proveedor si destruye frase, no tratar etiqueta matemática como verdad; plan lingüístico opera sobre autoridad admitida y protección, conserva vínculo de ambos productores. |
| Dos spans E3 de una sola expresión | No confundir span con unidad científica; no fusionar por proximidad automáticamente; resolver cobertura/atomicidad antes de segmentar. |
| OCR discrepante o región omitida | No traducir como si estuviera acreditada; resolver admisión y evidencia upstream, no pedir al traductor corregir/conciliar. Rechazo explícito no PASS científico. |
| Caption común a varios gráficos | Traducir texto pertinente una vez; conservar relaciones con todos los objetos acreditados, no duplicar petición por imagen. No reconstruir relación por traducción. |
| Objeto protegido | PRESERVE/no inferencia, incluso si proveedor ofrece HTML/LaTeX; original físico/activo sigue autoridad evidencial. Etiqueta parcial no permite omitir prosa. |
| Identificador o fórmula dentro de prosa | Protección nativa cuando suficiente, determinística cuando proceda; literalidad y asociación comprobadas separadamente; contexto no debe introducir texto objetivo adicional. |
| Perfil compuesto + traductor distinto | Mismo contrato común de admisión, cobertura, protección, presupuesto y resultado; adaptar prompt/tokenizer/stop/protocolo a traductor seleccionado; acreditar combinación, sin exigir soporte de todas las combinaciones. |

Candidatos de trabajo: petición simple por unidad lingüística suficiente; instTrans nativo cuando restricción/contexto útil y acreditado; agrupación de múltiples objetivos sólo si retorno atribuible y límites demostrados. No elegir unidad de llamada, tamaño, concatenación, diseño DTO, interfaz por capacidad ni registro nuevo. No imponer chunk=span ni chunk=nodo ni párrafo por regla universal. No enviar nativos enteros, coordenadas, hashes y metadatos al modelo si no aportan valor; mantener trazabilidad fuera de generación. Evaluar protección por segmentación/mascarado/contrato nativo sin perder concordancia sintáctica y asociación. Ejemplos conceptuales no ensayos.

## 9. Censo inicial reproducible del grafo

Consulta exacta: callee igual a símbolo o empieza con `símbolo.`; cuenta incluye invocaciones a miembros y clases, tests y evaluación; no es número de ejecuciones. Filas del CSV 7595; exclusión `tests/` sólo para columna de paths. Se verificaron los productores/consumidores principales arriba, no todos los archivos listados; residual para siguiente incremento.

| Símbolo | Aristas | Archivos | No-test (recuento por archivo) |
|---|---:|---:|---|
| core.chunking.contextual_plan.prepare_contextual_plan | 13 | 10 | apps/ocr_router/__main__.py 1 |
| core.chunking.semantic_chunking.TokenBudgetChunker | 20 | 11 | contextual_plan.py 2; semantic_chunking.py 3 |
| core.validation.estimators.ExactBPEEstimator | 10 | 10 | apps/benchmark/runners/gemini_runner.py 1; groq_runner.py 1; apps/cli/legacy_translate_async.py 1; apps/llm_workers/__main__.py 1; apps/ocr_router/__main__.py 1; runtime/engine.py 1 |
| apps.llm_workers.sync_bridge.SyncProviderBridge | 41 | 10 | apps/llm_workers/__main__.py 1; sync_bridge.py 2; runtime/engine.py 1; tools/evaluation/benchmark_sync_bridge.py 9 |
| apps.llm_workers.prompt_builder.PromptBuilder | 25 | 15 | benchmark gemini/groq 1+1; legacy_translate_async 1; llm_workers/__main__ 1; runtime/engine 1 |
| core.chunking.manifest_contract.ChunkPlan | 43 | 20 | contextual_plan 1; manifest_contract 3; plan_context_contract 1; infra/db/control_repo.py 2; infra/db/staged_publication.py 1 |
| core.chunking.result_contract.parse_chunk_response | 17 | 5 | sync_bridge 2; result_contract 1; control_repo 2 |
| core.chunking.result_contract.materialize_node_results | 19 | 7 | staged_publication 2 |
| apps.bootstrap.provider_stack_factory.build_provider_stack | 8 | 7 | benchmark gemini/groq 1+1; factory 1; legacy_translate_async 1; llm_workers/__main__ 1; engine 2 |
| core.validation.budget.PromptBudgetCalculator | 23 | 15 | benchmark gemini/groq 1+1; legacy_translate_async 1; llm_workers/__main__ 1; engine 1 |

No declarar legacy muerto por ausencia de arista. Reconciliar tests relevantes, validaciones semánticas y dispatch dinámico; evaluación de comparabilidad 0.6. 

## 10. Registro de evidencia estable

Severidad P1/P2 preliminar por impacto científico/contrato, no nuevos incumplimientos históricos retrospectivos. P = baseline exacta; I/L = commits §4. Los blobs P quedan listados §11. Cada registro identifica fuente y separa observado/requerido/disposición candidata. No reasignar IDs.

| ID | Sev. | Fuente | Observed | Required | Decision candidata |
|---|---|---|---|---|---|
| E-0.3-001 | P2 | P; PR99; Scope; V7 §06 | Baseline integrada, 69/69 hashes V7. | Autoridad trazable y scope configurables. | Reusar HITOs, no reabrir. |
| E-0.3-002 | P1 | Informe 12.77–80; T2 R3.4 props/summary | Pin Q8_0, plantilla y perfil efectivos; EOS248044 vs terminal248046. | Identidad de configuración/contrato nativo. | Adapter por perfil, no stop universal. |
| E-0.3-003 | P1 | I translate.py L162–274; docs/prompts L61–112 | instTrans existe, glosario y contexto; `.strip()` y formato JSON condicional. | Traducción fiel y transformación atribuible. | Evaluar variante nativa, sin imponer JSON G3 ni aprobar protección por prompt. |
| E-0.3-004 | P1 | I benchmark L66–102; paper §5.3 | Calidad vs instrucciones, academic soft, IF compuesto menor. | No compensar defecto crítico ni equiparar benchmark a garantía. | Acreditación prospectiva perfil exacto; no ranking nuevo. |
| E-0.3-005 | P2 | I translate.py L382–389; call_api L213–280 | Cliente user-only, thinking off, lectura tolerante y print; sin atestación completa. | Error/terminación y vínculo de respuesta explícitos. | Reusar contrato, no wrapper ciegamente. |
| E-0.3-006 | P2 | I doc_translate L5–11,46–69; paper tabla1/B.4; WMT2023 resumen | NativeLong distinto; contexto puede ayudar y errores persisten. | Contexto útil sin texto extra. | No añadir modelo; comparar contrato contextual T2. |
| E-0.3-007 | P1 | L server.cpp L171–205; server-common L991–1024,1480–1515 | Endpoints y render/IDs/flags diferenciados. | Tokenizar petición efectiva sin doble especiales. | Medición por traductor; evaluar variantes soportadas. |
| E-0.3-008 | P1 | L server-context L2137–2263 | Stops, EOG, truncamiento y límites distintos. | Terminar conforme al contrato, no aceptar sólo HTTP200. | Estado de finalización específico por perfil. |
| E-0.3-009 | P1 | L server-context L2348–2369,2403–2435; task L332–354 | Parciales retienen UTF8 y emiten un ID; terminal streaming vacío. | Integridad de transporte y contadores atribuibles. | No equiparar conteos universalmente, evaluar stream/no-stream. |
| E-0.3-010 | P2 | L qwen35 L97–132,159–215,495–508 | MTP separado; advertencias históricas compatibles con no especulación. | No modificar modelo por advertencia no causal. | Lifecycle/recursos 0.4. |
| E-0.3-011 | P1 | R3.4 T2 RAR §6 | 37/9 tokens, 10 eventos, 4/4 hashes, N/X/IDs/terminal iguales, im_end. | Resultado y fuente efectivos vinculados. | Testigo de llamada simple, no acredita instTrans. |
| E-0.3-012 | P1 | R3.4 T2 sidecar/restored + informe 15.34 | Selección etiqueta, 860→37/832→9, 75.36x focal; integridad histórica 72 valores. | No regenerar contenido protegido ni extrapolar coste. | Priorizar selección semántica antes de inferencia. |
| E-0.3-013 | P1 | R3.4 T1 RAR + informe 15.33; R3.5 15.53–54 | Marcadores restaurados sin asociación; pérdida literal T2 en U4 con EOS válido. | Preservar significado y relación, además de literalidad. | No modelo reparador ni sustitución automática. |
| E-0.3-014 | P2 | R3.2/R3.3 RAR §6; helpers | Identidad por contenido: archivos ambiguos T1/T3; T2 faltantes. | No imputar por nombre; no falsa reauditoría. | Límites explícitos, recuperar sólo fuente necesaria. |
| E-0.3-015 | P1 | P OCR L127–146, estimators L8–16/78–112, chunker L37–81 | cl100k y 1400 payload; no T2 real. | Límite de entrada/salida total y template efectivos. | GAP-0.3-01, medición nativa previa al plan/dispatch. |
| E-0.3-016 | P1 | P chunker L69–73,174–230; bridge L173–198 | Split previo a máscara; patrón no respeta spans. | No cortar unidad protegida; no rechazo sistemático. | GAP-0.3-02, evaluar protección antes de plan. |
| E-0.3-017 | P1 | P contextual_plan L35–109; plan_context_contract L18–97 | Contexto ligado a AST, UNKNOWN preservado. | Contexto real/jerarquía sin inventar; traducir títulos pertinentes. | Conservar garantía, revisar mecanismos/contexto nativo. |
| E-0.3-018 | P1 | P manifest L41–143; result L73–175 | Cobertura y reconstrucción exactas relativas AST, miembro/segmento. | Integridad de objetivos, no garantía PDF→AST. | Preservar invariantes; no imponer IDs al modelo. |
| E-0.3-019 | P1 | P bridge L206–282; dialect L18–61 | JSON anidado, system/user; T2 texto nativo distinto. | Contrato efectivo y respuesta vinculada por unidad. | GAP-0.3-01, encapsular formato del proveedor. |
| E-0.3-020 | P1 | P prompt_builder L63–131; budget L60–111; measurement L36–49 | Estima esquema JSON, compresión/fallback y reserva clamp. | Medición compatible y límites efectivos, no fallback implícito. | No heredar constantes; estudiar longitud/segmentación real. |
| E-0.3-021 | P1 | P engine L58–151; factory L36–96; admission L147–210 | Ruta fija remota, modelo histórico, API key, cuotas; sin T2 seleccionado. | Offline y selección explícita. | GAP-0.3-01; lifecycle simplificación 0.4. |
| E-0.3-022 | P1 | P bridge L369–405; adapters L109–133; InferenceResult L4–12 | Free witness valida stop, bridge general no consume finish_reason. | Finalización atribuible sin pérdida silenciosa. | Incluir evidencia nativa en contrato a evaluar, no levantar guardas. |
| E-0.3-023 | P1 | P stage L50–119; engine L251–282 | PRESERVE sin llamada; lease y admisión ligada a generación. | Separar protección de inferencia y efectos. | Conservar garantía, transferir runtime a 0.4. |
| E-0.3-024 | P1 | HITO0.2 DC-B/G, DQ-D, P member L29–34 | Composición técnica candidata; actual miembro pierde dimensiones relevantes. | Procedencia por unidad, elegibilidad y contexto sin proveedor acoplado. | No duplicar GAP-0.2-02; contrato entrada común y compatibilidad. |
| E-0.3-025 | P2 | Grafo SHA §2, compare P, censo §9 | Aristas focales y residuos, no prueba de ejecución. | Atribuir consumidores y regresión. | Completar censo antes de FROZEN. |
| E-0.3-026 | P1 | NADR-FPPPR-03 L90–118; Scope | Garantías de idioma/selección/medición/admisión; rama histórica comercial. | Mantener garantías por sujeto, no plan PPPR. | Sucesión formal R5.1; no egress. |

## 11. Identidades de blobs de P consultados (perímetro principal, no exhaustivo)

| Path | Blob |
|---|---|
| apps/ocr_router/__main__.py | 3911bd306f8de3e9e2c8b0cfb5a32cf7a29c0907 |
| core/chunking/contextual_plan.py | 22f1dd250a861974b605d8977861a0508d37de7c |
| core/chunking/semantic_chunking.py | 81cd1285a40df4e89c26284a7c9029bc7231c504 |
| core/chunking/manifest_contract.py | b28c228e9b7462467467370da7ac412417734a37 |
| core/chunking/result_contract.py | aab666cf45ba554c0b374d66478207d059195680 |
| core/validation/estimators.py | 3d6eabc907f8470bc79bd6f587b91ce2bd9df626 |
| core/context/plan_context_contract.py | d38c6158f66bbb23d2a5deb1fa8b5ced1cf0f149 |
| core/normalization/explicit_math.py | 5cf6dfbed128fdc1386781f8a03efa7cea62c10e |
| core/normalization/latex_sanitizer.py | f9cfb9cad6750536e4929b3fb27f7cab6f6ae3c0 |
| apps/llm_workers/prompt_builder.py | 4be0aa4d3a069e927639ac113d9c23f9e8d40dcb |
| apps/llm_workers/sync_bridge.py | bdc5604310105b72f1e3fd0b8c30c424b92d43e6 |
| core/prompting/inference_result.py | 4813fc3874b53455c59264d94a5eee5f279786e2 |
| core/prompting/dialects/openai_compatible.py | 933e0a070692fce6bc05afe9ceb3f1102d711a8d |
| core/prompting/measurement_adapter.py | 0562cd118c30ac716ca442a380efbf98af27422c |
| core/finops/measurement.py | 8dc6ed96ca025d8169f430421dba53ffc72aef74 |
| core/validation/budget.py | d03a93ecdb452972e279706727124672c4408239 |
| apps/llm_workers/adapters.py | 8b5514c6ec339ae8e71ed01a3d541bdf202e8110 |
| apps/llm_workers/g3_admission.py | 7e34fd130cb00a855dfb11ffd08ae68bbb202daf |
| apps/bootstrap/provider_stack_factory.py | 21702c6dc7a0a6425a6bf22967a7d0ca89d19e4a |
| runtime/engine.py | d099d9f2117542dd444c75890d01aae6816b5557 |
| runtime/chunk_staging.py | 9ec57a6940eeeb96c8d514bb018bc902ae0f1a90 |

## 12. Gaps iniciales y decisiones pendientes

| ID | Severidad | Causa / evidencia | Destino |
|---|---|---|---|
| GAP-0.3-01 | P1 | Frontera de inferencia/planificación acoplada a contrato remoto/generalista, sin perfil nativo T2 acreditado; estimación no mide template T2, selección, respuesta y terminación no compatibles por simple cambio de URL. E-002/003/007–009/015/019–022. Brecha respecto a alcance nuevo, no afirmar regresión observada. | R5.1, 0.4/0.6 y validación posterior. |
| GAP-0.3-02 | P1 | Planificación no garantiza atomicidad de unidades protegidas antes de split ni asociación semántica por literalidad; E-012/013/016/018/024. Riesgo de rechazo y transformación, no frecuencia acreditada. | R5.1 y 0.5/0.6; reconciliar GAP-0.2-02 sin duplicar representación. |

| ID | Cuestión | Destino |
|---|---|---|
| DC-0.3-A | Modalidad simple vs instTrans nativo vs formato multiobjetivo: elegir contrato mínimo suficiente, conservar binding por unidad sin recopia generativa de identidad. | R5.1 |
| DC-0.3-B | Presupuesto efectivo por perfil: template+input+reserva+límites, política de segmentación y margen. | 0.3→R5.1, recursos 0.4 |
| DC-0.3-C | Protección científica antes de dividir, selección de objetivos, reconstrucción de asociaciones; no confiar en nombre de span ni marker. | 0.3/0.5→R5.1 |
| DC-0.3-D | Contexto: información suficiente, idioma y terminología, evitar traducir contexto, no fabricar jerarquía; validar coste y adecuación. | 0.3→R5.1 |
| DC-0.3-E | Resultado nativo y estados de terminación/errores, transporte, identidad y entrega durable. | 0.3/0.4→R5.1 |
| DQ-0.3-A | Suficiencia instTrans Q8_0 exacto para matemática, restricciones compuestas y contexto útil. NOT_RUN; no resolver por marketing. | R5.1 y validación posterior autorizada |
| DQ-0.3-B | Reconciliar productores/consumidores legacy y G3, validaciones científicas efectivas, cobertura de tests. | 0.3; residual 0.4/0.6 |
| DQ-0.3-C | Compatibilidad perfiles compuestos de extracción y traducción con linaje por unidad, evidencia no disponible universal y cobertura científica. | DC-0.2-G/DQ-D; 0.4/0.6→R5.1 |

## 13. Hipótesis iniciales

| ID | Hipótesis | Estado |
|---|---|---|
| H-0.3-A | Cambiar endpoint G3 es suficiente para T2. | RECHAZADA E-015/019–022. |
| H-0.3-B | Index-Translate declara contrato especializado de restricciones. | CONFIRMADA en fuentes I/tarjeta, no equivalencia binaria exacta. |
| H-0.3-C | instTrans garantiza fidelidad y cumplimiento 100% en Q8_0. | RECHAZADA como garantía universal; beneficio particular NO VERIFICABLE con evidencia actual, DQ-A. |
| H-0.3-D | cl100k y 1500/100 prueban ajuste a T2. | RECHAZADA E-015/020. |
| H-0.3-E | Conteos SSE y EOS bastan para acreditar semántica. | RECHAZADA E-008/009/013. |
| H-0.3-F | Cobertura literal del AST implica no cortar fórmula. | RECHAZADA E-016/018. |
| H-0.3-G | Garantías de cobertura/binding pueden preservarse sin obligar al modelo a repetir hashes. | CANDIDATA, pendiente de reconciliar consumidores y contratos. |
| H-0.3-H | Perfiles compuestos mejoran traducción y rendimiento global. | NO VERIFICABLE, sin composición ensayada; no adopción automática. |
| H-0.3-I | Contexto actual de breadcrumbs y compresión es suficiente para T2. | ABIERTA; DQ-A/D, contrastar contexto nativo y casos. |
| H-0.3-J | Capas G3 de cuota/cache/circuito son prescindibles en totalidad. | ABIERTA; distinguir garantías y legado, transferir lifecycle 0.4. |

## 14. Trabajo residual inicial (actualizado en §16)

No congelar aún. Completar lectura focal de tarjeta/template/tokenizer/config originales, resolver versión exacta o NO VERIFICABLE con motivo; frontera de API /tokenize y /apply-template, input_tokens, grammar/stop/EOG y tratamiento especial en código exacto; recotejar manifiestos/adjudicaciones R3.3 y restantes disponibles, sin reevaluar resultados por rutina; cerrar censo de productores/consumidores, renderer, prompt dialect/constraints, validation/dispatcher, estimadores, contratos de caché/identidad hasta staging; tests pertinentes y análisis de splitter/contexto/guardas, atribución de caminos legacy; reconciliar normas históricas por sujeto y completar checklist §8. No ejecutar modelos ni tests, no alterar congelados. Las preguntas de validación dinámica pueden transferirse justificadamente, no declarar completo el mandato estático antes de revisar fronteras.

**Checkpoint histórico v0.1.0 (sucedido por §16):** R5.0 IN_PROGRESS, 0.1 y 0.2 FROZEN MERGED, 0.3 IN_PROGRESS v0.1.0, 0.4–0.6 NOT_RUN; R5.1–R5.5 NOT_RUN. PR100 previsto, no abierto. 26 evidencias iniciales, dos gaps P1, hipótesis todavía abiertas. Dictamen parcial favorable a estudiar el contrato nativo T2 y mantener compatibilidad con perfiles compuestos bajo una autoridad. No aprobación científica, no adopción de instTrans, no diseño ni autorización experimental. PRODUCT_DISPATCH BLOCKED, PRODUCT_READINESS NOT_CERTIFIED, SCIENTIFIC_AUTHORITY NOT_ACCREDITED, SCIENTIFIC_APPROVAL ABSENT, PERSONAL_ACCEPTANCE NOT_EVALUATED.

## 15. Segundo incremento — contexto, terminología, protección y validación

Fecha 2026-12-03 ART. Revalidación directa de `pipeline-professionalization`: sigue en P, `1dfd0d5a7525ed0f5cff99e6ef4c6116ef8991ce`; árbol consultado sin truncamiento. Relectura del HITO 0.3 v0.1.0, HITO 0.2 §14–15 y apéndice de consumidores, ENGINEERING_PRINCIPLES vigente. No se reabre ningún HITO FROZEN ni se modifica el repositorio. El presente incremento añade evidencia focal; no agota el censo de módulos de inferencia, validación, healing, identidad ni recuperación.

### 15.1 Contexto real, objetivo de traducción y contrato nativo

P `core/normalization/enrichers/context_enricher.py` L38–103,105–137: contexto construido mediante headings H1–H3 en orden, índices estructurales, título recortado y hash BLAKE2b de 6 bytes. El heading traducible recibe ascendencia previa, no su propio texto; UNKNOWN limpia la pila y los bloques posteriores sin pila obtienen el marcador ROOT. No confundir la validez de un puntero con suficiencia lingüística. El root es marcador explícito, no evidencia de contexto temático. `core/context/context_resolver.py` L28–60 y `dynamic_resolver.py` L22–80 resuelven mappings y fallan ante claves desconocidas; no extraen nuevos antecedentes discursivos. La ruta G3 verifica snapshots ligados a generación, no usa el resolver mutable de la composición histórica. La reconstrucción de jerarquía acreditada y el contexto que el modelo debe utilizar son responsabilidades distintas. No adoptar max_depth4 ni representar un heading desconocido como H1 por conveniencia.

**Inconsistencia observable estáticamente:** `apps/llm_workers/prompt_builder.py` L75–89 conserva breadcrumbs para FULL/BREADCRUMBS pero marca `is_pruned` en todas las modalidades distintas de FULL; `core/validation/budget.py` L20–26 ordena HEADINGS, BREADCRUMBS, NONE. `core/prompting/renderer.py` L14–25 sólo muestra breadcrumbs si no está podado. Por tanto HEADINGS y NONE llevan lista vacía, BREADCRUMBS lleva lista en esquema pero la omite en render, FULL la envía si no vacía. `measurement_adapter.py` L15–26 mide los breadcrumbs del esquema y su JSON canónico; no la representación física exacta que el renderer produce. El hash de esquema no es hash de la petición efectiva. El orden del selector tampoco permite afirmar que BREADCRUMBS sea alcanzable ordinariamente: HEADINGS ya puede aceptar, conmutar o rechazar según cálculo. No se ejecutó la rama ni se atribuyó una frecuencia o defecto científico observado. La admisión posterior añade identidad del request serializado, pero no demuestra suficiencia de contexto. E-0.3-027/028 refuerzan GAP-0.3-01.

P `core/prompting/models.py` L11–52, `constraint_factory.py` L10–29, `intent_mapper.py` L8–12: booleanos de preservación y prohibiciones, TRANSLATE/PARTIAL comparten intención; flags no son controles determinísticos de ejecución. Renderer L19–31 impone JSON content en system, distinto del contrato user-only histórico. No hay en este esquema campos explícitos para glosario acreditado por unidad, co-referencia o rol de contexto fuente frente a objetivo. Eso no exige crear un DTO nuevo ni agregar todos esos campos a priori. Distinguir fuente traducible, literal protegido, evidencia de apoyo (no objetivo), instrucciones/configuración del perfil y resultado atribuible. Evitar que un caption se traduzca nuevamente por cada objeto relacionado o que contexto vecino se publique dos veces. Un término puede necesitar concordancia morfológica y variar por acepción; glosario no equivale a reemplazo textual ciego. No generar un glosario obligatorio ni introducir un segundo LLM sin necesidad demostrada.

**Fuentes externas:** tarjeta base fijada `4e06279e62352dab96bbeb6fa0579bca5e822d75`, https://huggingface.co/IndexTeam/Index-Translate-9B/blob/4e06279e62352dab96bbeb6fa0579bca5e822d75/README.md, líneas de vista web 113–134,140–144; declara restricciones y distingue métricas de calidad/adherencia. I `benchmarks/insttrans/README.md` L66–102,145–146,281: 3000 casos, 61 pares, 2419 con origen chino, 313 origen inglés, 42 anotaciones context_disambiguate, 508 term_cross_sentence, 412 academic_format_preserve; los últimos tres se evalúan como soft. No son resultados EN→ES de nuestro Q8_0, ni contar anotaciones como casos independientes. La descripción resumida de tarjeta pública no basta para reconstruir distribución exacta; la documentación del benchmark versionada aporta el detalle. No medir o extrapolar tasas a Traductor. Fuentes bibliográficas: Post y Junczys-Dowmunt, WMT 2024, https://aclanthology.org/2024.wmt-1.112/ (abstract, DOI 10.18653/v1/2024.wmt-1.112), estudian contexto y evaluación mediante salidas generadas; sus idiomas y sistemas no equivalen a los nuestros. Revisión sobre contexto y terminología, https://www.cambridge.org/core/journals/natural-language-processing/article/survey-of-context-in-neural-machine-translation-and-its-evaluation/875C3E2DEAAB8845A0F05988D5A18B55, §2.4: recursos terminológicos aportan contexto y consistencia; no prescripción de mecanismo. Consulta comunitaria https://www.reddit.com/r/LocalLLaMA/comments/1wxa1wr/bilibili_released_indextranslatea_a_multilingual/ contiene experiencias y propuestas de glosario/solapamiento, no evidencia independiente controlada de T2 científico EN→ES. No introducir RAG, traducción duplicada con overlap ni post-edición automática por analogía. No se encontró acreditación de la composición exacta propuesta.

### 15.2 Recotejo directo del manifiesto y adjudicaciones R3.3

V7 `04_EVIDENCIA_PRIVADA/R3.3/r3_3_adjudicaciones_ciegas_v1.json` SHA256 `87dc24b1688ef4c2ed9a67feccab4ededcc2b6e4ea59e84b1d9d6fe770f3b274`; `r3_3_adjudicaciones_posrevelacion_v1.json` SHA256 `50a84fa4ae6318911520fe9b0f952e891e9d9ff64885e03a60be055e11b504df`. `R3_ANTECEDENTES_RECUPERADOS/r3_3_focal_manifest_v1.json` SHA256 `07141f9d853e86a4a0f42b2a2b2aecf98974a46e74840622dcb13f0eca02dc23`. Concordancia directa del pin frozen/manifest en ambas adjudicaciones y 12/12 objetos de adjudicación literalmente iguales antes/después de revelación (comparación estructural JSON, no identidad de bytes de archivos). 12/12 referencias source_sha256 iguales al input_sha256 de unidad. Corpus R1 ZIP 6.256.418 B SHA256 `2d101e47a12d7386fd4500971c3507e7653a2a425e167586c834013637d97c60` conforme a manifiesto; cuatro fuentes extraídas del ZIP, 4/4 hashes: P 3044 B, G 6328 B, T 7299 B, S 100 B. Verificación de intervalos UTF8 y SHA de seis cortes 6/6 y seis inputs 6/6; 5/6 inputs idénticos a corte, S_REFERENCE contiene la única edición prospectiva registrada (se verifica el reemplazo exacto de bytes de nota degradada por texto de referencia, resto intacto). No es nueva extracción ni reparación autorizada de producción. No se releyeron aquí las respuestas originales T2 ausentes, ni se rehasharon el mapa y la vista ciega ausentes; se conserva el resultado histórico de su cotejo por Staff, no se le atribuye a este Board una auditoría independiente completa. No re-adjudicación, no inferencia, no scripts históricos ejecutados.

| Unidad (T2) | Bytes de fuente | Adjudicación histórica X→ES | PDF→contenido, focal | Consecuencia |
|---|---:|---|---|---|
| P_ABSTRACT | 1913 | MATERIAL_OBSERVED | FAIL_OBSERVED | Tres fórmulas literales preservadas; barra K ya ausente en X; cambio de relación entre pequeñez de cuña y cercanía a rendimientos constantes. Literalidad no acredita significado. |
| G_FOCUS | 551 | NONE_OBSERVED | PASS | Cinco oraciones, excepción ToT I(0), otras I(1), negación y citas. |
| G_CONTEXT | 1183 | NONE_OBSERVED | PASS | Incluye exactamente G_FOCUS, más caption/prosa; tres asociaciones de caption y superíndice 4 conservados según registro. |
| T_PANEL_A | 1330 | NONE_OBSERVED | PASS | Testigo estructurado focal; R3.4 selectivo posterior preserva mismo resultado con menos generación. |
| S_RAW | 100 | NONE_OBSERVED | FAIL_OBSERVED | Nota degradada y orden previo incorrecto; defecto heredado de extracción, no reparación por traductor. |
| S_REFERENCE | 125 | NONE_OBSERVED | PASS | Control de texto transcrito, no acredita reparación ni orden físico global. |

G_FOCUS es subcadena UTF8 exacta de G_CONTEXT; comparación nueva directa de fuentes, no inferencia. Ambas variantes T2 sin defecto observado en alcance focal, T1 focus sin defecto y contexto con error ortográfico menor en prosa adicional. G_CONTEXT traduce también el contexto ampliado, no prueba canal de contexto auxiliar separado ni mejora causada por mayor ventana. No inferir que más contexto sea necesario siempre ni que la modalidad simple sea suficiente universalmente. No reusar G como set prospectivo independiente. S_RAW/S_REFERENCE distinguen defecto de fuente y traducción, especialmente pertinente para perfiles compuestos: si una región llega con conflicto u omisión no acreditada, el traductor no puede elevarla a conformidad mediante prosa plausible. El control manual no autoriza corrección heurística general.

### 15.3 Contrato efectivo T2 recuperado de evidencia histórica y límites nativos

La revisión GGUF fijada `99b61b5438972ce145b1393da1591f9a864b9da8` README (blob/raw), y config/tokenizer_config/chat_template del modelo base en revisión fijada, devolvieron error de acceso web en este incremento. No sustituirlos por main como si fueran la misma versión. Sí se abrió la tarjeta base fijada, y se recuperó de evidencia privada R3.4 el `props_private.json` exacto (10.559 B SHA256 `29ae23f81f2e5f9261b13355b882329346c2ae95e1f1f62147defd8655ee3e4c`). La plantilla de 154 líneas extraída del campo `chat_template` da SHA256 `a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715`, coincide con resumen. L71/82 recortan contenido, L88 crea turno user, L147–154 generan turno assistant y pensamiento vacío cerrado si enable_thinking=false. Props histórico declara build `b12024-ddf48f85c`, slot1, n_ctx4096, vision/video/audio=false, BOS texto coma, EOS endoftext. El prompt privado 200 B confirma instrucción china de destino español, dos LF, fuente y bloque think cerrado; no se ejecuta plantilla ni tokenizer. Los pines físicos de pesos/runtime no se verifican por leer props; vocabulario completo y metadata física GGUF no accesibles, no inferir ID BOS por su spelling. Aunque la tarjeta base declara traducción multimodal mediante projector, el perfil T2 acreditado históricamente es textual; no sustituir OCR o autorizar mmproj por esa capacidad declarada.

L `src/llama-vocab.cpp` L3266–3343,3574–3575: conjunto EOG incluye spellings im_end/endoftext y añade eos/eot/eom si corresponde. Esto explica la distinción de conceptos y es compatible con terminal histórico 248046 frente a EOS metadata 248044. No afirmar que todo EOG sea terminación científica válida; se conserva guard específica del perfil y testigo, no lista universal. L `tools/server/server-context.cpp` L6341–6399: apply-template usa parser conversacional y devuelve prompt; tokenize aplica `add_special=false` y `parse_special=true` por defecto, permite piezas bytes no UTF8. L5325–5361: completion textual normal tokeniza con true,true; `server-common.cpp` L991–1024 permite array de IDs sin añadir BOS si comienza con ID. L7121–7173 `handle_count_tokens` usa mismo parser conversacional y tokenize_mixed true,true para texto; alternativa potencial de medir chat real con menos intermediación; sólo devuelve número, no identidad de IDs, no garantiza igualdad entre llamadas si cambia configuración. L4060–4093 límite de entrada ordinaria >= n_ctx, L2187–2203 límite de generación; no prescribir igualdad input+reserve como condición universal ni ampliar ventana por defecto. Uso de IDs históricos conserva control; no decidir aún modalidad de transporte definitiva.

L `tools/server/server-common.cpp` L1372–1405 normaliza stop y response_format, rechaza combinación explícita de grammar/json_schema en chat; `tools/server/server-schema.cpp` L270–301 convierte esquema a gramática para muestreo. `grammars/README.md` L125,141–151,203–217 documenta subconjunto de JSON Schema, coste y que schema de salida no se inserta en prompt (distinto tool calling). Una gramática puede limitar estructura sintáctica, no garantizar semántica, conservación de asociaciones, ni impedir terminación por límite. Requerir JSON G3 sólo porque runtime dispone de grammar sería acoplamiento no justificado. No ejecutar gramáticas, ni atribuir beneficio de rendimiento o traducción. `parse_special=true` más renderizado de strings sin escape general introduce cuestión de separación datos/control si la fuente contiene spellings especiales; no se ha ensayado conflicto; no modificar texto científico para evitarlo silenciosamente. Resolver admisión y representación de contenido literal y tokens de control por perfil, preservar fuente y registrar transformación. No ejecutar entradas adversariales.

### 15.4 Validación efectiva: qué controla cada ruta

El grafo y código distinguen la ruta actual `runtime/engine.py → runtime/chunk_staging.py → SyncProviderBridge` del `AsyncDispatcher` histórico. P `apps/bootstrap/pipeline_factory.py` L81–117 construye validation/healing y AsyncDispatcher en build_pipeline; `apps/benchmark/runners/{gemini_runner,groq_runner}.py` L99–110/L101–112 y dispatch L129/L134 usan esa misma familia de validaciones. P `core/pipeline/orchestrator.py` L247 invoca su dispatcher. En cambio G3 pasa por contrato de manifiesto, bridge y staging (E-018/019/022/023), `infra/db/staged_publication.py` L124–144/218–222 materializa resultados; no se identificó invocación a ValidationPipeline en esa cadena focal. No afirmar ausencia global de controles G5, tests o llamadas dinámicas; se delimita la frontera de aceptación lingüística G3. `apps/llm_workers/__main__.py` posee ruta worker histórica (claim_next_pending_task L237, processor.execute L367, normalización/materialización posterior), no confundirla con dispatcher ni G3. `apps/cli/legacy_translate_async.py` es compatibilidad aislada; revisión de alcance de launchers/consumidores residual. No activar esas rutas para compensar validación.

| Control existente | Garantía realmente implementada | Límite |
|---|---|---|
| `SemanticValidator` L18–68 | Multiconjunto de números faltantes, conjunto de unidades faltantes; WARNING | No rechaza por sí mismo; no compara números extra ni relaciones cantidad↔entidad; signos/formato/terminología y contexto no certificados. |
| `PreservationValidator` L27–134 | Subconjuntos DOI/URL/ORCID/ISBN; conjuntos de refs/labels/deps a nivel documento, HARD_FAIL | No multiplicidad ni pertenencia de cada ancla; normalización de mayúsculas y puntuación específica, no preservación byte a byte universal. |
| `PerimeterValidator` L19–54 | Detecta fences y patrones de metatexto; HARD_FAIL | Puede confundir contenido legítimo en fuente; no es detector general de alucinación. |
| `VolumetricValidator` L9–40 | Ratio por caracteres 0.5–2.0 si longitud fuente>=20; WARNING | No prueba cobertura; tampoco adaptación universal EN→ES. |
| `StructuralValidationBridge` L40–53 / `StructuralValidator` L13–60,98–140 | Sintaxis local y paridad de delimitadores, whitelist HTML | No acreditación matemática ni evaluación semántica; formato del proveedor condiciona aplicabilidad. |
| `AsyncDispatcher` L65–135 | Evalúa validadores y healing para HARD_FAIL, retorna sin hard fails | Warning no equivale a bloqueo; revalidar sintaxis no repara ciencia. |
| `SyncProviderBridge` L373–405 | Identidad miembros, multiplicidad de marcadores exactos, restauración literal | No atribución automática de las validaciones anteriores; no asociación semántica intramiembro. |

Contraejemplo analítico (no ejecutado): fuente “A increases by 2; B decreases by 5”, una traducción que intercambia 2 y 5 conserva multiconjunto numérico y cantidad de unidades. El algoritmo de `SemanticValidator` no reportaría números faltantes por esa sola permutación. Del mismo modo dos máscaras restauradas en posiciones equivocadas del mismo miembro pueden pasar control de conjunto/contaje del bridge. No diseñar validador semántico universal mediante regex, ni promover un segundo modelo reparador. Conservar controles determinísticos donde su alcance sea demostrable; la ausencia de defectos mayores requiere evidencia prospectiva contra la fuente y adjudicación científica, no un score promedio. `core/healing/pipeline.py` L116,161–194,322–335 revalida; transformaciones y pertinencia de estrategias aún pendientes de cotejo, no aprobar su aplicación a nuevos proveedores.

### 15.5 Implicaciones específicas para perfiles compuestos por capacidades

Composición de extractores ya investigada en 0.2 DC-G/DQ-D. Esta frontera recibe una autoridad admitida; no acoplar política lingüística a nombre de proveedor ni convertir señal de confianza en prueba de exactitud. Ejemplos conceptuales: (a) párrafo de prosa E3 con expresión regional E1 admitida: no dividir sólo por productor; protección debe respetar expresión completa y contexto sintáctico, con vínculo a cada origen; (b) caption ligado a tres gráficos: un objetivo, tres relaciones físicas preservadas, contexto no objetivo; (c) nota trans-página con duda de continuidad: resolver admisión antes de inferencia, no concatenar por inferencia de proximidad; (d) expresión reconocida en dos spans: decidir unidad protegida usando evidencia suficiente, no imponer que span=átomo, ni que todo LaTeX (incluida prosa incrustada) deba traducirse; (e) resultado alternativo de reconocedor en conflicto: no traducir ambos y elegir por fluidez. No universalizar reconocimiento por región ni ejecutar segunda extracción rutinaria. La salida a reconstrucción necesita la misma identidad de objetivo y relaciones, aunque el modelo realice reordenación legítima en español. El sidecar de R3.4 es evidencia de una selección específica, no un formato obligatorio.

Evaluar DC-A/C/D con tres modalidades candidatas, no tres rutas productivas: traducción simple de unidad suficiente; restricciones nativas/glosario acotado y acreditado cuando se requiera; retorno multiobjetivo sólo si la correspondencia de resultados y presupuesto se acreditan. No cortar prosa en palabras por ahorrar tokens, no imponer todos los breadcrumbs, no traducir contexto dos veces ni descontextualizar la matemática. Fuente inmutable, contexto auxiliar, contenido no traducible, objetivo lingüístico y resultado asociado son distinciones funcionales, no DTOs aprobados. Q8_0 instTrans/gramática/contexto auxiliar separado siguen NOT_RUN. Los resultados R3.3 permiten rechazar la afirmación universal «más contexto mejora», no elegir granularidad definitiva. La suficiencia de breadcrumbs actuales para T2 es NO VERIFICABLE con evidencia actual (H-I), y la incoherencia de modos sí está demostrada estáticamente. Transferir beneficio lingüístico a DQ-A y R5.1/validación posterior. H-G e H-J siguen pendientes del cierre de consumidores y autoridad.

### 15.6 Censo focal ampliado y testigos

Grafo local mismo SHA §2, seis miembros regulares leídos, libarchive sin instalación; sizes verificados, CRC32 calculados: dynamic 67025055, edges b09d3499, inventory 30082b5b, resolved 0a9da3c, summary 5634d1d5, unresolved 3fbfb47d. 7595 aristas resueltas. Recuento exacto callee=símbolo o prefijo símbolo+'.' (incluye miembros e internos). No contar invocaciones runtime. Se cotejaron focos del código en §15.1/15.4, no todos los módulos del subgrafo ni todos los tests.

| Símbolo | Aristas | Archivos | No-test observados en índice |
|---|---:|---:|---|
| core.prompting.renderer.PromptRenderer | 4 | 3 | adapters 1, g3_admission 1 |
| core.validation.factory.build_validation_pipeline | 3 | 3 | benchmark gemini/groq 1+1, pipeline_factory 1 |
| core.validation.pipeline.ValidationPipeline | 53 | 11 | factory 8, pipeline 2, waste_t1_wrapper 1 |
| core.validation.semantic.SemanticValidator | 13 | 5 | factory 1, semantic 2 |
| core.validation.preservation.PreservationValidator | 25 | 6 | factory 2, preservation 12 |
| core.validation.perimeter.PerimeterValidator | 14 | 5 | factory 1 |
| core.validation.volumetric.VolumetricValidator | 3 | 3 | factory 1 |
| apps.llm_workers.dispatcher.AsyncDispatcher | 11 | 10 | benchmark gemini/groq 1+1, pipeline_factory 1, dispatcher 2 |
| core.context.dynamic_resolver.DynamicContextResolver | 12 | 4 | benchmark gemini/groq 1+1, pipeline_factory 1 |
| core.context.context_resolver.InMemoryContextResolver | 1 | 1 | ninguno indexado no-test |
| core.normalization.enrichers.context_enricher.HierarchicalContextEnricher | 7 | 6 | contextual_plan 1, plan_context_contract 1, enricher 1, orchestrator 2 |
| core.prompting.constraint_factory.ConstraintFactory | 2 | 2 | prompt_builder 1 |

Testigos leídos focalmente, sin ejecución: `tests/unit/test_prompt_builder.py` L44–92 (estructura/hash, no acredita render T2); `test_semantic_validator.py` L5/18/29/42 (cardinalidad numérica/unidades); `test_preservation_validator.py` L5/15/25; `test_semantic_chunker.py` L37/69/78 (zero loss, pureza, frontera contexto); `test_dispatcher_validation.py` L104/124/144 (hard fail, cache/documento). `tests/integration/test_w08_ocr_g3_context_wiring.py` L126–150 acredita como testigo previsto llegada de breadcrumb al builder fake, no prompt efectivo de Index; L153–199 fallos/rehidratación; L241–321 headings/UNKNOWN. `tests/integration/test_b024_g3_g5_math_roundtrip.py` L18–32 (máscara/restauración/render, error delimitador), no calidad lingüística. No se afirma que no existan otros tests de compresión o renderer. CI previo no equivale a ejecutar estos testigos ahora. Censo de identidad/caché/admission/dispatch dinámico y módulos residuales queda por completar.

### 15.7 Registro incremental (IDs previos intactos)

| ID | Sev. | Fuente | Observed | Required | Decision candidata |
|---|---|---|---|---|---|
| E-0.3-027 | P1 | P context_enricher L38–137; resolver L28–60; dynamic L22–80 | Contexto jerárquico, root y UNKNOWN delimitados, no contexto discursivo general. | Contexto acreditado y suficiente según unidad. | DC-D; distinguir jerarquía y objetivo; no inventar contexto. |
| E-0.3-028 | P1 | P prompt_builder L75–89; budget L20–26; renderer L14–25; measurement_adapter L15–26 | BREADCRUMBS podado en render pese a lista presente; HEADINGS vacío. | Correspondencia contexto medido y enviado. | GAP-01; reconciliar compresión, sin reparar aislado. |
| E-0.3-029 | P1 | I benchmark L66–102,145–146; P models L11–52 | Restricciones nativas y distribución asimétrica, flags G3 no garantías. | Terminología y formato demostrados por perfil. | DC-A/D; no glosario/infraestructura especulativa. |
| E-0.3-030 | P2 | V7 R3.3 §15.2, corpus y pins | 4/4 fuentes, 6/6 cortes e inputs, 12/12 registros/pins y adjudicaciones preservadas. | Evidencia atribuible, no repetir campaña. | Mantener limitaciones de respuestas/mapa ausentes. |
| E-0.3-031 | P1 | V7 G_FOCUS/G_CONTEXT y S_RAW/REFERENCE §15.2 | Contraste de extensión sin ventaja material demostrada, defecto S heredado. | Contexto útil, separación objetivo/fuente, no reparar OCR. | DC-D/C; H-I no verificable; DQ-C. |
| E-0.3-032 | P1 | V7 P_ABSTRACT adjudicación T2 §15.2 | Fórmulas conservadas, defecto científico de relación y pérdida upstream diferenciados. | Preservación literal más significado. | GAP-02; no confundir protecciones y fidelidad. |
| E-0.3-033 | P1 | R3.4 props SHA/template §15.3 | Plantilla histórica exacta, trim, thinking off, text-only y ctx4096. | Perfil efectivo y transformación explícita. | DC-A/B/E; no trasladar multimedia ni defaults. |
| E-0.3-034 | P1 | L llama-vocab L3266–3343,3574–3575 | EOG conjunto distinto de EOS metadata. | Terminación atribuible y completa. | DC-E; guard por perfil, no EOS universal. |
| E-0.3-035 | P1 | L server-context L5325–5361,6341–6399,7121–7173,4060–4093 | Conteo chat efectivo y tokenizer flags distintos, límite entrada y output. | Presupuesto efectivo y datos/control separados. | DC-B/E; comparar APIs sin aprobar una. |
| E-0.3-036 | P2 | L server-common L1372–1405; server-schema L270–301; grammars README L125/141–151/203–217 | Grammar/JSON soportado parcialmente; sólo restricciones sintácticas. | No confundir sintaxis y fidelidad. | DC-A/E; no imponer grammar ni JSON. |
| E-0.3-037 | P1 | P validation factory/dispatcher L65–135; staging/publication §15.4 | Validación/healing de dispatcher no acreditada como etapa de G3. | Garantías asignadas a consumidores efectivos. | GAP-01; reconciliar ruta, no reactivar legacy. |
| E-0.3-038 | P1 | P semantic L18–68, preservation L27–134, bridge L373–405 | Controles asimétricos de cantidades/refs y marcadores no acreditan asociaciones; WARNING no gate. | Cobertura, cantidades, relaciones y fidelidad. | GAP-02; controles acotados y evidencia científica. |
| E-0.3-039 | P1 | HITO0.2 DC-G/DQ-D; §15.2/15.5 | Procedencia compuesta no equivale a frontera lingüística; contexto no objetivo. | Una autoridad, unidad coherente, trazabilidad. | DC-C/D, DQ-C; sin aprobación de mezcla. |
| E-0.3-040 | P2 | Grafo §15.6, testigos citados | 12 símbolos focales indexados y tests de invariantes, sin ejecución. | No atribuir cobertura dinámica ni regresión por analogía. | DQ-B sigue abierta; inventario final pendiente. |

**Actualización de candidatos y gaps:** conservar GAP-0.3-01/02 P1, sin reasignación. GAP-01 suma E-027/028/029/033–037; GAP-02 suma E-031/032/038/039. DC-D distingue ahora contexto jerárquico, discursivo, terminológico y objetivos, sin imponer estructura. DC-C mantiene protección y asociación antes de split; no equiparar origen de span a unidad de inferencia. DC-E añade EOG efectivo, límite y gramática como opciones; DQ-A conserva suficiencia instTrans NO VERIFICABLE. DQ-B parcialmente contrastada en validación/contexto, permanece abierta en consumidores/identidad/normas. DQ-C conserva elegibilidad y compatibilidad de composición sin ensayo. No nuevo GAP ni HITO.

### 15.8 Fuentes adicionales exactas

P = 1dfd0d5a7525ed0f5cff99e6ef4c6116ef8991ce; base URL §4.1. Los paths y rangos están en §15.1–15.6. Blobs consultados en este incremento:

| Path | Blob |
|---|---|
| core/normalization/enrichers/context_enricher.py | d96bf539b49dc444d113b2e942b83ddd09f0afef |
| core/context/context_resolver.py | 38a630da1dabdffb315b84bce22a9c742f8d7b84 |
| core/context/dynamic_resolver.py | e1aaabe7886cfea4faced20ca29a39e8c8383784 |
| core/prompting/renderer.py | ee8a18090658b439f6a81cbacaddec43b9695301 |
| core/prompting/constraint_factory.py | a85b2c230f9bda15f6627d1d8200fd7ddba2db44 |
| core/prompting/models.py | 9968e5af851e13ddd5e49380b250d604dafc809b |
| core/prompting/intent_mapper.py | f76a581f03acbd100e45161294105182a7a2dc2b |
| apps/llm_workers/dispatcher.py | 40625989ac70c1da288a8573bff1d1879a7b846d |
| apps/llm_workers/__main__.py | ea0bdcd4ed334499c21d8e6e020697fdac06342c |
| core/validation/factory.py | 92e9120ec92b19ad39dacd46fb6d21b602a69d32 |
| core/validation/pipeline.py | e0be0c10a279f2e6ad1318362e0a89fc3fc9bfb7 |
| core/validation/semantic.py | 299cca88bcdef63be98897a477916c2e9b5ab0f8 |
| core/validation/preservation.py | a2132796b8dac3086ef0e5695c3ded1aae8c0381 |
| core/validation/volumetric.py | d8bac7d11d48c496e298593c576995a74ab74032 |
| core/validation/perimeter.py | 3f665a9b7e08cb998f9feb530823b1b3ed1b928d |
| core/validation/adapters/structural_bridge.py | 132fb76bedb97f60b38bac4786702949f93d9a5f |
| core/validation/structural_validator.py | 0667b4eec664717536ba390041a1e07d54b10f73 |
| apps/bootstrap/pipeline_factory.py | 806e73896663b5b3656e0241ae3fbb1b3bd811cf |
| apps/cli/legacy_translate_async.py | 7a5af887b39cb69b954723aea4060d3133373f29 |
| apps/benchmark/runners/gemini_runner.py | 89aed33694b1436b1b88b9660bd7309d06c0b9b4 |
| apps/benchmark/runners/groq_runner.py | c89ec3ef824c0b26e729fda7ff3d6bdd4f1cc6f8 |
| core/pipeline/orchestrator.py | 5af4c5c450e9a013f2874d3acc44fd6e4e316530 |
| tools/evaluation/waste_t1_wrapper.py | c173190887ba8323f054391c18d5b2d3b67fb97b |
| core/healing/pipeline.py | 3a82bd7df140b40b6914c6fe269a36d60f070450 |
| infra/db/staged_publication.py | 989365a1f23e9723dbe7a682f265a6027ab1382c |
| tests/unit/test_prompt_builder.py | 149052507a681b2bc59b8d7223eef45648063c5a |
| tests/unit/test_dispatcher_validation.py | e7b2e754719c51054ac946ec16a043576165320a |
| tests/unit/test_semantic_validator.py | 63c333a0d02894b22f16a5c8e2fdd407594a0238 |
| tests/unit/test_preservation_validator.py | 47b603d0f5d7de2535b2222acb4cc8098b46d91b |
| tests/unit/test_semantic_chunker.py | c240df0c0c61f7a26bed7fad13be49793afc371c |
| tests/integration/test_w08_ocr_g3_context_wiring.py | 097666ad2562a57158405f3f81df57e3a9c7eb2e |
| tests/integration/test_b024_g3_g5_math_roundtrip.py | 0d4285dbae7667bc36e11e31148c717294a02b60 |

L adicional: `src/llama-vocab.cpp` blob `229a051e06766f0899169334cd588338e05c75c1`; `tools/server/server-schema.cpp` `0a14a9620961ff627348952112b4a9a6a0513c43`; `grammars/README.md` `f005fc2522b84265172098e465c6dde1e4c328b1`. L server-context/common y I benchmark ya fijados §4.2. Todos los enlaces upstream usan los commits I/L de §4.2; fuentes web adicionales en §15.1. No lectura completa de redes neuronales, no descarga de pesos ni explotación de endpoints.

## 16. Estado al término del segundo incremento

IN_PROGRESS v0.2.0. 40 evidencias acumuladas, dos gaps P1, cinco DC y tres DQ (identidades conservadas). H-I: suficiencia lingüística de breadcrumbs para T2 NO VERIFICABLE; contradicción lógica de render confirmada, residual prospectivo DQ-A/DC-D. H-G y H-J pendientes, no checklist FROZEN cumplido. H-C y H-H mantienen límites, sin elevar candidato a obligación. Próximo trabajo: inventario residual de módulos propios de prompting/context/validation/healing y consumidores de identidad/caché/admission/dispatcher, tests de contratos efectivos y guardas; revisar alcance PPPR histórico y normas F17BIS/F18 por sujeto y efectuar reconciliación final. Las dependencias de persistencia y recursos se transferirán a 0.4 con destinos explícitos; compatibilidad y validación científica global a 0.6/R5.1. No repetir comparaciones R3.3, R3.4 ni estudios de composición 0.2 ya registrados. No necesidad de agotar redes neuronales o descargar fuentes no accesibles para resolver el mandato estático; delimitar no verificable con motivo. Mantener FROZEN 0.1/0.2, R5.0 IN_PROGRESS, 0.4–0.6 y R5.1–R5.5 NOT_RUN, PR100 no abierto. No modificación GitHub, ejecución de modelos, tests, instalaciones ni adopción. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED.

## 17. Tercer incremento — identidad, reutilización, autoridad, consumidores y cierre

**Fecha:** 2026-12-03 ART. **Baseline P:** `1dfd0d5a7525ed0f5cff99e6ef4c6116ef8991ce`, reconfirmada mediante consulta de `pipeline-professionalization`. Este incremento sucede al checkpoint §16; las formulaciones de pendiente de §§13–16 son históricas, no instrucciones activas. Se preservan literalmente los 40 registros E anteriores. El alcance es forense estático y documental, no certificación de comportamiento sobre el host. Ninguna modificación en GitHub.

### 17.1. Identidades: separar la petición, su resultado y su autoridad

`core/prompting/inference_identity.py` L27–85 construye una identidad candidata de reutilización con documento, AST, manifiesto, chunk, snapshot contextual, prompt, proveedor, modelo, versión, idioma de destino y configuración efectiva. El propio contrato (L1–5) niega que la igualdad de esta clave autorice un replay. `PPPRGenerationIdentityV1` L88–120 añade origen y versión de contrato, exige EN→ES y mantiene fuera la identidad de intento. El digest de configuración es responsabilidad del llamador: su presencia no demuestra que haya capturado las opciones efectivas.

`apps/llm_workers/prompt_builder.py` L20–32,108–129 y `core/prompting/canonicalizer.py` L6–15 muestran que el hash lógico de prompt es del esquema serializado: no equivale a la petición física ni a la identidad completa del modelo. `hasher.py` L3–12 es utilidad SHA; no confundirla con un oráculo. El camino G3 amplía la identidad en `sync_bridge.py` L287–363: verifica admisión, combina la configuración raíz con hash de request admitido, proveedor efectivo y compresión, construye la identidad y escribe evidencia de admisión antes del efecto. `runtime/engine.py` L58–72 fija configuración histórica; L128–146 excluye caché y sólo proporciona admisión a la modalidad sintética. No hay acreditación de T2 por esa configuración. Para T2 se deben distinguir identidad de artefactos efectivos (peso, tokenizer/template, runtime/configuración pertinente), objetivos de traducción, representación realmente enviada, versión de contrato, resultado y autoridad operacional. No exigir que cada dato operacional forme parte del hash semántico. No diseñar aquí un nuevo esquema ni forzar un hash universal.

`core/context/snapshot_contract.py` L54–87,90–167: contexto ROOT explícito, rechazo de GLOBAL_ROOT ausente, forma tipada, hash, rechazo de claves duplicadas. `infra/db/context_snapshot_repo.py` L40–80,82–104 enlaza manifiesto, conjunto de snapshots y fuente; excluye la adopción de planes legacy sin snapshot. El registro mutable de contexto anterior (`core/context/context_registry.py` L29–60) hace copias defensivas; `runtime_provider.py` L27–39 lo expone; no aporta por sí mismo la misma autoridad durable. Identidad contextual no equivale a utilidad lingüística (E-028). No reutilizar estos nombres/clases por obligación de arquitectura.

### 17.2. Tres significados de caché que no deben confundirse

| Mecanismo | Observado | Disposición candidata |
|---|---|---|
| Caché histórica de traducciones | `cache_provider.py` L34–58,66–87,89–123: PK `prompt_hash`, lectura sólo por hash, escribe resultado antes de validación posterior, hit cambia `chunk_id` externo y fabrica `finish_reason=cache_hit`; cuerpo de respuesta permanece. | No reactivar en G3 ni adaptar sin verificar identidad y aceptación. Dos esquemas iguales con modelo/versión/opciones diferentes pueden producir la misma clave. Contraejemplo estático, no incidente ejecutado. |
| Replay económico del worker histórico | `apps/llm_workers/__main__.py` L322–335,367–399; `infra/db/event_repo.py` L17–29: consulta por hash de contenido, prompt_v, model_v; no acredita contexto efectivo, perfil, resultado completo ni autoridad de la nueva operación. | No utilizar como ruta de reanudación de T2. No inferir que G3 usa ese replay. |
| Reanudación de resultados durables de G3 | `chunk_staging.py` L64–113,119–148 y `control_repo.py` L103–188,347–458,475–534: admisión, recepción, generación, fencing, lectura vinculada; no equivale a reutilizar traducción entre objetivos. | Conservar capacidad de recuperación atribuible y publicar una sola vez; diseño/atomicidad/recovery en 0.4. |
| Caché nativa del runtime (KV/prompt) | llama.cpp b12024, `tools/server/README.md`, opciones `--cache-ram`, `--cache-idle-slots`, `cache_prompt`, campos de tokens cacheados y `generation_settings`. El prefijo reutilizado evita parte del prefill; no significa devolver una traducción persistida. La documentación advierte que tamaños de batch distintos pueden afectar determinismo. El límite RAM de caché no es una medición de consumo. | Candidato operacional por perfil, con recursos y equivalencia acreditados; no activa caché ni modifica la configuración histórica R2/R3. Transferir a 0.4/R5.1. |

La caché anterior y el replay histórico son dos mecanismos de reutilización de resultados distintos; la reanudación durable y la KV nativa tienen otra finalidad. W08-3 excluye explícitamente la primera de la ruta G3 (`engine.py` L128–139; test de barrera §17.8). Tampoco una identidad criptográfica fuerte es autorización de reuso o acreditación científica. Si dos objetivos fueran lingüísticamente equivalentes, el eventual reuso exige identidad de solicitud, condiciones de aceptación, contenido de apoyo y resultado, conservando por separado las procedencias y asociaciones de cada destino. No se prescribe caché transversal; no hay evidencia que justifique añadirla en R5.0. En caso de perfiles compuestos, no colapsar dos procedencias porque coincida el texto ni invalidar arbitrariamente identidad científica por un cambio puramente operacional.

### 17.3. Admisión y último punto de autoridad antes de inferir

`g3_admission.py` L24–43 comparte construcción de request con el adaptador; L147–244 verifica selección, medición de request serializado, límites independientes y autorizaciones remotas (incluida tarifa y cuota del testigo free). Las comprobaciones de límites y del contrato efectivo son transferibles como garantías, no como supuestos de Groq. No fabricar una cuenta gratuita ni precio cero para admitir un modelo local.

`provider_stack_factory.py` L36–96 dispone CircuitBreaker → caché opcional → RateLimitedProvider → proveedor. El override explícito no elimina cuotas ni breaker. La rama free L98–151 no es root productivo. `rate_limiter.py` L84–205 implementa buckets de RPM/TPM; L229–277 espera y utiliza la reserva autorizada cuando existe el permit, después revalida autoridad justo antes de llamar al proveedor. `circuit_breaker_provider.py` L20–37 y `core/resilience/circuit_breaker.py` L18–19,42–112 implementan apertura/sonda/recuperación. La protección de capacidad del host no es una cuota comercial; tampoco abrir circuito acredita ausencia de efecto o permite replay automático. Si se retira el rate limiter del perfil local, no se puede perder accidentalmente la última revalidación de autoridad que está alojada allí. Eliminar complejidad sólo después de sustituir o demostrar innecesaria su garantía.

`core/execution/effect_guard.py` L13–20,24–90 separa callbacks de admisión/autoridad y permit de testigo free de un solo uso; caducidad y autoridad se comprueban tras espera y antes de entrar al efecto. `groq_free_transport.py` L34–78 contrasta identidad en HTTP y observa respuesta. `adapters.py` L40–77 comparte request; L78–133 aplica comprobaciones adicionales de modelo, ID, uso y stop según la modalidad free/atribuida, no como certificación general. `runtime/chunk_staging.py` L59–60 evita I/O para PRESERVE, L64–113 distingue lease y resultado attested, usa conexión fresca para guard y callback de registro. La rama no attested no confiere identidad de generación ni autoridad de reuso. L119–148 entrega al staging con identidad; `control_repo.py` L347–458 y L475–534 comprueba recepción vinculada y vuelve a analizar respuesta; `staged_publication.py` L124–144,218–222 consume los resultados vinculados. Esta es la frontera del HITO, no una auditoría exhaustiva de BD, scheduler, leases o materialización.

Para llama.cpp local: previo a comenzar una generación deben acreditarse perfil seleccionado, representación/tokenización efectiva, ventana y reserva aplicables, admisión del contenido y autoridad del trabajo. Respuesta recibida, finalización nativa válida, aceptación de contenido y confirmación durable son eventos diferentes. Un timeout o pérdida de transporte después de iniciar inferencia no prueba que no se generó ni que se canceló el trabajo. Eliminar finanzas remotas del perfil objetivo no elimina incertidumbre ni costes físicos. No imponer los actuales límites comerciales ni una política de cancelación/reintento todavía; 0.4 debe resolverlos junto al lifecycle del servidor, proceso, RAM/VRAM/disco, slots y coexistencia de extractores especializados.

### 17.4. Validadores, healing y caminos alternativos

Hay tres fronteras que no conviene confundir: validación de evidencia/representación de entrada; validación de la petición y de su resultado lingüístico; validación de publicación final. El factory histórico `apps/bootstrap/pipeline_factory.py` L65–77,81–144 conecta pre-LLM y healing con la validación de su ruta async; `core/pipeline/orchestrator.py` L166–187,242–251 ejecuta esa validación, resuelve contexto y despacha. `core/validation/ast/factory.py` L8–25 asigna HARD_FAIL al balance de llaves DISPLAY_EQUATION y SOFT_FAIL al validador passthrough. `validators/structural.py` L28–61 cuenta llaves, `validators/strategy.py` L23–37 comprueba existencia de bbox; ninguno acredita significado, asociación, cobertura ni geometría correcta. `extractors.py` L17–24 extrae familias de payload tipadas o devuelve vacío; no extenderlo a toda evidencia nativa. Los módulos `latex_validator.py`, `math_validator.py`, `error_taxonomy.py` están vacíos en P: sus nombres no aportan garantías.

`core/healing/pipeline.py` L48–155,161–235,268–378 hace revalidación de hard failures y rollback. Las estrategias concretas: `markdown_leakage.py` L17–55 elimina envoltura y recorta; `meta_text_leakage.py` L17–65 elimina prefijos de metatexto; `structural.py` L28–84,99–168 agrega cierres de llaves o delimitadores matemáticos. `config.py` L9–13 declara límites de reparación; no se acredita por su mera declaración que toda transformación respete un límite científico. El resultado podría dejar de tener un error sintáctico y mantener un defecto científico o introducirlo. Un prefijo como «Lo siento» puede ser contenido legítimo; eliminarlo sin contraste es un contraejemplo conceptual, no fallo ejecutado. No adoptar healing de forma rutinaria como garantía de calidad ni aplicar transformaciones silenciosas. La revalidación y el rollback son garantías condicionadas a una transformación que tenga justificación, no obligación de conservar reparaciones heurísticas.

El segundo chunker `core/chunking/chunker.py` L39–77 (`PolicyDrivenStreamingChunker`) y sus `policies.py` L15–25,28–46 tienen atomicidad por tipo y frontera por defecto ALLOW; no confundir con el `TokenBudgetChunker` G3 de §7. No acreditar que ambos respetan unidades científicas por tener la palabra atomicity. El adaptador async histórico `apps/cli/legacy_translate_async.py` L39–48 usa `build_semantic_chunks_as_units`, no acredita que el segundo chunker esté en producción. `apps/cli/main.py` L36–38 rechaza la antigua entrada async; no restaurarla. El worker `apps/llm_workers/__main__.py` L497–513 construye la pila con caché por defecto y bridge sin generación verificada; su `execute(node)` L367 no es `execute_chunk` G3. Los runners de benchmark gemini/groq L89–129/134 usan cache deshabilitada y su propio contexto/validación; el benchmark sync bridge L133–178,197–360 utiliza mocks. La herramienta `waste_t1_wrapper.py` L88–128,175–188 prueba cuotas/healing con fixtures, no T2. `apps/lab/pppr_offline_scope.py` L38–74,99–129,139–163 delimita Linux aislado y loopback sintético. No elevar testigo técnico a soporte de Windows ni a traducción real. `routing.py` L31–57 contiene GROQ_HEAVY/LIGHT/BYPASS, consumidores indexados sólo de prueba para el router; no adoptar como catálogo local. `cost_observation.py`, `effect_observation.py` y `tools/pppr_effect_report.py` L35–166,189 distinguen observación de efecto, coste y correlación de admisión/recepción; no sustituyen telemetría de recursos ni conformidad científica.

### 17.5. Implicaciones para perfiles de extracción por capacidades

La deliberación de composición E3/E1 de HITO 0.2 no se reabre: se conserva como posibilidad condicionada. La frontera lingüística no se define por el nombre del proveedor. No se acepta un ensemble rutinario, dos autoridades documentales ni fallback oculto. El contrato de entrada debe poder expresar una unidad admitida que reúna evidencias pertinentes de productores diferentes, con roles, procedencia, correspondencia al original y límites explícitos. Esto es requisito de capacidad, no un DTO ni un esquema aprobado.

| Situación | Implicación en planificación/inferencia | Límite de esta evidencia |
|---|---|---|
| Prosa de E3 y expresión de E1 en una oración | Mantener unidad coherente, proteger expresión completa, conservar referencias a los dos productores y su relación. | Ejemplo conceptual, ninguna composición integrada probada. |
| Reconocimiento alternativo de una región | El resultado que entra a traducción debe haber resuelto admisión bajo una sola autoridad; conservar originales y discrepancias. | El traductor no elige OCR ni inventa lo que falta. Elegibilidad y reconciliación upstream. |
| Caption colectivo | Traducir objetivo una vez y preservar todas las asociaciones; no dividir ni duplicar por figura/proveedor. | Cobertura de asociación y publicación quedan a 0.5/0.6. |
| Cambio de perfil de extracción o traducción | La petición efectiva y su resultado se vinculan a la evidencia/objetivo admitido y al perfil de inferencia; cambio relevante invalida equivalencia no demostrada. | No prescribir que todo metadato físico sea parte de la identidad semántica. |
| Documento con región no admitida o capacidad ausente | No completar silenciosamente ni inferir del contexto que el dato existe; informar limitación explícita. | No confundir fail-closed con utilidad. Si la estrategia exige rechazo sistemático o adaptación desproporcionada, revisar adopción en R5.1. |

El criterio de selección debe estar en las capacidades y restricciones del perfil acreditado, no en combinaciones cartesianas de adaptadores. El mismo mecanismo de planificación puede operar con perfil integrado o compuesto; su suficiencia real requiere acreditación. No se prescribe tamaño de chunk, número de reconocedores, paralelo, residencia simultánea ni una interfaz específica. Los perfiles pueden tener requisitos distintos y la composición no se supone más rápida ni más fiel. DQ-0.3-C se transfiere coordinada con DC-0.2-G/DQ-0.2-D.

### 17.6. Reconciliación del expediente de investigación (sin nueva adjudicación)

Relectura dirigida del informe canónico fijado P, blob `24ded37200314c4d2c8eada4137c983f764d47de`, §14 L2301–2354 y §§15.23–35 L2611–2756, junto a los rangos y artefactos ya cotejados en §§6,15. No se mezclan poblaciones ni se cambia la disposición histórica: R2 36/36 completos, T2 11 sin defecto material observado y un FAIL material C08 (código/identidad); R3.2 14 completos adjudicados entre candidatos (13 materiales/1 menor, T3 suspendido), alcance distinto de R2; R3.3 12 intentados, 11 completos y un parcial T1 por colisión EOS, T2 5 sin defecto observado/1 material; R3.4 T1 termina y restaura marcadores sin conformidad de asociación, T2 conserva 72 valores focales y ahorra 75,36× tiempo de solicitud al traducir exclusivamente etiqueta. Los resultados completos no son sinónimo de conformidad. El ahorro selectivo no acredita acelerar un PDF en esa proporción. R3.5 conserva falsadores U3/U4, sin PDF final conforme, no prueba fallo del writer. R4/R4.5 prioridad T2 condicionada, B con simplificación C, E3/E1 composición no aprobada: no nueva selección ni ranking. Los transportes R3.3 no disponibles se distinguen de fuentes/manifiestos/adjudicaciones cotejados; no reconstituir respuestas faltantes ni repetir campaña. C-P02 permanece reservado NOT_RUN.

### 17.7. Reconciliación normativa por estado y sujeto

Autoridad de transición: `docs/architecture/README.md` v2 FROZEN §3, Scope v2.1.0, metodología vigente. En P se consultan Atlas §3.2 y NADR-FPPPR-03 L90–118; Maestro PPPR DC-04/05/07/09/12 L132–140. Para normas retiradas del árbol, H = `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`, no se reintroducen carpetas ni se declara derogación por su retirada. Los siguientes estados se corresponden con sus encabezados históricos.

| Norma / fuente exacta | Estado y sujeto | Reconciliación para 0.3 y destino |
|---|---|---|
| NADR-FPPPR-03 L90–118; P `0dc019069100b1638784dd0cfd79a5cc52bd7a7b` | FROZEN; coherencia G3, idioma, selección, medición, admisión, atribución. | Conservar garantías por sujeto; no copiar condiciones comerciales al perfil local. No afirmar que la implementación anterior satisface el nuevo alcance. R5.1. |
| ADR_PPPR_MASTER L132–140; P `99495fcee5780b0b6a13e439db6d58bdeadab6ee` | FROZEN histórico, identidad separada, títulos, autoridad, PDF aceptado, no degradación. | No reabrir plan PPPR; mantener distinción ciencia/generación/intento/oráculo y títulos traducibles; sucesión R5.1. |
| F17BIS-03 `NADR_03_Semantic_Hashing_Chunking_Segregation.md` H `15a4628ac22750ecf024f06794fbc033a1ab84c0` L65–89; F17BIS-16 `NADR-F17BIS-16_Cryptographic_Identity_Semantics_&_Chaining.md` H `123deb76fdfb3b4111b269f09f30a8cbff0eb202` L69–98 | FROZEN; identidad semántica separada del empaquetado; dimensión científica no operacional, propósito explícito. | No confundir hash de AST, prompt, generación, intento u oráculo; revisar semántica de identidades y representación sucesora en R5.1, 0.4/0.6. |
| F17BIS-04 `NADR_04_Validation_Wiring_Legacy_Retirement.md` H `b3dc5d0b39f3ef255dce63bf5ddf00e0a4543ca7` L65–92 | APPROVED, no FROZEN; wiring de validación anterior. | Contrastar finalidad con ruta G3 observada; no imponer retrospectivamente un pipeline que no es el actual ni elevar aprobación a FROZEN. R5.1. |
| F17BIS-05 `NADR_05_Real_Context_Resolution.md` H `3727afba43c4e621093d1338ab608611c53357e4` L64–81 | FROZEN; contexto real, no invención, identidad. | Conservar propósito, no exigir todos los breadcrumbs como texto objetivo. Incoherencia de modos E-028, suficiencia no verificable. R5.1. |
| F17BIS-06 `NADR_06_Token_Estimation_Compilation_Governance.md` H `4bcaf32f1b47cb6ed4a69e3d4ac0edb47dcae9b7` L64–85 | PROPOSED; estimación y compilación. | Antecedente no obligatorio. Medición efectiva se funda en Scope y FPPPR-03. Compilación 0.5; R5.1. |
| F17BIS-07 `NADR_07_Healing_Iteration_Atomic_Rollback.md` H `f37a0559251e67b78be6195a00d12478c8cbb89b` L76–99 | FROZEN; integridad/revalidación de transformaciones. | Preservar propiedad cuando se transforma; no se deduce necesidad de mantener healing o heurísticas. R5.1. |
| F17BIS-08 `NADR_08_Distributed_Execution_Plane_CQRS.md` H `86e2b3f609baa79c1e2f36b0af7bdeb80d62d462` L75–103 | FROZEN; coordinación distribuida, cuota, circuito, CQRS. | Su sujeto histórico no es requisito de infraestructura distribuida local. Revisar cada garantía y sucesión formal, no eliminar guardas de autoridad junto con cuota. 0.4/R5.1. |
| F18-01 H `dbf6ff8e0e21a081a2f2acab91c44caf0878484a` v1.0.3; F18-03 H `8d5019d63a372994c7b1c9717ecfe4723b18ad13` v1.1.0 L102–146 | FROZEN; identidad de ejecución y efecto incierto. | Identidad distinta, no-start demostrable frente a unknown; timeout no es prueba de cancelación. Reutilizar finalidad, 0.4/R5.1. |
| F18-04 H `dc179a68cb2bba6a1ea5eec5877dfe254f98f021` v1.1.1 L106–140; F18-05 H `185bea059b551a568e362dc3456d0cc8bd2e2152` v1.3 L111–165 | FROZEN; durabilidad/idempotencia/observabilidad. | Respuesta no equivale a confirmación durable ni publicación. No dos autoridades, ausencia de métrica no cero; no extender garantías a power loss. 0.4/R5.1. |

Rutas H: `docs/architecture/adr/phase-17-bis/NADR/` y `docs/architecture/adr/phase-18/NADR/NADR-F18-{01,03,04,05}.md`. Se conserva discrepancia histórica de referencias a F18-03 v1.2.0 vs archivo v1.1.0; no corregir silenciosamente ni inferir obligaciones de texto no disponible. El cotejo resuelve el alcance de aplicación para la auditoría, no la sucesión normativa definitiva. Otros contratos físicos/de compilación se transfieren al HITO 0.5; alcance global 0.6. Ningún nuevo ADR/NADR ni tarea aprobada.

### 17.8. Testigos estáticos de contratos y límites

| Path en P | Blob SHA-1 | Qué se cotejó (no ejecutado) |
|---|---|---|
| `tests/unit/test_w08_g3_cache_barrier.py` | `f82ba772612d58b68c0f5be8dc9f8da6174015fc` | L16–56 caché None; L60–83 mantiene breaker. |
| `tests/unit/test_w08_inference_identity_contract.py` | `7ea676d46628bc555ef055510b9ac59d43ff7687` | L30–87 snapshot, drift/root/duplicados; L110–149 identidad candidata y exclusión intento. |
| `tests/unit/test_pppr_g2_generation_identity.py` | `4973211ca763985dd0bb1f939f53caac32cfd13e` | L37–76 idioma e identidades; L81–115 reproducibilidad en procesos. |
| `tests/integration/test_g3_chunk_identity_contract.py` | `64b393333d8a6ea262bc0fed909641f57b2fa9a5` | L29–114 miembros, reconstrucción literal, oversized, PRESERVE/OMIT, rechazo DEFER. |
| `tests/unit/test_pppr_groq_free_admission.py` | `a540408aa2d1f9ef0ba00a3c0f1b49208a98f8d1` | L55–102 free, coste, límites; L119–154 permiso/expiración; L161–212 no SDK; L238–283 tokenizer sintético fijado. |
| `tests/unit/test_cache_provider.py` | `a8708ef09cd059f36a6b01f44079f93f165cac67` | L40–71 concurrencia fake; L74–100 tolerancia a fallo; no prueba identidad de generación/modelo cambiado. |

Conservar testigos de §§9/15.6; los 59 archivos de test del censo final están indexados, no se atribuye cobertura total de sus aserciones ni una ejecución nueva. Los testigos anteriores son evidencia de intención y contrato programado; CI previo no certifica T2 ni la composición E3/E1. No ejecutar pruebas en este cierre. Los contratos sucesores necesitarán falsadores prospectivos por perfil y alcance; 0.6/R5.1 definirá evidencia no compensatoria.

### 17.9. Fuentes adicionales y límites de acceso

Fuentes upstream nuevas: [README de llama.cpp b12024 en el commit exacto L](https://github.com/ggml-org/llama.cpp/blob/ddf48f85c933c1f438212a02eb21e7b001d2d37d/tools/server/README.md), opciones `--cache-ram`, `--cache-idle-slots`, `cache_prompt`, `return_tokens`, `generation_settings`, `tokens_cached`. Se reintentó acceso web a README GGUF exacto y documentación I; no se recuperó la revisión GGUF exacta. No sustituir por main ni descargar peso; siguen válidos los pins históricos, la plantilla efectiva recuperada y los contratos upstream fijados en incrementos previos. Las propiedades no acreditadas para binario exacto quedan NO VERIFICABLE/DQ-A. No hay testigo independiente para la combinación exacta EN→ES STEM, Q8_0, b12024 y perfiles compuestos en este host. No se crea una campaña nueva para cerrar una auditoría estática. Fuentes P adicionales (el resto en §§11/15.8 y apéndice A):

| Path | Blob |
|---|---|
| `infra/db/event_repo.py` | `b96f99f9c2ec7794168b59146135d099df92035e` |
| `infra/db/context_snapshot_repo.py` | `107048cc8ffd8f4ca2931f019d7f74f6e12ab9f2` |
| `infra/db/control_repo.py` | `37184d1c9a7035b174e890707eb96f4093808ead` |
| `core/execution/effect_guard.py` | `39062e1ded599a19e8923c9da3e6889a24f632c1` |
| `core/resilience/circuit_breaker.py` | `ad4db393faf3e89bb9d6aab24fb1d5bcf0ea685e` |
| `core/shared/identity_contracts.py` | `4640e2eb5d11490bfdc8c8f723b6c32c30aafdd5` |
| `apps/lab/pppr_offline_scope.py` | `13dea6c1fa759d7a7165c664ac1e2735ce462bcd` |
| `tools/evaluation/benchmark_sync_bridge.py` | `623119471f9bf9c1cff2f695a34313da83140d90` |
| `tools/pppr_effect_report.py` | `6bf301f74fe8230fdec0361a9055a6d35e906040` |

## 18. Evidencias del tercer incremento (append-only)

| ID | Sev. | Fuente | Observed | Required | Decision candidata |
|---|---|---|---|---|---|
| E-0.3-041 | P1 | P inference_identity L27–120, bridge L287–363, engine L58–72 | Identidad de reutilización distinta de generación e intento; root y request efectivo importan; digest de configuración declarado no prueba captura completa. | Identidades según propósito, perfil y petición atribuibles. | Conservar garantía; no imponer esquema/hash universal. DC-E, 0.4. |
| E-0.3-042 | P1 | P canonicalizer L6–15, prompt_builder L20–32,108–129, cache L34–58,66–123; test W08 barrera | Caché hash-only puede igualar esquemas con configuración diferente; no acredita resultado validado, G3 la deshabilita. | No reutilizar resultado sin equivalencia y aceptación verificables. | No reactivar caché legacy; DC-E/0.4. |
| E-0.3-043 | P1 | P worker L322–335,367–399,497–513; event_repo L17–29 | Replay por contenido/prompt/modelo y materialización histórica no son identidad contextual completa; camino no G3. | Una sola ruta y reanudación atribuible. | Retiro candidato de caminos legacy; no ejecutar ni eliminar aún. 0.4/0.6. |
| E-0.3-044 | P2 | L README §17.2 | KV/prompt cache evita prefill; límites de RAM y efecto de batching no son medición o garantía de determinismo. | Recursos y equivalencia por perfil. | Candidato nativo operacional; configuración no decidida. 0.4/R5.1. |
| E-0.3-045 | P1 | P snapshot L54–167, repo L40–104, registry L29–60 | Snapshot vinculado al manifiesto y fuente; registro mutable alternativo no otorga misma autoridad. | Contexto real y trazable. | Mantener garantía, no prescribir breadcrumbs ni doble registro. DC-D/E. |
| E-0.3-046 | P1 | P admission L24–43,147–244; rate_limiter L229–277; factory L36–96 | La guarda final reside en decorador comercial, configuración no basta; override conserva decoradores. | Admisión y revalidación pre-efecto tras espera; offline. | Al simplificar cuotas, no perder autoridad. DC-E/0.4. |
| E-0.3-047 | P1 | P effect_guard L13–90; free_transport L34–78; adapters L40–133 | Permit de uso único, correlación y validación de respuesta específica del testigo. | Atribuir y distinguir rechazo, ejecución incierta, resultado. | No trasladar testigo free a T2; conservar propiedad. DC-E/0.4. |
| E-0.3-048 | P1 | P staging L59–148, control_repo L103–188,347–458,475–534; staged_publication L124–144 | PRESERVE sin efecto; staging attested y no attested diferenciados, receipt ligado a generación/autoridad. | Resultado durable atribuible, sin autoridad paralela. | Conservar frontera, persistencia/recovery a 0.4. |
| E-0.3-049 | P2 | P chunker L39–77, policies L15–46; legacy CLI L39–48 | Chunkers y adaptadores no equivalentes, fronteras estructurales no garantizan atomicidad científica. | Plan consciente de unidades admitidas y límites. | Simplificar familias alternativas sólo tras reconciliar consumidores. DC-B/C. |
| E-0.3-050 | P1 | P validation/ast/factory L8–25, validators L28–61/23–37; orchestrator L166–187 | Validación pre-LLM legacy acotada a forma, bbox; módulos vacíos no validan. | No equiparar estructura con ciencia ni asumir wiring. | Validaciones por alcance y ruta efectiva. GAP-02, 0.5/0.6. |
| E-0.3-051 | P1 | P healing pipeline L48–155,161–235,268–378, estrategias §17.4 | Rollback y revalidación sintáctica no acreditan fidelidad; eliminación/añadido de caracteres potencialmente legítimos. | Transformación justificada y trazable, no reparación científica por forma. | No healing rutinario; conservar garantía condicional. GAP-02, R5.1. |
| E-0.3-052 | P2 | P runners/CLI/lab/tools §17.4, testigos §17.8; censo A | Roots, alternativas y evaluación separados; testigos estáticos no prueba de ejecución ni T2. | Atribuir consumidores y limitar regresiones. | DQ-B cierre estático, resto 0.4/0.6. |
| E-0.3-053 | P1 | H normas §17.7, P FPPPR-03 y Maestro | Autoridad por sujeto, estados históricos distintos; identidad, contexto, revalidación, pre-efecto y durabilidad no equivalen a implementación. | Sucesión explícita; no derogar ni reactivar por analogía. | R5.1; 0.4/0.5/0.6 por competencia. |
| E-0.3-054 | P1 | Informe §14/15.23–35, §§6/15 y composición §17.5 | Evidencia focal de selección/eficiencia y falsadores de asociación; ninguna composición integrada acreditada. | Cobertura, significado, una autoridad y compatibilidad de perfiles. | DC-A–E; DQ-A/C prospectivas, no adopción ni ranking nuevo. |

## 19. Disposición consolidada de capacidades (candidata, no diseño)

| Capacidad | Disposición | Límite de la decisión |
|---|---|---|
| Objetivo EN→ES, identificación, selección de perfil y elegibilidad de entrada | Conservar y generalizar | Intención explícita atribuible; perfil integrado/compuesto no cambia la ruta lingüística. |
| Planificación de unidades/segmentos | Sustituir o simplificar mecanismo histórico | Unidad suficiente y protección previa, límites reales; no tamaño fijo ni corte por productor. |
| Tokenización, aplicación de plantilla, protocolo y condiciones de fin | Delegar a capacidades nativas donde acreditadas; adaptación específica | /apply-template, /tokenize, /completion son testigo, no API universal aprobada. El adaptador debe distinguir datos/control, límite y fin. |
| Contexto y terminología | Simplificar y evaluar capacidad nativa | T2 simple como referencia acreditada operacionalmente; instTrans cuando necesidad y eficacia se acrediten. No nuevo RAG, glosario global o prompt generalista por anticipado. |
| Selección y preservación de contenido | Conservar garantía determinística; revisar mecanismo | No regenerar contenido excluido de traducción, preservar relación y contexto; no asumir que máscara o gramática garantiza significado. |
| Binding, manifiesto y resultado | Conservar garantía; revisar envoltura generativa | Un resultado de petición de objetivo único puede vincularse externamente; multisalida sólo con correspondencia demostrada. No exigir al modelo copiar SHA. |
| Estimadores/cálculo de presupuesto histórico | Sustituir donde no acreditados | Medir representación efectiva y reservar salida con límites independientes; no cl100k ni 1500/100 por defecto para todo proveedor. |
| Validadores y healing | Conservar controles justificables; simplificar o retirar reparaciones no acreditadas | Sintaxis, cantidad, multiplicidad y significado son dimensiones distintas. No oráculo universal ni reparación automática de OCR/traducción. |
| Cuotas, FinOps monetario, fallback de ventana/modelo remoto | Candidatos a retiro del perfil local | Mantener admisión real, fallo explícito, autoridad y observabilidad; no degradar guardas. Sucesión 0.4/R5.1. |
| Caché y replay históricos | No reactivar en la ruta objetivo; candidato a retiro | No confundir cache_prompt/KV, reanudación durable y reuso entre objetivos. 0.4/R5.1. |
| Concurrencia, breaker, cancelación, lifecycle | Revisar según recursos y modelo de efectos local | No imponer ni retirar en bloque. Una sola autoridad y recuperación verificable. 0.4. |

El criterio de diseño futuro es contrato mínimo suficiente, no recrear un traductor ni un motor generalista. Priorizar capacidades nativas sin delegar la autoridad científica; la representación previa debe permitir que prosa y matemática de fuentes diferentes formen unidades lingüísticas coherentes. La selección de perfiles y modalidades se decide en R5.1 con 0.4–0.6, no en una implementación durante este HITO.

## 20. Disposición final de gaps, DC, DQ e hipótesis

Se conservan los dos gaps P1 de §12 sin añadir falsos incumplimientos retrospectivos. GAP-0.3-01 queda reforzado por E-041/042/045–048/052/053: identidad, contexto efectivo, admisión, medida y retorno de un perfil nativo no quedan acreditados por cambiar endpoint. GAP-0.3-02 queda reforzado por E-049–051/054: atomicidad, asociaciones, validación y selección de objetivos; no se duplica GAP-0.2-02 de representación. Destinos de ambos: R5.1; 0.4 para frontera de ejecución/persistencia de GAP-01; 0.5/0.6 para integridad/reconstrucción y evidencia prospectiva de GAP-02. Son brechas de capacidad del alcance vigente, no tasas de fallo del host ni errores dinámicos nuevos.

| ID conservado | Disposición final del HITO | Destino/residual |
|---|---|---|
| DC-0.3-A | Contrato nativo mínimo; modalidad múltiple sólo si hay correspondencia y suficiencia. | R5.1. |
| DC-0.3-B | Presupuesto y segmentación según petición efectiva, no estimación histórica por costumbre. | 0.4 recursos; R5.1 contrato. |
| DC-0.3-C | Unidades protegidas antes de segmentar, preservar asociaciones y objetivos, una autoridad. | 0.5 reconstrucción, 0.6 viabilidad, R5.1. |
| DC-0.3-D | Contexto suficiente por unidad; distinguir objetivos, contexto auxiliar y restricciones. | R5.1/validación prospectiva; no imponer cantidad. |
| DC-0.3-E | Contrato de respuesta/terminación nativos, identidad externa, entrega durable, guardas y reutilización diferenciadas. | 0.4 autoridad, persistencia, lifecycle y recuperación; R5.1. |
| DQ-0.3-A | NO VERIFICABLE: equivalencia completa de binario exacto y beneficio de instTrans, terminología, protección y contexto separado. | Fuentes exactas parcialmente no recuperables y sin nuevas ejecuciones; R5.1/validación posterior autorizada. No bloquea mapa estático. |
| DQ-0.3-B | RESUELTA en perímetro estático: censo A, wiring efectivo, ramas alternativas, tests focales y límites identificados. | No acredita ejecución ni consumidores dinámicos externos; 0.4/0.6 para autoridad operacional y cobertura prospectiva. |
| DQ-0.3-C | NO VERIFICABLE: composición E3/E1 y combinaciones acreditables no ejecutadas. | Reconciliar DC-0.2-G/DQ-0.2-D, 0.4/0.6/R5.1; sin adopción híbrida. |

| Hipótesis | Estado terminal | Fundamento y límite |
|---|---|---|
| H-0.3-A | RECHAZADA | E-015/019–022/046: endpoint no basta. |
| H-0.3-B | CONFIRMADA | E-003/029: instTrans declarado upstream, no equivalencia binaria exacta. |
| H-0.3-C | RECHAZADA | E-004/013/032: no garantía de fidelidad universal; beneficio particular NO VERIFICABLE DQ-A. |
| H-0.3-D | RECHAZADA | E-015/020/035: tokenizador y límites efectivos distintos. |
| H-0.3-E | RECHAZADA | E-008/009/013/034/038: finalización no implica semántica. |
| H-0.3-F | RECHAZADA | E-016/018/049: literalidad no implica atomicidad protegida. |
| H-0.3-G | RESUELTA | E-011/012/018/019/041/048: posibilidad de conservar binding externamente demostrable en objetivo único, con fuente/request/respuesta identificables; no se acredita contrato multiobjetivo ni su implementación. DC-A/E a R5.1. |
| H-0.3-H | NO VERIFICABLE | E-024/039/054: sin composición integrada ni medición E2E, DQ-C. |
| H-0.3-I | NO VERIFICABLE | E-027/028/031/045: inconsistencia lógica acreditada, suficiencia lingüística no medida. DQ-A/DC-D. |
| H-0.3-J | RECHAZADA como retiro íntegro sin sustitución | E-042/046–048: quitar todas las capas puede eliminar autoridad/recuperación necesarias; necesidad de cada wrapper en local no verificable, 0.4/R5.1. |

Cero hipótesis abiertas del mandato estático. No se convierte incertidumbre prospectiva en conformidad. La elección técnica de futuras interfaces, granularidad, formatos, persistencia, modalidades de inferencia y composición queda reservada a la fase que corresponde.

## 21. Control de cierre y transferencia

Cierre del mandato estático conforme a metodología forense 1.2 v1.2.0 §8 L826–871; no equivale a autorización de diseño, integración o experimentación. La tabla siguiente se lee junto con el inventario A, no como declaración de auditoría integral del repositorio.

| Control | Disposición |
|---|---|
| Metadata, versión, changelog, fuente y autoridad | Baseline P revalidada, Scope aprobado, predecesores intactos, archivo local v1.0.0. |
| Alcance delimitado y límites epistemológicos | §§2–4,17–19; fuentes exactas cuando disponibles, límites dinámicos explícitos. |
| Módulos del alcance propio | A: 79/79 inventariados por path, lectura focal atribuida a incrementos previos o al tercero; no se afirma lectura íntegra de todos los módulos externos. |
| Consumidores y testigos | A: 999 aristas, 118 archivos, consumidores no-test y tests clasificados, wiring focal directo; tests NOT_RUN. No clausura de llamadas dinámicas o consumidores externos. |
| Evidencias, severidad y O/R/D | 54 IDs estables; 40 anteriores conservados y 14 nuevos. |
| Gaps vinculados y destino | §20: 2 P1, 5 DC, 3 DQ; ninguna nueva por analogía. |
| Hipótesis terminales | 10/10, cero abiertas; §20. |
| Contradicciones con precedentes | §§17.5–7; 0.1/0.2 no alterados; autoridad histórica por sujeto, discrepancia F18-03 explícita; no nueva selección R4.5. |
| Síntesis y garantías | §§19–22: alcance auditado, límites, disposiciones candidatas y residual prospectivo. |
| Cadena y próximo incremento | Scope → evidencia HITO → reconciliación 0.4–0.6 → ADR Maestro R5.1 → normas → plan aprobado → ejecución autorizada. No anticipar código. |

### Transferencias explícitas

- **HITO 0.4:** DQ-0.1-D, DC-0.2-F/G, DQ-0.2-D, DC-0.3-B/E, DQ-0.3-C; E-041–048/052/053. Lifecycle de extractor/reconocedores y runtime de traducción, secuenciación y residencia, admisión física, recursos/slots, KV y reanudación, autoridad pre-efecto, timeout/cancelación, intentos/leases, receipts, confirmación durable, identidad y proyecciones, recuperación sin duplicar autoridad. Cotejar consumidor de resultado hasta publicación, no iniciar 0.4 en esta intervención.
- **HITO 0.5:** DC-0.3-C, GAP-0.3-02, E-012/013/018/024/032/038/039/050/051/054. Mantener correspondencia desde objetivo protegido o traducido hasta ancla física; reconstrucción y publicación fieles, sin pasar sintaxis por oráculo. Reconciliar Tectonic y activos nativos sin decidir conservarlos.
- **HITO 0.6:** DQ-0.3-B/C, DQ-0.3-A en coordinación con R5.1; cobertura científica, compatibilidad de perfiles integrados/compuestos, recursos/viabilidad global y licencias, conjunto de confirmación prospectivo reservado. No compensar defecto crítico con velocidad ni rechazos sistemáticos. No iniciar campaña.
- **R5.1:** resolver DC-A–E con las transferencias recibidas y los dos gaps; determinar contrato mínimo y sucesión formal de obligaciones, luego normas y plan antes de implementación. Si no hay suficiencia o adaptación proporcionada, elevar no-adopción o alcance limitado/alternativa; no construir otro extractor ni otro traductor reparador. La autoridad del owner sobre decisiones y sobre integración permanece separada.

## 22. Veredicto de cierre local

**HITO 0.3 — FROZEN v1.0.0, auditoría forense estática cerrada con limitaciones explícitas.** Se responde al mandato de conocer las capacidades y fronteras de T2/llama.cpp, contrastar el pipeline, distinguir responsabilidades reutilizables, incorporar perfiles compuestos como candidatos y transferir las decisiones de diseño. Se acreditan observaciones de fuentes versionadas, censo estático y contraste focal de evidencia histórica; no se acredita el producto ni que cualquier modalidad de instTrans, caché, segmentación, gramática o composición satisfaga el alcance. No se ha ejecutado ningún test/modelo, instalado software, descargado pesos, cambiado el repositorio ni abierto PR. El FROZEN es del documento local, pendiente de autorización separada para integración; no equivale a merge ni a nueva aprobación científica.

R5.0 sigue IN_PROGRESS. HITO 0.1/0.2 FROZEN e integrados PR99; HITO 0.3 FROZEN local; HITO 0.4 próximo y NOT_RUN, 0.5/0.6 NOT_RUN; R5.1–R5.5 NOT_RUN. PR100 previsto si continúa siendo el siguiente número disponible. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED. No se inicia el siguiente HITO.

## Apéndice A — Censo final reproducible de fronteras de planificación e inferencia

Fuente: grafo del owner fijado §2, `graph_inventory.json` (baseline `8abc38cfae526fd5b748ab985d53d1807d2304d6`, delta productivo nulo hasta P según contraste previo). Selección: paths de definiciones que empiezan por `core/chunking/, core/context/, core/prompting/, core/validation/, core/healing/, core/finops/, apps/llm_workers/`; aristas cuyo `callee` empieza por esos prefijos convertidos a módulos, más `apps.bootstrap.provider_stack_factory.` y `core.execution.effect_guard.`. No se deduce ejecución a partir de aristas. 79 módulos, 999 aristas resueltas, 118 archivos llamadores: 59 no-test (368 aristas) y 59 tests (631 aristas). No son 118 archivos nuevos ni 999 llamadas ejecutadas. 8.869 aristas no resueltas y 1.405 sitios dinámicos corresponden al inventario global; no atribuirlos todos a este perímetro. Los puntos de DI/autoridad relevantes se contrastan por fuente; consumidores externos/dinámicos no acreditables no se declaran ausentes.

### A.1. Módulos propios (79)

P para todos los blobs. Cobertura focal acumulativa (no lectura íntegra de cada función); «previa» = fuente y contraste ya registrados en v0.2.0; «tercer incremento» = consulta directa de archivo y alcance pertinente; cero llamadas indexadas no implica código muerto.

| Path | Blob SHA-1 | Cobertura | Aristas entrantes indexadas |
|---|---|---|---:|
| `apps/llm_workers/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `apps/llm_workers/__main__.py` | `ea0bdcd4ed334499c21d8e6e020697fdac06342c` | previa §§7–15 | 4 |
| `apps/llm_workers/adapters.py` | `8b5514c6ec339ae8e71ed01a3d541bdf202e8110` | previa §§7–15 | 23 |
| `apps/llm_workers/cache_provider.py` | `04b6e73bce0ed476e25ed95c53540b5b8c6c221e` | tercer incremento §§17.1–4 | 13 |
| `apps/llm_workers/circuit_breaker_provider.py` | `dd3b5d358a57711d7a1daa90cc71808e6fc13b5a` | tercer incremento §§17.1–4 | 1 |
| `apps/llm_workers/dispatcher.py` | `40625989ac70c1da288a8573bff1d1879a7b846d` | previa §§7–15 | 19 |
| `apps/llm_workers/g3_admission.py` | `7e34fd130cb00a855dfb11ffd08ae68bbb202daf` | previa §§7–15 | 28 |
| `apps/llm_workers/groq_free_transport.py` | `8210867fe4728af52943fb8b8f1745b5ede20201` | tercer incremento §§17.1–4 | 5 |
| `apps/llm_workers/prompt_builder.py` | `4be0aa4d3a069e927639ac113d9c23f9e8d40dcb` | previa §§7–15 | 32 |
| `apps/llm_workers/rate_limiter.py` | `9988ff92bbf3f1ecce6748e6834c8abb4acb53f2` | tercer incremento §§17.1–4 | 41 |
| `apps/llm_workers/routing.py` | `a71d4f5116f2a7a7e4b1cca04d5e5b3e87456070` | tercer incremento §§17.1–4 | 4 |
| `apps/llm_workers/sync_bridge.py` | `bdc5604310105b72f1e3fd0b8c30c424b92d43e6` | previa §§7–15 | 41 |
| `core/chunking/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/chunking/chunker.py` | `df916a8e36301dcfa06c640374af8f2422e27690` | tercer incremento §§17.1–4 | 3 |
| `core/chunking/contextual_plan.py` | `22f1dd250a861974b605d8977861a0508d37de7c` | previa §§7–15 | 14 |
| `core/chunking/exceptions.py` | `320a496ba4ab812bacc2a3e9420f6c672d7c3494` | tercer incremento §§17.1–4 | 4 |
| `core/chunking/manifest_contract.py` | `b28c228e9b7462467467370da7ac412417734a37` | previa §§7–15 | 52 |
| `core/chunking/models.py` | `55b470cb034420b0f36216754f291757a9dcfcb1` | tercer incremento §§17.1–4 | 2 |
| `core/chunking/policies.py` | `5bcf25a98eeaccde72366a29d3d44cee6166f9e0` | tercer incremento §§17.1–4 | 0 |
| `core/chunking/protocols.py` | `f04732381cd5161939279f022fa189671eb7db77` | tercer incremento §§17.1–4 | 0 |
| `core/chunking/result_contract.py` | `aab666cf45ba554c0b374d66478207d059195680` | previa §§7–15 | 45 |
| `core/chunking/semantic_chunking.py` | `81cd1285a40df4e89c26284a7c9029bc7231c504` | previa §§7–15 | 53 |
| `core/context/context_registry.py` | `cd21eac89752b3b97b04935741e428c5d1afb15a` | tercer incremento §§17.1–4 | 16 |
| `core/context/context_resolver.py` | `38a630da1dabdffb315b84bce22a9c742f8d7b84` | previa §§7–15 | 11 |
| `core/context/dynamic_resolver.py` | `e1aaabe7886cfea4faced20ca29a39e8c8383784` | previa §§7–15 | 12 |
| `core/context/plan_context_contract.py` | `d38c6158f66bbb23d2a5deb1fa8b5ced1cf0f149` | previa §§7–15 | 3 |
| `core/context/runtime_provider.py` | `16d50d0260128f2ecb67ae5bf69adfe56cd21229` | tercer incremento §§17.1–4 | 0 |
| `core/context/snapshot_contract.py` | `eda4cf1e49f13d6a9b43c9c7158cf09dac85b655` | tercer incremento §§17.1–4 | 33 |
| `core/finops/cost_observation.py` | `9fc6eddb8cec030aeb6cad09a2ec43f37ddd1ce4` | tercer incremento §§17.1–4 | 11 |
| `core/finops/effect_observation.py` | `79c69f3d46e1ad972bede35d54c47f48ca385a16` | tercer incremento §§17.1–4 | 8 |
| `core/finops/measurement.py` | `8dc6ed96ca025d8169f430421dba53ffc72aef74` | previa §§7–15 | 23 |
| `core/healing/__init__.py` | `2a1857b97c05d7309f0f30695e77d05b4cce3982` | tercer incremento §§17.1–4 | 0 |
| `core/healing/base.py` | `92f7eeca135090639e7f48dec64ae00976bf3976` | tercer incremento §§17.1–4 | 0 |
| `core/healing/config.py` | `ac0fcae58d396cbce95638c7579c265d595da388` | tercer incremento §§17.1–4 | 2 |
| `core/healing/models.py` | `543b6696adba9e0224dc220eefc1c22b6a21ad66` | tercer incremento §§17.1–4 | 29 |
| `core/healing/pipeline.py` | `3a82bd7df140b40b6914c6fe269a36d60f070450` | previa §§7–15 | 26 |
| `core/healing/strategies/markdown_leakage.py` | `d30af0c6446f6d958f2896b0eb356faae9efd744` | tercer incremento §§17.1–4 | 11 |
| `core/healing/strategies/meta_text_leakage.py` | `6416d83f7cfeb2d07fcfd6f48eae24d19693aeb4` | tercer incremento §§17.1–4 | 4 |
| `core/healing/strategies/structural.py` | `f27dedfefcd74aa3d0ecce18e213221ae3452a74` | tercer incremento §§17.1–4 | 22 |
| `core/healing/telemetry.py` | `d01f236700cfb8af30071dd0937888d2e9fd3b3d` | tercer incremento §§17.1–4 | 17 |
| `core/healing/testing_factories.py` | `1a0cc32b3149f9a49a149a6738eb7354a25da18f` | tercer incremento §§17.1–4 | 19 |
| `core/prompting/canonicalizer.py` | `6897c6750a36f558ea28390f31363995e670dea8` | tercer incremento §§17.1–4 | 3 |
| `core/prompting/constraint_factory.py` | `a85b2c230f9bda15f6627d1d8200fd7ddba2db44` | previa §§7–15 | 2 |
| `core/prompting/dialects/openai_compatible.py` | `933e0a070692fce6bc05afe9ceb3f1102d711a8d` | previa §§7–15 | 23 |
| `core/prompting/hasher.py` | `a3a34635412b73449f68f278fadb8118a929bbf0` | tercer incremento §§17.1–4 | 0 |
| `core/prompting/inference_identity.py` | `b51d0f039a98207c68e218855c5ba196ce3f6a6b` | tercer incremento §§17.1–4 | 10 |
| `core/prompting/inference_result.py` | `4813fc3874b53455c59264d94a5eee5f279786e2` | previa §§7–15 | 9 |
| `core/prompting/intent_mapper.py` | `f76a581f03acbd100e45161294105182a7a2dc2b` | previa §§7–15 | 2 |
| `core/prompting/measurement_adapter.py` | `0562cd118c30ac716ca442a380efbf98af27422c` | previa §§7–15 | 1 |
| `core/prompting/models.py` | `9968e5af851e13ddd5e49380b250d604dafc809b` | previa §§7–15 | 22 |
| `core/prompting/renderer.py` | `ee8a18090658b439f6a81cbacaddec43b9695301` | previa §§7–15 | 5 |
| `core/validation/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/adapters/__init__.py` | `3c710cbc71a87ee612d00067b2413048d122a660` | tercer incremento §§17.1–4 | 0 |
| `core/validation/adapters/structural_bridge.py` | `132fb76bedb97f60b38bac4786702949f93d9a5f` | previa §§7–15 | 4 |
| `core/validation/ast/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/ast/engine.py` | `855c729f430e022bd8efdd8e5a392525cc75ad71` | tercer incremento §§17.1–4 | 1 |
| `core/validation/ast/extractors.py` | `6f4ebfe402a2be0c2f8a76fd64f9ad17f18bd15a` | tercer incremento §§17.1–4 | 1 |
| `core/validation/ast/factory.py` | `be7fe266af8285b75ca7ecc56fc1e6db68442fed` | tercer incremento §§17.1–4 | 1 |
| `core/validation/ast/models.py` | `5b0001e423653b969631ce4f64c0bef72cc86f54` | tercer incremento §§17.1–4 | 3 |
| `core/validation/ast/protocols.py` | `9a2ff03ec812d89e98045e2081aa0afd33303f4a` | tercer incremento §§17.1–4 | 0 |
| `core/validation/ast/validators/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/ast/validators/strategy.py` | `6bd2ec25823dc27b23499c90c9334bda9a8ac7b9` | tercer incremento §§17.1–4 | 1 |
| `core/validation/ast/validators/structural.py` | `5c10c29bfe7d12b62a82b843d2302b8d5643202d` | tercer incremento §§17.1–4 | 1 |
| `core/validation/base.py` | `40f0caedc6bdd08602791b3af2fe7d9556270362` | tercer incremento §§17.1–4 | 0 |
| `core/validation/budget.py` | `d03a93ecdb452972e279706727124672c4408239` | previa §§7–15 | 52 |
| `core/validation/error_taxonomy.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/estimators.py` | `3d6eabc907f8470bc79bd6f587b91ce2bd9df626` | previa §§7–15 | 20 |
| `core/validation/factory.py` | `92e9120ec92b19ad39dacd46fb6d21b602a69d32` | previa §§7–15 | 3 |
| `core/validation/interfaces.py` | `5f5227c50e3ed0b1f0efb07c54558bb6152a4f5f` | tercer incremento §§17.1–4 | 0 |
| `core/validation/latex_validator.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/math_validator.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | tercer incremento: vacío | 0 |
| `core/validation/models.py` | `f527ee0164d981a3e4b9a1676b9b6891110231aa` | tercer incremento §§17.1–4 | 51 |
| `core/validation/perimeter.py` | `3f665a9b7e08cb998f9feb530823b1b3ed1b928d` | previa §§7–15 | 14 |
| `core/validation/pipeline.py` | `e0be0c10a279f2e6ad1318362e0a89fc3fc9bfb7` | previa §§7–15 | 53 |
| `core/validation/preservation.py` | `a2132796b8dac3086ef0e5695c3ded1aae8c0381` | previa §§7–15 | 25 |
| `core/validation/protocols.py` | `1cbce2a4ac5a5fcc7b65d0d04e0a62ffa9286cd9` | tercer incremento §§17.1–4 | 0 |
| `core/validation/semantic.py` | `299cca88bcdef63be98897a477916c2e9b5ab0f8` | previa §§7–15 | 13 |
| `core/validation/structural_validator.py` | `0667b4eec664717536ba390041a1e07d54b10f73` | previa §§7–15 | 21 |
| `core/validation/volumetric.py` | `d8bac7d11d48c496e298593c576995a74ab74032` | previa §§7–15 | 3 |

### A.2. Consumidores indexados no-test

La clasificación identifica rol, no ejecución; los propios se cruzan con A.1, los externos se contrastaron focalmente en §§7/15/17. Los sitios no resueltos del grafo no acreditan alcance dinámico.

| Path | Aristas | Clasificación |
|---|---:|---|
| `apps/benchmark/runners/gemini_runner.py` | 11 | Evaluación/testigo; no ruta objetivo |
| `apps/benchmark/runners/groq_runner.py` | 11 | Evaluación/testigo; no ruta objetivo |
| `apps/bootstrap/pipeline_factory.py` | 11 | Composición; distinguir roots y modalidades |
| `apps/bootstrap/provider_stack_factory.py` | 13 | Composición; distinguir roots y modalidades |
| `apps/cli/legacy_translate_async.py` | 7 | Histórico/alternativo; no reactivar |
| `apps/lab/pppr_offline_scope.py` | 3 | Evaluación/testigo; no ruta objetivo |
| `apps/llm_workers/__main__.py` | 11 | Histórico/alternativo; no reactivar |
| `apps/llm_workers/adapters.py` | 3 | Módulo propio; ver A.1 y contraste funcional |
| `apps/llm_workers/cache_provider.py` | 6 | Histórico/alternativo; no reactivar |
| `apps/llm_workers/dispatcher.py` | 7 | Histórico/alternativo; no reactivar |
| `apps/llm_workers/g3_admission.py` | 19 | Módulo propio; ver A.1 y contraste funcional |
| `apps/llm_workers/prompt_builder.py` | 11 | Módulo propio; ver A.1 y contraste funcional |
| `apps/llm_workers/rate_limiter.py` | 14 | Módulo propio; ver A.1 y contraste funcional |
| `apps/llm_workers/sync_bridge.py` | 9 | Módulo propio; ver A.1 y contraste funcional |
| `apps/ocr_router/__main__.py` | 2 | Frontera G3 / productor o consumidor efectivo |
| `core/chunking/chunker.py` | 9 | Módulo propio; ver A.1 y contraste funcional |
| `core/chunking/contextual_plan.py` | 5 | Módulo propio; ver A.1 y contraste funcional |
| `core/chunking/manifest_contract.py` | 9 | Módulo propio; ver A.1 y contraste funcional |
| `core/chunking/result_contract.py` | 10 | Módulo propio; ver A.1 y contraste funcional |
| `core/chunking/semantic_chunking.py` | 10 | Módulo propio; ver A.1 y contraste funcional |
| `core/context/context_resolver.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/context/dynamic_resolver.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/context/plan_context_contract.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/context/snapshot_contract.py` | 10 | Módulo propio; ver A.1 y contraste funcional |
| `core/finops/cost_observation.py` | 4 | Módulo propio; ver A.1 y contraste funcional |
| `core/finops/measurement.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/models.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/pipeline.py` | 24 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/strategies/markdown_leakage.py` | 3 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/strategies/meta_text_leakage.py` | 3 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/strategies/structural.py` | 5 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/telemetry.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/healing/testing_factories.py` | 3 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/canonicalizer.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/constraint_factory.py` | 8 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/dialects/openai_compatible.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/inference_identity.py` | 5 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/measurement_adapter.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/prompting/renderer.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/adapters/structural_bridge.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/ast/factory.py` | 4 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/ast/validators/strategy.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/ast/validators/structural.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/budget.py` | 5 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/estimators.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/factory.py` | 14 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/perimeter.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/pipeline.py` | 2 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/preservation.py` | 19 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/semantic.py` | 4 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/structural_validator.py` | 5 | Módulo propio; ver A.1 y contraste funcional |
| `core/validation/volumetric.py` | 1 | Módulo propio; ver A.1 y contraste funcional |
| `infra/db/context_snapshot_repo.py` | 3 | Frontera G3 / productor o consumidor efectivo |
| `infra/db/control_repo.py` | 5 | Frontera G3 / productor o consumidor efectivo |
| `infra/db/staged_publication.py` | 3 | Frontera G3 / productor o consumidor efectivo |
| `runtime/engine.py` | 8 | Frontera G3 / productor o consumidor efectivo |
| `tools/evaluation/benchmark_sync_bridge.py` | 17 | Evaluación/testigo; no ruta objetivo |
| `tools/evaluation/waste_t1_wrapper.py` | 8 | Evaluación/testigo; no ruta objetivo |
| `tools/pppr_effect_report.py` | 2 | Evaluación/testigo; no ruta objetivo |

### A.3. Consumidores de test indexados (sin ejecutar)

Lectura focal de testigos en §§15.6/17.8; el resto se identifica por path y aristas, no se afirma haber auditado cada aserción. Revisión de cobertura prospectiva global en 0.6/R5.1.

| Path | Aristas |
|---|---:|
| `tests/integration/test_b023_raster_image_pipeline.py` | 3 |
| `tests/integration/test_b025_math_visual_preservation.py` | 3 |
| `tests/integration/test_c3_t05_process_boundary.py` | 1 |
| `tests/integration/test_chunker_snapshot.py` | 8 |
| `tests/integration/test_e2e_walking_skeleton.py` | 13 |
| `tests/integration/test_embedding_smoke.py` | 3 |
| `tests/integration/test_g3_b1_policy_guardrails.py` | 7 |
| `tests/integration/test_g3_b2_sqlite_plan_contract.py` | 3 |
| `tests/integration/test_g3_b3_2_fenced_receipts.py` | 5 |
| `tests/integration/test_g3_b3_3a_staged_publication.py` | 6 |
| `tests/integration/test_g3_b3_3b_finalization.py` | 3 |
| `tests/integration/test_g3_b3_structured_result_contract.py` | 20 |
| `tests/integration/test_g3_b4_1_worker_coexistence.py` | 2 |
| `tests/integration/test_g3_b4_2_ocr_router_durable_plan.py` | 2 |
| `tests/integration/test_g3_b4_3a_engine_staging.py` | 74 |
| `tests/integration/test_g3_b4_3b_publication_recovery.py` | 1 |
| `tests/integration/test_g3_b4_7b_sqlite_quota_thread_owner.py` | 7 |
| `tests/integration/test_g3_b4_8_preserve_engine.py` | 1 |
| `tests/integration/test_g3_b4_9_reconciler_fencing.py` | 3 |
| `tests/integration/test_g3_chunk_identity_contract.py` | 14 |
| `tests/integration/test_healing_concurrency.py` | 12 |
| `tests/integration/test_healing_e2e_telemetry.py` | 4 |
| `tests/integration/test_pppr_g2_semantic_pdf_chain.py` | 1 |
| `tests/integration/test_real_e2e.py` | 11 |
| `tests/integration/test_translation_layer.py` | 13 |
| `tests/integration/test_translation_semantics.py` | 8 |
| `tests/integration/test_validation_integration.py` | 21 |
| `tests/integration/test_w06_g3_uncertain_effect_offline.py` | 20 |
| `tests/integration/test_w08_durable_context_boundary.py` | 6 |
| `tests/integration/test_w08_ocr_g3_context_wiring.py` | 18 |
| `tests/smoke/conftest.py` | 13 |
| `tests/smoke/test_invariants_smoke.py` | 2 |
| `tests/unit/test_adapters.py` | 24 |
| `tests/unit/test_b023_raster_asset_contract.py` | 1 |
| `tests/unit/test_cache_provider.py` | 6 |
| `tests/unit/test_context_resolver.py` | 1 |
| `tests/unit/test_dispatcher.py` | 8 |
| `tests/unit/test_dispatcher_validation.py` | 20 |
| `tests/unit/test_dynamic_context_resolver_live_update.py` | 22 |
| `tests/unit/test_healing_idempotency.py` | 23 |
| `tests/unit/test_healing_multi_failure_transaction.py` | 18 |
| `tests/unit/test_perimeter_validator.py` | 15 |
| `tests/unit/test_pppr_cost_observation.py` | 6 |
| `tests/unit/test_pppr_effect_observation.py` | 7 |
| `tests/unit/test_pppr_g2_generation_identity.py` | 2 |
| `tests/unit/test_pppr_g2_semantic_identity.py` | 1 |
| `tests/unit/test_pppr_groq_free_admission.py` | 32 |
| `tests/unit/test_pppr_groq_free_transport.py` | 7 |
| `tests/unit/test_preservation_validator.py` | 9 |
| `tests/unit/test_prompt_builder.py` | 14 |
| `tests/unit/test_rate_limiter.py` | 10 |
| `tests/unit/test_routing.py` | 4 |
| `tests/unit/test_semantic_chunker.py` | 6 |
| `tests/unit/test_semantic_validator.py` | 12 |
| `tests/unit/test_structural_healing.py` | 30 |
| `tests/unit/test_structural_validator.py` | 15 |
| `tests/unit/test_validation_pipeline.py` | 18 |
| `tests/unit/test_w08_g3_cache_barrier.py` | 1 |
| `tests/unit/test_w08_inference_identity_contract.py` | 11 |

**Control editorial:** 40/40 filas de evidencia previas preservadas literalmente, 14 nuevas, 54 IDs únicos. Se conserva el archivo original v0.2.0 como antecedente separado, SHA-256 `b2d09a56d9a90f545a58779943868c3fa9f1729fd19b69599e6b257258d3c867`. La versión de cierre no borra checkpoints intermedios.
