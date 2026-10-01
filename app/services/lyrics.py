from __future__ import annotations

import re
import unicodedata
import math
from pathlib import Path

from app.models import LyricDocument, LyricLine, NoteEvent


_LRC_TIMESTAMP = re.compile(r"\[(\d{1,3}):(\d{2})(?:[\.:](\d{1,3}))?\]")
_LRC_META = re.compile(r"^\[(ar|al|ti|by|offset|re|ve|length):.*\]$", re.IGNORECASE)
_ENHANCED_TIMESTAMP = re.compile(r"<\d{1,3}:\d{2}(?:[\.:]\d{1,3})?>")
_LATIN_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?|\d+(?:\.\d+)?")
_SMALL_KANA = set("ぁぃぅぇぉゃゅょゎゕゖァィゥェォャュョヮヵヶ")
_KANA_EXTENDERS = set("ー")


def decode_lyric_bytes(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "utf-16", "cp932"):
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", errors="replace")


def read_lyric_file(path: Path) -> str:
    return decode_lyric_bytes(path.read_bytes())


def _is_han(char: str) -> bool:
    value = ord(char)
    return (
        0x3400 <= value <= 0x4DBF
        or 0x4E00 <= value <= 0x9FFF
        or 0xF900 <= value <= 0xFAFF
        or 0x20000 <= value <= 0x3134F
    )


def _is_kana(char: str) -> bool:
    value = ord(char)
    return 0x3040 <= value <= 0x30FF or 0x31F0 <= value <= 0x31FF


def detect_lyric_language(text: str) -> str:
    han = sum(_is_han(char) for char in text)
    kana = sum(_is_kana(char) for char in text)
    latin = len(re.findall(r"[A-Za-z]", text))
    if kana:
        return "ja" if latin < max(4, kana // 2) else "mixed"
    if han:
        return "zh" if latin < max(4, han // 2) else "mixed"
    return "en" if latin else "mixed"


def tokenize_line(text: str, language: str = "auto") -> list[str]:
    language = detect_lyric_language(text) if language == "auto" else language
    normalized = unicodedata.normalize("NFKC", _ENHANCED_TIMESTAMP.sub("", text))
    tokens: list[str] = []
    index = 0
    while index < len(normalized):
        char = normalized[index]
        if _is_han(char):
            tokens.append(char)
            index += 1
            continue
        if _is_kana(char):
            if tokens and (char in _SMALL_KANA or char in _KANA_EXTENDERS) and _is_kana(tokens[-1][-1]):
                tokens[-1] += char
            else:
                tokens.append(char)
            index += 1
            continue
        match = _LATIN_WORD.match(normalized, index)
        if match:
            tokens.append(match.group(0))
            index = match.end()
            continue
        if char in "-_":
            # A hyphen is an explicit English syllable separator, not a lyric itself.
            index += 1
            continue
        index += 1
    return tokens


def _fraction_to_seconds(value: str | None) -> float:
    if not value:
        return 0.0
    return int(value) / (10 ** len(value))


def parse_lyrics(text: str, filename: str = "", language: str = "auto") -> LyricDocument:
    raw = text.replace("\r\n", "\n").replace("\r", "\n").strip("\ufeff \n\t")
    detected_language = detect_lyric_language(raw) if language == "auto" else language
    is_lrc = bool(_LRC_TIMESTAMP.search(raw))
    lines: list[LyricLine] = []
    offset_sec = 0.0

    for source_line in raw.split("\n"):
        source_line = source_line.strip()
        if not source_line:
            continue
        offset_match = re.match(r"^\[offset:([+-]?\d+)\]$", source_line, re.IGNORECASE)
        if offset_match:
            offset_sec = int(offset_match.group(1)) / 1000.0
            continue
        if _LRC_META.match(source_line):
            continue
        stamps = list(_LRC_TIMESTAMP.finditer(source_line))
        cleaned = _LRC_TIMESTAMP.sub("", source_line).strip()
        tokens = tokenize_line(cleaned, detected_language)
        if not tokens:
            continue
        if stamps:
            for stamp in stamps:
                minute, second, fraction = stamp.groups()
                time_sec = int(minute) * 60 + int(second) + _fraction_to_seconds(fraction) + offset_sec
                lines.append(LyricLine(cleaned, list(tokens), max(0.0, time_sec)))
        else:
            lines.append(LyricLine(cleaned, tokens))

    if is_lrc:
        lines.sort(key=lambda item: item.time_sec if item.time_sec is not None else float("inf"))
        timed = [line for line in lines if line.time_sec is not None]
        for index, line in enumerate(timed[:-1]):
            line.end_sec = timed[index + 1].time_sec

    tokens = [token for line in lines for token in line.tokens]
    warnings: list[str] = []
    if not raw:
        warnings.append("没有提供歌词，将导出无歌词音符。")
    elif not tokens:
        warnings.append("歌词中没有识别到可分配的文字。")
    if filename.lower().endswith(".lrc") and not is_lrc:
        warnings.append("文件扩展名是 LRC，但未识别到时间戳，已按普通文本处理。")
    return LyricDocument(raw, "lrc" if is_lrc else "plain", detected_language, lines, tokens, [], warnings)


def mark_probable_slurs(notes: list[NoteEvent]) -> None:
    for index, note in enumerate(notes):
        previous = notes[index - 1] if index else None
        following = notes[index + 1] if index + 1 < len(notes) else None
        close_to_previous = bool(
            previous
            and note.start_sec - previous.end_sec <= 0.06
            and abs(note.pitch_midi - previous.pitch_midi) <= 2.1
        )
        close_to_following = bool(
            following
            and following.start_sec - note.end_sec <= 0.06
            and abs(note.pitch_midi - following.pitch_midi) <= 2.1
        )
        note.is_slur = note.duration_sec < 0.14 and (close_to_previous or close_to_following)


def _assign_tokens(notes: list[NoteEvent], tokens: list[str], fill: str, unmatched: list[str]) -> None:
    token_index = 0
    for note in notes:
        if note.is_slur and token_index > 0:
            note.lyric = fill
        elif token_index < len(tokens):
            note.lyric = tokens[token_index]
            token_index += 1
        else:
            note.lyric = fill
    unmatched.extend(tokens[token_index:])


def _note_phrases(notes: list[NoteEvent], gap_seconds: float = 0.45) -> list[list[NoteEvent]]:
    if not notes:
        return []
    phrases: list[list[NoteEvent]] = [[notes[0]]]
    for note in notes[1:]:
        if note.start_sec - phrases[-1][-1].end_sec >= gap_seconds:
            phrases.append([note])
        else:
            phrases[-1].append(note)
    return phrases


def _phrase_match_cost(line: LyricLine, phrases: list[list[NoteEvent]]) -> float:
    phrase_notes = [note for phrase in phrases for note in phrase]
    attacks = sum(not note.is_slur for note in phrase_notes)
    token_count = len(line.tokens)
    count_cost = abs(attacks - token_count) / max(1, attacks, token_count) * 2.6
    duration = max(0.05, phrase_notes[-1].end_sec - phrase_notes[0].start_sec)
    expected = max(0.25, token_count * 0.32)
    duration_cost = abs(math.log(duration / expected)) * 0.22
    return count_cost + duration_cost + (len(phrases) - 1) * 0.12


def _align_plain_by_phrases(
    notes: list[NoteEvent], document: LyricDocument, fill: str
) -> tuple[list[str], bool]:
    """Globally align lyric lines to note phrases separated by audible rests."""

    lines = [line for line in document.lines if line.tokens]
    phrases = _note_phrases(notes)
    if len(lines) < 2 or len(phrases) < max(2, len(lines) // 3):
        return [], False

    line_count, phrase_count = len(lines), len(phrases)
    infinity = float("inf")
    costs = [[infinity] * (phrase_count + 1) for _ in range(line_count + 1)]
    previous: list[list[tuple[int, int, str, int] | None]] = [
        [None] * (phrase_count + 1) for _ in range(line_count + 1)
    ]
    costs[0][0] = 0.0
    for line_index in range(line_count + 1):
        for phrase_index in range(phrase_count + 1):
            current = costs[line_index][phrase_index]
            if not math.isfinite(current):
                continue
            if phrase_index < phrase_count:
                attacks = sum(not note.is_slur for note in phrases[phrase_index])
                candidate = current + 0.45 + min(1.8, attacks * 0.075)
                if candidate < costs[line_index][phrase_index + 1]:
                    costs[line_index][phrase_index + 1] = candidate
                    previous[line_index][phrase_index + 1] = (line_index, phrase_index, "skip_phrase", 1)
            if line_index < line_count:
                candidate = current + 3.0 + len(lines[line_index].tokens) * 0.08
                if candidate < costs[line_index + 1][phrase_index]:
                    costs[line_index + 1][phrase_index] = candidate
                    previous[line_index + 1][phrase_index] = (line_index, phrase_index, "skip_line", 0)
                for take in (1, 2, 3):
                    if phrase_index + take > phrase_count:
                        break
                    candidate = current + _phrase_match_cost(
                        lines[line_index], phrases[phrase_index : phrase_index + take]
                    )
                    if candidate < costs[line_index + 1][phrase_index + take]:
                        costs[line_index + 1][phrase_index + take] = candidate
                        previous[line_index + 1][phrase_index + take] = (
                            line_index,
                            phrase_index,
                            "match",
                            take,
                        )

    actions: list[tuple[str, int, int, int]] = []
    line_index, phrase_index = line_count, phrase_count
    while line_index or phrase_index:
        step = previous[line_index][phrase_index]
        if step is None:
            return [], False
        old_line, old_phrase, action, take = step
        actions.append((action, old_line, old_phrase, take))
        line_index, phrase_index = old_line, old_phrase
    actions.reverse()
    matched_lines = sum(action == "match" for action, *_ in actions)
    if matched_lines < max(2, math.ceil(line_count * 0.72)):
        return [], False

    unmatched: list[str] = []
    for action, line_index, phrase_index, take in actions:
        if action == "match":
            selected_notes = [
                note
                for phrase in phrases[phrase_index : phrase_index + take]
                for note in phrase
            ]
            _assign_tokens(selected_notes, lines[line_index].tokens, fill, unmatched)
        elif action == "skip_phrase":
            for note in phrases[phrase_index]:
                note.lyric = fill
        elif action == "skip_line":
            unmatched.extend(lines[line_index].tokens)
    return unmatched, True


def align_lyrics(notes: list[NoteEvent], document: LyricDocument, fill: str = "-") -> LyricDocument:
    notes.sort(key=lambda note: (note.start_sec, note.end_sec, note.pitch_midi))
    mark_probable_slurs(notes)
    unmatched: list[str] = []
    if not notes:
        document.unmatched_tokens = list(document.tokens)
        return document

    if document.format == "lrc" and any(line.time_sec is not None for line in document.lines):
        used: set[int] = set()
        timed_lines = [line for line in document.lines if line.time_sec is not None]
        for line_index, line in enumerate(timed_lines):
            window_end = line.end_sec
            if window_end is None:
                window_end = notes[-1].end_sec + 0.001
            candidates = [
                note
                for note in notes
                if note.id not in used and line.time_sec <= note.start_sec < window_end
            ]
            _assign_tokens(candidates, line.tokens, fill, unmatched)
            used.update(note.id for note in candidates)
        for note in notes:
            if note.id not in used:
                note.lyric = fill
        untimed_tokens = [
            token for line in document.lines if line.time_sec is None for token in line.tokens
        ]
        unmatched.extend(untimed_tokens)
    else:
        phrase_unmatched, aligned = _align_plain_by_phrases(notes, document, fill)
        if aligned:
            unmatched.extend(phrase_unmatched)
            document.warnings.append("已按歌词换行和旋律长休止进行粗略分句对齐。")
        else:
            _assign_tokens(notes, document.tokens, fill, unmatched)

    document.unmatched_tokens = unmatched
    if unmatched:
        document.warnings.append(f"有 {len(unmatched)} 个歌词单元未匹配到音符。")
    extra_notes = sum(note.lyric == fill for note in notes)
    if extra_notes:
        document.warnings.append(f"有 {extra_notes} 个延音或多余音符使用“{fill}”占位。")
    return document
