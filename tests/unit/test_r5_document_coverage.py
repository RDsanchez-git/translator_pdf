"""Diagnostics are projections, never operation or translation authority."""
import json
from dataclasses import replace

import pytest

from apps import document_coverage as coverage
from apps.bootstrap import document_pipeline, local_cli
from core.extraction.text_coverage import BlockComparison, Difference, PageComparison

pytestmark = pytest.mark.unit


def _page():
    changes = tuple(Difference(kind, (1, 3), (1, 2)) for kind in (
        "source_only", "capture_only", "possible_duplicate", "replacement", "source_only"))
    blocks = (
        BlockComparison("/pages/0/blocks/2/content/4", "different", (3, 4), changes),
        BlockComparison("private text", "uncertain", ()),
        BlockComparison("visual", "visual", ()),
        BlockComparison("math", "protected", ()),
        BlockComparison("formula", "anchored_prose", (0, 1)),
        BlockComparison("recovered", "recovered", ()),
        BlockComparison("match", "equal", ()),
    )
    return PageComparison("source", "native", 1, True, blocks, (0, 9), (4,))


def _report():
    return coverage.summarize_coverage(iter([_page(), PageComparison("source", "native", 2, False, (), (), ())]))


def test_counts_are_separate_and_bounded_by_page_block_and_kind():
    result = _report()
    assert result.state == "OBSERVED" and result.pages == 2
    assert dict(result.blocks) == {block.state: 1 for block in _page().blocks}
    notices = {item.code: item for item in result.notices}
    assert len(result.notices) == len(notices) == 8
    assert notices["R5-COV-005"].first_index == 0 and notices["R5-COV-005"].count == 2
    assert notices["R5-COV-006"].first_index == 4
    assert notices["R5-COV-007"].page == 2
    assert notices["R5-COV-001"].count == 2
    assert notices["R5-COV-008"].locator == "private text"


def test_no_findings_never_certifies_fidelity():
    page = replace(_page(), blocks=(_page().blocks[-1],), unassigned=(), uncertain=())
    report = coverage.summarize_coverage([page])
    assert local_cli._coverage_view(report) == {
        "state": "OBSERVED", "pages": 1, "blocks": {"equal": 1}, "warnings": []}
    with pytest.raises(ValueError):
        coverage.summarize_coverage([])


def test_incomplete_inspection_closes_generator_and_discards_partial_counts(monkeypatch):
    from infra.adapters import pdfium_coverage
    closed = []

    def inspect(_):
        try:
            yield object()
            yield object()
        finally:
            closed.append(True)

    def compare(_, pages):
        next(pages)
        yield _page()
        raise ValueError("corrupt")

    monkeypatch.setattr(pdfium_coverage, "inspect_geometry", inspect)
    monkeypatch.setattr(coverage, "compare_capture", compare)
    with pytest.raises(ValueError, match="corrupt"):
        coverage.inspect_capture(None)
    assert closed == [True]


@pytest.mark.parametrize("mode", ["start", "status", "resume"])
def test_json_safe_localization_retains_operation_failure(mode, monkeypatch, capsys):
    result = document_pipeline.DocumentOperationResult(
        "capture", "BLOCKED", reason="[R5-UNIT-001] unsupported active math token", coverage=_report())
    monkeypatch.setattr(local_cli.api, "run_pdf", lambda *a, **kw: result)
    flags = [] if mode == "status" else ["--authorize"]
    assert local_cli.main([mode, "--config", "secret.toml", "--json", *flags]) == 5
    output = capsys.readouterr()
    assert not output.err and "private text" not in output.out and "secret" not in output.out
    view = json.loads(output.out)
    assert view["schema_version"] == 1 and view["reason"] == "UNSUPPORTED_MATH"
    alerts = view["coverage"]["warnings"]
    assert len(alerts) == 8
    assert next(a for a in alerts if a["code"] == "R5-COV-001") == {
        "code": "R5-COV-001", "page": 1, "count": 2, "block": 3, "content": [5],
        "source_range": [1, 3], "capture_range": [1, 2]}
    assert "block" not in next(a for a in alerts if a["code"] == "R5-COV-008")


def test_human_output_limited_and_localized(monkeypatch, capsys):
    result = document_pipeline.DocumentOperationResult("measurement", "READY", coverage=_report())
    monkeypatch.setattr(local_cli.api, "run_pdf", lambda *a, **kw: result)
    assert local_cli.main(["status", "--config", "secret"]) == 3
    text = capsys.readouterr().out
    assert "private text" not in text and "secret" not in text
    assert "bloque 3.5" in text and text.count("[R5-COV-") == 5 and "--json" in text


def test_inspection_failure_has_a_dedicated_safe_reason(monkeypatch, capsys):
    result = document_pipeline.DocumentOperationResult(
        "capture", "BLOCKED", reason="[R5-COV-009] capture inspection failed",
        coverage=coverage.CoverageReport("FAILED"))
    monkeypatch.setattr(local_cli.api, "run_pdf", lambda *a, **kw: result)
    assert local_cli.main(["start", "--authorize", "--config", "secret", "--json"]) == 5
    report = json.loads(capsys.readouterr().out)
    assert report["reason"] == "COVERAGE_FAILED"
    assert report["coverage"] == {"state": "FAILED", "code": "R5-COV-009"}
