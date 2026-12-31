"""Local development API. Serial access for trusted local consumers."""
from __future__ import annotations

import ctypes
import json
from contextlib import contextmanager
from collections.abc import Callable, Iterator
from importlib import metadata
import os
import shutil
import threading
import tomllib
from dataclasses import replace
from pathlib import Path
from typing import Any, Literal

from apps.bootstrap import document_pipeline as pipeline
from apps.bootstrap.extraction_config import DocumentExtractionConfiguration, ExtractionProviderId
from apps.bootstrap.translation_config import DocumentTranslationConfiguration, TranslationProviderId
from apps.lab import r5_t2_preparation as prep
from infra.adapters import index_translate_runtime as runtime, mineru_host as host
from infra.adapters.mineru_capture import read_regular
from infra.adapters.mineru_execution import MinerUConfiguration
from infra.adapters.mineru_middle import PROFILE

_TRANSLATION = "index-translate-9b-q8"
_SERIAL = threading.Lock()
_DECLARATIONS = {"digital_layer_declared_reliable", "personal_use_license_confirmed"}
_RENDERING = {"document_class", "paper", "orientation", "font_size", "margin_mm", "navigation", "binding_mm",
              "two_sided", "page_style", "page_numbering", "caption_alignment", "caption_size"}


class InputError(ValueError):
    """Invalid local request before dispatch to the common operation."""


class BusyError(InputError):
    """Another local consumer holds the operation gate."""


@contextmanager
def _process_gate() -> Iterator[None]:
    # A single shared authority may be touched by two different work directories.
    if os.name == "nt":
        kernel = host._dll("kernel32")
        create = kernel.CreateMutexW
        create.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        create.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        # Presence of the kernel object is the gate. Never wait or claim ownership.
        getattr(ctypes, "set_last_error")(0)
        handle = create(None, False, r"Global\TranslatorPdf.R5.LocalOperation.v1")
        error = getattr(ctypes, "get_last_error")()
        if not handle:
            raise BusyError("cannot establish local operation gate")
        try:
            if error == 183:  # ERROR_ALREADY_EXISTS
                raise BusyError("local operation already active")
            yield
        finally:
            kernel.CloseHandle(handle)
    else:
        import fcntl
        fd = os.open(Path.home(), os.O_RDONLY)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise BusyError("local operation already active") from exc
            yield
        finally:
            os.close(fd)


def _table(value: Any, name: str, keys: set[str], *, optional: bool = False) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{name}: expected table")
    unknown = value.keys() - keys
    missing = set() if optional else keys - value.keys()
    if unknown or missing:
        raise InputError(f"{name}: unknown {sorted(unknown)}, missing {sorted(missing)}")
    return value


def _presentation(config: pipeline.DocumentPipelineConfiguration,
                  options: dict[str, Any]) -> pipeline.DocumentPipelineConfiguration:
    fields = _table(options, "rendering", _RENDERING, optional=True).copy()
    for key in ("paper", "margin_mm"):
        if isinstance(fields.get(key), list):
            fields[key] = tuple(fields[key])
    result = replace(config, **fields)
    pipeline._admit_configuration(result)
    return result


def _resources(config: pipeline.DocumentPipelineConfiguration, group: str) -> None:
    """Presence only. Native supervisors still verify content before use."""
    ex, tr = config.extraction.resources, config.translation.resources
    paths: list[Path]
    if group == "extraction":
        paths = [ex.venv / "Scripts/python.exe",
                 *(ex.model_root / "MinerU-4_models_onnx" / name for name, _, _ in host.MODEL_PINS)]
    elif group == "translation":
        manifest = read_regular(tr.runtime_manifest)
        if prep.sha(manifest) != runtime.RUNTIME_MANIFEST_SHA256:
            raise InputError("translation.runtime_manifest: identity mismatch")
        records = json.loads(manifest)["extracted_verified"]
        paths = [tr.model, *(tr.binroot / record["name"] for record in records)]
    else:
        compiler = config.compiler
        if compiler is None or compiler.name.casefold() != "pdflatex.exe":
            raise InputError("compiler: expected pdflatex.exe")
        paths = [compiler, compiler.with_name("findtexmf.exe")]
    for path in paths:
        if not host.plain(path).is_file():
            raise InputError(f"expected resource file: {path.name}")


_GROUPS = ("extraction", "translation", "compiler")


def _pdfium() -> str:
    try:
        return "PRESENT" if metadata.version("pypdfium2") == "5.15.2" else "VERSION_MISMATCH"
    except metadata.PackageNotFoundError:
        return "MISSING"


def inspect_local(config_file: str | Path | None = None, *, doctor: bool = False) -> dict[str, Any]:
    """Read-only inventory. Never claim eligibility from file presence."""
    profiles = {"extraction": PROFILE, "translation": _TRANSLATION, "compiler": "pdflatex"}
    checks: dict[str, str] = dict.fromkeys(_GROUPS, "UNCHECKED")
    report: dict[str, Any] = {"profiles": profiles, "checks": checks, "eligibility": "UNVERIFIED",
                              "capabilities": {"extraction": "PDF digital TXT",
                                               "translation": "EN→ES", "compiler": "LaTeX→PDF"}}
    if config_file is None:
        if doctor:
            raise InputError("doctor requires configuration")
        return report
    try:
        config, source, vocab, work, destination, _, _ = _resolve(Path(config_file), None)
    except (OSError, ValueError, RuntimeError, TypeError, OverflowError) as exc:
        raise InputError(str(exc)) from exc
    for group in _GROUPS:
        try:
            _resources(config, group)
            checks[group] = "PRESENT"
        except FileNotFoundError:
            checks[group] = "MISSING"
        except (OSError, ValueError, RuntimeError):
            checks[group] = "INVALID_OR_UNREADABLE"
    if doctor:
        try:
            host.require_host()
            checks["host"] = "COMPATIBLE"
        except RuntimeError:
            checks["host"] = "NEEDS_WIN64_PYTHON_3.11.9"
        checks["pypdfium2"] = _pdfium()
        capacity: dict[str, int | None] = {"ram": None, "commit_headroom": None}
        if checks["host"] == "COMPATIBLE":
            try:
                capacity["ram"], capacity["commit_headroom"] = host.memory()
            except (OSError, RuntimeError, AttributeError):
                checks["memory"] = "UNAVAILABLE"
        for role, parent in (("work", work.parent), ("destination", destination.parent)):
            try:
                capacity[role] = shutil.disk_usage(parent).free
            except OSError:
                capacity[role] = None
                checks[role + "_space"] = "UNAVAILABLE"
        report["available_bytes"] = capacity
        report["recommended_available_ram_bytes"] = 15 * 2**30
        report["network_policy"] = "LOCAL_PROCESSING"
        for name, path in (("source", source), ("vocabulary", vocab)):
            try:
                if not host.plain(path).is_file():
                    raise InputError(name)
                if name == "vocabulary":
                    prep.admitted_vocabulary(read_regular(path))
                checks[name] = "PRESENT"
            except FileNotFoundError:
                checks[name] = "MISSING"
            except (OSError, ValueError, RuntimeError):
                checks[name] = "INVALID_OR_UNREADABLE"
        checks["work"] = "EXISTS" if os.path.lexists(work) else "ABSENT"
        checks["destination"] = "EXISTS" if os.path.lexists(destination) else "ABSENT"
    return report


def _resolve(file: Path, rendering: dict[str, Any] | None):
    if ".." in file.parts:
        raise InputError("config: parent traversal")
    file = file.absolute()
    data = tomllib.loads(read_regular(file).decode("utf-8"))
    def path(value: Any, base: Path = file) -> Path:
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            raise InputError("expected a nonempty path")
        p = Path(value)
        if ".." in p.parts or (p.anchor and not p.is_absolute()):
            raise InputError("ambiguous resource or operation path")
        return base.parent / p

    # Optional separate machine inventory. No overlays, nesting or ambient lookup.
    resources = file
    if "resources" in data:
        resources = path(data.pop("resources"))
        inventory = tomllib.loads(read_regular(resources).decode("utf-8"))
        _table(inventory, "resources", {"schema_version", "vocabulary", "compiler",
                                       "extraction", "translation"})
        version = inventory.pop("schema_version")
        if type(version) is not int or version != 1 or inventory.keys() & data.keys():
            raise InputError("incompatible or overlapping resources")
        data.update(inventory)
    problems = data.pop("scientific_problems", [])
    defaults = data.pop("rendering", {})
    _table(data, "config", {"schema_version", "source", "vocabulary", "work", "destination",
                            "compiler", "declarations", "extraction", "translation"})
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise InputError("unsupported schema_version")
    if not isinstance(problems, list) or not all(isinstance(p, str) for p in problems):
        raise InputError("scientific_problems: expected array of strings")
    declarations = _table(data["declarations"], "declarations", _DECLARATIONS | {"offline_confirmed"}, optional=True).copy()
    legacy = declarations.pop("offline_confirmed", False)
    if type(legacy) is not bool or declarations.keys() != _DECLARATIONS:
        raise InputError("explicit declarations required")
    if not all(value is True for value in declarations.values()):
        raise InputError("explicit declarations required")
    ex = _table(data["extraction"], "extraction", {"profile", "venv", "model_root", "preventive_seconds"})
    tr = _table(data["translation"], "translation", {"profile", "binroot", "model", "runtime_manifest"})
    if tr["profile"] != _TRANSLATION:
        raise InputError("unknown translation profile")
    if not isinstance(ex["profile"], str):
        raise InputError("extraction.profile: expected string")
    if type(ex["preventive_seconds"]) is not int:
        raise InputError("extraction.preventive_seconds: expected integer")

    config = pipeline.DocumentPipelineConfiguration(
        DocumentExtractionConfiguration(ExtractionProviderId.MINERU, ex["profile"],
            MinerUConfiguration(path(ex["venv"], resources), path(ex["model_root"], resources), ex["preventive_seconds"])),
        DocumentTranslationConfiguration(TranslationProviderId.INDEX_TRANSLATE, prep.profile_digest(),
            runtime.IndexTranslateResources(path(tr["binroot"], resources), path(tr["model"], resources), path(tr["runtime_manifest"], resources))),
        compiler=path(data["compiler"], resources))
    config = _presentation(config, defaults)
    if rendering is not None:
        config = _presentation(config, rendering)
    work, destination = path(data["work"]), path(data["destination"])
    pipeline._operation_paths(config, work, destination)
    source, vocab = path(data["source"]), path(data["vocabulary"], resources)
    for item in (file, resources, source, vocab):
        if item.is_relative_to(work) or item == destination:
            raise InputError("operation overlaps input")
    return config, source, vocab, work, destination, declarations, tuple(problems)


def run_pdf(config_file: str | Path, *, mode: Literal["start", "status", "resume"],
            execution_authorized: bool = False, one_batch: bool = False,
            restart_batch: bool = False, reconcile_only: bool = False, pause_requested: Callable[[], bool] | None = None,
            rendering: dict[str, Any] | None = None,
            progress: Callable[[str, int, int], None] | None = None) -> pipeline.DocumentOperationResult:
    """Delegate once. No background execution, retries, printing or stored permission."""
    if mode not in ("start", "status", "resume"):
        raise InputError("unknown mode")
    if type(one_batch) is not bool or (one_batch and mode == "status"):
        raise InputError("invalid batch option")
    if type(restart_batch) is not bool or (restart_batch and (mode != "resume" or one_batch or reconcile_only)):
        raise InputError("invalid restart option")
    if type(reconcile_only) is not bool or (reconcile_only and (mode != "resume" or one_batch)):
        raise InputError("invalid reconciliation option")
    if pause_requested is not None and (mode == "status" or not callable(pause_requested)):
        raise InputError("invalid pause callback")
    if type(execution_authorized) is not bool or execution_authorized != (mode != "status"):
        raise InputError("start/resume require explicit authorization; status forbids it")
    if not _SERIAL.acquire(blocking=False):
        raise BusyError("local operation already active in this process")
    try:
        with _process_gate():
            try:
                config, source, vocab, work, destination, declarations, problems = _resolve(
                    Path(config_file), rendering)
                if mode == "start" and (os.path.lexists(work) or os.path.lexists(destination)):
                    raise InputError("start requires fresh work and destination")
                if mode != "status":
                    host.require_host()
                    if _pdfium() != "PRESENT":
                        raise InputError("pypdfium2 version differs")
                    for group in _GROUPS:
                        _resources(config, group)
                pdf, vocabulary = read_regular(source), read_regular(vocab)
            except InputError:
                raise
            except (OSError, ValueError, RuntimeError, TypeError, OverflowError) as exc:
                raise InputError(str(exc)) from exc
            options: dict[str, Any] = {} if progress is None else {"progress": progress}
            if restart_batch:
                options["restart_batch"] = True
            if reconcile_only:
                options["reconcile_only"] = True
            if pause_requested is not None:
                options["pause_requested"] = pause_requested
            if one_batch:
                options["one_batch"] = True
            return pipeline.run_configured_pdf(
                config, pdf, vocabulary, work, destination, mode=mode,
                execution_authorized=execution_authorized, scientific_problems=problems,
                digital_layer_declared_reliable=declarations["digital_layer_declared_reliable"],
                personal_use_license_confirmed=declarations["personal_use_license_confirmed"], **options)
    finally:
        _SERIAL.release()
