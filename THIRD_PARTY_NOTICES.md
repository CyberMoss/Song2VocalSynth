# Third-party notices

Reviewed for the 0.3.0-alpha.1 source preview on 2026-10-01. Midimidi's original
code is GPL-3.0-only. Third-party material retains its own terms; see [LICENSE](LICENSE),
[NOTICE](NOTICE) and [MODEL_TERMS.md](MODEL_TERMS.md).

The source archive includes six format templates and their notices. It does not
contain model weights, upstream source snapshots, Python, installed packages,
FFmpeg binaries, example songs, lyrics, or user projects. Runtime packages and
models are downloaded separately during local setup. This inventory is not a
complete license bundle for a future binary distribution.

## Incorporated templates and implementation references

### UtaFormatix 3 — Apache-2.0

- Upstream: <https://github.com/sdercolin/utaformatix3>; Copyright 2020 sdercolin.
- Six templates in `app/assets/` are copied without modification from the supplied
  snapshot's `core/src/main/resources/format_templates`: CCS, MusicXML, S5P,
  TSSLN JSON, VPR JSON and VSQX. Fingerprints and provenance are recorded in
  [PROVENANCE.json](app/assets/PROVENANCE.json). The snapshot has no Git metadata;
  its exact upstream commit is unknown and is not asserted here.
- Python exporters also refer to upstream format behavior and time units. The
  Kotlin/JS application is not embedded or started by Midimidi.
- Full [Apache license](licenses/Apache-2.0.txt) and
  [upstream copyright notice](licenses/UtaFormatix-LICENSE.txt) are retained.

### GAME code — MIT

- Upstream: <https://github.com/openvpi/GAME>; Copyright 2026 Team OpenVPI.
- See [GAME-code-MIT.txt](licenses/GAME-code-MIT.txt). Midimidi's ONNX Runtime
  adapter refers to GAME inference behavior. No full upstream source snapshot is
  distributed. Model weights have different terms, described below.

### valuetree-ts — MIT

- Upstream: <https://github.com/sevenc-nanashi/valuetree-ts>.
- Reference package: `@sevenc-nanashi/valuetree-ts` 0.2.1. The JUCE ValueTree wire
  format was an interoperability reference for the project's Python VoiSona
  TSSLN reader/writer. No JavaScript runtime package is bundled.
- Retained [MIT notice](licenses/valuetree-ts-MIT.txt) and
  [upstream NOTICE and LibreSVIP attribution](licenses/valuetree-ts-NOTICE.md).

## Runtime packages installed separately

| Component | Use | License / source |
|---|---|---|
| python-audio-separator 0.44.3 | Vocal separation wrapper | MIT; [upstream](https://github.com/nomadkaraoke/python-audio-separator) |
| ONNX Runtime 1.27.0 | GAME inference, CPU or GPU wheel | MIT; [upstream](https://github.com/microsoft/onnxruntime) |
| PyTorch 2.13.0 / torchvision 0.28.0 | Separation and alignment | BSD-style; [PyTorch](https://github.com/pytorch/pytorch), [vision](https://github.com/pytorch/vision) |
| qwen-asr 0.0.6 | Acoustic lyric alignment | Apache-2.0; [upstream](https://github.com/QwenLM/Qwen3-ASR) |
| dvfile 0.2.0 | DeepVocal binary projects | MulanPSL-2.0; [upstream](https://gitee.com/oxygendioxide/dvfile), [shipped license](licenses/dvfile-MulanPSL-2.0.txt) |
| imageio-ffmpeg 0.6.0 | Locates local FFmpeg | BSD wrapper; executable has separate terms below |

Direct versions are pinned in `requirements*.txt` and `scripts/install_models.py`.
Transitive versions are not fully locked. This table focuses on model and format
integration, not every installed dependency. Installed distributions retain their
licenses and metadata. A binary release must audit and retain notices for its
exact runtime, including native libraries and CUDA components.

### FFmpeg

The fallback executable in the inspected Windows imageio-ffmpeg 0.6.0 wheel is
FFmpeg 7.1 (Gyan essentials), built with `--enable-gpl --enable-version3`.
Its `ffmpeg -L` reports GPL version 3 or later. The wrapper's BSD license does not
replace this license. Shipping that executable requires satisfying the applicable
license and corresponding-source requirements. This source preview does not ship
it. See [FFmpeg legal guidance](https://ffmpeg.org/legal.html).

### Portable Python

First launch downloads pinned Windows x64 Python 3.12.14 from
[Astral python-build-standalone](https://github.com/astral-sh/python-build-standalone).
URL, size and SHA-256 are in `scripts/python_runtime.json`. It is extracted under
`tools/python/` with its upstream materials. This source archive does not contain
that runtime. A future bundled runtime must retain Python and included third-party
notices.

## Models downloaded separately

### Kimberley Jensen Mel-Band RoFormer — MIT

- Default separation model; approximately 871 MiB including configuration.
- [Author project](https://github.com/KimberleyJensen/Mel-Band-Roformer-Vocal-Model)
  and [model repository](https://huggingface.co/KimberleyJSN/melbandroformer).
- Pinned model revision: `ac9b0614ab3cd7f77219e18ba494dfd93956c348`.
  Its [model card](https://huggingface.co/KimberleyJSN/melbandroformer/blob/ac9b0614ab3cd7f77219e18ba494dfd93956c348/README.md)
  explicitly declares MIT. Configuration is pinned to the author's code revision
  `25f44ffb55ee3c301281bba21b2d6d311cb69ae2`.
- Both files have fixed SHA-256 values in `scripts/model_catalog.json`; the
  checkpoint is verified before deserialization. This does not establish the
  license of other similarly named or fine-tuned checkpoints.

### GAME 1.0.3 medium ONNX — CC BY-NC-SA 4.0

- The [GAME 1.0 weights release](https://github.com/openvpi/GAME/releases/tag/v1.0.0)
  specifies [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
  The [1.0.3 ONNX release](https://github.com/openvpi/GAME/releases/tag/v1.0.3)
  identifies its files as exports of those models. The MIT code license does not
  cover the separately licensed weights.
- The installer requires acknowledgment of model terms, downloads the official
  medium archive, and verifies both the archive and individual model files.
- The complete default AI workflow must not be advertised as freely usable for
  commercial purposes. End-user downloading does not remove restrictions or grant
  extra rights. See [MODEL_TERMS.md](MODEL_TERMS.md).

### Qwen3 ForcedAligner 0.6B — Apache-2.0

- [Official model](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B).
- Pinned revision: `c7cbfc2048c462b0d63a45797104fc9db3ad62b7`.
  Its [model card](https://huggingface.co/Qwen/Qwen3-ForcedAligner-0.6B/blob/c7cbfc2048c462b0d63a45797104fc9db3ad62b7/README.md)
  declares Apache-2.0. All required files have fixed SHA-256 fingerprints.
- Aligns user-provided lyrics to separated vocals in a child process, releasing
  runtime and GPU memory on exit. Model and runtime are not bundled here.

## Optional or historical references

- **Basic Pitch 0.4.0**, [Spotify](https://github.com/spotify/basic-pitch), Apache-2.0:
  an explicit diagnostic adapter remains. Its source snapshot and nmp.onnx model
  are not included or downloaded in normal setup. It is not a silent replacement
  for GAME in the default workflow.
- **Ultimate Vocal Remover GUI**, [upstream](https://github.com/Anjok07/ultimatevocalremovergui):
  inspected as a reference. The supplied snapshot had no root LICENSE and mixed
  component notices. No UVR source file is copied into this release; no blanket
  license is asserted for it.
- **BS-RoFormer Viperx-1297**: no longer the default. No explicit checkpoint
  permission was found in the [hosting repository](https://github.com/TRvlvr/model_repo)
  or [release description](https://github.com/TRvlvr/model_repo/releases/tag/all_public_uvr_models).
  It is neither included nor automatically downloaded. Compatibility import only
  accepts known files the user is authorized to use. The wrapper's MIT license
  and a matching hash are not grants of rights for the weights.

No third-party trademark owner is represented as endorsing this project.
