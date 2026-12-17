"""C4/T06: pure source checks for the supported PDF->PDF product entrypoints.

No import of the application, execution, HTTP, Docker, SQLite, PDF or temp files.
Shared historical libraries remain available to benchmarks/tests.
The retired executors, foreground and distributed roots must stay absent.
"""
from __future__ import annotations

import ast
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _tree(relative: str) -> ast.Module:
    with tokenize.open(ROOT / relative) as source:
        return ast.parse(source.read(), filename=relative)


def test_t06_retired_cli_and_foreground_roots_are_absent():
    for relative in (
        "apps/cli/main.py", "apps/cli/pdf_inbox.py", "apps/cli/pdf_product.py",
        "apps/cli/legacy_translate_async.py", "apps/lab/offline_pdf_lab.py",
        "apps/lab/t07_foreground_compare.py",
    ):
        assert not (ROOT / relative).exists(), relative
    factory = _tree("apps/bootstrap/pipeline_factory.py")
    functions = {node.name for node in factory.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert not functions & {"build_pipeline", "_build_context_stack"}
    assert {"build_extraction_pipeline", "build_healing_pipeline",
            "build_document_profiler"} <= functions


def test_t06_retired_distributed_launchers_are_absent():
    for relative in (
        "docker-compose.yml", "docker-compose.runtime.yml",
        "docker-compose.local.yml", "docker-compose.convergence-lab.yml",
        "docker-compose.golden.yml", "Dockerfile", "Dockerfile.fake",
        "infra/docker/texlive.Dockerfile", "infra/docker/worker.Dockerfile",
    ):
        assert not (ROOT / relative).exists(), relative
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'translator-pdf = "apps.cli.main:main"' not in project


def test_t06_retired_r1_symbols_have_no_source_references():
    retired = {"build_pipeline", "_build_context_stack",
               "ChunkerProtocolAdapter", "legacy_translate_async", "TranslationPipeline",
               "TranslationJob", "PipelineStep", "FSMStateStore", "StateStoreProtocol",
               "DefaultPipelineStateProjection", "PipelineStateProjectionPolicy",
               "ConsoleMetricsExporter", "JsonMetricsExporter",
               "LLMWorkerDaemon", "TaskLeaseHeartbeat",
               "AbandonedProcessWatchdog", "OnDemandResumeManager",
               "handle_sweep", "handle_resume", "handle_translate_async",
               "run_admitted_pdf", "preflight_product_run", "submit_pdf_to_inbox",
               "OCRRouterDaemon", "run_pipeline", "stage_claimed_unit",
               "advance_staged_document", "ReconcilerDaemon", "RecoveryDaemon",
               "AssemblerWorkerDaemon", "AssemblyLeaseRepository",
               "SequentialAdmissionMechanism", "SequentialBackpressureMechanism",
               "CoordinatedShutdownMechanism", "StructuredLogVisibility",
               "AdmissionMechanismPort", "BackpressureMechanismPort",
               "CoordinationPrimitives", "CancellationToken", "ShutdownMechanismPort",
               "OperationalVisibilityPort", "WorkUnitObservation", "RuntimeSettings",
               "DocumentCommandHandler", "ReconciliationCommandHandler",
               "ReconciliationTaskRepository", "FSMRepository", "DocumentStatusDTO",
               "SystemPlaneRepository", "DocumentCommand", "StartParsingCommand",
               "StartProcessingCommand", "MarkAssemblyReadyCommand", "StartAssemblyCommand",
               "MarkCompilationReadyCommand", "StartCompilationCommand", "CompleteDocumentCommand",
               "FailDocumentCommand", "CancelDocumentCommand", "StallDocumentCommand",
               "ResumeDocumentCommand", "ReconcilerCommand", "RecoverZombieTaskCommand",
               "RematerializeTaskCommand", "ControlPlaneRepository",
               "DurableContextPlanRepository", "publish_staged_plan",
               "finalize_published_plan", "verify_published_nodes", "EventPlaneRepository", "EventPlanePort",
               "NullEventPlane", "ReplayPayload", "EventRecord", "EventLifecycle",
               "ControlPlanePort", "TaskLease", "G3UnknownEscalation", "ProcessingOutcome",
               "DocumentState", "FSMValidator", "IllegalStateTransitionError",
               "ProjectionStatus", "ProjectionState", "get_projection_status", "upsert_projection",
               "RecoveredJobSnapshot", "ChunkExecutionEvent", "ChunkLifecycle", "ChunkPayload",
               "classify_external_effect", "ExternalEffectEvidence", "ExternalEffectKind",
               "bootstrap_all_databases", "ensure_fsm_database_attached", "_attach_fsm_database",
               "CQRSAssemblyContextResolver", "AssemblyContextResolutionError",
               "MaterializedPlaneRepository", "MaterializedPlanePort", "ProjectionRecord",
               "DocumentAssembler", "DocumentAssemblyDecision", "AssemblyExecutionContext",
               "CompilationService", "SQLiteDocumentRepository", "DocumentRepositoryProtocol",
               "IntegrityCheckedDocumentRepository", "ASTProviderProtocol", "ASTRegistry",
               "MarkdownSegmenter", "SegmenterService", "SegmenterBootstrap", "SegmentState",
               "ASTSequenceNormalizer", "ScientificBoundaryPolicy", "SegmentDispatcher",
               "PsutilSelfResourceMonitor", "ResourceMonitorPort", "ExecutionEnvelope",
               "ResourceExhaustedError", "TaskCancelledError", "ChunkExecutionError",
               "ChunkValidationError", "DocumentValidationError", "ContextOverflowError",
               "CURRENT_PROJECTION_VERSION", "projection_v",
               "LogParser", "ParsedError", "CompileRequest", "CompileResult", "compile_chunk",
               "OfflineLabScope", "OfflineLoopbackProvider", "require_isolated_environment",
               "RoutingWorkflow", "RoutingEvents", "RoutingMetrics", "StrategyRouter",
               "NodeRouter", "RouteChannel", "PassthroughSink", "PolicyDrivenStreamingChunker",
               "ChunkerConfig", "StructuralNodeAtomicityPolicy", "StructuralChunkBoundaryPolicy",
               "BoundaryDecision", "ChunkMetadata", "TranslationChunk", "NodeAtomicityPolicy",
               "ChunkBoundaryPolicy", "ASTChunker", "ChunkingException",
               "AtomicNodeTooLargeException", "ChunkConstructionException",
               "RuntimeContextMappingProvider", "TextNormalizer", "NormalizationPipeline",
               "NormalizationDomain", "NormalizationPolicyRegistry", "bootstrap_normalization_layer",
               "NormalizerTrace", "NormalizationReport", "NormalizationEvent",
               "ExternalProcessRunner", "ProcessExecutionResult", "ProcessRunnerError",
               "ProcessTimeoutError", "ProcessExecutionError", "PromptHasher",
               "StageExecutionRecord", "TelemetryPort", "NullTelemetryAdapter",
               "build_default_validation_engine", "StronglyTypedTextExtractor",
               "PolymorphicValidationEngine", "StructuralEquationValidator",
               "PassthroughIntegrityValidator", "TesseractProvider"}
    retired_modules = {"core.pipeline.orchestrator", "core.pipeline.job",
                       "core.pipeline.state_projection", "core.pipeline.state_store",
                       "core.metrics.exporters", "apps.llm_workers.__main__",
                       "runtime.recovery", "runtime.resumer", "apps.cli.main",
                       "apps.cli.pdf_inbox", "apps.cli.pdf_product",
                       "apps.lab.offline_pdf_lab", "apps.lab.t07_foreground_compare",
                       "apps.ocr_router.__main__", "apps.lab.convergence_compose_preflight",
                       "apps.lab.convergence_db_bootstrap", "infra.db.local_volume_bootstrap",
                       "infra.db.volume_ownership", "tools.pppr_local_preflight",
                       "apps.daemons.chaos_runner", "apps.daemons.fake_gemini",
                       "runtime.engine", "runtime.chunk_staging", "runtime.publication_pipeline",
                       "apps.daemons.reconciler", "runtime.sweeper",
                       "apps.compiler.__main__", "infra.db.assembly_recovery",
                       "runtime.admission_mechanism", "runtime.backpressure_mechanism",
                       "runtime.coordinated_shutdown", "runtime.operational_visibility",
                       "runtime.settings", "core.execution.admission",
                       "core.execution.backpressure", "core.execution.cancellation",
                       "core.execution.coordination", "core.execution.shutdown",
                       "core.execution.visibility", "core.execution.handlers",
                       "infra.db.fsm_repository", "infra.db.system_repo",
                       "infra.db.control_repo", "infra.db.context_snapshot_repo",
                       "infra.db.staged_publication", "infra.db.event_repo", "infra.db.bootstrap",
                       "core.execution.state", "core.execution.semantic_classification",
                       "core.execution.event_log", "core.execution.invariants",
                       "core.execution.job_model", "core.execution.context_boundaries",
                       "core.compiler.assembler", "core.compiler.assembly_context",
                       "core.compiler.context_resolver", "core.compiler.service",
                       "core.compiler.ports", "core.compiler.exceptions",
                       "infra.db.document_repository", "infra.db.materialized_repo",
                       "core.ast.registry", "core.ast.segmenter", "core.segmenter",
                       "core.segmenter.normalizer", "core.segmenter.policies",
                       "core.segmenter.protocols", "core.segmenter.segmenters", "core.segmenter.service",
                       "infra.os.resource_monitor", "core.execution.ports", "core.execution.constants",
                       "apps.compiler.log_parser", "apps.compiler.sandbox.server",
                       "apps.lab.pppr_offline_scope", "core.pipeline.workflow",
                       "core.routing.models", "core.routing.protocols", "core.routing.router",
                       "core.chunking.chunker", "core.chunking.policies", "core.chunking.models",
                       "core.chunking.protocols", "core.chunking.exceptions",
                       "core.context.runtime_provider", "core.normalization.bootstrap",
                       "core.normalization.pipeline", "core.normalization.registry",
                       "core.normalization.normalizer", "core.normalization.html_decoder",
                       "core.normalization.unicode", "tools.evaluation.execution",
                       "tools.evaluation.execution.process_runner", "tools.evaluation.execution.errors",
                       "core.metrics.metrics", "core.telemetry.ports", "core.prompting.hasher",
                       "apps.api", "apps.api.server", "apps.ocr_workers", "apps.ocr_workers.router",
                       "infra.redis", "infra.redis.queues", "core.utils.config", "core.utils.time",
                       "core.validation.error_taxonomy", "core.validation.latex_validator",
                       "core.validation.math_validator", "core.validation.interfaces",
                       "core.validation.ast", "core.validation.ast.engine",
                       "core.validation.ast.extractors", "core.validation.ast.factory",
                       "core.validation.ast.models", "core.validation.ast.protocols",
                       "core.validation.ast.validators", "core.validation.ast.validators.strategy",
                       "core.validation.ast.validators.structural",
                       "infra.extraction.providers.tesseract_provider"}
    for package in ("tools/evaluation/execution", "apps/api", "apps/ocr_workers", "infra/redis",
                    "core/validation/ast", "core/validation/ast/validators"):
        assert not (ROOT / package / "__init__.py").exists(), package
    for ddl in ("schema.sql", "schema_fsm.sql", "schema_queue.sql",
                "schema_event.sql", "schema_materialized.sql"):
        assert not (ROOT / "infra" / "db" / ddl).exists(), ddl
    assert all(not (ROOT / (module.replace(".", "/") + ".py")).exists()
               for module in retired_modules)
    roots = ("apps", "audit", "bootstrap", "core", "experiments",
             "infra", "runtime", "tests", "tools")
    paths = sorted(path for name in roots for path in (ROOT / name).rglob("*.py"))
    assert paths
    references = []
    for path in paths:
        tree = _tree(path.relative_to(ROOT).as_posix())
        for node in ast.walk(tree):
            names: set[str] = set()
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.alias):
                names.update(node.name.split("."))
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.update(node.module.split("."))
            imported = (node.module if isinstance(node, ast.ImportFrom)
                        else node.name if isinstance(node, ast.alias) else None)
            if imported in retired_modules:
                references.append((path.relative_to(ROOT).as_posix(),
                                   getattr(node, "lineno", 0), [imported]))
            if isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    imported_module = node.module + "." + alias.name
                    if imported_module in retired_modules:
                        references.append((path.relative_to(ROOT).as_posix(),
                                           getattr(node, "lineno", 0), [imported_module]))
            if names & retired:
                references.append((path.relative_to(ROOT).as_posix(),
                                   getattr(node, "lineno", 0), sorted(names & retired)))
    assert not references, references
