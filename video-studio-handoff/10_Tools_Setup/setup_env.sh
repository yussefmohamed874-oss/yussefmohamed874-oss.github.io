#!/usr/bin/env bash
# Rebuilds the video production environment (Ubuntu 24.04, root). Idempotent.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"; mkdir -p logs fonts
export DEBIAN_FRONTEND=noninteractive
need=(sox libsox-fmt-all librsvg2-bin inkscape fonts-noto-core fonts-noto-ui-core fonts-hosny-amiri tesseract-ocr tesseract-ocr-ara libcairo2-dev pkg-config libpango1.0-dev python3-dev build-essential blender audacity libegl1 libgl1 libglu1-mesa libxi6 libxrender1 libxkbcommon0 libsm6 libxxf86vm1 xvfb ffmpeg imagemagick)
missing=(); for p in "${need[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p"); done
if [ ${#missing[@]} -gt 0 ]; then apt-get update -qq; apt-get install -y --no-install-recommends "${missing[@]}"; fi
[ -d .venv ] || uv venv --python 3.13 .venv
. .venv/bin/activate
uv pip install -q numpy pillow scipy scikit-image opencv-python-headless moviepy "scenedetect[opencv-headless]" librosa soundfile pydub audioop-lts cairosvg python-bidi arabic-reshaper fonttools imageio imageio-ffmpeg playwright requests manim
for w in Black ExtraBold Bold Regular Light; do [ -s fonts/Zain-$w.ttf ] || curl -sfo fonts/Zain-$w.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/zain/Zain-$w.ttf; done
mkdir -p node && cd node
[ -f package.json ] || echo '{"name":"video-studio-node","private":true,"version":"1.0.0","type":"module"}' > package.json
npm install --no-audit --no-fund --loglevel=error remotion @remotion/cli @remotion/renderer @remotion/bundler react react-dom gsap three lottie-web @rive-app/canvas svgo svg-path-properties
[ -f tsconfig.json ] || echo '{"compilerOptions":{"target":"ES2022","module":"ESNext","moduleResolution":"bundler","jsx":"react-jsx","strict":false,"skipLibCheck":true,"esModuleInterop":true}}' > tsconfig.json
echo "OK: environment ready. Run scripts/new_project.sh <name> to create a project."

# ---------- v2 additions: AI stack, ComfyUI, Real-ESRGAN, source clones (NOT re-run end-to-end; each step was run manually in-session)
. "$ROOT/.venv/bin/activate"
uv pip install -q torch torchvision transformers diffusers accelerate safetensors openai-whisper av tqdm einops timm huggingface_hub
uv pip install -q --no-deps controlnet-aux
mkdir -p tools/sources models/realesrgan; cd tools
[ -d ComfyUI ] || git clone --depth 1 https://github.com/comfyanonymous/ComfyUI
grep -viE "^(torch|torchvision|torchaudio)(=|>|<|$)" ComfyUI/requirements.txt > /tmp/comfy_req.txt && uv pip install -q -r /tmp/comfy_req.txt
cd sources
for r in ManimCommunity/manim xinntao/Real-ESRGAN lllyasviel/ControlNet XPixelGroup/BasicSR; do n=$(basename $r); [ -d $n ] || git clone --depth 1 -q https://github.com/$r $n; done
# BasicSR / Real-ESRGAN setup.py break on Python 3.13 (exec/locals) -> patch version lookup, then build without isolation
for d in BasicSR Real-ESRGAN; do (cd $d && python - <<'PY'
s=open("setup.py").read()
s=s.replace("""    with open(version_file, 'r') as f:
        exec(compile(f.read(), version_file, 'exec'))
    return locals()['__version__']""","""    import re
    return re.search(r"__version__ = '([^']+)'", open(version_file).read()).group(1)""")
open("setup.py","w").write(s)
PY
BASICSR_EXT=False uv pip install -q --no-build-isolation --no-deps .); done
cd "$ROOT"
[ -s models/realesrgan/RealESRGAN_x4plus.pth ] || curl -sL -o models/realesrgan/RealESRGAN_x4plus.pth https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
echo "OK v2 additions done. Whisper weights need openaipublic.azureedge.net (blocked unless allowed)."

# ===== v4 additions (2026-11-27): audio cleanup, script-writing tools, Mixkit library =====
apt-get install -y -q hunspell hunspell-ar pandoc default-jre-headless >/dev/null 2>&1 || true
pip install -q --break-system-packages noisereduce pedalboard soundfile pyrnnoise pyarabic arabic-reshaper python-bidi python-docx || true
pip install -q --break-system-packages --no-deps language-tool-python camel-tools || true
pip install -q --break-system-packages pyrsistent regex emoji docopt-ng || true
echo "v4 done. LanguageTool jar (languagetool.org) and camel-tools models are blocked by the network proxy."
