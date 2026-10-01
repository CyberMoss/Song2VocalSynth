from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

if __package__:
    from ._bootstrap import ROOT
else:
    from _bootstrap import ROOT

CATALOG = json.loads((ROOT / "scripts" / "model_catalog.json").read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified(directory: Path, expected: dict[str, str]) -> bool:
    return all((directory / name).is_file() and sha256(directory / name) == value
               for name, value in expected.items())


def write_manifest(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def download_checked(url: str, path: Path, expected: str, expected_size: int | None = None) -> None:
    """Resume into a sidecar file; only expose a model after SHA-256 validation."""
    if path.is_file() and sha256(path) == expected:
        print(f"已校验：{path.name}", flush=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    if partial.is_file() and sha256(partial) == expected:
        partial.replace(path)
        return
    existing = partial.stat().st_size if partial.is_file() else 0
    headers = {"User-Agent": "Midimidi/0.3 source-preview"}
    if existing:
        headers["Range"] = f"bytes={existing}-"
    request = urllib.request.Request(url, headers=headers)
    try:
        response = urllib.request.urlopen(request, timeout=60)
    except urllib.error.HTTPError as exc:
        if exc.code != 416 or not existing:
            raise
        # The saved prefix exceeds the remote file. Retry once from byte zero.
        partial.unlink(missing_ok=True)
        existing = 0
        headers.pop("Range", None)
        response = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)
    with response:
        append = existing > 0 and getattr(response, "status", 200) == 206
        content_range = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
        start = existing if append else 0
        if getattr(response, "status", 200) == 206 and (not content_range or int(content_range[1]) != start):
            raise RuntimeError("下载服务器返回了不匹配的续传位置。")
        done = start
        total = expected_size or (int(content_range[3]) if content_range else int(response.headers.get("Content-Length", 0)) + start)
        last = 0.0
        with partial.open("ab" if append else "wb") as output:
            while block := response.read(1024 * 1024):
                output.write(block)
                done += len(block)
                if time.monotonic() - last > 1:
                    print("MIDIMIDI_PROGRESS " + json.dumps({"file": path.name, "done": done, "total": total}), flush=True)
                    last = time.monotonic()
    if total and done < total:
        # Some proxies end a stream without an exception. Keep its valid prefix
        # so the next attempt can resume instead of discarding a large download.
        raise RuntimeError(f"下载中断：{path.name}（{done}/{total} 字节）。已保留进度，请点击继续。")
    if sha256(partial) != expected:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"文件校验失败：{path.name}。请点击重试。")
    partial.replace(path)
    print(f"已下载并校验：{path.name}", flush=True)
