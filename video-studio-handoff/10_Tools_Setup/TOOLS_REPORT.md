# Tools report — Video Studio (Linux cloud container, CPU-only)

Machine: Ubuntu 24.04, Xeon 2.1GHz 4 cores (AVX2/AVX-512), 15GB RAM, **no GPU**, 57GB free at start, Python 3.13, Node 22.
Legend: PASS = functional test run here. PARTIAL = installed/loads but the real workload was not run. Licenses marked (*) are from memory, not verified against the repo's LICENSE file.

| # | Tool | Version | Install type | Result | Size | Limits / license |
|---|---|---|---|---|---|---|
| 1 | FFmpeg | 6.1.1 | system | PASS (H.264 encode, loudnorm, ebur128, mux) | 2MB (+libs) | GPL build (*) |
| 2 | OpenCV | 5.1.0 (headless) | pip | PASS | in venv | Apache-2.0 (*) |
| 3 | PySceneDetect | 0.7.3 | pip | PASS (33 scenes on the reference) | in venv | BSD-3 (*) |
| 4 | OpenAI Whisper | 20250625 | pip | PARTIAL: forward pass on random weights only; **no transcription** (weights host blocked, user declined allowing it) | in venv | MIT (*) |
| 5 | MoviePy | 2.2.1 | pip | PASS | in venv | MIT (*) |
| 6 | Blender | 4.0.2 | system (apt) | PASS (60-frame Cycles 1080x1920 render) | 76MB | GPL (*). Ubuntu build has no OpenImageDenoise; CPU ≈ 8-10 s/frame |
| 7 | Three.js | r187 | npm | PARTIAL: loads in Chromium; no WebGL scene rendered | in node/ 580MB | MIT (*) |
| 8 | Manim | 0.22.1 | pip | PASS (scene rendered) | in venv | MIT (*) |
| 9 | Remotion | 4.0.547 | npm | PASS (final video) | in node/ | **Custom license**: free for individuals/small teams, company license above a size threshold (*) — verify remotion.dev/license |
| 10 | GSAP | 3.15.1 | npm | PARTIAL: loads in Chromium; not used in the test video | in node/ | GSAP standard license (*) |
| 11 | ComfyUI | 0.46.0 (git ef50715) | git clone + pip | PARTIAL: `--cpu --quick-test-for-ci` starts and exits 0; no model, no workflow run | 330MB | GPLv3 (verified) |
| 12 | Transformers | 5.24.1 | pip | PARTIAL: forward pass on a tiny random model; no pretrained model | in venv | Apache-2.0 (*) |
| 13 | Diffusers | 0.43.0 | pip | PARTIAL: forward pass on a tiny random UNet; no real pipeline | in venv | Apache-2.0 (*) |
| 14 | Real-ESRGAN | 0.3.0 (+BasicSR 1.4.2, source-patched for Py3.13) | source | PASS with real RealESRGAN_x4plus weights: 256x256 → 1024x1024 in 78 s on CPU (while Blender was also running) | 64MB weights | BSD-3 (*) |
| 15 | ControlNet | diffusers ControlNetModel + controlnet-aux 0.0.10; lllyasviel source cloned | pip + git | PARTIAL: forward pass (random weights) + Canny preprocessor PASS; **no real ControlNet weights** | in venv | Apache-2.0 (*); weights have their own licenses |
| 16 | ImageMagick | 6.9.12 (`convert`; no `magick` command) | system | PASS | <1MB | ImageMagick license (*) |
| 17 | Audacity | 3.4.2 | system (apt) | PARTIAL: package installed; GUI app, not launched. SoX/FFmpeg/Librosa used instead | 22MB | GPL (*) |
| 18 | Librosa | 1.0.1 | pip | PASS | in venv | ISC (*) |
| 19 | Pillow | 11.3.0 (RAQM+HarfBuzz+FriBidi) | pip | PASS (Arabic RTL with Zain) | in venv | HPND (*) |
| 20 | Lottie (lottie-web) | 5.13.0 | npm | PARTIAL: loads in Chromium; no animation played | in node/ | MIT (*) |

Disk: .venv 8.0GB (mostly torch + CUDA wheels that cannot be used without a GPU), node 580MB, tools 330MB, models 64MB, studio 335MB.

## Not available / needs permission
- Whisper weights (`openaipublic.azureedge.net`), Hugging Face (`huggingface.co`): blocked by the environment network policy.
- Veo, Kling, Runway, fal, Replicate, ElevenLabs API: blocked; no API keys. Google AI API host answers (403 without key).
- ElevenLabs connector: voice list and speech generation work; usage endpoint needs extra permission; no image/video/music.
- Adobe apps, DaVinci Resolve: not installable here.
- Allowed by the user during this session: `elevenlabsusercontent.com` (stored on the Default environment).

## Findings
1. Zain draws Arabic-Indic digits (٧٢) with Latin-like shapes, so "٧٢" looks like "72". The reference video used true Eastern-Arabic shapes. See Quality_Reports/digits_compare.png.
2. A/V sync: impact flash frame 66 (2.200 s) vs audio impact onset 2.195 s = -5 ms (1 frame = 33 ms). Word-level sync of the voiceover against the BPM counter was not measured.
3. Final audio: -14.3 LUFS integrated, true peak -0.9 dBFS after AAC (target was -1.5).
