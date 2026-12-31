"""Build from committed blobs at the repository root. Run the ZIP to install offline."""
import argparse
import base64
import hashlib
import csv
import io
import stat
from pathlib import PureWindowsPath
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


WHEELS = {
    "lark-1.3.1-py3-none-any.whl": "c629b661023a014c37da873b4ff58a817398d12635d3bbb2c5a03be7fe5d1e12",
    "pypdfium2-5.15.2-py3-none-win_amd64.whl": "74d1bace34fb01c660d0b64344d5a4b7d276942b7c6623c88ab59ea21c5acfbd",
}
_RELEASE = r"[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{12}"


def launcher(name: str) -> bytes:
    if not re.fullmatch(_RELEASE, name):
        raise ValueError("invalid release")
    return LAUNCHER.replace(b"launch.py", f"releases\\{name}\\launch.py".encode("ascii"))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _wheel(name: str, raw: bytes) -> dict[str, bytes]:
    """Only pinned pure-layout wheels. Include native DLL, metadata and all notices."""
    if _sha(raw) != WHEELS[name]:
        raise ValueError("wheel digest mismatch: " + name)
    project, version, *_ = name.split("-")
    record = f"{project}-{version}.dist-info/RECORD"
    with ZipFile(io.BytesIO(raw)) as z:
        names = [p for p in z.namelist() if not p.endswith("/")]
        if len(names) != len(set(names)):
            raise ValueError("duplicate wheel entry")
        files = {p: z.read(p) for p in names}
    rows = list(csv.reader(io.StringIO(files[record].decode("utf-8"))))
    if len(rows) != len(files) or {row[0] for row in rows} != set(files):
        raise ValueError("incomplete wheel RECORD")
    for path, pin, size in rows:
        if path == record:
            continue
        data = files[path]
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        if pin != "sha256=" + digest or size != str(len(data)):
            raise ValueError("wheel RECORD mismatch: " + path)
    if project == "lark":
        # Keep the 19C source/grammar/license inventory in addition to the wheel pin.
        selected = {p: _sha(b) for p, b in files.items()
                    if (p.startswith("lark/") and p.endswith((".py", ".lark")))
                    or p.endswith("/LICENSE")}
        if _sha(json.dumps(selected, sort_keys=True).encode()) != (
                "710924864983162cea470bd3a49ff04b3832387fd9bf3137634bbb0625e7bb69"):
            raise ValueError("incompatible Lark inventory")
    return files


def _inventory(files: dict[str, bytes]) -> dict[str, str]:
    seen = set()
    for path in files:
        if (path.casefold() in seen or any(
                part in ("", ".", "..") or part.endswith((" ", ".")) or
                PureWindowsPath(part).is_reserved() or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                for part in path.split("/"))):
            raise ValueError("unsafe or colliding Windows path")
        seen.add(path.casefold())
    return {p: _sha(b) for p, b in files.items()}


def _manifest(revision, version, files, installer):
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("invalid commit")
    name = version + "-" + revision[:12]
    launcher(name)
    return json.dumps({"schema_version": 2, "release": name, "revision": revision,
                       "wheels": WHEELS, "installer_sha256": _sha(installer),
                       "files": _inventory(files)}, sort_keys=True).encode()


def _expand(parts):
    files = {p: parts[p] for p in [*SOURCES, "launch.py", "translator.cmd"]}
    for name in WHEELS:
        dependency = _wheel(name, parts[name])
        if files.keys() & dependency.keys():
            raise ValueError("dependency overlaps application")
        files.update(dependency)
    return files


def package(output, revision, blob, wheels: Path):
    version = tomllib.loads(blob("pyproject.toml").decode())["project"]["version"]
    parts = {p: blob(p) for p in SOURCES}
    parts.update({name: (wheels / name).read_bytes() for name in WHEELS})
    parts.update({"translator.cmd": LAUNCHER, "launch.py": ENTRY, "__main__.py": blob("tools/windows_dev.py")})
    parts["release.json"] = _manifest(revision, version, _expand(parts), parts["__main__.py"])
    with ZipFile(output, "x") as archive:
        for name, data in sorted(parts.items()):
            entry = ZipInfo(name)
            entry.create_system = 0
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def build(output: Path, wheels: Path):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    def blob(path):
        return subprocess.check_output(["git", "cat-file", "blob", revision + ":" + path])

    if Path(__file__).read_bytes().replace(b"\r\n", b"\n") != blob("tools/windows_dev.py"):
        raise ValueError("build with the committed script")
    package(output, revision, blob, wheels)
    return {"revision": revision, "sha256": _sha(output.read_bytes()), "bytes": output.stat().st_size}


def payload(archive: ZipFile) -> tuple[str, dict[str, bytes]]:
    expected = [*SOURCES, *WHEELS, "translator.cmd", "launch.py", "__main__.py", "release.json"]
    if sorted(archive.namelist()) != sorted(expected):
        raise ValueError("incompatible inventory: use the target release's own package")
    raw = archive.read("release.json")
    info = json.loads(raw)
    name = info["release"]
    launcher(name)
    parts = {p: archive.read(p) for p in expected}
    files = _expand(parts)
    if (files["translator.cmd"] != LAUNCHER or files["launch.py"] != ENTRY or
            raw != _manifest(info["revision"], name.split("-")[0], files, parts["__main__.py"])):
        raise ValueError("release digest mismatch")
    files["release.json"] = raw
    return name, files


def _plain(path: Path):
    s = path.lstat()
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("linked path: " + path.name)
    if not stat.S_ISDIR(s.st_mode) and (not stat.S_ISREG(s.st_mode) or s.st_nlink != 1):
        raise ValueError("unexpected file type or hard link")
    return s


def _root(root: Path):
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("absolute installation root required")
    for item in (*reversed(root.parents), root):
        if os.path.lexists(item):
            _plain(item)


def _verify(app: Path, files: dict[str, bytes]):
    _plain(app)
    directories = {parent for p in files for parent in Path(p).parents if parent != Path(".")}
    pending = [app]
    found = set()
    while pending:
        for item in pending.pop().iterdir():
            rel = item.relative_to(app)
            if stat.S_ISDIR(_plain(item).st_mode):
                if rel not in directories:
                    raise ValueError("installed inventory differs")
                pending.append(item)
            else:
                path = rel.as_posix()
                if path not in files or item.read_bytes() != files[path]:
                    raise ValueError("installed bytes differ: " + path)
                found.add(path)
    if found != files.keys():
        raise ValueError("installed inventory differs")


def install(root: Path, name: str, files: dict[str, bytes]) -> Path:
    launcher(name)
    _inventory(files)
    _root(root)
    dest = root / name
    if os.path.lexists(dest):
        raise FileExistsError(dest)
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
                        "from core.chunking.prose_math import parse; parse('f(g(x))'); "
                        "sys.exit(local_api._pdfium() != 'PRESENT')", str(stage)], check=True)
        _verify(stage, files)
        if os.path.lexists(dest):
            raise FileExistsError(dest)
        stage.rename(dest)
    return dest


def _active(root: Path) -> str | None:
    target = root.parent / "translator.cmd"
    if not os.path.lexists(target):
        return None
    _plain(target)
    raw = target.read_bytes()
    match = re.search(_RELEASE, raw.decode("ascii"))
    if not match or raw != launcher(match.group()):
        raise ValueError("unknown launcher")
    return match.group()


def _sizes(folder: Path) -> int:
    total = 0
    pending = [folder]
    _plain(folder)
    while pending:
        for item in pending.pop().iterdir():
            s = _plain(item)
            if stat.S_ISDIR(s.st_mode):
                pending.append(item)
            else:
                total += s.st_size
    return total


def inventory(root: Path) -> dict:
    """Discovery only. A directory name never authorizes activation or deletion."""
    _root(root)
    versions = {}
    if root.exists():
        for folder in sorted(root.iterdir()):
            if re.fullmatch(_RELEASE, folder.name) or folder.name.startswith(".retiring-"):
                versions[folder.name] = _sizes(folder)
    return {"active": _active(root), "logical_bytes": versions, "verified": False}


def machine_config(api, config: Path) -> bytes:
    """Use resolved absolute paths. Never export job data or permissions."""
    resolved, _, vocab, *_ = api._resolve(config, None)
    ex = resolved.extraction.resources
    tr = resolved.translation.resources

    def quote(value):
        return json.dumps(str(value), ensure_ascii=False)

    data = f"""schema_version = 1
vocabulary = {quote(vocab)}
compiler = {quote(resolved.compiler)}

[extraction]
profile = {quote(resolved.extraction.profile)}
venv = {quote(ex.venv)}
model_root = {quote(ex.model_root)}
preventive_seconds = {ex.preventive_seconds}

[translation]
profile = {quote(api._TRANSLATION)}
binroot = {quote(tr.binroot)}
model = {quote(tr.model)}
runtime_manifest = {quote(tr.runtime_manifest)}
"""
    tomllib.loads(data)
    return data.encode("utf-8")


def _remove(root, app, files, active):
    # Quarantine by rename. Never use recursive deletion on an installed tree.
    target = root.parent / "translator.cmd"
    retired = root / (".retiring-" + app.name)
    if os.path.lexists(retired):
        raise ValueError("previous retirement incomplete")
    # Detach first. A crash cannot leave the launcher pointing at a missing tree.
    if active:
        target.unlink()
    try:
        app.rename(retired)
    except OSError as exc:
        if active:
            raise RuntimeError("detached; verify release before activating again") from exc
        raise
    try:
        _verify(retired, files)
        directories = set()
        for path in files:
            item = retired / path
            directories.update(retired / p for p in Path(path).parents)
            # External writers are outside _process_gate: validate again at the last boundary.
            for folder in item.parents:
                if folder == root:
                    break
                if not stat.S_ISDIR(_plain(folder).st_mode):
                    raise ValueError("retiring directory changed: " + path)
            _plain(item)
            if item.read_bytes() != files[path]:
                raise ValueError("retiring bytes differ: " + path)
            item.unlink()
        for directory in sorted(directories, key=lambda p: -len(p.parts)):
            directory.rmdir()
    except (OSError, ValueError) as exc:
        raise RuntimeError("retirement incomplete, preserve " + retired.name) from exc


def maintain(root: Path, name: str, files: dict[str, bytes], action: str, *,
             previous: str | None = None, config: Path | None = None,
             confirm: str | None = None) -> dict:
    """One invocation per isolated process, using payload() from the trusted target."""
    launcher(name)
    _root(root)
    app = root / name
    _verify(app, files)
    result = {"action": action, "release": name, "logical_bytes": sum(map(len, files.values()))}
    if action == "verify":
        return {**result, "verified": True, "active": _active(root)}
    if action not in ("activate", "configure", "retire", "uninstall"):
        raise ValueError("unknown maintenance action")
    # Reuse the operation gate of the verified application without writing bytecode.
    previous_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(app))
    try:
        from apps.bootstrap import local_api
    finally:
        sys.path.pop(0)
        sys.dont_write_bytecode = previous_flag
    with local_api._process_gate():
        _verify(app, files)
        active = _active(root)
        target = root.parent / "translator.cmd"
        if action == "activate":
            if active != previous:
                raise ValueError("active release changed or unknown launcher")
            with TemporaryDirectory(dir=target.parent) as tmp:
                candidate = Path(tmp) / target.name
                candidate.write_bytes(launcher(name))
                os.replace(candidate, target)
        elif action == "configure":
            if config is None or active != name:
                raise ValueError("use the active package and an explicit configuration")
            data = machine_config(local_api, config)
            output = root.parent / "equipo.toml"
            with TemporaryDirectory(dir=output.parent) as tmp:
                staged = Path(tmp) / output.name
                staged.write_bytes(data)
                os.link(staged, output)
            result["configuration"] = str(output)
        else:
            if (action == "uninstall") != (active == name):
                raise ValueError("use uninstall only for the active version")
            if action == "retire" and active:
                _plain(root / active)
                _plain(root / active / "launch.py")
            if confirm is None:
                return {**result, "preview": True, "active": active,
                        "warning": "Jobs may require this version. Keep its original package."}
            if confirm != name:
                raise ValueError("confirmation must match target release")
            _remove(root, app, files, active == name)
            result["preview"] = False
        return {**result, "active": _active(root)}


def main(argv, program: Path) -> int:
    parser = argparse.ArgumentParser()
    if program.suffix == ".py":
        parser.add_argument("--build", type=Path, required=True)
        parser.add_argument("--wheels", type=Path, required=True)
        args = parser.parse_args(argv)
        result = build(args.build, args.wheels)
    else:
        actions = parser.add_subparsers(dest="action", required=True)
        for action in ("list", "install", "verify"):
            actions.add_parser(action)
        actions.add_parser("activate").add_argument("--from-release", dest="previous")
        actions.add_parser("configure").add_argument("--config", type=Path, required=True)
        for action in ("retire", "uninstall"):
            actions.add_parser(action).add_argument("--confirm-release", dest="confirm")
        args = vars(parser.parse_args(argv))
        action = args.pop("action")
        if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
            raise ValueError("use py -3.11 -I -S -B")
        if os.name != "nt" or sys.version_info[:3] != (3, 11, 9) or sys.maxsize <= 2**32:
            raise ValueError("Windows x64 Python 3.11.9 required")
        root = Path(os.environ["LOCALAPPDATA"]) / "Traductor" / "releases"
        if action == "list":
            result = inventory(root)
        else:
            with ZipFile(program) as z:
                name, files = payload(z)
            if action == "install":
                result = {"installed": str(install(root, name, files))}
            else:
                result = maintain(root, name, files, action, **args)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:], Path(sys.argv[0])))
    except Exception as error:
        print(json.dumps({"error": type(error).__name__, "message": str(error)}), file=sys.stderr)
        raise SystemExit(1)
