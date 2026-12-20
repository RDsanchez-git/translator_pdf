"""Development witnesses only; never run MinerU or alter historical oracles."""
import hashlib
import json

import fitz
import pytest

from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle, _rgb_has_variation

pytestmark = pytest.mark.unit


def _encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _fixture(*, page_count=1, rotation=0):
    with fitz.open() as doc:
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 72), "Scientific development witness")
        page.set_rotation(rotation)
        for _ in range(1, page_count):
            doc.new_page(width=612, height=792)
        pdf = doc.tobytes()
    bbox = [0.1, 0.1, 0.8, 0.2]
    middle = {
        "schema": "docvortex.middle", "schema_version": "2.0", "is_full_document": True,
        "metadata": {"file_suffix": "pdf", "producer": {"name": "mineru", "version": "4.2.0"},
                     "document": {"page_count": page_count, "page_count_kind": "physical"}},
        "extensions": {"mineru": {"tier": "basic", "parse_mode": "txt"},
                       "docvortex_layout": {"version": 1, "pages": [
                           {"page_idx": 0, "width_pt": 612, "height_pt": 792}]}},
        "pages": [{"page_idx": 0, "blocks": [
            {"type": "text", "index": 0, "bbox": bbox, "continues_prev": True,
             "content": [{"type": "text", "content": "x", "styles": ["subscript"]},
                         {"type": "equation_inline", "content": r"\mu_p="},
                         {"type": "equation_inline", "content": r"(\sqrt{n-1}+\sqrt p)^2"}]},
            {"type": "image", "index": 2, "bbox": bbox, "content": [
                {"type": "image_caption", "index": 1, "bbox": [0.1, 0.2, 0.8, 0.3],
                 "content": [{"type": "text", "content": "Caption"}]},
                {"type": "image_body", "index": 2, "bbox": bbox, "content": ""}]}]}],
    }
    for i in range(1, page_count):
        middle["pages"].append({"page_idx": i, "blocks": []})
        middle["extensions"]["docvortex_layout"]["pages"].append(
            {"page_idx": i, "width_pt": 612, "height_pt": 792})
    return pdf, middle


def _kwargs(pdf, middle, *, mutate_official=None, mutate_receipt=None, asset=b"synthetic asset bytes"):
    official = json.loads(_encode(middle))
    official["pages"][0]["blocks"][1]["content"][1]["image_path"] = "images/figure.jpg"
    if mutate_official:
        mutate_official(official)
    assets = {"images/figure.jpg": asset}
    native_json, official_json = _encode(middle), _encode(official)
    files = {"native_middle.json": native_json, "official/middle_json.json": official_json,
             "official/images/figure.jpg": assets["images/figure.jpg"]}
    receipt = {"complete": True, "input_sha256": _sha(pdf), "pages": middle["metadata"]["document"]["page_count"],
               "native_schema": "docvortex.middle", "native_schema_version": "2.0",
               "installed_versions": {"mineru": "4.2.0", "docvortex": "0.6.21"},
               "effective": {"tier": "basic", "effort": "medium", "parse_mode": "txt",
                             "image_analysis": True, "model_source": "local",
                             "small_backend": "onnx", "onnx_device": "cpu",
                             "llm_aided_title_leveling": False, "llm_aided_table_merge": False},
               "artifacts": [{"path": p, "sha256": _sha(b), "bytes": len(b)}
                             for p, b in files.items()]}
    if mutate_receipt:
        mutate_receipt(receipt)
    receipt_json = _encode(receipt)
    return dict(profile=PROFILE, digital_layer_declared_reliable=True, source_pdf=pdf,
                receipt_json=receipt_json, expected_receipt_sha256=_sha(receipt_json),
                native_json=native_json, official_json=official_json, assets=assets)


def test_observations_preserve_spans_relationships_and_evidence():
    pdf, middle = _fixture()
    args = _kwargs(pdf, middle)
    out = adapt_mineru_middle(**args)
    assert out.source.data == pdf and out.native.data == args["native_json"]
    assert out.materialized.data == args["official_json"]
    assert len(out.pages) == 1 and len(out.blocks) == 4
    paragraph, group, caption, body = out.blocks
    assert paragraph.reported_continuation is True
    assert paragraph.reported_level is None
    assert [s.kind for s in paragraph.spans] == ["text", "math", "math"]
    assert paragraph.spans[0].styles == ("subscript",)
    assert paragraph.spans[1].text == r"\mu_p="
    assert paragraph.spans[2].text == r"(\sqrt{n-1}+\sqrt p)^2"
    assert all(s.bbox is None for s in paragraph.spans)
    assert caption.role == "caption" and caption.parent == body.parent == group.locator
    assert group.native_index == body.native_index
    assert body.asset_path == "images/figure.jpg"
    assert out.assets[0].evidence.data == args["assets"]["images/figure.jpg"]


@pytest.mark.parametrize("key,value,reason", [
    ("profile", "auto", "explicit eligible digital profile required"),
    ("digital_layer_declared_reliable", False, "explicit eligible digital profile required"),
    ("expected_receipt_sha256", "wrong", "receipt digest mismatch"),
    ("source_pdf", b"wrong", "source/receipt binding mismatch"),
    ("native_json", b"wrong", "artifact identity mismatch native_middle.json"),
    ("official_json", b"wrong", "artifact identity mismatch official/middle_json.json"),
    ("assets", {}, "asset set differs from materialization"),
    ("assets", {"images/figure.jpg": b"corrupt"},
     "artifact identity mismatch official/images/figure.jpg"),
])
def test_reject_unadmitted_or_unbound_evidence(key, value, reason):
    args = _kwargs(*_fixture())
    args[key] = value
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**args)
    assert str(error.value) == "[R5-EXTRACT-001] " + reason


@pytest.mark.parametrize("page_count,mutation,reason", [
    (1, lambda d: d["pages"][0].update(page_idx=1), "page order mismatch"),
    (2, lambda d: d["pages"][1].update(page_idx=0), "page order mismatch"),
    (1, lambda d: d.update(is_full_document=False), "unsupported native document"),
    (1, lambda d: d.update(schema_version="other"), "unsupported native document"),
    (1, lambda d: d["extensions"]["mineru"].update(parse_mode="ocr"), "native profile mismatch"),
    (1, lambda d: d["pages"][0]["blocks"][0].update(type="unsupported"),
     "unsupported block type unsupported at /pages/0/blocks/0"),
    (1, lambda d: d["pages"][0]["blocks"][0].update(bbox=[0.9, 0, 0.1, 1]),
     "invalid bbox /pages/0/blocks/0"),
    (1, lambda d: d["pages"][0]["blocks"][0].update(unknown_field=True),
     "unsupported block field /pages/0/blocks/0"),
    (1, lambda d: d["pages"][0]["blocks"][0]["content"][1].update(bbox=[0, 0, 1, 1]),
     "unsupported span field /pages/0/blocks/0/content/1"),
    (1, lambda d: d["extensions"]["docvortex_layout"]["pages"][0].update(width_pt=999),
     "native/physical dimensions mismatch"),
])
def test_reject_invalid_native_contract(page_count, mutation, reason):
    pdf, middle = _fixture(page_count=page_count)
    mutation(middle)
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(pdf, middle))
    assert str(error.value) == "[R5-EXTRACT-001] " + reason


@pytest.mark.parametrize("mutation,reason", [
    (lambda d: d["pages"][0]["blocks"][0]["content"][1].update(content="changed"),
     "materialization changed native value /pages/0/blocks/0/content/1/content"),
    (lambda d: d["pages"][0]["blocks"][1]["content"][1].update(image_path="images/../escape"),
     "unsafe asset path /pages/0/blocks/1/content/1"),
    (lambda d: d["pages"][0]["blocks"][0].update(image_path="images/figure.jpg"),
     "unexpected materialization fields /pages/0/blocks/0"),
])
def test_reject_unfaithful_materialization(mutation, reason):
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(*_fixture(), mutate_official=mutation))
    assert str(error.value) == "[R5-EXTRACT-001] " + reason


@pytest.mark.parametrize("mutation,reason", [
    (lambda r: r["effective"].update(parse_mode="ocr"), "unsupported effective profile"),
    (lambda r: r["effective"].update(image_analysis=1), "unsupported effective profile"),
    (lambda r: r["installed_versions"].update(docvortex="0.7.0"), "unsupported reported version"),
    (lambda r: r.update(complete=False), "source/receipt binding mismatch"),
])
def test_reject_unadmitted_reported_configuration(mutation, reason):
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(*_fixture(), mutate_receipt=mutation))
    assert str(error.value) == "[R5-EXTRACT-001] " + reason


def test_reported_anchor_and_link_are_preserved_without_resolution():
    pdf, middle = _fixture()
    block = middle["pages"][0]["blocks"][0]
    block["anchor"] = "sec-methods"
    block["content"].append({"type": "hyperlink", "url": "#sec-methods",
                             "content": [{"type": "text", "content": "Methods"}]})
    out = adapt_mineru_middle(**_kwargs(pdf, middle))
    assert out.blocks[0].reported_anchor == "sec-methods"
    assert out.blocks[0].spans[-1].link_target == "#sec-methods"
    assert out.blocks[0].spans[-1].text == "Methods"
    assert out.blocks[1].reported_anchor is None


def test_reject_nonstring_anchor():
    pdf, middle = _fixture()
    middle["pages"][0]["blocks"][0]["anchor"] = 1
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(pdf, middle))
    assert str(error.value) == "[R5-EXTRACT-001] expected string at /pages/0/blocks/0"



def test_reject_unreadable_pdf_with_bound_identity():
    _, middle = _fixture()
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(b"not a PDF", middle))
    assert str(error.value) == "[R5-EXTRACT-001] cannot inspect source PDF"


def test_reject_rotated_physical_page():
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(*_fixture(rotation=90)))
    assert str(error.value) == "[R5-EXTRACT-001] rotated pages outside first increment"


def test_reject_omitted_native_page_despite_matching_physical_count():
    pdf, middle = _fixture(page_count=2)
    middle["pages"].pop()
    with pytest.raises(EvidenceError) as error:
        adapt_mineru_middle(**_kwargs(pdf, middle))
    assert str(error.value) == "[R5-EXTRACT-001] incomplete page coverage"


def _supervised_capture(tmp_path):
    pdf, middle = _fixture()
    args = _kwargs(pdf, middle)
    case_dir = tmp_path / "D14"
    capture = case_dir / "capture"
    files = {
        "source.pdf": pdf,
        "native_middle.json": args["native_json"],
        "official/middle_json.json": args["official_json"],
        "official/markdown.md": b"Synthetic development witness",
        "official/structured_content.json": b"[]",
        "official/images/figure.jpg": args["assets"]["images/figure.jpg"],
    }
    for path, data in files.items():
        target = capture / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    receipt = json.loads(args["receipt_json"])
    pins = {"capture.py": _sha(b"synthetic capture code")}
    helper = _sha(b"synthetic supervisor code")
    receipt.update(package_pins=pins, helper_sha256=helper,
                   artifacts=[{"path": p, "sha256": _sha(b), "bytes": len(b)}
                              for p, b in files.items()])
    receipt_bytes = _encode(receipt)
    (capture / "worker_result.json").write_bytes(receipt_bytes)
    log = b"Synthetic supervised capture complete"
    (case_dir / "worker.log").write_bytes(log)
    case = {
        "case": "synthetic", "status": "COMPLETE", "returncode": 0,
        "active_processes_at_return": 0, "normal_zero_active_verified": True,
        "cleanup_errors": [], "log_sha256": _sha(log),
        "input_sha256": _sha(pdf), "result": receipt,
    }
    (case_dir / "case_summary.json").write_bytes(_encode(case))
    aggregate = tmp_path / "aggregate.json"
    aggregate_bytes = _encode({
        "status": "CASES_COMPLETE_PENDING_REVIEW", "errors": [],
        "cases": [case], "package_pins": pins, "helper_sha256": helper,
    })
    aggregate.write_bytes(aggregate_bytes)
    return case_dir, pdf, _sha(receipt_bytes), aggregate, _sha(aggregate_bytes)


def test_review_complete_supervised_capture(tmp_path):
    # The filesystem, receipt and projection are real; the provider payload is synthetic.
    from tools.evaluation.review_r5_native_capture import review

    args = _supervised_capture(tmp_path.resolve())
    out = review(*args)
    case_dir, source, receipt_pin, _, aggregate_pin = args
    assert out["status"] == "OBSERVATIONS_ONLY"
    assert out["scientific_admission"] == "NOT_EVALUATED"
    assert out["historical"] is False
    assert out["source_sha256"] == _sha(source)
    assert out["receipt_sha256"] == receipt_pin
    assert out["aggregate_sha256"] == aggregate_pin
    assert out["native_sha256"] == _sha(
        (case_dir / "capture/native_middle.json").read_bytes())
    assert out["pages"] == [{"number": 1, "width_pt": 612.0, "height_pt": 792.0}]
    paragraph, group, caption, body = out["blocks"]
    assert [b["role"] for b in out["blocks"]] == [
        "text", "figure", "caption", "visual_body"]
    assert paragraph["reported_continuation"] is True
    assert [s["text"] for s in paragraph["spans"]] == [
        "x", r"\mu_p=", r"(\sqrt{n-1}+\sqrt p)^2"]
    assert caption["parent"] == body["parent"] == group["locator"]
    assert body["literal"] == ""
    assert body["asset_path"] == "images/figure.jpg"
    assert out["assets"] == [{"path": "images/figure.jpg",
                             "sha256": _sha(b"synthetic asset bytes")}]


def test_review_rejects_tampered_snapshot(tmp_path):
    from tools.evaluation.review_r5_native_capture import review

    args = _supervised_capture(tmp_path.resolve())
    case_dir, source, _, aggregate, _ = args
    snapshot = case_dir / "capture/source.pdf"
    receipt = case_dir / "capture/worker_result.json"
    original_receipt = receipt.read_bytes()
    original_aggregate = aggregate.read_bytes()
    tampered = bytes([source[0] ^ 1]) + source[1:]
    snapshot.write_bytes(tampered)
    with pytest.raises(EvidenceError) as error:
        review(*args)
    assert str(error.value) == "artifact identity mismatch"
    assert snapshot.read_bytes() == tampered
    assert receipt.read_bytes() == original_receipt
    assert aggregate.read_bytes() == original_aggregate


def test_code_uses_source_pixels_only_for_one_matching_body():
    pdf, middle = _fixture()
    blocks = middle["pages"][0]["blocks"]
    box = [0.1, 0.06, 0.6, 0.1]
    literal = "wrong transcript α"
    body = dict(type="code_body", index=3, bbox=box, content=literal)
    listing = dict(type="code", index=3, bbox=box, content=[body], sub_type="code", guess_lang="txt")
    blocks.append(listing)
    evidence = adapt_mineru_middle(**_kwargs(pdf, middle))
    block = evidence.blocks[-1]
    asset = evidence.assets[-1]
    assert (block.role, block.literal, block.spans, block.asset_path) == ("code", None, (), asset.path)
    assert asset.path.endswith(".png") and asset.evidence.sha256 == _sha(asset.evidence.data)
    pixmap = fitz.Pixmap(asset.evidence.data)
    assert pixmap.width == 1225 and pixmap.height in (127, 128)
    assert min(pixmap.samples) < 100
    body["content"] = r"\input{file}"
    assert adapt_mineru_middle(**_kwargs(pdf, middle)).assets[-1] == asset
    for bad in (None, [0.1, 0.4, 0.9, 0.6]):
        listing["bbox"] = body["bbox"] = bad
        with pytest.raises(EvidenceError, match="unsupported code|invalid top-level order"):
            adapt_mineru_middle(**_kwargs(pdf, middle))
    listing["bbox"] = body["bbox"] = box
    for children in ([body, body], [dict(body, index=4)], [dict(body, type="text")]):
        listing["content"] = children
        with pytest.raises(EvidenceError, match="unsupported code"):
            adapt_mineru_middle(**_kwargs(pdf, middle))


def test_rgb_visibility_ignores_nonvisual_row_padding():
    # Three RGB pixels require 9 bytes of content, but a synthetic stride uses 12.
    blank_row = b"\xff" * 9 + b"\x00" * 3
    blank = blank_row * 2
    assert blank.count(blank[:1]) != len(blank)  # Old check falsely admitted padding.
    assert not _rgb_has_variation(3, 2, 12, blank)
    assert not _rgb_has_variation(3, 2, 9, bytes((20, 80, 180)) * 6)
    visible_row = b"\xff" * 6 + b"\x00" * 3 + b"\x00" * 3
    assert _rgb_has_variation(3, 2, 12, blank_row + visible_row)
    with pytest.raises(EvidenceError, match="invalid RGB bitmap layout"):
        _rgb_has_variation(3, 2, 8, blank)


def test_blank_source_region_is_rejected_even_with_mismatched_native_transcript():
    pdf, middle = _fixture()
    box = [0.1, 0.4, 0.6, 0.5]  # No visible content in the source PDF.
    body = dict(type="code_body", index=3, bbox=box, content="print('imaginary')")
    middle["pages"][0]["blocks"].append(
        dict(type="code", index=3, bbox=box, content=[body], sub_type="code", guess_lang="py"))
    with pytest.raises(EvidenceError, match="unsupported code crop"):
        adapt_mineru_middle(**_kwargs(pdf, middle))


def test_code_crop_keeps_source_content_and_excludes_adjacent_region():
    with fitz.open() as original:
        page = original.new_page(width=612, height=792)
        page.insert_text((88, 98), "if True:", fontname="cour", fontsize=12)
        page.insert_text((88, 113), "    print('code')", fontname="cour", fontsize=12)
        page.insert_text((350, 98), "ADJACENT", fontname="cour", fontsize=12,
                         color=(0, 0, 1))
        page.draw_rect(fitz.Rect(90, 119, 105, 128),
                       color=(1, 0, 0), fill=(1, 0, 0))
        page.draw_rect(fitz.Rect(350, 119, 365, 128),
                       color=(0, 0, 1), fill=(0, 0, 1))
        source_pdf = original.tobytes()
    _, middle = _fixture()
    box = [0.1, 0.08, 0.5, 0.17]  # Code and red sentinel, not blue neighbor.
    body = dict(type="code_body", index=3, bbox=box, content="unreliable transcript")
    middle["pages"][0]["blocks"].append(
        dict(type="code", index=3, bbox=box, content=[body], sub_type="code", guess_lang="py"))
    out = adapt_mineru_middle(**_kwargs(source_pdf, middle))
    assert out.blocks[-1].asset_path == out.assets[-1].path
    image = fitz.Pixmap(out.assets[-1].evidence.data)
    assert image.n == 3
    rgb = image.samples
    samples = (rgb[i:i + 3] for i in range(0, len(rgb), 3))
    has_code_ink = has_red_sentinel = has_blue_neighbor = False
    for r, g, b in samples:
        has_code_ink |= max(r, g, b) < 80
        has_red_sentinel |= r > 170 and g < 80 and b < 80
        has_blue_neighbor |= b > 170 and r < 80 and g < 80
    assert has_code_ink and has_red_sentinel and not has_blue_neighbor
