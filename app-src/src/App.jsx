import { useEffect, useState } from 'react';
import { Home, Categories, Section, Favs, Recent, Search, Detail, go } from './screens1';
import { Form, Settings } from './screens2';
import { Icon, Toaster } from './ui';

const useHash = () => {
  const [h, setH] = useState(location.hash || '#/');
  useEffect(() => { const f = () => { setH(location.hash || '#/'); window.scrollTo(0, 0); }; addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  return h;
};
const getTheme = () => { try { return localStorage.getItem('theme') || 'auto'; } catch { return 'auto'; } };

export default function App() {
  const hash = useHash();
  const [theme, setThemeState] = useState(getTheme);
  useEffect(() => {
    const mq = matchMedia('(prefers-color-scheme: dark)');
    const apply = () => document.documentElement.classList.toggle('dark', theme === 'dark' || (theme === 'auto' && mq.matches));
    apply(); mq.addEventListener('change', apply); return () => mq.removeEventListener('change', apply);
  }, [theme]);
  useEffect(() => { try { navigator.storage?.persist?.(); } catch { /* تجاهل */ } }, []);
  const setTheme = (t) => { setThemeState(t); try { localStorage.setItem('theme', t); } catch { /* تجاهل */ } };

  const [path, query = ''] = hash.slice(1).split('?');
  const parts = path.split('/').filter(Boolean);
  const qs = new URLSearchParams(query);
  let screen;
  switch (parts[0]) {
    case 'cats': screen = <Categories />; break;
    case 'cat': screen = <Section id={parts[1]} key={parts[1]} />; break;
    case 'add': screen = <Form preset={qs.get('section')} key={hash} />; break;
    case 'edit': screen = <Form id={parts[1]} key={parts[1]} />; break;
    case 'post': screen = <Detail id={parts[1]} key={parts[1]} />; break;
    case 'favs': screen = <Favs />; break;
    case 'recent': screen = <Recent />; break;
    case 'search': screen = <Search />; break;
    case 'settings': screen = <Settings theme={theme} setTheme={setTheme} />; break;
    default: screen = <Home />;
  }
  const tab = { '': 'home', cats: 'cats', cat: 'cats', add: 'add', edit: 'add', favs: 'favs', search: 'search' }[parts[0] || ''] ?? '';
  const nav = [['home', '#/', 'home', 'الرئيسية'], ['cats', '#/cats', 'grid', 'الأقسام'], ['add', '#/add', 'plus', 'إضافة'], ['favs', '#/favs', 'star', 'المفضلة'], ['search', '#/search', 'search', 'البحث']];
  return (
    <div className="min-h-screen max-w-2xl mx-auto text-navy-900 dark:text-navy-50 pb-[calc(72px+env(safe-area-inset-bottom))]">
      {screen}
      <nav className="fixed bottom-0 inset-x-0 z-50 bg-white dark:bg-navy-900 border-t border-navy-100 dark:border-navy-800 pb-[env(safe-area-inset-bottom)]">
        <div className="max-w-2xl mx-auto grid grid-cols-5">
          {nav.map(([k, href, ic, label]) => k === 'add' ? (
            <button key={k} onClick={() => go(href)} className="flex flex-col items-center justify-center min-h-[64px] -mt-5" aria-label={label}>
              <span className="bg-gold-500 text-navy-950 rounded-full p-3 shadow-lg"><Icon n={ic} c="w-7 h-7" /></span>
              <span className="text-[11px] font-bold">{label}</span>
            </button>) : (
            <button key={k} onClick={() => go(href)} className={`flex flex-col items-center justify-center min-h-[64px] gap-0.5 ${tab === k ? 'text-gold-600 dark:text-gold-400' : 'text-navy-600 dark:text-navy-100/70'}`}>
              <Icon n={ic} fill={false} /><span className="text-[11px] font-bold">{label}</span>
            </button>))}
        </div>
      </nav>
      <Toaster />
    </div>
  );
}
