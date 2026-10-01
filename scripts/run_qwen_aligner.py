from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import _bootstrap  # Configure caches before importing AI runtimes.


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the cached Qwen3 forced aligner.")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    print("Loading Qwen3 ForcedAligner model...", flush=True)
    import torch
    from qwen_asr import Qwen3ForcedAligner

    if not args.model.is_dir():
        raise FileNotFoundError(f"Qwen3 ForcedAligner model not found: {args.model}")
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    model = Qwen3ForcedAligner.from_pretrained(
        str(args.model),
        dtype=dtype,
        device_map=device,
        local_files_only=True,
    )
    print(f"Model ready on {device}.", flush=True)
    jobs = json.loads(args.jobs.read_text(encoding="utf-8"))
    all_items = []
    for index, job in enumerate(jobs, 1):
        started = time.monotonic()
        print(f"Aligning lyric chunk {index}/{len(jobs)}...", flush=True)
        result = model.align(
            audio=str(job["audio"]),
            text=str(job["text"]),
            language=str(job["language"]),
        )[0]
        items = getattr(result, "items", result)
        offset = float(job.get("offset_sec", 0.0))
        all_items.append(
            {
                "line_index": int(job["line_index"]),
                "token_start": int(job.get("token_start", -1)),
                "token_end": int(job.get("token_end", -1)),
                "items": [
                    {
                        "text": str(item.text),
                        "start_sec": offset + float(item.start_time),
                        "end_sec": offset + float(item.end_time),
                    }
                    for item in items
                ],
            }
        )
        print(
            f"Finished lyric chunk {index}/{len(jobs)} in {time.monotonic() - started:.1f}s.",
            flush=True,
        )
    payload = {
        "backend": "qwen3-forced-aligner-0.6b",
        "device": device,
        "lines": all_items,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
