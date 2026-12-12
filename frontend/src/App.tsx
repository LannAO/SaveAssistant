import { useEffect, useState } from "react";
import { api } from "./api";
import { ErrorBox } from "./components/ui";
import Assistant from "./pages/Assistant";
import Club from "./pages/Club";
import Dashboard from "./pages/Dashboard";
import Decisions from "./pages/Decisions";
import Imports from "./pages/Imports";
import Performance from "./pages/Performance";
import PlayerPage from "./pages/Player";
import Priorities from "./pages/Priorities";
import Recruitment from "./pages/Recruitment";
import Saves from "./pages/Saves";
import Squad from "./pages/Squad";
import Tactics from "./pages/Tactics";

export type Save = { id: string; name: string; club_name: string | null };
export type Nav = (page: string, arg?: string) => void;

const PAGES: [string, string][] = [
  ["dashboard", "Dashboard"], ["imports", "Imports"], ["squad", "Squad"], ["performance", "Performance"],
  ["recruitment", "Recruitment"], ["tactics", "Tactics"], ["club", "Identity & Plan"],
  ["priorities", "Priorities"], ["decisions", "Decisions"], ["assistant", "Sporting Director"],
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

  if (!save) return <Shell><Saves onSelect={choose} /></Shell>;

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
          <div className="mb-1 text-xs uppercase tracking-wide text-slate-500">Save</div>
          <div className="mb-3 font-semibold">{save.name}</div>
          {save.club_name && <div className="-mt-3 mb-3 text-sm text-slate-500">{save.club_name}</div>}
          <nav className="flex flex-col gap-0.5">
            {PAGES.map(([k, label]) => (
              <a key={k} href={`#/${k}`}
                className={`rounded px-2 py-1 text-sm ${page === k ? "bg-slate-900 text-white" : "hover:bg-slate-100"}`}>
                {label}
              </a>
            ))}
          </nav>
          <button className="btn-ghost mt-4 w-full" onClick={() => choose(null)}>Switch save</button>
          <p className="mt-4 text-xs text-slate-400">Save Assistant advises. You decide and act in the game.</p>
        </aside>
        <main className="min-w-0 flex-1 p-6"><ErrorBox error={error} />{body}</main>
      </div>
    </Shell>
  );
}

function Shell({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen">{children}</div>;
}
