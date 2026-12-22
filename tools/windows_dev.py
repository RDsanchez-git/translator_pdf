"""Build from committed blobs at the repository root. Run the ZIP to install offline."""
import argparse
import base64
import hashlib
from importlib import metadata
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

# Local CLI/API closure including supervised scripts. MinerU imports its own SDK.
SOURCES = """
apps/bootstrap/__init__.py
apps/bootstrap/document_pipeline.py
apps/bootstrap/extraction_config.py
apps/bootstrap/local_api.py
apps/bootstrap/local_cli.py
apps/bootstrap/provider_factory.py
apps/bootstrap/translation_config.py
apps/bootstrap/translation_factory.py
apps/document_compilation.py
apps/document_coverage.py
apps/document_extraction.py
apps/document_reconstruction.py
apps/document_translation.py
apps/lab/r5_t2_effect.py
apps/lab/r5_t2_preparation.py
apps/lab/r5_t2_session.py
apps/lab/r5_t2_snapshot.py
apps/lab/r5_t2_supervision.py
core/chunking/__init__.py
core/chunking/document_preparation.py
core/chunking/protected_unit.py
core/chunking/prose_math.py
core/chunking/translation_quality.py
core/compiler/rendering/document_latex.py
core/compiler/rendering/latex_text.py
core/extraction/coverage.py
core/extraction/document_evidence.py
core/extraction/text_coverage.py
infra/adapters/__init__.py
infra/adapters/index_translate_runtime.py
infra/adapters/index_translate_server.py
infra/adapters/index_translate_unit.py
infra/adapters/index_translate_vocabulary.py
infra/adapters/miktex_compiler.py
infra/adapters/mineru_capture.py
infra/adapters/mineru_execution.py
infra/adapters/mineru_host.py
infra/adapters/mineru_middle.py
infra/adapters/mineru_native.py
infra/adapters/pdfium_coverage.py
infra/adapters/r5_t2_transport.py
""".split()
LAUNCHER = b'@echo off\r\nsetlocal DisableDelayedExpansion\r\npy -3.11 -I -S -B "%~dp0launch.py" %*\r\nexit /b %errorlevel%\r\n'
ENTRY = b"""import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from apps.bootstrap.local_cli import main
raise SystemExit(main())
"""


def build(output: Path) -> None:
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    def blob(path):
        return subprocess.check_output(["git", "cat-file", "blob", revision + ":" + path])

    if Path(__file__).read_bytes().replace(b"\r\n", b"\n") != blob("tools/windows_dev.py"):
        raise ValueError("build with the committed script")
    package(output, revision, blob)


# Lark 1.3.1 wheel, Python sources, grammar resources and license only.
_LARK = "710924864983162cea470bd3a49ff04b3832387fd9bf3137634bbb0625e7bb69"


def _check_lark(pins):
    if hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() != _LARK:
        raise ValueError("incompatible Lark inventory")


def package(output, revision, blob):
    version = tomllib.loads(blob("pyproject.toml").decode())["project"]["version"]
    files = {p: blob(p) for p in SOURCES}
    dist = metadata.distribution("lark")
    dependency = {item.as_posix(): dist.locate_file(item).read_bytes() for item in dist.files or ()
                  if (item.parts[0] == "lark" and item.suffix in (".py", ".lark")) or item.name == "LICENSE"}
    _check_lark({p: hashlib.sha256(b).hexdigest() for p, b in dependency.items()})
    files.update(dependency)
    files.update({"translator.cmd": LAUNCHER, "launch.py": ENTRY})
    info = {"release": version + "-" + revision[:12],
            "files": {p: hashlib.sha256(b).hexdigest() for p, b in files.items()}}
    files["release.json"] = json.dumps(info, sort_keys=True).encode()
    files["__main__.py"] = blob("tools/windows_dev.py")
    with ZipFile(output, "x") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


def pdfium(site: Path) -> dict[str, bytes]:
    # Copy only files recorded by this distribution, never .pth or the entire venv.
    matches = list(metadata.distributions(name="pypdfium2", path=[str(site)]))
    if len(matches) != 1 or matches[0].version != "5.15.2":
        raise ValueError("expected one pypdfium2 5.15.2")
    files = {}
    for item in matches[0].files or ():
        if not item.parts or item.parts[0] not in {
                "pypdfium2", "pypdfium2_cfg", "pypdfium2_raw", "pypdfium2-5.15.2.dist-info"}:
            continue
        if ".." in item.parts or ":" in str(item) or "\\" in str(item):
            raise ValueError("invalid RECORD path")
        if "__pycache__" in item.parts or item.suffix == ".pyc":
            continue
        if item.parts[0].endswith(".dist-info") and item.name in {
                "INSTALLER", "REQUESTED", "RECORD", "direct_url.json", "uv_cache.json"}:
            continue
        source = site.joinpath(*item.parts).resolve(strict=True)
        if not source.is_relative_to(site.resolve()):
            raise ValueError("PDFium file outside environment")
        data = source.read_bytes()
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        if not item.hash or item.hash.mode != "sha256" or item.hash.value != digest:
            raise ValueError("PDFium RECORD mismatch")
        files[str(item)] = data
    return files


def payload(archive: ZipFile, site: Path) -> tuple[str, dict[str, bytes]]:
    raw = archive.read("release.json")
    info = json.loads(raw)
    name = info["release"]
    launcher(name)  # Validate before using the release as a directory name.
    files = {"release.json": raw}
    expected = [*SOURCES, "translator.cmd", "launch.py"]
    dependency = {p: pin for p, pin in info["files"].items() if p.startswith(("lark/", "lark-"))}
    _check_lark(dependency)
    expected.extend(dependency)
    if set(info["files"]) != set(expected):
        raise ValueError("incompatible inventory: use the target release's activator")
    for path in expected:
        data = archive.read(path)
        if hashlib.sha256(data).hexdigest() != info["files"][path]:
            raise ValueError("release digest mismatch: " + path)
        files[path] = data
    files.update(pdfium(site))
    return name, files


def launcher(name: str) -> bytes:
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{12}", name):
        raise ValueError("invalid release")
    return LAUNCHER.replace(b"launch.py", f"releases\\{name}\\launch.py".encode("ascii"))


def activate(archive: ZipFile, site: Path, root: Path, previous: str | None) -> Path:
    """Select an installed release against its trusted original ZIP, including rollback."""
    name, files = payload(archive, site)
    app = root / name
    target = root.parent / "translator.cmd"
    expected = launcher(previous) if previous else None
    actual = {p.relative_to(app).as_posix() for p in app.rglob("*") if p.is_file()}
    if actual != set(files):
        raise ValueError("installed inventory differs")
    for path, data in files.items():
        item = app / path
        if item.resolve() != item.absolute() or item.read_bytes() != data:
            raise ValueError("installed bytes differ: " + path)

    # One isolated CLI process per change. Reuse the operation gate of the verified app.
    previous_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(app))
    try:
        from apps.bootstrap.local_api import _process_gate
    finally:
        sys.path.pop(0)
        sys.dont_write_bytecode = previous_flag
    with _process_gate():
        if target.is_symlink() or (target.read_bytes() if target.exists() else None) != expected:
            raise ValueError("active release changed or unknown launcher")
        with TemporaryDirectory(dir=target.parent) as tmp:
            candidate = Path(tmp) / target.name
            candidate.write_bytes(launcher(name))
            os.replace(candidate, target)
    return target


def install(archive: ZipFile, site: Path, root: Path) -> Path:
    name, files = payload(archive, site)
    dest = root / name
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "candidate"
        for path, data in files.items():
            target = stage / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); "
                        "import pypdfium2, pypdfium2.raw; "
                        "from apps.bootstrap import local_cli, local_api; "
                        "sys.exit(local_api._pdfium() != 'PRESENT')", str(stage)], check=True)
        if dest.exists():
            raise FileExistsError(dest)
        stage.rename(dest)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    if Path(sys.argv[0]).suffix == ".py":
        parser.add_argument("--build", type=Path, required=True)
        build(parser.parse_args().build)
    else:
        parser.add_argument("--pdfium-site", type=Path, required=True)
        parser.add_argument("--activate", type=Path, metavar="TRUSTED_ZIP")
        parser.add_argument("--from-release", help="required to replace an existing launcher")
        args = parser.parse_args()
        if args.from_release and not args.activate:
            parser.error("--from-release requires --activate")
        if os.name != "nt" or sys.version_info[:3] != (3, 11, 9) or sys.maxsize <= 2**32:
            parser.error("Windows x64 Python 3.11.9 required")
        root = Path(os.environ["LOCALAPPDATA"]) / "Traductor" / "releases"
        with ZipFile(args.activate or sys.argv[0]) as package:
            if args.activate:
                print(activate(package, args.pdfium_site, root, args.from_release))
            else:
                print(install(package, args.pdfium_site, root))
