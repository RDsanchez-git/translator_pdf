"""Offline packaging checks with synthetic PDFium metadata, without native execution."""
import base64
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from tools import windows_dev as dev

ROOT = Path(__file__).resolve().parents[2]


class TestWindowsDev(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="release test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / "site"
        dist = self.site / "pypdfium2-5.15.2.dist-info"
        dist.mkdir(parents=True)
        records = []
        for name, data in [("pypdfium2/__init__.py", b"from pypdfium2_cfg import DEBUG_AUTOCLOSE"),
                           ("pypdfium2_cfg/__init__.py", b"DEBUG_AUTOCLOSE = False"),
                           ("pypdfium2/raw.py", b"import pypdfium2_raw"),
                           ("pypdfium2_raw/__init__.py", b""),
                           (dist.name + "/METADATA", b"Name: pypdfium2\nVersion: 5.15.2\n")]:
            path = self.site / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            pin = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            records.append(f"{name},sha256={pin},{len(data)}")
        (dist / "RECORD").write_text("\n".join(records))
        (self.site / "other.pth").write_text("not part of this distribution")
        self.archive = self.root / "app.zip"
        dev.package(self.archive, "a" * 40, lambda p: (ROOT / p).read_bytes())

    def test_install_cli_and_existing_version(self):
        from apps.lab import r5_t2_supervision as supervisor
        with ZipFile(self.archive) as z:
            app = dev.install(z, self.site, self.root)
            with self.assertRaises(FileExistsError):
                dev.install(z, self.site, self.root)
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
        (self.site / "pypdfium2/raw.py").write_bytes(b"changed")
        with ZipFile(self.archive) as z, self.assertRaisesRegex(ValueError, "RECORD"):
            dev.install(z, self.site, self.root)
        altered = self.root / "altered.zip"
        with ZipFile(self.archive) as z, ZipFile(altered, "w") as out:
            for path in z.namelist():
                data = z.read(path)
                out.writestr(path, data.replace(b"\n", b"\r\n") if path.endswith("r5_t2_supervision.py") else data)
        with ZipFile(altered) as z, self.assertRaisesRegex(ValueError, "release digest"):
            dev.install(z, self.site, self.root)
        self.assertFalse(list(self.root.glob("0.1.0-*")))

    def test_select_and_rollback_preserve_releases(self):
        from apps.bootstrap.local_api import BusyError, _process_gate
        root = self.root / "releases"
        update = self.root / "update.zip"
        dev.package(update, "b" * 40, lambda p: (ROOT / p).read_bytes())
        with ZipFile(self.archive) as old, ZipFile(update) as new:
            a = dev.install(old, self.site, root)
            b = dev.install(new, self.site, root)
            cmd = dev.activate(old, self.site, root, None)
            baseline = cmd.read_bytes()
            with _process_gate(), self.assertRaises(BusyError):
                dev.activate(new, self.site, root, a.name)
            with self.assertRaisesRegex(ValueError, "active release"):
                dev.activate(new, self.site, root, b.name)
            self.assertEqual(cmd.read_bytes(), baseline)
            dev.activate(new, self.site, root, a.name)
            self.assertIn(b.name.encode(), cmd.read_bytes())
            dev.activate(old, self.site, root, b.name)
            self.assertEqual(cmd.read_bytes(), baseline)
            producer = b / "apps/lab/r5_t2_supervision.py"
            producer.write_bytes(producer.read_bytes().replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ValueError, "installed bytes"):
                dev.activate(new, self.site, root, a.name)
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
            dev.package(update, "b" * 40, blob)
        first = runpy.run_path(str(self.archive))
        second = runpy.run_path(str(update))
        with ZipFile(self.archive) as old, ZipFile(update) as new:
            a = first["install"](old, self.site, root)
            b = second["install"](new, self.site, root)
            self.assertFalse((a / extra).exists())
            self.assertEqual((b / extra).read_bytes(), blob(extra))
            cmd = first["activate"](old, self.site, root, None)
            before = cmd.read_bytes()
            with self.assertRaisesRegex(ValueError, "incompatible inventory"):
                first["activate"](new, self.site, root, a.name)
            self.assertEqual(cmd.read_bytes(), before)
            second["activate"](new, self.site, root, a.name)
            with self.assertRaisesRegex(ValueError, "incompatible inventory"):
                second["activate"](old, self.site, root, b.name)
            self.assertEqual(cmd.read_bytes(), dev.launcher(b.name))
            first["activate"](old, self.site, root, b.name)
            self.assertEqual(cmd.read_bytes(), before)
            (b / extra).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "installed bytes"):
                second["activate"](new, self.site, root, a.name)
            self.assertEqual(cmd.read_bytes(), before)
