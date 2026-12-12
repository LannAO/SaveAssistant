import { lazy, Suspense, useEffect, useState } from "react";
import { api } from "./api";
import { ErrorBox, Loading } from "./components/ui";
import { desktopInfo, type DesktopInfo } from "./desktop";
import { LANGS, getLang, setLang, t, type Lang } from "./i18n";
import Saves from "./pages/Saves";

const Assistant = lazy(() => import("./pages/Assistant"));
const Club = lazy(() => import("./pages/Club"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Decisions = lazy(() => import("./pages/Decisions"));
const Imports = lazy(() => import("./pages/Imports"));
const Performance = lazy(() => import("./pages/Performance"));
const PlayerPage = lazy(() => import("./pages/Player"));
const Priorities = lazy(() => import("./pages/Priorities"));
const Recruitment = lazy(() => import("./pages/Recruitment"));
const Squad = lazy(() => import("./pages/Squad"));
const Tactics = lazy(() => import("./pages/Tactics"));

export type Save = { id: string; name: string; club_name: string | null };
export type Nav = (page: string, arg?: string) => void;

const PAGES = (): [string, string][] => [
  ["dashboard", t("Dashboard")], ["imports", t("Imports")], ["squad", t("Squad")], ["performance", t("Performance")],
  ["recruitment", t("Recruitment")], ["tactics", t("Tactics")], ["club", t("Identity & Plan")],
  ["priorities", t("Priorities")], ["decisions", t("Decisions")], ["assistant", t("Sporting Director")],
];

function parseHash(): [string, string | undefined] {
  const [p, a] = window.location.hash.replace(/^#\/?/, "").split("/");
  return [p || "dashboard", a];
}

export default function App() {
  const [save, setSave] = useState<Save | null>(null);
  const [[page, arg], setRoute] = useState(parseHash());
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const on = () => setRoute(parseHash());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);

  useEffect(() => {
    const id = localStorage.getItem("saveId");
    if (id) api.get<Save>(`/saves/${id}`).then(setSave).catch(() => localStorage.removeItem("saveId"));
  }, []);

  const nav: Nav = (p, a) => { window.location.hash = a ? `/${p}/${a}` : `/${p}`; };
  const choose = (s: Save | null) => {
    setSave(s);
    if (s) localStorage.setItem("saveId", s.id); else localStorage.removeItem("saveId");
    setError(null);
  };

  if (!save) return <Shell><div className="flex justify-end p-3"><LangSwitch /></div><Saves onSelect={choose} /></Shell>;

  const props = { saveId: save.id, nav };
  const body = {
      dashboard: <Dashboard {...props} />, imports: <Imports {...props} />, squad: <Squad {...props} />,
      performance: <Performance {...props} />, recruitment: <Recruitment {...props} />,
      tactics: <Tactics {...props} />, club: <Club {...props} />, priorities: <Priorities {...props} />,
      decisions: <Decisions {...props} />, assistant: <Assistant {...props} />,
      player: <PlayerPage {...props} playerId={arg ?? ""} />,
  }[page] ?? <Dashboard {...props} />;

  return (
    <Shell>
      <div className="flex min-h-screen">
        <aside className="w-56 shrink-0 border-r border-slate-200 bg-white p-3">
          <div className="mb-1 text-xs uppercase tracking-wide text-slate-500">{t("Current save")}</div>
          <div className="mb-3 font-semibold">{save.name}</div>
          {save.club_name && <div className="-mt-3 mb-3 text-sm text-slate-500">{save.club_name}</div>}
          <nav className="flex flex-col gap-0.5">
            {PAGES().map(([k, label]) => (
              <a key={k} href={`#/${k}`}
                className={`rounded px-2 py-1 text-sm ${page === k ? "bg-slate-900 text-white" : "hover:bg-slate-100"}`}>
                {label}
              </a>
            ))}
          </nav>
          <button className="btn-ghost mt-4 w-full" onClick={() => choose(null)}>{t("Switch save")}</button>
          <p className="mt-4 text-xs text-slate-400">{t("Save Assistant advises. You decide and act in the game.")}</p>
          <div className="mt-4"><LangSwitch /></div>
          <DesktopNote />
        </aside>
        <main className="min-w-0 flex-1 p-6"><ErrorBox error={error} /><Suspense fallback={<Loading loading />}>{body}</Suspense></main>
      </div>
    </Shell>
  );
}

function LangSwitch() {
  return (
    <label className="text-xs text-slate-500">{t("Language")}{" "}
      <select className="input py-0 text-xs" value={getLang()} onChange={(e) => setLang(e.target.value as Lang)} data-testid="lang">
        {LANGS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
      </select>
    </label>
  );
}

/** In the desktop app, says where the data is kept on this computer. */
function DesktopNote() {
  const [info, setInfo] = useState<DesktopInfo | null>(null);
  useEffect(() => { desktopInfo().then(setInfo).catch(() => setInfo(null)); }, []);
  if (!info) return null;
  return <p className="mt-3 break-all text-xs text-slate-400" data-testid="desktop-note">{t("Your data is kept in {folder}", { folder: info.data_folder })}</p>;
}

function Shell({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen">{children}</div>;
}
