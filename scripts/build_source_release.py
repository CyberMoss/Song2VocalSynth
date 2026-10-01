"""Audit and package a source-only preview, without local history or user data."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

if __package__:
    from ._bootstrap import ROOT
else:
    from _bootstrap import ROOT

from app import __version__

ROOT_FILES = {
    ".gitignore", ".gitattributes", "README.md", "LICENSE", "NOTICE", "MODEL_TERMS.md",
    "THIRD_PARTY_NOTICES.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md",
    "package.json", "config.example.json", "setup.bat", "setup_full.bat", "start.bat",
    "requirements.txt", "requirements-alignment.txt",
    "requirements-separation.txt", "requirements-separation-gpu.txt",
}
PUBLIC_DIRECTORIES = {"app", "scripts", "docs", "licenses", ".github"}
FORBIDDEN_PARTS = {".git", ".venv", ".cache", "__pycache__", "models", "outputs", "references", "tools", "test", "tests", "self_test_report.md", "dist", "node_modules"}
TEXT_SUFFIXES = {".py", ".js", ".mjs", ".css", ".html", ".json", ".md", ".txt", ".ps1", ".bat", ".yml", ".yaml", ".ccs", ".musicxml", ".s5p", ".vprjson", ".vsqx"}
REQUIRED_FILES = {
    "LICENSE", "NOTICE", "MODEL_TERMS.md", "README.md", "THIRD_PARTY_NOTICES.md",
    "licenses/Apache-2.0.txt", "licenses/UtaFormatix-LICENSE.txt",
    "app/assets/PROVENANCE.json", "scripts/model_catalog.json",
    "CHANGELOG.md", "docs/license_choice.md", "docs/release_notes.md",
    "docs/release_readiness.md",
    "licenses/GAME-code-MIT.txt", "licenses/dvfile-MulanPSL-2.0.txt",
    "licenses/valuetree-ts-MIT.txt", "licenses/valuetree-ts-NOTICE.md",
}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}\b"),
    re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{30,}\b"),
    re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?!Public\b|Default\b)[^<>\\/\s\"']+", re.I),
]


def validate_entry(name: str, data: bytes) -> None:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        raise ValueError(f"Unsafe release path: {name}")
    if any(part.lower() in FORBIDDEN_PARTS for part in path.parts):
        raise ValueError(f"Private/runtime directory cannot be published: {name}")
    if path.name.lower().startswith(".env") or (path.name == "config.json" and name != "config.example.json"):
        raise ValueError(f"Local configuration cannot be published: {name}")
    if len(path.parts) == 1:
        if name not in ROOT_FILES:
            raise ValueError(f"Unreviewed root file: {name}")
    elif path.parts[0] not in PUBLIC_DIRECTORIES:
        raise ValueError(f"Unreviewed release directory: {name}")
    if path.suffix.lower() not in TEXT_SUFFIXES and name not in ROOT_FILES:
        raise ValueError(f"Media, model, executable or unreviewed file type: {name}")
    if len(data) > 2 * 1024 * 1024:
        raise ValueError(f"Unexpected large source file: {name}")
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Unexpected binary/non-UTF-8 file: {name}") from exc
    if "\0" in content or any(pattern.search(content) for pattern in SECRET_PATTERNS):
        # Never print the matching secret or local identity.
        raise ValueError(f"Potential secret, personal path or binary content; inspect locally: {name}")


def collect_files(root: Path) -> dict[str, bytes]:
    result = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                            cwd=root, check=True, stdout=subprocess.PIPE)
    names = sorted(set(filter(None, result.stdout.decode("utf-8").split("\0"))))
    files = {}
    for name in names:
        source = root / name
        if source.is_symlink() or not source.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Release source must be a regular file within the checkout: {name}")
        data = source.read_bytes()
        validate_entry(name, data)
        files[name] = data
    missing = REQUIRED_FILES - files.keys()
    if missing:
        raise ValueError("Missing release materials: " + ", ".join(sorted(missing)))
    if json.loads(files["package.json"])["version"] != __version__:
        raise ValueError("Python and package.json versions disagree.")
    provenance = json.loads(files["app/assets/PROVENANCE.json"])
    for name, expected in provenance["sha256"].items():
        if hashlib.sha256(files["app/assets/" + name]).hexdigest() != expected:
            raise ValueError(f"Template provenance changed without review: {name}")
    return files


def build_archive(files: dict[str, bytes], destination: Path, version: str) -> tuple[Path, Path]:
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?", version):
        raise ValueError("Invalid release version.")
    destination.mkdir(parents=True, exist_ok=True)
    basename = f"midimidi-{version}-source"
    archive = destination / f"{basename}.zip"
    manifest = {
        "name": "Midimidi", "version": version, "kind": "source-preview",
        "license": "GPL-3.0-only", "includes_models": False, "includes_example_media": False,
        "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in sorted(files.items())},
    }
    manifest_data = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    temporary = archive.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as output:
        for name, data in [*sorted(files.items()), ("RELEASE_MANIFEST.json", manifest_data)]:
            entry = zipfile.ZipInfo(f"{basename}/{name}", date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data)
    with zipfile.ZipFile(temporary) as check:
        if check.testzip() is not None:
            raise RuntimeError("Release archive integrity check failed.")
    temporary.replace(archive)
    (destination / f"{basename}.manifest.json").write_bytes(manifest_data)
    checksum = archive.with_suffix(".zip.sha256")
    checksum.write_text(hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n", encoding="ascii")
    return archive, checksum


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Audit without writing an archive")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "releases")
    args = parser.parse_args()
    files = collect_files(ROOT)
    print(f"Audited {len(files)} source files; no model weights, example media or local data included.")
    if not args.check:
        archive, checksum = build_archive(files, args.output, __version__)
        print(f"Created {archive.name} ({archive.stat().st_size:,} bytes) and {checksum.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
