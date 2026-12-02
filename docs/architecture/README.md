# Guía de Documentación de Arquitectura

**Versión:** 2.0.0 | **Estado:** FROZEN | **Alcance:** `docs/architecture/`
**Aprobación y congelamiento:** Owner, 2026-12-02 ART, por comunicación expresa en la deliberación de transición y autorización de integración de PR98.
**Sucede a:** v1.0.0 FROZEN en `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f` (se preserva en Git).
**Metodología canónica:** [1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md](1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md), v1.3.0 FROZEN.

## 1. Propósito y autoridad

Esta guía organiza la documentación conforme al alcance personal EN→ES PDF→PDF y la transición R4.5 → R5. No crea una metodología alternativa ni deroga normas por ubicación. La dirección aprobada es [PROJECT_SCOPE](PROJECT_SCOPE.md) y [ROADMAP_ARQUITECTONICO_LP](roadmap/ROADMAP_ARQUITECTONICO_LP.md), subordinados a [ENGINEERING_PRINCIPLES](ENGINEERING_PRINCIPLES.md). La metodología FROZEN permanece intacta.

## 2. Espacio de trabajo y disposición

| Ruta bajo docs/architecture/ | Responsabilidad |
| --- | --- |
| PROJECT_SCOPE.md, ENGINEERING_PRINCIPLES.md | Producto y principios generales. |
| roadmap/ROADMAP_ARQUITECTONICO_LP.md | Dirección y horizontes, no tareas. |
| adr/pipeline_professionalization/ | Investigación R0–R4.5 cerrada con limitaciones; referencia decisional para R5. |
| adr/pipeline-stabilization/ | Handoff y evidencia de ruta implementada para R5.0. |
| adr/pdf-pdf-product-readiness/ | PPPR G1–G5 y normas aplicables por ámbito; Gate6 suspendido, PR95 sin merge. |
| adr/tests_stabilization/ | Evidencia de estabilización de tests. |
| `adr/phase-16/`, `phase-17/`, `phase-17-bis/`, `phase-18/` | Retiradas íntegramente del árbol de transición; antecedentes consultables exclusivamente en el checkpoint histórico de Git. |

No crear ahora una nueva carpeta de R5 ni nuevos HITOs/ADR/NADR/planes por anticipado. El expediente original de las cuatro fases históricas (171 archivos, incluido el contrato transicional) se preserva íntegramente en el [árbol previo a la transición](https://github.com/RDsanchez-git/translator_pdf/tree/54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f/docs/architecture/adr). No se crea una carpeta archive/legacy. Las referencias de documentos FROZEN a expedientes numerados se resuelven en dicho checkpoint, no en el árbol activo. La retirada documental no altera por sí sola el código ni deroga obligaciones compatibles.

## 3. Referencias normativas durante la transición

No se conserva autoridad por antigüedad, ni se elimina una garantía porque concluyó la fase que la originó. PPPR distingue obligaciones aplicables por sujeto, referencias de contraste y normas propuestas. Su ADR Maestro y NADR 01–04 quedan intactos. El inventario focal siguiente identifica referencias directas y soportes, **no** constituye una lista exhaustiva de normas activas, una reactivación de fases, ni una decisión de arquitectura R5.

| Familia | Disposición temporal |
| --- | --- |
| [F17BIS-01/02/03/05/08/09/16](https://github.com/RDsanchez-git/translator_pdf/tree/54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f/docs/architecture/adr/phase-17-bis/NADR) | Referencias de PPPR para representación/serialización, frontera de extracción, identidad, contexto, coordinación en su ámbito y compilación; consultar en Git mientras se reconcilia su necesidad real. |
| [F18-03/04/05](https://github.com/RDsanchez-git/translator_pdf/tree/54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f/docs/architecture/adr/phase-18/NADR) y [ADR_F18_2.md](https://github.com/RDsanchez-git/translator_pdf/blob/54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f/docs/architecture/adr/phase-18/ADR/ADR_F18_2.md) | Reutilización explícita PPPR DC-07: autoridad y efectos inciertos, persistencia recuperable/idempotencia, observabilidad. |
| F17BIS-11; F17BIS-12; F17BIS-15 v2.0; ADR_F17_BIS_MASTER | Soportes directos/transitivos de las referencias anteriores: 05/08 dependen de 11, 16 depende de 03/12/15 v2.0, 12 de 01 y 15 v2.0 de 03/12; 02/11 del Maestro. Consultar en Git, sin copiar expedientes. |
| F18-01/02; ADR_F18_MASTER, ADR_F18_1, F18_IDENTITY_BOUNDARY_CONTRACT | Soportes de 03/04/05 por identidad, límites de ejecución y modelo de fallos; 02 depende de 01, 01/02 de sus ADR. Consultar en Git para reconciliar. |
| F17BIS-04 (APPROVED, formalización editorial pendiente), 06 (PROPOSED), 23/24/25/27/28 | Contrastes expresamente delimitados en PPPR; su mera cita no incorpora obligación universal ni justifica retención definitiva. |

Las referencias de influencia o contraste no equivalen a dependencias de autoridad. Hay una discrepancia de versión pendiente de reconciliar: el archivo F18-03 declara 1.1.0, mientras F18-04/05 citan 1.2.0. No se corrige por inferencia ni se declara vigente una versión ausente. Los documentos históricos se consultan en el commit fijado arriba; no son planificación vigente ni instrucciones nuevas. R5.0 debe auditar contratos y evidencia, y R5.1 suceder formalmente las obligaciones necesarias. La retirada física no equivale a sucesión normativa ni a resolución de hallazgos. El inventario de consumidores ejecutables es focal, no exhaustivo: no se presume ausencia de dependencias; cualquier fallo demostrado se resolverá específicamente sin debilitar los controles.

El contrato transicional `phase-17-bis/plans/FASE_6_ENFORCEMENT_CONTRACT.md` y `tests/unit/test_enforcement_contract.py` se retiran coordinadamente en este incremento: el test verifica declaraciones del Markdown, no el comportamiento funcional ni el estado server-side. Sin sustituto artificial. CI técnico incorpora pipeline-professionalization a sus destinos de PR, sin alterar sus controles. La ejecución 46979652917 del commit f105946736413c5cbfe03f34cae1e8affd9ec951 y la ejecución 46982437572 del commit 2b11af86899daa867b04de8582be2acb659e2377 terminaron con los tres jobs técnicos SUCCESS, esta última tras la retirada completa. La verificación del commit de aprobación se registra en PR98; CI técnico no acredita conformidad científica ni aceptación del producto. No se modifican branch protection, reglas de merge, corpus, tests funcionales ni semántica de resultados CV. Las referencias históricas al contrato se interpretan contra la baseline fijada; no se habilita bypass. Issue #34 y limitaciones CV conservan su disposición.

## 4. Jerarquía y estructura

`ROADMAP → AUDITORÍA FORENSE / HITOs → ADR MAESTRO → ADR DE SUBFASE (si necesario) → NADR → EXECUTION PLAN → IMPLEMENTACIÓN → TESTS / CI / EVIDENCIA → HANDOFF`.

- ADR Maestro: dirección, decisiones, capacidades e invariantes, sin tareas. ADR de subfase sólo si está justificado.
- NADR: reglas obligatorias verificables en su ámbito, no planificación. FROZEN no se modifica retrospectivamente; sucesión formal según metodología.
- Execution Plan: secuencia táctica trazable a reglas aprobadas; no redefine decisiones.
- Implementación y tests: materializan y verifican, sin sustituir autoridad normativa; separar conformidad técnica y científica.
- Según necesidad y metodología, la iniciativa usa `00-foundation/`, `ADR/`, `NADR/`, `plans/`, `reports/`, `reviews/` y `handoff/`. Findings y Evidence Log según ciclo oficial, no crear expedientes vacíos. Evidencia histórica y artefactos de investigación no se transforman en planificación vigente.

La documentación debe ser mínima, explícita, trazable y no duplicada; la retirada documental exige preservar referencias históricas y comprobar consumidores ejecutables; la sucesión de obligaciones aplicables se realiza formalmente durante R5. No archivar copias redundantes de expedientes completos en el árbol activo; Git conserva su historial.

## 5. Metodologías obligatorias (sin cambios)

- `1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md`
- `1.2_METH_FOR_FORENSIC_HITOs.md`
- `2_METH_ADR_MASTER.md`
- `3_METH_ADR_SUBPHASES.md`
- `4_METH_NADR.md`
- `5_METH_EXECUTION_PLAN.md`
- `6_METH_DEFERRED_FINDINGS_REGISTER_FASE_{X}.md`
- `6_METH_EXIT_REVIEW_EVIDENCE_LOG_FASE_{X}.md`
- `7_METH_HANDOFF_FASE_{X}.md`

R5 permanece NOT_RUN. El presente incremento documental no inicia auditoría formal R5.0, no autoriza desarrollo, no acredita producto ni modifica la investigación R0–R4.5.
