# Project Scope & Definition

**Versión:** 2.0.0 | **Estado:** APPROVED
**Aprobación:** Owner, 2026-12-02 ART, por comunicación expresa en la deliberación de transición y autorización de integración de PR98.
**Antecedente:** PROJECT_SCOPE.md en `54a6a1f7bf2acc97bb5e8e95ce6b872dd7df7e9f`.
**Principios:** [ENGINEERING_PRINCIPLES.md](ENGINEERING_PRINCIPLES.md).

## 1. Objetivo

Construir una herramienta local de uso personal que traduzca documentos científicos, académicos y técnicos PDF del inglés al español, produciendo un PDF legible, completo y científicamente fiel. Priorizar calidad e integridad frente a velocidad, sin depender de servicios externos de inferencia, cuotas, suscripciones ni ampliaciones de hardware. Aprovechar capacidades especializadas existentes antes de desarrollar soluciones propias.

## 2. Alcance

- Ingesta del PDF original, identificación de páginas y procedencia física; admisión explícita según la fiabilidad de la capa textual y capacidades acreditadas de extracción. La extensión a escaneos puros, orientación y documentos mixtos permanece condicionada a evidencia específica.
- Reconocimiento, orden de lectura, continuidad, jerarquía y traducción fiel de prosa, títulos, notas y captions pertinentes. Preservar significado, negaciones, cantidades, unidades, terminología, símbolos y matemática inline, sin omisiones ni invenciones silenciosas.
- Preservación de figuras, gráficos, tablas, código y ecuaciones independientes con sus relaciones, anclas y contenido científico; no exigir reconocimiento, interpretación ni traducción sistemática de sus interiores. Una región o etiqueta visual no autoriza a excluir prosa traducible. Conservar la evidencia nativa y física inmutable, con una única autoridad lógica documental y trazabilidad de las transformaciones.
- Traducción especializada local, con contexto y protección adecuados a cada unidad; respetar el contrato efectivo del proveedor. No delegar la reparación científica de defectos de extracción al traductor.
- Reconstrucción del PDF español con legibilidad, jerarquía, asociaciones y cobertura comprobables. Reflujo legítimo permitido; no se exige identidad gráfica píxel a píxel. Una salida parcial o degradada no constituye resultado final conforme.
- Operación local reproducible, recuperable y observable; control de recursos, fallos y publicación sin corrupción ni duplicación de autoridad. Una única ruta productiva soportada, accesible por API y CLI y finalmente mediante ejecutable/paquete local.
- Validación técnica y científica prospectiva del recorrido íntegro PDF→PDF, sobre documentos representativos del alcance admitido.

## 3. Restricciones y no objetivos

- Host objetivo: Windows 10 x64, Python 3.11.9 como baseline actual, Intel Core i5-10500H (6 núcleos/12 hilos), 32 GB RAM, GTX 1650 Max-Q 4 GB VRAM y almacenamiento disponible limitado. Sin nuevas compras de hardware. Verificar dependencias, licencias de código/pesos/activos e identidades, operación offline y consumo efectivo en el host antes de adoptar.
- Producto personal, monousuario, EN→ES; no infraestructura distribuida, SaaS, cuotas remotas, entrenamiento/fine-tuning, resumen, transformación creativa, UI compleja ni traducción generalizada del interior de activos protegidos.
- No imponer AST, DTO, normalizador, segmentador, esquema de prompting, FSM, SQLite, compilador, Docker, concurrencia o caché históricos por su mera existencia. Tampoco descartarlos sin auditoría. No construir un segundo extractor propio, ensemble rutinario, fallback implícito ni heurísticas específicas por documento para aparentar conformidad.
- La prioridad condicionada de tecnologías y los límites de su evidencia se rigen por el [informe de investigación](adr/pipeline_professionalization/INFORME_INVESTIGACION_Y_HOJA_DE_RUTA.md), §§16.11, 17.31, 17.42–43. No constituye adopción productiva ni diseño aprobado.

## 4. Criterios de éxito

- PDF EN→ES íntegro, utilizable y fiel al original: cobertura bidireccional del contenido pertinente, ausencia de alteraciones STEM críticas, pérdidas silenciosas y defectos mayores de significado en el conjunto de confirmación prospectivo, con preservación verificable de contenido protegido y asociaciones.
- La fidelidad semántica no queda demostrada por un hash, sintaxis LaTeX válida, confianza OCR, ausencia de avisos ni marcadores conservados. Distinguir integridad, utilidad y conformidad; un rechazo explícito no equivale a PASS, y el rechazo sistemático de documentos difíciles no satisface el alcance.
- Operación íntegramente local/offline, evidencia positiva y negativa, recursos y licencias reconciliados, recuperación y resultado atribuibles. Validar los objetivos orientativos de aproximadamente 2 h/40 páginas y 16 h/500 páginas de extremo a extremo; no son métricas acreditadas ni límites rígidos por etapa.
- API/CLI sobre la misma frontera y empaquetado local operable en el host objetivo. Aceptación personal explícita del owner después de la evidencia integral. La conformidad científica y la aceptación no se presumen por superar CI técnico.

La delimitación y las decisiones de arquitectura, reglas y tareas se establecen de acuerdo con la [metodología oficial](1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md) y el [roadmap](roadmap/ROADMAP_ARQUITECTONICO_LP.md). No se autoriza implementación ni ejecución experimental por esta actualización.
