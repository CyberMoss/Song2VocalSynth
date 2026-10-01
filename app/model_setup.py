"""Run one fixed model installer at a time, independently of the browser lifetime."""
from __future__ import annotations

import copy
import importlib.metadata
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from app.config import ROOT, save_config


RUNTIME_MODULES = {"torch": "torch", "torchvision": "torchvision", "onnxruntime": "onnxruntime",
                   "onnxruntime-gpu": "onnxruntime", "audio-separator": "audio_separator", "qwen-asr": "qwen_asr"}


def runtime_versions():
    versions = {}
    for name in RUNTIME_MODULES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


class ModelSetup:
    def __init__(self, config, runner=None):
        self.config = config
        self._lock = threading.RLock()
        self._runner = runner or self._install
        self._process = None
        self._thread = None
        self._cancelled = threading.Event()
        self._state = {"status": "idle", "phase": "runtime", "progress": None, "log": "", "error": "", "device": "auto"}

    def snapshot(self):
        with self._lock:
            return copy.deepcopy(self._state)

    def _update(self, **values):
        with self._lock:
            self._state.update(values)

    def start(self, accepted: bool, device: str):
        if accepted is not True:
            raise ValueError("请先阅读并确认 GAME 模型的非商业使用条件。")
        if device not in {"auto", "cpu", "cuda"}:
            raise ValueError("不支持的运行设备。")
        with self._lock:
            if self._state.get("restart_required"):
                raise RuntimeError("运行环境已更改，请关闭启动窗口，再双击 start.bat 后继续。")
            if self._state["status"] in {"running", "cancelling"}:
                raise RuntimeError("模型准备已在进行中。")
            self._cancelled.clear()
            self._state = {"status": "running", "phase": "runtime", "progress": None,
                           "log": "", "error": "", "device": device, "started_at": time.time()}
            self._thread = threading.Thread(target=self._run, args=(device,), daemon=True)
            self._thread.start()
        return self.snapshot()

    def _run(self, device):
        before = runtime_versions()
        loaded = {name for name, module in RUNTIME_MODULES.items() if module in sys.modules}
        result = {"status": "completed", "phase": "verify", "progress": None}
        try:
            self._runner(device)
            if self._cancelled.is_set():
                result = {"status": "cancelled"}
        except Exception as exc:
            result = {"status": "cancelled" if self._cancelled.is_set() else "failed", "error": str(exc)}
        after = runtime_versions()
        result["restart_required"] = any(before[name] != after[name] for name in loaded)
        self._update(**result)

    def _line(self, line):
        with self._lock:
            self._state["log"] = (self._state["log"] + line + "\n")[-12000:]
        if line.startswith("MIDIMIDI_PHASE "):
            self._update(phase=json.loads(line[15:])["phase"], progress=None)
        elif line.startswith("MIDIMIDI_PROGRESS "):
            self._update(progress=json.loads(line[18:]))
        elif line.startswith("MIDIMIDI_DEVICE "):
            self._update(device=line[16:])

    def _install(self, device):
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        command = [sys.executable, "-u", str(ROOT / "scripts" / "install_models.py"),
                   "--accept-game-license", "--device", device]
        with subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace", creationflags=creationflags,
                              env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}) as process:
            with self._lock:
                self._process = process
            if self._cancelled.is_set():
                self._terminate(process)
            assert process.stdout
            for line in process.stdout:
                self._line(line.rstrip())
            result = process.wait()
        with self._lock:
            self._process = None
        if self._cancelled.is_set():
            return
        if result:
            raise RuntimeError("准备失败。请检查网络和可用磁盘空间后重试；已完成的模型会保留。详细原因见安装日志。")
        previous = copy.deepcopy(self.config)
        updated = copy.deepcopy(self.config)
        updated["paths"]["separation_model_dir"] = "models/separation-kim"
        updated["separation"]["model_filename"] = "MelBandRoformer.ckpt"
        try:
            save_config(updated)
            self.config.clear()
            self.config.update(updated)
        except Exception:
            self.config.clear()
            self.config.update(previous)
            raise

    @staticmethod
    def _terminate(process):
        if process.poll() is not None:
            return
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=15)
        else:
            process.terminate()

    def cancel(self):
        with self._lock:
            if self._state["status"] not in {"running", "cancelling"}:
                return self.snapshot()
            self._cancelled.set()
            self._state["status"] = "cancelling"
            process = self._process
        if process:
            self._terminate(process)
        return self.snapshot()

    def shutdown(self):
        self.cancel()
        if self._thread:
            self._thread.join(timeout=20)
