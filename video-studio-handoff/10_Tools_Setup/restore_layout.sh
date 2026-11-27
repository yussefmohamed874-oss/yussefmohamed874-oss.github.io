#!/usr/bin/env bash
# Run from the UNZIPPED handoff root AFTER setup_env.sh has created video_studio/ (or pass the target dir): puts the assets where the pipeline scripts expect them.
set -euo pipefail
H="$(cd "$(dirname "$0")/.." && pwd)"; T="${1:-$H/../video_studio}"; mkdir -p "$T"
mk(){ mkdir -p "$T/$1"; }
mk studio/Motion_Graphics/assets; mk studio/Motion_Graphics/fat_video/assets; mk studio/Motion_Graphics/fat_video/clips; mk studio/pipeline; mk studio/AI_Generated_Assets
mk studio/Reference_Library/intro; mk studio/Reference_Library/outro; mk studio/Sound_Design/gemini_raw; mk studio/Sound_Design/narration; mk fonts/candidates
cp "$H"/05_Images_Generated/* "$T/studio/Motion_Graphics/fat_video/assets/"
cp "$H"/06_Clips_Gemini/* "$T/studio/Motion_Graphics/fat_video/clips/"
cp "$H"/07_Hand_Feather_Assets/hand_* "$H"/07_Hand_Feather_Assets/brush.* "$T/studio/Motion_Graphics/assets/"
cp "$H"/08_Brand_Assets/watermark_badge.png "$H"/08_Brand_Assets/closing_feather.mp4 "$T/studio/Motion_Graphics/assets/"
cp "$H"/08_Brand_Assets/original_intro_feather.mp4 "$T/studio/Reference_Library/intro/intro.mp4"; cp "$H"/08_Brand_Assets/original_outro_cancelled.mp4 "$T/studio/Reference_Library/outro/outro.mp4"
cp "$H"/09_Pipeline_Code/*.py "$T/studio/pipeline/"; mv "$T/studio/pipeline/esrgan_upscale.py" "$T/studio/AI_Generated_Assets/" 2>/dev/null || true
cp "$H"/04_Script_Audio/take_*.wav "$T/studio/Sound_Design/gemini_raw/"; cp "$H"/04_Script_Audio/narration_full.mp3 "$T/studio/Sound_Design/narration/"
cp "$H"/10_Tools_Setup/fonts/Zain-*.ttf "$T/fonts/" 2>/dev/null || true; cp "$H"/10_Tools_Setup/fonts/ArefRuqaa-*.ttf "$T/fonts/candidates/" 2>/dev/null || true
echo "layout restored in $T"
