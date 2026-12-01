import { useEffect, useState } from 'react';
import { db, savePost, exportBackup, importBackup, getMeta } from './db';
import { SECTIONS, PLATFORMS, sectionById } from './taxonomy';
import { saveBlob, fmtDate, fmtNum, useObjectURL } from './media';
import { Icon, Thumb, toast, Confirm } from './ui';
import { Header, go } from './screens1';

const Chips = ({ items, value, onPick, multi }) => (
  <div className="flex flex-wrap gap-2">
    {items.map((x) => {
      const on = multi ? value.includes(x) : value === x;
      return <button type="button" key={x} className={`chip ${on ? 'chip-on' : ''}`} onClick={() => onPick(x)}>{x}</button>;
    })}
  </div>
);
const Label = ({ children }) => <label className="block font-bold mb-1.5 mt-4">{children}</label>;
const toggle = (arr, x) => (arr.includes(x) ? arr.filter((y) => y !== x) : [...arr, x]);

function NewFile({ f, onRemove }) {
  const url = useObjectURL(f);
  const v = f.type.startsWith('video');
  return (
    <div className="relative aspect-square rounded-xl overflow-hidden bg-navy-50 dark:bg-navy-800">
      {v ? <video src={url} className="w-full h-full object-cover" muted /> : url && <img src={url} alt="" className="w-full h-full object-cover" />}
      <button type="button" onClick={onRemove} aria-label="إزالة" className="absolute top-1 left-1 bg-black/65 text-white rounded-full p-1"><Icon n="close" c="w-4 h-4" /></button>
    </div>
  );
}

export function Form({ id, preset }) {
  const [ready, setReady] = useState(!id);
  const [d, setD] = useState({ title: '', text: '', section: preset || 'general', subsection: '', branches: [], tags: [], platform: '', favorite: 0, isQuickReply: 0, notes: '' });
  const [old, setOld] = useState([]);     // ميديا موجودة
  const [files, setFiles] = useState([]); // ملفات جديدة
  const [tagIn, setTagIn] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!id) return;
    (async () => {
      const p = await db.posts.get(id);
      if (p) { const { cover, ...rest } = p; setD((x) => ({ ...x, ...rest })); setOld(await db.media.where('postId').equals(id).sortBy('order')); }
      setReady(true);
    })();
  }, [id]);
  if (!ready) return <Header title="…" back />;
  const sec = sectionById(d.section);
  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));
  const addTag = () => { const t = tagIn.trim().replace(/^#/, ''); if (t && !d.tags.includes(t)) set('tags', [...d.tags, t]); setTagIn(''); };
  const submit = async () => {
    if (!d.title.trim() && !d.text.trim() && !old.length && !files.length) { toast('أضف عنواناً أو نصاً أولاً'); return; }
    setBusy(true);
    try {
      const data = { ...d, title: d.title.trim(), tags: d.tags, favorite: d.favorite ? 1 : 0, isQuickReply: d.isQuickReply ? 1 : 0 };
      const nid = await savePost(data, old.map((m) => m.id), files);
      toast('تم الحفظ ✓');
      location.replace('#/post/' + nid);
    } catch (e) { toast('تعذّر الحفظ: ' + (e.message || '')); setBusy(false); }
  };
  const allTags = [...new Set([...(sec?.tags || []), ...d.tags])];
  return (
    <>
      <Header title={id ? 'تعديل المنشور' : 'إضافة منشور'} back />
      <main className="p-4 pb-28">
        <Label>العنوان</Label>
        <input className="field" value={d.title} onChange={(e) => set('title', e.target.value)} placeholder="مثال: نصائح لآلام أسفل الظهر" />
        <Label>النص الكامل (الكابشن)</Label>
        <textarea className="field !py-3 leading-8" rows={8} value={d.text} onChange={(e) => set('text', e.target.value)} placeholder="الصق أو اكتب النص هنا…" />

        <Label>الصور والفيديوهات</Label>
        <div className="grid grid-cols-4 gap-2">
          {old.map((m) => (
            <div key={m.id} className="relative">
              <Thumb blob={m.thumb} kind={m.kind} className="aspect-square rounded-xl" />
              <button type="button" onClick={() => setOld(old.filter((x) => x.id !== m.id))} aria-label="إزالة" className="absolute top-1 left-1 bg-black/65 text-white rounded-full p-1"><Icon n="close" c="w-4 h-4" /></button>
            </div>))}
          {files.map((f, i) => <NewFile key={i} f={f} onRemove={() => setFiles(files.filter((_, j) => j !== i))} />)}
          <label className="aspect-square rounded-xl border-2 border-dashed border-gold-500 text-gold-600 flex flex-col items-center justify-center text-xs font-bold cursor-pointer">
            <Icon n="plus" />إرفاق
            <input type="file" accept="image/*,video/*" multiple className="hidden" onChange={(e) => { setFiles([...files, ...Array.from(e.target.files)]); e.target.value = ''; }} />
          </label>
        </div>

        <Label>القسم</Label>
        <div className="flex flex-wrap gap-2">
          {SECTIONS.map((s) => <button type="button" key={s.id} className={`chip ${d.section === s.id ? 'chip-on' : ''}`} onClick={() => setD({ ...d, section: s.id, subsection: '', branches: [] })}>{s.short || s.name}</button>)}
        </div>
        {sec?.subs?.length > 0 && (<><Label>القسم الفرعي</Label><Chips items={sec.subs} value={d.subsection} onPick={(x) => set('subsection', d.subsection === x ? '' : x)} /></>)}
        {sec?.branches && (<><Label>الفرع (يمكن اختيار أكثر من فرع)</Label><Chips multi items={sec.branches} value={d.branches} onPick={(x) => set('branches', toggle(d.branches, x))} /></>)}

        <Label>الوسوم</Label>
        <Chips multi items={allTags} value={d.tags} onPick={(x) => set('tags', toggle(d.tags, x))} />
        <div className="flex gap-2 mt-2">
          <input className="field" value={tagIn} onChange={(e) => setTagIn(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTag())} placeholder="وسم جديد…" />
          <button type="button" className="btn-ghost" onClick={addTag}>إضافة</button>
        </div>

        <Label>المنصة</Label>
        <Chips items={PLATFORMS} value={d.platform} onPick={(x) => set('platform', d.platform === x ? '' : x)} />

        <div className="mt-4 space-y-2">
          {[['favorite', 'إضافة للمفضلة'], ['isQuickReply', 'تفعيل كـ «رد جاهز»']].map(([k, l]) => (
            <button type="button" key={k} onClick={() => set(k, d[k] ? 0 : 1)} className="card w-full p-3 flex items-center justify-between font-bold min-h-[52px]">
              {l}<span className={`w-12 h-7 rounded-full p-0.5 flex ${d[k] ? 'bg-gold-500 justify-start' : 'bg-navy-100 dark:bg-navy-700 justify-end'}`}><span className="w-6 h-6 rounded-full bg-white" /></span>
            </button>))}
        </div>

        <Label>ملاحظات شخصية (اختياري)</Label>
        <textarea className="field !py-3" rows={3} value={d.notes} onChange={(e) => set('notes', e.target.value)} />
      </main>
      <div className="fixed inset-x-0 bottom-[calc(84px+max(env(safe-area-inset-bottom),14px))] z-40 p-3 bg-gradient-to-t from-[#f5f7fb] dark:from-navy-950 to-transparent">
        <button className="btn-primary w-full !min-h-[54px] text-lg shadow-lg" disabled={busy} onClick={submit}>{busy ? 'جارٍ الحفظ…' : 'حفظ المنشور'}</button>
      </div>
    </>
  );
}

// ---------- الإعدادات والنسخ الاحتياطي ----------
export function Settings({ theme, setTheme }) {
  const [est, setEst] = useState(null);
  const [persisted, setPersisted] = useState(null);
  const [last, setLast] = useState(0);
  const [busy, setBusy] = useState('');
  const [confirmImp, setConfirmImp] = useState(null);
  const refresh = async () => {
    try { setEst(await navigator.storage.estimate()); setPersisted(await navigator.storage.persisted()); } catch { /* غير مدعوم */ }
    setLast(await getMeta('lastBackup', 0));
  };
  useEffect(() => { refresh(); }, []);
  const mb = (b) => fmtNum(Math.round((b || 0) / 1048576 * 10) / 10) + ' م.ب';
  const persist = async () => { try { const ok = await navigator.storage.persist(); setPersisted(ok); toast(ok ? 'تم تفعيل الحفظ الدائم ✓' : 'لم يوافق المتصفح على الحفظ الدائم'); } catch { toast('غير مدعوم'); } };
  const backup = async () => {
    setBusy('جارٍ تجهيز النسخة الاحتياطية…');
    try { const b = await exportBackup(); saveBlob(b, `physio-art-backup-${new Date().toISOString().slice(0, 10)}.zip`); toast('تم حفظ النسخة الاحتياطية ✓'); await refresh(); }
    catch (e) { toast('فشل النسخ الاحتياطي'); }
    setBusy('');
  };
  const restore = async (f) => {
    setBusy('جارٍ الاستعادة…');
    try { const n = await importBackup(f); toast(`تمت استعادة ${fmtNum(n)} منشور ✓`); await refresh(); }
    catch (e) { toast(e.message || 'تعذّرت الاستعادة'); }
    setBusy('');
  };
  const pct = est?.quota ? Math.min(100, (est.usage / est.quota) * 100) : 0;
  return (
    <>
      <Header title="الإعدادات" back />
      <main className="p-4 space-y-4">
        <section className="card p-4">
          <h2 className="font-bold mb-2">المظهر</h2>
          <div className="flex gap-2">{[['auto', 'تلقائي'], ['light', 'نهاري'], ['dark', 'ليلي']].map(([k, l]) => <button key={k} className={`chip flex-1 justify-center ${theme === k ? 'chip-on' : ''}`} onClick={() => setTheme(k)}>{l}</button>)}</div>
        </section>
        <section className="card p-4">
          <h2 className="font-bold mb-2">المساحة</h2>
          {est ? (<>
            <div className="h-3 rounded-full bg-navy-100 dark:bg-navy-800 overflow-hidden"><div className="h-full bg-gold-500" style={{ width: Math.max(2, pct) + '%' }} /></div>
            <p className="text-sm mt-2">المستخدم: <b>{mb(est.usage)}</b> من {mb(est.quota)}</p>
          </>) : <p className="text-sm">غير متاح في هذا المتصفح</p>}
          <p className="text-sm mt-2">الحفظ الدائم: <b>{persisted ? 'مفعّل ✓' : 'غير مفعّل'}</b></p>
          {!persisted && <button className="btn-ghost w-full mt-2" onClick={persist}>طلب الحفظ الدائم</button>}
        </section>
        <section className="card p-4 space-y-2">
          <h2 className="font-bold">النسخ الاحتياطي</h2>
          <p className="text-sm">آخر نسخة احتياطية: <b>{last ? fmtDate(last) : 'لم يتم بعد'}</b></p>
          <p className="text-xs leading-6 text-navy-600 dark:text-navy-100/70">يُحفظ ملف ZIP فيه كل المنشورات والصور والفيديوهات في مجلد التنزيلات. انقله لمكان آمن (Drive أو الكمبيوتر).</p>
          <button className="btn-primary w-full" disabled={!!busy} onClick={backup}><Icon n="download" />أخذ نسخة احتياطية</button>
          <label className={`btn-ghost w-full cursor-pointer ${busy ? 'opacity-50' : ''}`}>
            استعادة من نسخة احتياطية
            <input type="file" accept=".zip,application/zip" className="hidden" disabled={!!busy} onChange={(e) => { const f = e.target.files[0]; e.target.value = ''; if (f) setConfirmImp(f); }} />
          </label>
          {busy && <p className="text-center font-bold text-gold-600">{busy}</p>}
        </section>
      </main>
      {confirmImp && <Confirm text="ستُدمج المنشورات الموجودة في النسخة مع مكتبتك الحالية (المنشور المتطابق يُستبدل). متابعة؟" ok="استعادة" onNo={() => setConfirmImp(null)} onYes={() => { const f = confirmImp; setConfirmImp(null); restore(f); }} />}
    </>
  );
}
