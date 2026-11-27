#!/usr/bin/env python
"""Reference-video analysis: scenes (PySceneDetect), palette + frame samples (OpenCV/Pillow), audio stats (FFmpeg/Librosa),
optional transcript (Whisper, only if model weights are available). Usage: analyze_reference.py VIDEO OUT_DIR"""
import sys, os, json, subprocess, collections
import cv2, numpy as np
from scenedetect import detect, ContentDetector
V, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
cap = cv2.VideoCapture(V); fps = cap.get(5); n = int(cap.get(7)); W, H = int(cap.get(3)), int(cap.get(4))
scenes = [(a.get_seconds(), b.get_seconds()) for a, b in detect(V, ContentDetector(threshold=12))]
# palette (k-means, ignoring near-white paper)
samples = []
for t in np.linspace(0, n / fps - 1, 40):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
    if ok: samples.append(cv2.resize(f, (96, 170)).reshape(-1, 3))
px = np.concatenate(samples).astype(np.float32); px = px[(px.min(1) < 215)]            # drop paper/white
_, lab, cen = cv2.kmeans(px, 8, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1.0), 3, cv2.KMEANS_PP_CENTERS)
cnt = collections.Counter(lab.ravel().tolist()); pal = [{"hex": "#%02X%02X%02X" % tuple(int(c) for c in cen[k][::-1]), "share": round(v / len(lab), 3)} for k, v in cnt.most_common()]
# audio
a = subprocess.run(["ffmpeg", "-hide_banner", "-i", V, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
lufs = [l for l in a.splitlines() if l.strip().startswith("I:")][-1].split()[1]
sil = subprocess.run(["ffmpeg", "-hide_banner", "-i", V, "-af", "silencedetect=n=-38dB:d=0.35", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr.count("silence_start")
res = {"file": os.path.basename(V), "resolution": f"{W}x{H}", "fps": fps, "duration_s": round(n / fps, 2), "scene_count": len(scenes),
       "avg_scene_s": round(np.mean([b - a for a, b in scenes]), 2) if scenes else None, "scenes": [[round(a, 2), round(b, 2)] for a, b in scenes],
       "palette_non_paper": pal, "integrated_lufs": float(lufs), "silences_ge_0.35s": sil}
try:
    import whisper; m = whisper.load_model(os.environ.get("WHISPER_MODEL", "small")); r = m.transcribe(V, language="ar", word_timestamps=True)
    res["transcript"] = [{"s": s["start"], "e": s["end"], "text": s["text"]} for s in r["segments"]]
except Exception as e:
    res["transcript"] = f"UNAVAILABLE: {type(e).__name__} (Whisper weights not downloadable in this environment)"
json.dump(res, open(os.path.join(OUT, "analysis.json"), "w"), ensure_ascii=False, indent=1)
for i, t in enumerate(np.linspace(1, n / fps - 1, 12)):                                     # storyboard strip
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read(); cv2.imwrite(os.path.join(OUT, f"story_{i:02d}.jpg"), cv2.resize(f, (270, 480)))
print(json.dumps({k: v for k, v in res.items() if k not in ("scenes", "palette_non_paper")}, ensure_ascii=False)[:600]); print("palette:", [p["hex"] for p in pal[:6]])
