import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const configuredPython = process.env.MIDIMIDI_PYTHON;
const candidates = [
  configuredPython,
  process.platform === "win32"
    ? path.join(root, ".venv", "Scripts", "python.exe")
    : path.join(root, ".venv", "bin", "python"),
].filter(Boolean);

const python = candidates.find((candidate) => existsSync(candidate)) || "python";
const host = process.env.HOST || "127.0.0.1";
const port = process.env.PORT || "17835";
const forwarded = process.argv.slice(2);
const args = [
  "-m",
  "uvicorn",
  "app.main:app",
  "--host",
  host,
  "--port",
  port,
  ...forwarded,
];

console.log(`Starting Midimidi development server at http://${host}:${port}`);
console.log(`Python: ${python}`);

const child = spawn(python, args, {
  cwd: root,
  env: { ...process.env, PYTHONUTF8: "1" },
  stdio: "inherit",
  windowsHide: true,
});

child.on("error", (error) => {
  if (error.code === "ENOENT") {
    console.error("Python was not found. Run setup.bat first, then retry npm run dev.");
  } else {
    console.error(error);
  }
  process.exitCode = 1;
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    if (!child.killed) child.kill(signal);
  });
}

child.on("exit", (code, signal) => {
  if (signal) {
    process.exitCode = 0;
  } else {
    process.exitCode = code ?? 1;
  }
});
