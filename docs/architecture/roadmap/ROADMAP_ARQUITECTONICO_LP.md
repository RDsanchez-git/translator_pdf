# ROADMAP ARQUITECTÓNICO Y VISIÓN A LARGO PLAZO: TRADUCTOR PDF

**Versión:** 4.0.0 | **Estado:** APPROVED — transición R4.5 → R5
**Aprobación:** Owner, 2026-12-02 ART, por ratificación expresa del roadmap y autorización de integración de PR98, tras dictamen favorable del Board.
**Sucede a:** v3.0 en `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`.
**Autoridad:** [PROJECT_SCOPE](../PROJECT_SCOPE.md), [ENGINEERING_PRINCIPLES](../ENGINEERING_PRINCIPLES.md) y [metodología oficial](../1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md).

## 1. Dirección

La finalidad es el producto local EN→ES PDF→PDF descrito en PROJECT_SCOPE: fidelidad científica y utilidad antes que complejidad o velocidad. Reutilizar capacidades existentes y tecnologías especializadas, simplificar lo innecesario y exigir evidencia de toda garantía relevante. No introducir una nueva ruta paralela ni asumir que conservar la arquitectura histórica es un objetivo.

Las fases numeradas 16, 17, 17-BIS y 18 constituyen antecedentes históricos; sus cuatro carpetas se retiran íntegramente en PR98 y las fases 19–21 de v3.0 dejan de ser planificación operativa. La retirada física no deroga por sí sola obligaciones normativas compatibles con la ruta existente. La [guía de arquitectura](../README.md) fija el checkpoint histórico y las referencias necesarias para consultarlas en Git. No se reescriben expedientes FROZEN.

## 2. Punto de partida

- PR66 integrado en main (`3aee1bc0a4c1d17f4c668b46fa28745436bd0648`): PPPR G1–G5, garantías técnicas delimitadas; sin acreditación científica integral.
- PPPR Gate 6 suspendido; PR95 cerrado sin merge, preservado en `00b27caa6b3d35a3a42808298646efe93bcc2b93`. DF01, DF02, issue #34 y demás limitaciones no se dan por resueltos. No reapertura ni integración masiva de la rama.
- R0–R4.5 cerradas con limitaciones; PR97 integrado en `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f` sobre `pipeline-professionalization`. [Informe de investigación y hoja de ruta](../adr/pipeline_professionalization/INFORME_INVESTIGACION_Y_HOJA_DE_RUTA.md) y metodologías R1/R2 preservados; no repetir caracterización ni alterar matrices.
- Dirección B con simplificación sustantiva C. Prioridad condicionada: MinerU 4.2.0 Basic/medium, CPU ONNX local, image_analysis=true, llm_aided=false, perfiles explícitos txt para capa fiable y ocr para capa degradada; Index-Translate 9B Q8_0, llama.cpp b12024. E1 MiniCPM selectivo y T1 Hy-MT2 alternativas condicionadas en sus ámbitos, sin promoción automática. No se acredita detector de modalidad, ruta OCR general, integración ni composición propia PDF→PDF. El informe §§16.11, 17.31, 17.42–43 conserva condiciones y falsadores no compensatorios, no adopción y limitaciones; no sustituirlos por este resumen.
- PRODUCT_DISPATCH BLOCKED; PRODUCT_READINESS NOT_CERTIFIED; SCIENTIFIC_AUTHORITY NOT_ACCREDITED; SCIENTIFIC_APPROVAL ABSENT; PERSONAL_ACCEPTANCE NOT_EVALUATED. R5 NOT_RUN.

## 3. Transición previa al desarrollo

| Paso | Disposición |
| --- | --- |
| 1 | Integración PR97 completada. |
| 2 | Cierre PR95 sin merge completado. |
| 3 | Retirar físicamente las cuatro carpetas de fases numeradas y el test del contrato transicional; preservar sus referencias en Git y los controles reales. |
| 4 | Suceder PROJECT_SCOPE, roadmap y guía de arquitectura en el PR de transición. |
| 5 | Delimitar las normas históricas aplicables por sujeto, referencias directas y dependencias necesarias; no activar obligaciones antiguas por analogía. Inventario focal en la guía, no sucesión normativa completa. |
| 6 | R5.0: auditoría forense de transición, con autorización separada. |
| 7 | Reconciliar y suceder formalmente las obligaciones necesarias tras la auditoría, sin mantener las carpetas antiguas en el árbol activo. Resolver cualquier dependencia residual demostrada. |
| 8 | Desarrollo R5.1–R5.5, por autorización y evidencia. |

Los pasos 3–5 se materializan en PR98, con revisión favorable y autorización expresa de integración del owner. La retirada física de los 171 archivos históricos no implica sucesión normativa completa; el inventario de consumidores es focal. CI técnico tras la retirada completa pasó en el commit 2b11af86899daa867b04de8582be2acb659e2377 (run 46982437572); la evidencia del commit de aprobación se registra en PR98. El PR no inicia R5.

## 4. R5 — Producto local

La subdivisión siguiente desarrolla a nivel de roadmap la dirección preliminar acordada en §8 del informe de investigación v1.0.0. No es un Execution Plan, no fija nuevos módulos ni contratos y no autoriza tareas.

| Etapa | Objetivo y resultado esperado | Estado |
| --- | --- | --- |
| R5.0 — Auditoría de transición | Examinar baseline real, ruta única, fronteras, capacidades, contratos, tests y evidencias. Determinar qué conservar, adaptar, sustituir o retirar; comprobar dependencias de documentos y consumidores, viabilidad de adaptación proporcionada y límites de N/fuente física. HITOs según metodología; sin implementar soluciones. | NOT_RUN |
| R5.1 — Fundación arquitectónica y normativa | Deliberar el ADR Maestro y, sólo si se justifican, ADR de subfase; identificar y suceder obligaciones normativas por ámbito, sin duplicar reglas. Aprobar criterios de adopción/no adopción y el plan trazable antes de cambios de código. | NOT_RUN |
| R5.2 — Integración y refinamiento | Materializar únicamente capacidades aprobadas: extracción, representación, traducción, protección, reconstrucción y operación necesarias; preservar una sola autoridad lógica. Evidencia por gates, compatibilidad efectiva, offline y recursos; detener si adaptación o control científico no son proporcionados. | NOT_RUN |
| R5.3 — Validación integral PDF→PDF | Demostrar el recorrido real conforme al alcance, cobertura, fidelidad STEM/lingüística, asociaciones, utilidad, coste integral, recursos, licencias y offline. Criterios y testigos fijados antes de ejecutar. Sin compensar defectos críticos mediante promedios, ni confundir rechazo con éxito. | NOT_RUN |
| R5.4 — API y CLI | Exponer la misma frontera productiva acreditada; no crear segunda orquestación. Operabilidad y contratos verificables. | NOT_RUN |
| R5.5 — Ejecutable y empaquetado local | Distribución/instalación local y reproducible en el host objetivo, con dependencias e identidades verificadas y aceptación personal explícita. | NOT_RUN |

Si no se logra una adaptación proporcionada que preserve integridad y utilidad, elevar no adopción, alcance limitado o alternativa fundada al Board/owner. No inventar detectores ni trasladar la reparación científica al traductor. R5 no se declara cerrada sin evidencia y aceptación acordadas.

## 5. Gobernanza

Aplicar la metodología oficial en su orden: auditoría → HITOs → ADR Maestro → ADR de subfase si necesario → NADR → Execution Plan → implementación → tests/evidencia/revisión → handoff. Reutilizar antes de inventar; el roadmap no impone tecnologías internas ni arquitectura de empaquetado. Separar evidencia histórica, hipótesis y acreditación efectiva. Owner conserva las autorizaciones operativas y de integración; Board delibera y audita; Staff materializa tareas aprobadas.
