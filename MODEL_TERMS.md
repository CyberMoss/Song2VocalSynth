# 模型与使用范围

Midimidi 自有代码采用 GPL-3.0-only。模型、音频与歌词不因此改变许可。首版源码和启动包不包含权重、示例歌曲、歌词或任务结果；用户在网页内点击下载即可准备默认模型，不需要手工寻找文件。

| 模型 | 用途与大小 | 适用许可 | 下载来源 |
|---|---|---|---|
| Kimberley Jensen Mel-Band RoFormer | 人声分离，约 871 MiB | 作者模型卡明确标注 MIT | [作者的模型库](https://huggingface.co/KimberleyJSN/melbandroformer) |
| GAME 1.0.3 medium ONNX | 演唱旋律识别，约 187 MiB | CC BY-NC-SA 4.0 | [官方 ONNX 发布](https://github.com/openvpi/GAME/releases/tag/v1.0.3) |
| Qwen3 ForcedAligner 0.6B | 歌词时间对齐，约 1.71 GiB | Apache-2.0 | [官方模型库](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B) |

体积为模型文件的约数，不包含 Python、PyTorch、CUDA、其他依赖和下载缓存。模型源地址、固定 revision 与 SHA-256 在 `scripts/model_catalog.json`。下载先写入临时文件，通过校验后才启用；分离 checkpoint 在反序列化前再次核对指纹。

## GAME 的非商用条件

GAME 的代码是 MIT，权重是另一项授权。[GAME 1.0 权重发布](https://github.com/openvpi/GAME/releases/tag/v1.0.0) 指定 CC BY-NC-SA 4.0，[1.0.3 ONNX 发布](https://github.com/openvpi/GAME/releases/tag/v1.0.3) 说明导出自这组模型。[条款摘要](https://creativecommons.org/licenses/by-nc-sa/4.0/) 包含署名、非商业用途和相同方式共享要求，具体适用范围以完整条款为准。

**当前完整默认 AI 工作流不能宣称可自由商用。** 如果计划用它开展收费服务、商业制作或其他主要面向商业利益的用途，应先取得适用授权或替换这一模型。不是“软件免费提供”就一定属于非商业用途，也不是所有生成文件必然自动变成 CC BY-NC-SA；应分别判断模型使用与素材、输出的权利。

网页中的确认、用户自行下载、文件校验成功均不授予额外许可，也不能绕过模型原有的限制。

## 默认分离模型的来源

默认使用作者 [Mel-Band RoFormer 项目](https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model) 所指向的 KimberleyJSN 模型。固定模型库 revision 为 `ac9b0614ab3cd7f77219e18ba494dfd93956c348`，该 revision 的模型卡标注 MIT；配置取自作者代码仓库固定 revision。该结论针对这两个固定文件，不代表所有同名或微调模型都为 MIT。

旧版 BS-RoFormer Viperx-1297 不再是新用户默认模型。我们未在 [托管仓库](https://github.com/TRvlvr/model_repo) 和 [发布页](https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models) 找到该 checkpoint 的明确许可，首版不自动下载或分发它。现有配置不会未经用户操作被强制替换；从网页完成新模型准备后会改用新默认模型。

## 准备、恢复与离线使用

解压到可写目录并双击 start.bat，在网页确认 GAME 条件后点击“下载并准备”。默认自动选择运行设备；下载失败后可以继续。模型与缓存均在项目目录，歌曲处理期间不下载模型。

需要命令行自动准备时：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1 -WithSeparation -AcceptGameLicense -Device auto
```

高级用户可将自己已获授权的默认模型文件放入对应的 models 子目录，再运行准备流程；匹配清单的文件会通过校验并直接复用。完全离线首次安装还需要提前准备 Python 包和运行时，本预览版尚不提供完整离线安装包。

仅为兼容旧环境，分离准备脚本仍支持显式导入已获授权的 Viperx-1297 checkpoint 与 YAML：

```powershell
.venv\Scripts\python.exe scripts\prepare_separation_model.py --model-file "D:\authorized-models\model_bs_roformer_ep_317_sdr_12.9755.ckpt" --config-file "D:\authorized-models\model_bs_roformer_ep_317_sdr_12.9755.yaml"
```

这不会自动改动当前分离配置，也不是普通用户的安装步骤。仅接受本版清单所识别的文件，指纹不是权利证明。不要加载来源不明的 checkpoint。

第一版不含示例歌曲。公开反馈问题时请勿附上无权再分发的音频、歌词或演唱工程；日志与配置也应先检查是否包含个人路径或身份信息。
