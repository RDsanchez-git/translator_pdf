"""Consume a supervised capture, not a translation or publication route."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

from infra.adapters.mineru_capture import admit_capture, read_regular, require, sha
from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle


def review(case_dir, source, expected_receipt, aggregate_path, expected_aggregate, *, historical=False, physical_coverage=False):
    evidence = admit_capture(case_dir, source, expected_receipt, aggregate_path, expected_aggregate,
                             historical=historical)
    report = {
        "status": "OBSERVATIONS_ONLY", "historical": historical,
        "source_sha256": evidence.source.sha256, "receipt_sha256": evidence.receipt.sha256,
        "aggregate_sha256": expected_aggregate, "native_sha256": evidence.native.sha256,
        "pages": [asdict(page) for page in evidence.pages],
        "blocks": [asdict(block) for block in evidence.blocks],
        "assets": [{"path": a.path, "sha256": a.evidence.sha256} for a in evidence.assets],
        "scientific_admission": "NOT_EVALUATED",
    }

    if physical_coverage:
        from tools.evaluation.physical_coverage import observe_coverage

        report["physical_coverage"] = observe_coverage(evidence)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("case_dir", type=Path)
    ap.add_argument("source", type=Path)
    ap.add_argument("receipt_sha256")
    ap.add_argument("aggregate", type=Path)
    ap.add_argument("aggregate_sha256")
    ap.add_argument("output", type=Path)
    ap.add_argument("--historical", action="store_true")
    ap.add_argument("--physical-coverage", action="store_true")
    args = ap.parse_args()
    report = review(args.case_dir.absolute(), read_regular(args.source.absolute()), args.receipt_sha256,
                    args.aggregate.absolute(), args.aggregate_sha256, historical=args.historical,
                    physical_coverage=args.physical_coverage)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
