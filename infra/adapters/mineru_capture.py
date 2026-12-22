"""Verify and consume recorded supervised MinerU capture; no inference."""
import hashlib
import json
import re
import stat
from pathlib import Path

from core.extraction.document_evidence import ExtractionEvidence
from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise EvidenceError(reason)


def read_regular(path: Path) -> bytes:
    for item in (path, *path.parents):
        info = item.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
                "reparse path")
    require(path.is_file(), "not a regular file")
    return path.read_bytes()


def admit_capture(case_dir: Path, source: bytes, expected_receipt: str,
                  aggregate_path: Path, expected_aggregate: str, *,
                  historical: bool = False) -> ExtractionEvidence:
    aggregate_bytes = read_regular(aggregate_path)
    require(sha(aggregate_bytes) == expected_aggregate, "aggregate identity mismatch")
    aggregate = json.loads(aggregate_bytes)
    require(aggregate["status"] == "CASES_COMPLETE_PENDING_REVIEW" and aggregate["errors"] == [],
            "supervisor not complete")
    case = json.loads(read_regular(case_dir / "case_summary.json"))
    matches = [row for row in aggregate["cases"] if row["case"] == case["case"]]
    require(matches == [case] and case["status"] == "COMPLETE" and case["returncode"] == 0
            and case["active_processes_at_return"] == 0 and case["normal_zero_active_verified"] is True
            and not case.get("cleanup_errors"), "case not confirmed by supervisor")
    require(sha(read_regular(case_dir / "worker.log")) == case["log_sha256"], "log identity mismatch")
    folder = case_dir if historical else case_dir / "capture"
    receipt = read_regular(folder / "worker_result.json")
    require(sha(receipt) == expected_receipt, "receipt identity mismatch")
    row = json.loads(receipt)
    require(case["result"] == row and case["input_sha256"] == sha(source), "case receipt/source mismatch")
    files = {}
    for entry in row["artifacts"]:
        path = entry["path"]
        require(isinstance(path, str) and re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", path)
                is not None and not any(x in {".", ".."} for x in path.split("/"))
                and path not in files, "unsafe or duplicate artifact path")
        data = read_regular(folder / path)
        require(len(data) == entry["bytes"] and sha(data) == entry["sha256"], "artifact identity mismatch")
        files[path] = data
    if not historical:
        require(row.get("package_pins") == aggregate.get("package_pins") and
                bool(row.get("package_pins")) and row.get("helper_sha256") == aggregate.get("helper_sha256")
                and bool(row.get("helper_sha256")), "capture code identity mismatch")
        require(files.get("source.pdf") == source, "snapshot identity mismatch")
    require({"native_middle.json", "official/middle_json.json", "official/markdown.md",
             "official/structured_content.json"} <= files.keys(), "incomplete capture artifacts")
    assets = {path.removeprefix("official/"): data for path, data in files.items()
              if path.startswith(("official/images/", "rendered/"))}
    return adapt_mineru_middle(
        profile=PROFILE, digital_layer_declared_reliable=True, source_pdf=source,
        receipt_json=receipt, expected_receipt_sha256=expected_receipt,
        native_json=files["native_middle.json"],
        official_json=files["official/middle_json.json"], assets=assets)
