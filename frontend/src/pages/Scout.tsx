import { ArrowDown, ArrowUp, Ban, Crosshair, Eye, Search, SlidersHorizontal, TrendingUp, X } from "lucide-react";
import { useMemo, useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Avatar, Money, PosChips, Stars, groupShort, moneyMax } from "../components/fm";
import { Empty, ErrorBox, Loading, V, errorText, useLoad } from "../components/ui";
import { t } from "../i18n";

type Mark = { status: "target" | "watch" | "discarded"; note: string | null; at: string } | null;
type Row = {
  player_id: string; name: string; positions: string | null; position_groups: string[]; age: number | null;
  nationality: string | null; club: string | null; status: string | null; current_stars: number | null;
  potential_stars: number | null; market_value: unknown; wage: unknown; recommendation: number | null;
  knowledge: string | null; above_squad_best_in: string[]; groups_missing_in_squad: string[]; mark: Mark;
};
type Baseline = Record<string, { count: number; best_potential_stars: number | null; best_players: string[] }>;

const GROUP_ORDER = ["GK", "CB", "FB", "WB", "DM", "CM", "WM", "AM", "W", "ST"];
const TABS = ["all", "target", "watch", "discarded"] as const;
type SortKey = "name" | "age" | "current_stars" | "potential_stars" | "market_value" | "wage" | "recommendation";

const MARK_META = {
  target: { icon: Crosshair, label: () => t("Target"), tone: "text-good" },
  watch: { icon: Eye, label: () => t("Watch"), tone: "text-accent" },
  discarded: { icon: Ban, label: () => t("Discarded"), tone: "text-bad" },
} as const;

export default function Scout({ saveId, nav }: { saveId: string; nav: Nav }) {
  const r = useLoad(() => api.get<any>(`/saves/${saveId}/scouting`), [saveId]);
  const [rows, setRows] = useState<Row[] | null>(null);
  const data: Row[] = rows ?? r.data?.players ?? [];
  const baseline: Baseline = r.data?.squad_baseline ?? {};

  const [tab, setTab] = useState<(typeof TABS)[number]>("all");
  const [q, setQ] = useState("");
  const [groups, setGroups] = useState<string[]>([]);
  const [maxAge, setMaxAge] = useState("");
  const [minPot, setMinPot] = useState("");
  const [minCur, setMinCur] = useState("");
  const [maxValue, setMaxValue] = useState("");
  const [onlyAbove, setOnlyAbove] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "potential_stars", dir: -1 });
  const [err, setErr] = useState<string | null>(null);

  const counts = useMemo(() => ({
    all: data.filter((x) => x.mark?.status !== "discarded").length,
    target: data.filter((x) => x.mark?.status === "target").length,
    watch: data.filter((x) => x.mark?.status === "watch").length,
    discarded: data.filter((x) => x.mark?.status === "discarded").length,
  }), [data]);

  const shown = useMemo(() => {
    const norm = (s: string) => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
    const out = data.filter((x) => {
      if (tab === "all" ? x.mark?.status === "discarded" : x.mark?.status !== tab) return false;
      if (q && !norm(`${x.name} ${x.club ?? ""}`).includes(norm(q))) return false;
      if (groups.length && !x.position_groups.some((g) => groups.includes(g))) return false;
      if (maxAge && (x.age === null || x.age > Number(maxAge))) return false;
      if (minPot && (x.potential_stars === null || x.potential_stars < Number(minPot))) return false;
      if (minCur && (x.current_stars === null || x.current_stars < Number(minCur))) return false;
      if (maxValue) { const v = moneyMax(x.market_value); if (v === null || v > Number(maxValue) * 1e6) return false; }
      if (onlyAbove && x.above_squad_best_in.length === 0) return false;
      return true;
    });
    const val = (x: Row): number | string | null =>
      sort.key === "name" ? x.name : sort.key === "market_value" || sort.key === "wage" ? moneyMax(x[sort.key]) : x[sort.key];
    return out.sort((a, b) => {
      const va = val(a), vb = val(b);
      if (va === null && vb === null) return a.name.localeCompare(b.name);
      if (va === null) return 1;
      if (vb === null) return -1;
      const c = typeof va === "string" ? va.localeCompare(vb as string) : (va as number) - (vb as number);
      return c * sort.dir || a.name.localeCompare(b.name);
    });
  }, [data, tab, q, groups, maxAge, minPot, minCur, maxValue, onlyAbove, sort]);

  const mark = async (row: Row, status: "target" | "watch" | "discarded") => {
    const next = row.mark?.status === status ? "none" : status;
    try {
      const res = await api.post<any>(`/saves/${saveId}/scouting/${row.player_id}/mark`, { status: next, note: row.mark?.note ?? null });
      setRows(data.map((x) => (x.player_id === row.player_id ? { ...x, mark: res.mark } : x)));
    } catch (e) { setErr(errorText(e)); }
  };

  const filtersOn = [q, maxAge, minPot, minCur, maxValue].some(Boolean) || groups.length > 0 || onlyAbove;
  const clear = () => { setQ(""); setGroups([]); setMaxAge(""); setMinPot(""); setMinCur(""); setMaxValue(""); setOnlyAbove(false); };
  const head = (key: SortKey, label: string, cls = "") => (
    <th className={cls}>
      <button className="inline-flex items-center gap-1 hover:text-ink" onClick={() => setSort({ key, dir: sort.key === key ? (-sort.dir as 1 | -1) : key === "name" ? 1 : -1 })}>
        {label}{sort.key === key && (sort.dir === 1 ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}
      </button>
    </th>
  );

  if (r.loading && !r.data) return <Loading loading />;
  return (
    <div>
      <h1 className="page-title">{t("Scouting")}</h1>
      <p className="page-sub">{r.data ? t("{n} scouted players, compared with your squad of {m}. Mark targets and they stay marked across imports.", { n: r.data.total, m: r.data.squad_size }) : ""}</p>
      <ErrorBox error={r.error ?? err} />

      {r.data && r.data.total === 0 ? (
        <Empty>
          <p className="mb-3">{t("No scouted players yet. Export a recruitment or shortlist view from FM27 as CSV and import it.")}</p>
          <button className="btn go" onClick={() => nav("imports")}>{t("Import a file")}</button>
        </Empty>
      ) : (<>
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <div className="seg" role="tablist">
            {TABS.map((k) => (
              <button key={k} role="tab" aria-selected={tab === k} className="seg-item" onClick={() => setTab(k)}>
                {k === "all" ? t("All") : MARK_META[k].label()} <span className="seg-count">{counts[k]}</span>
              </button>
            ))}
          </div>
          <div className="relative ml-auto">
            <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
            <input className="input w-64 pl-9" placeholder={t("Search name or club")} value={q} onChange={(e) => setQ(e.target.value)} data-testid="scout-search" />
          </div>
          <button className={`btn-icon ${showFilters ? "is-on" : ""}`} onClick={() => setShowFilters(!showFilters)} title={t("Filters")}>
            <SlidersHorizontal size={16} />
          </button>
        </div>

        {showFilters && (
          <div className="card mb-4 !py-4">
            <div className="flex flex-wrap items-end gap-x-6 gap-y-4">
              <div>
                <div className="label mb-1.5">{t("Position")}</div>
                <div className="flex flex-wrap gap-1">
                  {GROUP_ORDER.map((g) => (
                    <button key={g} className={`pill ${groups.includes(g) ? "is-on" : ""}`}
                      onClick={() => setGroups(groups.includes(g) ? groups.filter((x) => x !== g) : [...groups, g])}>
                      {groupShort(g)}
                    </button>
                  ))}
                </div>
              </div>
              <label className="block"><div className="label mb-1.5">{t("Max age")}</div>
                <input className="input w-20" inputMode="numeric" value={maxAge} onChange={(e) => setMaxAge(e.target.value.replace(/\D/g, ""))} /></label>
              <label className="block"><div className="label mb-1.5">{t("Current ★ at least")}</div>
                <select className="input w-24" value={minCur} onChange={(e) => setMinCur(e.target.value)}>
                  <option value="">—</option>{[1, 2, 3, 3.5, 4, 4.5, 5].map((s) => <option key={s} value={s}>{String(s).replace(".", ",")}</option>)}
                </select></label>
              <label className="block"><div className="label mb-1.5">{t("Potential ★ at least")}</div>
                <select className="input w-24" value={minPot} onChange={(e) => setMinPot(e.target.value)}>
                  <option value="">—</option>{[1, 2, 3, 3.5, 4, 4.5, 5].map((s) => <option key={s} value={s}>{String(s).replace(".", ",")}</option>)}
                </select></label>
              <label className="block"><div className="label mb-1.5">{t("Max value (M €)")}</div>
                <input className="input w-24" inputMode="decimal" value={maxValue} onChange={(e) => setMaxValue(e.target.value.replace(",", ".").replace(/[^\d.]/g, ""))} /></label>
              <label className="flex h-10 cursor-pointer items-center gap-2 text-[14px]">
                <input type="checkbox" checked={onlyAbove} onChange={(e) => setOnlyAbove(e.target.checked)} />
                {t("Only above my best in the position")}
              </label>
              {filtersOn && <button className="btn-ghost no-arrow ml-auto" onClick={clear}><X size={14} className="mr-1 inline" />{t("Clear filters")}</button>}
            </div>
          </div>
        )}

        <div className="grid gap-5 min-[1600px]:grid-cols-[1fr_260px]">
          <div className="card !p-0 min-w-0 overflow-hidden">
            <div className="flex items-center justify-between px-5 py-3 text-[13px] text-muted">
              <span>{t("{n} players", { n: shown.length })}</span>
              <span>{t("Click a player for the full profile")}</span>
            </div>
            {shown.length === 0 ? <div className="px-5 pb-5"><Empty>{tab === "all" ? t("No player matches these filters.") : t("Nobody here yet. Use the buttons on each row to mark players.")}</Empty></div> : (
              <div className="overflow-x-auto">
                <table className="tbl tbl-players">
                  <thead><tr>
                    {head("name", t("Player"), "pl-5")}<th>{t("Positions")}</th>{head("age", t("Age"))}
                    {head("current_stars", t("Current"))}{head("potential_stars", t("Potential"))}
                    {head("market_value", t("Value / wage"))}
                    {r.data?.fields_present?.recommendation && head("recommendation", t("Rec."))}
                    <th>{t("Status")}</th><th className="pr-5 text-right">{t("Mark")}</th>
                  </tr></thead>
                  <tbody>{shown.map((x) => (
                    <tr key={x.player_id} className="cursor-pointer" onClick={() => nav("player", x.player_id)} data-testid="scout-row">
                      <td className="pl-5">
                        <div className="flex items-center gap-3">
                          <Avatar name={x.name} />
                          <div className="min-w-0">
                            <div className="flex items-center gap-1.5 whitespace-nowrap font-medium">{x.name}
                              {x.above_squad_best_in.length > 0 && (
                                <span className="inline-flex items-center gap-0.5 rounded-[5px] bg-good/15 px-1 text-[12px] text-good"
                                  title={t("Higher potential opinion than anyone in your squad at {groups}", { groups: x.above_squad_best_in.map(groupShort).join(", ") })}>
                                  <TrendingUp size={12} />{x.above_squad_best_in.map(groupShort).join(" ")}
                                </span>)}
                            </div>
                            <div className="max-w-[220px] truncate text-[13px] text-muted">{x.club ?? t("No club")}{x.nationality ? ` · ${x.nationality}` : ""}</div>
                          </div>
                        </div>
                      </td>
                      <td><PosChips groups={x.position_groups} raw={x.positions} max={2} /></td>
                      <td className="font-mono"><V v={x.age} /></td>
                      <td><Stars value={x.current_stars} size={13} /></td>
                      <td><Stars value={x.potential_stars} size={13} /></td>
                      <td><div><Money v={x.market_value} /></div><div className="text-[13px] text-muted"><Money v={x.wage} suffix={t("/wk")} /></div></td>
                      {r.data?.fields_present?.recommendation && <td className="font-mono"><V v={x.recommendation} /></td>}
                      <td className="text-[13px] text-muted"><V v={x.status} /></td>
                      <td className="pr-5" onClick={(e) => e.stopPropagation()}>
                        <div className="flex justify-end gap-1">
                          {(Object.keys(MARK_META) as (keyof typeof MARK_META)[]).map((k) => {
                            const M = MARK_META[k]; const on = x.mark?.status === k;
                            return (
                              <button key={k} className={`btn-icon sm ${on ? `is-on ${M.tone}` : ""}`} title={M.label()} aria-pressed={on}
                                onClick={() => mark(x, k)} data-testid={`mark-${k}`}><M.icon size={15} /></button>);
                          })}
                        </div>
                      </td>
                    </tr>))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <aside className="min-w-0 space-y-4">
            <div className="card">
              <h2 className="card-title mb-1">{t("Your squad by position")}</h2>
              <p className="mb-3 text-[13px] text-muted">{t("Best potential opinion among your players. Click to filter.")}</p>
              <div className="grid gap-1 sm:grid-cols-2 lg:grid-cols-5 min-[1600px]:grid-cols-1">
                {GROUP_ORDER.map((g) => {
                  const b = baseline[g];
                  return (
                    <button key={g} onClick={() => setGroups([g])} title={b?.best_players.join(", ") ?? ""}
                      className="flex w-full items-center justify-between rounded-[8px] px-2 py-1.5 text-left hover:bg-raised">
                      <span className="flex items-center gap-2"><PosChips groups={[g]} /><span className="text-[13px] text-muted">{b ? t("{n} players", { n: b.count }) : t("nobody")}</span></span>
                      {b ? <Stars value={b.best_potential_stars} size={12} /> : <span className="text-[13px] text-bad">{t("gap")}</span>}
                    </button>);
                })}
              </div>
            </div>
            <ul className="space-y-2 px-1 text-[13px] text-muted">{r.data?.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>
            <button className="btn-ghost" onClick={() => nav("recruitment")}>{t("Compare match statistics")}</button>
          </aside>
        </div>
      </>)}
    </div>
  );
}
