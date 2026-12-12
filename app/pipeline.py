from __future__ import annotations

import difflib
import json
import math
import os
import shutil
from contextlib import nullcontext
from dataclasses import dataclass, fields, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote
from uuid import uuid4

from app.adapters.audio import analyze_beats, generate_preview_click, normalize_audio, separate_audio
from app.adapters.transcription import transcribe_audio
from app.config import ROOT
from app.jobs import JobCancelled, JobManager
from app.models import BeatAnalysisResult, BeatCandidate, JobState, LyricDocument, NoteEvent
from app.services.export_formats import (
    export_legacy_ust,
    export_midi,
    export_notes_csv,
    export_svp,
    export_ufdata,
    export_ustx,
)
from app.services.extended_export_formats import (
    export_ccs,
    export_dv,
    export_musicxml,
    export_s5p,
    export_tssln,
    export_vpr,
    export_vsq_midi,
    export_vsqx,
)
from app.services.lyrics import align_lyrics, parse_lyrics
from app.adapters.lyric_alignment import align_lyrics_acoustically
from app.services.runlog import PipelineLog
from app.services.timing import apply_timing


@dataclass(slots=True)
class PipelineDependencies:
    normalize: Callable = normalize_audio
    separate: Callable = separate_audio
    beats: Callable = analyze_beats
    transcribe: Callable = transcribe_audio
    preview: Callable = generate_preview_click


class VocalMidiPipeline:
    def __init__(
        self,
        config: dict[str, Any],
        manager: JobManager | None = None,
        dependencies: PipelineDependencies | None = None,
    ):
        self.config = config
        self.manager = manager
        self.dependencies = dependencies or PipelineDependencies()

    def _update(self, job: JobState, **values: Any) -> None:
        if self.manager:
            self.manager.update(job.id, **values)
        else:
            for key, value in values.items():
                setattr(job, key, value)

    def _warning(self, job: JobState, warning: str) -> None:
        if not warning:
            return
        if self.manager:
            self.manager.add_warning(job.id, warning)
        elif warning not in job.warnings:
            job.warnings.append(warning)

    def _stage(self, job: JobState, progress: int, stage: str, message: str = "") -> None:
        if self.manager:
            self.manager.checkpoint(job.id)
        self._update(job, status="running", progress=progress, stage=stage, message=message, stage_progress={})

    def _progress(self, job: JobState, done: int, total: int, device: str) -> None:
        stages = {"拆分人声与伴奏": (18, 43), "提取演唱旋律": (56, 75)}
        stage = job.stage
        if self.manager:
            self.manager.checkpoint(job.id)
        if stage not in stages:
            return
        start, end = stages[stage]
        done = max(0, min(done, total))
        self._update(job, progress=start + (end - start) * done // max(1, total),
                     stage_progress={"done": done, "total": total, "device": device})

    def run(
        self,
        job: JobState,
        source_path: Path,
        lyrics_text: str = "",
        lyric_filename: str = "",
        lyric_language: str = "auto",
    ) -> None:
        if not job.paths:
            raise RuntimeError("任务目录尚未创建。")
        paths = job.paths
        log = PipelineLog(paths.logs, on_line=lambda line: self._update(job, message=line[-500:]),
                          on_progress=lambda *args: self._progress(job, *args))
        try:
            (paths.root / "config.snapshot.json").write_text(
                json.dumps(self.config, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            log.line(f"开始处理：{source_path.name}")

            self._stage(job, 5, "读取歌曲", "正在把歌曲转换为内部音频格式……")
            normalized = self.dependencies.normalize(
                source_path, paths.input / "normalized.wav", self.config, log
            )

            self._stage(job, 18, "拆分人声与伴奏", "正在自动选择可用的人声分离方式……")
            separation = self.dependencies.separate(normalized, paths.stems, self.config, log)
            for warning in separation.warnings:
                self._warning(job, warning)

            self._stage(job, 44, "识别节拍", "正在寻找最贴合歌曲的节拍方案……")
            beat_paths = [normalized, separation.instrumental_path]
            if separation.drums_path:
                beat_paths.append(separation.drums_path)
            beats = self.dependencies.beats(beat_paths, self.config, log)
            for warning in beats.warnings:
                self._warning(job, warning)
            self._save_beats(paths.analysis, beats)

            self._stage(job, 56, "提取演唱旋律", "正在把人声识别为可编辑音符……")
            transcription = self.dependencies.transcribe(
                separation.vocals_path, paths.analysis, self.config, log
            )
            if not transcription.notes:
                raise RuntimeError("旋律识别没有产生音符，请查看人声分离结果和任务日志。")
            for warning in transcription.warnings:
                self._warning(job, warning)

            self._stage(job, 76, "填入歌词", "正在把歌词粗略分配到音符……")
            configured_language = str(self.config.get("lyrics", {}).get("language", "auto"))
            language = lyric_language if lyric_language in {"zh", "ja", "en"} else configured_language
            lyrics = parse_lyrics(lyrics_text, lyric_filename, language)
            fill = str(self.config.get("lyrics", {}).get("fill_extra_notes_with", "-"))
            acoustic_alignment = align_lyrics_acoustically(
                separation.vocals_path,
                transcription.notes,
                lyrics,
                fill,
                paths.analysis,
                self.config,
                log,
                self.manager.cancel_event(job.id) if self.manager else None,
            )
            if self.manager:
                self.manager.checkpoint(job.id)
            if not acoustic_alignment.applied:
                align_lyrics(transcription.notes, lyrics, fill)
                for warning in acoustic_alignment.warnings:
                    if warning not in lyrics.warnings:
                        lyrics.warnings.append(warning)
            for warning in lyrics.warnings:
                self._warning(job, warning)

            grid = str(job.options.get("quantize_grid", self.config.get("beat", {}).get("quantize_grid", "1/16")))
            ppq = int(self.config.get("export", {}).get("ppq", 480))
            timing = apply_timing(transcription.notes, beats.selected, grid, ppq)

            self._stage(job, 84, "生成目标文件", "正在生成 MIDI 和所选歌声工程……")
            metadata: dict[str, Any] = {
                "schema_version": 1,
                "job_id": job.id,
                "title": job.title,
                "input": {"filename": source_path.name, "normalized": "input/normalized.wav"},
                "targets": job.targets,
                "separation": {
                    "backend": separation.backend,
                    "model_name": separation.model_name,
                    "warnings": separation.warnings,
                },
                "transcription": {
                    "backend": transcription.backend,
                    "warnings": transcription.warnings,
                    "raw_files": [path.name for path in transcription.raw_files],
                },
                "beat": beats.to_dict(),
                "timing": timing,
                "lyrics": lyrics.to_dict(),
                "lyric_alignment": acoustic_alignment.to_dict(),
                "notes": [note.to_dict() for note in transcription.notes],
            }
            self._finish_export(job, transcription.notes, beats, lyrics, metadata, log)
            log.line("任务处理完成。")
        except JobCancelled:
            raise
        except Exception as exc:
            user_message = str(exc) or "处理时发生未知错误。"
            log.exception(user_message, exc)
            code = {"读取歌曲": "audio", "拆分人声与伴奏": "separation", "提取演唱旋律": "melody",
                    "填入歌词": "alignment", "生成目标文件": "export"}.get(job.stage, "conversion")
            self._update(job, files=self._file_manifest(job), error_code=code)
            raise RuntimeError(user_message) from exc

    def validate_adjustment(self, job: JobState, request: dict[str, Any]) -> None:
        if not job.paths:
            raise ValueError("任务目录不存在。")
        project = json.loads((job.paths.exports / "project.json").read_text(encoding="utf-8"))
        self._prepare_adjustment(project, request, job.paths.analysis)

    def _prepare_adjustment(self, project: dict, request: dict, analysis_dir: Path):
        notes = self._notes_from_project(project)
        beats = self._beats_from_project(project)
        lyrics = self._lyrics_from_project(project)
        action = request.get("action")
        if action == "undo":
            previous = project.pop("previous_beat", None)
            if not previous:
                raise ValueError("没有可以撤销的节拍修改。")
            beats = self._beats_from_project(previous)
            project["timing"]["grid"] = previous["grid"]
        elif action not in {"preview", "lyrics", "targets"}:
            project["previous_beat"] = {"beat": project["beat"], "grid": project["timing"]["grid"]}
        if action == "reset" and any(item.label == "自定义" for item in beats.candidates[:3]):
            # Older releases edited detected candidates in-place. The initial analysis is immutable.
            source = analysis_dir / "candidates.json"
            if source.is_file():
                beats = self._beats_from_project({"beat": json.loads(source.read_text(encoding="utf-8"))})
            elif beats.candidates[0].label == "自定义":
                raise ValueError("原始节拍分析文件不可用，无法恢复原速。")
        if action not in {"preview", "quantize", "lyrics", "targets", "undo"}:
            self._apply_beat_request(beats, request, float(project.get("summary", {}).get("preview_start_sec", 0)))
        if action == "targets":
            project["targets"] = request["targets"]
        if action == "quantize":
            grid = request.get("grid")
            if grid not in {"none", "1/8", "1/16", "1/32"}:
                raise ValueError("请选择不量化、1/8、1/16 或 1/32。")
            project.setdefault("timing", {})["grid"] = grid
        if action == "preview":
            start = float(request.get("start_sec", 0))
            seconds = float(request.get("seconds", 18))
            if not math.isfinite(start) or not 0 <= start < beats.duration_sec:
                raise ValueError("试听起点必须位于歌曲范围内。")
            if not math.isfinite(seconds) or not 1 <= seconds <= 60:
                raise ValueError("试听长度必须在 1 到 60 秒之间。")
            project["preview"] = {"start_sec": start, "seconds": seconds}
        if action == "lyrics":
            changes = request.get("changes")
            if not isinstance(changes, list) or not 1 <= len(changes) <= 1000:
                raise ValueError("请提交需要修改的音符歌词。")
            by_id = {note.id: note for note in notes}
            seen = set()
            for change in changes:
                if not isinstance(change, dict):
                    raise ValueError("歌词修改格式无效。")
                note_id, text = change.get("id"), change.get("lyric")
                if type(note_id) is not int or note_id not in by_id or note_id in seen:
                    raise ValueError("音符编号无效或重复。")
                if not isinstance(text, str) or len(text) > 80 or "\n" in text or "\r" in text:
                    raise ValueError("每个音符的歌词最多 80 个字符，不能换行。")
                seen.add(note_id)
                by_id[note_id].lyric = text.strip()
                by_id[note_id].is_slur = text.strip() == "-"
            assigned = []
            for note in notes:
                if note.lyric and note.lyric != "-":
                    assigned.extend(parse_lyrics(note.lyric, language=lyrics.language).tokens)
            matched = set()
            for block in difflib.SequenceMatcher(None, lyrics.tokens, assigned, autojunk=False).get_matching_blocks():
                matched.update(range(block.a, block.a + block.size))
            lyrics.unmatched_tokens = [token for index, token in enumerate(lyrics.tokens) if index not in matched]
            project["lyrics"] = lyrics.to_dict()
            project["lyrics_manually_edited"] = True
        return notes, beats, lyrics

    def adjust(self, job: JobState, request: dict[str, Any]) -> None:
        if not job.paths:
            raise RuntimeError("任务目录不存在。")
        log = PipelineLog(job.paths.logs, append=True)
        try:
            project = json.loads((job.paths.exports / "project.json").read_text(encoding="utf-8"))
            notes, beats, lyrics = self._prepare_adjustment(project, request, job.paths.analysis)
            grid = str(project.get("timing", {}).get("grid", "1/16"))
            ppq = int(project.get("timing", {}).get("ppq", 480))
            action = request["action"]
            if action not in {"preview", "lyrics", "targets"}:
                project["timing"] = apply_timing(notes, beats.selected, grid, ppq)
                project["beat"] = beats.to_dict()
            if action not in {"preview", "targets"}:
                project["notes"] = [note.to_dict() for note in notes]
            self._stage(job, 85, "重新导出", "正在更新试听与工程文件，上一版结果会保留到更新成功。")
            self._finish_export(job, notes, beats, lyrics, project, log, adjustment=action)
            log.line("试听片段更新完成。" if action == "preview" else "重新导出完成。")
        except Exception as exc:
            log.exception(str(exc), exc)
            raise

    def _finish_export(self, job, notes, beats, lyrics, metadata, log, adjustment=None):
        assert job.paths
        metadata.setdefault("targets", job.targets)
        summary = self._summary(notes, beats, lyrics, metadata.get("separation", {}).get("backend", ""),
                                metadata.get("transcription", {}).get("backend", ""))
        alignment = metadata.get("lyric_alignment", {})
        summary["lyric_alignment_backend"] = alignment.get("backend", "") if alignment.get("applied") else "phrase-fallback"
        summary["lyric_note_splits"] = int(alignment.get("split_note_count", 0) or 0)
        preview = metadata.setdefault("preview", {"start_sec": self._preview_start(notes, beats.duration_sec),
                                                  "seconds": self.config.get("beat", {}).get("preview_seconds", 18)})
        summary.update(preview_start_sec=preview["start_sec"], preview_seconds=preview["seconds"],
                       can_undo=bool(metadata.get("previous_beat")), edited=bool(metadata.get("lyrics_manually_edited")),
                       duration_sec=beats.duration_sec, quantize_grid=metadata["timing"]["grid"],
                       unmatched_tokens=lyrics.unmatched_tokens, export_revision=datetime.now().isoformat(timespec="microseconds"))
        metadata["summary"] = summary
        # Inherit the job folder's Windows ACL when the staged directory is published.
        directory = job.paths.root / (".export-stage-" + uuid4().hex)
        directory.mkdir()
        staging, previous = directory / "next", directory / "previous"
        root = job.paths.root.resolve()
        if any(not path.resolve().is_relative_to(root) for path in
               (directory, staging, job.paths.exports, previous, directory / "uncommitted")):
            raise ValueError("导出路径必须位于当前任务目录内。")
        committed = False
        try:
            staging.mkdir()
            if adjustment == "preview":
                unchanged = {item["name"] for item in job.files} - {"preview_click.wav", "project.json"}
                for old in job.paths.exports.iterdir():
                    if old.name in unchanged and old.is_file() and not old.is_symlink():
                        self._reuse_export(old, staging / old.name)
                source = job.paths.stems / "vocals.wav"
                self._write_preview(source if source.is_file() else job.paths.stems / "instrumental.wav",
                                    staging, beats, metadata, log)
            else:
                self._write_exports(job, notes, beats, lyrics, metadata, job.paths.stems / "vocals.wav",
                                    job.paths.stems / "instrumental.wav", log, exports=staging, reuse=bool(adjustment))
            manifest = self._file_manifest(job, staging)
            metadata["files"] = [{k: v for k, v in item.items() if k != "url"} for item in manifest]
            self._write_project(staging / "project.json", metadata)
            manifest = self._file_manifest(job, staging)
            # Short publication section: cancellation cannot split the swap and snapshot update.
            with self.manager.publication(job.id) if self.manager else nullcontext():
                if job.paths.exports.exists():
                    job.paths.exports.replace(previous)
                try:
                    staging.replace(job.paths.exports)
                    self._update(job, status="completed", stage="已重新导出" if adjustment else "处理完成",
                                 progress=100, message="全部文件已经生成，可以试听或下载。", error=None,
                                 last_operation_error=None, summary=summary, files=manifest, targets=metadata["targets"])
                    committed = True
                except Exception:
                    if job.paths.exports.exists():
                        job.paths.exports.replace(directory / "uncommitted")
                    if previous.exists():
                        previous.replace(job.paths.exports)
                    raise
        finally:
            # If rollback itself fails, leave the previous result on disk for recovery.
            # Cleanup must never delete the only remaining successful export.
            if committed or not previous.exists():
                if directory.resolve().is_relative_to(root):
                    shutil.rmtree(directory, ignore_errors=True)

    @staticmethod
    def _reuse_export(source: Path, target: Path) -> None:
        """Only link unchanged published files across the atomic directory swap."""
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)

    @staticmethod
    def _save_beats(analysis_dir: Path, beats: BeatAnalysisResult) -> None:
        analysis_dir.mkdir(parents=True, exist_ok=True)
        text = json.dumps(beats.to_dict(), ensure_ascii=False, indent=2)
        (analysis_dir / "candidates.json").write_text(text, encoding="utf-8")
        (analysis_dir / "beat_grid.json").write_text(
            json.dumps(beats.selected.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _write_exports(
        self,
        job: JobState,
        notes: list[NoteEvent],
        beats: BeatAnalysisResult,
        lyrics: LyricDocument,
        metadata: dict[str, Any],
        vocals_path: Path,
        instrumental_path: Path,
        log: PipelineLog,
        exports: Path | None = None,
        reuse: bool = False,
    ) -> None:
        assert job.paths
        exports = exports or job.paths.exports
        exports.mkdir(parents=True, exist_ok=True)
        bpm = beats.selected.bpm
        signature = beats.selected.time_signature
        ppq = int(metadata.get("timing", {}).get("ppq", self.config.get("export", {}).get("ppq", 480)))
        title = job.title

        # These three MIDI files remain available for diagnostics and broad interoperability.
        export_midi(exports / "raw.mid", notes, bpm, signature, ppq, False, False, title)
        export_midi(exports / "quantized.mid", notes, bpm, signature, ppq, True, False, title)
        export_midi(exports / "lyric.mid", notes, bpm, signature, ppq, True, True, title)
        export_notes_csv(exports / "notes.csv", notes)

        targets = set(metadata["targets"])
        if "all" in targets:
            targets.update(
                ("midi", "utau", "vocaloid", "synthv", "cevio", "ace", "deepvocal", "voisona", "musicxml")
            )
        if "utau" in targets:
            export_ustx(exports / f"{title}.ustx", notes, bpm, signature, ppq, True, True, title)
            legacy_path = exports / f"{title}_legacy.ust"
            try:
                title.encode("cp932")
                ust_title = title
            except UnicodeEncodeError:
                ust_title = "Vocal"
            if not export_legacy_ust(legacy_path, notes, bpm, signature, ppq, True, True, ust_title):
                legacy_path.unlink(missing_ok=True)
                self._warning(job, "歌词无法用经典 UTAU 的 Shift-JIS 无损保存；已只生成 UTF-8 USTX。")
            elif title != ust_title:
                self._warning(job, "工程名无法写入经典 UST，已在该文件内使用 Vocal，原文件名保持不变。")
        if "synthv" in targets:
            export_svp(exports / f"{title}.svp", notes, bpm, signature, ppq, True, True, title)
            export_s5p(exports / f"{title}.s5p", notes, bpm, signature, ppq, True, True, title)
        if "ace" in targets:
            export_ufdata(exports / f"{title}.ufdata", notes, bpm, signature, ppq, True, True, title)
        if "vocaloid" in targets:
            export_vpr(exports / f"{title}.vpr", notes, bpm, signature, ppq, True, True, title)
            export_vsqx(exports / f"{title}.vsqx", notes, bpm, signature, ppq, True, True, title)
            legacy_vsq = exports / f"{title}.vsq"
            if export_vsq_midi(legacy_vsq, notes, bpm, signature, ppq, True, True, title):
                shutil.copy2(legacy_vsq, exports / f"{title}_vocaloid.mid")
            else:
                legacy_vsq.unlink(missing_ok=True)
                self._warning(job, "歌词无法用旧版 VOCALOID 的 Shift-JIS 无损保存；已生成 Unicode VPR 与 VSQX。")
        if "cevio" in targets:
            export_ccs(
                exports / f"{title}.ccs", notes, bpm, signature, ppq, True, True, title, lyrics.language
            )
        if "musicxml" in targets:
            export_musicxml(exports / f"{title}.musicxml", notes, bpm, signature, ppq, True, True, title)
        if "deepvocal" in targets:
            export_dv(exports / f"{title}.dv", notes, bpm, signature, ppq, True, True, title)
        if "voisona" in targets:
            export_tssln(exports / f"{title}.tssln", notes, bpm, signature, ppq, True, True, title)

        for source, name in ((vocals_path, "vocals.wav"), (instrumental_path, "instrumental.wav")):
            old = job.paths.exports / name
            if reuse and old.is_file() and not old.is_symlink():
                self._reuse_export(old, exports / name)
            elif source.exists() and source.resolve() != (exports / name).resolve():
                shutil.copy2(source, exports / name)

        # The preview is meant to verify vocal timing.  Using the instrumental
        # made a correctly cropped preview sound as if it still missed the vocal
        # entrance, so prefer the separated vocal stem and only fall back when it
        # is unavailable.
        preview_source = vocals_path if vocals_path.exists() else instrumental_path
        if preview_source.exists():
            self._write_preview(preview_source, exports, beats, metadata, log)
        self._write_readme(exports / "README.txt", job, notes, beats, lyrics, metadata)

    def _write_preview(self, source, exports, beats, metadata, log):
        preview = metadata["preview"]
        self.dependencies.preview(
            source, exports / "preview_click.wav", beats.selected,
            {**self.config, "beat": {**self.config.get("beat", {}), "preview_seconds": preview["seconds"]}},
            log, preview["start_sec"],
        )

    def _preview_start(self, notes: list[NoteEvent], duration: float) -> float:
        if not notes or duration <= 20:
            return 0.0
        lead = float(self.config.get("beat", {}).get("preview_vocal_lead_seconds", 2.0))
        return max(0.0, min(duration, notes[0].start_sec - max(0.0, lead)))

    @staticmethod
    def _write_project(path: Path, data: dict[str, Any]) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _write_readme(
        path: Path,
        job: JobState,
        notes: list[NoteEvent],
        beats: BeatAnalysisResult,
        lyrics: LyricDocument,
        metadata: dict[str, Any],
    ) -> None:
        filled = sum(bool(note.lyric and note.lyric != "-") for note in notes)
        text = "\n".join(
            (
                f"任务：{job.title}",
                f"目标：{', '.join(metadata['targets'])}",
                f"人声分离：{metadata.get('separation', {}).get('backend', '')}",
                f"旋律识别：{metadata.get('transcription', {}).get('backend', '')}",
                f"推测速度：{beats.selected.bpm:.3f} BPM",
                f"推测第一拍：{beats.selected.first_beat_sec:.3f} 秒",
                f"量化：{metadata.get('timing', {}).get('grid', '')}",
                f"音符：{len(notes)} 个",
                f"歌词：{len(lyrics.tokens)} 个单元；已填入 {filled} 个音符；未匹配 {len(lyrics.unmatched_tokens)} 个",
                f"歌词对齐：{metadata.get('lyric_alignment', {}).get('backend', '') or '乐句粗对齐'}",
                "",
                "提示：自动结果是可编辑初稿。请先试听 preview_click.wav；若节拍不贴合，可在网页中调整后重新导出。",
            )
        )
        path.write_text(text + "\n", encoding="utf-8")

    def _file_manifest(self, job: JobState, folder: Path | None = None) -> list[dict[str, Any]]:
        if not job.paths:
            return []
        folder = folder or job.paths.exports
        if not folder.exists():
            return []
        labels = {
            "instrumental.wav": "伴奏",
            "vocals.wav": "人声",
            "raw.mid": "原始 MIDI",
            "quantized.mid": "量化 MIDI",
            "lyric.mid": "歌词 MIDI",
            "notes.csv": "音符表",
            "project.json": "可复现工程数据",
            "preview_click.wav": "节拍试听",
            "README.txt": "导出说明",
        }
        result = []
        for path in sorted(folder.iterdir(), key=lambda item: item.name.lower()):
            if path.is_symlink() or not path.is_file():
                continue
            suffix = path.suffix.lower()
            kind = {
                ".wav": "audio",
                ".mid": "midi",
                ".ust": "utau",
                ".ustx": "utau",
                ".vpr": "vocaloid",
                ".vsq": "vocaloid",
                ".vsqx": "vocaloid",
                ".svp": "synthv",
                ".s5p": "synthv",
                ".ccs": "cevio",
                ".ufdata": "ace",
                ".dv": "deepvocal",
                ".tssln": "voisona",
                ".musicxml": "musicxml",
                ".xml": "musicxml",
                ".csv": "data",
                ".json": "data",
                ".txt": "text",
            }.get(suffix, "file")
            result.append(
                {
                    "name": path.name,
                    "label": labels.get(path.name, path.stem),
                    "kind": kind,
                    "size": path.stat().st_size,
                    "url": f"/api/jobs/{quote(job.id)}/files/{quote(path.name)}",
                }
            )
        return result

    def _summary(
        self,
        notes: list[NoteEvent],
        beats: BeatAnalysisResult,
        lyrics: LyricDocument,
        separation_backend: str,
        transcription_backend: str,
    ) -> dict[str, Any]:
        filled = sum(bool(note.lyric and note.lyric != "-") for note in notes)
        preview = "preview_click.wav"
        candidate_summaries = [
            {
                "index": index,
                "bpm": round(candidate.bpm, 3),
                "label": candidate.label or f"方案 {index + 1}",
                "confidence": round(candidate.confidence, 3),
                "source": candidate.source,
                "selected": index == beats.selected_index,
            }
            for index, candidate in enumerate(beats.candidates)
        ]
        return {
            "bpm": round(beats.selected.bpm, 3),
            "first_beat_sec": round(beats.selected.first_beat_sec, 3),
            "note_count": len(notes),
            "lyric_token_count": len(lyrics.tokens),
            "lyric_filled_count": filled,
            "unmatched_lyric_count": len(lyrics.unmatched_tokens),
            "lyric_format": lyrics.format,
            "separation_backend": separation_backend,
            "transcription_backend": transcription_backend,
            "preview_url": preview,
            "preview_start_sec": self._preview_start(notes, beats.duration_sec),
            "beat_candidates": candidate_summaries,
            "selected_beat_index": beats.selected_index,
            "selected_index": beats.selected_index,
            "matched_lyrics": max(0, len(lyrics.tokens) - len(lyrics.unmatched_tokens)),
            "unmatched_lyrics": len(lyrics.unmatched_tokens),
        }

    @staticmethod
    def _notes_from_project(project: dict[str, Any]) -> list[NoteEvent]:
        allowed = {item.name for item in fields(NoteEvent)}
        notes = []
        for raw in project.get("notes", []):
            values = {key: value for key, value in raw.items() if key in allowed}
            notes.append(NoteEvent(**values))
        return notes

    @staticmethod
    def _beats_from_project(project: dict[str, Any]) -> BeatAnalysisResult:
        raw = project["beat"]
        candidates = [BeatCandidate(**candidate) for candidate in raw["candidates"]]
        return BeatAnalysisResult(
            selected_index=int(raw.get("selected_index", 0)),
            candidates=candidates,
            duration_sec=float(raw.get("duration_sec", 0.0)),
            warnings=list(raw.get("warnings", [])),
        )

    @staticmethod
    def _lyrics_from_project(project: dict[str, Any]) -> LyricDocument:
        raw = project.get("lyrics", {})
        # Reparse to keep the dataclass construction tolerant of schema additions,
        # then restore the original unmatched list.
        document = parse_lyrics(raw.get("raw_text", ""), language=raw.get("language", "auto"))
        document.unmatched_tokens = list(raw.get("unmatched_tokens", []))
        document.warnings = list(raw.get("warnings", []))
        return document

    @staticmethod
    def _apply_beat_request(
        beats: BeatAnalysisResult,
        request: dict[str, Any],
        preview_start_sec: float = 0.0,
    ) -> None:
        action = str(request.get("action", ""))
        if action in {"candidate", "reset"}:
            index = 0 if action == "reset" else int(request.get("index", 0))
            if not 0 <= index < len(beats.candidates):
                raise ValueError("所选节拍方案不存在。")
            beats.selected_index = index
            return

        # Keep all detected candidates intact.
        selected = replace(beats.selected)
        if action == "half":
            selected.bpm = max(20.0, selected.bpm / 2.0)
        elif action == "double":
            selected.bpm = min(360.0, selected.bpm * 2.0)
        elif action in {"earlier", "later"}:
            amount = float(request.get("seconds", 0.05))
            if not math.isfinite(amount):
                raise ValueError("偏移量必须是有效的秒数。")
            amount = max(0.005, min(1.0, amount))
            shift = -amount if action == "earlier" else amount
            selected.first_beat_sec = max(0.0, selected.first_beat_sec + shift)
            selected.downbeat_sec = max(0.0, selected.downbeat_sec + shift)
        elif action == "first_beat":
            if "time_sec" in request:
                value = float(request["time_sec"])
            else:
                value = preview_start_sec + float(request.get("time_seconds", 0.0))
            selected.first_beat_sec = value
            selected.downbeat_sec = selected.first_beat_sec
        elif action == "custom":
            bpm = float(request.get("bpm", selected.bpm))
            first_beat = float(request.get("first_beat_sec", selected.first_beat_sec))
            if not math.isfinite(bpm) or not 20.0 <= bpm <= 360.0:
                raise ValueError("BPM 必须在 20 到 360 之间。")
            if not math.isfinite(first_beat) or first_beat < 0.0:
                raise ValueError("第一拍时间必须是不小于 0 的秒数。")
            if beats.duration_sec > 0.0 and first_beat > beats.duration_sec:
                raise ValueError("第一拍时间不能晚于歌曲结束时间。")
            selected.bpm = bpm
            selected.first_beat_sec = first_beat
            selected.downbeat_sec = first_beat
        else:
            raise ValueError("不支持的节拍调整操作。")

        if not math.isfinite(selected.first_beat_sec) or selected.first_beat_sec < 0:
            raise ValueError("第一拍时间必须是不小于 0 的秒数。")
        if beats.duration_sec > 0 and selected.first_beat_sec > beats.duration_sec:
            raise ValueError("第一拍时间不能晚于歌曲结束时间。")
        interval = 60.0 / selected.bpm
        count = max(1, math.ceil(max(0.0, beats.duration_sec - selected.first_beat_sec) / interval) + 1)
        selected.beat_times = [
            round(selected.first_beat_sec + index * interval, 6)
            for index in range(count)
            if selected.first_beat_sec + index * interval <= beats.duration_sec + 1e-6
        ]
        selected.label = "自定义"
        if beats.candidates[-1].label == "自定义" and len(beats.candidates) > 1:
            beats.candidates.pop()
        for index, candidate in enumerate(beats.candidates):
            if (abs(candidate.bpm - selected.bpm) < 0.0002
                    and abs(candidate.first_beat_sec - selected.first_beat_sec) < 1e-6
                    and abs(candidate.downbeat_sec - selected.downbeat_sec) < 1e-6):
                beats.selected_index = index
                return
        beats.selected_index = len(beats.candidates)
        beats.candidates.append(selected)
