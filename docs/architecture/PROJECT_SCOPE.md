# Project Scope & Definition

**Versión:** 2.1.0 | **Estado:** APPROVED
**Aprobación:** Owner, 2026-12-02 ART, por aceptación expresa de la ampliación de alcance y autorización de su incorporación al repositorio. La integración del PR requiere autorización separada.
**Sucede a:** v2.0.0 APPROVED, [PROJECT_SCOPE.md en `887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5`](https://github.com/RDsanchez-git/translator_pdf/blob/887b003d884c2f8d62ba1cbdf5fe61dc66b28ab5/docs/architecture/PROJECT_SCOPE.md), integrado mediante PR98. Se mantienen su objetivo, restricciones y garantías.
**Principios:** [ENGINEERING_PRINCIPLES.md](ENGINEERING_PRINCIPLES.md).

## 1. Objetivo

Construir una herramienta local de uso personal que traduzca documentos científicos, académicos y técnicos PDF del inglés al español, produciendo un PDF legible, completo y científicamente fiel. Priorizar calidad e integridad frente a velocidad, sin depender de servicios externos de inferencia, cuotas, suscripciones ni ampliaciones de hardware. Aprovechar capacidades especializadas existentes antes de desarrollar soluciones propias.

## 2. Alcance

- Ingesta del PDF original, identificación de páginas y procedencia física; admisión explícita según la fiabilidad de la capa textual y capacidades acreditadas de extracción. La extensión a escaneos puros, orientación y documentos mixtos permanece condicionada a evidencia específica.
- Reconocimiento, orden de lectura, continuidad, jerarquía y traducción fiel de prosa, títulos, notas y captions pertinentes. Preservar significado, negaciones, cantidades, unidades, terminología, símbolos y matemática inline, sin omisiones ni invenciones silenciosas.
- Preservación de figuras, gráficos, tablas, código y ecuaciones independientes con sus relaciones, anclas y contenido científico; no exigir reconocimiento, interpretación ni traducción sistemática de sus interiores. Una región o etiqueta visual no autoriza a excluir prosa traducible. Conservar la evidencia nativa y física inmutable, con una única autoridad lógica documental y trazabilidad de las transformaciones.
- Traducción especializada local, con contexto y protección adecuados a cada unidad; respetar el contrato efectivo del proveedor. No delegar la reparación científica de defectos de extracción al traductor.
- Selección explícita y configurable, por el usuario, de proveedores de extracción (incluido OCR) y de traducción, con sus perfiles compatibles y acreditados. El ejecutable local, la CLI y la API utilizarán la misma frontera de configuración y ruta productiva. Las capacidades transversales serán independientes de proveedores concretos; sus particularidades de invocación, representación nativa, tokenización y protocolo se encapsularán en adaptadores, sin reducir las capacidades útiles al mínimo común denominador, inventar propiedades ausentes ni duplicar la lógica central.
- Reconstrucción del PDF español con legibilidad, jerarquía, asociaciones y cobertura comprobables. Reflujo legítimo permitido; no se exige identidad gráfica píxel a píxel. Una salida parcial o degradada no constituye resultado final conforme.
- Operación local reproducible, recuperable y observable; control de recursos, fallos y publicación sin corrupción ni duplicación de autoridad. Una única ruta productiva soportada, accesible por API y CLI y finalmente mediante ejecutable/paquete local.
- Validación técnica y científica prospectiva del recorrido íntegro PDF→PDF, sobre documentos representativos del alcance admitido.

## 3. Restricciones y no objetivos

- Host objetivo: Windows 10 x64, Python 3.11.9 como baseline actual, Intel Core i5-10500H (6 núcleos/12 hilos), 32 GB RAM, GTX 1650 Max-Q 4 GB VRAM y almacenamiento disponible limitado. Sin nuevas compras de hardware. Verificar dependencias, licencias de código/pesos/activos e identidades, operación offline y consumo efectivo en el host antes de adoptar.
- Producto personal, monousuario, EN→ES; no infraestructura distribuida, SaaS, cuotas remotas, entrenamiento/fine-tuning, resumen, transformación creativa, UI compleja ni traducción generalizada del interior de activos protegidos.
- No imponer AST, DTO, normalizador, segmentador, esquema de prompting, FSM, SQLite, compilador, Docker, concurrencia o caché históricos por su mera existencia. Tampoco descartarlos sin auditoría. No construir un segundo extractor propio, ensemble rutinario, fallback implícito ni heurísticas específicas por documento para aparentar conformidad.
- La prioridad condicionada de tecnologías y los límites de su evidencia se rigen por el [informe de investigación](adr/pipeline_professionalization/INFORME_INVESTIGACION_Y_HOJA_DE_RUTA.md), §§16.11, 17.31, 17.42–43. No constituye adopción productiva ni diseño aprobado.
- Antes de diseñar o adoptar una integración, estudiar en profundidad las versiones exactas del extractor, traductor y runtime seleccionados, con sus fuentes, documentación oficial, esquemas, contratos nativos, capacidades, límites, errores y requisitos operativos, contrastados con la evidencia existente. Para R5.0, profundizar MinerU en representación/extracción e Index-Translate con llama.cpp en inferencia, y trasladar las decisiones a R5.1. No implica repetir campañas ni autoriza experimentos adicionales.
- La extensibilidad no exige soportar proveedores o combinaciones no acreditados, implementar adaptadores especulativos ni habilitar fallback implícito. La selección debe respetar la compatibilidad efectiva, el alcance científico y los recursos del host.

## 4. Criterios de éxito

- PDF EN→ES íntegro, utilizable y fiel al original: cobertura bidireccional del contenido pertinente, ausencia de alteraciones STEM críticas, pérdidas silenciosas y defectos mayores de significado en el conjunto de confirmación prospectivo, con preservación verificable de contenido protegido y asociaciones.
- La fidelidad semántica no queda demostrada por un hash, sintaxis LaTeX válida, confianza OCR, ausencia de avisos ni marcadores conservados. Distinguir integridad, utilidad y conformidad; un rechazo explícito no equivale a PASS, y el rechazo sistemático de documentos difíciles no satisface el alcance.
- Operación íntegramente local/offline, evidencia positiva y negativa, recursos y licencias reconciliados, recuperación y resultado atribuibles. Validar los objetivos orientativos de aproximadamente 2 h/40 páginas y 16 h/500 páginas de extremo a extremo; no son métricas acreditadas ni límites rígidos por etapa.
- API/CLI sobre la misma frontera y empaquetado local operable en el host objetivo. Aceptación personal explícita del owner después de la evidencia integral. La conformidad científica y la aceptación no se presumen por superar CI técnico.
- Selección verificable de extractores y traductores soportados, por contratos explícitos y una configuración común; incorporar nuevos proveedores compatibles sin duplicar el pipeline ni modificar su dominio por particularidades del proveedor. Acreditar las capacidades, límites y compatibilidad de cada perfil y combinación ofrecidos; rechazar explícitamente configuraciones incompatibles, sin degradación silenciosa ni sustitución automática. No se prescribe una cantidad de adaptadores ni una interfaz gráfica concreta.

La delimitación y las decisiones de arquitectura, reglas y tareas se establecen de acuerdo con la [metodología oficial](1_METHODOLOGY_FOR_ORDERED_PIPELINE_CHANGES.md) y el [roadmap](roadmap/ROADMAP_ARQUITECTONICO_LP.md). No se autoriza implementación ni ejecución experimental por esta actualización.
