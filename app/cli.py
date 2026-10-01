from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from app.config import load_config
from app.jobs import JobManager
from app.pipeline import VocalMidiPipeline
from app.services.lyrics import read_lyric_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Midimidi 内部命令行入口（网页工具的可复现测试入口）")
    parser.add_argument("audio", type=Path, help="本地歌曲")
    parser.add_argument("--lyrics", type=Path, help="TXT 或 LRC 歌词")
    parser.add_argument(
        "--targets",
        default="midi,utau,vocaloid,synthv,ace",
        help="逗号分隔：midi,utau,vocaloid,synthv,cevio,ace,deepvocal,voisona,musicxml",
    )
    parser.add_argument("--language", choices=("auto", "zh", "ja", "en"), default="auto", help="歌词语言")
    args = parser.parse_args()
    if not args.audio.is_file():
        parser.error(f"找不到歌曲：{args.audio}")
    lyrics = read_lyric_file(args.lyrics) if args.lyrics else ""
    targets = [item.strip().lower() for item in args.targets.split(",") if item.strip()]
    config = load_config()
    manager = JobManager(config)
    job = manager.create(args.audio.stem, targets)
    assert job.paths
    input_path = job.paths.input / f"original{args.audio.suffix.lower()}"
    shutil.copy2(args.audio, input_path)
    (job.paths.input / "lyrics.txt").write_text(lyrics, encoding="utf-8")
    pipeline = VocalMidiPipeline(config, manager)
    try:
        manager.update(job.id, status="running", stage="命令行处理", progress=1)
        pipeline.run(job, input_path, lyrics, args.lyrics.name if args.lyrics else "", args.language)
    except Exception as exc:
        manager.update(job.id, status="failed", stage="处理失败", error=str(exc))
        print(json.dumps(manager.require(job.id).to_dict(), ensure_ascii=False, indent=2))
        return 1
    finally:
        manager.shutdown()
    print(json.dumps(job.to_dict(), ensure_ascii=False, indent=2))
    print(f"导出目录：{job.paths.exports}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
