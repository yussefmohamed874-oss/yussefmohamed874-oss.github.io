import { useEffect, useState } from 'react';

const MAX = 360;
function toJpeg(canvas) { return new Promise((res) => canvas.toBlob((b) => res(b), 'image/jpeg', 0.72)); }
function draw(src, w, h) {
  const r = Math.min(1, MAX / Math.max(w, h));
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w * r)); c.height = Math.max(1, Math.round(h * r));
  c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
  return toJpeg(c);
}

// صورة مصغرة خفيفة لصورة أو فيديو
export async function makeThumb(file) {
  try {
    if (file.type.startsWith('image/')) {
      const bmp = await createImageBitmap(file);
      const t = await draw(bmp, bmp.width, bmp.height);
      bmp.close && bmp.close();
      return t;
    }
    return await new Promise((resolve) => {
      const url = URL.createObjectURL(file);
      const v = document.createElement('video');
      v.muted = true; v.playsInline = true; v.preload = 'metadata'; v.src = url;
      const done = (t) => { URL.revokeObjectURL(url); resolve(t); };
      const timer = setTimeout(() => done(null), 8000);
      v.onerror = () => { clearTimeout(timer); done(null); };
      v.onloadedmetadata = () => { v.currentTime = Math.min(1, (v.duration || 2) / 2); };
      v.onseeked = async () => { clearTimeout(timer); try { done(await draw(v, v.videoWidth, v.videoHeight)); } catch { done(null); } };
    });
  } catch { return null; }
}

export function useObjectURL(blob) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    if (!blob) { setUrl(null); return; }
    const u = URL.createObjectURL(blob);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [blob]);
  return url;
}

// نسخ النص للحافظة
export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { /* fallback */ }
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.focus(); ta.select();
    const ok = document.execCommand('copy'); ta.remove(); return ok;
  } catch { return false; }
}

const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif', 'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov', 'video/3gpp': '3gp' };
// حفظ الملف مباشرة في التنزيلات
export function saveBlob(blob, name) {
  let fname = (name || 'file').replace(/[\\/:*?"<>|]/g, '_');
  if (!/\.[a-z0-9]{2,4}$/i.test(fname)) fname += '.' + (EXT[blob.type] || (blob.type.startsWith('video') ? 'mp4' : 'jpg'));
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = fname; a.style.display = 'none';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const norm = (s) => (s || '').toLowerCase()
  .replace(/[ً-ْـ]/g, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
  .replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d));
export const matchPost = (p, q) => {
  const hay = norm([p.title, p.text, p.notes, p.subsection, p.platform, ...(p.tags || []), ...(p.branches || [])].join(' '));
  return norm(q).split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
};

export const fmtNum = (n) => (n || 0).toLocaleString('ar-EG');
export const fmtDate = (t) => (t ? new Date(t).toLocaleDateString('ar-EG', { year: 'numeric', month: 'long', day: 'numeric' }) : '—');
