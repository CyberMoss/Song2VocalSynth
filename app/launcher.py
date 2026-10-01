from __future__ import annotations

import argparse
import json
import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

from app import __version__
from app.config import load_config, output_root


def reserve_server(host: str, port: int, config: dict) -> tuple[socket.socket | None, str]:
    """Hold the chosen port, or reuse this checkout's already running server."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("此版本只支持本机访问，请使用 127.0.0.1 或 localhost。")
    if not 1 <= port <= 65535:
        raise ValueError("端口必须在 1 到 65535 之间。")
    address = "::1" if host == "::1" else "127.0.0.1"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for candidate in range(port, min(port + 50, 65536)):
        url = f"http://{'[::1]' if address == '::1' else address}:{candidate}"
        listener = socket.socket(socket.AF_INET6 if address == "::1" else socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            listener.bind((address, candidate))
            listener.listen(128)
            return listener, url
        except OSError:
            listener.close()
            try:
                with opener.open(url + "/api/health", timeout=2) as response:
                    status = json.load(response)
                if (status.get("application") == "midimidi" and status.get("version") == __version__
                        and status.get("output_root") == str(output_root(config))):
                    return None, url
            except (OSError, ValueError):
                pass
    raise RuntimeError("没有找到可用的本机端口，请关闭旧窗口后重试。")


def open_when_ready(server: uvicorn.Server, url: str) -> None:
    deadline = time.monotonic() + 60
    while not server.started and not server.should_exit and time.monotonic() < deadline:
        time.sleep(0.1)
    if server.started and not server.should_exit:
        webbrowser.open(url)


def main() -> int:
    parser = argparse.ArgumentParser(description="启动 Midimidi 本地网页工具")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args()
    config = load_config()
    server = config.get("server", {})
    host = args.host or str(server.get("host", "127.0.0.1"))
    port = args.port if args.port is not None else int(server.get("port", 17835))
    listener, url = reserve_server(host, port, config)
    open_browser = not args.no_browser and bool(server.get("open_browser", True))
    if listener is None:
        print(f"Midimidi 已在运行：{url}")
        if open_browser:
            webbrowser.open(url)
        return 0
    instance = uvicorn.Server(uvicorn.Config("app.main:app", log_level="info"))
    if open_browser:
        threading.Thread(target=open_when_ready, args=(instance, url), daemon=True).start()
    print(f"Midimidi：{url}\n关闭此窗口或按 Ctrl+C 可退出；仅关闭网页不会停止任务。", flush=True)
    try:
        instance.run(sockets=[listener])
    finally:
        instance.should_exit = True
        listener.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
