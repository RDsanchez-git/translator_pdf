"""DC-20 §5. No engine, compiler, download or real user directory."""
import json
import io
import os
import subprocess
import sys
from contextlib import redirect_stdout, redirect_stderr
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pytest

from apps.bootstrap import local_api as api, local_cli as cli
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
        self.enterContext(patch.object(api.host, "require_host"))
        self.enterContext(patch.object(api.metadata, "version", return_value="5.15.2"))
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

    def test_document_class_from_toml_and_api(self):
        self.assertEqual(api._resolve(self.file, None)[0].document_class, "article")
        self.file.write_text(JOB + 'document_class = "book"\n', encoding="utf-8")
        book = api._resolve(self.file, None)[0]
        self.assertEqual(book.document_class, "book")
        self.assertEqual(book.margin_mm, (20, 21, 22, 23))
        self.assertEqual(api._resolve(self.file, {"document_class": "article"})[0].document_class, "article")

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
                    personal_use_license_confirmed=True,
                    scientific_problems=("second", "first")))

    def test_invalid_requests_never_dispatch(self):
        with patch.object(api.pipeline, "run_configured_pdf") as operation:
            for before, after in (("schema_version = 1", "schema_version = true"),
                                  ("schema_version = 1", "schema_version = 2"),
                                  ("[rendering]", "[broken"), ("font_size = 12", "font_size = 9"),
                                  ("font_size = 12", 'document_class = "report"'),
                                  ("font_size", "font_sizes"), ("2610", "true"),
                                  ("index-translate-9b-q8", "other"), ("mineru-basic-medium-txt", "other"),
                                  ("personal_use_license_confirmed = true", ""), ("offline_confirmed = true", "offline_confirmed = 1"),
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

    def test_split_resources(self):
        before, after = JOB.split("[extraction]")
        shared = [s for s in before.splitlines() if s.startswith(("compiler", "vocabulary"))]
        machine = 'schema_version = 1\n' + "\n".join(shared) + "\n[extraction]" + after.split("[rendering]")[0]
        job = 'resources = "machine.toml"\n' + "\n".join(
            s for s in before.splitlines() if s not in shared) + "\n[rendering]" + after.split("[rendering]")[1]
        expected = api._resolve(self.file, None)
        inventory = self.home / "machine.toml"
        inventory.write_text(machine)
        self.file.write_text(job)
        self.assertEqual(api._resolve(self.file, None), expected)
        nested = self.home / "local"
        nested.mkdir()
        (nested / inventory.name).write_text(machine.replace('model = "', 'model = "' + self.home.as_posix() + "/"))
        self.file.write_text(job.replace("machine.toml", "local/machine.toml"))
        resolved = api._resolve(self.file, None)
        self.assertEqual(resolved[2], nested / "vocab.json")
        self.assertEqual(resolved[1], self.home / "in.pdf")
        self.assertEqual(resolved[0].extraction.resources.venv, nested / "venv")
        for bad, data in ((machine, shared[0]+"\n"+job), ('resources = "x"\n'+machine, job),
                          (machine.replace("version = 1", "version = true"), job),
                          (machine, job.replace("personal_use_license_confirmed = true", "personal_use_license_confirmed = false"))):
            inventory.write_text(bad)
            self.file.write_text(data)
            with self.assertRaises(api.InputError):
                api._resolve(self.file, None)

    def test_resource_snapshot(self):
        with patch.object(api.host, "require_host"), patch.object(api.host, "memory", return_value=(100, 20)), \
                patch.object(api.shutil, "disk_usage", side_effect=[SimpleNamespace(free=30), OSError()]):
            report = self.invoke("doctor", "--config", str(self.file))
        self.assertEqual(report["available_bytes"], dict(ram=100, commit_headroom=20, work=30, destination=None))
        self.assertEqual(report["network_policy"], "LOCAL_PROCESSING")
        self.assertEqual(report["eligibility"], "UNVERIFIED")
        self.assertEqual(report["recommended_available_ram_bytes"], 15 * 2**30)

    def test_optional_legacy_declaration_and_informative_ram(self):
        for declaration in ("", "offline_confirmed = false", "offline_confirmed = true"):
            self.file.write_text(JOB.replace("offline_confirmed = true", declaration), encoding="utf-8")
            with patch.object(api.pipeline, "run_configured_pdf") as operation:
                api.run_pdf(self.file, mode="start", execution_authorized=True)
                operation.assert_called_once()
                self.assertNotIn("offline_confirmed", operation.call_args.kwargs)
            with patch.object(api.host, "memory", return_value=(10 * 2**30, 2**30)), \
                    patch.object(api.prep, "admitted_vocabulary"):
                report = self.invoke("doctor", "--config", str(self.file))
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["recommended_available_ram_bytes"], 15 * 2**30)
            self.assertEqual(report["available_bytes"]["ram"], 10 * 2**30)

    def test_measurement_mandate_legacy_is_read_only(self):
        from apps.lab import r5_t2_supervision as sup
        request = {"synthetic": True}
        common = {"request": api.prep.sha(sup._canonical(request)), "personal_use_license_confirmed": True,
                  "vocabulary_only_authorized": True, "generation_authorized": False}
        legacy = sup._canonical({**common, "contract": "r5.t2.measurement-mandate.v1",
                                 "offline_confirmed": True})
        with self.assertRaisesRegex(RuntimeError, "mandate differs"):
            sup._admit_mandate(request, legacy, api.prep.sha(legacy))
        sup._admit_mandate(request, legacy, api.prep.sha(legacy), closed=True)
        current = sup._canonical({**common, "contract": "r5.t2.measurement-mandate.v2",
                                  "local_processing": True})
        sup._admit_mandate(request, current, api.prep.sha(current))
        with self.assertRaisesRegex(RuntimeError, "mandate differs"):
            sup._admit_mandate(request, current, api.prep.sha(legacy))

    def test_worker_failure_controlled(self):
        from apps.lab import r5_t2_supervision as sup

        def fail(*args):
            sup._require_memory("generation", 0, 512 * sup.host.MIB)

        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            sup._run_worker(fail, SimpleNamespace(folder=self.home, job="", request_pin="", mandate_pin=""))
        minimum = 6 * sup.host.GIB + 128 * sup.host.MIB
        sup._require_memory("generation", minimum, 512 * sup.host.MIB)
        with self.assertRaisesRegex(RuntimeError, "commit guard"):
            sup._require_memory("generation", minimum, 512 * sup.host.MIB - 1)
        with self.assertRaisesRegex(RuntimeError, "RAM reserve guard"):
            sup._require_memory("generation", minimum - 1, 512 * sup.host.MIB)
        for code, active, mode, reason, category in (
                (stop.exception.code, 0, "generation", "generation RAM reserve guard", "LOW_RAM"),
                (1, 0, "generation", "generation abnormal return", "WORKER_FAILED"),
                (None, 0, "probe", "measurement abnormal return", "WORKER_FAILED"),
                (0, 1, "generation", "generation descendants active", "WORKER_ACTIVE")):
            with self.assertRaisesRegex(RuntimeError, reason):
                sup._require_worker_closed(code, active, mode)
            result = api.pipeline.DocumentOperationResult("generation", "BLOCKED", reason=reason)
            with patch.object(api, "run_pdf", return_value=result):
                row = self.invoke("status", "--config", str(self.file))
            self.assertEqual((row["exit_code"], row["reason"]), (5, category))
            self.assertGreaterEqual(row["invocation_seconds"], 0)

    def test_human_report(self):
        out, err = io.StringIO(), io.StringIO()
        artifact = SimpleNamespace(sha256="a"*64, size=123, pages_reported=1,
                                   layout_warnings=(), pdf=self.home / "out.pdf")
        compiled = SimpleNamespace(artifact=artifact, scientific_problems=(
            "[R5-NUM-VALUE] /pages/2/blocks/9", "private"))
        row = SimpleNamespace(translation=SimpleNamespace(state="RECOVERED"))
        result = api.pipeline.DocumentOperationResult(
            "delivery", "DELIVERED", (row,), compiled, stage_seconds=(("generation", 2.5),))
        with redirect_stdout(out), redirect_stderr(err), patch.object(api, "run_pdf", return_value=result):
            self.assertEqual(cli.main(["status", "--config", str(self.file)]), 0)
        self.assertEqual(err.getvalue(), "")
        for label in ("Traducción 2.500 s", "confirmados 1/1", "pág. 3, bloque 10", "LOCAL_REVIEW"):
            self.assertIn(label, out.getvalue())
        self.assertNotIn("private", out.getvalue())

    def test_review_coordinates(self):
        self.assertEqual(cli._scientific_view("Revisar índice compuesto en /pages/1/blocks/3"),
                         {"code": "SCRIPT_REVIEW", "locations": [dict(page=2, block=4, content=[])]})
        for prefix in ("[R5-NUM-VALUE] ", "Revisar leyenda compuesta como prosa en "):
            warning = prefix + "/pages/2/blocks/9/content/1, /pages/3/blocks/0"
            self.assertEqual(cli._scientific_view(warning)["locations"], [
                dict(page=3, block=10, content=[2]), dict(page=4, block=1, content=[])])
            self.assertEqual(cli._scientific_view(warning+" private"), {"code": "LOCAL_REVIEW"})

    def invoke(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main([*args, "--json"])
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn(str(self.home), out.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["exit_code"], code)
        self.assertEqual(report["schema_version"], 1)
        return report

    def test_one_batch_requires_authorized_execution(self):
        ready = api.pipeline.DocumentOperationResult("generation", "READY")
        with patch.object(api.pipeline, "run_configured_pdf", return_value=ready) as operation:
            for mode in ("start", "resume"):
                report = self.invoke(mode, "--config", str(self.file), "--one-batch", "--authorize")
                self.assertEqual(report["exit_code"], 3)
                self.assertIs(operation.call_args.kwargs["one_batch"], True)
            operation.reset_mock()
            for mode in ("start", "resume", "status"):
                self.assertEqual(self.invoke(mode, "--config", str(self.file), "--one-batch")["exit_code"], 2)
            with self.assertRaises(api.InputError):
                api.run_pdf(self.file, mode="status", one_batch=True)
            operation.assert_not_called()

    def test_cooperative_interrupt_and_restore(self):
        import signal

        previous = signal.getsignal(signal.SIGINT)

        def interrupt(*args, pause_requested, **kwargs):
            self.assertFalse(pause_requested())
            handler = signal.getsignal(signal.SIGINT)
            self.assertIsNot(handler, previous)
            handler(signal.SIGINT, None)
            handler(signal.SIGINT, None)
            self.assertTrue(pause_requested())
            if kwargs["mode"] == "resume":
                raise OSError("failed after signal")
            return api.pipeline.DocumentOperationResult("generation", "READY", reason="pause requested")

        with patch.object(api.pipeline, "run_configured_pdf", side_effect=interrupt), patch.object(cli.os, "write") as ack:
            report = self.invoke("start", "--config", str(self.file), "--authorize")
            self.assertEqual(report["reason"], "PAUSE_REQUESTED")
            self.assertIs(signal.getsignal(signal.SIGINT), previous)
            ack.assert_called_once()
            failed = self.invoke("resume", "--config", str(self.file), "--authorize")
            self.assertEqual(failed["exit_code"], 8)
            self.assertIs(signal.getsignal(signal.SIGINT), previous)

    def test_restart_requires_distinct_authorization(self):
        result = api.pipeline.DocumentOperationResult("generation", "UNKNOWN", reason="interrupted batch")
        with patch.object(api.pipeline, "run_configured_pdf", return_value=result) as operation:
            args = ("--config", str(self.file), "--restart-batch")
            for mode, extra in (("status", []), ("start", ["--authorize"]), ("resume", []),
                                ("resume", ["--authorize", "--one-batch"]),
                                ("resume", ["--authorize", "--reconcile-only"])):
                self.assertEqual(self.invoke(mode, *args, *extra)["exit_code"], 2)
            operation.assert_not_called()
            report = self.invoke("resume", *args, "--authorize")
            self.assertEqual(report["reason"], "BATCH_INTERRUPTED")
            self.assertTrue(operation.call_args.kwargs["restart_batch"])

    def test_reconciliation_scope(self):
        row = SimpleNamespace(translation=SimpleNamespace(state="UNKNOWN"), evidence="RESERVED_ONLY", escalation_due=True)
        blocked = api.pipeline.DocumentOperationResult("generation", "BLOCKED", (row,),
                                                       reason="dossier exists without retained confirmation pin")
        with patch.object(api.pipeline, "run_configured_pdf", return_value=blocked) as operation:
            args = ("--config", str(self.file), "--reconcile-only")
            for command, extra in (("start", ["--authorize"]), ("resume", []), ("status", []),
                                   ("resume", ["--authorize", "--one-batch"])):
                self.assertEqual(self.invoke(command, *args, *extra)["exit_code"], 2)
            operation.assert_not_called()
            report = self.invoke("resume", *args, "--authorize")
            self.assertTrue(operation.call_args.kwargs["reconcile_only"])
            self.assertEqual(report["reason"], "MISSING_CONFIRMATION")
            self.assertEqual(report["unknown_evidence"], {"RESERVED_ONLY": 1})
            self.assertEqual(report["escalation_due"], 1)

    def test_generation_pause_advice(self):
        for reason, code in (("generation RAM reserve guard", "LOW_RAM"),
                             ("generation commit guard", "LOW_COMMIT"),
                             ("generation disk guard", "LOW_DISK")):
            paused = api.pipeline.DocumentOperationResult("generation", "READY", reason=reason)
            with patch.object(api.pipeline, "run_configured_pdf", return_value=paused):
                report = self.invoke("resume", "--config", str(self.file), "--authorize")
                self.assertEqual((report["exit_code"], report["reason"]), (3, code))
                self.assertIn("resume", report["message"])
                self.assertNotIn("No repitas", report["message"])

    def test_cli_parity_states_and_redaction(self):
        for mode, state, code in (("start", "DELIVERED", 0), ("status", "READY", 3),
                                  ("resume", "NOT_STARTED", 4), ("status", "BLOCKED", 5),
                                  ("status", "UNKNOWN", 6)):
            result = api.pipeline.DocumentOperationResult("delivery", state, reason="private snippet")
            if state == "DELIVERED":
                pdf = SimpleNamespace(pdf=self.home / "secret.pdf", size=51, sha256="a"*64, pages_reported=1,
                                      layout_warnings=("OVERFULL_HBOX",))
                compiled = SimpleNamespace(artifact=pdf, scientific_problems=("private snippet",))
                result = api.pipeline.DocumentOperationResult("delivery", state, compiled=compiled)
            with patch.object(api.pipeline, "run_configured_pdf", return_value=result) as operation:
                api.run_pdf(self.file, mode=mode, execution_authorized=mode != "status")
                expected = operation.call_args
                operation.reset_mock()
                flags = [] if mode == "status" else ["--authorize"]
                report = self.invoke(mode, "--config", str(self.file), *flags)
                operation.assert_called_once()
                if mode != "status":
                    self.assertTrue(callable(operation.call_args.kwargs.pop("pause_requested")))
                self.assertEqual(expected, operation.call_args)
                self.assertEqual((report["state"], report["exit_code"]), (state, code))
                self.assertNotIn("private snippet", str(report))
                self.assertNotIn("secret.pdf", str(report))
                if state == "DELIVERED":
                    self.assertEqual(report["layout_warnings"], ["OVERFULL_HBOX"])
                    self.assertEqual(report["artifact"]["sha256"], "a"*64)

    def test_cli_composition_reasons_are_closed(self):
        for detail, reason in (("compiler missing glyph", "MISSING_GLYPH"),
                               ("[R5-UNIT-001] unsupported active math token", "UNSUPPORTED_MATH"),
                               ("[R5-EXTRACT-001] invalid or oversized visual", "VISUAL_DIMENSIONS"),
                               ("[R5-EXTRACT-001] uniform visual asset", "UNIFORM_VISUAL"),
                               ("[R5-EXTRACT-001] unreadable visual asset", "UNREADABLE_VISUAL"),
                               ("[R5-EXTRACT-001] uniform visual asset private", "SEE_LOCAL_EVIDENCE"),
                               ("[R5-UNIT-001] visual reference mismatch", "VISUAL_REFERENCE_MISMATCH"),
                               ("[R5-UNIT-001] visual parent mismatch", "VISUAL_PARENT_MISMATCH"),
                               ("compiler missing glyph private", "SEE_LOCAL_EVIDENCE")):
            result = api.pipeline.DocumentOperationResult("compilation", "BLOCKED", reason=detail)
            with patch.object(api, "run_pdf", return_value=result):
                row = self.invoke("status", "--config", str(self.file))
            self.assertEqual((row["exit_code"], row["reason"]), (5, reason))
            self.assertNotIn("private", str(row))

    def test_math_location_is_closed_and_one_based(self):
        detail = "[R5-UNIT-001] ambiguous mathematical expression at /pages/6/blocks/14"
        for suffix in ("", "/content/2", " private", "/content/private"):
            result = api.pipeline.DocumentOperationResult("capture", "BLOCKED", reason=detail + suffix)
            with patch.object(api, "run_pdf", return_value=result):
                row = self.invoke("status", "--config", str(self.file))
            self.assertEqual(row["exit_code"], 5)
            self.assertNotIn("private", str(row))
            if "private" in suffix:
                self.assertEqual(row["reason"], "SEE_LOCAL_EVIDENCE")
            else:
                self.assertEqual(row["reason"], "AMBIGUOUS_MATH")
                self.assertIn("página 7, bloque 15", row["message"])

    def test_cli_block_location_without_native_payload(self):
        for kind, reason in (("code", "UNSUPPORTED_CODE_BLOCK"), ("private", "UNSUPPORTED_BLOCK")):
            result = api.pipeline.DocumentOperationResult(
                "capture", "BLOCKED", reason=f"[R5-EXTRACT-001] unsupported block type {kind} at /pages/1/blocks/2")
            with patch.object(api, "run_pdf", return_value=result):
                row = self.invoke("status", "--config", str(self.file))
            self.assertEqual((row["exit_code"], row["reason"]), (5, reason))
            self.assertIn("página 2, bloque 3", row["message"])
            self.assertNotIn("private", str(row))

    def test_cli_inspection_and_rejections(self):
        with patch.object(api.pipeline, "run_configured_pdf") as operation:
            config = ["--config", str(self.file)]
            self.assertEqual(self.invoke("profiles")["checks"]["translation"], "UNCHECKED")
            self.assertEqual(self.invoke("profiles", *config)["checks"]["translation"], "PRESENT")
            (self.home / "bin/llama-server.exe").unlink()
            report = self.invoke("doctor", *config)
            self.assertEqual(report["checks"]["translation"], "MISSING")
            self.assertEqual(report["eligibility"], "UNVERIFIED")
            self.assertEqual(report["exit_code"], 1)
            for args in (["start", *config], ["resume", *config], ["status", *config, "--authorize"],
                         ["status", *config, *config], ["start", *config, "--auth"],
                         ["start", *config, "--authorize"], ["doctor", "--config", "missing.toml"]):
                self.assertEqual(self.invoke(*args)["exit_code"], 2)
            with patch.object(api.host, "require_host", side_effect=RuntimeError("host")):
                self.assertEqual(self.invoke("start", *config, "--authorize")["exit_code"], 2)
            operation.assert_not_called()
            self.assertFalse((self.home / "work").exists())

    def test_second_terminal_refused_and_gate_released(self):
        command = [sys.executable, "-B", "-m", "apps.bootstrap.local_cli", "status",
                   "--config", str(self.home / "absent.toml"), "--json"]
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))

        def probe():
            child = subprocess.run(command, env=env, capture_output=True, timeout=20, check=False)
            self.assertFalse(child.stderr, child.stderr)
            return json.loads(child.stdout)["error"]

        def during(*args, **kwargs):
            self.assertEqual(probe(), "BUSY")
            raise RuntimeError("synthetic failure")

        with patch.object(api.pipeline, "run_configured_pdf", side_effect=during):
            with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
                api.run_pdf(self.file, mode="status")
        self.assertEqual(probe(), "INPUT")
