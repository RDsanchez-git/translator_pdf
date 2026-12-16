"""C4/T06: pure source checks for the supported PDF->PDF product entrypoints.

No import of the application, execution, HTTP, Docker, SQLite, PDF or temp files.
Shared historical libraries remain available to benchmarks/tests.
The excluded R1 executor and its private constructor must stay absent.
"""
from __future__ import annotations

import ast
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _tree(relative: str) -> ast.Module:
    with tokenize.open(ROOT / relative) as source:
        return ast.parse(source.read(), filename=relative)


def _def(tree: ast.Module, name: str) -> ast.FunctionDef | ast.AsyncFunctionDef:
    functions = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
    ]
    assert len(functions) == 1, (name, len(functions))
    return functions[0]


def test_t06_cli_never_imports_or_dispatches_r1_executor():
    tree = _tree("apps/cli/main.py")
    imports = [
        name.name
        for statement in ast.walk(tree)
        if isinstance(statement, ast.Import)
        for name in statement.names
    ] + [
        statement.module or ""
        for statement in ast.walk(tree)
        if isinstance(statement, ast.ImportFrom)
    ]
    assert not any(
        name == "core.pipeline.orchestrator"
        or name in (
            "core.pipeline.job", "apps.llm_workers.dispatcher",
            "apps.cli.legacy_translate_async",
        )
        for name in imports
    )
    calls = [
        node.func.id for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    ]
    assert "build_pipeline" not in calls
    assert "TranslationPipeline" not in calls
    assert "AsyncDispatcher" not in calls

    legacy = _def(tree, "handle_translate_async")
    assert len(legacy.body) == 2  # docstring + fail-closed
    assert isinstance(legacy.body[-1], ast.Raise)
    assert "C4_T06_R1_LEGACY_ENTRYPOINT_DISABLED" in ast.unparse(legacy.body[-1])

    parser = _def(tree, "parse_arguments")
    registrations = [
        call for call in ast.walk(parser)
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
        and call.func.attr == "set_defaults"
    ]
    assert len(registrations) == 2
    handlers = {
        kw.value.id
        for call in registrations for kw in call.keywords
        if kw.arg == "func" and isinstance(kw.value, ast.Name)
    }
    assert handlers == {
        "handle_translate", "handle_status",
    }
    assert "handle_translate_async" not in handlers
    assert "run_admitted_pdf" in (ROOT / "apps/cli/main.py").read_text(encoding="utf-8")
    assert not (ROOT / "apps/cli/legacy_translate_async.py").exists()
    factory = _tree("apps/bootstrap/pipeline_factory.py")
    functions = {node.name for node in factory.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert not functions & {"build_pipeline", "_build_context_stack"}
    assert {"build_extraction_pipeline", "build_healing_pipeline",
            "build_document_profiler"} <= functions


def test_t06_supported_launchers_select_engine_not_r3():
    compose_base = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    compose_runtime = (ROOT / "docker-compose.runtime.yml").read_text(encoding="utf-8")
    compose_lab = (ROOT / "docker-compose.convergence-lab.yml").read_text(encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

    launchers = (compose_base, compose_runtime, compose_lab, dockerfile)
    assert all("apps/llm_workers/__main__.py" not in source for source in launchers)
    assert "runtime/engine.py" in compose_base
    assert "runtime/engine.py" in compose_lab
    assert 'CMD ["python", "runtime/engine.py"]' in dockerfile
    assert 'translator-pdf = "apps.cli.main:main"' in project


def test_t06_retired_r1_symbols_have_no_source_references():
    retired = {"build_pipeline", "_build_context_stack",
               "ChunkerProtocolAdapter", "legacy_translate_async", "TranslationPipeline",
               "TranslationJob", "PipelineStep", "FSMStateStore", "StateStoreProtocol",
               "DefaultPipelineStateProjection", "PipelineStateProjectionPolicy",
               "ConsoleMetricsExporter", "JsonMetricsExporter",
               "LLMWorkerDaemon", "TaskLeaseHeartbeat",
               "AbandonedProcessWatchdog", "OnDemandResumeManager",
               "handle_sweep", "handle_resume"}
    retired_modules = {"core.pipeline.orchestrator", "core.pipeline.job",
                       "core.pipeline.state_projection", "core.pipeline.state_store",
                       "core.metrics.exporters", "apps.llm_workers.__main__",
                       "runtime.recovery", "runtime.resumer"}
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
