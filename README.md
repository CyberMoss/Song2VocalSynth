# 声轨工坊（Midimidi）

在本机把歌曲转换为独立人声、伴奏和可编辑的演唱工程初稿。导入歌曲与可选歌词，选择目标软件，自动完成人声分离、旋律识别、歌词对齐和格式导出。

当前版本为 **0.3.0-alpha.1，Windows 源码预览版**。本地准备与验收结果见 [开发进度](docs/development_status.md)。自动识别结果需要试听和校对。主项目代码采用 **GPL-3.0-only**，默认工作流使用的 GAME 模型另有非商用限制，见 [模型许可](MODEL_TERMS.md)。

## 开始使用

1. 在 GitHub 仓库页选择 **Code → Download ZIP**，将压缩包**完整解压**到可写目录，例如 `D:\Midimidi`。不要直接在压缩包内启动。
2. 双击 **start.bat**。首次启动自动下载便携 Python 并准备基础环境，随后打开本地网页；无需自己安装 Python、Node.js 或配置路径。
3. 在网页查看三个模型的用途、大小和许可。确认 GAME 的使用条件后，点击 **下载并准备**，等待完成。默认自动选择设备，也可选 CPU。
4. 拖入歌曲，可粘贴歌词或读取 TXT / LRC，选择目标格式，点击 **开始转换**。
5. 试听人声与节拍、校对歌词，下载单个文件或完整压缩包。

首次准备需要联网访问 GitHub、Hugging Face、PyPI 与 PyTorch 官方下载源。模型约 **2.75 GiB**，运行环境和缓存还需额外数 GB；建议先预留 **20 GB** 可用磁盘空间，这不是经过全部硬件验证的最低要求。GPU 包明显大于 CPU 包，CPU 处理通常更慢。

下载中断后点击“继续准备”会复用已校验的文件，模型大文件支持断点续传。刷新或关闭网页不会中断后台准备；关闭启动窗口会停止服务。下次双击 start.bat 并重新点击准备即可继续。文件完整后才启用模型。

准备完成后仍可从顶部“模型管理”修复环境或更换设备。安装期间不能转换歌曲；如果提示运行环境已更改，请关闭启动窗口并重新双击 start.bat。

Python、依赖、模型、缓存和任务结果均位于程序目录内，不做系统级安装。歌曲处理期间不下载模型，音频与歌词不上传云端。首次公开包**不含模型、示例歌曲、歌词、历史任务或本机配置**，只需使用自己有权处理的素材。

## 使用与校对

支持 MP3、WAV、FLAC、M4A、AAC、OGG，界面支持中、英、日。歌词可自动检测中文、日文、英文，TXT / LRC 按内容识别，支持 LRC offset 和同一行多个时间标签。

- 查看最近任务后点“返回编辑”，可继续使用先前选择的歌曲、歌词和导出设置。刷新当前标签页会恢复歌词和设置，需要重新选取歌曲。
- 处理页显示已用时间和分段进度。取消会在下一次可停止的计算节点生效。失败后可重试原曲，也可点“更换歌曲”沿用歌词和设置。
- 调整 BPM、首拍和音符量化时保留原速、半速、倍速候选。支持每次前后移动 50 毫秒、撤销上次调整、恢复原速与首拍。
- 点击整曲波形或输入时间后点“更新试听”，只重建节拍试听和工程信息。逐音符“试听”直接播放人声片段，勾选“循环试听”可反复核对。
- 校对时可以搜索尚未保存的改词。音符草稿暂存在当前浏览器。存在草稿时，单个文件和整包都可以“保存并下载”，也可以明确选择“下载上次保存的版本”。
- 结果页的“追加导出格式”会保留已有目标。改词、调整节拍和追加格式均复用人声与旋律。导出失败时保留上一版文件。

默认使用 Kimberley Jensen 的 Mel-Band RoFormer、GAME 1.0.3 medium ONNX 和 Qwen3 ForcedAligner 0.6B。缺少必要模型或分离失败时会明确报错，不会静默用中置声道或通用乐器转写冒充成功结果。无需导入本地模型；旧 BS-RoFormer 文件导入只保留为高级兼容选项。

## 导出格式

| 目标 | 文件 | 说明 |
|---|---|---|
| MIDI | raw.mid、quantized.mid、lyric.mid | Type-1，UTF-8 歌词 |
| UTAU / OpenUtau | .ustx、可编码时附送 .ust | Unicode USTX；发音由目标声库继续处理 |
| VOCALOID | .vpr、.vsqx、可编码时附送 .vsq | V5/6、V4 与旧版格式 |
| Synthesizer V | .svp、.s5p | 当前及旧版工程 |
| CeVIO | .ccs | Song 工程 |
| ACE Studio | .ufdata | 不生成加密的 .acep |
| DeepVocal | .dv | 二进制工程 |
| VoiSona | .tssln | 歌声工程 |
| MusicXML | .musicxml | 通用乐谱交换 |

每个任务还提供 vocals.wav、instrumental.wav、节拍试听、notes.csv、project.json 和处理摘要。输出位于 `outputs/<任务编号>/exports/`。

“下载全部”只包含已登记的导出文件。需要排查问题时，可在“处理日志”中单独下载诊断摘要。工程数据包含歌曲名称、音符和所填歌词，请在分享前检查。

## 已知限制

- 本版首先支持 Windows 10/11 x64，尚未完成干净虚拟机、多种 CPU/GPU 和目标歌声软件的全面验收。
- 自动设备选择使用驱动所报告的 CUDA 支持版本；选择失败时可重试 CPU。自动识别不等于硬件兼容性保证。
- 歌词对齐需要用户提供文本，不会猜测未知语言、方言歌词或通用音标；无歌词时仍可导出旋律。
- 自动节拍和歌词对齐可能不准确，部分歌词需要手工校对；尚无钢琴卷帘音高、时值拖动编辑。
- UST 和旧 VSQ 受 CP932 / Shift-JIS 编码限制，不可无损编码时不生成；Unicode 版本保留原文。
- 结构回读通过不能替代在目标软件内导入、试听和声库适配。
- 服务仅供本人在本机使用，不应暴露到公网。详情见 [SECURITY.md](SECURITY.md)。

## 开发与验证

普通用户使用 start.bat；开发者可先运行 setup.bat，然后执行：

```powershell
. ./scripts/environment.ps1
.venv\Scripts\python.exe scripts\build_source_release.py
```

开发服务器可用 `npm run dev`，不需要安装前端 npm 依赖；支持 `PORT` 环境变量。启动脚本使用项目内 Python 3.12，下载地址与 SHA-256 固定在 scripts/python_runtime.json。

自动化模型准备入口：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1 -WithSeparation -AcceptGameLicense -Device auto
```

`-AcceptGameLicense` 仅表示已了解并遵守条件，不授予额外使用权。验证任务导出：

```powershell
.venv\Scripts\python.exe scripts\validate_output.py "outputs\<任务编号>"
```

阅读 [发布状态](docs/release_readiness.md)、[更新记录](CHANGELOG.md) 与 [贡献指南](CONTRIBUTING.md)。GitHub Actions 检查脚本语法并生成源码包、文件清单与校验值。

## 许可与来源

Copyright 2026 CyberMoss。自己的代码采用 [GPL-3.0-only](LICENSE)：允许商用；分发受其约束的修改版或衍生软件时，需要按 GPL 提供对应源码等。个人内部修改不要求向全世界公开，单纯通过网络提供服务也不会自动触发 AGPL 式要求。见 [许可证选择说明](docs/license_choice.md)。

模型、格式模板和第三方运行库适用各自条款。模板来自 UtaFormatix 3，保留 Apache-2.0；GAME 权重适用 CC BY-NC-SA 4.0，不能因为主项目允许商用就将完整默认工作流视为可自由商用。来源、版权与完整文本见 [第三方声明](THIRD_PARTY_NOTICES.md)、[NOTICE](NOTICE) 和 [licenses/](licenses/)。
