# HITO 0.4 — Runtime, persistencia y autoridad

## METADATA

**Estado:** FROZEN v1.0.1 (cierre forense local, incorporación documental autorizada; CI y merge sujetos a control independiente).
**Fecha de emisión:** 2026-12-03.
**Fecha de congelamiento:** 2026-12-03.
**Fase:** R5.0 — HITO 0.4, pipeline_professionalization.
**Tipo de artefacto:** Forensic Discovery / Flow Audit, con inventario y reconciliación de contratos operacionales.
**Naturaleza:** Read-only respecto del producto; no implementación, adopción ni decisión normativa.
**Baseline:** P = 80b238e887ebef61c440dd604779dce337746caf (PR100). main = 3aee1bc0a4c1d17f4c668b46fa28745436bd0648.
**Evidencia Forense Vinculante:** HITOs 0.1–0.3 integrados, PROJECT_SCOPE v2.1.0 APPROVED, ENGINEERING_PRINCIPLES, informe de investigación R0–R4.5, continuidad V7 y registros originales citados en el cuerpo; PPPR ADR Maestro y NADR03/04 como antecedentes contractuales y F18-01…05 en su revisión histórica. Módulos y blobs de P, grafo G y revisiones upstream identificados en el cuerpo.
**Mandato:** Determinar el runtime, la persistencia, la autoridad y las garantías recuperables que necesita el producto local, incluyendo perfiles simples/compuestos, qué responsabilidades existentes son reutilizables y qué discrepancias o incertidumbres requieren resolución posterior.
**Síntesis:** Se identifican cuatro brechas estructurales; es posible estudiar una topología y persistencia más simples sin perder las garantías existentes, pero todavía no se acredita una solución concreta.

## CHANGELOG

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0.0-FROZEN | 2026-12-03 | Cierre de tres incrementos (v0.1.0, v0.2.0, v1.0.0); 60 evidencias, 4 gaps, 16 hipótesis terminales. Se conserva el historial original en §10. |
| 1.0.1-FROZEN | 2026-12-03 | Regularización preintegración de metadata, resumen, método, categorías del alcance, índice de fuentes, triaje, pilares, matriz consolidada de gaps/DC y cierre conforme a metodología canónica §§3–4, 8–9. Se preservan literalmente las 60 filas E y todo el cuerpo de v1.0.0 salvo niveles de encabezado para anidarlo. No cambia ningún hallazgo, severidad, destino, disposición de hipótesis ni decisión de producto. |

## 1. RESUMEN EJECUTIVO

Se auditó el execution plane local, la autoridad recuperable y la persistencia: 46 módulos propios con lectura focal o constatación de vacío, consumidores de las rutas efectivas, esquemas SQL y Compose, contratos nativos de extracción y traducción y registros históricos de recursos. No es una certificación de ejecución real ni de calidad científica.

**Hallazgo central:**

> La ruta vigente posee mecanismos útiles de confirmación, fencing y recuperación, pero sus límites físicos, relojes, identidad de generación y autoridad entre entradas no acreditan el procesamiento local con perfiles seleccionables.

**Defectos dominantes confirmados estáticamente:**

- Admisión de host insuficiente para el runtime local (GAP-0.4-01; E-0.4-004/005).
- Incompatibilidad condicionada de plazos bajo sustitución directa y límites de cancelación/lifecycle (GAP-0.4-02; E-0.4-007/008/055/056).
- Asociación por fuente insuficiente para distinguir configuraciones efectivas (GAP-0.4-03; E-0.4-011…013/060).
- Exclusión de generaciones UNKNOWN no uniforme entre selectores daemon y entrada directa (GAP-0.4-04; E-0.4-049; recotejada en P antes de integración).

**Veredicto:** cierre forense favorable con límites, no resolución de los gaps. R5.1 deberá decidir cómo preservar capacidades al simplificar; 0.5 recibe la frontera de reconstrucción/publicación y 0.6 la viabilidad integral. No se acredita composición, topología, migración SQL, EXE, ciencia ni rendimiento.

## 2. LÍMITE EPISTEMOLÓGICO Y MÉTODO FORENSE

Se distingue observación de código, registro histórico, requerimiento normativo, disposición forense e hipótesis. No se realizaron ensayos, instalaciones ni cambios productivos. La información física del host, dependencias dinámicas, licencias completas y comportamiento prospectivo no verificables conservan sus destinos.

Método aplicado: cargar fuentes normativas y HITOs previos; recotejar baseline y grafo; inspeccionar código, consumidores, contratos nativos y registros disponibles; separar Observed/Required/Decision; registrar IDs estables; consolidar únicamente discrepancias demostradas; cerrar hipótesis con disposición terminal o declarar límites y destino; transferir candidatos a R5.1 sin resolverlos. El método es 1.2_METH_FOR_FORENSIC_HITOs.md v1.2.0 FROZEN, blob 8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4, subordinado a 1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md v1.3.0 FROZEN, blob 280871847dba0289cb7e1ef2ea7eaff11fb0c45d.

## 3. ALCANCE AUDITADO

| Categoría | Superficie | Estado |
|---|---|---|
| Auditado | core/execution/, infra/db/, runtime/ (46 módulos propios enumerados en cuerpo §§9.1, 14, 16.1) | 46/46 focal o vacío; no afirmar auditoría de toda función irrelevante |
| Auditado focal | CLI, OCR, engine, compiler, reconciler, bootstrap, factories, esquemas SQL, Compose, consumidores y contratos nativos | Rangos y blobs en cuerpo §§10, 14 y 18; tests sólo lectura declarada |
| Referenciado | HITOs previos, investigación R0–R4.5, PPPR/F18 históricos, callers del grafo no re-auditados | Evidencia heredada/indirecta; no nueva ejecución |
| No verificable | Dependencias dinámicas residuales, instalación/estado histórico real de SQLite, recursos host, liberación/cancelación física, compatibilidad y licencias | DQ-A/B/C/D y transferencias del cuerpo §18.3 |
| Fuera de scope | Reconstrucción científica integral, nueva campaña de modelos, implementación, empaquetado y pruebas prospectivas | 0.5, 0.6, R5.1–R5.5 según mandato |

## 4. FUENTES DE EVIDENCIA

| Clase | Fuente | Uso |
|---|---|---|
| Normativa | PROJECT_SCOPE, ENGINEERING_PRINCIPLES, metodologías canónicas (P) | Mandato y reglas; cuerpo §§1, 8 |
| Forense | HITOs 0.1–0.3, informe de investigación, continuidad V7 | Obligaciones y evidencia vinculante; cuerpo §§1.1, 10.2 |
| Runtime estático | Código, DDL, configuración y grafo G cotejado con P | Observaciones y censo; cuerpo §§9, 10.1, 14.1, 16.1, 18.1 |
| Histórica | F18 en H, PPPR, summaries privados con hashes y antecedentes | Reconciliación, no nueva autoridad ni certificación; cuerpo §§2, 8, 10.2, 16.5 |
| Forense upstream | Revisiones exactas M, D, E, L1, L2 | Lifecycle y APIs observados; cuerpo §§14.2, 18.2 |
| Contextual | Documentación primaria de SQLite, Windows, Docker, empaquetado y llama.cpp citada en el cuerpo | Capacidad documentada, no prueba del host ni adopción |
| Verificación estática | Tests existentes y CI histórico PR100 | Intención/testigos delimitados; no nueva ejecución ni extrapolación científica |

## 5. MAPA DE FLUJOS OBSERVADOS

CLI foreground: admisión → OCR → AST/plan/context snapshots → G3 claim/guard/inferencia o PRESERVE → receipt confirmado → proyección → finalización/avance FSM → G5 lease/compilación/artefacto privado/promoción. Daemon: selectores de generación → mismo engine, con exclusión UNKNOWN no presente uniformemente en entrada directa. Reconciler trata G3/G5 separadamente del replay legado; sweeper sólo mantenimiento físico. Véanse cuerpo §§4–6, 12.3–12.4 y 16.2–16.3.

## 6. INVENTARIO DE DIMENSIONES / COMPONENTES

Recursos y lifecycle (RAM/VRAM/disco, procesos, slots, dependencias), autoridad/causalidad (admisión, lease, cancelación, UNKNOWN), identidad (fuente, configuración, generación, intento), persistencia (confirmación, proyección, FSM, filesystem), composición por capacidades y distribución. Censo completo focal en cuerpo §§9, 14 y 16.1; matriz de alternativas y falsadores en §16.6. No se impone una DB por responsabilidad ni un proceso por modelo.

## 7. MATRIZ OBSERVED / REQUIRED / DECISION

Las filas del registro en §10 separan las tres columnas. Decision significa disposición forense/destino, no una decisión normativa nueva. La metodología sólo admite P0/P1/P2; la mención provisional a P3 del primer checkpoint del cuerpo no es una categoría aplicable (ninguna fila la usa). Recuento: 27 P1, 33 P2, 0 P0, sin reclasificar IDs. La clasificación se limita al mandato estático y no acredita producto.

## 10. REGISTRO DE EVIDENCIA FORENSE

**Cuerpo original preservado.** Para no romper referencias cruzadas, la numeración interna de los tres incrementos de v1.0.0 se conserva anidada aquí. Las referencias a §§ del cuerpo se entienden en esa numeración histórica. La estructura externa de v1.0.1 presenta el orden metodológico y las matrices finales sin duplicar ni reasignar filas. La cabecera y disposiciones de checkpoints internos son históricas; el cierre externo y la disposición final interna §18.4 prevalecen. Versión base local v1.0.0 SHA-256 811d5dc801a2f70bfd647c1dd28cdcbba33e044963359d9850c11dcb8a70ff52, blob e61e3cf576ebd710f525146f8bb9bb5bbfc0f8a7. Las 60 evidencias se localizan en cuerpo §§7, 13, 17.

### HITO 0.4 — Runtime, persistencia y autoridad

**Estado:** FROZEN v1.0.0 — cierre forense estático local con límites; pendiente revisión Board/owner e incorporación autorizada.  
**Fecha:** 2026-12-03 ART.  
**Iniciativa:** R5.0 / pipeline_professionalization.  
**Responsabilidad:** Staff Engineering; revisión y ratificación posterior Board/owner.  
**Baseline P:** `80b238e887ebef61c440dd604779dce337746caf` (`pipeline-professionalization`, PR100 MERGED).  
**Main:** `3aee1bc0a4c1d17f4c668b46fa28745436bd0648`, sin modificación.  
**Destino documental propuesto:** `docs/architecture/adr/pipeline_professionalization/00-foundation/HITO_0.4_RUNTIME_PERSISTENCIA_AUTORIDAD.md` (nombre propuesto, no creado en Git).  
**Naturaleza:** evidencia estática y recotejo de registros históricos, no medición nueva ni diseño.  
**Changelog:** v0.1.0 — baseline, obligaciones entrantes, censo focal, recursos y residencia por perfil, fronteras de ejecución y autoridad, custodia e identidad, primera matriz de persistencia/recuperación, hipótesis y candidatos. IDs estables de este HITO, no reutilizar numeración de F18 histórica.  
**Changelog v0.2.0:** añade §§12–15: persistencia mínima, consumidores, reconciler, Docker/EXE, lifecycle nativo, 18 evidencias adicionales, censo y preguntas residuales. No altera filas E-001…025; §§1–11 preservados como checkpoint de v0.1.0.

**Changelog v1.0.0:** añade §§16–18: 20 módulos residuales, lifecycle de fachadas y runtimes exactos, asimetría de autoridad y GAP-0.4-04, alternativas y matriz de fallos, 17 evidencias nuevas y cierre. §§1–15 y sus estados provisionales se conservan como historial; el dictamen §18.4 sucede a esos checkpoints.

### 1. Mandato y límites

El producto local monousuario EN→ES científico/técnico PDF→PDF, fiel y legible, no se convierte en un servicio distribuido por utilizar un proceso hijo o servidor local. La máquina objetivo es Windows 10 x64, Python 3.11.9, i5-10500H 6C/12T, RAM 32 GB, GTX 1650 Max-Q 4 GB, almacenamiento limitado. Sin compras, SaaS, cuotas, entrenamiento ni nueva campaña de selección. Los objetivos 2 h/40 páginas y 16 h/500 son orientativos de extremo a extremo, no presupuestos por etapa ni SLA acreditados. La decisión B con simplificación sustantiva C no obliga a conservar ni a sustituir toda la infraestructura histórica.

Autoridades: PROJECT_SCOPE v2.1.0 APPROVED (P, blob `3b4e597e7a61b3e91be98acb976ce50f98daaec2`); ENGINEERING_PRINCIPLES (P, `6f2a2733e9b028673504ec4a7f77e36d33944f84`); metodología forense v1.2.0 FROZEN (`8a4e3ef497a8f9df04e94bd2eeffc0e8f87c52a4`, §8 L826–871); continuidad V7, 02/06/07 y HITO 0.3 integrado. La copia PROJECT_SCOPE del proyecto no sustituye la versión canónica aprobada en Git. Se releyeron los principios del proyecto y su versión canónica; el grafo se cotejó con P. PR100 integrado 2026-12-03 18:01:20 ART, CI 3/3 exacto en `2fc2a1842ba8561f2ebdeea93b41aad6c046799a`, sin delta de archivos hasta P. Cero PR abiertos al consultar; eliminación de rama comunicada por owner, no recotejada independientemente aquí.

**Límite epistemológico:** se observa código de P y registros de ejecuciones previas, no un proceso actual del host ni su disco, drivers, RAM disponible, pesos, licencias o integraciones. Censo estático no prueba invocación, DI, procesos/HTTP, SQL ni ausencia de dependencias dinámicas. Los registros de campañas no sustituyen pruebas prospectivas. No se ejecutaron código del proyecto, tests, modelos, scripts de archivos privados ni instalaciones. Sin escritura Git, modificación de normas, adopción de perfiles, definición de DTO o ADR. No reabrir R1–R4.5, Gate6, DF01/DF02, D03 o E2. C-P02 NOT_RUN. No emitir nuevos juicios científicos sobre documentos.

#### 1.1 Obligaciones transferidas

| Origen | Obligación en 0.4 | Tratamiento en incremento 1 |
|---|---|---|
| DQ-0.1-D / E-0.1-009/010/014 | Custodia bytes fuente, límites de efectos y preparación, identidad entre admisión/archivo/persistencia | §5, E-011–014 |
| DC-0.2-F | Separar productor y configuración efectiva, identidad de contenido/artefacto/generación | §5, §6 |
| DC-0.2-G / DQ-0.2-D | Composición explícita de capacidades y una autoridad, no fallback; elegibilidad real | §3, §5; evidencia pendiente |
| DC-0.3-B | Presupuesto efectivo y segmentación, recursos físicos, planificación por perfil | §2–4 |
| DC-0.3-E / E-0.3-041–048/052/053 | Resultado nativo, terminación, guarda preefecto, identidad y entrega durable; reuse != KV != receipt | §4–6 |
| DQ-0.3-C | Viabilidad perfiles compuestos + traducción, linaje por unidad y compatibilidad no acreditada | §3; a 0.6/R5.1 sin adopción |

Los gaps de HITOs anteriores siguen intactos; no se cierran por recepción. HITO 0.5 recibirá publicación física/activos y anclas; 0.6 reconciliará viabilidad integral y ciencia. Los cambios normativos requieren R5.1, no este documento.

#### 1.2 Engineering principles como criterios de auditoría

| Principio | Aplicación, no diseño impuesto |
|---|---|
| Cero sesgo / calidad sobre velocidad | Contrastar evidencia positiva y negativa, no priorizar consumo o rendimiento si se pierde prosa/STEM; mantener prioridad condicionada, no nuevo ranking. |
| YAGNI | Retirar sólo con evidencia de inutilidad o sustitución de garantías; no exigir RPC, broker, replicas, servicio por modelo, scheduler distribuido, cache o DB por etapa por costumbre. |
| Hexagonal / functional core–imperative shell | Configuración, procesos, GPU, SQL, HTTP, cachés nativas, credenciales y espera pertenecen a infraestructura; el núcleo no debe poseer clientes o modelo residente. |
| Flat design / stateless components | No prescribir AST nuevo/antiguo; separar identidad y linaje de la topología operacional. Resolver por entrada explícita, sin memoria oculta del orquestador entre documentos. La sesión de inferencia es estado operacional legítimo de un adaptador con ciclo de vida explícito, no estado del dominio. |
| Explicit / OCP | Capacidad real, selección explícita, factoría/registro estático para variación acreditada; no interfaces universales que inventen bbox, confidence, tokenizer o idempotencia ni factorías especulativas. |
| DTO inmutables / cero silencios / trazabilidad | Diferenciar intención, intento, evidencia de ejecución y confirmación; no éxito de etapa a partir de log, timeout, retorno de servidor o mero archivo; no pérdida silenciosa ni sustitución de perfil. |

### 2. Recursos: unidad de observación correcta

#### 2.1 Identidades y evidencia histórica recotejada

Se mantienen E3 MinerU 4.2.0 Basic medium CPU ONNX, image_analysis=true, llm_aided=false, offline, txt para capa fiable y ocr D06 degradada; E1 MiniCPM selectivo SDK1.0.4 alternativa especializada; E0 acceso físico focal; E4 alternativa estructural reducida; E5 referencia ligera; E2 excluido. T2 Index-Translate 9B Q8_0 prioritario condicionado; T1 alternativa, T3 suspendido. No adopción de ninguna combinación. Evidencia de R4.5/D06 conforme informe canónico §§17.42–43, blob `24ded37200314c4d2c8eada4137c983f764d47de` (P); mediciones originales recuperadas V7 (anexo de hashes §10). D06 tiene capa digital corrupta y 3 páginas, no escaneo puro. Resultados no son muestras independientes de una población. Los summaries COMPLETE son operacionales, no dictamen científico.

| Perfil/caso | Tiempo supervisado (s) | Pico commit Job (GiB aprox.) | RAM física disponible mínima (GiB) | Headroom commit mínimo (GiB) | Disco libre mínimo (GiB) |
|---|---:|---:|---:|---:|---:|
| E3 txt D01 | 54.219 | 2.919 | 15.656 | 16.104 | 21.080 |
| E3 txt D14 | 49.078 | 3.044 | 15.679 | 16.063 | 21.080 |
| E1 selectivo D14 | 394.328 | 5.507 | 12.949 | 13.091 | 21.091 |
| E3 ocr D06 | 82.969 | 3.396 | 11.109 | 11.526 | 20.694 |
| E1 selectivo ocr D06 | 510.406 | 5.656 | 8.786 | 8.580 | 20.652 |
| E4 fullpage ocr D06 | 89.953 | 1.844 | 12.874 | 14.091 | 20.660 |
| E5 force ocr D06 | 12.219 | 0.755* | 16.699 | 17.845 | 20.067 |

* E5: pico conforme informe §17.42; esquema guard distinto, no afirmar misma clave raw. GiB = bytes / 2^30, redondeo descriptivo. No agregar tiempos de estratos distintos. Los mínimos de cada variable no necesariamente son simultáneos; el hardware, carga externa, fase y artefactos retenidos importan. D01 E1 exportación fallida histórica: no incorporar como COMPLETE comparable ni borrar su incidencia.

Inventario de entradas verificadas por summaries: E3 13 recursos suman 858,205,259 B; 119 versiones de paquetes declaradas; E1 8 entradas 2,214,839,154 B; 74 versiones declaradas. E1 incluye main GGUF, mmproj y draft; no suponer modelo único ni usar tamaño de sólo main como coste. E4 6 entradas 203,412,217 B, 84 versiones declaradas. Estos inventarios no representan tamaño de toda instalación ni lock reproducible íntegro. Reconciliar más adelante licencias, dependencias, cachés duplicadas y recursos de Tectonic; no borrar recursos ni declarar espacio recuperable.

T2 exacto: IndexTeam/Index-Translate-9B-GGUF rev `99b61b5438972ce145b1393da1591f9a864b9da8`, archivo `Index-Translate-9B.Q8_0.gguf`, 9,786,060,224 B (9.114 GiB), SHA256 `21c65d2f8402ee03cb90135b29d8b9eceba7d6ed4ef680c8fcede2def77b5184`; llama.cpp b12024 `ddf48f85c933c1f438212a02eb21e7b001d2d37d`, CPU 6 hilos, GPU0, ctx4096, slot1, greedy seed42, reserva2048, no context shift/cache_prompt. Plantilla y petición nativa según HITO0.3; no afirmar instTrans Q8 o concurrencia multi-slot acreditados. MiniCPM usó otro runtime b11901, no declarar binario intercambiable. No extrapolar configuración de investigación como política de producto.

R3.4 T2: testigo de traducción focal de tabla protegida, petición original 362.609 s y variante selectiva 4.812 s; tokens entrada 860→37, salida 832→9, 72 valores restaurados exactos. Esto no es comparativa de motores ni prueba integral. En summary de variante selectiva: sesión 48.922 s, carga 2.578 s, tokenización 0.031 s; Job pico 942,383,104 B (~0.878 GiB), RAM física disponible mínima 11,484,684,288 B (~10.696 GiB); antes 20,190,371,840 B y después 11,767,934,976 B. `own_server_stopped` true, returncode 0 de esa sesión, no garantía de recuperación inmediata de RAM ni de cancelación universal. No inferir fuga ni atribuir causalidad a mmap sin evidencia. La variante selectiva no elimina obligación de cobertura y asociaciones (T1 presentó falsador de asociación). R3.4 y las guardas de investigación no acreditan 40/500p; no sumar memoria de Job y tamaño GGUF como si ambos fuesen RAM privada.

#### 2.2 Dimensiones que deben reconciliarse

| Dimensión | Qué mide / no mide | Responsabilidad a acreditar |
|---|---|---|
| RAM física disponible del sistema | Presión agregada; no atribuye exclusivamente a un proveedor | Admitir y reevaluar antes de iniciar cargas costosas, incluir host/OS y otros procesos. |
| Commit usado/límite/headroom | Capacidad de memoria comprometida del sistema; no equivale a RAM libre | No confundir con Job peak; comprobar antes y durante transición. |
| PeakJobMemoryUsed Windows | Compromiso virtual agregado de procesos de un Job según API; no working set total ni VRAM | Correlacionar árbol propio, recursos compartidos y memoria mapeada; no presentar como consumo físico integral. |
| RSS/working set | Residencia en proceso; puede contar compartido | No sumar indiscriminadamente procesos; vigilar recursos no cubiertos. |
| VRAM/CPU/hilos | Backend real, offload, slots y competencia CPU | GPU0 es configuración histórica T2, no certificar offload; límites deben derivar de combinación y carga. |
| Disco | Binarios, pesos, nativos, logs, SQLite/WAL, caché, PDF/temporales, compilación | Reserva y crecimiento por fase/ejecución; detectar insuficiencia antes de perder evidencia. |
| KV/prompt cache | Estado de sesión de inferencia y prefill; no resultado durable | Slots, contexto, capacidad y limpieza nativos; no confundir con cache de traducciones o receipts. |
| Relojes | Carga, readiness, cola, tokenización, decode, descarga de sesión, escritura, recuperación | Etiquetar intervalos realmente observados, separar tiempos causales del proveedor. |

Referencias públicas consultadas para semántica, no ensayos: Microsoft `JOBOBJECT_EXTENDED_LIMIT_INFORMATION` https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information ; `PERFORMANCE_INFORMATION` https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-performance_information ; Memory Performance Information https://learn.microsoft.com/en-us/windows/win32/memory/memory-performance-information . Fuente llama.cpp exacta: https://github.com/ggml-org/llama.cpp/tree/ddf48f85c933c1f438212a02eb21e7b001d2d37d/tools/server . Ninguna referencia prueba la conducta de los binarios instalados en el host hoy. La guardia histórica de 6 GiB RAM/10 GiB disco (más márgenes específicos), 512 MiB commit, 17 GiB objetivo inicial operacional y tiempos por campaña tienen sujetos y excepciones propios. No convertirlos en defaults nuevos; no afirmar que todos se conservaron en todas las ejecuciones.

### 3. Perfiles compuestos: frontera operacional y científica

#### 3.1 Qué significa componer capacidades

Un perfil no es un identificador de proveedor ni una lista de procesos. Es una selección explícita de capacidades pertinentes, con sus versiones/configuraciones, elegibilidad, responsabilidades, dependencias, límites y resultados aceptables. La unidad de ejecución de un proveedor (página, región, documento o batch) no determina la unidad de autoridad documental ni la unidad lingüística. Pueden participar distintas capacidades siempre que la salida integrada mantenga una única autoridad lógica, sustentada en fuente física y nativos inmutables, cobertura y asociaciones verificadas. Una segunda extracción completa no es el comportamiento predeterminado ni un método de reparación por votación. No se exige que un proceso externo conozca IDs científicos, sólo que su adaptador vincule la evidencia verificable sin inventarla.

| Alternativa conceptual (no aprobada) | Beneficio que motivó examinarla | Restricción/condición operacional |
|---|---|---|
| E3 integrado txt/ocr + T2 | Contrato nativo rico, coste focal favorable, misma familia de recursos | Dos modalidades con admisión explícita; defecto OCR no se oculta por uso de misma familia; T2 no repara extracción. |
| E1 selectivo integral + T2 | Reconocimiento y selectividad focal | Coste multipágina alto; alternativa explícita, no fallback automático. |
| E3 integrado + capacidad focal E1 de reconocimiento regional + T2 | Potencial especialización en regiones que realmente la necesitan | Debe demostrarse elegibilidad, contrato nativo de región, preservación de prosa, correspondencia y asociación, coste añadido, no introducir reconocimiento duplicado por rutina. E3 ya pudo reconocer esa región; el trabajo repetido debe contabilizarse y justificarse, no presumirse ahorro. |
| Layout explícito → reconocedor regional asignado de antemano → T2 | Evitar reconocimiento innecesario | HITO0.2 no acreditó API pública MinerU que acepte layout externo arbitrario o sustituya reconocedor; no asumir que deshabilitar un paso produce salida equivalente, no forkar por defecto ni reconstruir extractor propio. |
| E0 lectura/recorte físico focal con extractor elegido | Evidencia fuente/anclaje sin duplicar autoridad textual | No usar como oráculo de OCR, no tratar igualdad de recorte como fidelidad semántica. |

La combinación E3/E1 no se da por adoptada. E4 como alternativa estructural conserva limitaciones. Dos extractores completos y adjudicación por LLM/confianza no constituyen candidato preferido. Los contratos de MinerU, DocVortex y MiniCPM detallados en HITO0.2 son evidencia previa congelada; la relectura exhaustiva de lifecycle nativo exacto queda pendiente en este HITO. No declarar que ya existe capacidad plug-and-play de componer todas las etapas. El espacio de combinaciones debe venir de perfiles acreditados, no producto cartesiano de adaptadores.

#### 3.2 Residencia y secuenciación

```text
Configuración explícita + fuente bajo custodia
   -> admisión por modalidad/capacidades + precondiciones de recursos
   -> extracción (una o más capacidades asignadas)
      -> evidencia nativa atribuible por etapa / verificación de correspondencia
      -> autoridad lógica aceptada + persistencia verificable
   -> planificación lingüística (unidades, contexto, protección, budget nativo)
   -> inferencia local + resultado vinculado a unidad e intento
      -> confirmación durable -> derivación/proyección
   -> reconstrucción y publicación autorizada (0.5)
```

El esquema expresa obligaciones de frontera, no un nuevo grafo de módulos, FSM, layout o scheduler. El ciclo de vida del proveedor (carga, disponibilidad, sesiones activas, limpieza/terminación comprobada) se mantiene separado del ciclo de vida documental. Comparar primero secuenciación por fases y uso de una residencia pesada a la vez como candidato conservador; no imponer una carga/descarga por página o petición ni asumir que un motor integrado necesita un único modelo. E3 posee múltiples componentes; E1 tiene proyector/draft y otros recursos. No exigir ejecutar E3/E1/T2 simultáneamente. Si se acredita solapamiento acotado útil, verificar pico agregado (RAM, commit, VRAM, CPU, buffers, disco), cuotas físicas y coste de coordinación. Paralelismo dentro del motor no equivale a documentos paralelos ni a slots disponibles; el host no es clúster. Nunca retener en memoria una colección de documentos/páginas sólo para evitar I/O sin evidencia de beneficio. Mantener una frontera común CLI/API/exe con recursos configurados y ownership explícito.

En D06 E3 82.969 s + E1 510.406 s = 593.375 s es sólo suma aritmética de dos ejecuciones completas separadas, no estimación validada, cota superior/inferior ni tiempo de perfil focal; no usar para aprobar/rechazar composición. La selección regional podría cambiar significativamente número de invocaciones, carga, transferencia y errores; verificar en fase posterior autorizada. Para eventual acreditación medir arranque, readiness, parse/recognize real, transferencias nativas, verificación/normalización, inferencia, unload/limpieza, persistencia y publicación; incluir coste de rechazos, cancelaciones, recuperación y reejecuciones autorizadas; no compensar defectos científicos con velocidad. Separar picos absolutos del host y del árbol, no sumar máximos no simultáneos.

### 4. Ruta efectiva: hallazgos sobre ejecución

La ruta foreground `apps/cli/pdf_product.py` reutiliza los adaptadores de OCR, G3 y G5. No equivale a la antigua ruta `build_pipeline` + `AsyncDispatcher` ni al worker `apps/llm_workers/__main__.py`. La existencia de clases de admisión/recuperación no acredita su conexión a G3. `apps/api/server.py` vacío en P; API/exe como frontera común es obligación de producto futura, no camino operativo acreditado.

#### 4.1 Admisión física vs autorización de efectos

En `core/execution/models.py` L83–104 el ExecutionEnvelope local fija 512 MiB RSS, 180 s y una tarea, sobre mediciones de proceso remoto/legado. `runtime/admission_mechanism.py` L13–55 decide ALLOW/HOLD/REJECT sólo con RSS comparado a límite/margen. `infra/os/resource_monitor.py` L1–29 consulta el proceso propio. El worker legado lo usa condicionalmente antes de claim (`apps/llm_workers/__main__.py` L212–233). La espera interruptible de `runtime/backpressure_mechanism.py` no acredita por sí misma cota de cola persistida o disco. En G3, `runtime/engine.py` L54/269–282/367–372 configura semáforo global **al proceso** y pool, ambos default4; reclama tarea antes del semáforo y no invoca esos monitores en `run_pipeline`. Preflight foreground comprueba raíz/inbox, DB y Tectonic (L41–75), no el envelope del host. No hay equivalencia de estas admisiones. El límite de slots del modelo no es el tamaño de pool Python. La restricción de proveedor remoto y API key/configuración hardcoded de G3 sigue como gap previo; el fake offline no es proveedor local T2.

Candidatos a preservar: decisión explícita antes del trabajo, no reservar indefinidamente recursos/autoridad para trabajo no admitido, propagación de presión, concurrencia verificable, trazabilidad; simplificar mecanismo comercial donde ya no aplique. No trasladar automáticamente el envelope histórico de 512 MiB o el default4 a perfiles residentes. La guarda durable preefecto debe mantenerse incluso si se elimina rate limiter comercial. La admisión de recursos y el permiso vigente de ejecutar tienen responsabilidades distintas: tener RAM no autoriza escribir un resultado de otro intento.

#### 4.2 Relojes incompatibles bajo sustitución directa

| Reloj observado | Valor actual | Anclaje P |
|---|---:|---|
| Espera del bridge por respuesta | 180 s default | `sync_bridge.py` L30–32, 129–138, 406–411 |
| Lease de tarea G3 | 300 s | `control_repo.py` L543–578 |
| Deadline monotónico devuelto por claim | 720 s | mismo L573 |
| Join de thread de bridge | 2 s | `sync_bridge.py` L79–82 |
| Watchdog legado por edad de documento | 3600 s | `runtime/recovery.py` L20–61 |

No sumar ni equiparar relojes. En `runtime/engine.py` se usa bridge sin sobreescribir su timeout (L140–147) y no se observa renovación en `run_pipeline` L154–468; el grafo sólo resuelve el caller legado `apps/llm_workers/__main__.py:118` para `renew_task_lease`, además de llamada de test no resuelta. No demuestra ausencia dinámica en todo el repositorio. El lease incluye espera de semáforo y preparación. `chunk_staging.py` revalida antes del proveedor; `control_repo.py` L447–470 requiere lease vigente al confirmar resultado. La ventana de lease, por tanto, no se mide sólo desde el primer token.

**Falsador condicional reproducible por comparación documental:** una solicitud T2 histórica de R3.4 tardó 362.609 s. Su duración es 182.609 s mayor al timeout actual y 62.609 s mayor al lease actual. Si esa solicitud se insertara directamente en G3 manteniendo estos contratos, sin renovar lease y con tiempo de espera equivalente, no podría retornar normalmente bajo el bridge y confirmarse dentro de la vigencia original. No hubo tal integración ni se observó ese fallo en P; es incompatibilidad de presupuestos y condiciones estáticas frente al testigo histórico, no tasa de fallos. No se resuelve sólo cambiando timeout, sin resolver admisión, ownership, cancelación y reintentos. No atribuir los 362.609 s a decode puro ni universalizar por chunk.

#### 4.3 Cancelación, shutdown y efectos inciertos

`SyncProviderBridge` crea loop/thread, `future.result`, `future.cancel`, stop y join acotado; no comprueba terminación del servidor/proceso externo al terminar join. Cancelar Future, vencer lease, recibir error HTTP o salir del cliente no demuestra no inicio, cancelación física ni rollback. `CoordinatedShutdownMechanism` reporta errores, pero no aporta por sí solo evidencia del árbol de procesos detenido. `run_pipeline` tiene cierres con `except Exception: pass` L455–460 y caminos de inicialización antes del try; no inferir una fuga observada, pero sí pérdida posible de visibilidad de fallo de cierre y no garantía universal de cleanup. Una sesión local gestionada podría obtener prueba más fuerte (proceso propio, readiness, salida, recursos liberados), no asumirla para SDK/servidor compartido. Un proceso ya muerto puede haber realizado el trabajo y escrito parte de la salida; no confundir efecto terminado con resultado aceptado durable. No matar procesos no propios por coincidencia de puerto/nombre. No adoptar supervisor adicional sin evaluar necesidad y mecanismos nativos.

La taxonomía operativa debe distinguir: no admitido/no iniciado demostrado, intento autorizado, en ejecución (si observable), recibido no confirmado, resultado confirmado, cancelación solicitada, cancelación física corroborada, fallo y desconocido. Son propiedades que pueden coexistir (p. ej. cancelado cliente + efecto desconocido), no estados nuevos prescriptivos. Un UNKNOWN local puede resolverse con evidencia de la sesión/artefacto y política explícita; no automáticamente por ausencia de factura o costo marginal monetario. Rehacer trabajo local consume tiempo/energía/recursos y puede alterar resultados; la seguridad de aplicación local no demuestra que la ejecución física ocurrió una vez. PRESERVE no llama proveedor y merece recuperación diferenciada.

### 5. Identidad, custodia y selección por perfil

#### 5.1 Hallazgo de frontera de generación

`OCRRouterDaemon._process_document` (L80–98) lee el PDF entero para SHA antes del try, consulta estado por `document_id`, y ante generación activa/terminada mueve la entrada como duplicado; parser recibe ruta después. No se demuestra que bytes hasheados y bytes usados para inferencia sean una instantánea física inmóvil frente a modificación de ruta ni que el read completo respete un envelope. El perfil documental heurístico se guarda por `document_id` antes de obtener `ast_hash` (L100–129). `SQLiteProfileStore` L33–40 define primary key por documento, digest por documento/layout/tipo L58–63; rechaza cambios no idénticos L138–177. Es una salvaguarda de **perfil inferido de documento**, no registro de configuración de extracción. No relajar rechazo para introducir una segunda fuente de verdad.

`FSMRepository.get_by_document_id` L141–160 elige última fila por `updated_at`, no por configuración efectiva. `run_admitted_pdf` L219–252 puede retornar un PDF existente si estado COMPLETED, antes de nueva extracción/traducción; el nombre `translated_{document_id}.pdf` no distingue perfil o intento (L176–187). El actual preflight no verifica perfil de salida solicitado; `ExtractionConfiguration` sólo posee provider_id y la factoría soporta PyMuPDF. No implica que un cambio de perfil haya sido ejecutado o que exista corrupción de una salida observada. Sí demuestra que no basta extender enum/factoría para que un usuario pueda elegir perfiles y ejecutar/reanudar sin ambigüedad. Si el mismo PDF se solicita con otra configuración explícita, identidad de fuente no demuestra identidad de procesamiento ni autoriza entregar salida previa. Resolver también cambio de traductor/plantilla/config, composición y versión. No prescribir soporte de resultados simultáneos, claves/tables adicionales o directorios de run sin evidencia de necesidad. DQ-0.1-D no resuelta por este primer contraste.

#### 5.2 Dimensiones de identidad (roles, no nuevos campos obligatorios)

| Rol | Qué debe quedar atribuible | Qué no debe sustituir |
|---|---|---|
| Fuente física | bytes admitidos y localización/evidencia recuperable | ruta mutable, nombre, resultado OCR |
| Configuración efectiva de extracción | capacidades/productores, identidad/versiones, parámetros que cambian resultado y referencias a evidencia por unidad | sólo enum o modalidad inferida |
| Evidencia nativa y física | artefactos originales, localizadores/fragmentos/regiones y dependencias; diferenciar ausencia de propiedad | hash de Markdown o perfil heurístico |
| Autoridad lógica aceptada | cobertura/orden/relaciones y procedencia de cada unidad, validación de composición | duplicación de AST por proveedor o resultado votado |
| Generación de traducción | HITO0.3: fuente, plan, contexto, prompt/tokenizer/modelo/config/contrato resultado | identidad de intento, mera etiqueta del modelo |
| Intento/ownership | autorización, correlación y vigencia, efecto observado, disposición | identidad científica, evidencia confirmada |
| Publicación | generación aceptada, resultado y destino físico verificados | archivo presente o estado solo |

Un cambio de runtime puede afectar reproducibilidad sin cambiar semántica objetivo; no toda dimensión operacional debe incorporarse al hash científico. Separar parámetros efectivos de generación de telemetría y de intentos. La misma representación semántica puede proceder de dos productores; igualdad de texto no acredita igualdad de custodia. El mismo productor/version puede tener configuraciones distintas. Guardar sólo evidencia necesaria y recuperable, no duplicar todos los bytes por intento sin justificación. Para compuestos, conservar vínculo de cada capacidad a la autoridad lógica final y distinguir los nativos de un candidato rechazado de resultados canónicos. Si un subpaso se interrumpe, recuperar sólo sobre la misma fuente/config y dependencias verificadas; no rellenar regiones con otro perfil implícitamente. El resultado parcial puede ser evidencia de diagnóstico no publicación conforme.

### 6. Persistencia y autoridad recuperable: primera matriz

La autoridad científica (contenido y linaje lógico) no equivale a autoridad de ejecución (quién puede efectuar/confirmar), ni a fuente autoritativa de resultado durable. Un proceso no se convierte en dueño científico por poseer un lease. La proyección, log y estado derivados no sustituyen las fuentes.

| Frontera observada P | Garantía recuperable bajo contrato observado | Límite/peligro de inferencia |
|---|---|---|
| `infra/db/connection.py` L20–103 | Resuelve rutas, valida ATTACH FSM, conexión thread-confined, WAL/NORMAL/busy timeout | No atomicidad entre archivos WAL ni inmunidad a power-loss; diferentes cwd/config pueden alterar ruta, revisar ownership/bootstrap. |
| OCR L143–190 | Registro AST + relectura; FSM initialize/transition; plan/tareas en cola; archivo al final | Distintos commits/efectos físicos, no transacción global. Profile save anterior a AST; ventanas de fallo por auditar. |
| `control_repo.py` L543–617 | Claim atómico con attempt id y lease; revalida owner/execution/expiry/plan/no receipt | Vencimiento no detiene I/O en vuelo. No aplica como permiso general de carga de modelos u OCR. |
| `chunk_staging.py` L33–148 | Identidad unidad/tarea/lease; recheck tras semáforo; guarda final tras espera de cuota; audit de admisión separado | No acredita autorización física del host; no perder guarda al adaptar proveedor local. |
| `control_repo.py` L219–246,347–471 | `BEGIN IMMEDIATE` si dueño; SAVEPOINT si tx externa; receipt validado + CAS RESULT_STAGED en misma tx local; replay idéntico | Retorno de nested scope no es commit externo; llegada de respuesta no es confirmación; hash/sintaxis no fidelidad. |
| `mark_g3_proven_no_start` L619–652 | Retry acotado sólo si caller prueba que no empezó; CAS de owner/attempt; no destruye receipt | Lease vencido o timeout no son pruebas de no-start. |
| `mark_g3_external_unknown` L715–745 / recover L867–928 | Retiene intento, cuarentena; recovery fenced por snapshot, líder/epoch, FSM y ausencia receipt; PRESERVE demostrado se reencola, resto UNKNOWN | No reejecutar automáticamente ni asumir duplicado; revisar operador/disposición/alcance del reconciler real. |
| `staged_publication.py` L124–240 | Valida receipts, materializa todas proyecciones y marca publicación en tx propia; verifica replay; finalize exige publicación commit y estados uniformes | No escribe event.db ni llama proveedor; no equiparar con journal legado universal. |
| `publication_pipeline.py` L20–69 | materialized commit → finalize cola → FSM CAS; puede retomar con receipts | No atomicidad cross-DB; no publicación PDF final. `run_pipeline` L237–249 puede entrar recovery-only antes de crear proveedor. |
| `fsm_repository.py` L24–75 | SAVEPOINT, CAS current_state/version | No autoridad sobre procesos ni garantía de todas las dependencias; transacción caller conserva ownership. |
| `runtime/recovery.py` L20–61 | Watchdog histórico por edad, CAS a STALLED | Edad no prueba ausencia de progreso o muerte; ruta activa no acreditada. |
| `runtime/sweeper.py` L1–61 | Mantenimiento físico WAL checkpoint, no modifica FSM lógica; advierte ausencia/busy | No equiparar con watchdog antiguo; no afirmar todos los entrypoints usan uno solo sin censo. |
| `runtime/resumer.py` L18–51 | Resume estado suspendido por CAS | No acredita disposición UNKNOWN, re-admisión de recurso ni resolución de generación. |

#### 6.1 Ventanas de caída y requisitos, no pruebas nuevas

| Ventana | Qué se conserva si está confirmado | Resultado a exigir, pendiente de validación integral |
|---|---|---|
| Tras custodia, antes de extracción | Fuente, config y permiso atribuibles si persistidos | No perder/duplicar entrada; no reidentificar otra fuente. |
| Tras nativo de capacidad A, antes de B | Evidencia A sólo si confirmada | Retomar A compatible o diagnóstico; B asignada explícitamente; no fusionar salida incompatible. |
| Tras resultado OCR, antes de plan/cola/FSM | N/AST/profile según commits realmente realizados | Reconciliar sin sobrescritura de autoridad; no presumir que todos se grabaron. |
| Tras claim, antes de efecto | Intento durable | Reintento sólo si no-start demostrable; caída sola no lo prueba. |
| Durante proveedor o respuesta aún sin receipt | Intento y posible evidencia externa | UNKNOWN por defecto si no hay prueba suficiente; resolución explícita y trazable. |
| Tras receipt, antes de proyección | Resultado confirmado y vínculo | Materializar sin nueva inferencia. |
| Tras proyección, antes de finalizar cola/FSM | Evidencias de publicación y receipts | Revalidar/reaplicar idempotentemente; no repetir modelo por ausencia de ack. |
| Durante compilación/publicación | Depende del contrato G5 y artefacto físico | Transferir a 0.5, auditar leases, publicación y evidencia de bytes. |

WAL+NORMAL y SAVEPOINT deben analizarse conforme al modelo de fallos: proceso/servicio, no promesa frente a apagón o disco averiado. Atomicidad, durabilidad, idempotencia, recuperabilidad, exclusividad de autoridad y conformidad científica son propiedades diferentes. El control-plane histórico no se conserva como mandato de múltiples DB, CQRS o servicios; tampoco se elimina sin identificar quién es autoridad de cada hecho, cómo se confirma y cómo se recupera la derivación. No hacer persistencia de toda operación en un journal genérico si no resuelve una necesidad actual. El cierre de HITO requiere estudiar bootstrap/migraciones, esquema, registry y archive, reconciler, G3 load/verify, G5 handoff y acceso legado, consumidores y tests existentes (lectura estática), no convertir esta matriz en certificación.

### 7. Registro de evidencias estable — incremento 1

Clasificación provisional P1 alto / P2 medio / P3 bajo o evidencia positiva contextual. Severidad sobre exposición arquitectónica, no frecuencia observada. O=Observed, R=Required, D=Decision/disposición forense, no diseño aprobado. Anclajes de código en P; §10 conserva blobs. Las filas se preservarán en incrementos sucesivos; una precisión adicional no renumera ni borra antecedente.

| ID | Sev. | Observed | Required | Decision / destino |
|---|---|---|---|---|
| E-0.4-001 | P2 | Grafo G→P sin cambios Python productivos; 610 analizados, 8869 no resueltos, 1405 dinámicos | Censo y recotejo directo de consumidores; no inferir runtime | §9 residual; DC-0.4-E |
| E-0.4-002 | P1 | E3/E1 D06 perfiles/consumos distintos, T2 GGUF9.114GiB; registros §2 | Envelope de combinación, no sólo peso o RAM nominal | GAP-01/DC-A/B |
| E-0.4-003 | P2 | R3.4 sesión/Job/RAM difieren, guardas y mínimos históricos | Unidades separadas, muestras atribuibles; no suma de picos | DC-A/DQ-A |
| E-0.4-004 | P1 | G3 engine L54/269–282/367–372 pool/sem default4 y claim antes de espera | Acotamiento real, permiso y recursos antes de efecto | GAP-01/02, DC-A/C |
| E-0.4-005 | P1 | Envelope512MiB/180s/1 (models L83–104), monitor self RSS, worker legado condicional L212–233; no conexión G3 observada | Admisión de host y por proveedor/capacidad | GAP-01/DC-A |
| E-0.4-006 | P2 | Backpressure espera, SQLite cola citada como buffer; cota disco no demostrada | Presión verificable; no retener recursos por rechazo | DC-A/E |
| E-0.4-007 | P1 | Timeout180s/lease300s/deadline720s; T2 testigo362.609s; G3 no renueva observado | Compatibilidad presupuestos y ciclo de vida real | GAP-02/DC-C; condicional no fallo ejecutado |
| E-0.4-008 | P1 | Future cancel, join2s, stop de loop no prueba terminación física | Diferenciar cancelación solicitada/confirmada y efecto incierto | GAP-02/DC-C |
| E-0.4-009 | P2 | Shutdown report legado, engine cierres `pass` L455–460 y setup previo al try | Cleanup observable y ownership explícito | DC-B/C; no fuga observada |
| E-0.4-010 | P1 | Config actual provider_id, sólo PyMuPDF; G3 Groq hardcode y fake offline; preflight sin envelope | Selección efectiva de capacidades/modelo acreditado, una ruta local | GAP-01/03; 0.1/0.3 gaps intactos |
| E-0.4-011 | P1 | OCR hash f.read previo try, parser por ruta después, archivo posterior | Custodia de mismos bytes, errores y tamaño/preparación acotados | GAP-03/DC-D; DQ-0.1-D |
| E-0.4-012 | P1 | FSM por doc_id última fecha, duplicate skip, CLI COMPLETED reutiliza PDF por doc_id | Generación seleccionada inequívoca; no devolver salida de perfil distinto | GAP-03/DC-D |
| E-0.4-013 | P1 | ProfileStore doc_id PK, layout/tipo digest, replay conflict; no identidad de perfil efectivo | No confundir inferido con selección; no sobrescribir | GAP-03/DC-D |
| E-0.4-014 | P2 | AST registrado/releído, FSM y cola separados, archive después | Reconciliar pasos recuperables, no transacción global ficticia | DC-D/E, DQ-C |
| E-0.4-015 | P2 | G3 claim durable owner/attempt/expiry y preefecto recheck tras espera | Preservar autoridad aunque se simplifiquen cuotas | DC-C/E |
| E-0.4-016 | P1 | Receipt + CAS staged en una tx; nested SAVEPOINT no commit final | Confirmación durable distinta de respuesta y proyección | DC-E, capacidad valiosa a preservar |
| E-0.4-017 | P1 | UNKNOWN fenced, no-start prueba caller, PRESERVE sin I/O/requeue distinguible | No reejecución automática bajo incertidumbre | DC-C/E; sujeto local a analizar |
| E-0.4-018 | P2 | Proyección→finalize→FSM; recovery-only antes de proveedor | Replay sin reinferencia, verificar fuente y configuración | DC-E |
| E-0.4-019 | P2 | WAL/NORMAL, ATTACH, thread confinement | Modelo de fallos y autoridad transaccional explícitos | DC-E; no power-loss/global |
| E-0.4-020 | P2 | Watchdog edad3600 vs sweeper mantenimiento físico; resumer CAS | No confundir edad con prueba de muerte; localizar consumers | DQ-C/DC-C/E |
| E-0.4-021 | P1 | E3/E1 contratos/regiones distintos, API pública E3 no acreditada para sustitución arbitraria (0.2) | Composición elegible y atribuible, sin ensemble rutinario | DC-B/D, DQ-B/D |
| E-0.4-022 | P2 | E3 13 recursos, E1 8 incluyendo main/mmproj/draft; b11901 ≠ b12024 | Lifecycle exacto, no compartir implícitamente modelos/binarios | DC-B/DQ-B |
| E-0.4-023 | P2 | Foreground usa adaptadores secuenciales OCR→G3→G5, API vacía; otros entrypoints existen | Una ruta productiva, no inferir exclusividad global | DC-B/E, R5.1/R5.4 |
| E-0.4-024 | P2 | R3.4 reducción selectiva 72 valores preservados, no end-to-end | Evitar trabajo innecesario preservando ciencia; medir por capacidad | DC-A/B; 0.6 |
| E-0.4-025 | P2 | F18 histórica distingue bounded execution, autoridad preefecto, confirmación y observabilidad | Preservar invariantes o justificar sucesión, no infraestructura por inercia | §8/R5.1 |

#### 7.1 Gaps demostrados en frontera; alcance provisional del incremento

| GAP | Sev. | Observed vs Required | Evidencias | Fase destino |
|---|---|---|---|---|
| GAP-0.4-01 | P1 | Ruta actual G3 no consume admission física legado; RSS/semáforo insuficientes para perfiles locales, host no admitido de forma integral. Scope §3–4 exige operación acotada y perfiles compatibles. | E-002–006,010,022 | R5.1 contrato; R5.2 implementación autorizada; 0.6/R5.3 acreditación |
| GAP-0.4-02 | P1 | Sustitución directa de inferencia histórica por local incompatible con relojes/ownership/cancelación actuales en testigo observado; ausencia de prueba de terminación física. Scope exige recuperable y sin duplicación de autoridad; F18-02/03 antecedente. | E-004,007–009,015–017 | R5.1 lifecycle, R5.2/R5.3 |
| GAP-0.4-03 | P1 | Lookup/skip/publicación por fuente y perfil inferido no distinguen selección de generación efectiva; custodia de bytes y configuración no acreditada. Scope §2 exige perfiles seleccionables y una autoridad trazable. | E-010–014,021 | R5.1; 0.5 frontera publicación, 0.6 viabilidad, R5.2/R5.3 |

No nuevos gaps por meras preferencias (p. ej. múltiples DB, asyncio o proceso separado); la discrepancia debe vincularse a contrato vigente. No reabrir GAP-0.1-01 modalidad, GAP-0.2-01/02 representación ni GAP-0.3-01/02 semántica: se recibe su consecuencia operacional, no se reasigna el origen. Severidades podrán precisarse con evidencia adicional sin renumerar. No afirmar tasa de fallo o incumplimiento retrospectivo de un producto aún no adoptado.

#### 7.2 Decision candidates (no decisiones tomadas)

| ID | Cuestión | Restricciones no compensatorias |
|---|---|---|
| DC-0.4-A | Contrato de recursos/admisión y presión por capacidad, fase y combinación | Host agregado, coste real, no defaults históricos ni recursos inventados, presupuesto nativo. |
| DC-0.4-B | Topología y lifecycle de perfiles integrados/compuestos; serial, residencia, batches/solapamiento acotado | Una ruta/autoridad, APIs efectivas, sin pipeline paralelo por proveedor, no ensemble, propiedad de recursos. |
| DC-0.4-C | Relojes, permisos, cancelación y resolución de incertidumbre | No confundir cliente/servidor, preefecto y confirmación, no reintento ciego; recuperación diferenciada de PRESERVE. |
| DC-0.4-D | Custodia e identidad efectiva de selección/resultado, dependencia y configuración | Fuente inmutable; roles de identidad diferenciados; no imponer nuevas claves/tablas si identidades existentes bastan. |
| DC-0.4-E | Persistencia/reconciliación y mínima topología suficiente | Conservar confirmación, fencing, replay, atomicidad local, proyecciones reconstruibles, no prometer exactamente una ejecución física. |

#### 7.3 Deferred questions y estado de hipótesis

| DQ | Estado | Motivo / destino |
|---|---|---|
| DQ-0.4-A | NO VERIFICABLE experimentalmente | Envelope real por fases/solapamiento/host actual, recuperación de RAM, disco total, tiempos 40/500p; 0.6/R5.3, no nuevas ejecuciones ahora. |
| DQ-0.4-B | ABIERTA | Relectura lifecycle exacto MinerU/DocVortex, MiniCPM/llama.cpp; dependencias/modelos, init/health/stop, slots, error/cancelación y recursos del SDK. Incremento siguiente; licencias/host prospectivas a 0.6. |
| DQ-0.4-C | ABIERTA | Censo residual y callers, bootstrap/registry/ownership/reconciler/legacy/entrypoints, contratos de pruebas existentes; incremento siguiente. |
| DQ-0.4-D | NO VERIFICABLE experimentalmente | Compatibilidad y beneficio de composición focal, coste y utilidad científica; DQ-0.2-D/DQ-0.3-C a 0.6/R5.1, no campaña nueva. |
| DQ-0.4-E | DIFERIDA | G5 lease/publicación física y generación atribuible, handoff a 0.5; auditar frontera de ejecución en 0.4. |

| H | Hipótesis | Estado | Evidencia |
|---|---|---|---|
| H-0.4-A | Envelope legado gobierna automáticamente G3 | RECHAZADA | E-004–006 |
| H-0.4-B | Basta cambiar provider y conservar relojes | RECHAZADA | E-007 condicional, E-008 |
| H-0.4-C | Cancelar Future o vencer lease prueba efecto no iniciado | RECHAZADA | E-008/017 |
| H-0.4-D | Receipt confirmado permite retomar G3 sin proveedor en frontera observada | CONFIRMADA estáticamente | E-016/018; no ejecución nueva |
| H-0.4-E | doc_id basta para distinguir perfiles seleccionados | RECHAZADA | E-011–013 |
| H-0.4-F | Componer capacidades implica dos extracciones completas o dos autoridades | RECHAZADA como necesidad conceptual | §3/5, E-021; capacidad real no acreditada |
| H-0.4-G | Composición E3/E1 focal resulta viable en host y reduce coste o errores | NO VERIFICABLE | DQ-D, evidencia no ejecutada |
| H-0.4-H | Puede simplificarse la topología manteniendo las garantías necesarias | ABIERTA | DC-E, residual consumidores/recuperación |
| H-0.4-I | Modelo residente/SDK se puede cancelar, descargar y reusar con garantías verificables | ABIERTA | DQ-B; sujeto exacto por proveedor |
| H-0.4-J | WAL+NORMAL acredita transacción global/power-loss | RECHAZADA | E-019/F18-04 |

### 8. Reconciliación normativa histórica

Las siguientes normas fueron retiradas del árbol activo por PR98; se consultan en H=`54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`. Su retiro documental no equivale a abolición de invariantes ni obliga a revivir fase18.3 o infraestructura histórica. Los IDs históricos de evidencia/gaps no se mezclan con los presentes. PROJECT_SCOPE y metodología vigentes gobiernan el mandato; R5.1 resolverá sucesión explícita.

| Norma / blob H | Contenido reconsultado | Consecuencia |
|---|---|---|
| NADR-F18-01 v1.0.3 FROZEN `dbf6ff8e0e21a081a2f2acab91c44caf0878484a` | metadata L1–30; aislamiento identidad científica/operación | Releer reglas exactas en siguiente incremento; no introducir política operacional como hash científico por defecto. |
| NADR-F18-02 v1.0.1 FROZEN `5c5f84afb8ff55be0214b0b4ad1cc5a11e83b9d9` | L45–58 y L95–156: nodo único, bounded admission/cancelación/visibilidad, sin mecanismo concreto impuesto | DC-A/B/C; no resucitar distribuido ni adoptar 512MiB/default4. |
| NADR-F18-03 `8d5019d63a372994c7b1c9717ecfe4723b18ad13` | L104–143: autoridad persistida preefecto, no-start/confirmado/unknown, escalamiento y autorización excepcional | DC-C/E. Mantener incertidumbre de referencia v1.2.0 vs documento v1.1.0 ya señalada en 0.3; no inventar sucesión. |
| NADR-F18-04 `dc179a68cb2bba6a1ea5eec5877dfe254f98f021` | L108–137: WAL/NORMAL, modelo de fallos excluye power-loss/almacenamiento, propiedades separadas, reconstrucción | DC-E; modelo nuevo requiere gobernanza, no inferir transacción global. |
| NADR-F18-05 `185bea059b551a568e362dc3456d0cc8bd2e2152` | L113–162: intentos vs duplicación externa, ventanas, cobertura, evidencia/telemetría y excepción | Coste financiero remoto no aplicable como cuota local; medir desperdicio físico/tiempo sin inventar cero ni imponer infraestructura. |

El G3 vigente posee receipts en queue.db, no debe imponerse event.db como autoridad universal por antecedentes. La granularidad de checkpoint dependerá de capacidades nativas, necesidad de recuperación y evidencia de coste; no todos los pasos requieren persistencia duplicada. Conservar la capacidad de auditar decisiones, no todos los logs indefinidamente por costumbre.

### 9. Cobertura, censo y próximo incremento

El grafo se extrajo de `grafo_ruta.rar` (graph_inventory.json y derivados) sin ejecutar scripts. G=`8abc38cfae526fd5b748ab985d53d1807d2304d6`; 610 módulos parseados de 610, 0 errores, 5121 definiciones, 7595 aristas resueltas globales, 8869 llamadas sin resolver, 1405 sitios dinámicos, 69 declaraciones de entrypoints. Worktree histórico informa un PDF traducido eliminado. Comparación Git G→P: documentación/CI y eliminación de test de enforcement; sin cambio de módulos Python productivos reportado. No afirmar que todo el árbol o todos los tests son idénticos. `PIPELINE_GRAPH.md` se usa como antecedente; censo reproducible en JSON adjunto. Cobertura de este primer incremento: rutas propias de runtime, core/execution e infra/db; colaboradores externos se abren según frontera. Censo de módulos no equivale a auditoría de todos los símbolos ni todos los consumidores. Las filas pendientes no se ocultan como NO VERIFICABLE para cerrar prematuramente. §8 de metodología exige todos los módulos del alcance auditados o justificadamente no verificables y cero hipótesis abiertas; aún no se cumple.

#### 9.1 Censo focal reproducible

46 módulos propios; 16 con lectura focal directa en este incremento, 30 pendientes de primera lectura focal. Los leídos parcialmente conservan residual de funciones y callers. Aristas resueltas hacia prefijos runtime., core.execution., infra.db.: 948, en 100 rutas caller (52 no-test / 370 aristas; 48 tests / 578 aristas). Incluye callers internos. No ejecutar tests ni acreditar cumplimiento por su existencia.

| Módulo | Estado |
|---|---|
| `core/execution/__init__.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/admission.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/backpressure.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/cancellation.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/constants.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/context_boundaries.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/coordination.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/effect_guard.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/event_log.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/exceptions.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/handlers.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/invariants.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/job_model.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/models.py` | L1–104, envelope |
| `core/execution/ports.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/semantic_classification.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/shutdown.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/state.py` | PENDIENTE — lectura focal siguiente incremento |
| `core/execution/visibility.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/__init__.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/assembly_recovery.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/bootstrap.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/connection.py` | L1–103, WAL/rutas/ATTACH |
| `infra/db/context_snapshot_repo.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/control_repo.py` | L219–246,347–472,543–747,782–930, tx/lease/receipt; resto pendiente |
| `infra/db/document_repository.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/event_repo.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/fsm_repository.py` | L1–160, CAS/lookup |
| `infra/db/local_volume_bootstrap.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/materialized_repo.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/profile_store.py` | L30–190, PK/digest/replay |
| `infra/db/staged_publication.py` | L124–240, publish/finalize parcial; resto pendiente |
| `infra/db/system_repo.py` | PENDIENTE — lectura focal siguiente incremento |
| `infra/db/volume_ownership.py` | PENDIENTE — lectura focal siguiente incremento |
| `runtime/__init__.py` | PENDIENTE — lectura focal siguiente incremento |
| `runtime/admission_mechanism.py` | L13–55, RSS |
| `runtime/backpressure_mechanism.py` | L13–47, espera |
| `runtime/chunk_staging.py` | L1–148, preefecto/stage |
| `runtime/coordinated_shutdown.py` | L16–91, reporte |
| `runtime/engine.py` | L1–520, ruta efectiva |
| `runtime/operational_visibility.py` | PENDIENTE — lectura focal siguiente incremento |
| `runtime/publication_pipeline.py` | L1–69, barrera durable |
| `runtime/recovery.py` | L13–61, edad |
| `runtime/resumer.py` | L11–51, CAS |
| `runtime/settings.py` | L1–32, flags/config; wiring pendiente |
| `runtime/sweeper.py` | L1–61, mantenimiento físico |

#### 9.2 Callers resueltos no-test (inventario; no afirmar uso efectivo)

| Ruta | Aristas |
|---|---:|
| `apps/bootstrap/pipeline_factory.py` | 7 |
| `apps/bootstrap/provider_stack_factory.py` | 2 |
| `apps/cli/legacy_translate_async.py` | 1 |
| `apps/cli/main.py` | 7 |
| `apps/cli/pdf_product.py` | 23 |
| `apps/compiler/__main__.py` | 20 |
| `apps/daemons/chaos_runner.py` | 5 |
| `apps/daemons/reconciler.py` | 15 |
| `apps/lab/convergence_db_bootstrap.py` | 1 |
| `apps/lab/pppr_offline_scope.py` | 9 |
| `apps/llm_workers/__main__.py` | 30 |
| `apps/llm_workers/adapters.py` | 12 |
| `apps/llm_workers/g3_admission.py` | 4 |
| `apps/llm_workers/groq_free_transport.py` | 4 |
| `apps/llm_workers/rate_limiter.py` | 2 |
| `apps/llm_workers/sync_bridge.py` | 10 |
| `apps/ocr_router/__main__.py` | 10 |
| `core/compiler/assembler.py` | 1 |
| `core/execution/cancellation.py` | 2 |
| `core/execution/context_boundaries.py` | 6 |
| `core/execution/effect_guard.py` | 10 |
| `core/execution/handlers.py` | 6 |
| `core/execution/state.py` | 1 |
| `core/pipeline/state_store.py` | 1 |
| `core/prompting/dialects/openai_compatible.py` | 4 |
| `core/resilience/circuit_breaker.py` | 4 |
| `core/validation/structural_validator.py` | 9 |
| `infra/adapters/pdf_parser.py` | 3 |
| `infra/db/assembly_recovery.py` | 6 |
| `infra/db/bootstrap.py` | 2 |
| `infra/db/connection.py` | 7 |
| `infra/db/context_snapshot_repo.py` | 2 |
| `infra/db/control_repo.py` | 41 |
| `infra/db/document_repository.py` | 1 |
| `infra/db/event_repo.py` | 2 |
| `infra/db/fsm_repository.py` | 5 |
| `infra/db/local_volume_bootstrap.py` | 4 |
| `infra/db/materialized_repo.py` | 3 |
| `infra/db/profile_store.py` | 8 |
| `infra/db/staged_publication.py` | 7 |
| `infra/extraction/providers/pymupdf_provider.py` | 1 |
| `infra/os/resource_monitor.py` | 1 |
| `infra/resilience/thread_owned_sqlite_rate_limit_store.py` | 1 |
| `runtime/admission_mechanism.py` | 3 |
| `runtime/chunk_staging.py` | 3 |
| `runtime/coordinated_shutdown.py` | 1 |
| `runtime/engine.py` | 31 |
| `runtime/publication_pipeline.py` | 4 |
| `runtime/recovery.py` | 9 |
| `runtime/resumer.py` | 6 |
| `runtime/sweeper.py` | 8 |
| `tools/evaluation/waste_t1_wrapper.py` | 5 |

#### 9.3 Callers test (inventario; no leídos exhaustivamente ni ejecutados)

| Ruta | Aristas |
|---|---:|
| `tests/helpers/bootstrap_translation_golden.py` | 5 |
| `tests/integration/test_c3_t05_process_boundary.py` | 8 |
| `tests/integration/test_g3_b2_sqlite_plan_contract.py` | 25 |
| `tests/integration/test_g3_b3_2_fenced_receipts.py` | 33 |
| `tests/integration/test_g3_b3_3a_staged_publication.py` | 31 |
| `tests/integration/test_g3_b3_3b_finalization.py` | 34 |
| `tests/integration/test_g3_b4_1_worker_coexistence.py` | 8 |
| `tests/integration/test_g3_b4_2_ocr_router_durable_plan.py` | 6 |
| `tests/integration/test_g3_b4_3a_engine_staging.py` | 29 |
| `tests/integration/test_g3_b4_3b_publication_recovery.py` | 12 |
| `tests/integration/test_g3_b4_4_profile_projection_assembly.py` | 36 |
| `tests/integration/test_g3_b4_8_preserve_engine.py` | 3 |
| `tests/integration/test_g3_b4_9_reconciler_fencing.py` | 9 |
| `tests/integration/test_g3_wal_stage_write_scope.py` | 7 |
| `tests/integration/test_g5_assembler_lease_recovery.py` | 51 |
| `tests/integration/test_g5_assembler_worker_integration.py` | 5 |
| `tests/integration/test_pdf_pdf_fsm_transaction_ownership.py` | 8 |
| `tests/integration/test_pdf_pdf_sqlite_contracts.py` | 22 |
| `tests/integration/test_pdf_pdf_sqlite_g2_guardrails.py` | 33 |
| `tests/integration/test_pipeline_orchestration.py` | 3 |
| `tests/integration/test_pppr_g4_physical_pdf.py` | 2 |
| `tests/integration/test_pppr_g5_recovery_integration.py` | 19 |
| `tests/integration/test_pppr_g5_sweeper_maintenance.py` | 3 |
| `tests/integration/test_real_e2e.py` | 3 |
| `tests/integration/test_recovery_flow.py` | 19 |
| `tests/integration/test_translation_semantics.py` | 3 |
| `tests/integration/test_translation_structure.py` | 3 |
| `tests/integration/test_translation_technical.py` | 3 |
| `tests/integration/test_w06_g3_uncertain_effect_offline.py` | 18 |
| `tests/integration/test_w08_cli_foreground_single_generation_offline.py` | 3 |
| `tests/integration/test_w08_durable_context_boundary.py` | 33 |
| `tests/integration/test_w08_ocr_g3_context_wiring.py` | 11 |
| `tests/test_architecture_contract.py` | 3 |
| `tests/test_pipeline.py` | 1 |
| `tests/unit/test_assembler.py` | 1 |
| `tests/unit/test_backpressure_mechanism.py` | 6 |
| `tests/unit/test_cancellation_mechanism.py` | 23 |
| `tests/unit/test_coordinated_shutdown.py` | 12 |
| `tests/unit/test_operational_visibility.py` | 9 |
| `tests/unit/test_pipeline_fsm_emission.py` | 1 |
| `tests/unit/test_pppr_g4_heading_rendering.py` | 1 |
| `tests/unit/test_pppr_g4_image_width.py` | 4 |
| `tests/unit/test_pppr_groq_free_admission.py` | 10 |
| `tests/unit/test_pppr_groq_free_transport.py` | 2 |
| `tests/unit/test_pppr_offline_scope.py` | 2 |
| `tests/unit/test_resilient_provider.py` | 1 |
| `tests/unit/test_semantic_classification.py` | 13 |
| `tests/unit/test_w08_g3_cache_barrier.py` | 1 |

#### 9.4 Trabajo pendiente antes de FROZEN

1. Lifecycle nativo exacto de E3/DocVortex, E1/SDK y T2/llama.cpp: carga, recursos, uso de sesión, ejecución, cleanup, cancelación/timeout, evidencias y errores, incluyendo contratos de capacidades compuestas. Releer fuentes fijadas y contrastar logs, no diseñar ni ejecutar experimentos.
2. Censo residual, wiring real de reconciler/legacy/watchdog y API/CLI, authority guards, bootstrap/rutas/volumen/registro, context snapshots, recuperación, materialized/event, G5 handoff. Revisar tests como evidencia de intención, no ejecución; identificar divergencias.
3. Completar matriz de ventanas de caída y alternativas de simplificación, reconciliar reglas F18 y PPPR, DC/DQ y garantías. Cerrar hipótesis con evidencia o no verificabilidad justificada. No comenzar 0.5 ni ADR maestro hasta cierre autorizado.

### 10. Índice de fuentes y anclajes

#### 10.1 Código actual, commit P (rutas relativas a raíz)

Cada blob fue devuelto por fetch_file del repositorio privado. Los rangos principales constan en §4–6 y §9.1; no se declara auditoría completa de archivos parciales.

| Ruta | Blob Git |
|---|---|
| runtime/settings.py | `f37d60b6f4018f3539192bde8beed744faae60a7` |
| runtime/engine.py | `d099d9f2117542dd444c75890d01aae6816b5557` |
| runtime/chunk_staging.py | `9ec57a6940eeeb96c8d514bb018bc902ae0f1a90` |
| runtime/publication_pipeline.py | `0827fa9bb93ced76015a549a75bbebd2a35071f9` |
| runtime/admission_mechanism.py | `38ce303ae143d9164c44e6362205510e6ad7e549` |
| runtime/backpressure_mechanism.py | `a9cab9f8f723315bf9d1139cba71bda54eb160e6` |
| runtime/coordinated_shutdown.py | `e492b1039a25bf7210fb1915342384cdbc42cb9a` |
| runtime/recovery.py | `2c59b4aa1bda139a6e8144648b38dcb1c7bbe3bf` |
| runtime/resumer.py | `6a0121eb96ae0fbae23c5a696e08e62927ce5a88` |
| runtime/sweeper.py | `c83e677a220a6468b07764845b10b1a730931ee3` |
| core/execution/models.py | `67c1b5038539569e732772f464438497576b9a94` |
| infra/db/connection.py | `72d6e62150e3ae8b0de7f2790d292c9dee42bf2b` |
| infra/db/control_repo.py | `37184d1c9a7035b174e890707eb96f4093808ead` |
| infra/db/fsm_repository.py | `3a2e80d5de4358689af49681f2402e74a33d1a9e` |
| infra/db/profile_store.py | `66e2be54403eebe6b31564850b2cd8799af0e253` |
| infra/db/staged_publication.py | `989365a1f23e9723dbe7a682f265a6027ab1382c` |
| apps/cli/pdf_product.py | `7477cbfaa0d287577b24d17cd9a2d5fe991f1df8` |
| apps/api/server.py | vacío, `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` |
| apps/bootstrap/extraction_config.py | `fced170d99ca2875e87dcde09ccda61f79cd3423` |
| apps/bootstrap/provider_factory.py | `86d50720d0b111b10615b6524d081b81879a1f43` |
| apps/bootstrap/pipeline_factory.py | `806e73896663b5b3656e0241ae3fbb1b3bd811cf` |
| apps/ocr_router/__main__.py | `3911bd306f8de3e9e2c8b0cfb5a32cf7a29c0907` |
| apps/llm_workers/__main__.py | `ea0bdcd4ed334499c21d8e6e020697fdac06342c` |
| apps/llm_workers/sync_bridge.py | `bdc5604310105b72f1e3fd0b8c30c424b92d43e6` |
| infra/os/resource_monitor.py | `f101b9b33d42a3317f19dea7d5f2554674c1d18f` |

#### 10.2 Documentos y evidencia privada recotejada

V7 es paquete de continuidad operativo; V5/V6 y discusión histórica son antecedentes, no autoridad superior. Fuentes de tránsito: 02/06/07, `04_EVIDENCIA_PRIVADA/INDICE_EVIDENCIA.md`, backups 0.1 y 0.2, HITO0.3 FROZEN (blob Git `dd0bf7e0b7412093b7c38cc76697f0d0492fb355`; SHA256 `db6f145cba6201153f8fb57cec31813fa707a29d8ba0f7b91173d5fc225f8d70`). Informe canónico `docs/architecture/adr/pipeline_professionalization/INFORME_INVESTIGACION_Y_HOJA_DE_RUTA.md`, P, L1880–1905,2890–2915,3700–3746, y referencias de HITOs anteriores. No se releen exhaustivamente las 3746 líneas en este incremento. No se presenta reauditoría completa de corpus, archivos nativos o logs.

Summaries extraídos de los RAR de evidencia V7, sin ejecutar nada, SHA256 de sus bytes JSON:

| Transporte (dentro de 04_EVIDENCIA_PRIVADA) / archivo | SHA256 |
|---|---|
| R4.5_MULTIPAGINA/pprof_r45_e3_basic_multipage_v1.rar / r45_e3_basic_multipage_summary.json | `72adeb50f103b096cd18ae014bcb316352a8da0264d9e67eb14f19ac7ee409ee` |
| R4.5_MULTIPAGINA/pprof_r45_e1_selective_D14_v2.rar / r45_e1_selective_D14_v2_summary.json | `f28d7323e06d232f09fc84b3fffd6783fa341ca1cf1507f0a74318e49baa3aea` |
| R4.5_OCR/pprof_r45_e_D06_v1.rar (RAR interno E3) / r45_e3_basic_ocr_D06_summary.json | `f9c95d8d35c546618d7426fcbb85a67058f037ab3a7703b719ea0fb5f449b1a2` |
| idem E1 / r45_e1_selective_ocr_D06_summary.json | `023f253931c95c9279657363a9ff65abc5fc100feaa1b2d6b304850e89a9b5d9` |
| idem E4 / r45_e4_fullpage_ocr_D06_summary.json | `e91e126ce77da422af4c8506da9a77fcfb8bbcb1958c6bbc89dd445c7a16182e` |
| idem E5 / r45_e5_force_ocr_D06_summary.json | `561bbac2fedebf654cf0228f7eb61a85f492b16f0371a83f24e3f3b482f953bd` |
| R3.4/r3_4_t2_translate_v1.rar / r3_4_summary.json | `1693a2df3d215fba9030c2c4a82f73b061f8336a2b45e0e84f82f279133d88b5` |

La evidencia de instalación/host privado no está accesible en vivo; los tamaños y estados de procesos son declaraciones registradas de sus sesiones, no rehash de binarios/pesos actuales. Documentación upstream pública enlazada en §2.2; referencias nativas exactas heredadas 0.2/0.3 pendientes de recotejo de lifecycle. El exacto README GGUF sigue no recuperado; no declarar suficiencia de instTrans Q8.

### 11. Dictamen provisional y garantías

**Primer incremento completado, HITO 0.4 IN_PROGRESS.** Hallazgo central: el producto actual no tiene una frontera operacional integral acreditada para el host y la selección de perfiles locales, especialmente compuestos, pero sí mecanismos específicos de confirmación durable, fencing y replay que no deben perderse por una simplificación indiscriminada. Tres gaps P1 de frontera y cinco candidatos de decisión; 25 evidencias estables; dos hipótesis abiertas explícitas. Este dictamen no autoriza sustitución de proveedores, cambio de esquema, runtime, perfil compuesto, presupuesto, test, descarga, instalación o modificación Git.

Estado R5.0 IN_PROGRESS; 0.1–0.3 FROZEN integrados; 0.4 IN_PROGRESS; 0.5/0.6 NOT_RUN; R5.1–5.5 NOT_RUN. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED. No se abre PR ni se declara cierre. El siguiente incremento deberá completar lifecycle y autoridad/recuperación/censo residual antes de congelar.

---

### 12. Segundo incremento — persistencia mínima, workers, distribución nativa y lifecycle

**Checkpoint v0.2.0 IN_PROGRESS — 2026-12-03 ART.** El owner pide continuar la investigación y plantea si todavía se necesitan bases SQL, cómo adaptarlas, la compatibilidad de Docker/workers con un ejecutable y el alcance de la depuración. Esto no autoriza retirar componentes, cambiar contratos o implementar. Baseline P recotejada en remoto: `80b238e887ebef61c440dd604779dce337746caf`, main `3aee1bc0a4c1d17f4c668b46fa28745436bd0648`, 0 PR abiertos. ENGINEERING_PRINCIPLES blob `6f2a2733e9b028673504ec4a7f77e36d33944f84` releído. Se retoma §7 y §9, no se reasignan IDs; §11 permanece como checkpoint histórico de v0.1.0. Se distingue la observación estática de alternativas y requisitos prospectivos.

**Tesis sometida a investigación (DC-0.4-B/E):** la persistencia de datos y resultados recuperables no implica un servidor SQL, la separación lógica de responsabilidades no implica procesos siempre residentes, y el aislamiento de procesos no implica Docker. Conservar una sola autoridad lógica documental no significa un único archivo ni un único proceso físico. El paquete local debe soportar un recorrido común API/CLI/exe; no son tres pipelines. La minimización se mide por garantías satisfechas con menos dependencias, autoridad duplicada, estados y ventanas de fallo, no por cantidad de archivos eliminados.

#### 12.1. Qué se persiste realmente y quién lo consume

`infra/db/bootstrap.py` L12–74 inicializa explícitamente cuatro archivos, leyendo DDL de código y usando STATE_DIR. No crea por ese camino documents.db, rate_limits.db o caches opcionales. Otros repositorios tienen DDL perezoso. No afirmar inventario exhaustivo de bases físicas de un host no inspeccionado. La siguiente tabla separa fuentes primarias, proyecciones, control y evidencia secundaria. Los roles son los observados en P, no propuesta de esquema.

| Superficie | Evidencia / responsabilidad efectiva | Conservación de capacidad; candidato a simplificación |
|---|---|---|
| `fsm.db` | `schema_fsm.sql` L1–14; clave (document_id,ast_hash), estado/versión/fecha/suspensión/error; `FSMRepository` L24–75,141–160; CLI status/resume, OCR y G3/G5 | Conservar estado durable de generación y transiciones legales. Examinar si puede compartir una BD con la cola; no perder CAS ni sustituir la selección por latest(doc_id). |
| `queue.db` | `schema_queue.sql` L1–77: tareas, plan, receipts, leases, admisiones; `context_snapshot_repo.py` L20–118 agrega snapshots verificados. `engine`, OCR, publication, assembler, reconciler | Fuente del resultado G3 confirmado y del intento; conservar manifiesto/contexto, cobertura, autorización y receipt; evaluar reducción de scheduler/claim y del número de estados según concurrencia real. |
| `event.db` | `schema_event.sql` L1–23: chunk_events_log, clave execution_id/node_id, replay por hash/prompt/model. `event_repo.py` L17–64; ruta legacy y reconciler. G3 publish no escribe event.db. | Candidato fuerte a retirar de la ruta activa tras demostrar exclusión y disponer evidencia histórica; no borrar archivo ni migrar sus resultados como si fueran G3. No reemplazar receipts por este journal. |
| `materialized.db` | `schema_materialized.sql` L1–30: valid_chunks_cache, comandos reconciliación y g3_plan_publications. `materialized_repo.py` L45–71: lectura con versión exacta y rehash para compilación. `staged_publication.py` L124–240 materializa receipts. | Proyección derivada con consumidor G5 real, no simple caché descartable a voluntad. Evaluar lectura/derivación o proyección persistida en misma transacción local según coste y necesidades; preservar verificabilidad, cobertura y replay. |
| `documents.db` | `document_repository.py` L17–74: original_chunks, `INSERT OR REPLACE`, rehash en lectura; `profile_store.py` L33–177: perfil inferido/diagnósticos keyed por doc_id; OCR save, G5 profile/payload | No equiparar perfil heurístico del documento con perfil de capacidades seleccionado. Distinguir payload legado de evidencia física necesaria; auditar rutas G5 antes de decidir si duplicación de original_chunks se retira. |
| `rate_limits.db` | `runtime/engine.py` L121–139 instancia ThreadOwnedSQLiteRateLimitStore para stack remoto; HITO0.3 demuestra último guard preefecto dentro del rate limiter | Cuotas comerciales no son una necesidad local demostrada. Antes de retirar el stack, trasladar propiedad del permiso preefecto, no aplicar precios/quota ficticios. Revisar store/consumers, no eliminación aprobada. |
| AST y artefactos nativos/activos | `core/ast/registry.py` L84–138 publica archivo completo, fsync temporal, link sin sobreescritura; L150–202 relectura verificada. PDF fuente, recortes, logs/JSON nativos, PDF final no se reducen a filas SQL. | Preservar original/evidencia nativa inmutable y relación inequívoca con generación; archivos grandes candidatos a custodia física con referencia/identidad verificable. No prometer atomicidad SQLite+filesystem. |
| Cachés del proveedor y métricas | G3 deshabilita caché prompt_hash histórico; KV nativo es aceleración y telemetría derivada no es fuente autoritativa | No persistir cada token por costumbre ni usar KV/telemetría como receipt; si no hay uso medible, retirar de ruta no confiere permiso de borrar recursos. |

**Diferencia positiva:** receipts G3 y plan/snapshots son la fuente autoritativa de traducción confirmada; `publish_staged_plan` recompone nodos sin proveedor y sin escribir event.db. `advance_staged_document` finaliza y avanza FSM en pasos separados; `runtime.engine` L232–249 retoma sólo recuperación antes de crear procesador. No afirmar que todo acceso a event.db haya desaparecido. El bootstrap y reconciler activo todavía abren ese plano. El `raw_response` de receipt actual puede ser envelope restaurado por bridge (0.3); no es automáticamente captura literal del protocolo nativo. El futuro contrato especializado debe preservar evidencia suficiente de resultado e identidad, sin exigir que T2 genere JSON/hashes artificiales.

**Divergencias legacy precisas (no incidente G3 demostrado):** `event_repo.get_latest_event(node_id)` L44–64 no filtra document_id/ast_hash; esquema event carece de ast_hash; `append_wal` ON CONFLICT DO NOTHING no coteja contenido incompatible. `MaterializedPlaneRepository.upsert_projection` L29–43 permite reemplazo con versión igual (`>=`); `original_chunks.save_batch` L39–49 usa REPLACE. Estas superficies no equivalen al conflicto explícito/receipt de G3. Reconciler L261–304 y handler L145–148,198–201 excluyen G3 de recuperación legacy. No trasladar contratos laxos a perfiles nuevos ni atribuir a G3 automáticamente el comportamiento de estas funciones. `DocumentCommandHandler` L16 importa directamente FSMRepository desde infra pese a la frontera hexagonal, excepción reconocida en `pyproject.toml` L118–125; L82–93 persiste transición, pese a comentario de pureza. Preservar función de transición y distinguirla de I/O, no imponer reescritura global. `DurableContextPlanRepository` docstring L35 dice que OCR no invoca API, contradicho por `OCRRouterDaemon` L176–179 y `engine` L196–198. Evidencia de llamada y no comentario gobierna; corrección documental en fase autorizada, no modifica P.

#### 12.2. Alternativas de persistencia — no selección normativa

| Alternativa | Ventaja | Prueba o riesgo no compensatorio | Disposición Staff provisional |
|---|---|---|---|
| P0 memoria solamente | Mínimo I/O | Caída pierde resultados confirmados de horas; no recuperación ni historia por perfil | RECHAZADA como única persistencia para objetivo 40/500p recuperable. Memoria efímera válida para intermedios regenerables. |
| P1 archivos JSON/JSONL/manifiestos + checkpoints | Inspección sencilla, evidencia nativa natural | Actualización de estado, journal, locks, consistencia de referencias, recuperabilidad y deduplicación requieren garantías equivalentes; un rename no es una transacción de varios archivos | Alternativa técnicamente posible; no preferencia por reinventar persistencia transaccional. |
| P2 SQLite embebida, una BD transaccional lógica con artefactos físicos versionados | Transacciones, constraints e índices existentes, menor coordinación cross-db y despliegue sin servidor | Migración de esquemas/identidades, cambios de consumidores, orden de commit de archivos, único escritor efectivo, espacio/backup/recuperación, no pérdida de información | Priorizar estudio en DC-E, no fijar tablas ni obligatoriedad de un solo archivo. |
| P3 mantener múltiples SQLite + CQRS | Reutiliza funcionamiento y barreras conocidas | Varios commits/ATTACH, coordinación, copias, reconciler, arranque y migración; justificar por workload real | Referencia actual, no mandato ni descartada sin comparar garantías. |
| P4 SQL cliente-servidor / broker / event store distribuido | Escala multiusuario/nodos | Dependencia y operación extra sin necesidad demostrada, fuera de alcance personal | Sin justificación en alcance aprobado; no introducir. |

La documentación oficial SQLite describe su motor embebido, formatos de aplicación y elección de uso local. En WAL puede haber lectores concurrentes pero sólo un escritor a la vez. Las transacciones ATTACH en WAL no ofrecen atomicidad del conjunto de archivos. WAL+NORMAL no asegura que todo commit sobreviva a un apagón/crash del OS; distinguir caída de proceso de pérdida de energía. SQLite puede utilizarse sin Docker y sin servicio separado, distribuida con el intérprete/bundle compatible. En P `get_connection` aplica WAL/NORMAL, busy_timeout y check_same_thread default; no declara `PRAGMA foreign_keys=ON` en esa función. Que existan FK en DDL no basta para afirmar su enforcement en cada conexión; verificar uso efectivo, migraciones y versión SQLite de la distribución. No cambiar pragma por intuición. Fuentes oficiales [whentouse](https://www.sqlite.org/whentouse.html), [quirks](https://sqlite.org/quirks.html), [WAL](https://www.sqlite.org/wal.html), [PRAGMA](https://www.sqlite.org/pragma.html), [appfileformat](https://www.sqlite.org/appfileformat.html), consulta 2026-12-03; semántica general, no versión del host ni medición nueva.

**Modelo mínimo de responsabilidades (no campos/DDL propuestos):** (i) custodia y configuración efectiva de la generación, (ii) resultado nativo y evidencia/procedencia por capacidad, (iii) plan y unidad lógica coherente, (iv) intento y disposición verificable (no iniciado, en curso, resultado confirmado, incierto, fallido/cancelado con evidencia), (v) resultado confirmado vinculante con su identidad, (vi) publicación final verificable, (vii) reconstrucción de proyecciones y diagnóstico. No toda propiedad necesita tabla nueva; no guardar en DB una copia de cada PDF o peso por defecto. Estado derivado puede calcularse si la fuente suficiente permanece recuperable. Tiempo/coste de derivación debe acreditarse, no elegir duplicación automática o recomputación universal.

**Ejemplo de reinicio:** E3 N confirmado, regiones E1 autorizadas aún no confirmadas: la generación no está completa. Se conserva E3 sólo si es compatible con el mismo perfil/evidencia. No sustituir por otra extracción ni dar por terminada la composición. Si T2 chunk k tiene receipt válido, no reinferir k por falta de proyección. Si el cliente recibió tokens parciales sin receipt completo, no publicar ni concluir no-start. Si queda sólo recompilar, no cargar T2 de nuevo por defecto. Para UNKNOWN tras caída de servidor local, verificar muerte/proceso propio y disposición del intento; la ausencia de cobro no demuestra que la generación no ocurrió. Una nueva ejecución explícitamente autorizada podría ser razonable una vez aislada la anterior, pero requiere contrato/sucesión normativa R5.1, no bypass de F18-03. No prometer exactly-once físico.

#### 12.3. Workers, daemons y Docker: topología observada, no idealizada

| Declaración P | Observación | Disposición |
|---|---|---|
| `docker-compose.yml` L1–50,55–178,181–251 | Base con db_bootstrap, reconciler, OCR, runtime/engine, assembler, sweeper, toxiproxy y fake-gemini. Volúmenes y rutas /app Linux; restart/init/mem/cpu limits. L114–146 LLM depende de toxiproxy y `IS_BENCHMARK=1`; `engine` L176–177 rechaza benchmark en camino G3. | Base histórica de caos no es producto PDF→PDF nativo. Incompatibilidad concreta si se ejecuta sola; no extender esa conclusión a overlay efectivo. |
| `docker-compose.runtime.yml` L1–104 | Override rutas state/db y volúmenes; llm_worker depende sólo bootstrap, IS_BENCHMARK=0, reset GEMINI_API_URL; fake y toxiproxy bajo perfil lab | Corrección explícita de base, separación código/estado; no confundir con versión de laboratorio. |
| `docker-compose.local.yml` L1–114 | Requiere base+runtime, no overlay lab; imagen fijada por tag y preflight ID, pull_policy never, /workspace readonly, UID/GID10001, seis volúmenes, red internal, credenciales/proxies vacíos, 5 daemons + bootstrap | Aislamiento y bloqueo de IO remoto valiosos para verificación; no acredita offline real T2/E3 pues engine exige GROQ_API_KEY L96–98 sin perfil local acreditado. No declarar Docker inútil. |
| `Dockerfile` L1–30 | python:3.11-slim, apt/libs Linux, Tectonic 0.15.0 linux-gnu, pip install del pyproject; ejecuta engine | No convierte artefactos Linux en binarios Windows. No build nuevo ni descarga autorizada. |
| `pyproject.toml` L5–58 | CLI console script translator-pdf, Python>=3.11, depende hoy de docker/groq/google-generativeai/aiosqlite/docling/etc. | Inventariar cada dependencia y consumidor; no eliminar por nombre. Python packaging script no es todavía EXE autónomo. |
| `apps/cli/pdf_product.py` L41–75,85–173,202–256 | Ya existe recorrido foreground que llama OCR→G3→G5 por etapas, verifica estados, conecta a repositorios y Tectonic host; no inicia loops infinitos | Testigo de que los procesos de trabajo no son necesariamente daemons independientes. No declara recuperación plena de UNKNOWN ni adopción local; usa mismas dependencias/contratos actuales. |
| `apps/cli/main.py` L29–33,41–107,109–133,136–168 | CLI ofrece sweep manual por edad y resume/status además de translate --run; async legado bloqueado. | No afirmar watchdog muerto: caller real de comando CLI. Sweep por edad no prueba muerte, merece reconciliación con G3/G5. |
| `apps/api/server.py` vacío | No API productiva acreditada | R5.4; misma frontera común, no fabricar API actual. |

**Worker ≠ daemon ≠ contenedor.** Unidad de ejecución lógica puede ser función llamada sin servicio residente; proceso hijo puede ejecutar librería pesada o servidor llama.cpp de forma nativa; daemon es loop de servicio residente; contenedor aporta entorno/aislamiento. No es necesario que la aplicación distribuida como exe arranque Docker, tampoco exige convertir toda biblioteca C++/ONNX a Python. Python/Windows puede lanzar ejecutables nativos y recibir resultados vía archivo/stdout/loopback según API acreditada. Un servicio HTTP en 127.0.0.1 dentro de proceso hijo controlado sigue siendo operación local, no SaaS ni microservicio distribuido. Debe verificarse identidad, configuración, endpoint propio y ausencia de tráfico saliente; loopback no demuestra por sí solo exclusividad/autorización ni seguridad.

Docker Desktop con backend Linux WSL2 depende de un entorno adicional Windows/virtualización, y soporte efectivo depende de versión/edición/host. No asumir instalado, soportado ni prohibido. Un EXE puede invocar docker si existe y está configurado, pero sería un launcher con dependencia externa, no paquete local autónomo sin ese prerequisito. Docker puede conservar valor para laboratorio/CI/reproducción de casos históricos, sin obligación de distribución productiva. El test `test_pppr_local_compose_parser.py` L12–41 usa parser Docker cuando disponible, puede skip y verifica config/políticas, no ejecución real de modelos ni paquete Windows. Documentación oficial [Docker Windows](https://docs.docker.com/desktop/setup/install/windows-install/), [WSL2](https://docs.docker.com/desktop/features/wsl/), [GPU](https://docs.docker.com/desktop/features/gpu/); consulta 2026-12-03. No se ha medido overhead de VM, disco o GPU ni se fija backend.

#### 12.4. Recuperación: qué hay que adaptar si desaparecen daemons residentes

`apps/daemons/reconciler.py` L22–107 maneja escalamiento UNKNOWN desde persistencia (3600s default) con deduplicación de log sólo en memoria. L109–154 excluye planes G3 del avance FSM por estados de tareas legacy. L156–214 usa heartbeat y lease global de 120s, intervalo 36s, sweep jitter25–35s y cutoff 180s. `SystemPlaneRepository` L8–53 obtiene/renueva/libera leadership y epoch en queue.db. L216–304 del reconciler distingue ASSEMBLER, G3, legacy, usa snapshot/owner/epoch para expirados; L306–336 consulta event journal sólo después de exclusión. L338–403 abre los cuatro planos aun cuando los documentos sean G3. No reducir a un sweeper por edad. La topología foreground actual no llama a reconciler en `run_admitted_pdf`; recuperación de receipts completos existe, pero no prueba tratamiento completo de in-flight/expired/UNKNOWN en esa ruta sin daemon. Si el producto no tiene servicio residente al cerrarse, al reabrir debe revalidar qué trabajo quedó confirmado, qué intentos siguen activos, cuál es el dueño, cuál requiere diagnóstico. La decisión de arranque, reconciliación bajo ejecución y parada debe preservar la propiedad, no necesariamente el proceso independiente. Dos invocaciones del exe/CLI/API, un proceso previo residual o un operador de reanudación siguen pudiendo competir aun con un único usuario; evitar doble autoridad mediante mecanismo verificable. No se aprueba eliminar CAS/leases simplemente por serialidad ni se exige heartbeat global si exclusividad más simple puede demostrarse.

`AssemblyLeaseRepository` (G5) L43–93 claim/lease, L94–151 check/renew/advance; L153–194 publicación bajo writer lock con cambios queue/FSM adjunta y `os.replace` antes de commit. El propio docstring reconoce ventana de caída entre archivo y commit; no confundir con atomicidad de archivos/SQL o ATTACH WAL. L229–297 recuperación bajo epoch, snapshot y vigencia. La garantía física de publicación y anclas se transfiere a 0.5; conservar la frontera de ejecución y condición de retomabilidad aquí. No introducir nueva capa transaccional de filesystem ni cambiar contrato de G5 sin esa auditoría.

#### 12.5. Lifecycle por capacidad: lectura de versiones exactas (avance DQ-B)

**E3 (MinerU 4.2.0, M=`57fd9d073d0b14e3b15d6d203089fc96191ca149`):** `mineru/backend/analysis/pdf/pipeline.py` L44–114 recibe bytes, construye PDFDocument, resuelve parse_mode, obtiene contexto híbrido singleton, adquiere lease de documento por dispositivo; VLM predictor sólo high/xhigh. Cierre en finally cierra PDF, release_document, trim_process_heap. L117–144 ruta async nativa exige high/xhigh VLM; no imponer a Basic medium. `model/runtime/execution.py` L12–53 mantiene lock y contador por dispositivo, serializa fases locales y ejecuta limpieza de caché al último documento. No es autoridad durable del Traductor ni prueba de acotamiento de todos los procesos del host. `model/runtime/memory.py` L32–43 trim heap opt-in Linux; L59–84 CPU gc.collect, GPU empty_cache y gc. No afirmar unload de pesos o liberación RAM/VRAM total al terminar parse. `hybrid.py` L206–262,368–397 conserva pools por clave de modelo/dispositivo con release_owner. `ownership.py` L23–60 close bloquea nuevas admisiones y espera documentos/inits sin timeout visible; L91–125 scope no hace nada si no hay owner; L127–145 release_runtime_owner drena y libera tres pools, propaga primer error tras intentar todos. Es capacidad real a estudiar desde fachada pública, no llamar internals arbitrariamente. Todavía no se ha acreditado qué API del SDK invoca ownership y cuándo libera recursos ONNX/DocVortex en host ni terminación forzada. Web raw de pipeline devolvió numeración distinta (156 vs 168 líneas por presentación); se usa lectura GitHub del blob para anclajes. Exactitud de instalación Windows respecto a source tag sigue no certificada.

**E1 (MiniCPM-OCR SDK1.0.4, `f7d893a8d2e6e3887cfcabe4613b19f19e6694a9`):** `sdk/minicpmvocr/backends/client.py` L38–95 configura URL(s), Session thread-local con trust_env=False, start sólo espera ready, stop cierra Session del hilo actual. No crea ni termina el proceso llama-server. L97–125 sondeo health con timeout de 10 s y sleep 5 s; startup 1800 s por defecto, no deadline exacto de proceso. L128–134 clamping por reserva declarada, no tokenización multimodal exacta. L142–229 encode PNG base64 y reenvío: cada vuelta mezcla URLs aleatoriamente, hace POST con timeout default300s, ante overflow reduce salida a la mitad, ante cualquier excepción sigue a otra URL/vuelta, y deadline ready default600s se comprueba sólo después de las solicitudes (overflow hace continue antes). Esto no es cota dura de ejecución; aun con una sola URL puede repetir tras fallo/timeout. Si se usa el cliente sin adaptar, el Traductor podría contabilizar un único intento lógico mientras SDK efectúa varios físicos, o modificar presupuesto sin cambio de identidad. No es fallo integrado observado; es conducta del contrato nativo que debe conciliarse con GAP-0.4-02 y 0.3-E. No desactivar todas las capacidades nativas sin examinar API regional directa; una operación puede tener no-start acreditado y retry autorizado. No autorizar reenvío ciego ni selección aleatoria de servidores/productor. Elegir invocación pública compatible con la guarda preefecto, respuesta y tentativa atribuibles. E1 histórico b11901 con main/mmproj/draft y Paddle recursos; no compartir directorio de DLL de b12024 por nombre común. Cerrar servidor propio requiere evidencia de terminación del proceso y de sus hijos, además de cerrar clientes; no matar procesos ajenos por nombre/puerto. No confundir health ok con identidad de modelo acreditada. Revalidar archivos admitidos, rutas y no egress.

**T2 (llama.cpp b12024, `ddf48f85c933c1f438212a02eb21e7b001d2d37d`):** README exacto [tools/server/README.md](https://raw.githubusercontent.com/ggml-org/llama.cpp/ddf48f85c933c1f438212a02eb21e7b001d2d37d/tools/server/README.md) L32–69,153–167,446–478,928–931,2331–2341 y [README-dev.md](https://raw.githubusercontent.com/ggml-org/llama.cpp/ddf48f85c933c1f438212a02eb21e7b001d2d37d/tools/server/README-dev.md) L34–103 (líneas web, 0-based). Fuente de documentación declara threads, ctx/batches, KV, slots, health 503 loading/200 ready, /props; default inference de un GGUF, servidor con cola y batching propios, modo router multi-model y sleep idle como capacidades adicionales. No se exige router, más slots ni otro scheduler por disponibilidad upstream. Candidato mantener servidor propio residente durante lote de traducción de una generación; probar liberación al salir, no cargar por cada chunk (coste acumulado). Health sin key no prueba identidad del ejecutable/archivo/config ni slot libre. La capacidad de idle unload o streaming resumible (README-dev L104–113, opt-in chat endpoint) no acredita que /completion exacto T2 se reanude durablemente ni que su resultado sea válido tras crash. Diferenciar recursos de runtime, prompt cache/KV y receipts. Cancelación de HTTP, detención/exit del proceso, liberación de memoria, terminación semántica por EOG, y confirmación durable son sucesos distintos. No usar capacidades recién leídas para modificar perfil R2/R3. Comportamiento nativo concreto pendiente de lectura de implementación y evidencia histórica, no ensayo nuevo.

**Composición:** un perfil puede usar E3 Basic txt/ocr integrado, otro hipotético E3+E1 regional u E0 físico; sólo admitir combinación con contrato de división de responsabilidades y linaje. La capacidad regional de E1 no implica que E3 exponga layout-only o reemplazo de su reconocimiento; evitar doble extracción por diseño, no degradación automática. Los checkpoints por capacidad se justifican si conservan resultado reutilizable atribuido a fuente y configuración; no imponer DB/modelo por extractor ni concurrencia simultánea. Un único perfil puede tener varias dependencias y procesos locales, todos con ownership operativo explícito, sin dos autoridades científicas. Se mantienen falsadores D06, N/X, composición NOT_RUN; coste, exactitud, recursos y compatibilidad de los perfiles completos todavía no acreditados.

#### 12.6. Alternativas de distribución y secuencia de trabajo (no arquitectura aprobada)

| Topología candidata | Evaluación y restricciones |
|---|---|
| T-A. Todo en un proceso Python, librerías nativas embebidas | Menos IPC; posible si dependencias compatibles, cancelación y liberación suficientes. Pools y SDK con residencia/espera pueden dificultar descarga y aislamiento. No forzar a envolver llama.cpp en nuevo binding o compilar dependencias propias sin evidencia. |
| T-B. Orquestador foreground + procesos hijos nativos por capacidad/fase bajo demanda | Priorizar contraste: reutiliza recorrido CLI secuencial, permite binarios y entornos separados, límites de proceso y parada verificable; requiere lifecycle explícito, handoff durable, protección de archivos, control del proceso propio y trazabilidad. No supone abrir un proceso por página/chunk. |
| T-C. EXE launcher sobre Docker Compose | Técnicamente posible con Docker instalado/configurado y compatibilidad Win/WSL, pero más prerequisitos, volúmenes e imagen Linux; perfil actual bloqueado para T2/E3. No equivalente a paquete nativo. |
| T-D. Todos los daemons nativos permanentemente residentes | Posible pero coordinación, recursos y recuperación más complejos; no necesidad demostrada para usuario único. |

Frontera ilustrativa, no rutas/interfaces decididas: exe/CLI/API -> servicio de aplicación común -> admisión/custodia/perfil explícito -> capacidades extractivas necesarias -> autoridad documental y plan confirmados -> runtime de traducción local -> resultado confirmado -> ensamblado/publicación. Estado durable y evidencias físicas son recursos del servicio, no dueño de decisión científica. Los procesos se abren/cierran conforme a requisitos demostrados, no uno por rol conceptual. Si el usuario selecciona perfil diferente para mismo PDF, la autoridad de la generación debe ser inequívoca y el resultado anterior no se devuelve como nueva ejecución. Si varias etapas se solapan, un grant físico por capacidad debe contabilizar picos, buffers y espacios de trabajo reales; no decidir solapamiento por defecto.

R5.5 puede evaluar distribución Windows de carpeta/instalador con un EXE principal y recursos/binarios adyacentes. Un archivo único no es requisito actual ni se selecciona PyInstaller. Su documentación oficial [operating-mode](https://pyinstaller.org/en/stable/operating-mode.html) señala bundle de intérprete/deps y target específico del OS, y [common issues](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html) explica efectos de congelación en subprocess/multiprocessing/entorno de carga de bibliotecas. La variante onefile extrae dependencias a temporal; empotrar gigabytes de pesos y state mutable en ese temporal carece de necesidad demostrada y puede duplicar espacio/tiempo. Candidato de separación: binarios y configuración de perfil versionados, recursos de modelos previamente aprovisionados y verificados, workspace de datos escribible fuera del bundle (DDL incluido de forma explícita), temp por intento, salida final. No usar sys.executable como si fuese python.exe tras freezing sin revisar contrato; Windows child processes, DLL search path, paquetes nativos y Tectonic cache deben verificarse en R5.5. No prometer portable universal sin licencias, drivers y offline preflight. No fijar nombre de carpetas, tool de empaquetado, installer ni dependencias nuevas. El host cuenta con RAM32GB/VRAM4GB, disco limitado; no instalar otro entorno ni duplicar modelos por simplificación estética. La versión histórica de Docker/Tectonic/SQLite/Python no se presume la actual del host.

#### 12.7. Alcance de depuración — mapa de impacto, no lista de borrado

| Clasificación provisional | Responsabilidades/superficies | Condición antes de intervenir |
|---|---|---|
| Conservar capacidad con alta prioridad | Identidad/custodia, manifest/snapshots/receipt, preeffect y fencing, materialización verificable, transición legal, G5 verificación, logs atribuibles | Auditoría de contratos y equivalencia de garantías en simplificación. |
| Adaptación sustantiva localizada a fronteras | config/factorías, CLI/servicio común, persistencia SQLite, selección por generación, runtime admission/cancel, adaptadores nativos y lifecycle | Resolver DC A–E, no sustituir lógica de dominio por proveedores ni mezclar perfiles. |
| Candidatos a retirar de ruta de producto | event replay legacy, cuotas/commercial FinOps, daemons permanentes/election si exclusión alternativa acreditada, cache antiguo, compose de caos | Consumidores, registros y tests; conservar evidencia/herramientas de verificación útiles y separar producto/lab. |
| No retirar aún | original_chunks, materialized cache, reconciler G5/UNKNOWN, watchdog CLI, bootstrap/migraciones, assets/nativos | Demostrar alternativa y rutas reales, no ausencia en grafo; 0.5/0.6/R5.1. |

La depuración puede ser profunda en wiring y persistencia, pero no obliga a rehacer cada módulo del dominio. Se auditan impactos con DAG de consumidores y garantías. No diseñar migración aquí: en R5.1 comparar coste/riesgo/beneficio, decidir sucesión explícita, después plan con tests por contrato y transición controlada. No aplicar DROP/DELETE, limpieza Docker, deduplicación de recursos, cambio schema o commit en R5.0. Bases antiguas y datos de investigación no se borran ni se adoptan como estado de producto. Conservar baseline y comparar evidencia antes/después; tests técnicos no son equivalencia científica. Dependencias de laboratorio/CI pueden continuar fuera del runtime distribuido si el coste es justificado.

### 13. Registro incremental de evidencias v0.2.0

Se añaden E-0.4-026…043 (18). Las 25 filas anteriores conservadas literalmente. Severidad de frontera, no tasa de defectos. O/R/D como en §7; DC existentes se amplían, no nuevas decisiones aprobadas.

| ID | Sev. | Observed | Required | Decision / destino |
|---|---|---|---|---|
| E-0.4-026 | P2 | Bootstrap 4 DDL; schemas FSM/queue/event/materialized; DDL perezoso context/profile/docs | Identificar fuente autoritativa, propiedad y dependencias por dato, no inventario físico por nombre | DC-E; §12.1 |
| E-0.4-027 | P1 | Event get_replay hash/prompt/model, get_latest_event node_id, conflict ignore L17–64; G3 publish no event writes | No adoptar replay legado como identidad de generación/perfil | DC-D/E; candidato retiro legacy tras censo |
| E-0.4-028 | P1 | Upsert projection >= versión, original_chunks REPLACE; G3 barrera distinta; consumidores G5 existentes | Conflicto de contenido no silencioso y proyecciones verificadas | DC-E, 0.5; no incidente G3 probado |
| E-0.4-029 | P2 | ContextSnapshot repo L40–118 tx local plan/tareas/context; docstring L35 contradice OCR L177 y engine L196 | Mantener atomicidad e identidad, autoridad código efectivo | DC-E; corregir interpretación, no código |
| E-0.4-030 | P2 | WAL/ATTACH no atomicidad global; connection L93–101 NORMAL, FK enforcement no visible en factory | Modelo fallos, restricciones activas y versión efectiva comprobables | DC-E; SQLite embebida candidata, no schema aprobado |
| E-0.4-031 | P1 | Reconciler separa G3/G5/legacy y escala UNKNOWN; usa epoch, heartbeat y 4 conexiones | Recuperación equivalente sin perder incertidumbre/autoridad | DC-C/E; no retirar daemon aún |
| E-0.4-032 | P2 | CLI foreground L202–256 no invoca reconciler, CLI sweep/resume siguen expuestos | Una ruta recuperable tras restart, no asumir watchdog muerto | DC-B/C/E; DQ-C |
| E-0.4-033 | P1 | G5 assembly_recovery publish cambia FSM/queue + os.replace antes commit | No afirmar atomicidad cross-file; recuperar publicación atribuible | DC-D/E, DQ-E→0.5 |
| E-0.4-034 | P2 | Compose base benchmark=1 incompatible G3, overlay runtime corrige; local offline sin credenciales y engine requiere key | Separar lab de producto, verificar configuración efectiva | DC-B; no retiro global Docker ni ruta local acreditada |
| E-0.4-035 | P2 | Dockerfile binarios Linux, volume ownership POSIX, pyproject console script, dependencia docker | Distribución target Windows con paths/privilegios/deps explícitos | DC-B; R5.4/R5.5, no elegir packager |
| E-0.4-036 | P2 | CLI ya secuencia OCR→G3→G5, Tectonic externo | Reutilizar unidad de trabajo, no exigir daemon por etapa | DC-B/E; T-B candidata |
| E-0.4-037 | P2 | Handler core importa FSMRepository, excepción import-linter; transición realiza persistencia | Hexagonal y functional core; no camuflar I/O como puro | DC-E, R5.1; deuda explícita |
| E-0.4-038 | P1 | MinerU M pipeline/exec/memory: scope PDF, device counter, gc CPU, trim sólo Linux | No equiparar close documento a unload de modelos o permiso host | DC-A/B; DQ-B avance |
| E-0.4-039 | P1 | MinerU ownership L36–47 close espera docs/inits, release pools L127–145; singleton por device/key | Lifecycle explícito, parada acotada y release verificable por fachada real | DC-B/C, DQ-B; no timeout físico acreditado |
| E-0.4-040 | P1 | MiniCPM SDK client L74–95 start health/stop sesión thread local; L142–229 reenvíos/overflow y deadline parcial | Intentos físicos atribuibles, no retry/fallback implícito; distinguir proceso propio/sesión | GAP-02/DC-B/C/D; no incidencia integrada |
| E-0.4-041 | P2 | llama.cpp exacto doc health/slots/KV, inference vs router, sleep y SSE opcionales | No equiparar health a identidad ni cache/stream a resultado durable, no imponer router/slots | DC-A/B/C/E; DQ-B |
| E-0.4-042 | P1 | Perfiles compuestos requieren productor/configuración por capacidad; checkpoint incompleto no generación completa | Una autoridad documental, sin duplicación rutinaria, mismo perfil al retomar | GAP-03/DC-B/D/E, DQ-D |
| E-0.4-043 | P2 | Packaging Windows target-specific; onefile extrae temporal, subprocess requiere entorno controlado; recursos pesan GiB | Separar bundle/runtime/modelos/state, licencias/offline comprobados | DC-B/A, R5.5; no medición ni elección herramienta |

**Gaps:** se mantienen GAP-0.4-01/02/03 con severidad P1 y destino original; E-038/039 refuerzan GAP-01, E-040 GAP-02, E-042 GAP-03. E-027/028/033 son exposiciones de frontera ya cubiertas por identidad/persistencia y handoff, no duplicar GAP por cada observación. No crear GAP de "no hay EXE" como defecto de fase (R5.5 aún NOT_RUN), ni declarar incumplimiento Docker universal. Las alternativas DC-E P2, DC-B T-B son prioridades de análisis, no decisiones. Candidato de estudio: reuso de garantías de SQLite sin servidor ni topología multi-daemon; alternativa refutable por pruebas de migración, rendimiento y seguridad de recursos.

#### 13.1. Estado de hipótesis y preguntas (sucede §7.3 para este checkpoint)

H-A…G y J conservan disposición. H-H continúa ABIERTA con evidencia favorable a factibilidad conceptual de simplificación (foreground, receipts y SQLite embebida), pero no equivalencia completa de migración; H-I ABIERTA: avance en source lifecycle, no confirmación del host/fachadas exactas. Nuevas hipótesis acotadas: H-K «se requiere servidor SQL o Docker para SQLite y workers» RECHAZADA por documentación SQLite y CLI; H-L «un solo usuario elimina toda necesidad de fencing» RECHAZADA por posibilidad de invocaciones concurrentes/restart y resultados inciertos; H-M «se puede distribuir el compose Linux actual como EXE Windows autónomo sin prerequisitos» RECHAZADA como equivalencia (launcher posible, requisitos adicionales); H-N «se puede cerrar cliente MiniCPM y afirmar servidor detenido/no inicio de efecto» RECHAZADA por SDK; H-O «un único archivo SQLite y orquestación por fases satisfarán todas las garantías y recursos en este producto» NO VERIFICABLE experimentalmente ahora, candidata R5.1/validación R5.3–5.5. No hacer pasar factibilidad técnica por arquitectura certificada.

| DQ | Estado actualizado |
|---|---|
| DQ-A | NO VERIFICABLE experimentalmente, intacta. |
| DQ-B | ABIERTA, avance sustantivo M pipeline/device/ownership, E1 client, T2 server docs. Pendiente fachada pública exacta E3/DocVortex, E1 SDK launcher/pipeline y recursos, b11901/b12024 implementación cancelación/cleanup, capturas/logs; host prospectivo separado. |
| DQ-C | ABIERTA, avance DB/bootstrap/DDL, reconciler y compose/CLI, G5 lease y context; censo residual §14. Migración efectiva no autorizada. |
| DQ-D | NO VERIFICABLE experimentalmente, intacta. |
| DQ-E | DIFERIDA a 0.5, añadida frontera publicación G5. |

### 14. Cobertura y fuentes incrementales

Recuento sobre el censo original de 46 módulos, no redefinición para cerrar prematuramente: 16 focales previos + 10 primeras lecturas en este incremento = 26 con lectura directa/focal y 20 pendientes de primera lectura. Además se leen callers/config no incluidos en censo. Lectura focal de funciones no equivale a 100% del archivo. No ejecutar tests. Nuevos 10: `core/execution/handlers.py`, `infra/db/{bootstrap,local_volume_bootstrap,volume_ownership,document_repository,event_repo,materialized_repo,system_repo,context_snapshot_repo,assembly_recovery}.py`. El inventario de 948 aristas/100 callers se conserva como universo anterior; análisis focal de consumidores vía `/tmp/grafo/graph_edges.csv` (grafo G, hash y límites §9):

| Prefijo callee | Aristas no-test | Aristas tests | Callers no-test resueltos (incluye internos) |
|---|---:|---:|---|
| infra.db.event_repo. | 3 | 1 | apps/bootstrap/pipeline_factory.py; apps/daemons/reconciler.py; apps/llm_workers/__main__.py |
| infra.db.materialized_repo. | 4 | 2 | apps/cli/pdf_product.py; apps/compiler/__main__.py; apps/daemons/reconciler.py; apps/llm_workers/__main__.py |
| infra.db.document_repository. | 4 | 8 | apps/bootstrap/pipeline_factory.py; apps/cli/pdf_product.py; apps/compiler/__main__.py; propio |
| infra.db.system_repo. | 1 | 3 | apps/daemons/reconciler.py |
| infra.db.context_snapshot_repo. | 4 | 39 | apps/ocr_router/__main__.py; runtime/engine.py; propio |
| infra.db.assembly_recovery. | 13 | 55 | apps/compiler/__main__.py; apps/daemons/reconciler.py; propio |
| infra.db.volume_ownership. | 4 | 0 | apps/lab/convergence_db_bootstrap.py; infra/db/local_volume_bootstrap.py |
| runtime.recovery. | 4 | 2 | apps/cli/main.py; propio |
| runtime.resumer. | 2 | 2 | apps/cli/main.py |
| runtime.sweeper. | 6 | 3 | propio |

No sumar filas como universo total: prefijos selectivos. La escasa cantidad de aristas a repositorios refleja limitación de resolución estática de métodos inyectados, no ausencia de acceso SQL, Compose o invocaciones dinámicas. Lectura directa de reconciler confirma más usos a través de atributos. `test_w08_durable_context_boundary.py` L60–216 (lectura focal de declaraciones/asserts, sin ejecución) contiene casos de reopen, replay, tamper, rollback, tx externa y ausencia de autoridad de provider; no acredita migración P2. `test_pppr_local_compose_parser.py` L12–41 sólo config efectivo, no Windows exe. CI PR100 técnico permanece histórico, no extrapolar.

#### 14.1. Índice de fuentes P (blobs de lectura GitHub)

| Ruta | Blob | Rango focal |
|---|---|---|
| docker-compose.yml | `07d1fc1a8f31e4c10ffe52b4882e5303604f72c5` | 1–261 |
| docker-compose.runtime.yml | `103fa62f73a3acc31df0d6dc3efe38b01b260a1a` | 1–104 |
| docker-compose.local.yml | `1453f8321ef25dfae8da9960b224132f7de2f055` | 1–114 |
| Dockerfile | `da0a35f60abd571a1a24bb594e35cdbca00ca112` | 1–30 |
| pyproject.toml | `eb879608e13931506a623be791b9d28b47a59183` | 1–58,108–125 |
| infra/db/bootstrap.py | `c08bbe52389419fa76476ec60088c65914b65958` | 1–76 |
| infra/db/local_volume_bootstrap.py | `455d059227602c43239d80a26b136dfbf523f8a5` | 1–23 |
| infra/db/volume_ownership.py | `d6a1faa6c771b238c58b1dd540c39c9f258a785d` | 1–62 |
| infra/db/schema_fsm.sql | `b0d51bc7919344d15eba954bc8ef1a7bfae250f3` | 1–14 |
| infra/db/schema_queue.sql | `d42330ba0b105b31b13123fd0e1751c2c3249d85` | 1–78 |
| infra/db/schema_event.sql | `8bbff2d5fa39d49a20cfed48a21a480575b4d2d0` | 1–23 |
| infra/db/schema_materialized.sql | `6ee2392eebd21741c8c9047f436a76e6775306a9` | 1–31 |
| infra/db/document_repository.py | `d5c3f89f0fc20eacfd1a27b5cf9557ec6cb00cc3` | 1–74 |
| infra/db/event_repo.py | `b96f99f9c2ec7794168b59146135d099df92035e` | 1–64 |
| infra/db/materialized_repo.py | `462bd05343747042bd883a3c4da7c9775d381f65` | 1–72 |
| infra/db/context_snapshot_repo.py | `107048cc8ffd8f4ca2931f019d7f74f6e12ab9f2` | 1–118 |
| infra/db/system_repo.py | `f664cbfa606912e6ee393d5e24522cf60692e3e2` | 1–53 |
| infra/db/assembly_recovery.py | `9db48090e349bf5e3ca4cdb719ffa24a3eccb319` | 1–297, focal de funciones y efectos |
| apps/daemons/reconciler.py | `f3a014311ef851022e00268addb16f7213218e70` | 1–404 |
| apps/cli/main.py | `d437a4cd416b7edf2ee8802bc5e506b8682cf1b2` | 29–168, focal de entrypoints |
| core/execution/handlers.py | `abf6f1e732039882f02a9a2704f80191736f7100` | 1–216 |
| core/ast/registry.py | `eb9ecf46ea252dbf3d2bd7bee3bef48e819dae2b` | 84–202, focal |
| tests/integration/test_pppr_local_compose_parser.py | `4316f63f4a1a320535e195587652fea79954df4b` | 12–41, focal |
| tests/integration/test_w08_durable_context_boundary.py | `c01911f0d2f138cdf531bb17b52e7857475e094b` | 60–216, focal |

#### 14.2. Índice de fuentes upstream (commits exactos; no instalaciones)

| Repositorio/commit | Ruta | Blob / anclaje |
|---|---|---|
| opendatalab/MinerU M | mineru/backend/analysis/pdf/pipeline.py | `01cd1b4ce161cb6536f77864f717d4e1de74a691` L44–144 |
| M | mineru/model/runtime/execution.py | `9be209e505e439cd9709d7590113c2f78905266b` L12–53 |
| M | mineru/model/runtime/memory.py | `06736bb817ef24bc234744bc1b81fde233f4870a` L32–84 |
| M | mineru/model/runtime/hybrid.py | `6de72771e8dd716b99cff0b458826f51fb704025` L206–262,368–397, focal |
| M | mineru/model/runtime/ownership.py | `9d300e2e6c4f0fa8a1a21eb1d8caca69dba19e0b` L23–60,91–145 |
| OpenBMB/MiniCPM-OCR SDK1.0.4 | sdk/minicpmvocr/backends/client.py | `6beab02564f29e17e49e83974a486b6adac1beca` L38–229 |
| ggml-org/llama.cpp b12024 | tools/server/README.md; README-dev.md | URL raw exacta §12.5, documentación, no blob rehash en este incremento |

M, SDK y b12024 commits fijados §12.5; la web no recuperó algunas fuentes raw y se resolvió mediante GitHub para M y SDK. Fuentes externas conceptuales de SQLite/Docker/PyInstaller figuran en §12.2–6; no se imponen versiones recientes al producto. Relectura HITO0.2 V7 §7.13/§evidencias de composición, HITO0.3 y 0.4 v0.1, principios canónicos; no reinterpretar ratificación condicionada como adopción. Fuente exacta de host sigue privada/offline; no prometer que todos los binarios o APIs en tag coincidan con instalación actual. No se ha auditado íntegramente toda licencia ni inventario de dependencias.

#### 14.3. Pendientes antes de FROZEN

1. Censo residual de 20 módulos propios y funciones aún no estudiadas de módulos parciales (incluyendo control repo G3 load, runtime authority, core ports/state/invariants/cancellation, visibility, context boundaries, semantic classification). Localizar tests focales G3/G5/reconciler y consumers de dependencias de producto/lab; no convertir aristas escasas en prueba de código muerto.
2. Completar lifecycle de fachadas públicas exactas E3/DocVortex, ownership SDK, E1 backend/launcher y T2 b12024 vs b11901, evidencia guardas originales y efectos de cancelación/terminación; identificar límites no verificables y destinos. Sin pruebas experimentales ni tuning. Reconciliar bootstrap/rutas/archivos/capacidad de recuperación local en interfaces. Profundizar impacto legacy de event/materialized/document repos y mecanismos históricos F18, sin diseñar schema ni borrar componentes.
3. Matriz integral de alternativas y ventanas de fallo, hipótesis terminales y cierre metodológico. Transmitir requisitos de publicación G5 a 0.5, ciencia/recursos integral a 0.6, decisión normativa y plan a R5.1. No declarar equivalencia de migración ni certificación de EXE antes de R5.3–5.5.

### 15. Dictamen provisional de incremento 2

**IN_PROGRESS v0.2.0.** 43 evidencias acumuladas, 3 GAP P1 existentes (reforzados, no nuevos artificiales), 5 DC conservados; 26/46 módulos de censo con primera lectura focal, no cobertura total. Se descarta la necesidad conceptual de SQL servidor, Docker como requisito de todo worker y reinvención indiscriminada de persistencia. Se prioriza estudiar SQLite embebida + evidencia física y orquestación foreground con procesos nativos supervisados por fase/capacidad; ninguna topología ni motor de empaquetado aprobado. La depuración será significativa en fronteras y consumidores, pero su extensión debe determinarse con evidencia y un plan de sucesión, no un borrado masivo. El código G3 conserva capacidades de valor y el producto todavía carece de composición acreditada local. No se modifica Git, código, tests, esquemas, instalaciones, modelos, Docker, recursos o HITOs previos. No se ejecutaron modelos/tests ni comandos de producto; no se declara FROZEN. R5.0 IN_PROGRESS, 0.1–0.3 FROZEN integrados, 0.4 IN_PROGRESS, 0.5/0.6 y R5.1–5.5 NOT_RUN. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED.

### 16. Tercer incremento — autoridad efectiva común, lifecycle nativo y disposición de cierre

**Baseline revalidada en este incremento:** `pipeline-professionalization` = P `80b238e887ebef61c440dd604779dce337746caf`; `main` = `3aee1bc0a4c1d17f4c668b46fa28745436bd0648`; 0 PR abiertos. Se reabre el archivo v0.2.0 local de 735 líneas, el censo §9, la continuidad V7 §06 y las obligaciones de 0.2/0.3; se conserva la historia de checkpoints §§1–15. La cabecera y este cierre suceden sus estados provisionales. No es nuevo diseño, no se cambia P. Los documentos F18 históricos y principios se conservan como referencias ya cotejadas en §§1/8; no se promulga sucesión.

#### 16.1. Censo residual: capacidades existentes frente a declaraciones

Los 20 módulos pendientes de primera lectura del censo original fueron recuperados por GitHub en P. Se verifican los cuerpos relevantes, no sólo nombres. Se reabren además los rangos faltantes de control_repo, staged_publication, profile_store, worker legado y frontera G5. Los IDs E previos no se reasignan. Los nombres de módulos no acreditan capacidades. Los cuatro módulos core/execution/{__init__,event_log,invariants,job_model}.py, infra/db/__init__.py y runtime/__init__.py son blobs vacíos (6 en total, no «seis invariantes implementadas»). No inferir ausencia de la capacidad de otros módulos a partir de archivos vacíos.

| Módulo propio residual en P | Blob | Lectura / consecuencia |
|---|---|---|
| core/execution/__init__.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío |
| core/execution/admission.py | fceafe82def7fece84c4fa7e2f111dfe0b629a83 | 1–82: puerto RSS, ALLOW/HOLD/REJECT, mecanismo no política del host |
| core/execution/backpressure.py | f8350ecef2cba4f0fa8cb9984112dacfc11ed746 | 1–66: pausa; no límite físico de cola demostrado |
| core/execution/cancellation.py | 479144d625f9d91f6c73558ccb937215ff044b00 | 18–89: Event propio y parent, checkpoints/reset; no interrupción nativa |
| core/execution/constants.py | a34b074318504953b2d330e7ce29213f7eb06d54 | 1–7: projection version=1, no versionado global de todos contratos |
| core/execution/context_boundaries.py | b68bcfdc84c1851a21d30b39a4f69020bdba9195 | 1–122: catálogo estático de seis fronteras; comentario no prueba thread safety ni obliga DB por frontera |
| core/execution/coordination.py | 281baa176fce61c1c9e5902854880d483e23ad93 | 1–62: stop y bridge_ready; frozen contiene Events mutables, es mecanismo operacional, no DTO científico |
| core/execution/effect_guard.py | 39062e1ded599a19e8923c9da3e6889a24f632c1 | 1–96: ContextVars preefecto/audit y permiso comercial one-shot; no extrapolar permit free-tier a toda inferencia |
| core/execution/event_log.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío, journal físico reside en otro lugar |
| core/execution/exceptions.py | 7a976ae5fd5cef226cd7169f8fbb4a685062721f | 1–177: no-start explícito, pérdida lease, cuotas, extracción, malformado, agotamiento, cancelación; clase no prueba causal |
| core/execution/invariants.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío |
| core/execution/job_model.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío |
| core/execution/ports.py | e878ab91435483d2564deeface58a88afc90312c | 1–132: puertos históricos, TaskLease y G3UnknownEscalation; no contrato integral G3 actual |
| core/execution/semantic_classification.py | 31cf524ef9ac31f13ba5a4f01175e3248a00b374 | 1–92: clasificador puro por PENDING/GENERATED; límite de evidencia histórica |
| core/execution/shutdown.py | 152780ee74f24c1beaba71721fcae7990e577c87 | 1–55: clean deriva de boolean y errores; no join efectivo/exit de proceso acreditado |
| core/execution/state.py | ed450a0118d1aece9fe11c20cb4e15f78071ceb5 | 1–142: transiciones puras, estados terminales, comandos frozen; intención no permiso físico |
| core/execution/visibility.py | 5cdd0e681cc75bd4d63b87055de38020dfe30912 | 1–77: estados observables, TaskOutcome, tiempo monotónico; no fuente durable de verdad |
| infra/db/__init__.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío |
| runtime/__init__.py | e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 | vacío |
| runtime/operational_visibility.py | a24ed58c9c3288c75dc40f7f9ade83c5dacc396a | 1–44: log task abreviado, fallo sink logueado; no sustituye evidencia de autorización |

**Reconciliación del censo:** 16 + 10 + 20 = 46/46 módulos con lectura focal o constatación de vacío. La cobertura es por módulo y responsabilidad pertinente, no certificación exhaustiva de cada rama o símbolo. Los rangos anteriores §§10/14 se mantienen; en este incremento se revisan control_repo L103–212,249–346,473–542,747–781,930–1087; staged_publication L1–123,236–260; profile_store L1–29,179–210; apps/llm_workers/__main__.py L294–429; apps/compiler/__main__.py L107–181. Se verifican también declaraciones de funciones de estos archivos para no confundir módulo y camino efectivo. Ramas internas ajenas al mandato, runtime de dependencias binarias, ejecución dinámica, acceso a DB viva, consumidores externos y la totalidad de tests no son verificables aquí; no se afirma ausencia de consumidores ni equivalencia de eliminación. Grafo G conserva 948 aristas resueltas hacia runtime/core.execution/infra.db, 100 callers, 52 no-test (370 aristas), 48 tests (578); 8.869 llamadas no resueltas y 1.405 sitios dinámicos/efecto globales. Análisis focal, no reescritura del universo.

| Callee prefijo | aristas no-test/test | Lectura y cautela |
|---|---:|---|
| core.execution.semantic_classification. | 0/13 | Sólo test_semantic_classification resuelto; no acreditar no uso dinámico |
| core.execution.context_boundaries. | 6/0 | Autoconstrucción catálogo; documentación no topología en ejecución |
| core.execution.cancellation. | 3/23 | Worker histórico y módulo propio; no transporte nativo |
| core.execution.coordination. | 2/6 | Worker legado, tests backpressure/shutdown |
| core.execution.effect_guard. | 1/12 | Sync bridge y tests free; guarda se propaga dinámicamente a wrappers según 0.3 |
| core.execution.ports. | 7/8 | control/event/materialized; DI/métodos no exhaustivos |
| runtime.settings. | 0/0 | No aristas resueltas, no activar flags ni concluir retiro por esto |
| runtime.operational_visibility. | 2/5 | Worker legado y tests visibility |
| core.execution.state. | 13/10 | OCR, engine, assembler, handler, reconciler, recovery, resumer, publication |
| infra.db.control_repo. | 43/147 | OCR, CLI, engine, compiler, reconciler, worker legado, chaos_runner, waste_t1_wrapper y propio; 22 rutas test distintas según CSV |

#### 16.2. Frontera demostrada: selección del documento frente a autoridad preefecto

**Finding emergente GAP-0.4-04, P1.** P control_repo L1010–1049 y L1051–1086 excluye toda generación PROCESSING con alguna tarea LLM `G3_EXTERNAL_UNKNOWN`. El comentario declara envenenamiento de la generación, no sólo de esa fila. `test_g3_b4_3b_publication_recovery.py` L295–328 construye dos tareas, una UNKNOWN y otra de estado parametrizado, y verifica ambos selectores, sin llamar foreground. En cambio CLI pdf_product L234–242 invoca directamente run_pipeline cuando documento PROCESSING; engine L232–262 forma runnable_rows con PENDING/RETRYABLE_ERROR sin negar UNKNOWN preexistente; L263–282 pick_task/stage; L367–388 reporta UNKNOWN después del trabajo. Control repo L543–578 reclama por documento/AST/worker/state/lease, no incluye exclusión por UNKNOWN de otro chunk ni estado FSM. L580–617 verifica lease/tarea/manifiesto/ausencia receipt de esa fila, no la condición de generación. Por tanto, con una fila UNKNOWN y otra traducible PENDING, existe trayectoria estática directa que permite procesar la segunda aun cuando el selector daemon excluye la generación. No afirma que UNKNOWN vuelva a PENDING, que se duplique esa solicitud, que se llegue a publicación completa ni que el caso haya sido ejecutado. El test W06 L253–319 protege el intento UNKNOWN aislado; no inferir que prueba toda combinación de filas y entradas. No atribuir tasas de fallo. La barrera de publicación sigue requiriendo cobertura total homogénea. La diferencia contradice el criterio declarado de autoridad de generación y la ruta común del Scope §2/4. Debe reconciliarse el alcance de suspensión (generación completa vs unidades independientes bajo política explícita) y aplicar la decisión uniformemente antes del efecto, incluyendo carreras y revalidación después de esperas. R5.1→R5.2/3; no parche ahora. No enmendar 0.1–0.3 congelados; es hallazgo de su consumidor operacional en P.

`classify_external_effect` L69–92 CONFIRMED por has_generated_event, NOT_STARTED por PENDING, resto UNCERTAIN. En legado `mark_zombie_recovered` L959–987 devuelve a PENDING si no G3; estado actual no prueba historia física. `EventPlaneRepository.get_latest_event` por node_id y no attempt-bound; no universalizar su boolean a G3 ni a OCR. En G3 la recuperación PRESERVE se deriva de manifiesto con checksum/identidad/tipo (L747–781), sin atribuir valor lingüístico; UNKNOWN conserva intento y no autoriza retry. Distinción no-start, receipt confirmado y incertidumbre se mantiene. `CancellationToken` es cooperativo y necesita checkpoints; `ShutdownReport.clean` no demuestra que thread/proceso salió (bridge join 2s no verifica is_alive); no inferir fuga observada. `TaskLease.absolute_deadline_monotonic` no constituye por sí mismo timeout físico, no persistible como reloj de pared. `DocumentCommandHandler` usa FSMValidator y CAS, pero CAS de documento no equivale a lease de tarea/efecto; G5 tiene frontera particular. `ControlPlanePort` expone APIs legacy no todo G3; adaptar frontera al producto real sin introducir puertos especulativos. Logging operacional no es un segundo journal autoritativo; errores de sink no deben borrar evidencia mínima.

#### 16.3. Persistencia: confirmar qué se puede recuperar y qué no

Control repo L249–346: identidad de tarea derivada de document_id/ast_hash/chunk_id, SHA truncado 24 hex con chequeos de duplicado y pertenencia; no identidad de intento ni perfil por sí sola. Enqueue verifica plan, filas exactas, conflicto de bytes y rechaza legacy sin manifiesto; replay no reinicia tareas. L103–189 registra audit por task_id/execution_id y digest, condición owner/expiry; permiso witness comercial exige no tx externa y reserva única. El registro de intención/admisión no demuestra inicio, resultado ni cargo; el guard en último punto de I/O sigue necesario aunque se retire FinOps. L473–542 carga TODAS las receipts, verifica cobertura, estado, vínculo execution_id, respuesta parseada, digest y root_config/generation_binding cuando requerido; PRESERVE nulos, no generar evidencia artificial. No vuelve a reconstruir todo request ni coteja audit en ese método; no es oráculo científico. El campo llamado raw_response en G3 puede contener envelope ya restaurado por bridge (0.3), no necesariamente bytes nativos de proveedor; conservar N de inferencia donde sea necesario para auditoría, sin duplicar indiscriminadamente datos.

Staged publication L35–121,124–260: calcula proyección derivada de plan y respuestas, hash de miembros/origen/orden y digest de manifest; verifica igualdad exacta de filas y versión, no simplemente cuenta. Publica proyecciones + registro en materialized.db; finaliza queue con CAS de receipt/ejecución/versión y cobertura homogénea, no requiere lease vivo después de receipt confirmado. Si todas COMPLETED verifica publicación ya persistida; si falta/deriva, falla cerrado, no vuelve a inferir automáticamente. FSM cambia en tercer paso. Esta es garantía de recuperación local bajo fronteras observadas, no de cross-file atomicity ni power loss. Mat repo consumidor de G5 valida hash de texto pero necesita relación global al manifest/receipt; transferir a 0.5. Profile store L179–210 valida hash y diagnosticos; ausentes permanecen None; conserva peligro de asociación por sólo document_id al seleccionar generaciones. SQLite connection factory no habilita FK explícito; el esquema declara FOREIGN KEY, no presuponer enforcement por DDL. La edición privilegiada o pérdida/corrupción física no queda cubierta por checks de consistencia solamente.

Legacy worker L294–429 usa node_id como AST node, replay por contenido/prompt/model y crea exec_id local; journal generado antes de materializar, cancelación por checkpoints; puede retornar COMPLETED aun si CAS final falla (L401–413). `mark_cqrs_reconciled`/`mark_zombie_recovered` declaran protección G3 y ejecutan sobre processed_reconciliation_commands en conexión de queue; la DDL base de esa tabla está en schema_materialized.sql L15–19. No asumir tabla creada por bootstrap en queue ni diagnosticar un fallo observado: puede haber estado histórico/migraciones/fixtures; disponibilidad efectiva legacy no verificable sin estado real. Reconciler G3/G5 bifurca antes de legado; su función útil no depende de mantener un journal legacy universal. No retirar código hasta verificar consumidores y disposiciones. G5 worker L107–181 posee lease, heartbeat 30s separado, artefacto privado, publish con fence; cierre heartbeat join 2s y limpieza sólo privado. La frontera `os.replace`→commit y atomicidad WAL multiarchivo queda a 0.5, no resolver render aquí.

#### 16.4. Lifecycle de las fachadas exactas y límites de composición

**MinerU M 4.2.0:** `mineru/__init__.py` L23–67 exporta lazy parser; `mineru/parser/__init__.py` L29–58 función pública parse/parse_async crea MinerUParser. `mineru/parser/mineru_parser.py` L52–141 prepara config propia y llama doc_analyze, sin owner/close de modelo visible en esa fachada; L143–156 lee bytes completos. No inferir del contexto API server que esta llamada crea ownership. `model/runtime/local_cache.py` L19–31,51–110 es determinante: resource.pinned o propietarios/padres evitan colectar; al pedir modelo sin parent/owner se marca pinned; release_owner retira sólo recursos no referenciados, libera referencias y gc (ORT/Torch sin close uniforme). Es una capacidad útil de reutilización, no garantía de liberar RAM por documento. La fachada analizada no promete cancelación dura ni desalojo. La cadena completa de activación de runtime_owner en todos los modos no se afirma agotada; no invocar internals por supuesto. Aislar por proceso de fase es candidato si no existe contrato público suficiente de unload y cierre acotado. No imponer reinicio por página ni ejecutar modelo.

**DocVortex D 0.6.21:** `document/pdf/_document.py` L319–351 lee o retiene bytes, caches de geometría y snapshots débiles; L435–479 render session lazy, parámetros threads/timeout fijados en primera creación; close libera sesión y handle PDFium, no vacía por sí mismo todo el pool global ni los bytes retenidos por la instancia. `render_session.py` L43–128 disposición de worker (join/terminate/kill, registro atexit), L241–275 lifecycle, L289–375 espera/creación, L457–548 render con deadline y limpieza; L551–618 cancel cierra sesión, pide liberar input, reutiliza worker si recibe ACK, dispone si no; espera por otro prestatario de input sin timeout visible L605–606. No confundir cierre de sesión con fin de todos los procesos; no promete cancelación de ONNX/OCR. Dado multiprocessing interno, incluso un EXE foreground puede tener hijos; controlar árbol de procesos no es distribución multi-node. Reusar render/recortes si acreditan identidad y geometría, no duplicar motor.

**MiniCPM SDK E 1.0.4:** fachada `sdk/minicpmvocr/__init__.py` L9–46 y pipeline/__init__ L3–26 exportan prepare/infer/layout/pipelined_run. `backends/__init__.py` L56–83 rechaza auto_start explícitamente: el servidor debe existir y create_backend sólo devuelve VLMClient; cierre cliente no es kill servidor. `pipeline/staged.py` L46–83 detector start/stop, L327–336 engine.start, L386–430 pools, L469–474 finally engine.stop. `pipeline/overlapped.py` L39–62 pool, L93–176 parámetros y recursos, L283–342 cola/pool, L437–458 drain/join de workers sin deadline en ciertos caminos, detiene sólo recursos propios; no imponer doble scheduler, paralelismo por tenerlo disponible ni garantizar cierre de SDK remoto. No equiparar layout_run propio E1 con layout-only de E3. Proceso propio de llama-server gestionado por launcher, sesiones y operaciones nativas no son autoridad científica. DQ-B queda delimitada: SDK internals no son API de sustitución de layout ajeno; evaluación de invocación regional pública y política de retry, cola y recursos requiere futuro contrato por perfil, no ensemble ni integración nueva en auditoría.

**llama.cpp:** tag b11901 resuelto a `5320c87ff0d994845b44ce7976f10055ec697447` (L1), b12024 a `ddf48f85c933c1f438212a02eb21e7b001d2d37d` (L2, ya fijado). L1 server-context L645–671,3033–3042; L2 L656–683,3089–3098. Ambas revisiones procesan CANCEL por id_target y liberan slot; el release marca IDLE y limpia prompt sólo en condiciones determinadas; no es descarga del modelo. `server-queue.cpp` mismo blob en ambas, L132–136,368–382,551–621: terminate señaliza cola, cleanup elimina pendientes, reader.stop descarta espera y postea CANCEL prioritario; envío de cancel no es recibo de parada física ni plazo máximo. Se acredita capacidad interna, no que todos los cierres HTTP lleguen a ese camino, ni que los endpoints históricos expongan cancelación durable correlacionable. Resultado completado, texto truncado, pérdida de transporte y slot libre son hechos distintos. Mantener T2 native template/IDs/EOG y E1 main+mmproj+draft separados; no reutilizar por nombre de binario, ni atribuir DLL/identidades idénticas por compartir blob de cola. No activar router, multi-slot, speculation o caches de traducción. T2 runtime de investigación no proporciona garantía de continuación semántica durable de /completion; si resultado confirmado se reusa receipt; si no, resolver incertidumbre por evidencia y política autorizada.

**Host Windows y empaquetado:** documentación primaria [Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects), [AssignProcessToJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject), [PyInstaller common issues](https://pyinstaller.org/en/v6.21.0/common-issues-and-pitfalls.html). Job Objects permiten agrupar descendientes sujetos a sus límites y terminar asociados con cierre del último handle si se configura KILL_ON_JOB_CLOSE; breakaway, handles, creación/asignación y job anidado importan. No es garantía universal de contención, egress, VRAM o semántica de cancelación. Candidato nativo fundamentado por uso histórico de Job, no escribir supervisor propio desde cero ni seleccionar binding todavía. Multiprocessing en app frozen usa sys.executable; freeze_support y protocolo de spawn, rutas de DLL y entorno nativo requieren validación específica. Esto no vuelve obligatorios contenedores ni descarta empaquetado en carpeta. R5.5 elige tecnología con evidencia; no fijar PyInstaller ni instalar. Guardas históricas y source code no equivalen a binario actual.

#### 16.5. Recotejo de evidencia histórica: composición y recursos reales

Se reabrieron los summaries extraídos de R4.5 D06 y R3.4 T2 en V7 (sin ejecutar scripts ni acceder al host). E1 D06 summary SHA256 `023f253931c95c9279657363a9ff65abc5fc100feaa1b2d6b304850e89a9b5d9`: returncode 0, active_processes_at_return 0, peak_job_commit_bytes 6073004032; server_args CPU0 offload, ctx8192, parallel1, main/mmproj/draft, spec draft-dspark, 6 threads, SDK workers1. E3 D06 SHA256 `f9c95d8d35c546618d7426fcbb85a67058f037ab3a7703b719ea0fb5f449b1a2`: returncode0, active_processes_at_return0, peak_job_commit_bytes 3646251008. Estos son testigos de retorno de Job instrumentado por separado, no garantías de todos los errores, procesos externos ni liberación inmediata de memoria. E1 74 paquetes declarados, E3 119, 46 nombres comunes de los cuales 45 misma versión reportada, PyYAML 6.0.2 vs 6.0.4; E1 onnxruntime 1.32.0, E3 onnxruntime-directml 1.24.4. Paquetes distintos con import/runtime relacionado no acreditan incompatibilidad observada ni coexistencia en una sola instalación. No forzar un venv único o uno por modelo; evaluar compatibilidad de dependencias, rutas DLL, carga fría y coste de distribución. No eliminar instalaciones ni pesos. T2 R3.4 summary SHA256 `1693a2df3d215fba9030c2c4a82f73b061f8336a2b45e0e84f82f279133d88b5`: own_server_stopped true, returncode0; 10590982144 B libre preflight y 10590507008 B mínimo durante sesión, post 10593030144 B (aprox 9.86 GiB), por debajo de la reserva 10 GiB de R2 pero sesión R3.4 declara sus propios límites (workspace 268435456, disk margin 1048576, RAM reserva 6576668672 B); no acusar violación de contrato de otra campaña ni convertir en política de producto. Carga 2.578s y una sesión focal 48.922s no benchmark de carga repetida ni E2E.

Suma aritmética de las entradas de recursos de §2.1 para E3+E1+T2 = 12.859.104.637 B (~11.976 GiB), sólo subconjunto de archivos reportados, no espacio adicional requerido, ni huella instalada, ni suma de picos RAM, ni deduplicación acreditada. No sumar discos libres de estratos ni prometer que caben simultáneamente en host. Hay que contar binarios, entornos, wheels, cachés y Tectonic, PDF/recortes/temporales, WAL y backups, peaks de publicación, modelos ya existentes y espacio de actualización. Prohibido elegir por velocidad/memoria si se pierden invariantes STEM. Medir escenarios de selección, no exigir adquirir todos. Perfil compuesto E3/E1/E0/T2 sólo si elegibilidad/contrato/división de responsabilidades acreditados; orden secuencial plausible con release real, no imponer solapamiento o tratar todas las regiones por dos extractores. No construir otro extractor, reconciliación ML rutinaria ni autorizar al traductor a reparar extracción. Conservación física/nativa y autoridad lógica única antes de inferencia; checkpoints de etapas pueden preservar evidencia parcial sin declararla completa. E1 D06 y E3 D06 separados, composición y 40/500p NOT_RUN.

#### 16.6. Matriz de simplificación y falsadores de decisión (no ADR ni plan)

| Alternativa | Beneficio verificable conceptualmente | Coste/riesgo y criterio de descarte |
|---|---|---|
| A: mantener cuatro planos SQLite + otros stores y todos los daemons | Reutiliza barreras actuales; permite aislamiento histórico | Coordinación, ATTACH, ventanas de commits, scheduling y rutas asimétricas. No adoptar por inercia; exigir necesidad y equivalencia en host. |
| B: persistencia SQLite embebida consolidada + artefactos físicos, un servicio común foreground y procesos nativos por capacidad cuando necesarios | Posibilidad de transacción local unificada y evitar servicios permanentes; CLI ya usa unidades de trabajo directamente; almacenamiento recuperable sin SQL servidor | No demostrado schema, migración, concurrencia o performance. No sustituir SQLite por journal propio si no hay ventaja medible. Si no conserva identidad, fences, recuperación y utilidad, rechazar o adaptar. |
| C: checkpoint por archivos sin DB | Evita dependencia SQL en superficie, posible para job simple | Concurrencia, actualización atómica de varios datos, versionado, enumeración, crash y durabilidad exigen contrato; no crear mini motor transaccional por estética. Sólo con ventaja demostrada y garantías equivalentes. |
| D: mantener SQLite separada por función con foreground único | Menos migración inicial, misma ruta sin exigir daemon permanente | Mantiene ventanas multiarchivo, exige recuperación explícita. Alternativa si B no aporta valor suficiente o resulta desproporcionada. No mantener dos rutas productivas. |

B tiene mayor interés de investigación y evaluación en R5.1, no selección. No prescribe cantidad final de archivos SQL, schema, nombres ni migraciones. Separación lógica de responsabilidades no exige separación física, ni consolidación física exige god-object. Mantener puertos realmente utilizados y núcleo funcional; no una interfaz por futuro proveedor. Conservar resultado confirmado, linaje, estado mínimo y autoridad de intento; derivar proyecciones deterministas donde necesario, no guardar duplicados por costumbre. Retiro de event/quotas/daemon/sweeper/watchdog/legacy sólo condicionado a consumidores, recuperación y sucesión formal. No mover SQL a core. Los datos científicos no deben variar por optimización operacional no declarada; opciones con efecto posible sobre generación se identifican en configuración. No copiar a un nuevo producto el compose Linux, sus fixtures o credenciales. Docker queda opción de verificación reproducible si aporta valor; no dependencia productiva sin evidencia. API/CLI/EXE una ruta y selección común, incluso reanudación/diagnóstico. No diseñar API, UI o instalador aquí.

| Ventana de fallo | Evidencia mínima para resolver | Resultado requerido / falsador de alternativa |
|---|---|---|
| Antes de admitir/cargar | identidad fuente/config/recursos y no inicio demostrable | rechazo o espera sin efecto; no crear intentos artificiales ni reservar recursos indefinidamente |
| Durante extracción o recorte | productor, unidad física, ejecución, evidencia N parcial separada | no publicar autoridad lógica completa ni inferir cobertura; retomar sólo si contrato válido |
| Tras admitir, antes de I/O | permiso vigente y evidencia positiva de no inicio | retry acotado según política; sin falsa certeza por TTL |
| Solicitud/resultado perdido | intento y alcance de incertidumbre, identidad de proceso/servidor | no retry ciego; resolver o escalar; igual política en todas entradas |
| Respuesta válida antes de persistir | confirmación aún ausente; no confundir response con receipt | no declarar progreso confirmado; preservar incertidumbre recuperable |
| Receipt durable antes de proyección | identidad exacta, totalidad exigible y verificación | aplicar derivadas sin nueva inferencia; detectar conflicto y no sobreescribir |
| Proyección antes de FSM | publicación comprometida + receipts + CAS | replay verificable o rechazo explícito; no confianza por conteo |
| Proceso detenido/cliente cerrado | prueba del alcance de terminación y liberación pertinente | no inferir no inicio ni éxito científico; no matar procesos ajenos; re-admitir siguiente fase por recursos reales |
| PDF temporal/rename antes de commit | artefacto privado, autoridad y generación, integridad de destino | resolución física en 0.5; no devolver PDF de otro perfil ni medio terminado |
| Power loss/IO físico, disk full, reanudación con otra versión | modelo de fallos declarado y evidencia recuperable, compatibilidad explícita | no prometer durability universal; conservar/cuarentenar y no migrar/sustituir silenciosamente |

La migración o retiro real requiere decisión de sucesión y plan aprobado, preservar fuentes y estados históricos, evaluar si el producto necesita importar resultados previos o mantenerlos aislados; no afirmar migración obligatoria ni borrar datos. Verificación prospectiva positiva y negativa en R5.3 de crash por fronteras, generación alterna misma fuente, proceso hijo, cancelación, no egress, presión de disco/RAM y restart; evitar batería de tests sin relación con invariantes. R5.4/5.5 verifican paridad de entrada, packaging, actualizaciones y rutas. No ejecutar dichas pruebas en este hito.

### 17. Registro incremental de evidencias v1.0.0

Se agregan 17 filas E-0.4-044…060, sin renumerar ni modificar las 43 precedentes. Severidad según impacto de frontera (no incidencia medida). R5.1 decide; ninguna solución se incorpora por este cierre.

| ID | Sev. | Observed | Required | Decision / destino |
|---|---|---|---|---|
| E-0.4-044 | P2 | Seis módulos vacíos y catálogo de contextos; censo 20 residual §16.1 | Capacidad demostrada por implementación y consumidor, no nombre | DC-E/B, censo completo focal; no borrar por nombre |
| E-0.4-045 | P2 | Puertos RSS, backpressure y TaskLease históricos; no límite de cola por mera SQLite | Admisión efectiva y recursos físicos verificables | GAP-01/DC-A |
| E-0.4-046 | P1 | CancellationToken checkpoints, ShutdownReport clean por retorno/errores, bridge bounded join | Cancelación física y estado causal verificables | GAP-02/DC-C |
| E-0.4-047 | P1 | semantic_classification PENDING→NOT_STARTED; legacy requeue L959–987 | No equiparar estado reencolado a no inicio; clasificar por intento | DC-C/E; GAP-02; no afirmar consumidor efectivo |
| E-0.4-048 | P2 | FSM pure graph + handler/CAS; puertos no cubren toda autoridad G3 | Una frontera de permisos y persistencia explícita | DC-E, no conservar shape por costumbre |
| E-0.4-049 | P1 | Selectores L1010–1086 niegan generación UNKNOWN; CLI→engine→pick L234–242/232–282/543–617 no ese filtro; tests de selectores | Misma política de autorización de generación en todas entradas | GAP-04, DC-C/E, R5.1→R5.2/3 |
| E-0.4-050 | P2 | L103–189 admission journal inmutable; witness exige tx propia/reserva única | Distinguir intención, admisión física, ejecución y resultado | DC-A/C/E, preservar guarda no cuota comercial |
| E-0.4-051 | P2 | L249–346 plan/tareas exactos; L473–542 verificación receipts y binding | Identidad y replay verificables bajo contrato nativo | DC-D/E, GAP-03; raw_response no N íntegra garantizada |
| E-0.4-052 | P2 | staged_publication L35–121/236–260: digest por plan/filas, finalización CAS; perfil hash por fuente | Confirmación local, derivadas reproducibles y generación inequívoca | DC-D/E, 0.5 |
| E-0.4-053 | P2 | Legacy event/projection/worker y tabla reconciliation DDL en materialized, SQL de control en queue; fixture/estado efectivo desconocido | No retirar journal/daemon ni confiar en claim sin reconciliar consumidores y migración | DC-E; NO VERIFICABLE estado legado real |
| E-0.4-054 | P1 | M fachada parse crea parser sin close de modelo visible, local_cache pinned si sin owner; D PDF lee bytes y render session reutiliza hijos | Control de lifecycle por contrato público, liberar recursos verificablemente | GAP-01/02, DC-A/B/C |
| E-0.4-055 | P1 | E backend prohíbe auto_start; pools staged/overlapped, stop sólo cliente/recursos propios y drain sin cota en ramas | Supervisión explícita y atribución de reenvíos/cleanup | GAP-02/DC-B/C/D |
| E-0.4-056 | P1 | b11901/b12024 cancel interno por task, slot IDLE no unload, reader stop encola cancel | Distinguir entrega de cancel, terminación, release, resultado durable | GAP-02/DC-C/E, no prueba de latencia física |
| E-0.4-057 | P2 | Job Objects nativos y freeze multiprocessing documentados, históricas guardas de Job | Contener árbol propio y comprobar empaquetado; no exigir Docker ni prometer contención universal | DC-B/A, R5.3/5.5 |
| E-0.4-058 | P2 | D06 E1/E3 active_processes_at_return=0; paquetes comunes 46, una versión distinta, ORT distribuciones diferentes | No extrapolar terminación, compatibilidad ni sumar picos; aislar cuando evidencia lo exija | DC-A/B, DQ-A/B/D |
| E-0.4-059 | P2 | Recursos E3+E1+T2 subtotal 12.859 GB decimales; T2 R3.4 disco mínimo 10590507008 B con sus propios límites | Reconciliar capacidad real, cachés y pesos ya existentes; no confundir subtotal con RAM o espacio incremental | DC-A/B, DQ-A/D, 0.6 |
| E-0.4-060 | P1 | G5 heartbeat/fenced rename/commit; tests de ventanas, CLI retorna por fuente | Una autoridad lógica/física, salida atribuible, no falso éxito tras crash o perfil alterno | GAP-03/DC-D/E, DQ-E→0.5 |

#### 17.1. Gaps y candidatos terminales de auditoría

Se mantienen GAP-0.4-01/02/03 P1 con textos/evidencias de §7.1/13. Añadir GAP-0.4-04 P1 (E-049, E-031/032 y evidencia test §16.2) por discrepancia de contrato de suspensión/autoridad en rutas. No es nuevo gap por preferencia de topología ni fallo experimental. Destino R5.1 contrato común de ejecución y recuperación, R5.2 implementación autorizada y R5.3 verificación; impacto cross-cutting. GAP01/02/03 cross-cutting/systemic según superficie. Cinco DC se conservan, refinados: A envelope de host, admisión recursos/medición; B lifecycle y topología local/packaging, elección explícita de capacidades y residencia; C causalidad/autoridad uniforme y relojes/cancel; D identidad y custodia por generación/perfil y atribución de salida; E consolidación/recuperación de almacenamiento, rollback/replay y retiro condicionado. Todos a R5.1, validación R5.3, B a R5.4/5.5, D/E frontera física 0.5. No resolver DC mediante un voto informal de este hito.

| DQ | Disposición final en mandato estático | Destino y por qué no bloquea cierre forense |
|---|---|---|
| DQ-0.4-A | NO VERIFICABLE experimentalmente | Envelope y 40/500p, recursos/licencias/medición actual; 0.6/R5.3–5.5. No acceso host/ensayo autorizado. |
| DQ-0.4-B | RESUELTA para frontera estática focal, NO VERIFICABLE en lifecycle físico | Fachadas, pools, ownership, SDK, cancelación y revisiones leídas §§12.5/16.4; activación de owner en todos los caminos, binarios exactos instalados, dependencias, cancelación física/deadlines, egress y liberación por perfil no acreditados. DC-A/B/C, 0.6/R5.1/3/5; no sustituir tags por main. |
| DQ-0.4-C | RESUELTA censo estático | 46/46 módulos, residual dinámico/consumidores y estado SQLite legado NO VERIFICABLE; DC-E/R5.1 y R5.3. No retirada aprobada. |
| DQ-0.4-D | NO VERIFICABLE | Elegibilidad, recursos/beneficio científico y coste de composición NOT_RUN; 0.6/R5.1/3. |
| DQ-0.4-E | DIFERIDA por frontera | G5 authority estudiada, reconstrucción/anclas/publish bytes y verificación de identidad física a 0.5; DC-D/E. |

| H | Estado final | Fundamento |
|---|---|---|
| H-0.4-A | RECHAZADA | E-004–006/045 |
| H-0.4-B | RECHAZADA | E-007/008/055–056 |
| H-0.4-C | RECHAZADA | E-008/017/046/056 |
| H-0.4-D | CONFIRMADA estáticamente en frontera | E-016/018/051/052; no ensayo ni garantía universal |
| H-0.4-E | RECHAZADA | E-011–013/052/060 |
| H-0.4-F | RECHAZADA como necesidad conceptual | E-021/042/054; composición concreta no acreditada |
| H-0.4-G | NO VERIFICABLE | DQ-D |
| H-0.4-H | RESUELTA como factibilidad candidata, no equivalencia acreditada | CLI foreground + receipts + SQLite embebida permiten estudiar simplificación; E-026–037/049/052; equivalencia real H-O NO VERIFICABLE |
| H-0.4-I | NO VERIFICABLE físicamente | E-038–041/054–058 y DQ-B; mecanismos nativos no acreditan garantías de parada/release |
| H-0.4-J | RECHAZADA | E-019/030/033 |
| H-0.4-K | RECHAZADA | E-035/036/043 y SQLite embebida |
| H-0.4-L | RECHAZADA | E-015–018/031/049/060 |
| H-0.4-M | RECHAZADA como equivalencia autónoma | E-034–035/043/057 |
| H-0.4-N | RECHAZADA | E-040/055 |
| H-0.4-O | NO VERIFICABLE | DQ-A/B/C/D, alternativa B no validada |
| H-0.4-P (emergente) | RECHAZADA | Todos los entrypoints aplican exclusión UNKNOWN de generación: E-049, sólo constatación estática condicional |

Cero hipótesis abiertas. No convertir RESUELTA conceptual en acreditación experimental. No se reabre 0.3 ni se altera la prioridad condicionada por composición. DQ-0.1-G (Compose efectivo/host) y residual DQ-0.2-C se reciben explícitamente: static Compose y censo tratados; host y deployment real NO VERIFICABLE, 0.6/R5.4–5.5. La última disposición sustituye el estado abierto de §7.3/13.1, sin editar historia.

### 18. Fuentes incrementales, verificación y cierre

#### 18.1. Anclajes de código P y tests, no ejecución

| Archivo | Blob | Rango/objeto |
|---|---|---|
| infra/db/control_repo.py | 37184d1c9a7035b174e890707eb96f4093808ead | 103–212,249–346,473–542,747–781,930–1086 |
| infra/db/staged_publication.py | 989365a1f23e9723dbe7a682f265a6027ab1382c | 1–123,236–260 |
| infra/db/profile_store.py | 66e2be54403eebe6b31564850b2cd8799af0e253 | 1–29,179–210 |
| apps/llm_workers/__main__.py | ea0bdcd4ed334499c21d8e6e020697fdac06342c | 294–429 |
| apps/compiler/__main__.py | 05738f0a967eca266fee0207821b8efec276d99b | 107–181 |
| tests/integration/test_w06_g3_uncertain_effect_offline.py | e144935892763441853df7da263ec8e6365a5075 | 244–319 lectura directa; declaraciones 134–1020 |
| tests/integration/test_g3_b4_3b_publication_recovery.py | cb5864f97eaa9bd794b387c8316b0ab984720bcb | 295–328 lectura directa; declaraciones 123–329 |
| tests/integration/test_g3_b4_9_reconciler_fencing.py | b56e9525f79ecbd1019a58200b5140d237dbc238 | declaraciones 86–268, no assertions completas |
| tests/integration/test_g5_assembler_lease_recovery.py | 8988d8ba4b40ec4491edbf23b5e171ac2594009b | declaraciones 101–317, no assertions completas |
| tests/integration/test_w08_cli_foreground_single_generation_offline.py | f82774e0bcc312b5d33f679492f9775535d02051 | declaración 174 |
| tests/integration/test_g3_b4_1_worker_coexistence.py | 664ef77da0b7f9e3d1e13cb1a0e830f966893c62 | declaraciones 88–237 |
| tests/unit/test_semantic_classification.py | fb6b01a5d2eb7a1eaa012f9146c09c169f56d1fa | declaraciones 18–116 |

Los módulos de §16.1 tienen blobs y rangos allí; P identifica árbol, no rehash de cada blob local. Los tests nombrados son testigos de intención y alcance; lectura focal/directa indicada, no nueva ejecución ni afirmar que todos pasan. CI PR100 3/3 es histórico en HEAD exacto, no certificación de cambios futuros. No atribuir comportamiento de un test fake a modelo real.

#### 18.2. Fuentes upstream exactas

| Revisión | Archivo | Blob / anclaje |
|---|---|---|
| M 57fd9d073d0b14e3b15d6d203089fc96191ca149 | mineru/__init__.py | 2330d82e98e7c11912252e2a9997da4a72428fde L23–67 |
| M | mineru/parser/__init__.py | 866e457f5cce8470ff9ec0d4c9880dabbcc92f72 L29–58 |
| M | mineru/parser/mineru_parser.py | d5efff247f6e78b4253a5d4788c2421281baa814 L45–177 |
| M | mineru/model/runtime/local_cache.py | 4db1044079ff1ccb3019df7e4fdb0938080ee3df L19–110 |
| D ed94b092fcd73ce23f460932aaf442c1622f852c | src/docvortex/document/pdf/__init__.py | b0e90bb8c6166752a40cd5835c9ccf2875f82a72 L3–26 |
| D | src/docvortex/document/pdf/_document.py | b4343896d95ee0c5757ee3bf3b4f6acf16ef9dcc L319–479 |
| D | src/docvortex/document/pdf/render_session.py | e3bfe8a0ef3b3802630197a48fbac4cb96ed9abd L43–128,241–548 focal de declaraciones/efectos,551–618 directa |
| E f7d893a8d2e6e3887cfcabe4613b19f19e6694a9 | sdk/minicpmvocr/__init__.py | 20f182257f229cd9f56cfd5008c6885f6e0d9b64 L9–46 |
| E | sdk/minicpmvocr/backends/__init__.py | d5352ba2ff1f3303c6933f5d8e3c882b4b6ec117 L56–83 |
| E | sdk/minicpmvocr/pipeline/__init__.py | 52fc1d044f0a7468d3560e20630cda4efee2b11b L3–26 |
| E | sdk/minicpmvocr/pipeline/staged.py | 66ddddd42c806a91db6ef31a7b33343b304d6ccb L46–83,327–474 focal |
| E | sdk/minicpmvocr/pipeline/overlapped.py | a5c4bde9929c81940b5f67f48ad60fd6af8eff8e L39–342 focal,437–458 directa |
| L1 5320c87ff0d994845b44ce7976f10055ec697447 | tools/server/server-context.cpp | 9043fa2c02905495f55045d8d0fc978b1f94e027 L645–671,3033–3042 |
| L2 ddf48f85c933c1f438212a02eb21e7b001d2d37d | tools/server/server-context.cpp | 9377e3c1757ae55046bc08c78eaa5ec187a6e7cf L656–683,3089–3098 |
| L1 y L2 | tools/server/server-queue.cpp | c4ce90721b9498506a7b0b13841fb5cf2ede7016 L132–136,368–382,551–621 (L1 603–621 directa; L2 focal) |

Repositorios M opendatalab/MinerU, D myhloli/DocVortex, E OpenBMB/MiniCPM-OCR y L ggml-org/llama.cpp, recuperados mediante GitHub por commit; algunas rutas tentativas devolvieron 404 y se resolvieron siguiendo exports (no inferir ausencia de API por 404 de rutas adivinadas). Documentación pública Windows/PyInstaller citada §16.4 es referencia de capacidad, no pin ni licencia completa. La identidad física de binarios instalados en host no se rehashó. La fuente de model card GGUF exacto T2 continúa no recuperada como 0.3; no se reemplaza por main. Los hashes privados de §16.5 se recalcularon sobre summaries extraídos, no binarios/modelos. No ensayos.

#### 18.3. Transferencias y reconciliación normativa

| Destino | Obligación concreta |
|---|---|
| 0.5 | DC-D/E y DQ-E: manifest/receipt→proyección→contexto G5; perfil vinculado a generación, activos y evidencia física; leases, privado→rename→commit, PDF final atribuible. GAP03/04 en su frontera. No confundir publicación G3 con PDF científico completo. |
| 0.6 | DQ-A/B/D: viabilidad conjunta no compensatoria, recursos del host/instalaciones/licencias, coste integral, cobertura útil y perfiles simples/compuestos; NO VERIFICABLE no equivale a PASS. DQ-C residual dinámico/estado host y DQ-0.1-G; no elegir proveedores de nuevo. |
| R5.1 | DC-A…E y GAP01…04; reconciliar alcance suspendido, F18-01 identidad científica/operacional, F18-02 bounded/cancel, F18-03 evidencia preefecto y UNKNOWN, F18-04 modelo de fallos/durabilidad y F18-05 observabilidad; PPPR NADR03/04. Preservar garantías o suceder formalmente con evidencia. No renovar normas retiradas ni cambiar estado histórico. |
| R5.2/3 | Sólo plan aprobado: implementación y confirmación prospectiva de recursos, recuperación, incompatibilidades, pruebas negativas y positivas, equivalencia de entrypoints, G5 y ciencia. No certificar por CI técnico. |
| R5.4/5.5 | API/CLI/exe misma frontera, empaquetado Windows local, dependencias y activos, no exigir un archivo monolítico ni Docker; verificar operación offline y data dir recuperable. |

Reconciliación: ENGINEERING_PRINCIPLES impone objetividad, no deuda deliberada, YAGNI, separación dominio/infra, core funcional y DTO inmutable; propiedad de recurso mutable sólo en lifecycle explícito. Catálogo de contextos no impone una base por contexto, no god-object por consolidación. No contradicción no documentada con 0.1–0.3: nueva asimetría E-049 pertenece a consumidor operacional; no cambiar autoridad de 0.3 ni calificar defecto científico observado. Recibir DC-0.2-F/G, DQ-0.2-D, DC-0.3-B/E y DQ-0.3-C, DQ-0.1-D/G y residual 0.2-C, mantener sus destinos. F18 histórico no establece arquitectura distribuida obligatoria. Reconciliar CERO silencias con métricas derivadas efímeras; conservar evidencias de decisiones recuperables. No alterar aprobaciones históricas o asignar nuevo ADR por este informe.

#### 18.4. Checklist y dictamen

| Criterio metodológico §8 | Disposición |
|---|---|
| Metadata/changelog, límite epistemológico, baseline y fuentes | Presente; §§1/8/10/14/16/18; estados históricos de checkpoints sucedidos por esta sección |
| Alcance y censo | 46/46 módulos con lectura focal/constatación de vacío, 20 residuales abordados; no exhaustividad dinámica, módulos externos/funciones no pertinentes explícitamente fuera o NO VERIFICABLE |
| Evidencias y gaps | 60 E estables, severidad y Observed/Required/Decision, 43 anteriores preservadas, 17 añadidas; 4 GAP P1 con destinos |
| Hipótesis y DQ | 16 terminales, cero abiertas; cinco DQ con estado/destino y límite, no problema de cierre documental |
| Reconciliación y gobernanza | Cadena y transferencias explícitas, no modificación de HITOs previos, fuentes históricas no sustituidas, sin ADR/plan/implementación aprobado |
| Veredicto, garantías y siguiente paso | FROZEN local de la auditoría estática delimitada, pendiente de revisión/autoridad de integración; no certificación del producto |

**Dictamen Staff: HITO 0.4 FROZEN local, cierre forense favorable con límites.** La evidencia permite cerrar la investigación de responsabilidades/contratos y delimitar alternativas; no permite declarar que una SQLite, un proceso único o una distribución concreta cumpla todas las garantías. Se prioriza estudiar consolidación SQLite + artefactos y ejecución foreground con procesos nativos supervisados por capacidad, manteniendo recuperación y trazabilidad; decisión R5.1. No hay mandato de retiro total de Docker/workers/SQLite, ni de conservar topología histórica. Cuatro gaps P1 permanecen abiertos para solución posterior; no son bloqueos para cerrar identificación forense, sí para adopción conforme. No se garantiza lifecycle, recursos/tiempos, ausencia de duplicación, compatibilidad binaria/licencias, modalidad o perfil compuesto, cancelación física ni validez científica. No se ejecutaron modelos, tests, código productivo, instalaciones, descargas de pesos o modificaciones Git. Se preservan evidencias y límites de R0–R4.5 y PPPR, no reabrir Gate6. Próximo paso: revisión Board/owner del documento y autorización separada de incorporación documental; 0.5 sólo después de integración y solicitud correspondiente. R5.0 IN_PROGRESS; 0.1–0.3 FROZEN integrados, 0.4 FROZEN local pendiente integración, 0.5–0.6 NOT_RUN, R5.1–R5.5 NOT_RUN. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED.

## 11. OBSERVACIONES COMPLEMENTARIAS

No se crean OBS adicionales. Los riesgos, limitaciones y anotaciones de consumidores están en el cuerpo; no se convierten en defectos demostrados sin evidencia.

## 12. MATRIZ DE TRIAJE

| Clase | Disposición |
|---|---|
| Evidencia estructural | 60 E-IDs; conservar como fuente forense; 27 P1 y 33 P2. |
| Brecha que requiere resolución | 4 GAPs P1; remitidos a R5.1 y fases de implementación/verificación. |
| Incertidumbre | DQ-A…E y residuales heredados; razón/destino en cuerpo §§17.1 y 18.3. |
| Preferencias de diseño | No constituir gaps: consolidación SQLite, proceso nativo, Docker, scheduler; candidatos DC. |

## 13. MATRIZ DE PILARES

| Pilar operativo | Evidencia | Estado |
|---|---|---|
| Recursos y lifecycle | E-004…009,045/046/054…059 | GAP01/02, viabilidad no acreditada |
| Autoridad y recuperación | E-015…019,047…053 | Garantías parciales observadas; GAP04; no certificación |
| Identidad/custodia y composición | E-010…014,021/051/052/060 | GAP03; perfiles compuestos no acreditados |
| Publicación e integridad | E-018/052/060 | Frontera transferida a 0.5 |

## 14. GAPS CONSOLIDADOS

| GAP | Brecha | Evidencia | Pilar / contrato | Decision Scope | Fase destino | Estado |
|---|---|---|---|---|---|---|
| GAP-0.4-01 | Admisión física insuficiente | E-0.4-002…006/010/022/054 | Scope §§3–4; F18-02 antecedente | SYSTEMIC | R5.1/2/3 y 0.6 | OPEN P1 |
| GAP-0.4-02 | Relojes/lifecycle/cancelación insuficientes | E-0.4-004/007…009/015…017/055/056 | Scope recuperabilidad; F18-02/03 antecedentes | CROSS-CUTTING | R5.1/2/3 | OPEN P1 |
| GAP-0.4-03 | Selección inequívoca de generación/perfil insuficiente | E-0.4-010…014/021/051/060 | Scope perfiles seleccionables y trazabilidad | SYSTEMIC | R5.1/2/3; 0.5/0.6 | OPEN P1 |
| GAP-0.4-04 | Asimetría de política UNKNOWN entre entradas | E-0.4-049/031/032 | Scope §§2/4, autoridad común y criterio de exclusión declarado por G3 | CROSS-CUTTING | R5.1/2/3; 0.5 en frontera | OPEN P1 |

Los GAPs permanecen abiertos para resolución, no para identificación forense. No atribuir tasas de fallo ni considerar el estado UNKNOWN como reejecutado por E-049.

## 15. ESTADO DE HIPÓTESIS

La tabla final del cuerpo §17.1 registra H-0.4-A…P, con 16 disposiciones terminales CONFIRMADA, RESUELTA, RECHAZADA o NO VERIFICABLE y cero hipótesis abiertas. Sustituye los checkpoints históricos §§7.3/13.1. DQ y su justificación/destino en §17.1 no se confunden con hipótesis abiertas ni aprobación experimental.

## 16. RESPUESTAS A PREGUNTAS DEL MANDATO

¿Persistencia? Necesaria como capacidad recuperable; SQLite embebida y artefactos físicos son candidato, no esquema aprobado. ¿Workers y Docker? Separar capacidad, proceso residente y despliegue; foreground y supervisión nativa son candidatos, no retiro total aprobado. ¿Perfiles compuestos? Una autoridad documental, atribución por capacidad, elegibilidad y lifecycle explícitos; no ensemble ni compatibilidad demostrada. ¿Recuperación? Distinguir evidencia de no inicio, resultado confirmado e incertidumbre; preservar guardas, fencing, idempotencia y reconstrucción o suceder formalmente. Respuestas fundamentadas en cuerpo §§3–6, 12 y 16.

## 17. RECONCILIACIÓN DE CUMPLIMIENTO ADR/NADR

Cuerpo §§8 y 18.3 distingue reglas vigentes de antecedentes F18 retirados; no se promulga sucesión ni se reclama cumplimiento integral. PPPR NADR03/04 y Scope rigen las obligaciones transferidas. La revisión de R5.1 debe resolver explícitamente las garantías y sucesiones; el HITO no es una Compliance Audit experimental.

## 18. MATRIZ DE TRAZABILIDAD DC

| DC | Tema | Evidencia vinculada | Estado operativo observado | Destino |
|---|---|---|---|---|
| DC-0.4-A | Envelope/admisión/recursos | E-002…006/024/045/050/058/059; GAP01 | Parcial; host no acreditado | R5.1; 0.6/R5.3 |
| DC-0.4-B | Topología/lifecycle/composición | E-021…023/035…043/054…059; GAP01/02 | Parcial, composición TO BE VERIFIED | R5.1; 0.6/R5.3/4/5 |
| DC-0.4-C | Relojes/autoridad/cancelación/UNKNOWN | E-007…009/015/017/046/047/049/055/056; GAP02/04 | Parcial y asimétrico | R5.1/2/3 |
| DC-0.4-D | Custodia/identidad/configuración | E-010…014/021/051/052/060; GAP03 | Parcial; selección de perfil no acreditada | R5.1; 0.5/0.6/R5.3 |
| DC-0.4-E | Persistencia/replay/reconciliación | E-016…020/026…033/048…053/060; GAP03/04 | Receipts y recuperación parciales; consolidación TO BE VERIFIED | R5.1; 0.5/R5.2/3 |

E abreviados en esta matriz pertenecen a E-0.4-NNN. DCs sin resolución normativa. Según metodología §9.5, los E-IDs permanecen como evidencia forense vinculante a referenciar en el Evidence Log de fase; los GAPs se trasladarán al Deferred Findings Register pertinente, con traza hallazgo→batch→commit; DCs al ADR/NADR, DQs al Findings Register o Execution Plan conforme a su destino. No se crean ni se aprueban esos artefactos anticipadamente.

## 21. CIERRE DEL HITO 0.4

**Estado:** FROZEN v1.0.1, cierre forense estático local; incorporación documental autorizada, no merge acreditado por este archivo.
**Condiciones:** metadata, changelog, resumen, método, alcance, fuentes, 60 evidencias únicas y preservadas (43/43 respecto de v0.2.0, 25/25 respecto de v0.1.0), 4 gaps con evidencia/contrato/destino, 16 hipótesis terminales, DQ justificadas, 5 DC con trazabilidad, garantías y destinos. Lectura focal/constatación de vacío 46/46; residual dinámico y físico no verificable. No afirmar exhaustividad de todo caller ni ejecución real.
**Cadena:** R5.0 HITO → Gap Matrix/Evidence Register → DC/Complexity Assessment → R5.1 ADR/NADR → Execution Plan autorizado → R5.2/3 implementación/verificación → Evidence Log/Findings Register/Handoff; R5.4/5 integración y distribución. No se adelantan decisiones de R5.1.
**Contradicciones:** no contradicción no documentada con 0.1–0.3; finding emergente GAP04 recotejado en control_repo.py::pick_task (543–578), selectores (1010–1086), runtime/engine.py (251–388) y apps/cli/pdf_product.py::run_admitted_pdf (234–242). No se modifica ningún HITO anterior.
**Siguiente paso:** verificar CI y merge exclusivamente documental en pipeline-professionalization; después HITO 0.5. Sin inicio de 0.5 ni cambios productivos por este documento. PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED.
