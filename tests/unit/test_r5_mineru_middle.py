"""Development witnesses only; never run MinerU or alter historical oracles."""
import hashlib
import json

import fitz
import pytest

from infra.adapters.mineru_middle import PROFILE, EvidenceError, adapt_mineru_middle

pytestmark = pytest.mark.unit


def _encode(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _fixture():
    with fitz.open() as doc:
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 72), "Scientific development witness")
        pdf = doc.tobytes()
    bbox = [0.1, 0.1, 0.8, 0.2]
    middle = {
        "schema": "docvortex.middle", "schema_version": "2.0", "is_full_document": True,
        "metadata": {"file_suffix": "pdf", "producer": {"name": "mineru", "version": "4.2.0"},
                     "document": {"page_count": 1, "page_count_kind": "physical"}},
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
    return pdf, middle


def _kwargs(pdf, middle, *, mutate_official=None, mutate_receipt=None):
    official = json.loads(_encode(middle))
    official["pages"][0]["blocks"][1]["content"][1]["image_path"] = "images/figure.jpg"
    if mutate_official:
        mutate_official(official)
    assets = {"images/figure.jpg": b"synthetic asset bytes"}
    native_json, official_json = _encode(middle), _encode(official)
    files = {"native_middle.json": native_json, "official/middle_json.json": official_json,
             "official/images/figure.jpg": assets["images/figure.jpg"]}
    receipt = {"complete": True, "input_sha256": _sha(pdf), "pages": 1,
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


@pytest.mark.parametrize("key,value", [
    ("profile", "auto"), ("digital_layer_declared_reliable", False),
    ("expected_receipt_sha256", "wrong"), ("source_pdf", b"wrong"),
    ("native_json", b"wrong"), ("official_json", b"wrong"),
    ("assets", {}), ("assets", {"images/figure.jpg": b"corrupt"}),
])
def test_reject_unadmitted_or_unbound_evidence(key, value):
    args = _kwargs(*_fixture())
    args[key] = value
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**args)


@pytest.mark.parametrize("mutation", [
    lambda d: d["pages"][0].update(page_idx=1),
    lambda d: d["pages"].append(d["pages"][0]),
    lambda d: d.update(is_full_document=False),
    lambda d: d.update(schema_version="other"),
    lambda d: d["extensions"]["mineru"].update(parse_mode="ocr"),
    lambda d: d["pages"][0]["blocks"][0].update(type="unsupported"),
    lambda d: d["pages"][0]["blocks"][0].update(bbox=[0.9, 0, 0.1, 1]),
    lambda d: d["pages"][0]["blocks"][0].update(unknown_field=True),
    lambda d: d["pages"][0]["blocks"][0]["content"][1].update(bbox=[0, 0, 1, 1]),
    lambda d: d["extensions"]["docvortex_layout"]["pages"][0].update(width_pt=999),
])
def test_reject_invalid_native_contract(mutation):
    pdf, middle = _fixture()
    mutation(middle)
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(pdf, middle))


@pytest.mark.parametrize("mutation", [
    lambda d: d["pages"][0]["blocks"][0]["content"][1].update(content="changed"),
    lambda d: d["pages"][0]["blocks"][1]["content"][1].update(image_path="images/../escape"),
    lambda d: d["pages"][0]["blocks"][0].update(image_path="images/figure.jpg"),
])
def test_reject_unfaithful_materialization(mutation):
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(*_fixture(), mutate_official=mutation))


@pytest.mark.parametrize("mutation", [
    lambda r: r["effective"].update(parse_mode="ocr"),
    lambda r: r["effective"].update(image_analysis=1),
    lambda r: r["installed_versions"].update(docvortex="0.7.0"),
    lambda r: r.update(complete=False),
])
def test_reject_unadmitted_reported_configuration(mutation):
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(*_fixture(), mutate_receipt=mutation))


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
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(**_kwargs(pdf, middle))
