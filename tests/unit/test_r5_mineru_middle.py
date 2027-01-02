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


def _kwargs(pdf, middle, *, mutate_official=None, mutate_receipt=None, asset=b"synthetic asset bytes",
            image_at=(0, 1, 1)):
    official = json.loads(_encode(middle))
    page, group, body = image_at
    official["pages"][page]["blocks"][group]["content"][body]["image_path"] = "images/figure.jpg"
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


def _listing(subtype, annotated=False):
    box = [0.1, 0.06, 0.6, 0.1]
    transcript = r"\input{forbidden}"
    body = dict(type=subtype + "_body", index=3, bbox=box, content=transcript)
    group = dict(type="code", index=3, bbox=box, sub_type=subtype, content=[body])
    if subtype == "algorithm":
        body["content"] = [{"type": kind, "content": transcript}
                           for kind in ("text", "equation_inline", "code_inline")]
    else:
        group["guess_lang"] = "python"
    if annotated:
        group["content"] = [
            dict(type="code_caption", content=[dict(type="text", content="Caption")]),
            body, dict(type="code_footnote", content=[dict(type="text", content="Note")])]
    return group


@pytest.mark.parametrize("subtype", ["algorithm", "code"])
@pytest.mark.parametrize("annotated", [False, True])
def test_listing_pixels_survive_snapshot_and_render_once(subtype, annotated):
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from core.chunking.protected_unit import RestoredSpan, RestoredUnit
    from core.compiler.rendering.document_latex import render_document

    pdf, middle = _fixture()
    blocks = middle["pages"][0]["blocks"]
    blocks[0].pop("continues_prev")
    blocks[0]["content"] = [dict(type="text", content="Prose")]
    blocks.append(_listing(subtype, annotated))
    evidence = adapt_mineru_middle(**_kwargs(pdf, middle, asset=b"\xff\xd8\xfftest\xff\xd9"))
    png = evidence.assets[-1].evidence
    assert min(fitz.Pixmap(png.data).samples) < 100
    doc = prepare_observed_document(evidence)
    assert decode_document(*encode_document(doc)) == doc
    units = doc.require_complete_units()
    assert len(units) == (4 if annotated else 2)
    assert all("forbidden" not in str(u) for u in units)
    pins = tuple(_sha(str(i).encode()) for i in range(len(units)))
    restored = tuple(RestoredUnit(u.digest, pin, (RestoredSpan("text", word),))
                     for u, pin, word in zip(units, pins, ("Prosa", "Figura", "Leyenda", "Nota")))
    tex = render_document(doc, restored, pins)
    path = "assets/" + png.sha256 + ".png"
    assert tex.count(path) == 1 and "forbidden" not in tex
    if annotated:
        assert tex.index("Leyenda") < tex.index(path) < tex.index("Nota")
    else:
        assert evidence.blocks[-1].spans == () and evidence.blocks[-1].literal is None


@pytest.mark.parametrize("mutate", [
    lambda g, b: g.update(sub_type="unknown"),
    lambda g, b: g.update(guess_lang="python"),
    lambda g, b: g.update(content=[]),
    lambda g, b: g.update(content=[b, b]),
    lambda g, b: g.update(content=[b, dict(type="image_caption", content=[])]),
    lambda g, b: b.update(type="code_body", content="string"),
    lambda g, b: b.update(index=4),
    lambda g, b: b.update(bbox=[0, 0, .8, .8]),
    lambda g, b: b.update(content=[]),
    lambda g, b: b.update(content="string"),
    lambda g, b: b.update(content=[dict(type="text", content=" ")]),
    lambda g, b: b.update(content=[dict(type="unknown", content="text")]),
    lambda g, b: b.update(image_path="images/figure.jpg"),
])
def test_reject_inconsistent_algorithm(mutate):
    pdf, middle = _fixture()
    group = _listing("algorithm")
    mutate(group, group["content"][0])
    middle["pages"][0]["blocks"].append(group)
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(pdf, middle))


@pytest.mark.parametrize("kind", ["image", "chart", "table"])
def test_visual_metadata_keeps_materialized_body(kind):
    pdf, middle = _fixture()
    group = middle["pages"][0]["blocks"][1]
    group["type"] = kind
    for child in group["content"]:
        child["type"] = child["type"].replace("image", kind)
    group.update({"cell_merge": [0, 1], "continues_prev": False} if kind == "table"
                 else {"sub_type": "scientific"})
    evidence = adapt_mineru_middle(**_kwargs(pdf, middle))
    assert evidence.blocks[-1].asset_path == "images/figure.jpg"
    assert len(evidence.assets) == 1
    group.update({"cell_merge": [True]} if kind == "table" else {"sub_type": {}})
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(pdf, middle))


@pytest.mark.parametrize("kind,leaf", [("list", "text"), ("list", "ref_text"), ("index", "text")])
def test_nested_prose_keeps_native_order_and_pointers(kind, leaf):
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import validate_render_inputs

    pdf, middle = _fixture()
    blocks = middle["pages"][0]["blocks"]
    blocks[0].pop("continues_prev")
    blocks[0]["content"] = [dict(type="text", content="Prose")]
    item = dict(type=leaf, content=[dict(type="text", content="Entry")])
    group = dict(type=kind, index=4, bbox=[.1, .4, .8, .6],
                 content=[dict(type=kind, content=[item]), item])
    if kind == "list":
        group["sub_type"] = leaf
    blocks.append(group)
    evidence = adapt_mineru_middle(**_kwargs(pdf, middle, asset=b"\xff\xd8\xfftest\xff\xd9"))
    doc = prepare_observed_document(evidence)
    assert [b.decision.locator for b in doc.blocks[-2:]] == [
        "/pages/0/blocks/2/content/0/content/0", "/pages/0/blocks/2/content/1"]
    expected = "preserve" if leaf == "ref_text" else "translate"
    assert all(b.decision.action == expected for b in doc.blocks[-2:])
    validate_render_inputs(doc, 450)
    group["content"] = [_listing("algorithm")]
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(pdf, middle))


def test_reference_list_inherits_native_subtype_without_leaking_to_other_lists():
    from core.chunking.document_preparation import prepare_observed_document

    pdf, middle = _fixture()
    blocks = middle["pages"][0]["blocks"]
    blocks[0].pop("continues_prev")
    blocks[0]["content"] = [dict(type="text", content="See [45].")]
    box = blocks[0]["bbox"]
    item = dict(type="text", content=[dict(type="text", content="Original title")])
    nested = dict(type="list", content=[item])
    blocks.extend([
        dict(type="paragraph_title", level=2, index=3, bbox=box,
             content=[dict(type="text", content="References")]),
        dict(type="ref_text", index=4, bbox=box, content=item["content"]),
        dict(type="list", sub_type="ref_text", continues_prev=True, index=5, bbox=box,
             content=[item, dict(item, type="ref_text"), nested, dict(nested, sub_type="text")]),
        dict(type="list", sub_type="text", index=6, bbox=box, content=[item])])
    evidence = adapt_mineru_middle(**_kwargs(pdf, middle))
    doc = prepare_observed_document(evidence)
    assert [b.decision.action for b in doc.blocks[-7:]] == [
        "translate", "preserve", "preserve", "preserve", "preserve", "translate", "translate"]
    assert [u.block_locator for u in doc.require_complete_units()] == [
        "/pages/0/blocks/0", "/pages/0/blocks/1/content/0", "/pages/0/blocks/2",
        "/pages/0/blocks/4/content/3/content/0", "/pages/0/blocks/5/content/0"]


def _boundary_case(nested, head="The new procedure requires", tail="both measurements to be accurate."):
    with fitz.open() as pdf:
        for y, text in [(680, head), (90, tail)]:
            pdf.new_page(width=612, height=792).insert_text((72, y), text)
        source = pdf.tobytes()
    _, middle = _fixture(page_count=2)

    def prose(kind, index, y, text):
        return dict(type=kind, index=index, bbox=[.1, y, .9, y + .06],
                    content=[dict(type="text", content=text)])

    middle["pages"][0]["blocks"] = [prose("text", 0, .82, head), prose("page_number", 1, .92, "8")]
    kind = "table" if nested else "chart"
    box = [.1, .25, .9, .48]
    body = dict(type=kind + "_body", index=1, bbox=box, content="")
    label = prose(kind + "_caption", 2, .5, "Table 2: Example." if nested else "Figure 2: Example.")
    group = dict(type=kind, index=1, bbox=box, content=[body, label])
    if nested:
        group["content"].insert(0, prose("table_caption", 0, .08, tail))
        blocks = [group]
    else:
        blocks = [group, dict(prose("text", 3, .08, tail), continues_prev=True)]
    middle["pages"][1]["blocks"] = blocks
    return source, middle, dict(image_at=(1, 0, int(nested)), asset=b"\xff\xd8\xfftest\xff\xd9")


@pytest.mark.parametrize("nested", [False, True])
def test_pdf_boundary_survives_snapshot_and_renders_once(nested):
    from dataclasses import replace
    from apps.lab.r5_t2_snapshot import decode_document, encode_document
    from core.chunking.document_preparation import prepare_observed_document
    from core.compiler.rendering.document_latex import render_document
    from infra.adapters.index_translate_unit import prepare_objective, restore_objective

    source, middle, options = _boundary_case(nested)
    evidence = adapt_mineru_middle(**_kwargs(source, middle, **options))
    assert len(evidence.pdf_boundaries) == 1
    doc = prepare_observed_document(evidence)
    assert decode_document(*encode_document(doc)) == doc
    assert any("recuperada" in w for w in doc.scientific_problems) == nested
    first, caption = doc.require_complete_units()
    assert first.members == (evidence.blocks[0].locator, evidence.blocks[3 if nested else -1].locator)
    a, b = map(prepare_objective, (first, caption))
    assert "requires both measurements" in a.user_message
    label = "Tabla" if nested else "Figura"
    restored = (restore_objective(a, "El procedimiento requiere ambas mediciones.", a.digest),
                restore_objective(b, label + " {v0}: Ejemplo.", b.digest))
    tex = render_document(doc, restored, (a.digest, b.digest))
    assert tex.count("ambas mediciones") == tex.count("Ejemplo.") == tex.count("includegraphics") == 1
    assert tex.index("ambas mediciones") < tex.index("includegraphics") < tex.index("Ejemplo.")
    with pytest.raises(ValueError, match="invalid PDF boundary"):
        prepare_observed_document(replace(evidence, pdf_boundaries=("0" * 64,)))


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize("side", ["left", "right"])
def test_pdf_boundary_requires_both_physical_fragments(nested, side):
    from core.chunking.document_preparation import prepare_observed_document

    source, middle, options = _boundary_case(nested)
    left, right = (p["blocks"] for p in middle["pages"])
    block = left[0] if side == "left" else (right[0]["content"][0] if nested else right[-1])
    block["content"][0]["content"] = "a different sentence requires" if side == "left" else "unrelated prose from another page."
    evidence = adapt_mineru_middle(**_kwargs(source, middle, **options))
    assert not evidence.pdf_boundaries
    with pytest.raises(ValueError, match="unresolved"):
        prepare_observed_document(evidence).require_complete_units()


@pytest.mark.parametrize("head,tail", [
    ("The procedure is finished.", "another sentence follows."),
    ("The procedure is incom-", "plete without further testing."),
    ("The procedure requires", "Independent observations follow."),
    ("The procedure requires", "table 5: Independent values."),
])
def test_no_reclassification_of_caption_by_position_alone(head, tail):
    from core.chunking.document_preparation import prepare_observed_document

    source, middle, options = _boundary_case(True, head, tail)
    evidence = adapt_mineru_middle(**_kwargs(source, middle, **options))
    assert not evidence.pdf_boundaries
    assert prepare_observed_document(evidence).blocks[3].decision.action == "translate"


@pytest.mark.parametrize("problem", ["column", "overlap", "heading", "missing", "interposed"])
def test_no_join_across_barriers(problem):
    from core.chunking.document_preparation import prepare_observed_document

    source, middle, options = _boundary_case(False)
    left, right = (p["blocks"] for p in middle["pages"])
    if problem == "column":
        left[0]["bbox"][2] = right[1]["bbox"][2] = .45
    elif problem == "overlap":
        right[1]["bbox"][3] = .31
    elif problem == "missing":
        right[1].pop("bbox")
        with pytest.raises(EvidenceError, match="region"):
            adapt_mineru_middle(**_kwargs(source, middle, **options))
        return
    else:
        right.insert(1, dict(type="paragraph_title" if problem == "heading" else "text",
                             index=2, bbox=[.1, .16, .9, .20], content=[dict(type="text", content="Barrier")]))
        if problem == "heading":
            right[1]["level"] = 2
    evidence = adapt_mineru_middle(**_kwargs(source, middle, **options))
    assert not evidence.pdf_boundaries
    assert prepare_observed_document(evidence).blocks[-1].decision.action == "unresolved"



@pytest.mark.parametrize("page,y", [(0, 715), (1, 50)])
def test_pdf_only_intervening_text_prevents_join(page, y):
    from core.chunking.document_preparation import prepare_observed_document

    source, middle, options = _boundary_case(True)
    with fitz.open(stream=source, filetype="pdf") as pdf:
        pdf[page].insert_text((72, y), "Independent heading missing from the capture")
        source = pdf.tobytes()
    evidence = adapt_mineru_middle(**_kwargs(source, middle, **options))
    assert not evidence.pdf_boundaries
    with pytest.raises(ValueError, match="unresolved"):
        prepare_observed_document(evidence).require_complete_units()


@pytest.mark.parametrize("token,accepted", [("17", True), ("xliv", True), ("", False),
                                              ("IIX", False), ("17 18", False), ("17a", False)])
def test_detached_number_in_shifted_crop(token, accepted):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import encode_document, decode_document

    _, middle = _fixture()
    blocks = middle["pages"][0]["blocks"]
    blocks[0] = dict(type="page_number", index=0, bbox=[.75, .04, .95, .09], content=[])
    with fitz.open() as pdf:
        page = pdf.new_page(width=800, height=1100)
        page.set_cropbox(fitz.Rect(92, 100, 704, 892))
        if token:
            page.insert_text((470, 55), token)
        evidence = adapt_mineru_middle(**_kwargs(pdf.tobytes(), middle))
    doc = prepare_observed_document(evidence)
    assert json.loads(evidence.native.data)["pages"][0]["blocks"][0]["content"] == []
    if accepted:
        recovered, = evidence.blocks[0].spans
        assert recovered.text == token and recovered.locator.endswith("/pdfium")
        assert doc.blocks[0].decision.action == "preserve"
        assert decode_document(*encode_document(doc)) == doc
    else:
        with pytest.raises(ValueError, match="unresolved"):
            doc.require_complete_units()


@pytest.mark.parametrize("width,other", [(.30, .50), (.40, .40), (.50, .30), (.24, .32)])
@pytest.mark.parametrize("fault", [None, "hidden", "overlap", "missing", "reverse", "unreported"])
def test_adaptive_columns_with_shifted_origin(width, other, fault):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import encode_document, decode_document

    _, middle = _fixture()
    group = middle["pages"][0]["blocks"][1]
    group.update(index=7, bbox=[.07 + width + .04, .90, .95, .98])
    group["content"][1]["index"] = 7
    for child in group["content"]:
        child["bbox"] = group["bbox"]
    x = .07 + width + .04
    head, tail = "The proposed technique requires", "further independent testing."
    with fitz.open() as pdf:
        page = pdf.new_page(width=800, height=1100)
        page.set_cropbox(fitz.Rect(92, 100, 704, 892))
        rows = []
        for i, (left, size, y, text) in enumerate([
            (.07, width, .31, "Prior text."), (.07, width, .64, head),
            (x, other, .31, tail), (x, other, .64, "Further text.")]):
            page.insert_text((left*612+4, y*792+16), text, fontsize=8)
            rows.append(dict(type="text", index=i, bbox=[left, y, left+size, y+.04],
                             content=[dict(type="text", content=text)]))
        rows[2]["continues_prev"] = fault != "unreported"
        if fault == "hidden":
            page.insert_text((.07*612+4, .76*792), "Omitted")
        if fault == "overlap":
            rows[2]["bbox"][0] -= .06
        if fault == "missing":
            rows[0]["bbox"][2] -= width/2
        if fault == "reverse":
            rows[2]["bbox"][1] = .65
            rows[2]["bbox"][3] = .69
        middle["pages"][0]["blocks"] = rows + [group]
        evidence = adapt_mineru_middle(**_kwargs(pdf.tobytes(), middle, image_at=(0, 4, 1)))
    doc = prepare_observed_document(evidence)
    assert len(evidence.pdf_boundaries) == int(fault is None)
    if fault is None:
        assert doc.require_complete_units()[1].members == tuple(b.locator for b in evidence.blocks[1:3])
        assert decode_document(*encode_document(doc)) == doc
    elif fault != "unreported":
        assert doc.blocks[2].decision.action == "unresolved"


@pytest.mark.parametrize("barrier", [None, "hidden", "skipped", "heading"])
def test_right_to_left_page_transition_with_different_margins(barrier):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import encode_document, decode_document

    _, middle, options = _boundary_case(False)
    first, second = (p["blocks"] for p in middle["pages"])
    head, folio = first
    group, tail = second
    head.update(index=2, bbox=[.52, .60, .85, .66])
    folio.update(index=3, bbox=[.72, .72, .81, .77])
    tail.update(index=2, bbox=[.19, .27, .59, .33])
    group.update(index=5, bbox=[.63, .55, .95, .66])
    group["content"][0].update(index=5, bbox=group["bbox"])
    group["content"][1].update(index=6, bbox=[.63, .68, .95, .74])

    def text(index, x, y, right, value, kind="text"):
        return dict(type=kind, index=index, bbox=[x, y, right, y+.04],
                    content=[dict(type="text", content=value)])

    first[:] = [text(0, .1, .3, .48, "Left"), text(1, .52, .30, .85, "Prior"), head, folio]
    second[:] = [text(0, .20, .18, .24, "9", "page_number"),
                 text(1, .32, .18, .59, "Header", "header"), tail,
                 text(3, .19, .38, .59, "Following"), text(4, .63, .27, .95, "Right"), group]
    if barrier == "skipped":
        first[0]["bbox"] = [.87, .30, .98, .34]
    if barrier == "heading":
        second[1].update(type="paragraph_title", level=2)
    with fitz.open() as pdf:
        for blocks in [first, second]:
            page = pdf.new_page(width=612, height=792)
            for row in blocks:
                if row is group:
                    continue
                x, y = row["bbox"][:2]
                page.insert_text((x*612+3, y*792+14), row["content"][0]["content"], fontsize=8)
        if barrier == "hidden":
            pdf[0].insert_text((340, 640), "Below the folio")
        options["image_at"] = (1, 5, 0)
        evidence = adapt_mineru_middle(**_kwargs(pdf.tobytes(), middle, **options))
    doc = prepare_observed_document(evidence)
    assert len(evidence.pdf_boundaries) == int(barrier is None)
    if barrier is None:
        assert doc.require_complete_units()[2].members == (evidence.blocks[2].locator, evidence.blocks[6].locator)
        assert decode_document(*encode_document(doc)) == doc
    else:
        assert doc.blocks[6].decision.action == "unresolved"


def test_stacked_math_requires_exclusive_ink(monkeypatch):
    from dataclasses import replace
    from core.extraction.coverage import PageGeometry, PhysicalCharacter, CharacterLocation
    from infra.adapters import mineru_middle as m

    def location(i, box, disposition="candidate"):
        return CharacterLocation(PhysicalCharacter(i, 65, box, False, disposition == "unmapped", 0),
                                 disposition)

    class Page:
        def get_size(self):
            return 500, 500

    geometry = PageGeometry("a"*64, 1, (
        location(0, (.1, .11, .12, .12)),
        location(1, (.125, .107, .14, .124), "unmapped"),
        location(2, (.145, .103, .155, .112)),
        location(3, (.144, .116, .165, .126)),
        location(4, (.17, .11, .18, .12)),
    ), ())
    part = [v.character for v in geometry.locations if v.disposition == "candidate"]
    run = m._bounded_run(geometry, part)
    assert len(run) == 5
    monkeypatch.setattr(m, "_crop", lambda *args: b"isolated")
    assert m._isolated_math(Page(), geometry, run, stacked=True)
    other = location(5, (.13, .108, .15, .12))
    assert not m._isolated_math(Page(), replace(geometry, locations=(*geometry.locations, other)),
                                run, stacked=True)
    for invalid in (location(1, (.125, .107, .14, .124), "ambiguous"),
                    location(1, (.125, .107, .24, .124), "unmapped")):
        assert not m._bounded_run(replace(geometry, locations=(geometry.locations[0], invalid,
                                                             *geometry.locations[2:])), part)


def test_structural_math_risk_does_not_rewrite_notation():
    from infra.adapters.mineru_middle import _complex_risk, _extra_delimiter
    for tex in (r"\int_a^b", r"\sum_{i=1}^n", r"\frac{x}{y}", r"\hat{v}", "r_i^j"):
        assert _complex_risk(tex)
    assert _extra_delimiter(r"\bar{[x}=y", "x=y")
    assert not _extra_delimiter("[x]", "x")
    assert not _extra_delimiter(r"\sqrt[3]{x}", "x")
    assert not _extra_delimiter("[0,1)", "[0,1)")


@pytest.mark.parametrize(("ending", "beginning", "fault", "action"), [
    ("a result,", "which holds generally.", "", "continue"),
    ("a result.", "Another claim follows.", "", "translate"),
    ("a result,", "which holds generally.", "hidden", "unresolved"),
    ("a result,", "which holds generally.", "different", "unresolved"),
    ("a result,", "which holds generally.", "overlap", "unresolved"),
    ("an incom-", "plete sentence follows.", "", "unresolved"),
])
def test_corroborated_column_cut(ending, beginning, fault, action):
    from apps.lab.r5_t2_snapshot import encode_document, decode_document
    from core.chunking.document_preparation import prepare_observed_document

    _, middle = _fixture()
    group = middle["pages"][0]["blocks"][1]
    group.update(index=7, bbox=[.56, .88, .94, .95])
    group["content"][1]["index"] = 7
    for child in group["content"]:
        child["bbox"] = group["bbox"]
    with fitz.open() as pdf:
        page = pdf.new_page(width=612, height=792)
        rows = []
        for i, (x, y, value) in enumerate([
            (.08, .2, "First paragraph."), (.08, .6, "We establish " + ending),
            (.54, .2, beginning), (.54, .6, "Following paragraph.")]):
            page.insert_text((612*x+3, 792*y+16), value, fontsize=8)
            rows.append(dict(type="text", index=i, bbox=[x, y, x+.38, y+.05],
                             content=[dict(type="text", content=value)]))
        rows[2]["continues_prev"] = True
        if fault == "hidden":
            page.insert_text((60, 590), "Invisible to extractor")
        if fault == "different":
            rows[2]["content"][0]["content"] = "different native paragraph."
        if fault == "overlap":
            rows[2]["bbox"][0] = .42
        middle["pages"][0]["blocks"] = rows + [group]
        evidence = adapt_mineru_middle(**_kwargs(pdf.tobytes(), middle, image_at=(0, 4, 1)))
    doc = prepare_observed_document(evidence)
    assert doc.blocks[2].decision.action == action
    if action != "unresolved":
        assert decode_document(*encode_document(doc)) == doc
        assert any("por separado" in w for w in doc.scientific_problems) == (action == "translate")


def test_region_excludes_foreign_ink_and_clipped_strokes():
    from dataclasses import replace
    import pypdfium2 as pdfium
    from core.extraction.coverage import PageGeometry, PhysicalCharacter, CharacterLocation
    from infra.adapters.mineru_middle import _formula_region

    char = PhysicalCharacter(0, 65, (.2, .2, .4, .3), False, False, 0)
    geometry = PageGeometry("a"*64, 1, (CharacterLocation(char, "candidate"),), ())
    for clipped in (False, True):
        with fitz.open() as pdf:
            page = pdf.new_page(width=100, height=100)
            page.draw_line((10 if clipped else 22, 25), (38, 25))
            with pdfium.PdfDocument(pdf.tobytes()) as source:
                physical = source[0]
                assert bool(_formula_region(physical, geometry, [char], None)) != clipped
                for disposition in ("candidate", "ambiguous"):
                    other = CharacterLocation(replace(char, index=1), disposition)
                    blocked = replace(geometry, locations=(*geometry.locations, other))
                    assert _formula_region(physical, blocked, [char], None) is None
                physical.close()


@pytest.mark.parametrize("fault", ["", "hidden", "heading", "prior", "start", "end", "unreported", "shift"])
def test_column_section_below_earlier_content(fault):
    from core.chunking.document_preparation import prepare_observed_document
    from apps.lab.r5_t2_snapshot import encode_document, decode_document

    _, middle = _fixture()
    group = middle["pages"][0]["blocks"][1]
    group.update(index=8, bbox=[.56, .88, .94, .95])
    group["content"][1]["index"] = 8
    for child in group["content"]:
        child["bbox"] = group["bbox"]
    with fitz.open() as pdf:
        page = pdf.new_page(width=612, height=792)
        rows = []
        for i, (x, y, value) in enumerate([
            (.08, .1, "Earlier left paragraph."), (.54, .1, "Earlier right paragraph."),
            (.08, .4, "Section title"), (.08, .5, "We establish a result,"),
            (.54, .4, "which holds generally."), (.54, .6, "Following paragraph.")]):
            page.insert_text((612*x+3, 792*y+16), value, fontsize=8)
            rows.append(dict(type="text", index=i, bbox=[x, y, x+.38, y+.05],
                             content=[dict(type="text", content=value)]))
        rows[2].update(type="paragraph_title", level=2)
        rows[4]["continues_prev"] = fault != "unreported"
        if fault == "hidden":
            page.insert_text((340, 210), "Additional line in gap")
        if fault == "shift":
            rows[2]["bbox"] = [.08, .31, .46, .36]
        for key, idx in (("prior", 1), ("heading", 2), ("end", 3), ("start", 4)):
            if fault == key:
                rows[idx]["content"][0]["content"] = "Mismatched extracted content"
        middle["pages"][0]["blocks"] = rows + [group]
        ev = adapt_mineru_middle(**_kwargs(pdf.tobytes(), middle, image_at=(0, 6, 1)))
    doc = prepare_observed_document(ev)
    assert bool(ev.pdf_boundaries) == (not fault)
    assert doc.blocks[4].decision.action == (
        "translate" if fault == "unreported" else "unresolved" if fault else "continue")
    if not fault:
        assert decode_document(*encode_document(doc)) == doc
