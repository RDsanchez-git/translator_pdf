"""Offline packaging checks with synthetic PDFium metadata, without native execution."""
import base64
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import lark as lark_module
from unittest.mock import patch

import pytest

import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import windows_dev as dev

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[2]


class TestWindowsDev(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="release test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        lark, pdf = dev.WHEELS
        site = Path(lark_module.__file__).parent.parent
        self.make_wheel(lark, {p.relative_to(site).as_posix(): p.read_bytes() for p in
            [*(site / "lark").rglob("*.py"), *(site / "lark").rglob("*.lark"),
             site / "lark-1.3.1.dist-info/licenses/LICENSE"]})
        self.pdf = self.wheels / pdf
        self.make_wheel(pdf, {"pypdfium2/__init__.py": b"from pypdfium2_cfg import DEBUG_AUTOCLOSE",
                              "pypdfium2_cfg/__init__.py": b"DEBUG_AUTOCLOSE = False",
                              "pypdfium2/raw.py": b"import pypdfium2_raw",
                              "pypdfium2_raw/__init__.py": b"",
                              "pypdfium2-5.15.2.dist-info/METADATA": b"Name: pypdfium2\nVersion: 5.15.2\n"})
        self.enterContext(patch.dict(dev.WHEELS, {p.name: dev._sha(p.read_bytes())
                                                  for p in self.wheels.iterdir()}))
        self.archive = self.root / "app.zip"
        dev.package(self.archive, "a" * 40, lambda p: (ROOT / p).read_bytes(), self.wheels)

    def make_wheel(self, name, files):
        records = []
        record = "-".join(name.split("-")[:2]) + ".dist-info/RECORD"
        with ZipFile(self.wheels / name, "w") as z:
            for path, data in files.items():
                z.writestr(path, data)
                pin = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
                records.append(f"{path},sha256={pin},{len(data)}")
            z.writestr(record, "\n".join([*records, record + ",,"]))

    def test_install_cli_and_existing_version(self):
        from apps.lab import r5_t2_supervision as supervisor
        with ZipFile(self.archive) as z:
            app = dev.install(self.root, *dev.payload(z))
            with self.assertRaises(FileExistsError):
                dev.install(self.root, *dev.payload(z))
        self.assertFalse((app / "other.pth").exists())
        self.assertTrue((app / "lark-1.3.1.dist-info/licenses/LICENSE").is_file())
        subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); "
                        "from core.chunking.prose_math import parse; parse('f(g(x))')",
                        str(app)], cwd=self.root, check=True)
        for path in supervisor.CODE:
            self.assertEqual((app / path).read_bytes(), (ROOT / path).read_bytes())
        output = subprocess.check_output([sys.executable, "-I", "-S", "-B", app / "launch.py",
                                          "profiles", "--json"], cwd=self.root)
        self.assertEqual(json.loads(output)["exit_code"], 0)

    def test_reject_changed_dependency_and_producer(self):
        with ZipFile(self.pdf, "a") as z:
            z.writestr("pypdfium2/unrecorded.py", b"changed")
        with self.assertRaisesRegex(ValueError, "wheel digest"):
            dev._wheel(self.pdf.name, self.pdf.read_bytes())
        with patch.dict(dev.WHEELS, {self.pdf.name: dev._sha(self.pdf.read_bytes())}):
            with self.assertRaisesRegex(ValueError, "RECORD"):
                dev._wheel(self.pdf.name, self.pdf.read_bytes())
        altered = self.root / "altered.zip"
        with ZipFile(self.archive) as z, ZipFile(altered, "w") as out:
            for path in z.namelist():
                data = z.read(path)
                out.writestr(path, data.replace(b"\n", b"\r\n") if path.endswith("r5_t2_supervision.py") else data)
        with ZipFile(altered) as z, self.assertRaisesRegex(ValueError, "release digest"):
            dev.install(self.root, *dev.payload(z))
        self.assertFalse(list(self.root.glob("0.1.0-*")))

    def test_select_and_rollback_preserve_releases(self):
        from apps.bootstrap.local_api import BusyError, _process_gate
        root = self.root / "releases"
        update = self.root / "update.zip"
        dev.package(update, "b" * 40, lambda p: (ROOT / p).read_bytes(), self.wheels)
        with ZipFile(self.archive) as old, ZipFile(update) as new:
            a = dev.install(root, *dev.payload(old))
            b = dev.install(root, *dev.payload(new))
            cmd = root.parent / "translator.cmd"
            dev.maintain(root, *dev.payload(old), "activate", previous=None)
            baseline = cmd.read_bytes()
            with _process_gate(), self.assertRaises(BusyError):
                dev.maintain(root, *dev.payload(new), "activate", previous=a.name)
            with self.assertRaisesRegex(ValueError, "active release"):
                dev.maintain(root, *dev.payload(new), "activate", previous=b.name)
            self.assertEqual(cmd.read_bytes(), baseline)
            dev.maintain(root, *dev.payload(new), "activate", previous=a.name)
            self.assertIn(b.name.encode(), cmd.read_bytes())
            dev.maintain(root, *dev.payload(old), "activate", previous=b.name)
            self.assertEqual(cmd.read_bytes(), baseline)
            producer = b / "apps/lab/r5_t2_supervision.py"
            producer.write_bytes(producer.read_bytes().replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ValueError, "installed bytes"):
                dev.maintain(root, *dev.payload(new), "activate", previous=a.name)
            self.assertEqual(cmd.read_bytes(), baseline)

    def test_rollback_with_distinct_packaged_activators(self):
        root = self.root / "releases"
        update = self.root / "update.zip"
        extra = "apps/bootstrap/extra.py"

        def blob(path):
            if path == extra:
                return b"FEATURE = True\n"
            data = (ROOT / path).read_bytes()
            if path == "tools/windows_dev.py":
                anchor = b"apps/bootstrap/__init__.py"
                return data.replace(anchor, anchor + b"\n" + extra.encode(), 1)
            return data

        # Build B and execute both ZIPs' own functions, without invoking the Windows CLI.
        from unittest.mock import patch
        with patch.object(dev, "SOURCES", [*dev.SOURCES, extra]):
            dev.package(update, "b" * 40, blob, self.wheels)
        first = runpy.run_path(str(self.archive))
        second = runpy.run_path(str(update))
        for module in (first, second):
            module["WHEELS"].update(dev.WHEELS)
        with ZipFile(self.archive) as old, ZipFile(update) as new:
            a = first["install"](root, *first["payload"](old))
            b = second["install"](root, *second["payload"](new))
            self.assertFalse((a / extra).exists())
            self.assertEqual((b / extra).read_bytes(), blob(extra))
            cmd = root.parent / "translator.cmd"
            first["maintain"](root, *first["payload"](old), "activate", previous=None)
            before = cmd.read_bytes()
            with self.assertRaisesRegex(ValueError, "incompatible inventory"):
                first["payload"](new)
            self.assertEqual(cmd.read_bytes(), before)
            second["maintain"](root, *second["payload"](new), "activate", previous=a.name)
            with self.assertRaisesRegex(ValueError, "incompatible inventory"):
                second["payload"](old)
            self.assertEqual(cmd.read_bytes(), dev.launcher(b.name))
            first["maintain"](root, *first["payload"](old), "activate", previous=b.name)
            self.assertEqual(cmd.read_bytes(), before)
            (b / extra).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "installed bytes"):
                second["maintain"](root, *second["payload"](new), "activate", previous=a.name)
            self.assertEqual(cmd.read_bytes(), before)

    def test_reproducible_and_closed_inventory(self):
        duplicate = self.root / "repeat.zip"
        dev.package(duplicate, "a" * 40, lambda p: (ROOT / p).read_bytes(), self.wheels)
        self.assertEqual(duplicate.read_bytes(), self.archive.read_bytes())
        with ZipFile(duplicate, "a") as z:
            z.writestr("extra.pth", b"")
            with self.assertRaisesRegex(ValueError, "inventory"):
                dev.payload(z)
        with ZipFile(self.archive, "a") as z:
            with self.assertWarns(UserWarning):
                z.writestr("launch.py", b"")
            with self.assertRaisesRegex(ValueError, "inventory"):
                dev.payload(z)
        for path in ("../outside", "C:/bad", "LARK/test", "a\\b", "dir/CON", "tail."):
            with self.subTest(path=path), self.assertRaises(ValueError):
                dev._inventory({"lark/test": b"", path: b""})

    def test_retire_and_uninstall(self):
        from apps.bootstrap.local_api import _process_gate, BusyError
        root = self.root / "releases"
        update = self.root / "update.zip"
        dev.package(update, "b" * 40, lambda p: (ROOT / p).read_bytes(), self.wheels)
        with ZipFile(self.archive) as old, ZipFile(update) as new:
            a, b = dev.payload(old), dev.payload(new)
        dev.install(root, *a)
        dev.install(root, *b)
        dev.maintain(root, *a, "activate")
        dev.maintain(root, *b, "activate", previous=a[0])
        saved = [self.root / p for p in ("equipo.toml", "operation.json", "model.gguf", "paper.pdf")]
        for item in saved:
            item.write_bytes(b"keep")
        self.assertTrue(dev.maintain(root, *a, "retire")["preview"])
        with self.assertRaises(ValueError):
            dev.maintain(root, *b, "retire", confirm=b[0])
        with self.assertRaises(ValueError):
            dev.maintain(root, *a, "uninstall", confirm=a[0])
        with self.assertRaises(ValueError):
            dev.maintain(root, *a, "retire", confirm=b[0])
        with _process_gate(), self.assertRaises(BusyError):
            dev.maintain(root, *a, "retire", confirm=a[0])
        self.assertEqual(dev.inventory(root)["logical_bytes"][a[0]], sum(map(len, a[1].values())))
        self.assertEqual(dev.maintain(root, *a, "retire", confirm=a[0])["active"], b[0])
        self.assertFalse((root / a[0]).exists())
        self.assertTrue(dev.maintain(root, *b, "uninstall")["preview"])
        self.assertTrue(dev.maintain(root, *b, "verify")["verified"])
        self.assertIsNone(dev.maintain(root, *b, "uninstall", confirm=b[0])["active"])
        self.assertFalse(list(root.iterdir()))
        for item in saved:
            self.assertEqual(item.read_bytes(), b"keep")

    def test_foreign_content_and_links_block_removal(self):
        root = self.root / "releases"
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        app = dev.install(root, *release)
        dev.maintain(root, *release, "activate")
        cmd = root.parent / "translator.cmd"
        extra = app / "user-data"
        extra.mkdir()
        with self.assertRaises(ValueError):
            dev.maintain(root, *release, "uninstall", confirm=app.name)
        extra.rmdir()
        extra.hardlink_to(app / "launch.py")
        with self.assertRaises(ValueError):
            dev.maintain(root, *release, "uninstall", confirm=app.name)
        extra.unlink()
        cmd.write_bytes(b"foreign")
        with self.assertRaisesRegex(ValueError, "unknown launcher"):
            dev.maintain(root, *release, "uninstall", confirm=app.name)
        self.assertEqual(cmd.read_bytes(), b"foreign")
        self.assertTrue(app.is_dir())

    def test_configure_round_trip_without_authorization(self):
        from apps.bootstrap import local_api as api
        from tests.unit.test_r5_local_api import JOB
        root = self.root / "releases"
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        dev.install(root, *release)
        dev.maintain(root, *release, "activate")
        config = self.root / "trabajo.toml"
        config.write_text(JOB, encoding="utf-8")
        with patch.object(Path, "home", return_value=self.root):
            dev.maintain(root, *release, "configure", config=config)
            machine = self.root / "equipo.toml"
            data = machine.read_text(encoding="utf-8")
            self.assertNotIn("declarations", data)
            self.assertNotIn("in.pdf", data)
            with self.assertRaises(FileExistsError):
                dev.maintain(root, *release, "configure", config=config)
            split = self.root / "split.toml"
            split.write_text('resources = "equipo.toml"\n' + JOB.split("[extraction]")[0]
                             .replace('compiler = "tex/pdflatex.exe"', '')
                             .replace('vocabulary = "vocab.json"', '') +
                             "[rendering]" + JOB.split("[rendering]")[1], encoding="utf-8")
            self.assertEqual(api._resolve(config, None), api._resolve(split, None))

    def test_maintenance_from_isolated_archive_and_failure_before_switch(self):
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        root = self.root / "releases"
        app = dev.install(root, *release)
        with patch.object(dev.os, "replace", side_effect=PermissionError), self.assertRaises(PermissionError):
            dev.maintain(root, *release, "activate")
        self.assertIsNone(dev.inventory(root)["active"])
        # Run the actual archive code in a fresh interpreter, with synthetic wheel identities.
        probe = """
import json, runpy, sys
from pathlib import Path
from zipfile import ZipFile
sys.path.insert(0, sys.argv[1])
module = runpy.run_path(sys.argv[1])
module['WHEELS'].update(json.loads(sys.argv[3]))
with ZipFile(sys.argv[1]) as z:
    name, files = module['payload'](z)
root = Path(sys.argv[2])
print(json.dumps(module['maintain'](root, name, files, 'activate')))
assert Path(sys.modules['apps.bootstrap.local_api'].__file__).is_relative_to(root / name)
"""
        result = subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c", probe,
                                          self.archive, root, json.dumps(dev.WHEELS)], cwd=self.root)
        self.assertEqual(json.loads(result)["active"], app.name)
        with patch.object(Path, "rename", side_effect=PermissionError), self.assertRaisesRegex(
                RuntimeError, "detached"):
            dev.maintain(root, *release, "uninstall", confirm=app.name)
        self.assertIsNone(dev.inventory(root)["active"])
        self.assertTrue(dev.maintain(root, *release, "verify")["verified"])

    def test_install_failure_does_not_publish(self):
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        root = self.root / "releases"
        with patch.object(subprocess, "run", side_effect=OSError), self.assertRaises(OSError):
            dev.install(root, *release)
        self.assertEqual(list(root.iterdir()), [])

    def test_partial_retirement_preserves_unexpected_file(self):
        root = self.root / "releases"
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        app = dev.install(root, *release)
        original = Path.rename

        def interrupted(folder, target):
            original(folder, target)
            (target / "unrelated").write_bytes(b"keep")

        with patch.object(Path, "rename", interrupted), self.assertRaisesRegex(RuntimeError, "incomplete"):
            dev.maintain(root, *release, "retire", confirm=app.name)
        retired = ".retiring-" + app.name
        self.assertEqual((root / retired / "unrelated").read_bytes(), b"keep")
        self.assertIn(retired, dev.inventory(root)["logical_bytes"])

    def test_changed_file_after_retirement_verification_is_preserved(self):
        # F153-01: a non-cooperative writer acts after the quarantine's full scan.
        for action in ("retire", "uninstall"):
            with self.subTest(action=action):
                root = self.root / action / "releases"
                with ZipFile(self.archive) as z:
                    release = dev.payload(z)
                app = dev.install(root, *release)
                if action == "uninstall":
                    dev.maintain(root, *release, "activate")
                changed = next(iter(release[1]))
                original_verify = dev._verify
                injected = []

                def after_full_check(folder, expected):
                    original_verify(folder, expected)
                    if folder.name.startswith(".retiring-") and not injected:
                        (folder / changed).write_bytes(b"changed outside the maintenance gate")
                        injected.append(True)

                with patch.object(dev, "_verify", side_effect=after_full_check):
                    with self.assertRaisesRegex(RuntimeError, "retirement incomplete"):
                        dev.maintain(root, *release, action, confirm=app.name)

                retired = root / (".retiring-" + app.name)
                self.assertEqual(injected, [True])
                self.assertEqual((retired / changed).read_bytes(),
                                 b"changed outside the maintenance gate")
                self.assertEqual((retired / "launch.py").read_bytes(),
                                 release[1]["launch.py"])
                self.assertIn(retired.name, dev.inventory(root)["logical_bytes"])
                if action == "uninstall":
                    self.assertIsNone(dev.inventory(root)["active"])

    def test_linked_directory_after_verification_is_not_traversed(self):
        root = self.root / "releases"
        with ZipFile(self.archive) as z:
            release = dev.payload(z)
        app = dev.install(root, *release)
        original_verify = dev._verify
        altered = []
        external = self.root / "outside"
        external.mkdir()

        def substitute_parent(folder, expected):
            original_verify(folder, expected)
            if folder.name.startswith(".retiring-") and not altered:
                protected = folder / "apps"
                parked = folder / "apps.parked"
                protected.rename(parked)
                try:
                    protected.symlink_to(external, target_is_directory=True)
                except (OSError, NotImplementedError):
                    parked.rename(protected)
                    raise unittest.SkipTest("directory symlink creation unavailable")
                altered.append(True)

        with patch.object(dev, "_verify", side_effect=substitute_parent):
            with self.assertRaisesRegex(RuntimeError, "retirement incomplete"):
                dev.maintain(root, *release, "retire", confirm=app.name)
        retired = root / (".retiring-" + app.name)
        self.assertEqual(altered, [True])
        self.assertTrue((retired / "apps").is_symlink())
        self.assertTrue((retired / "apps.parked").is_dir())
        self.assertEqual(list(external.iterdir()), [])
