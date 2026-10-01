# Vocal MIDI 一键扒谱工具：Codex 开发规格文档

## 0. 项目目标

开发一个本地运行的半自动工具，用于“术力口 / 合成歌声调音前处理”。用户导入一首本地歌曲后，工具自动完成以下流程：

1. 读取本地音频文件。
2. 自动分离人声和伴奏，至少导出 `vocals.wav` 与 `instrumental.wav`。
3. 自动分析 BPM、拍点、首拍 / 小节强拍候选，不要求用户手动输入 BPM。
4. 对分离出的人声进行旋律转 MIDI / 音符事件提取。
5. 允许用户粘贴整段歌词，工具自动粗略分配歌词到音符上。
6. 导出可用于后续调音软件的文件：带歌词 MIDI、普通 MIDI、音符 CSV、工程 JSON、伴奏、人声。
7. 提供最少量的纠错入口：用户不用懂 BPM，只需要能听出来节拍网格是否贴合，并能点按钮修正。

## 1. 当前用户已下载 / 准备使用的工具

用户目前已经下载：

- UVR / Ultimate Vocal Remover：用于人声分离、伴奏导出。
- GAME / Generative Adaptive MIDI Extractor：优先用于 singing voice → MIDI。
- Basic Pitch：备用 audio → MIDI 工具。
- UtaFormatix：用于后续工程格式转换参考或手动转换。

Codex 需要先检查本机实际路径和可运行方式，不能假设这些工具已经配置进 PATH。

## 2. 不做什么

第一版不要做以下事情：

- 不训练新模型。
- 不自己实现深度学习人声分离模型。
- 不自己实现复杂 singing voice transcription 模型。
- 不强迫用户填写 BPM、拍号、第一拍。
- 不依赖在线服务。
- 不内置 YouTube / B站 / Spotify 等在线下载功能。
- 不承诺 100% 自动正确；要提供可听、可改、可重新生成的流程。
- 不把 UtaFormatix 当作必需自动后端；它可以作为可选手动转换或后续自动化目标。


## 2.1 源码复用原则

这个项目允许直接复用、修改和拼接参考仓库源码，但不要无规则复制粘贴。Codex 必须按以下优先级处理：

```text
1. 官方公开 Python API / 可 import 模块
2. 官方命令行入口
3. 将必要源码复制进 vendor/ 并封装
4. 最后才考虑调用原项目 GUI
```

目标不是保持各项目原有 GUI，而是抽取其“推理核心、文件解析和格式转换核心”。

### GAME

优先直接复用 GAME 暴露的 inference API，而不是每次启动 `infer.py` 子进程。如果直接 import 遇到环境、全局状态或模型加载问题，再退回 CLI adapter。

建议：

```text
vendor/GAME/                    # git submodule 或固定版本源码
app/services/transcription/game_service.py
```

`game_service.py` 负责：

- 模型只加载一次。
- 多任务复用同一模型实例。
- 输入 vocals.wav。
- 返回统一 NoteEvent 列表。
- 同时保留 GAME 原始 MIDI / CSV 结果。
- 捕获显存不足和模型加载失败。
- 必要时自动切换 CPU。

### Basic Pitch

优先直接 import：

```python
from basic_pitch.inference import predict
```

或：

```python
from basic_pitch.inference import predict_and_save
```

不要为每个文件反复启动命令行进程。Basic Pitch 作为 GAME 失败时的 fallback，也允许用户手动比较两个结果。

### UVR

不要复用 UVR 的 Tkinter GUI 页面。只抽取音频分离所需的模型加载、推理与音频写出逻辑，或者使用已经封装好的 `audio-separator` Python API。

第一版推荐：

```text
优先：audio-separator Python API / CLI
其次：从 UVR 源码中抽取必要推理模块
不做：自动点击 UVR GUI
```

如果直接从 UVR 仓库复制代码，必须把它隔离在：

```text
vendor/uvr_core/
```

业务代码只能通过统一 `SourceSeparator` 接口访问，禁止在 API route 或前端逻辑中直接依赖 UVR 内部类。

### UtaFormatix

UtaFormatix 3 使用 Kotlin/JS + React。不要把整个 UtaFormatix 页面嵌进本项目，也不要让 Python 后端启动另一套 Gradle 服务。

可以采取两种方式：

```text
方案 A：先只导出 lyric.mid / UFData，让用户自行转换。
方案 B：抽取并复用 UtaFormatix core 中需要的格式解析与导出代码，
        单独构建为 JavaScript bundle，在前端本地运行。
```

第一版优先方案 A；当核心管线稳定后再做方案 B。

### Git submodule 与 vendor

开发阶段优先使用 git submodule 或 subtree 固定上游版本：

```text
vendor/GAME
vendor/utaformatix3
```

对只复制少量文件的仓库，在文件头保留原版权声明，并在 `THIRD_PARTY_NOTICES.md` 中记录：

```text
项目名
上游仓库地址
固定 commit / release
许可证
复制或修改了哪些文件
是否包含模型权重
```

禁止只复制文件后删除原 LICENSE、版权头或来源记录。

### 许可证与模型权重

当前计划中的仓库代码许可证较宽松，但代码许可证和模型权重许可证必须分别检查：

```text
GAME：MIT
UVR GUI 代码：MIT，使用其模型时保留项目与开发者署名
Basic Pitch：Apache-2.0
UtaFormatix3：Apache-2.0
```

即使工具只供自己使用，也保留：

```text
vendor/LICENSES/
THIRD_PARTY_NOTICES.md
```

如果以后把程序、安装包或模型发给别人，重新逐项检查模型权重、第三方库和字体等资源的分发许可。

## 3. 最终技术方案：本地 HTML 应用

第一版直接做成“HTML 前端 + 本地 Python 后端”，不需要先做 CLI 再重写界面。

启动方式：

```text
双击 start.bat
→ Python 启动本地服务，例如 http://127.0.0.1:17835
→ 自动打开默认浏览器
→ 用户在网页中导入歌曲、粘贴歌词、预览和导出
```

推荐技术栈：

```text
后端：Python 3.11 或 3.12
Web 服务：FastAPI + Uvicorn
前端：原生 HTML/CSS/JavaScript，或 React/Vite
音频播放：HTMLAudioElement / Web Audio API
波形显示：wavesurfer.js，可选
MIDI 处理：mido + pretty_midi
音频处理：FFmpeg + librosa / soundfile
长任务：后端 job queue + 前端轮询或 WebSocket
```

不建议第一版使用纯浏览器方案。GAME、UVR 模型和 Python 版 Basic Pitch 都依赖本地 Python、PyTorch、模型文件与文件系统；浏览器只负责 UI，推理必须在本地后端执行。

也不建议第一版使用 Electron。浏览器 + localhost 已经足够；如果以后需要打包成单个桌面程序，可以再套 Tauri 或 Electron。

推荐结构：

```text
vocal-midi-pipeline/
  app/
    main.py
    config.py
    pipeline.py
    models.py
    jobs.py
    api/
      routes_jobs.py
      routes_settings.py
      routes_files.py
      schemas.py
    adapters/
      ffmpeg_adapter.py
      separator_adapter.py
      game_adapter.py
      basicpitch_adapter.py
      beat_adapter.py
      lyric_adapter.py
      midi_adapter.py
      export_adapter.py
    services/
      source_separation/
      transcription/
      beat_tracking/
      lyric_alignment/
      format_conversion/
    web/
      index.html
      assets/
      js/
      css/
  vendor/
    GAME/
    basic_pitch/
    uvr_core/
    utaformatix_core/
    LICENSES/
  scripts/
    start.bat
    setup.bat
    check_environment.py
  outputs/
  config.example.json
  requirements.txt
  THIRD_PARTY_NOTICES.md
  README.md
```

## 4. 核心用户流程

用户视角的流程必须尽量简单：

```text
1. 选择歌曲文件：mp3 / wav / flac / m4a。
2. 粘贴歌词，可选；不粘贴也能先导出无歌词 MIDI。
3. 点击“开始分析”。
4. 工具自动生成：
   - vocals.wav
   - instrumental.wav
   - raw.mid
   - quantized.mid
   - lyric.mid
   - notes.csv
   - project.json
5. 工具播放一小段“歌曲 + 节拍提示音”预览。
6. 用户只需要判断：节拍贴不贴？
7. 如果不贴，用户可以点：
   - 慢一倍
   - 快一倍
   - 整体提前
   - 整体延后
   - 把当前位置设为第一拍
   - 把当前位置设为小节强拍
   - 重新分析副歌 / 鼓最明显的一段
8. 用户确认后，工具重新生成最终导出文件。
```

注意：界面上不要要求用户理解 offset、tempo map、downbeat 等术语。内部可以用这些概念，UI 要用“节拍提前一点”“节拍延后一点”“这里是第一拍”“这里是小节开头”。

## 5. 输入文件要求

支持输入：

- `.wav`
- `.mp3`
- `.flac`
- `.m4a`
- `.aac`，可选

所有输入统一用 FFmpeg 转成内部标准 wav：

```text
sample_rate: 44100 Hz
channels: stereo 或 mono，视后续工具要求而定
bit_depth: 16-bit PCM 或 float32
```

内部标准文件命名：

```text
outputs/<job_id>/
  input/
    original.ext
    normalized.wav
  stems/
    vocals.wav
    instrumental.wav
    drums.wav              # 可选，如果分离模型支持
    bass.wav               # 可选
    other.wav              # 可选
  analysis/
    beat_grid.json
    candidates.json
    raw_game.mid
    raw_game.csv
    raw_basicpitch.mid
    raw_basicpitch.csv
  exports/
    raw.mid
    quantized.mid
    lyric.mid
    notes.csv
    project.json
    instrumental.wav
    vocals.wav
  logs/
    pipeline.log
    errors.json
```

`job_id` 使用时间戳 + 安全文件名，例如：

```text
20260709_120301_songtitle
```

## 6. 配置文件

需要提供 `config.json`，示例：

```json
{
  "paths": {
    "ffmpeg": "ffmpeg",
    "uvr": "",
    "audio_separator": "audio-separator",
    "game_repo": "D:/Tools/GAME",
    "game_model": "D:/Tools/GAME/models/model.pt",
    "basic_pitch": "basic-pitch",
    "utaformatix": ""
  },
  "separation": {
    "backend": "auto",
    "preferred_model": "",
    "export_instrumental": true,
    "export_vocals": true,
    "export_drums_if_available": true
  },
  "transcription": {
    "preferred_backend": "game",
    "fallback_backend": "basicpitch",
    "game_output_formats": ["mid", "csv", "txt"],
    "basicpitch_save_note_events": true
  },
  "beat": {
    "auto_detect": true,
    "allow_manual_override": true,
    "default_time_signature": "4/4",
    "candidate_count": 3,
    "quantize_grid": "1/16",
    "preserve_unquantized": true
  },
  "lyrics": {
    "enabled": true,
    "language": "auto",
    "chinese_mode": "character",
    "japanese_mode": "kana_or_character",
    "english_mode": "word",
    "fill_extra_notes_with": "-",
    "rest_token": "SP"
  },
  "export": {
    "midi_with_lyrics": true,
    "midi_plain": true,
    "csv": true,
    "json": true,
    "copy_stems": true
  }
}
```

如果路径为空，程序启动时要在 UI 中提示用户设置，不要直接崩溃。

## 7. 人声分离模块

### 7.1 目标

必须导出：

```text
vocals.wav
instrumental.wav
```

如果后端支持，也导出：

```text
drums.wav
bass.wav
other.wav
```

伴奏导出是核心需求，不能只导出人声。

### 7.2 后端策略

实现统一接口：

```python
class SourceSeparator:
    def separate(self, input_wav: Path, output_dir: Path) -> SeparationResult:
        ...
```

`SeparationResult`：

```python
@dataclass
class SeparationResult:
    vocals_path: Path
    instrumental_path: Path
    drums_path: Path | None = None
    bass_path: Path | None = None
    other_path: Path | None = None
    backend: str = ""
    model_name: str = ""
    warnings: list[str] = field(default_factory=list)
```

优先级：

1. 如果存在可脚本调用的 `audio-separator`，优先使用它，因为它更适合被本工具自动调用。
2. 如果只有 UVR GUI，不要强行操控 GUI。第一版可提示用户改用 `audio-separator` CLI，或提供“导入已分离 vocals / instrumental”的手动入口。
3. 如果用户以后安装 Demucs，可作为备选后端。

Codex 要注意：UVR GUI 本体不一定适合作为自动化命令行后端。不要把 GUI 自动点击当作第一版方案。

### 7.3 分离输出识别

不同模型输出文件名可能不同。实现一个扫描器，在 output_dir 中按关键词找：

- vocals: `vocal`, `vocals`, `voice`
- instrumental: `instrumental`, `inst`, `karaoke`, `no_vocals`
- drums: `drums`
- bass: `bass`
- other: `other`

如果识别失败，要求用户在 UI 里手动选择对应文件，并把选择写入 `project.json`。

## 8. 自动 BPM / 拍点 / 小节强拍分析

### 8.1 基本原则

用户不想填 BPM，也不一定知道第一拍。工具必须自动猜。

但是自动猜可能错，所以必须提供“听觉确认 + 极简纠偏”机制。

节拍分析不要只跑人声。优先级：

1. full mix / normalized.wav
2. instrumental.wav
3. drums.wav，如果存在
4. vocals.wav 只作为低优先级参考

原因：人声经常抢拍、拖拍、自由延音，直接拿人声推 BPM 容易不稳定。

### 8.2 第一版实现

实现 `BeatAnalyzer`：

```python
class BeatAnalyzer:
    def analyze(self, audio_paths: list[Path], output_dir: Path) -> BeatAnalysisResult:
        ...
```

`BeatAnalysisResult`：

```python
@dataclass
class BeatCandidate:
    bpm: float
    beat_times: list[float]
    downbeat_time: float | None
    time_signature: str
    confidence: float
    source: str
    notes: str = ""

@dataclass
class BeatAnalysisResult:
    selected: BeatCandidate
    candidates: list[BeatCandidate]
    warnings: list[str]
```

第一版可用 librosa 作为默认节拍检测库。若 Essentia 可安装，则增加 Essentia 作为第二候选来源。后续可再接 BeatNet / madmom / beat_this。

### 8.3 候选机制

不要只输出一个 BPM。必须生成至少 3 个候选：

- 原始候选，例如 174 BPM。
- 半速候选，例如 87 BPM。
- 倍速候选，例如 348 BPM 或更合理的倍速版本。
- 不同 offset / first beat 候选。

候选输出到：

```text
analysis/candidates.json
analysis/beat_grid.json
```

示例：

```json
{
  "selected_index": 0,
  "candidates": [
    {
      "bpm": 174.0,
      "time_signature": "4/4",
      "beat_times": [0.82, 1.16, 1.51],
      "downbeat_time": 0.82,
      "confidence": 0.91,
      "source": "instrumental_librosa"
    },
    {
      "bpm": 87.0,
      "time_signature": "4/4",
      "beat_times": [0.82, 1.51, 2.20],
      "downbeat_time": 0.82,
      "confidence": 0.87,
      "source": "derived_half_time"
    }
  ]
}
```

### 8.4 纠偏操作

实现这些操作：

```text
select_candidate(index)
half_tempo()
double_tempo()
shift_grid(seconds)
set_first_beat(time_seconds)
set_downbeat(time_seconds)
reanalyze_region(start_seconds, end_seconds)
```

这些操作修改 `beat_grid.json`，并触发重新量化 / 重新导出 MIDI。不要要求用户重新跑整个人声分离。

### 8.5 预览音频

生成一个节拍预览音频：

```text
exports/preview_click.wav
```

内容：

- 原曲或伴奏音量降低。
- 叠加短促节拍提示音。
- 小节强拍提示音和普通拍提示音不同。
- 只生成 10–20 秒预览即可。
- UI 允许用户选择预览起点，默认选副歌或能量较高片段；第一版可默认从 30 秒开始，如果歌曲不足 30 秒则从 0 秒开始。

## 9. 人声转 MIDI 模块

### 9.1 首选 GAME

GAME 是主后端。封装命令：

```bash
python infer.py extract <vocals.wav> -m <model.pt> --output-formats mid,txt,csv
```

实际参数以用户本机 GAME 版本的 `python infer.py extract --help` 为准。Codex 需要写检测逻辑：

1. 检查 `game_repo` 是否存在。
2. 检查 `infer.py` 是否存在。
3. 检查 `game_model` 是否存在。
4. 运行一次 `python infer.py extract --help`，保存输出到日志。
5. 调用失败时，记录 stderr，并 fallback 到 Basic Pitch。

输出文件复制 / 规范化命名为：

```text
analysis/raw_game.mid
analysis/raw_game.csv
analysis/raw_game.txt
```

### 9.2 备用 Basic Pitch

Basic Pitch 作为备用后端。封装命令：

```bash
basic-pitch <output-directory> <input-audio-path> --save-note-events
```

输出规范化命名为：

```text
analysis/raw_basicpitch.mid
analysis/raw_basicpitch.csv
```

Basic Pitch 比 GAME 更泛用，遇到人声滑音、装饰音、颤音时可能更碎。因此它默认只在 GAME 失败、或用户手动选择时使用。

### 9.3 结果统一模型

无论 GAME 还是 Basic Pitch，最终要转换成统一内部结构：

```python
@dataclass
class NoteEvent:
    id: int
    start_sec: float
    end_sec: float
    pitch_midi: float
    pitch_name: str
    velocity: int = 64
    lyric: str = ""
    is_slur: bool = False
    source: str = ""
    confidence: float | None = None
```

输出 `notes.csv`：

```csv
id,start_sec,end_sec,duration_sec,pitch_midi,pitch_name,start_tick,end_tick,lyric,is_slur,source,confidence
1,0.820,1.050,0.230,60,C4,0,240,你,false,game,
```

## 10. 量化与节拍网格映射

### 10.1 保留两份 MIDI

必须导出两份：

```text
raw.mid
quantized.mid
```

`raw.mid` 保留转写工具原始时间，尽量不改。

`quantized.mid` 按 beat grid 对齐，方便导入调音工具后不乱飘。

### 10.2 秒到 tick 的换算

内部建议使用 PPQ = 480。

如果 BPM 固定：

```text
seconds_per_beat = 60 / bpm
tick = round((time_sec - first_beat_sec) / seconds_per_beat * 480)
```

如果后续支持 tempo map，则使用分段 tempo。第一版可以先使用固定 BPM + offset。

### 10.3 量化规则

默认量化粒度：

```text
1/16
```

可选：

```text
1/8
1/16
1/32
不量化
```

量化时注意：

- 音符开始点吸附到最近网格。
- 音符结束点吸附到最近网格，但最短音长不能小于一个最小阈值。
- 如果两个音符量化后重叠，需要截断前一个音符或略微后移后一个音符。
- 如果音符非常短，可能是颤音碎片，可合并到相邻同音或近似音高音符。第一版只做简单合并，默认关闭高级合并。
- 保留量化前字段，方便回退。

`project.json` 中同时保存 raw 与 quantized。

## 11. 歌词自动填入

### 11.1 输入

用户可以粘贴整段歌词：

```text
你给我的所有
我都记得
...
```

支持清理：

- 去掉空行。
- 去掉标点，或把标点作为分句边界。
- 支持中文、日文、英文。
- 第一版不做复杂 ASR，不从歌曲里自动听写歌词。用户提供歌词文本即可。

### 11.2 分词策略

自动语言判断：

```python
def detect_lyric_language(text: str) -> Literal["zh", "ja", "en", "mixed"]:
    ...
```

中文：

- 默认按汉字逐字分配。
- 英文、数字保留为单独 token。
- 标点作为分句边界，不分配给音符。

日文：

- 第一版可按假名 / 汉字字符分配。
- 如果用户提供罗马音，也按空格分 token。
- 不要求第一版自动假名转换。

英文：

- 第一版按单词分配。
- 可选：如果音符数明显多于单词数，允许用户用空格或连字符手动拆音节。
- 不要第一版强行做复杂英文音节切分。

### 11.3 音符匹配策略

最简单可靠的第一版：

```text
一个 lyric token 分配给一个非 slur 音符。
如果音符多于歌词 token，多余音符填 "-".
如果歌词 token 多于音符，多余歌词放到 unmatched_lyrics。
```

进阶但仍可做：

- 如果连续短音符 pitch 接近，可能是一个字的转音，后续音符 lyric 用 `-`。
- 如果用户歌词中有空格或换行，作为短语边界，尽量匹配到长休止或句尾。
- 如果 note duration 很短且前后音高接近，默认标记为 slur，不消耗歌词 token。

### 11.4 导出歌词

`lyric.mid` 必须包含歌词 meta event。普通 MIDI 播放器不一定显示，但调音 / 转换工具可能读取。

同时在 `notes.csv` 与 `project.json` 中保存歌词字段。

`project.json` 示例：

```json
{
  "lyrics": {
    "raw_text": "你给我的所有\n我都记得",
    "tokens": ["你", "给", "我", "的", "所", "有", "我", "都", "记", "得"],
    "unmatched_tokens": []
  },
  "notes": [
    {
      "id": 1,
      "start_sec": 0.82,
      "end_sec": 1.05,
      "pitch_midi": 60,
      "start_tick": 0,
      "end_tick": 240,
      "lyric": "你",
      "is_slur": false
    }
  ]
}
```

## 12. 导出格式

第一版必须导出：

```text
exports/vocals.wav
exports/instrumental.wav
exports/raw.mid
exports/quantized.mid
exports/lyric.mid
exports/notes.csv
exports/project.json
```

可选导出：

```text
exports/preview_click.wav
exports/README.txt
```

`README.txt` 内容包含：

- 输入文件名。
- 使用的人声分离后端与模型。
- 使用的 MIDI 提取后端。
- 推测 BPM。
- 推测第一拍 / 小节强拍位置。
- 是否量化。
- 歌词匹配情况，例如“歌词 token 120 个，音符 126 个，多余音符 6 个已填 -”。

### 12.1 UtaFormatix / OpenSVIP 相关

第一版不要强制自动调用 UtaFormatix，因为 UtaFormatix 主要是 Web / 前端应用，不一定有稳定 CLI。可以做这些事情：

1. 在导出目录里保存 `lyric.mid`，供用户手动导入 UtaFormatix。
2. 在 README 中提示用户可用 UtaFormatix 手动转换为 USTX / SVP / VSQX / UFData。
3. 后续如果接入 OpenSVIP Console 或其他命令行转换器，再做自动格式转换。

如果 Codex 找到本机可用的 OpenSVIP Console，则可做可选插件：

```bash
OpenSvip.Console.exe -i mid -o ustx lyric.mid output.ustx
```

但这必须是可选功能，失败不能影响主流程。

## 13. UI 要求

第一版 UI 可以很简单，但必须包括：

### 13.1 首页

字段：

- 歌曲文件选择。
- 歌词输入框。
- 语言选择：自动 / 中文 / 日文 / 英文。
- 输出目录选择。
- “开始分析”按钮。

高级设置折叠：

- 人声分离后端：auto / audio-separator / manual stems。
- MIDI 提取后端：GAME / BasicPitch / auto。
- 量化粒度：不量化 / 1/8 / 1/16 / 1/32。
- 导出格式勾选。
- 工具路径设置。

### 13.2 分析结果页

显示：

- 分离结果：人声、伴奏是否生成。
- BPM 候选：方案 A / B / C，不要只显示技术参数。
- 当前选择的方案。
- 音符数量。
- 歌词 token 数量。
- 匹配状态：刚好 / 音符多 / 歌词多。
- 导出文件列表。

提供按钮：

- 播放预览。
- 选择候选 A/B/C。
- 慢一倍。
- 快一倍。
- 节拍提前一点。
- 节拍延后一点。
- 把当前播放位置设为第一拍。
- 把当前播放位置设为小节开头。
- 重新导出。

### 13.3 日志页

显示 pipeline 日志，不要只在控制台输出。用户需要能复制错误给开发者。

## 14. 错误处理

必须处理：

- FFmpeg 不存在。
- 输入文件无法读取。
- UVR / audio-separator 不存在。
- GAME 路径错误。
- GAME 模型文件不存在。
- GAME 执行失败。
- Basic Pitch 执行失败。
- 没有人声输出文件。
- 没有伴奏输出文件。
- BPM 检测失败。
- MIDI 文件为空。
- 歌词为空。
- 歌词 token 与音符数量差距过大。
- 输出目录不可写。

错误信息必须用户能看懂。例如：

```text
没有找到 GAME 的 infer.py。请在设置里把 game_repo 指向 GAME 仓库根目录。
```

不要只显示 Python traceback。traceback 写入日志即可。

## 15. 日志与可复现性

每个 job 必须保存：

```text
logs/pipeline.log
logs/commands.json
logs/errors.json
config.snapshot.json
```

`commands.json` 保存实际执行过的命令：

```json
[
  {
    "step": "game_extract",
    "cmd": "python infer.py extract ...",
    "cwd": "D:/Tools/GAME",
    "returncode": 0
  }
]
```

这样方便以后排查为什么某首歌失败。

## 16. 分阶段开发计划

### Phase 1：跑通核心管线与最小 HTML 页面

目标：启动本地服务后，能在浏览器完成一次完整任务。

必须实现：

- `start.bat` 启动 FastAPI，并自动打开浏览器。
- HTML 文件选择与歌词输入。
- 创建 job 并显示处理进度。
- FFmpeg 标准化。
- 调用 source separation，或支持手动导入 vocals/instrumental。
- 调用 GAME。
- Basic Pitch fallback。
- 自动 BPM 检测，至少用 librosa。
- raw.mid / quantized.mid / lyric.mid / notes.csv / project.json 导出。
- vocals.wav / instrumental.wav 复制到 exports。
- 网页显示导出文件和可读日志。

### Phase 2：补齐试听与纠偏

目标：用户无需理解 BPM 即可确认并修正节拍。

必须实现：

- 波形与播放进度。
- 叠加节拍提示音预览。
- 节拍候选 A/B/C。
- 快一倍 / 慢一倍。
- 提前 / 延后。
- 将当前播放位置设为第一拍 / 小节开头。
- 修改后只重新量化与导出，不重新分离和转写。

### Phase 3：增强节拍与歌词

目标：减少手修。

可做：

- Essentia 节拍候选。
- 鼓 stem 优先分析。
- 副歌 / 高能量片段自动选择预览。
- 更好的 slur 判断。
- 中日英混合歌词处理。
- USTX / SVP / VSQX 自动导出插件。

## 17. 验收标准

MVP 完成的定义：

1. 用户选择一首本地音频，点击开始后，能在输出目录看到：
   - vocals.wav
   - instrumental.wav
   - raw.mid
   - quantized.mid
   - lyric.mid
   - notes.csv
   - project.json
2. 用户不填写 BPM，也能得到一个自动 beat grid。
3. 用户粘贴中文歌词后，`lyric.mid` 和 `notes.csv` 中有歌词。
4. GAME 失败时，Basic Pitch 能 fallback。
5. 伴奏一定导出。
6. 所有外部命令和错误都写入日志。
7. 如果某一步失败，界面给出可理解的错误，而不是直接崩溃。
8. 不需要联网即可处理本地文件，除非用户自己选择安装依赖或下载模型。

## 18. Codex 开工顺序

请 Codex 按以下顺序实现。HTML 页面从第一阶段就存在，但先保持简单，不要先做视觉设计：

1. 建项目结构与 `THIRD_PARTY_NOTICES.md`。
2. 将 GAME 作为 git submodule / vendor 固定版本接入。
3. 安装 Basic Pitch 为 Python 依赖，优先直接 import。
4. 确定 UVR 分离后端：
   - 优先测试 `audio-separator` API；
   - 不行再抽取 UVR 推理核心；
   - 同时保留 manual stems 模式。
5. 写 `config.py`，读取 / 保存 config。
6. 写 `models.py`，定义 `JobState`、`NoteEvent`、`BeatCandidate`、`ProjectData`。
7. 写 `ffmpeg_adapter.py`，完成输入标准化。
8. 写 `game_service.py`，优先直接 import GAME inference API，失败再做 CLI adapter。
9. 写 `basicpitch_service.py`，直接调用 `predict` / `predict_and_save`。
10. 写 `separator_service.py`。
11. 写 `beat_adapter.py`，用 librosa 生成 BPM、beats、候选。
12. 写 `lyric_adapter.py`。
13. 写 `midi_adapter.py`。
14. 写 `pipeline.py` 与 job 状态管理。
15. 写 FastAPI 接口：
    ```text
    POST /api/jobs
    GET  /api/jobs/{id}
    GET  /api/jobs/{id}/files
    POST /api/jobs/{id}/beat-adjustment
    GET  /api/settings
    PUT  /api/settings
    ```
16. 写最小 `index.html`：
    - 文件选择；
    - 歌词输入；
    - 开始按钮；
    - 进度；
    - 结果与下载。
17. 写 `start.bat`，检查环境、启动后端、打开浏览器。
18. 核心流程稳定后再加波形、试听和精细纠偏。

## 19. 备注

用户的核心痛点不是“完全自动生成完美工程”，而是“不想从零扒谱”。所以工具设计重点是：

- 自动生成一个可修的初稿。
- 保留人声、伴奏、原始 MIDI、量化 MIDI、歌词 MIDI。
- 节拍网格可听、可选、可重生成。
- 歌词粗填即可，不要求全准。
- 不要让用户先懂 BPM / 首拍 / offset 才能开始。
