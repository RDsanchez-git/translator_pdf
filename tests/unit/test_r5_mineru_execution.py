"""Supervised native execution witnesses, with simulated Windows and SDK only."""
from dataclasses import replace
import io
import json
import os
from PIL import Image
from pathlib import Path
from types import SimpleNamespace

import pytest

from apps.bootstrap import provider_factory as factory
from apps.bootstrap.extraction_config import DocumentExtractionConfiguration, ExtractionProviderId
from apps.lab.r5_t2_preparation import prepare_document_objectives
from core.chunking.protected_unit import ProtectedUnitError
from infra.adapters import mineru_execution as execution, mineru_host as host
from infra.adapters.mineru_middle import PROFILE, EvidenceError
from tests.unit import test_r5_mineru_middle as fixture

pytestmark = pytest.mark.unit


def webp(uniform=False, lossless=True):
    image = Image.new("RGB", (16, 10), "white")
    if not uniform:
        image.putpixel((4, 2), (56, 17, 182))
    buf = io.BytesIO()
    image.save(buf, "WEBP", lossless=lossless)
    return buf.getvalue()


@pytest.fixture
def simulated(tmp_path, monkeypatch, request):
    """Real supervisor state machine and file admission, fake OS and SDK."""
    root = tmp_path.resolve()
    venv, models = root / "venv", root / "models"
    (venv / "Scripts").mkdir(parents=True)
    (venv / "Scripts/python.exe").write_bytes(b"fake interpreter")
    models.mkdir()
    config = execution.MinerUConfiguration(venv, models, 60)
    source, middle = fixture._fixture()
    paragraph = middle["pages"][0]["blocks"][0]
    paragraph.pop("continues_prev")
    paragraph["content"][2]["content"] = r"(\sqrt{n-1}+\sqrt{p})^2"
    # The original adapter fixture has only protected spans, suitable for
    # evidence admission but not a positive linguistic preparation witness.
    if getattr(request, "param", None) != "protected_only":
        paragraph["content"] = [
            {"type": "text", "content": "Given "},
            *paragraph["content"],
            {"type": "text", "content": ", proceed."},
        ]
    middle["metadata"]["producer"]["version"] = "4.4.6"
    expected = fixture._kwargs(source, middle)
    expected["official_json"] = expected["official_json"].replace(b"figure.jpg", b"figure.webp")
    versions = dict(host.PROVIDER_VERSIONS)
    state = SimpleNamespace(config=config, source=source, launches=[], imports=[],
                            parses=[], closes=[], jobs=[], failure=None,
                            preflight=root / "preflight", output=root / "attempt")
    monkeypatch.setattr(host, "require_host", lambda: None)
    monkeypatch.setattr(host, "sample", lambda *a: None)
    monkeypatch.setattr(host, "offline", lambda *a: pytest.fail("unexpected network check"))
    monkeypatch.setattr(host, "check_versions", lambda p: versions)
    monkeypatch.setattr(host, "verify_models", lambda p, check: [])
    monkeypatch.setattr(host, "VERSIONS_SHA256", host.version_digest(versions))
    monkeypatch.setattr(host, "in_exact_job", lambda n: state.failure != "membership")
    # No real SDK import even if the probe accidentally attempts one.
    class Result:
        def __init__(self, data):
            self.data = data

        def to_json(self):
            return self.data.decode()

        def save(self, writer):
            writer.write("middle_json.json", expected["official_json"])
            writer.write("markdown.md", b"synthetic")
            writer.write("structured_content.json", b"[]")
            writer.write("images/figure.webp", webp())

    class Parser:
        tier, effort, parse_mode, image_analysis = "basic", "medium", "txt", True

        def __init__(self, **kwargs):
            assert kwargs == {"tier": "basic", "parse_mode": "txt", "image_analysis": True}

        def parse(self, path, *, page_range):
            assert path.read_bytes() == source and page_range == ""
            state.parses.append(path)
            if state.failure == "parse":
                raise RuntimeError("synthetic parse failure")
            return Result(expected["native_json"])

        def close(self):
            state.closes.append(True)

    model = SimpleNamespace(source="local", base_dir=str(models), small_backend="onnx", onnx_device="cpu",
                            vlm=SimpleNamespace(engine="llama-cpp", server_url="", max_concurrency=1))
    llm = SimpleNamespace(features=SimpleNamespace(title_leveling=False, cross_page_table_cell_merge=False))
    modules = {
        "mineru.backend.analysis.pdf.images": SimpleNamespace(
            get_load_images_dpi=lambda: int(os.environ["MINERU_PDF_RENDER_DPI"]),
            get_load_images_auto_upscale=lambda: os.environ["MINERU_PDF_AUTO_UPSCALE"] == "true"),
        "mineru.parser.pagination": SimpleNamespace(
            get_pagination_options=lambda: None if os.environ["MINERU_LONG_PAGE_PAGINATION"] == "off" else {}),
        "mineru.config": SimpleNamespace(get_config=lambda: SimpleNamespace(model=model, llm_aided=llm)),
        "mineru.parser.mineru_parser": SimpleNamespace(MinerUParser=Parser),
        "mineru.parser.base": SimpleNamespace(ParseResult=SimpleNamespace(from_json=lambda text: Result(text.encode()))),
        "onnxruntime": SimpleNamespace(get_available_providers=lambda: ["CPUExecutionProvider"]),
    }

    def import_module(name):
        state.imports.append(name)
        return modules[name]

    # Substitute only the import_module call in the worker, not the global import system.
    monkeypatch.setattr(execution, "importlib", SimpleNamespace(import_module=import_module))

    class Job:
        name = "Local\\R5-extraction-" + "a" * 32

        def __init__(self):
            self.assigned = False
            self.closed = False
            self.queries = 0
            state.jobs.append(self)

        def assign(self, process):
            assert not (process.folder / "job_assigned.json").exists()
            self.assigned = True

        def active(self):
            self.queries += 1
            if state.failure == "active":
                return 1
            if state.failure == "late_active" and self.queries > 1:
                return 1
            return 0

        def peak(self):
            return 123

        def close(self):
            self.closed = True
            if state.failure == "close":
                raise RuntimeError("synthetic close failure")

    class Process:
        pid = 123456
        returncode = None

        def __init__(self, command, **kwargs):
            self.folder = Path(command[command.index("--folder") + 1])
            self.mode = command[command.index("--mode") + 1]
            self.name = command[command.index("--job-name") + 1]
            state.launches.append(self.mode)
            assert command[1:3] == ["-I", "-B"]

        def poll(self):
            if self.returncode is None:
                assert state.jobs[-1].assigned
                with monkeypatch.context() as m:
                    m.setattr(execution.sys, "prefix", str(venv))
                    # Ensure worker-only environment changes do not leak to the test process.
                    for key in ("MINERU_PDF_RENDER_DPI", "MINERU_PDF_AUTO_UPSCALE",
                                "MINERU_LONG_PAGE_PAGINATION", "MINERU_HOME", "MINERU_CONFIG", "MINERU_LLAMA_CPP_BACKEND",
                                "MINERU_INTRA_OP_NUM_THREADS", "MINERU_INTER_OP_NUM_THREADS"):
                        m.setenv(key, "test")
                    try:
                        execution._worker(self.folder, self.name, self.mode)
                        self.returncode = 0
                        if state.failure == "effective":
                            (self.folder / "effective_config.json").write_text("{}")
                        elif state.failure == "receipt":
                            (self.folder / "capture/worker_result.json").write_text("{}")
                    except Exception as exc:
                        state.worker_error = str(exc)
                        self.returncode = 1
            return self.returncode

        def kill(self):
            self.returncode = -1

        def wait(self, timeout):
            assert self.returncode is not None
            return self.returncode

    monkeypatch.setattr(host, "Job", Job)
    monkeypatch.setattr(execution, "subprocess", SimpleNamespace(Popen=Process, STDOUT=-2))
    return state


def probe(s):
    pin = execution.preflight_mineru(s.config, s.source, s.preflight,
                                    digital_layer_declared_reliable=True, offline_confirmed=False)
    assert s.launches == ["probe"] and s.imports == s.parses == []
    assert s.jobs[-1].closed
    return execution.MinerUInvocation(s.output, s.preflight, pin, True, True, True, True)


def selected(s):
    return DocumentExtractionConfiguration(ExtractionProviderId.MINERU, PROFILE, s.config)


def test_configured_capture_uses_supervisor_and_common_preparation(simulated):
    s = simulated
    invocation = probe(s)
    document = factory.prepare_configured_document(selected(s), s.source, invocation=invocation,
                                                   scientific_problems=("synthetic finding",))
    assert s.launches == ["probe", "capture"]
    assert len(s.parses) == len(s.closes) == 1
    assert all(j.closed for j in s.jobs)
    assert document.evidence.source.data == s.source and document.evidence.profile == PROFILE
    assert document.scientific_problems == ("synthetic finding",)
    objectives = prepare_document_objectives(document)
    assert len(objectives) == 2
    assert "Given {v0}{v1}{v2}, proceed." in objectives[0].user_message
    assert [(p.kind, p.raw, p.occurrence) for p in objectives[0].unit.pieces
            if p.occurrence is not None] == [
        ("subscript", "x", 0),
        ("math", r"\mu_p=", 1),
        ("math", r"(\sqrt{n-1}+\sqrt{p})^2", 2),
    ]
    assert objectives[1].user_message.endswith("\n\nCaption")
    asset, = document.evidence.assets
    folder = s.output / "document/capture"
    original = (folder / "official/images/figure.webp").read_bytes()
    assert asset.path == "rendered/" + fixture._sha(original) + ".png"
    assert (folder / asset.path).read_bytes() == asset.evidence.data
    assert Image.open(io.BytesIO(original)).tobytes() == Image.open(io.BytesIO(asset.evidence.data)).tobytes()
    effective = host.load(folder / "worker_result.json")["effective"]
    assert effective["pdf_render_dpi"] == 300 and effective["pdf_auto_upscale"] is True
    assert effective["long_page_pagination"] == "off"
    aggregate = host.load(s.output / "r5_native_summary.json")
    assert aggregate["status"] == "CASES_COMPLETE_PENDING_REVIEW"
    assert aggregate["preflight_sha256"] == invocation.expected_preflight_sha256
    assert host.load(s.output / "invocation.json")["execution_authorized"] is True
    case = aggregate["cases"][0]
    assert case["normal_zero_active_verified"] is True
    assert case["job_membership"]["worker_pid"] != case["job_membership"]["launcher_pid"]


@pytest.mark.parametrize("simulated", ["protected_only"], indirect=True)
def test_configured_capture_without_prose_is_rejected_after_confirmed_extraction(simulated):
    s = simulated
    invocation = probe(s)
    with pytest.raises(ProtectedUnitError, match="translated prose required"):
        factory.prepare_configured_document(selected(s), s.source, invocation=invocation)
    # Extraction completed, but cannot be promoted to a linguistic objective.
    # Preserve the capture, distinguish preparation failure, and never retry.
    assert s.launches == ["probe", "capture"]
    assert len(s.parses) == len(s.closes) == 1
    assert all(j.closed for j in s.jobs)
    report = host.load(s.output / "r5_native_summary.json")
    assert report["status"] == "CASES_COMPLETE_PENDING_REVIEW"
    assert report["cases"][0]["normal_zero_active_verified"] is True
    assert (s.output / "document/capture/worker_result.json").is_file()


@pytest.mark.parametrize("provider,profile", [
    (ExtractionProviderId.PYMUPDF, PROFILE), (ExtractionProviderId.DOCLING, PROFILE),
    (ExtractionProviderId.TESSERACT, PROFILE),
    (ExtractionProviderId.MINERU, "unaccredited"),
])
def test_configured_selection_rejects_unsupported(simulated, provider, profile):
    s = simulated
    invocation = execution.MinerUInvocation(s.output, s.preflight, "0" * 64, True, True, True, True)
    config = replace(selected(s), provider_id=provider, profile=profile)
    with pytest.raises(ValueError, match="unsupported extraction"):
        factory.prepare_configured_document(config, s.source, invocation=invocation)
    assert not s.launches and not s.output.exists()


@pytest.mark.parametrize("flag", ["digital_layer_declared_reliable",
                                   "personal_use_license_confirmed", "execution_authorized"])
def test_capture_requires_explicit_authority(simulated, flag):
    s = simulated
    invocation = replace(probe(s), **{flag: False})
    with pytest.raises(RuntimeError, match="explicit digital eligibility"):
        execution.extract_mineru(s.config, invocation, s.source)
    assert s.launches == ["probe"] and not s.output.exists()


@pytest.mark.parametrize("mutation", ["pin", "source", "gate", "log", "existing_output"])
def test_capture_rejects_preflight_mismatch_or_reused_output(simulated, mutation):
    s = simulated
    invocation = probe(s)
    source = s.source
    if mutation == "pin":
        invocation = replace(invocation, expected_preflight_sha256="0" * 64)
    elif mutation == "source":
        source, _ = fixture._fixture()
        # Guaranteed different bytes; PDFium accepts trailing whitespace.
        source = s.source + b"\n"
    elif mutation == "gate":
        (s.preflight / "document/job_assigned.json").write_text("{}")
    elif mutation == "log":
        (s.preflight / "document/worker.log").write_bytes(b"changed")
    else:
        s.output.mkdir()
    with pytest.raises((RuntimeError, FileExistsError)):
        execution.extract_mineru(s.config, invocation, source)
    assert s.launches == ["probe"] and not s.parses


@pytest.mark.parametrize("failure,parse_count", [
    ("membership", 0), ("parse", 1), ("active", 1), ("late_active", 1),
    ("close", 1), ("effective", 1), ("receipt", 1),
])
def test_failed_capture_never_reaches_preparation_or_retries(simulated, failure, parse_count):
    s = simulated
    invocation = probe(s)
    s.failure = failure
    with pytest.raises((RuntimeError, KeyError, EvidenceError)):
        factory.prepare_configured_document(selected(s), s.source, invocation=invocation)
    assert s.launches == ["probe", "capture"] and len(s.parses) == parse_count
    assert len(s.closes) == parse_count and s.jobs[-1].closed
    report = host.load(s.output / "r5_native_summary.json")
    assert report["status"] == "STOPPED" and report["errors"]
    if failure == "membership":
        assert s.imports == []


def test_preflight_refuses_rotated_pdf_before_launch(simulated):
    s = simulated
    source, _ = fixture._fixture(rotation=90)
    with pytest.raises(EvidenceError, match="rotated"):
        execution.preflight_mineru(s.config, source, s.preflight,
                                  digital_layer_declared_reliable=True, offline_confirmed=False)
    assert not s.launches and not s.preflight.exists()


def test_gate_requires_exact_membership_not_launcher_pid(monkeypatch):
    name = "Local\\R5-extraction-" + "b" * 32
    gate = {"job_name": name, "launcher_pid": 100, "helper_sha256": "1" * 64, "mode": "probe"}
    monkeypatch.setattr(host.os, "getpid", lambda: 200)
    proof = host.gate_proof(gate, name, "1" * 64, "probe", lambda n: n == name)
    host.verify_proof(proof, gate)
    assert proof["worker_pid"] == 200
    with pytest.raises(RuntimeError, match="not in assigned Job"):
        host.gate_proof(gate, name, "1" * 64, "probe", lambda n: False)
    with pytest.raises(RuntimeError, match="invalid exact Job proof"):
        host.verify_proof(dict(proof, exact_job_member=False), gate)

def test_configured_factory_import_does_not_require_legacy_provider(monkeypatch):
    """The pinned MinerU venv has no PyMuPDF; importing wiring must not need it."""
    import builtins
    import runpy

    original = builtins.__import__
    forbidden = ("fitz", "pymupdf", "infra.extraction.providers.pymupdf_provider",
                 "core.extraction.provider", "core.layout.classification")

    def guarded(name, *args, **kwargs):
        if any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden):
            raise AssertionError("unselected legacy dependency imported: " + name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded)
    namespace = runpy.run_path(str(Path(factory.__file__).resolve()))
    assert callable(namespace["prepare_configured_document"])


def test_common_worker_wait_samples_guard_and_network(monkeypatch):
    events = []
    ticks = iter((0, 0, 15, 15))
    results = iter((None, None, 0))
    network = {}
    monkeypatch.setattr(host.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(host.time, "sleep", lambda seconds: events.append(("sleep", seconds)))

    def offline(report):
        assert report is network
        events.append("offline")

    monkeypatch.setattr(host, "offline", offline)
    host.wait_worker(SimpleNamespace(poll=lambda: next(results)),
                     lambda: events.append("guard"), network)
    assert events == ["guard", ("sleep", .5), "guard", "offline", ("sleep", .5)]


def test_common_worker_wait_without_network_inventory(monkeypatch):
    events = []
    results = iter((None, None, 0))
    monkeypatch.setattr(host.time, "sleep", lambda seconds: events.append(seconds))
    monkeypatch.setattr(host, "offline", lambda _: pytest.fail("unexpected network check"))
    host.wait_worker(SimpleNamespace(poll=lambda: next(results)), lambda: events.append("guard"))
    assert events == ["guard", .5, "guard", .5]


def test_common_worker_wait_does_not_sample_after_return(monkeypatch):
    monkeypatch.setattr(host.time, "monotonic", lambda: 0)
    monkeypatch.setattr(host.time, "sleep", lambda _: pytest.fail("unexpected sleep"))
    monkeypatch.setattr(host, "offline", lambda _: pytest.fail("unexpected network sample"))
    host.wait_worker(SimpleNamespace(poll=lambda: 0),
                     lambda: pytest.fail("unexpected guard"), {})


@pytest.mark.parametrize("failure", ["guard", "offline"])
def test_common_worker_wait_propagates_failure(monkeypatch, failure):
    events = []
    ticks = iter((0, 15))
    monkeypatch.setattr(host.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(host.time, "sleep", lambda _: pytest.fail("sleep after failure"))

    def guard():
        events.append("guard")
        if failure == "guard":
            raise RuntimeError("guard")

    def offline(_):
        events.append("offline")
        raise RuntimeError("offline")

    monkeypatch.setattr(host, "offline", offline)
    with pytest.raises(RuntimeError, match=failure):
        host.wait_worker(SimpleNamespace(poll=lambda: None), guard, {})
    assert events == (["guard"] if failure == "guard" else ["guard", "offline"])


@pytest.mark.parametrize("bad", ["uniform", "lossy", "oversized", "truncated"])
def test_reject_invalid_webp_before_materialization(tmp_path, monkeypatch, bad):
    from infra.adapters import mineru_middle

    data = webp(uniform=bad == "uniform", lossless=bad != "lossy")
    if bad == "oversized":
        monkeypatch.setattr(mineru_middle, "_MAX_VISUAL_PIXELS", 159)
    if bad == "truncated":
        data = data[:-1]
    folder = tmp_path / "official/images"
    folder.mkdir(parents=True)
    (folder / "a.webp").write_bytes(data)
    with pytest.raises(EvidenceError):
        execution._render_assets(tmp_path)
    assert not (tmp_path / "rendered").exists()


def test_webp_derivatives_deduplicate_and_replay(simulated):
    from apps.lab.r5_t2_snapshot import encode_document, decode_document
    from core.compiler.rendering.document_latex import render_document, validate_render_inputs
    from infra.adapters.index_translate_unit import restore_objective

    s = simulated
    doc = factory.prepare_configured_document(selected(s), s.source, invocation=probe(s))
    validate_render_inputs(doc, 450)
    a, b = prepare_document_objectives(doc)
    rows = (restore_objective(a, "Dado {v0}{v1}{v2}, continuar.", a.digest),
            restore_objective(b, "Leyenda", b.digest))
    tex = render_document(doc, rows, (a.digest, b.digest))
    assert "assets/" + doc.evidence.assets[0].evidence.sha256 + ".png" in tex
    assert ".webp" not in tex
    assert decode_document(*encode_document(doc)) == doc
    root = s.config.model_root
    directory = root / "official/images"
    directory.mkdir(parents=True)
    for name in ["a.webp", "b.webp"]:
        (directory / name).write_bytes(webp())
    execution._render_assets(root)
    assert len(list((root / "rendered").iterdir())) == 1


@pytest.mark.parametrize("fault", ["dpi", "upscale", "pagination", "producer", "inventory",
                                   "width", "missing", "changed", "extra"])
def test_current_receipt_requires_exact_profile_and_derivatives(simulated, fault):
    from infra.adapters.mineru_middle import adapt_mineru_middle

    s = simulated
    doc = factory.prepare_configured_document(selected(s), s.source, invocation=probe(s))
    evidence = doc.evidence
    receipt = json.loads(evidence.receipt.data)
    assets = {a.path: a.evidence.data for a in evidence.assets}
    target, = assets
    assets["images/figure.webp"] = (s.output / "document/capture/official/images/figure.webp").read_bytes()
    if fault == "dpi":
        receipt["effective"]["pdf_render_dpi"] = 200
    if fault == "upscale":
        receipt["effective"]["pdf_auto_upscale"] = 1
    if fault == "pagination":
        receipt["effective"]["long_page_pagination"] = "auto"
    if fault == "producer":
        receipt["installed_versions"]["docvortex"] = "0.8.8"
    if fault == "inventory":
        receipt["installed_versions"]["extra"] = "1"
    if fault == "missing":
        del assets[target]
    if fault == "changed":
        assets[target] += b"x"
    if fault == "extra":
        assets["rendered/unbound.png"] = assets[target]
    native, official = evidence.native.data, evidence.materialized.data
    if fault == "width":
        def change(data, name):
            obj = json.loads(data)
            obj["extensions"]["docvortex_layout"]["pages"][0]["width_pt"] += 1
            modified = fixture._encode(obj)
            next(a for a in receipt["artifacts"] if a["path"] == name).update(
                bytes=len(modified), sha256=fixture._sha(modified))
            return modified
        native = change(native, "native_middle.json")
        official = change(official, "official/middle_json.json")
    raw = fixture._encode(receipt)
    with pytest.raises(EvidenceError):
        adapt_mineru_middle(profile=PROFILE, digital_layer_declared_reliable=True, source_pdf=s.source,
                            receipt_json=raw, expected_receipt_sha256=fixture._sha(raw),
                            native_json=native, official_json=official, assets=assets)


def test_provider_half_up_does_not_change_physical_geometry(monkeypatch):
    import fitz
    from infra.adapters.mineru_middle import adapt_mineru_middle

    _, middle = fixture._fixture()
    with fitz.open() as pdf:
        pdf.new_page(width=538.5, height=681.375)
        source = pdf.tobytes()
    middle["metadata"]["producer"]["version"] = "4.4.6"
    dim = middle["extensions"]["docvortex_layout"]["pages"][0]
    dim.update(width_pt=539, height_pt=681)
    monkeypatch.setattr(host, "VERSIONS_SHA256", host.version_digest(host.PROVIDER_VERSIONS))

    def current(receipt):
        receipt["installed_versions"] = dict(host.PROVIDER_VERSIONS)
        receipt["effective"].update(host.PDF_OPTIONS)

    def adapt():
        return adapt_mineru_middle(**fixture._kwargs(
            source, middle, mutate_receipt=current, asset=b"\xff\xd8\xfftest\xff\xd9"))

    page, = adapt().pages
    assert (page.width_pt, page.height_pt) == (538.5, 681.375)
    for value in (538, 540, 538.5, True):
        dim["width_pt"] = value
        with pytest.raises(EvidenceError):
            adapt()
