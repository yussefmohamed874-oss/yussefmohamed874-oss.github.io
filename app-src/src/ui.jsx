import { useEffect, useState } from 'react';
import { useObjectURL, fmtNum } from './media';
import { sectionLabel } from './taxonomy';

const P = {
  home: 'M3 11l9-8 9 8v10a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1z',
  grid: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
  plus: 'M12 5v14M5 12h14',
  star: 'M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z',
  search: 'M11 4a7 7 0 100 14 7 7 0 000-14zM21 21l-4.5-4.5',
  copy: 'M9 9h11v11H9zM5 15V4h11',
  download: 'M12 3v12M7 11l5 5 5-5M5 21h14',
  edit: 'M4 20h4L19 9l-4-4L4 16zM14 6l4 4',
  trash: 'M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13',
  back: 'M9 5l7 7-7 7',
  gear: 'M12 9a3 3 0 100 6 3 3 0 000-6zM19 12l2-1-2-4-2 1-2-1V5h-4v2l-2 1-2-1-2 4 2 1v2l-2 1 2 4 2-1 2 1v2h4v-2l2-1 2 1 2-4-2-1z',
  close: 'M6 6l12 12M18 6L6 18',
  play: 'M7 4l13 8-13 8z',
  clock: 'M12 4a8 8 0 100 16 8 8 0 000-16zM12 8v4l3 2',
  physio: 'M12 3a3 3 0 100 6 3 3 0 000-6zM6 21l2-8 4-2 4 2 2 8M8 13l-3-3M16 13l3-3',
  scale: 'M4 6h16v14H4zM8 12l4-3 4 3',
  dumbbell: 'M3 9v6M6 7v10M18 7v10M21 9v6M6 12h12',
  apple: 'M12 8c-3-3-8-1-7 5 1 5 4 8 7 6 3 2 6-1 7-6 1-6-4-8-7-5zM12 8c0-2 1-4 3-5',
  chat: 'M4 5h16v11H9l-5 4z',
  layers: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5',
  bolt: 'M13 2L5 14h6l-1 8 8-12h-6z',
  image: 'M4 5h16v14H4zM8 10a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM4 17l5-5 4 4 3-3 4 4',
  video: 'M3 6h12v12H3zM15 10l6-3v10l-6-3',
  check: 'M5 12l5 5 9-10',
  heart: 'M12 20s-8-5-8-11a4.5 4.5 0 018-2.5A4.5 4.5 0 0120 9c0 6-8 11-8 11z',
};
export function Icon({ n, c = 'w-6 h-6', fill }) {
  const flip = n === 'back' ? 'rotate-0' : '';
  return (
    <svg viewBox="0 0 24 24" className={`${c} ${flip} shrink-0`} fill={fill ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={P[n]} />
    </svg>
  );
}

// ---------- رسائل عائمة وتأكيد ----------
let toastFn = () => {};
export const toast = (m) => toastFn(m);
export function Toaster() {
  const [msg, setMsg] = useState(null);
  useEffect(() => { let t; toastFn = (m) => { setMsg(m); clearTimeout(t); t = setTimeout(() => setMsg(null), 2200); }; return () => clearTimeout(t); }, []);
  if (!msg) return null;
  return <div role="status" className="fixed inset-x-4 bottom-24 z-[70] mx-auto max-w-md rounded-xl bg-navy-900 dark:bg-gold-500 dark:text-navy-950 text-white text-center py-3 px-4 font-bold shadow-lg">{msg}</div>;
}
export function Confirm({ text, ok = 'تأكيد', danger, onYes, onNo }) {
  return (
    <div className="fixed inset-0 z-[80] bg-black/60 flex items-end sm:items-center justify-center p-4" onClick={onNo}>
      <div className="card w-full max-w-sm p-5" onClick={(e) => e.stopPropagation()}>
        <p className="font-bold mb-4 leading-7">{text}</p>
        <div className="flex gap-2">
          <button className={`${danger ? 'btn-danger' : 'btn-primary'} flex-1`} onClick={onYes}>{ok}</button>
          <button className="btn-ghost flex-1" onClick={onNo}>إلغاء</button>
        </div>
      </div>
    </div>
  );
}

// ---------- كارت المنشور ----------
export function Thumb({ blob, kind, className = '' }) {
  const url = useObjectURL(blob);
  return (
    <div className={`relative bg-navy-50 dark:bg-navy-800 overflow-hidden flex items-center justify-center text-navy-600 dark:text-navy-100 ${className}`}>
      {url ? <img src={url} alt="" className="w-full h-full object-cover" loading="lazy" /> : <Icon n={kind === 'video' ? 'video' : 'image'} c="w-7 h-7 opacity-50" />}
      {kind === 'video' && <span className="absolute inset-0 flex items-center justify-center"><span className="bg-black/55 text-white rounded-full p-2"><Icon n="play" c="w-4 h-4" fill /></span></span>}
    </div>
  );
}
export function PostCard({ p, onOpen, onQuickCopy }) {
  const isReply = p.isQuickReply || p.section === 'replies';
  return (
    <div className="card p-3 flex gap-3 items-stretch">
      <button onClick={onOpen} className="flex gap-3 flex-1 min-w-0 text-start">
        <Thumb blob={p.cover} kind={p.coverKind} className="w-20 h-20 rounded-xl shrink-0" />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1 font-bold truncate">
            {p.favorite ? <Icon n="star" c="w-4 h-4 text-gold-500" fill /> : null}<span className="truncate">{p.title || 'بدون عنوان'}</span>
          </div>
          <p className="text-sm text-navy-600 dark:text-navy-100/70 line-clamp-2 leading-6">{p.text}</p>
          <div className="mt-1 flex flex-wrap items-center gap-x-2 text-xs text-gold-600 dark:text-gold-400 font-semibold">
            <span>{sectionLabel(p.section)}</span>
            {p.imageCount ? <span className="inline-flex items-center gap-0.5"><Icon n="image" c="w-3.5 h-3.5" />{fmtNum(p.imageCount)}</span> : null}
            {p.videoCount ? <span className="inline-flex items-center gap-0.5"><Icon n="video" c="w-3.5 h-3.5" />{fmtNum(p.videoCount)}</span> : null}
          </div>
        </div>
      </button>
      {isReply && onQuickCopy && (
        <button onClick={onQuickCopy} className="btn-gold !px-3 !min-h-[48px] self-center flex-col !gap-0 text-xs" aria-label="نسخ سريع">
          <Icon n="copy" c="w-5 h-5" />نسخ سريع
        </button>
      )}
    </div>
  );
}
export const Empty = ({ text }) => <div className="text-center text-navy-600 dark:text-navy-100/60 py-12 font-semibold">{text}</div>;
