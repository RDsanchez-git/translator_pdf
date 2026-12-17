"""DC-20 §5. No engine, compiler, download or real user directory."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pytest

from apps.bootstrap import local_api as api
from apps.lab import r5_t2_effect as effect

pytestmark = pytest.mark.unit

JOB = """schema_version = 1
source = "in.pdf"
vocabulary = "vocab.json"
work = "work"
destination = "out.pdf"
compiler = "tex/pdflatex.exe"
scientific_problems = ["second", "first"]

[declarations]
digital_layer_declared_reliable = true
offline_confirmed = true
personal_use_license_confirmed = true
[extraction]
profile = "mineru-basic-medium-txt"
venv = "venv"
model_root = "models"
preventive_seconds = 2610
[translation]
profile = "index-translate-9b-q8"
binroot = "bin"
model = "investigacion_traductor_extractor/pprof_t2_acquisition/Index-Translate-9B.Q8_0.gguf"
runtime_manifest = "manifest.json"
[rendering]
font_size = 12
margin_mm = [20, 21, 22, 23]
"""


class LocalApiTest(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.file = self.home / "job.toml"
        self.file.write_text(JOB, encoding="utf-8")
        (self.home / "in.pdf").write_bytes(b"%PDF-1.7\r\n")
        (self.home / "vocab.json").write_bytes(b"{}\n")
        raw = json.dumps({"extracted_verified": [{"name": "llama-server.exe"}]}).encode()
        (self.home / "manifest.json").write_bytes(raw)
        self.enterContext(patch.object(api.runtime, "RUNTIME_MANIFEST_SHA256", api.prep.sha(raw)))
        for path in (Path(effect._model()), self.home / "bin/llama-server.exe",
                     self.home / "venv/Scripts/python.exe", self.home / "tex/pdflatex.exe",
                     self.home / "tex/findtexmf.exe",
                     *(self.home / "models/MinerU-4_models_onnx" / n for n, _, _ in api.host.MODEL_PINS)):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def test_exact_delegation_and_result(self):
        for mode, state in (("start", "DELIVERED"), ("status", "BLOCKED"), ("resume", "READY"),
                            ("status", "UNKNOWN"), ("resume", "NOT_STARTED")):
            result = api.pipeline.DocumentOperationResult("generation", state, reason="preserve")
            with patch.object(api.pipeline, "run_configured_pdf", return_value=result) as operation:
                self.assertIs(api.run_pdf(self.file, mode=mode, execution_authorized=mode != "status",
                                          rendering={"font_size": 10}), result)
                operation.assert_called_once()
                config, *args = operation.call_args.args
                self.assertEqual(args, [b"%PDF-1.7\r\n", b"{}\n", self.home / "work", self.home / "out.pdf"])
                self.assertEqual(config.font_size, 10)
                self.assertEqual(config.margin_mm, (20, 21, 22, 23))
                self.assertEqual(config.extraction.resources.venv, self.home / "venv")
                self.assertEqual(config.translation.profile, api.prep.profile_digest())
                self.assertEqual(config.compiler, self.home / "tex/pdflatex.exe")
                self.assertEqual(operation.call_args.kwargs, dict(
                    mode=mode, execution_authorized=mode != "status", digital_layer_declared_reliable=True,
                    offline_confirmed=True, personal_use_license_confirmed=True,
                    scientific_problems=("second", "first")))

    def test_invalid_requests_never_dispatch(self):
        with patch.object(api.pipeline, "run_configured_pdf") as operation:
            for before, after in (("schema_version = 1", "schema_version = true"),
                                  ("schema_version = 1", "schema_version = 2"),
                                  ("[rendering]", "[broken"), ("font_size = 12", "font_size = 9"),
                                  ("font_size", "font_sizes"), ("2610", "true"),
                                  ("index-translate-9b-q8", "other"), ("mineru-basic-medium-txt", "other"),
                                  ("offline_confirmed = true", ""), ("offline_confirmed = true", "offline_confirmed = 1"),
                                  ("in.pdf", "../in.pdf"), ("work = \"work\"", 'work = "venv"'),
                                  ("out.pdf", "work/out.pdf"), ("out.pdf", "in.pdf"),
                                  ("manifest.json", "missing"), ("vocab.json", "absent"),
                                  ("[declarations]", "execution_authorized = true\n[declarations]")):
                with self.subTest(after=after), self.assertRaises(api.InputError):
                    self.file.write_text(JOB.replace(before, after), encoding="utf-8")
                    api.run_pdf(self.file, mode="start", execution_authorized=True, rendering={"font_size": 11})
            self.file.write_text(JOB, encoding="utf-8")
            for mode, permission in (("start", False), ("resume", False), ("status", True),
                                     ("start", 1), ("unknown", True)):
                with self.assertRaises(api.InputError):
                    api.run_pdf(self.file, mode=mode, execution_authorized=permission)
            target = self.home / "out.pdf"
            target.write_bytes(b"original")
            with self.assertRaises(api.InputError):
                api.run_pdf(self.file, mode="start", execution_authorized=True)
            self.assertEqual(target.read_bytes(), b"original")
            self.assertFalse((self.home / "work").exists())
            operation.assert_not_called()

    def test_serial_caller(self):
        def nested(*args, **kwargs):
            with self.assertRaisesRegex(api.InputError, "already active"):
                api.run_pdf(self.file, mode="status")
        with patch.object(api.pipeline, "run_configured_pdf", side_effect=nested) as operation:
            api.run_pdf(self.file, mode="status")
            operation.assert_called_once()

    def test_real_status_reads_manifest_without_launch(self):
        config, source, vocab, work, dest, _, warnings = api._resolve(self.file, None)
        raw = api.pipeline._operation_manifest(config, source.read_bytes(), vocab.read_bytes(), work, dest, warnings)
        work.mkdir()
        (work / "operation.json").write_bytes(raw)
        (self.home / "tex/pdflatex.exe").unlink()
        with patch.object(api.prep, "admitted_vocabulary"), patch.object(api.pipeline, "preflight_mineru") as launch:
            self.assertEqual(api.run_pdf(self.file, mode="status").state, "READY")
            for before, after in (('"second"', '"changed"'), ("out.pdf", "other.pdf"), ("12", "11")):
                self.file.write_text(JOB.replace(before, after), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "subject differs"):
                    api.run_pdf(self.file, mode="status")
            self.file.write_text(JOB, encoding="utf-8")
            other = self.home / "other"
            other.mkdir()
            (other / "operation.json").write_bytes(raw)
            self.file.write_text(JOB.replace('"work"', '"other"'), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "subject differs"):
                api.run_pdf(self.file, mode="status")
            self.file.write_text(JOB, encoding="utf-8")
            for item in (source, vocab):
                original = item.read_bytes()
                item.write_bytes(original + b" ")
                with self.assertRaisesRegex(ValueError, "subject differs"):
                    api.run_pdf(self.file, mode="status")
                item.write_bytes(original)
            launch.assert_not_called()
            self.assertEqual((work / "operation.json").read_bytes(), raw)
