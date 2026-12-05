"""Development consumer of a supervised native capture; not a translation route."""
import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle


def sha(data):
    return hashlib.sha256(data).hexdigest()


def review(folder, source, expected_receipt):
    receipt = (folder / "worker_result.json").read_bytes()
    if sha(receipt) != expected_receipt:
        raise EvidenceError("receipt identity mismatch")
    row = json.loads(receipt)
    assets = {}
    for entry in row["artifacts"]:
        path = entry["path"]
        if path.startswith("official/images/"):
            if Path(path).as_posix() != path or ".." in Path(path).parts or "\\" in path:
                raise EvidenceError("unsafe asset path")
            assets[path.removeprefix("official/")] = (folder / path).read_bytes()
    evidence = adapt_mineru_middle(
        profile=PROFILE, digital_layer_declared_reliable=True, source_pdf=source,
        receipt_json=receipt, expected_receipt_sha256=expected_receipt,
        native_json=(folder / "native_middle.json").read_bytes(),
        official_json=(folder / "official/middle_json.json").read_bytes(), assets=assets)
    # Diagnostic projection for actual consumer requirements, not a second AST.
    # Includes all observations, including material not yet adjudicated.
    return {
        "status": "OBSERVATIONS_ONLY", "source_sha256": evidence.source.sha256,
        "receipt_sha256": evidence.receipt.sha256, "native_sha256": evidence.native.sha256,
        "pages": [asdict(page) for page in evidence.pages],
        "blocks": [asdict(block) for block in evidence.blocks],
        "assets": [{"path": a.path, "sha256": a.evidence.sha256} for a in evidence.assets],
        "scientific_admission": "NOT_EVALUATED",
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("receipt_sha256")
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    report = review(args.folder, args.source.read_bytes(), args.receipt_sha256)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
