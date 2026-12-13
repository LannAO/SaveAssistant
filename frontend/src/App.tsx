import { Activity, Binoculars, FileUp, Flag, Gavel, LayoutDashboard, ListChecks, MessagesSquare, Shapes, Users, type LucideIcon } from "lucide-react";
import { lazy, Suspense, useEffect, useState } from "react";
import { api } from "./api";
import { ErrorBox, Loading } from "./components/ui";
import { desktopInfo, type DesktopInfo } from "./desktop";
import { LANGS, getLang, setLang, t, type Lang } from "./i18n";
import Saves from "./pages/Saves";
import UpdateBanner from "./components/UpdateBanner";

const Assistant = lazy(() => import("./pages/Assistant"));
const Club = lazy(() => import("./pages/Club"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Decisions = lazy(() => import("./pages/Decisions"));
const Imports = lazy(() => import("./pages/Imports"));
const Performance = lazy(() => import("./pages/Performance"));
const PlayerPage = lazy(() => import("./pages/Player"));
const Priorities = lazy(() => import("./pages/Priorities"));
const Recruitment = lazy(() => import("./pages/Recruitment"));
const Scout = lazy(() => import("./pages/Scout"));
const Squad = lazy(() => import("./pages/Squad"));
const Tactics = lazy(() => import("./pages/Tactics"));

export type Save = { id: string; name: string; club_name: string | null };
export type Nav = (page: string, arg?: string) => void;

type NavItem = [string, string, LucideIcon];
const SECTIONS = (): [string | null, NavItem[]][] => [
  [null, [["dashboard", t("Dashboard"), LayoutDashboard], ["assistant", t("Sporting Director"), MessagesSquare]]],
  [t("Club"), [["squad", t("Squad"), Users], ["performance", t("Performance"), Activity], ["tactics", t("Tactics"), Shapes]]],
  [t("Market"), [["scout", t("Scouting"), Binoculars]]],
  [t("Planning"), [["club", t("Identity & Plan"), Flag], ["priorities", t("Priorities"), ListChecks], ["decisions", t("Decisions"), Gavel]]],
  [t("Data"), [["imports", t("Imports"), FileUp]]],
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

  if (!save) return <Shell><Saves onSelect={choose} langSwitch={<LangSwitch />} brand={<Brand />} /></Shell>;

  const props = { saveId: save.id, nav };
  const body = {
      dashboard: <Dashboard {...props} />, imports: <Imports {...props} />, squad: <Squad {...props} />,
      performance: <Performance {...props} />, recruitment: <Recruitment {...props} />, scout: <Scout {...props} />,
      tactics: <Tactics {...props} />, club: <Club {...props} />, priorities: <Priorities {...props} />,
      decisions: <Decisions {...props} />, assistant: <Assistant {...props} />,
      player: <PlayerPage {...props} playerId={arg ?? ""} />,
  }[page] ?? <Dashboard {...props} />;

  return (
    <Shell>
      <div className="flex min-h-screen">
        <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col overflow-y-auto border-r border-line bg-surface px-4 py-5">
          <Brand />
          <div className="mt-6 rounded-[12px] border border-line px-3 py-3">
            <div className="label">{t("Current save")}</div>
            <div className="mt-0.5 truncate font-medium" title={save.name}>{save.name}</div>
            {save.club_name && <div className="truncate text-sm text-muted">{save.club_name}</div>}
          </div>
          <nav className="mt-3 flex flex-col gap-0.5" aria-label={t("Pages")}>
            {SECTIONS().map(([title, items], i) => (
              <div key={i} className="flex flex-col gap-0.5">
                {title && <div className="side-group">{title}</div>}
                {items.map(([k, label, Icon]) => (
                  <a key={k} href={`#/${k}`} className="side-link"
                    aria-current={page === k || (k === "scout" && page === "recruitment") ? "page" : undefined}>
                    <Icon size={17} strokeWidth={1.75} />{label}
                  </a>
                ))}
              </div>
            ))}
          </nav>
          <div className="mt-auto space-y-3 pt-6">
            <button className="btn-ghost" onClick={() => choose(null)}>{t("Switch save")}</button>
            <LangSwitch />
            <p className="text-[13px] leading-snug text-faint">{t("Save Assistant advises. You decide and act in the game.")}</p>
            <DesktopNote />
          </div>
        </aside>
        <main className="min-w-0 flex-1">
          <div className="mx-auto max-w-[1280px] px-10 py-9">
            <ErrorBox error={error} />
            <Suspense fallback={<Loading loading />}>
              <div key={`${page}/${arg ?? ""}`} className="page-enter">{body}</div>
            </Suspense>
          </div>
        </main>
      </div>
    </Shell>
  );
}

function Brand() {
  return (
    <div className="flex items-center gap-2.5 px-1">
      <span className="mark" aria-hidden="true" />
      <span className="text-[19px] font-medium tracking-[-0.03em]">Save Assistant</span>
    </div>
  );
}

function LangSwitch() {
  return (
    <label className="flex items-center gap-2 text-[13px] font-medium text-muted">{t("Language")}
      <select className="input h-8 text-[13px]" value={getLang()} onChange={(e) => setLang(e.target.value as Lang)} data-testid="lang">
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
  return <p className="break-all text-[13px] leading-snug text-faint" data-testid="desktop-note">{t("Your data is kept in {folder}", { folder: info.data_folder })}</p>;
}

function Shell({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen">{children}<UpdateBanner /></div>;
}
