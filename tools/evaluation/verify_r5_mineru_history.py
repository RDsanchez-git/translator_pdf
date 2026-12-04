"""Explicit private-artifact development witness; no SDK, no oracle changes.

Run from the repository root with python -m tools.evaluation.verify_r5_mineru_history ROOT.
ROOT contains the extracted common and multipage Basic RARs and pdfs/<sha256>.pdf.
No private content is emitted; input archives must be checked against HITO 0.2 first.
"""
import argparse
import hashlib
import json
from pathlib import Path

from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle

# Receipts recovered from the hash/CRC-checked historical archives; fixed before
# the corrected adapter run. Counts from HITO 0.2 and DC-03's prior contract.
CASES = {
    "P": ("fc3e66c53b99f0fb7cecfc9653eb00f3f814d0d08bf56ced61aa813d070b2386", 1, 11, 1, 0),
    "G": ("d744368113f9a4e3b182920a968a16e7389c7a82a03a956a309abe9dd2842a38", 1, 16, 3, 4),
    "T": ("0ed8ec16d5687510da0c934f1307b6b138f84c070b2402960caade68d3552808", 1, 4, 6, 1),
    "D01": ("cde397de97aa11e68ac9095d52ab9ad9df4183b83b695260895c492a0d1a79df", 3, 37, 19, 8),
    "D14": ("835b224aed0edfb78ca0423918cda41fa90648cfc2e65e431c1869e5e5462488", 3, 36, 39, 10),
    "S": ("358f92e3fc1cadd4735898acf0579eb21115aa5492045c0275609335a9ab0a9a", 1, 4, 0, 0),
}
INLINE = {"text", "equation_inline", "code_inline", "hyperlink"}
# Expected projection, independent of the adapter's mapping; no scientific
# adjudication of the role reported by the native producer.
ROLE_EXPECTATIONS = {
    "text": "text", "doc_title": "document_title", "paragraph_title": "heading",
    "ref_text": "reference", "header": "header", "footer": "footer",
    "page_number": "page_number", "aside_text": "aside", "page_footnote": "footnote",
    "image": "figure", "chart": "chart", "table": "table",
    "image_caption": "caption", "chart_caption": "caption", "table_caption": "caption",
    "image_footnote": "footnote", "chart_footnote": "footnote", "table_footnote": "footnote",
    "image_body": "visual_body", "chart_body": "visual_body", "table_body": "visual_body",
    "equation": "equation",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def leaves(items, path, link=None):
    for i, item in enumerate(items):
        loc = f"{path}/{i}"
        if item["type"] == "hyperlink":
            yield from leaves(item["content"], loc + "/content", item["url"])
        else:
            kind = {"text": "text", "equation_inline": "math", "code_inline": "code"}[item["type"]]
            yield (loc, kind, item["content"], tuple(item.get("styles", [])), link, None)


def blocks(items, path, page, parent=None):
    for i, row in enumerate(items):
        loc = f"{path}/{i}"
        content = row["content"]
        nested = isinstance(content, list) and any(x["type"] not in INLINE for x in content)
        span_rows = tuple(leaves(content, loc + "/content")) if isinstance(content, list) and not nested else ()
        yield (loc, parent, page, row.get("index"), row["type"], ROLE_EXPECTATIONS[row["type"]],
               tuple(row["bbox"]) if row.get("bbox") is not None else None,
               row.get("level"), row.get("continues_prev"), row.get("anchor"),
               span_rows, content if isinstance(content, str) else None)
        if nested:
            yield from blocks(content, loc + "/content", page, loc)


def verify(root, case):
    pin, page_count, top_count, math_count, asset_count = CASES[case]
    family = "pprof_r45_e3_basic_multipage_v1" if case.startswith("D") else "pprof_r45_e3_basic_v1"
    folder = root / family / case
    receipt = (folder / "worker_result.json").read_bytes()
    require(sha(receipt) == pin, f"{case}: receipt identity")
    worker = json.loads(receipt)
    require(worker["case"] == case, f"{case}: receipt case")
    for row in worker["artifacts"]:
        data = (folder / row["path"]).read_bytes()
        require((len(data), sha(data)) == (row["bytes"], row["sha256"]), f"{case}: artifact identity")
    summary = json.loads((folder / "case_summary.json").read_bytes())
    aggregate = json.loads(next(folder.parent.glob("r45*summary.json")).read_bytes())
    require(summary == next(x for x in aggregate["cases"] if x["case"] == case), f"{case}: aggregate")
    require(summary["result"] == worker and summary["status"] == "COMPLETE", f"{case}: worker binding")
    require(summary["log_sha256"] == sha((folder / "worker.log").read_bytes()), f"{case}: log identity")
    source = (root / "pdfs" / (worker["input_sha256"] + ".pdf")).read_bytes()
    require(sha(source) == worker["input_sha256"], f"{case}: PDF identity")
    native = (folder / "native_middle.json").read_bytes()
    official = (folder / "official/middle_json.json").read_bytes()
    assets = {p.relative_to(folder / "official").as_posix(): p.read_bytes()
              for p in (folder / "official/images").glob("*") if p.is_file()}
    try:
        out = adapt_mineru_middle(profile=PROFILE, digital_layer_declared_reliable=True,
                                  source_pdf=source, receipt_json=receipt, expected_receipt_sha256=pin,
                                  native_json=native, official_json=official, assets=assets)
    except EvidenceError as exc:
        if case == "S" and "unsupported effective profile" in str(exc):
            return {"case": case, "status": "EXPECTED_PROFILE_REJECTION", "artifacts": len(worker["artifacts"])}
        raise
    require(case != "S", "OCR unexpectedly admitted")
    doc, exported = json.loads(native), json.loads(official)
    expected = [b for i, p in enumerate(doc["pages"]) for b in blocks(p["blocks"], f"/pages/{i}/blocks", i + 1)]
    actual = [(b.locator, b.parent, b.page_number, b.native_index, b.native_kind, b.role, b.bbox,
               b.reported_level, b.reported_continuation, b.reported_anchor,
               tuple((s.locator, s.kind, s.text, s.styles, s.link_target, s.bbox) for s in b.spans), b.literal)
              for b in out.blocks]
    require(actual == expected, f"{case}: projection differs from native")
    expected_refs = {}
    for b in out.blocks:
        value = exported
        for segment in b.locator.split("/")[1:]:
            value = value[int(segment)] if isinstance(value, list) else value[segment]
        if "image_path" in value:
            expected_refs[b.locator] = value["image_path"]
    require(expected_refs == {b.locator: b.asset_path for b in out.blocks if b.asset_path is not None},
            f"{case}: materialized refs")
    require({a.path: a.evidence.data for a in out.assets} == assets, f"{case}: assets")
    require((out.source.data, out.receipt.data, out.native.data, out.materialized.data) ==
            (source, receipt, native, official), f"{case}: evidence bytes")
    counts = (len(out.pages), sum(b.parent is None for b in out.blocks),
              sum(s.kind == "math" for b in out.blocks for s in b.spans), len(out.assets))
    require(counts == (page_count, top_count, math_count, asset_count), f"{case}: counts")
    return {"case": case, "status": "PASS", "pages": counts[0], "top_blocks": counts[1],
            "all_blocks": len(out.blocks), "roles_checked": len(out.blocks), "math_spans": counts[2], "assets": counts[3],
            "all_spans": sum(len(b.spans) for b in out.blocks),
            "continuations": sum(b.reported_continuation is True for b in out.blocks),
            "anchors": sum(b.reported_anchor is not None for b in out.blocks),
            "linked_spans": sum(s.link_target is not None for b in out.blocks for s in b.spans),
            "artifacts": len(worker["artifacts"]),
            "evidence_bytes": sum(map(len, (source, receipt, native, official, *assets.values())))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    for name in CASES:
        print(json.dumps(verify(args.root, name), sort_keys=True))
