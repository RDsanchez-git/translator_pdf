"""Local compilation custody; the trusted supervisor owns physical execution.

No publication, dispatch, inference or claim of scientific admission.
Cooperative process-crash model, not power-loss or adversarial filesystem safety.
"""
from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
from typing import Literal

import fitz

from apps.document_reconstruction import RecoveredComposition
from apps.lab.r5_t2_effect import ROOT_NAME
from apps.lab.r5_t2_preparation import sha
from core.chunking.protected_unit import identity, require
from infra.adapters.mineru_capture import read_regular
from infra.adapters import r5_miktex as miktex

AUTHORITY_NAME = "pprof_r5_pdf_compilation_authority_v1"
LIMIT = 64 * 1024 * 1024
RECORD_LIMIT = 64 * 1024
Supervisor = Callable[[Path, str], dict[str, object]]


@dataclass(frozen=True, slots=True)
class CompilationResult:
    compilation_digest: str
    attempt: int
    state: Literal["COMPILED_PENDING_REVIEW", "FAILED_CLOSED"]
    pdf_path: Path | None
    pdf_sha256: str | None
    evidence_sha256: str | None = None


def _directory(path: Path) -> None:
    for item in (path, *path.parents):
        info = item.lstat()
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & 0x400, "reparse compilation path")
    require(path.is_dir(), "compilation path is not a directory")


def _exists(path: Path) -> bool:
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def _read(path: Path, limit: int = LIMIT) -> bytes:
    require(path.lstat().st_size <= limit, "compilation file exceeds limit")
    data = read_regular(path)
    require(len(data) <= limit, "compilation file exceeds limit")
    return data


def _json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _inputs(composition: RecoveredComposition, compiler_sha256: str) -> dict[str, object]:
    require(all(re.fullmatch(r"[0-9a-f]{64}", pin) is not None for pin in
                (composition.confirmed_input_digest, composition.composition_digest, compiler_sha256)),
            "invalid compilation identity")
    require(bool(composition.tex) and len(composition.tex) + sum(len(b) for _, b in composition.assets)
            <= LIMIT, "compilation input exceeds limit")
    assets = [(name, sha(data)) for name, data in composition.assets]
    names = [name for name, _ in assets]
    require(names == sorted(set(names)) and all(name == "assets/" + digest + ".jpg"
                and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")
                for (name, digest), (_, data) in zip(assets, composition.assets, strict=True)),
            "invalid compilation assets")
    binding = {"contract": "r5.recovered-composition.v1",
               "confirmed_input": composition.confirmed_input_digest,
               "tex": sha(composition.tex), "assets": assets}
    require(identity(binding) == composition.composition_digest, "composition identity mismatch")
    return {"contract": "r5.compilation.v1", "composition": composition.composition_digest,
            "confirmed_input": composition.confirmed_input_digest, "compiler": compiler_sha256,
            "tex": binding["tex"], "assets": assets, "scientific_problems": composition.scientific_problems}


def _verify_inputs(folder: Path, composition: RecoveredComposition, attempt: bytes) -> None:
    _directory(folder)
    _directory(folder / "work" / "assets")
    require(_read(folder / "attempt.json", RECORD_LIMIT) == attempt, "compilation attempt differs")
    work = folder / "work"
    require(_read(work / "document.tex") == composition.tex, "compilation TeX differs")
    require({p.name for p in (work / "assets").iterdir()} ==
            {Path(name).name for name, _ in composition.assets}, "compilation asset set differs")
    for name, data in composition.assets:
        require(_read(work / name) == data, "compilation asset differs")


def _receipt(folder: Path, key: str, number: int, attempt: bytes, compiler_sha256: str,
             closure: dict[str, object], *, native: bool = False) -> tuple[bytes, CompilationResult]:
    common = {"compiler_sha256", "returncode", "job_closed", "active_processes_at_return",
              "active_processes_before_close", "assigned", "exact_job_member",
              "normal_zero_active_verified", "passes", "pdf_sha256", "pdf_bytes", "pages"}
    if native:
        common.add("evidence_sha256")
    require(set(closure) == common and closure["compiler_sha256"] == compiler_sha256
            and all(closure[k] is True for k in ("job_closed", "assigned", "exact_job_member",
                                                  "normal_zero_active_verified"))
            and all(type(closure[k]) is int and closure[k] == 0 for k in
                    ("active_processes_at_return", "active_processes_before_close"))
            and type(closure["passes"]) is int and closure["passes"] in (1, 2)
            and type(closure["returncode"]) is int, "compilation closure not verified")
    evidence = closure.get("evidence_sha256")
    if native:
        require(isinstance(evidence, str) and re.fullmatch(r"[0-9a-f]{64}", evidence) is not None,
                "invalid native evidence identity")
        miktex.verify_evidence(folder / "work", compiler_sha256, closure)
    if closure["returncode"] != 0:
        require(all(closure[k] is None for k in ("pdf_sha256", "pdf_bytes", "pages")),
                "failed closure claims PDF")
        result = CompilationResult(key, number, "FAILED_CLOSED", None, None,
                                   evidence if isinstance(evidence, str) else None)
    else:
        path = folder / "work" / "document.pdf"
        pdf = _read(path)
        digest = sha(pdf)
        require(closure["pdf_sha256"] == digest and type(closure["pdf_bytes"]) is int
                and closure["pdf_bytes"] == len(pdf), "compiled PDF identity mismatch")
        with fitz.open(stream=pdf, filetype="pdf") as doc:
            require(doc.is_pdf and not doc.is_repaired and not doc.is_encrypted and not doc.needs_pass
                    and not (doc.metadata or {}).get("encryption") and doc.page_count > 0
                    and type(closure["pages"]) is int and closure["pages"] == doc.page_count,
                    "compiled PDF structure mismatch")
            for page in doc:
                require(not page.rect.is_empty and not page.rect.is_infinite, "invalid compiled page")
        result = CompilationResult(key, number, "COMPILED_PENDING_REVIEW", path, digest,
                                   evidence if isinstance(evidence, str) else None)
    record = _json({"contract": "r5.compilation-receipt.miktex.v1" if native else "r5.compilation-receipt.v1",
                    "attempt_sha256": sha(attempt),
                    "state": result.state, "closure": closure})
    return record, result


def _compile_or_recover(composition: RecoveredComposition, compiler_sha256: str,
                        supervisor: Supervisor, *, retake: bool = False,
                        native: bool = False, before_reserve: Callable[[], None] | None = None) -> CompilationResult:
    """Recover a confirmed result or invoke a trusted supervisor once per attempt.

    An absent/invalid receipt after reservation is uncertain; never replay it.
    Only a verified failed closure permits the explicitly requested second attempt.
    The supervisor must independently verify actual process closure, not assert it.
    """
    require(type(retake) is bool, "invalid retake")
    binding = _inputs(composition, compiler_sha256)
    if native:
        binding["contract"] = miktex.NATIVE_CONTRACT
    key = identity({"contract": binding["contract"],
                    "composition": composition.composition_digest, "compiler": compiler_sha256})
    root = Path.home().absolute() / ROOT_NAME
    _directory(root)
    authority = root / AUTHORITY_NAME
    authority.mkdir(exist_ok=True)
    _directory(authority)
    generation = authority / key
    generation.mkdir(exist_ok=True)
    _directory(generation)
    previous: str | None = None
    for number in (1, 2):
        folder = generation / str(number)
        attempt = _json({"compilation": key, "attempt": number, "previous_failure": previous,
                         "inputs": binding})
        require(len(attempt) <= RECORD_LIMIT, "compilation record exceeds limit")
        if _exists(folder):
            _verify_inputs(folder, composition, attempt)
            require(_exists(folder / "receipt.json"), "compilation attempt uncertain")
            saved = _read(folder / "receipt.json", RECORD_LIMIT)
            record = json.loads(saved)
            expected, result = _receipt(folder, key, number, attempt, compiler_sha256, record["closure"], native=native)
            require(saved == expected, "compilation receipt differs")
            if number == 1 and result.state == "FAILED_CLOSED" and (retake or _exists(generation / "2")):
                previous = sha(saved)
                continue
            require(number == 2 or not _exists(generation / "2"), "unexpected compilation retake")
            return result
        require(number == 2 or not _exists(generation / "2"), "orphan compilation retake")
        require(number == 1 or (retake and previous is not None), "retake not authorized")
        if before_reserve is not None:
            before_reserve()
        folder.mkdir(exist_ok=False)
        work = folder / "work"
        (work / "assets").mkdir(parents=True)
        _write(folder / "attempt.json", attempt)
        _write(work / "document.tex", composition.tex)
        for name, data in composition.assets:
            _write(work / name, data)
        _verify_inputs(folder, composition, attempt)
        closure = supervisor(work, compiler_sha256)
        _verify_inputs(folder, composition, attempt)
        record, result = _receipt(folder, key, number, attempt, compiler_sha256, closure, native=native)
        if result.pdf_path is not None:
            with result.pdf_path.open("r+b") as stream:
                os.fsync(stream.fileno())
        _write(folder / "receipt.json", record)
        return result
    raise AssertionError("unreachable compilation attempt")


def compile_or_recover(composition: RecoveredComposition, compiler_sha256: str,
                       supervisor: Supervisor, *, retake: bool = False) -> CompilationResult:
    """Development-only trusted supervisor; never establishes native evidence."""
    return _compile_or_recover(composition, compiler_sha256, supervisor, retake=retake)


def compile_miktex_or_recover(composition: RecoveredComposition, compiler_sha256: str,
                              *, offline_confirmed: bool = False,
                              retake: bool = False) -> CompilationResult:
    """Common native entry. Recovery requires retained evidence, not an installed compiler.

    A new effect requires an explicit offline declaration and the historical pin.
    No caller-supplied supervisor is accepted on this entry.
    """
    require(compiler_sha256 == miktex.PIN, "unsupported native compiler identity")
    require(type(offline_confirmed) is bool, "invalid offline declaration")

    def authorize() -> None:
        miktex.authorize(compiler_sha256, offline_confirmed)

    def supervise(work: Path, pin: str) -> dict[str, object]:
        return miktex.supervise_miktex(work, pin, offline_confirmed=offline_confirmed)

    return _compile_or_recover(composition, compiler_sha256, supervise, retake=retake,
                               native=True, before_reserve=authorize)
