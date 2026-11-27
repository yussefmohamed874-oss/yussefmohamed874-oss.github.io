#!/usr/bin/env python
"""Scene composer: a hand with a feather draws illustrations and writes Arabic text on the brand paper.
Usage: compose_video.py scenes_module out.mp4 [t_from t_to]
The scenes module defines: DURATION, ITEMS (list of dicts), WATERMARK (bool)."""
import sys, math, importlib, subprocess, json, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

W, H, FPS = 1080, 1920, 30
PAPER = np.array([214, 235, 250], np.float32)           # brand background #D6EBFA
NAVY, GOLD = "#0B1F4B", "#D4A63A"
FONT = "fonts/candidates/ArefRuqaa-Bold.ttf"
REST = (W - 90, H - 260)
ease = lambda t: t * t * (3 - 2 * t)
clip01 = lambda x: min(1.0, max(0.0, x))


def snap_white(a):
    return np.where(a.min(2, keepdims=True) > 238, 255, a).astype(np.uint8)


def load_art(path, box, width):
    im = cv2.imread(path)[..., ::-1]
    if box: x0, y0, x1, y1 = box; im = im[y0:y1, x0:x1]
    nz = np.where(im.min(2) < 225); im = im[nz[0].min():nz[0].max() + 1, nz[1].min():nz[1].max() + 1]
    sc = width / im.shape[1]; im = cv2.resize(im, (width, int(im.shape[0] * sc)), interpolation=cv2.INTER_AREA)
    return snap_white(im)


def make_text(text, size, color, maxw=930, bold=3):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    while tmp.textlength(text, font=f, direction="rtl", language="ar") > maxw and size > 40:
        size -= 6; f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    l, t, r, b = tmp.textbbox((0, 0), text, font=f, direction="rtl", language="ar", stroke_width=bold)
    pad = 20; w, h = int(r - l + 2 * pad), int(b - t + 2 * pad)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((pad - l, pad - t), text, font=f, fill=color, direction="rtl", language="ar", stroke_width=bold, stroke_fill=color)
    arr = np.asarray(lay).astype(np.float32); return arr[..., :3].astype(np.uint8), arr[..., 3] / 255.0


def order_path_text(mask):
    from scipy.ndimage import label
    sk = skeletonize(mask); sy, sx = np.where(sk); P = np.stack([sx, sy], 1).astype(np.float32)
    lab, n = label(sk, structure=np.ones((3, 3))); comps = sorted(range(1, n + 1), key=lambda c: -P[lab[sy, sx] == c][:, 0].max())
    path = []; lift = []
    for c in comps:
        Q = P[lab[sy, sx] == c]
        if len(Q) < 6: continue
        tree = cKDTree(Q); vis = np.zeros(len(Q), bool); cur = int(Q[:, 0].argmax()); seq = [cur]; vis[cur] = True
        for _ in range(len(Q) - 1):
            kq = 12
            while True:
                d, idx = tree.query(Q[cur], k=min(kq, len(Q))); idx = np.atleast_1d(idx); un = idx[~vis[idx]]
                if len(un): nxt = int(un[0]); break
                if kq >= len(Q): nxt = None; break
                kq *= 4
            if nxt is None: break
            seq.append(nxt); vis[nxt] = True; cur = nxt
        pts = Q[seq]
        if path:
            a0, b0 = np.array(path[-1]), pts[0]
            for t in np.linspace(0, 1, 6)[1:-1]: path.append(a0 + (b0 - a0) * t); lift.append(True)
        path += list(pts); lift += [False] * len(pts)
    return gaussian_filter1d(np.array(path, np.float32), 1.2, axis=0), np.array(lift)


def order_path(mask):
    sk = skeletonize(mask); sy, sx = np.where(sk); P = np.stack([sx, sy], 1).astype(np.float32); n = len(P)
    if n < 2: return P, np.zeros(n, bool)
    tree = cKDTree(P); vis = np.zeros(n, bool); cur = int(P[:, 1].argmin()); order = [cur]; lift = [False]; vis[cur] = True
    for _ in range(n - 1):
        kq = 16
        while True:
            d, idx = tree.query(P[cur], k=min(kq, n)); idx = np.atleast_1d(idx); un = idx[~vis[idx]]
            if len(un): nxt = int(un[0]); dist = float(np.hypot(*(P[nxt] - P[cur]))); break
            if kq >= n: nxt = None; break
            kq *= 4
        if nxt is None: break
        order.append(nxt); lift.append(dist > 14); vis[nxt] = True; cur = nxt
    path = gaussian_filter1d(P[order], 1.5, axis=0); return path, np.array(lift)


class Item:
    def __init__(self, spec):
        self.t0, self.dur, self.tclear = spec["t"], spec["dur"], spec["clear"]
        cx, cy = spec["cx"], spec["cy"]
        if spec["kind"] == "art":
            rgb = load_art(spec["file"], spec.get("box"), spec["w"]); self.rgb = rgb
            self.ink = np.clip(cv2.GaussianBlur((rgb.max(2) < 60).astype(np.float32), (0, 0), 0.8), 0, 1)
            self.line_mask = rgb.max(2) < 60; self.is_art = True; self.radius = 12
        else:
            rgb, alpha = make_text(spec["text"], spec.get("size", 130), spec.get("color", NAVY), spec.get("maxw", 930))
            self.rgb = rgb; self.ink = alpha; self.line_mask = alpha > 0.35; self.is_art = False; self.radius = 12
        h, w = self.rgb.shape[:2]; self.x0 = int(cx - w / 2); self.y0 = int(cy - h / 2); self.h, self.w = h, w
        self.shade = (PAPER / 255.0) * (self.rgb.astype(np.float32) / 255.0) * 255.0                 # multiply on paper
        self.path, self.lift = (order_path(self.line_mask) if self.is_art else order_path_text(self.line_mask)); self.N = len(self.path)
        self.stamp = np.zeros((h, w), np.uint8); self.done = 0
        self.p1 = self.dur * (0.65 if self.is_art else 1.0); self.p2 = self.dur - self.p1
        # tip positions in canvas coordinates
        self.start_tip = (self.x0 + self.path[0][0], self.y0 + self.path[0][1]) if self.N else (cx, cy)
        self.end_tip = (self.x0 + self.w / 2, self.y0 + self.h) if self.is_art else ((self.x0 + self.path[-1][0], self.y0 + self.path[-1][1]) if self.N else (cx, cy))

    def tip(self, t):
        if t < self.t0 or t > self.t0 + self.dur: return None
        if t <= self.t0 + self.p1 or not self.is_art:
            k = min(self.N - 1, int(ease(clip01((t - self.t0) / max(self.p1, 1e-3))) * 0.4 * self.N + clip01((t - self.t0) / max(self.p1, 1e-3)) * 0.6 * self.N))
            return (self.x0 + self.path[k][0], self.y0 + self.path[k][1])
        q = clip01((t - self.t0 - self.p1) / max(self.p2, 1e-3)); y = self.y0 + q * self.h
        return (self.x0 + self.w / 2 + 0.5 * self.w * math.sin(q * math.pi * 12) * (1 if q < 1 else 0), y)

    def reveal(self, t):
        if t < self.t0: return None
        if t < self.t0 + self.p1 or not self.is_art:
            q = clip01((t - self.t0) / max(self.p1, 1e-3)); kx = min(self.N - 1, int(ease(q) * 0.4 * self.N + q * 0.6 * self.N)) if self.N else 0
            while self.done <= kx and self.N:
                if not self.lift[self.done]: cv2.circle(self.stamp, (int(self.path[self.done][0]), int(self.path[self.done][1])), self.radius, 255, -1)
                self.done += 1
            if t >= self.t0 + self.dur: m = self.ink
            else: m = (cv2.GaussianBlur(self.stamp, (0, 0), 1.0).astype(np.float32) / 255) * (self.ink if not self.is_art else np.maximum(self.ink, 0.0))
        else:
            q = clip01((t - self.t0 - self.p1) / max(self.p2, 1e-3))
            while self.done < self.N and self.N:
                if not self.lift[self.done]: cv2.circle(self.stamp, (int(self.path[self.done][0]), int(self.path[self.done][1])), self.radius, 255, -1)
                self.done += 1
            line = (cv2.GaussianBlur(self.stamp, (0, 0), 1.0).astype(np.float32) / 255) * self.ink
            yy = np.arange(self.h)[:, None]; sweep = np.clip((q * (self.h + 80) - 40 - yy) / 70.0 + 0.5, 0, 1)
            m = np.maximum(line, np.broadcast_to(sweep, (self.h, self.w)))
        f = 1.0 if t < self.tclear else clip01((self.tclear + 0.3 - t) / 0.3)
        return m * f if f < 1.0 else m

class ClipItem:
    """A Gemini clip shown inside a circle / rounded square whose border is drawn by the brush first."""
    def __init__(self, spec):
        self.t0, self.dur, self.tclear = spec["t"], spec.get("frame_dur", 0.9), spec["clear"]
        D = spec["size"]; shape = spec.get("shape", "circle"); cx, cy = spec["cx"], spec["cy"]; self.D = D; self.x0 = int(cx - D / 2); self.y0 = int(cy - D / 2)
        S4 = 4; big = np.zeros((D * S4, D * S4), np.uint8)
        if shape == "circle": cv2.circle(big, (D * S4 // 2, D * S4 // 2), D * S4 // 2 - 2, 255, -1)
        else:
            pil = Image.new("L", (D * S4, D * S4), 0); ImageDraw.Draw(pil).rounded_rectangle((2, 2, D * S4 - 3, D * S4 - 3), radius=int(0.14 * D * S4), fill=255); big = np.asarray(pil)
        mask = cv2.resize(big, (D, D), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        th = 13; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1)); inner = cv2.GaussianBlur(cv2.erode((mask > 0.5).astype(np.uint8), k).astype(np.float32), (0, 0), 0.8)
        self.inner = inner; self.ring = np.clip(mask - inner, 0, 1)
        self.path, self.lift = order_path(self.ring > 0.5); self.N = len(self.path); self.stamp = np.zeros((D, D), np.uint8); self.done = 0
        self.start_tip = (self.x0 + self.path[0][0], self.y0 + self.path[0][1]); self.ring_end = (self.x0 + self.path[-1][0], self.y0 + self.path[-1][1]); self.end_tip = REST
        self.cap = cv2.VideoCapture(spec["file"]); self.fps_src = self.cap.get(5) or 24.0; self.nsrc = int(self.cap.get(7)); self.src0 = spec.get("src", 0.0); self.fy = spec.get("fy", 0.5)
        self.cur = -2; self.last = None
    def tip(self, t):
        if t > self.t0 + self.dur and t <= self.t0 + self.dur + 0.5:           # step away so the hand does not cover the clip
            q = ease(clip01((t - self.t0 - self.dur) / 0.5)); return (self.ring_end[0] + (REST[0] - self.ring_end[0]) * q, self.ring_end[1] + (REST[1] - self.ring_end[1]) * q)
        if t < self.t0 or t > self.t0 + self.dur: return None
        k = min(self.N - 1, int(ease(clip01((t - self.t0) / self.dur)) * (self.N - 1))); return (self.x0 + self.path[k][0], self.y0 + self.path[k][1])
    def frame_at(self, st):
        idx = min(self.nsrc - 1, int(st * self.fps_src))
        if idx != self.cur:
            if idx != self.cur + 1: self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, fr = self.cap.read()
            if ok:
                h, w = fr.shape[:2]; side = min(h, w); y0 = int(self.fy * (h - side)); sq = fr[y0:y0 + side, :side]; self.last = cv2.resize(sq, (self.D, self.D), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32)
            self.cur = idx
        return self.last
    def render(self, cv, t):
        if t < self.t0 or t > self.tclear + 0.3: return
        f = 1.0 if t < self.tclear else clip01((self.tclear + 0.3 - t) / 0.3)
        q = clip01((t - self.t0) / self.dur); kx = min(self.N - 1, int(ease(q) * (self.N - 1)))
        while self.done <= kx:
            if not self.lift[self.done]: cv2.circle(self.stamp, (int(self.path[self.done][0]), int(self.path[self.done][1])), 9, 255, -1)
            self.done += 1
        ring_m = (cv2.GaussianBlur(self.stamp, (0, 0), 1.0).astype(np.float32) / 255) * self.ring * (1.0 if t < self.t0 + self.dur else 1.0)
        ya, yb, xa, xb = max(0, self.y0), min(H, self.y0 + self.D), max(0, self.x0), min(W, self.x0 + self.D); sl = (slice(ya - self.y0, yb - self.y0), slice(xa - self.x0, xb - self.x0))
        reg = cv[ya:yb, xa:xb]
        if t >= self.t0 + self.dur:
            vt = t - (self.t0 + self.dur); fr = self.frame_at(self.src0 + vt)
            if fr is not None:
                al = (self.inner * clip01(vt / 0.3) * f)[sl][..., None]; reg[:] = reg * (1 - al) + fr[sl] * al
        a = (ring_m * f)[sl][..., None]; navy = np.array([11, 31, 75], np.float32); reg[:] = reg * (1 - a) + navy * a


def main():
    mod = importlib.import_module(sys.argv[1]); out = sys.argv[2]
    ta = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; tb = float(sys.argv[4]) if len(sys.argv) > 4 else mod.DURATION
    t_prep = time.time(); items = [(ClipItem(s) if s["kind"] == "clip" else Item(s)) for s in mod.ITEMS]; print("prepared", len(items), "items in %.0fs" % (time.time() - t_prep), flush=True)
    hand = Image.open("studio/Motion_Graphics/assets/hand_feather_navy_fade.png").convert("RGB"); a = np.asarray(hand).min(2); ys, xs = np.where(a < 235); k = int((xs + ys).argmin()); tipH = (int(xs[k]), int(ys[k]))
    SC = 0.85; hand = hand.resize((int(hand.width * SC), int(hand.height * SC)), Image.LANCZOS); tipS = (tipH[0] * SC, tipH[1] * SC)
    hf = np.asarray(hand).astype(np.float32) / 255; hf = np.where(hf > 0.955, 1.0, np.where(hf > 0.90, 0.90 + (hf - 0.90) * (0.10 / 0.055), hf)).astype(np.float32)
    badge = Image.open("studio/Motion_Graphics/assets/watermark_badge.png").convert("RGBA").resize((150, 150), Image.LANCZOS); bd = np.asarray(badge).astype(np.float32)
    seq = sorted(items, key=lambda i: i.t0)

    def hand_tip(t):
        first, last = seq[0], seq[-1]
        for it in seq:
            p = it.tip(t)
            if p: return p
        prev = None; nxt = None
        for it in seq:
            if it.t0 + it.dur <= t: prev = it
            if it.t0 > t and nxt is None: nxt = it
        if prev is None:                                              # before the first item: enter from bottom-right
            s = first.start_tip; q = ease(clip01((t - (first.t0 - 0.9)) / 0.9)); return (REST[0] + (s[0] - REST[0]) * q, REST[1] + (s[1] - REST[1]) * q)
        if nxt is None:                                               # after the last: exit
            e = prev.end_tip; q = ease(clip01((t - (prev.t0 + prev.dur + 0.6)) / 0.8)); return (e[0] + (W + 300 - e[0]) * q, e[1] + (H + 300 - e[1]) * q)
        e, s = prev.end_tip, nxt.start_tip; gap0 = prev.t0 + prev.dur; gap1 = nxt.t0; mv = min(0.7, gap1 - gap0)
        q = ease(clip01((t - (gap1 - mv)) / max(mv, 1e-3))); return (e[0] + (s[0] - e[0]) * q, e[1] + (s[1] - e[1]) * q)

    pr = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n0, n1 = int(ta * FPS), int(tb * FPS); t_start = time.time()
    for i in range(n0, n1):
        t = i / FPS; cv = np.broadcast_to(PAPER, (H, W, 3)).copy()
        for it in items:
            if isinstance(it, ClipItem): it.render(cv, t); continue
            m = it.reveal(t)
            if m is None or (t > it.tclear + 0.3): continue
            ya, yb, xa, xb = max(0, it.y0), min(H, it.y0 + it.h), max(0, it.x0), min(W, it.x0 + it.w)
            if yb <= ya or xb <= xa: continue
            mm = m[ya - it.y0:yb - it.y0, xa - it.x0:xb - it.x0, None]; sh = it.shade[ya - it.y0:yb - it.y0, xa - it.x0:xb - it.x0]
            cv[ya:yb, xa:xb] = cv[ya:yb, xa:xb] * (1 - mm) + sh * mm
        tx, ty = hand_tip(t); ox, oy = int(tx - tipS[0]), int(ty - tipS[1] + math.sin(t * 2.2) * 4); hh, hw = hf.shape[:2]
        X0, Y0, X1, Y1 = max(0, ox), max(0, oy), min(W, ox + hw), min(H, oy + hh)
        if X1 > X0 and Y1 > Y0: cv[Y0:Y1, X0:X1] *= hf[Y0 - oy:Y1 - oy, X0 - ox:X1 - ox]
        if getattr(mod, "WATERMARK", False):                          # face badge top corner, switches side every 9s with a short cross-fade
            seg = int(t // 9); right = (seg % 2 == 0); ph = t - seg * 9; fade = clip01(ph / 0.4) * clip01((9 - ph) / 0.4)
            bx = W - 150 - 45 if right else 45; by = 150; al = (bd[..., 3:4] / 255.0) * fade
            cv[by:by + 150, bx:bx + 150] = cv[by:by + 150, bx:bx + 150] * (1 - al) + bd[..., :3] * al
        pr.stdin.write(np.clip(cv, 0, 255).astype(np.uint8).tobytes())
        if (i - n0) % 150 == 0: print("frame", i - n0, "/", n1 - n0, "%.0fs elapsed" % (time.time() - t_start), flush=True)
    pr.stdin.close(); pr.wait(); print("done", out)


if __name__ == "__main__":
    main()
