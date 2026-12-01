import { useEffect, useMemo, useRef, useState } from 'react';
import { useLiveQuery } from 'dexie-react-hooks';
import { db, getMeta, markUsed, toggleFav, deletePost } from './db';
import { SECTIONS, sectionById, sectionLabel } from './taxonomy';
import { copyText, saveBlob, wait, matchPost, fmtNum, fmtDate, useObjectURL } from './media';
import { Icon, PostCard, Empty, Thumb, toast, Confirm } from './ui';

export const go = (h) => { location.hash = h; };
export const usePosts = () => useLiveQuery(() => db.posts.orderBy('updatedAt').reverse().toArray(), [], null);

export const Header = ({ title, back, right }) => (
  <header className="sticky top-0 z-30 bg-navy-900 text-white px-3 pt-[env(safe-area-inset-top)] flex items-center gap-2 min-h-[56px]">
    {back && <button className="p-2 -mr-1" aria-label="رجوع" onClick={() => (history.length > 1 ? history.back() : go('#/'))}><Icon n="back" /></button>}
    <h1 className="font-bold text-lg flex-1 truncate">{title}</h1>{right}
  </header>
);

async function quickCopy(p) {
  const ok = await copyText(p.text || '');
  if (ok) { await markUsed(p.id); toast('تم نسخ النص ✓'); } else toast('تعذّر النسخ، حاول مرة أخرى');
}

function PostList({ posts, empty }) {
  if (!posts) return null;
  if (!posts.length) return <Empty text={empty || 'لا توجد منشورات'} />;
  return <div className="space-y-3">{posts.map((p) => <PostCard key={p.id} p={p} onOpen={() => go('#/post/' + p.id)} onQuickCopy={() => quickCopy(p)} />)}</div>;
}

// ---------- الرئيسية ----------
export function Home() {
  const posts = usePosts();
  const [lastBackup, setLastBackup] = useState(undefined);
  useEffect(() => { getMeta('lastBackup', 0).then(setLastBackup); }, []);
  const stats = useMemo(() => (posts || []).reduce((a, p) => ({ img: a.img + (p.imageCount || 0), vid: a.vid + (p.videoCount || 0) }), { img: 0, vid: 0 }), [posts]);
  const stale = posts && posts.length > 0 && lastBackup !== undefined && Date.now() - (lastBackup || 0) > 7 * 864e5;
  const cards = [
    ...SECTIONS.map((s) => ({ id: s.id, name: s.short || s.name, icon: s.icon, href: '#/cat/' + s.id, n: (posts || []).filter((p) => p.section === s.id || (s.id === 'replies' && p.isQuickReply)).length })),
    { id: 'fav', name: 'المفضلة', icon: 'star', href: '#/favs', n: (posts || []).filter((p) => p.favorite).length },
    { id: 'recent', name: 'آخر ما تم استخدامه', icon: 'clock', href: '#/recent', n: (posts || []).filter((p) => p.lastUsedAt).length },
  ];
  const order = ['physio', 'slimming', 'gym', 'diet', 'replies', 'general', 'fav', 'recent'];
  cards.sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  return (
    <>
      <Header title="فيزيو آرت – مكتبة المحتوى" right={<button className="p-2" aria-label="الإعدادات" onClick={() => go('#/settings')}><Icon n="gear" /></button>} />
      <main className="p-4 space-y-4">
        <div className="flex gap-2">
          <button onClick={() => go('#/search')} className="field flex-1 flex items-center gap-2 text-navy-600 dark:text-navy-100/60 text-start"><Icon n="search" />ابحث في المكتبة…</button>
          <button onClick={() => go('#/add')} className="btn-gold" aria-label="إضافة سريعة"><Icon n="plus" />إضافة</button>
        </div>
        {stale && <div className="rounded-xl border border-gold-500/50 bg-gold-500/10 px-3 py-2 text-sm font-semibold flex items-center gap-2">
          <span className="flex-1">مرّ أكثر من ٧ أيام على آخر نسخة احتياطية.</span>
          <button className="underline font-bold" onClick={() => go('#/settings')}>خذ نسخة الآن</button></div>}
        <div className="grid grid-cols-3 gap-2 text-center">
          {[['المنشورات', posts ? posts.length : 0], ['الصور', stats.img], ['الفيديوهات', stats.vid]].map(([l, v]) => (
            <div key={l} className="card py-3"><div className="text-2xl font-bold text-gold-600 dark:text-gold-400">{fmtNum(v)}</div><div className="text-xs font-semibold">{l}</div></div>))}
        </div>
        <div className="grid grid-cols-2 gap-3">
          {cards.map((c) => (
            <button key={c.id} onClick={() => go(c.href)} className="card p-3 text-start min-h-[92px] flex flex-col justify-between active:scale-[.98]">
              <span className="text-gold-600 dark:text-gold-400"><Icon n={c.icon} c="w-7 h-7" /></span>
              <span className="font-bold leading-6 text-[15px]">{c.name}</span>
              <span className="text-xs text-navy-600 dark:text-navy-100/60">{fmtNum(c.n)} منشور</span>
            </button>))}
        </div>
        <p className="text-center text-xs text-navy-600 dark:text-navy-100/50">الإصدار ٦</p>
        {posts && posts.length === 0 && <Empty text="المكتبة فارغة. اضغط «إضافة» لإنشاء أول منشور." />}
      </main>
    </>
  );
}

// ---------- الأقسام ----------
export function Categories() {
  const posts = usePosts();
  return (
    <>
      <Header title="الأقسام" />
      <main className="p-4 space-y-3">
        {SECTIONS.map((s) => (
          <button key={s.id} onClick={() => go('#/cat/' + s.id)} className="card w-full p-4 flex items-center gap-3 text-start min-h-[64px]">
            <span className="text-gold-600 dark:text-gold-400"><Icon n={s.icon} c="w-7 h-7" /></span>
            <span className="flex-1 font-bold leading-6">{s.name}</span>
            <span className="text-sm font-bold text-gold-600 dark:text-gold-400">{fmtNum((posts || []).filter((p) => p.section === s.id || (s.id === 'replies' && p.isQuickReply)).length)}</span>
          </button>))}
      </main>
    </>
  );
}

export function Section({ id }) {
  const s = sectionById(id);
  const posts = usePosts();
  const [f, setF] = useState({ sub: '', branch: '', tag: '' });
  if (!s) return <Header title="غير موجود" back />;
  const base = (posts || []).filter((p) => p.section === id || (id === 'replies' && p.isQuickReply));
  const list = base.filter((p) => (!f.sub || p.subsection === f.sub) && (!f.branch || (p.branches || []).includes(f.branch)) && (!f.tag || (p.tags || []).includes(f.tag)));
  const Row = ({ items, k }) => items?.length ? (
    <div className="flex gap-2 overflow-x-auto pb-1 px-1">
      <button className={`chip shrink-0 ${!f[k] ? 'chip-on' : ''}`} onClick={() => setF({ ...f, [k]: '' })}>الكل</button>
      {items.map((x) => <button key={x} className={`chip shrink-0 ${f[k] === x ? 'chip-on' : ''}`} onClick={() => setF({ ...f, [k]: f[k] === x ? '' : x })}>{x}</button>)}
    </div>) : null;
  return (
    <>
      <Header title={s.short || s.name} back right={<button className="p-2" aria-label="إضافة" onClick={() => go('#/add?section=' + id)}><Icon n="plus" /></button>} />
      <main className="p-4 space-y-3">
        <Row items={s.subs} k="sub" /><Row items={s.branches} k="branch" /><Row items={s.tags} k="tag" />
        <PostList posts={posts && list} empty="لا توجد منشورات هنا بعد" />
      </main>
    </>
  );
}

export function Favs() {
  const posts = usePosts();
  return (<><Header title="المفضلة" /><main className="p-4"><PostList posts={posts && posts.filter((p) => p.favorite)} empty="لم تضف أي منشور للمفضلة بعد" /></main></>);
}
export function Recent() {
  const posts = usePosts();
  const list = posts && posts.filter((p) => p.lastUsedAt).sort((a, b) => b.lastUsedAt - a.lastUsedAt).slice(0, 50);
  return (<><Header title="آخر ما تم استخدامه" back /><main className="p-4"><PostList posts={list} empty="لم تستخدم أي منشور بعد" /></main></>);
}

export function Search() {
  const posts = usePosts();
  const [q, setQ] = useState('');
  const [sec, setSec] = useState('');
  const ref = useRef();
  useEffect(() => { ref.current?.focus(); }, []);
  const res = posts && (q.trim() || sec ? posts.filter((p) => (!sec || p.section === sec) && (!q.trim() || matchPost(p, q))) : []);
  return (
    <>
      <Header title="البحث" />
      <main className="p-4 space-y-3">
        <input ref={ref} className="field" type="search" placeholder="اكتب كلمة مفتاحية…" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="flex gap-2 overflow-x-auto pb-1 px-1">
          <button className={`chip shrink-0 ${!sec ? 'chip-on' : ''}`} onClick={() => setSec('')}>كل الأقسام</button>
          {SECTIONS.map((s) => <button key={s.id} className={`chip shrink-0 ${sec === s.id ? 'chip-on' : ''}`} onClick={() => setSec(sec === s.id ? '' : s.id)}>{s.short || s.name}</button>)}
        </div>
        {q.trim() || sec ? <PostList posts={res} empty="لا نتائج مطابقة" /> : <Empty text="ابدأ الكتابة للبحث في العناوين والنصوص والوسوم" />}
      </main>
    </>
  );
}

// ---------- تفاصيل المنشور ----------
function Lightbox({ m, onClose }) {
  const url = useObjectURL(m.blob);
  const [zoom, setZoom] = useState(false);
  return (
    <div className="fixed inset-0 z-[90] bg-black flex flex-col">
      <button className="absolute top-3 left-3 z-10 bg-white/20 text-white rounded-full p-2" onClick={onClose} aria-label="إغلاق"><Icon n="close" /></button>
      <div className="flex-1 overflow-auto flex items-center justify-center">
        {!url ? null : m.kind === 'video'
          ? <video src={url} controls autoPlay playsInline className="max-w-full max-h-full" />
          : <img src={url} alt="" onClick={() => setZoom(!zoom)} className={zoom ? 'max-w-none w-[250%] ' : 'max-w-full max-h-full object-contain'} />}
      </div>
    </div>
  );
}

export function Detail({ id }) {
  const p = useLiveQuery(() => db.posts.get(id), [id], null);
  const media = useLiveQuery(() => db.media.where('postId').equals(id).sortBy('order'), [id], []);
  const [view, setView] = useState(null);
  const [del, setDel] = useState(false);
  const [busy, setBusy] = useState(false);
  if (p === null) return <Header title="…" back />;
  if (!p) return (<><Header title="غير موجود" back /><Empty text="هذا المنشور غير موجود" /></>);
  const copy = async () => { if (await copyText(p.text || '')) { await markUsed(id); toast('تم نسخ النص ✓'); } else toast('تعذّر النسخ'); };
  const save = async (m, i) => { saveBlob(m.blob, m.name || `${p.title}-${i + 1}`); await markUsed(id); toast(m.kind === 'video' ? 'تم حفظ الفيديو ✓' : 'تم حفظ الصورة ✓'); };
  const saveAll = async () => { setBusy(true); for (let i = 0; i < media.length; i++) { saveBlob(media[i].blob, media[i].name || `${p.title}-${i + 1}`); await wait(700); } await markUsed(id); setBusy(false); toast('تم حفظ كل الملفات ✓'); };
  const meta = [p.subsection, ...(p.branches || []).map((b) => 'فرع ' + b), p.platform].filter(Boolean);
  return (
    <>
      <Header title={p.title || 'منشور'} back right={<>
        <button className="p-2" aria-label="مفضلة" onClick={() => toggleFav(p)}><Icon n="star" fill={!!p.favorite} c={`w-6 h-6 ${p.favorite ? 'text-gold-400' : ''}`} /></button>
        <button className="p-2" aria-label="تعديل" onClick={() => go('#/edit/' + id)}><Icon n="edit" /></button></>} />
      <main className="p-4 space-y-4 pb-8">
        {media.length > 0 && (
          <div className="grid grid-cols-3 gap-2">
            {media.map((m) => <button key={m.id} onClick={() => setView(m)} aria-label="معاينة"><Thumb blob={m.thumb || (m.kind === 'image' ? m.blob : null)} kind={m.kind} className="aspect-square rounded-xl w-full" /></button>)}
          </div>)}
        <div className="card p-4"><p className="whitespace-pre-wrap leading-8 text-[17px]">{p.text || 'لا يوجد نص'}</p></div>
        <button className="btn-primary w-full !min-h-[56px] text-lg" onClick={copy}><Icon n="copy" />نسخ النص</button>
        {media.length > 0 && (
          <div className="space-y-2">
            {media.map((m, i) => (
              <button key={m.id} className="btn-gold w-full" onClick={() => save(m, i)}>
                <Icon n="download" />{m.kind === 'video' ? 'حفظ الفيديو' : 'حفظ الصورة'}{media.length > 1 ? ` (${fmtNum(i + 1)})` : ''}
              </button>))}
            {media.length > 1 && <button className="btn-ghost w-full" disabled={busy} onClick={saveAll}><Icon n="download" />{busy ? 'جارٍ الحفظ…' : 'حفظ كل الميديا'}</button>}
          </div>)}
        <div className="flex flex-wrap gap-2">
          {meta.map((x) => <span key={x} className="chip">{x}</span>)}
          {(p.tags || []).map((t) => <span key={t} className="chip !border-gold-500/50">#{t}</span>)}
        </div>
        {p.notes && <div className="rounded-xl bg-gold-500/10 border border-gold-500/40 p-3 text-sm leading-7"><b>ملاحظاتي: </b>{p.notes}</div>}
        <div className="text-xs text-navy-600 dark:text-navy-100/60 leading-6">
          القسم: {sectionLabel(p.section)}{p.isQuickReply ? ' • رد جاهز' : ''}<br />
          أُنشئ: {fmtDate(p.createdAt)} • آخر تعديل: {fmtDate(p.updatedAt)}<br />
          آخر استخدام: {fmtDate(p.lastUsedAt)} • عدد الاستخدامات: {fmtNum(p.useCount)}
        </div>
        <button className="btn-ghost w-full !text-red-600" onClick={() => setDel(true)}><Icon n="trash" />حذف المنشور</button>
      </main>
      {view && <Lightbox m={view} onClose={() => setView(null)} />}
      {del && <Confirm danger ok="حذف" text="سيتم حذف المنشور وكل صوره وفيديوهاته نهائياً. هل أنت متأكد؟" onNo={() => setDel(false)} onYes={async () => { await deletePost(id); toast('تم الحذف'); location.replace('#/'); }} />}
    </>
  );
}
