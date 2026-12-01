import Dexie from 'dexie';
import JSZip from 'jszip';
import { makeThumb } from './media';

export const db = new Dexie('physio-art-library');
db.version(1).stores({
  posts: 'id, section, favorite, isQuickReply, updatedAt, lastUsedAt, *tags, *branches',
  media: 'id, postId',
  meta: 'key',
});

export const uuid = () => (crypto.randomUUID ? crypto.randomUUID() : 'id-' + Date.now() + '-' + Math.random().toString(16).slice(2));

export async function getMeta(key, def = null) { const r = await db.meta.get(key); return r ? r.value : def; }
export const setMeta = (key, value) => db.meta.put({ key, value });

// حفظ منشور مع الميديا. keepIds = معرّفات الميديا القديمة المراد إبقاؤها، newFiles = ملفات جديدة
export async function savePost(data, keepIds, newFiles) {
  const now = Date.now();
  const id = data.id || uuid();
  const old = data.id ? await db.posts.get(id) : null;
  const thumbs = [];
  for (const f of newFiles) thumbs.push(await makeThumb(f));
  await db.transaction('rw', db.posts, db.media, async () => {
    const existing = await db.media.where('postId').equals(id).toArray();
    const keep = existing.filter((m) => keepIds.includes(m.id));
    await db.media.bulkDelete(existing.filter((m) => !keepIds.includes(m.id)).map((m) => m.id));
    const added = newFiles.map((f, i) => ({
      id: uuid(), postId: id, kind: f.type.startsWith('video') ? 'video' : 'image',
      name: f.name, type: f.type, blob: f, thumb: thumbs[i], order: 0,
    }));
    const all = [...keep.sort((a, b) => a.order - b.order), ...added].map((m, i) => ({ ...m, order: i }));
    await db.media.bulkPut(all);
    const first = all[0];
    await db.posts.put({
      ...(old || { createdAt: now, lastUsedAt: null, useCount: 0 }),
      ...data, id, updatedAt: now,
      cover: first ? first.thumb || null : null,
      coverKind: first ? first.kind : null,
      imageCount: all.filter((m) => m.kind === 'image').length,
      videoCount: all.filter((m) => m.kind === 'video').length,
    });
  });
  return id;
}

export async function deletePost(id) {
  await db.transaction('rw', db.posts, db.media, async () => {
    await db.media.where('postId').equals(id).delete();
    await db.posts.delete(id);
  });
}
export async function markUsed(id) {
  await db.posts.where('id').equals(id).modify((p) => { p.lastUsedAt = Date.now(); p.useCount = (p.useCount || 0) + 1; });
}
export const toggleFav = (p) => db.posts.update(p.id, { favorite: p.favorite ? 0 : 1 });

// ---------- النسخ الاحتياطي ----------
export async function exportBackup() {
  const posts = await db.posts.toArray();
  const media = await db.media.toArray();
  const zip = new JSZip();
  zip.file('data.json', JSON.stringify({
    app: 'physio-art-library', version: 1, exportedAt: Date.now(),
    posts: posts.map(({ cover, ...p }) => p),
    media: media.map(({ blob, thumb, ...m }) => m),
  }));
  for (const m of media) {
    zip.file('files/' + m.id, m.blob, { compression: 'STORE' });
    if (m.thumb) zip.file('thumbs/' + m.id, m.thumb, { compression: 'STORE' });
  }
  const blob = await zip.generateAsync({ type: 'blob', streamFiles: true });
  await setMeta('lastBackup', Date.now());
  return blob;
}

export async function importBackup(file) {
  const zip = await JSZip.loadAsync(file);
  const dataFile = zip.file('data.json');
  if (!dataFile) throw new Error('ملف غير صالح');
  const data = JSON.parse(await dataFile.async('string'));
  if (data.app !== 'physio-art-library') throw new Error('ملف غير صالح');
  const mediaRows = [];
  for (const m of data.media) {
    const f = zip.file('files/' + m.id);
    if (!f) continue;
    const t = zip.file('thumbs/' + m.id);
    mediaRows.push({ ...m, blob: new Blob([await f.async('arraybuffer')], { type: m.type }), thumb: t ? new Blob([await t.async('arraybuffer')], { type: 'image/jpeg' }) : null });
  }
  const covers = {};
  [...mediaRows].sort((a, b) => a.order - b.order).forEach((m) => { if (!(m.postId in covers)) covers[m.postId] = m.thumb; });
  const posts = data.posts.map((p) => ({ ...p, cover: covers[p.id] || null }));
  await db.transaction('rw', db.posts, db.media, async () => { await db.posts.bulkPut(posts); await db.media.bulkPut(mediaRows); });
  await setMeta('lastBackup', Date.now());
  return posts.length;
}
