"""Local development API. Serial access for trusted local consumers."""
from __future__ import annotations

import ctypes
import json
from contextlib import contextmanager
from collections.abc import Iterator
from importlib import metadata
import os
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
_DECLARATIONS = {"digital_layer_declared_reliable", "offline_confirmed", "personal_use_license_confirmed"}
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
    problems = data.pop("scientific_problems", [])
    defaults = data.pop("rendering", {})
    _table(data, "config", {"schema_version", "source", "vocabulary", "work", "destination",
                            "compiler", "declarations", "extraction", "translation"})
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise InputError("unsupported schema_version")
    if not isinstance(problems, list) or not all(isinstance(p, str) for p in problems):
        raise InputError("scientific_problems: expected array of strings")
    declarations = _table(data["declarations"], "declarations", _DECLARATIONS)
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

    def path(value: Any) -> Path:
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            raise InputError("expected a nonempty path")
        p = Path(value)
        if ".." in p.parts or (p.anchor and not p.is_absolute()):
            raise InputError("ambiguous resource or operation path")
        return file.parent / p

    config = pipeline.DocumentPipelineConfiguration(
        DocumentExtractionConfiguration(ExtractionProviderId.MINERU, ex["profile"],
            MinerUConfiguration(path(ex["venv"]), path(ex["model_root"]), ex["preventive_seconds"])),
        DocumentTranslationConfiguration(TranslationProviderId.INDEX_TRANSLATE, prep.profile_digest(),
            runtime.IndexTranslateResources(path(tr["binroot"]), path(tr["model"]), path(tr["runtime_manifest"]))),
        compiler=path(data["compiler"]))
    config = _presentation(config, defaults)
    if rendering is not None:
        config = _presentation(config, rendering)
    work, destination = path(data["work"]), path(data["destination"])
    pipeline._operation_paths(config, work, destination)
    source, vocab = path(data["source"]), path(data["vocabulary"])
    for item in (file, source, vocab):
        if item.is_relative_to(work) or item == destination:
            raise InputError("operation overlaps input")
    return config, source, vocab, work, destination, declarations, tuple(problems)


def run_pdf(config_file: str | Path, *, mode: Literal["start", "status", "resume"],
            execution_authorized: bool = False,
            rendering: dict[str, Any] | None = None) -> pipeline.DocumentOperationResult:
    """Delegate once. No background execution, retries, printing or stored permission."""
    if mode not in ("start", "status", "resume"):
        raise InputError("unknown mode")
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
            return pipeline.run_configured_pdf(
                config, pdf, vocabulary, work, destination, mode=mode,
                execution_authorized=execution_authorized, scientific_problems=problems,
                digital_layer_declared_reliable=declarations["digital_layer_declared_reliable"],
                offline_confirmed=declarations["offline_confirmed"],
                personal_use_license_confirmed=declarations["personal_use_license_confirmed"])
    finally:
        _SERIAL.release()
