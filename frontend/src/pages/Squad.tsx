import { ArrowDown, ArrowUp } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { ATTR_GROUPS, AbilityBar, Attr, Avatar, Dash, Money, PosChips, Stars, fieldLabel, groupShort } from "../components/fm";
import { Empty, ErrorBox, Loading, V, useLoad } from "../components/ui";
import { getLang, t } from "../i18n";

type P = {
  player_id: string; name: string; positions: string | null; position_groups: string[]; age: number | null;
  minutes: number | null; wage: unknown; market_value: unknown; contract_expiry: string | null;
  days_to_contract_expiry: number | null; nationality: string | null; status: string | null; fields: Record<string, any>;
};

const GROUP_ORDER = ["GK", "CB", "FB", "WB", "DM", "CM", "WM", "AM", "W", "ST"];
const TABS = ["overview", "attributes", "stats", "contracts"] as const;

// Short attribute headers in FM's Portuguese style; the full name is the tooltip.
const ABBR_PT: Record<string, string> = {
  corners: "Can", crossing: "Cru", dribbling: "Fnt", finishing: "Fin", first_touch: "1ºT", free_kick_taking: "Liv",
  heading: "Cab", long_shots: "RLo", long_throws: "LLo", marking: "Mar", passing: "Pas", penalty_taking: "Pen",
  tackling: "Des", technique: "Téc", aggression: "Agr", anticipation: "Ant", bravery: "Bra", composure: "Cmp",
  concentration: "Con", decisions: "Dec", determination: "Det", flair: "Imv", leadership: "Lid", off_the_ball: "SBo",
  positioning: "Pos", teamwork: "TEq", vision: "Vis", work_rate: "ITr", acceleration: "Ace", agility: "Agi",
  balance: "Equ", jumping_reach: "Imp", natural_fitness: "Apt", pace: "Vel", stamina: "Res", strength: "For",
  aerial_reach: "AAé", command_of_area: "CÁr", communication: "Cmu", eccentricity: "Exc", handling: "JMã",
  kicking: "Pon", one_on_ones: "1x1", punching: "Pun", reflexes: "Ref", rushing_out: "Saí", throwing: "Lan",
  adaptability: "Ada", ambition: "Amb", consistency: "Cst", controversy: "Ctv", dirtiness: "JSu",
  important_matches: "JIm", injury_proneness: "PLe", loyalty: "Lea", pressure: "Pre", professionalism: "Pro",
  sportsmanship: "Dsp", temperament: "Tem", versatility: "Ver",
};
const abbr = (a: string) => (getLang() === "pt" ? ABBR_PT[a] : undefined) ?? a.replace(/_/g, " ").slice(0, 3).replace(/^./, (c) => c.toUpperCase());

// Match statistics shown on the stats tab (raw, as exported), when present.
const STATS = ["stat.starts", "stat.minutes", "stat.goals", "stat.assists", "stat.average_rating", "stat.xg", "stat.xa",
  "stat.shots", "stat.key_passes", "stat.pass_completion_pct", "stat.tackles_won", "stat.interceptions",
  "stat.headers_won", "stat.player_of_the_match", "stat.yellow_cards"];

type Col = { key: string; label: ReactNode; title?: string; value: (p: P) => any; render: (p: P) => ReactNode; cls?: string };

export default function Squad({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ov = useLoad(() => api.get<any>(`/saves/${saveId}/squad`), [saveId]);
  const labels = useLoad(() => api.get<Record<string, string>>(`/saves/${saveId}/field-labels`), [saveId]);
  const [tab, setTab] = useState<(typeof TABS)[number]>("overview");
  const [groups, setGroups] = useState<string[]>([]);
  const [attrGroup, setAttrGroup] = useState(0);
  const s = ov.data;
  const players: P[] = s?.players ?? [];
  const lbl = (f: string) => fieldLabel(labels.data, f);

  const filtered = useMemo(() => players.filter((p) => !groups.length || p.position_groups.some((g) => groups.includes(g))), [players, groups]);
  const has = (f: string) => players.some((p) => p.fields[f] !== undefined && p.fields[f] !== null);

  const nameCol: Col = {
    key: "name", label: t("Player"), value: (p) => p.name, render: (p) => (
      <div className="flex items-center gap-3">
        <Avatar name={p.name} />
        <div className="min-w-0"><div className="whitespace-nowrap font-medium">{p.name}</div>
          <div className="truncate text-[13px] text-muted">{p.nationality ?? ""}{p.status ? ` · ${p.status}` : ""}</div></div>
      </div>),
  };
  const posCol: Col = { key: "pos", label: t("Positions"), value: (p) => GROUP_ORDER.indexOf(p.position_groups[0] ?? ""), render: (p) => <PosChips groups={p.position_groups} raw={p.positions} max={2} /> };
  const f = (k: string) => (p: P) => p.fields[k] ?? null;

  const overview: Col[] = [
    nameCol, posCol,
    { key: "age", label: t("Age"), value: (p) => p.age, render: (p) => <span className="font-mono"><V v={p.age} /></span> },
    ...(has("info.current_ability") ? [{ key: "ca", label: t("Ability"), title: t("Current / potential ability (1–200)"), value: f("info.current_ability"), render: (p: P) => <AbilityBar ca={p.fields["info.current_ability"]} pa={p.fields["info.potential_ability"]} /> }] : []),
    ...(has("info.coach_opinion_potential_stars") ? [{ key: "pot", label: t("Potential"), value: f("info.coach_opinion_potential_stars"), render: (p: P) => <Stars value={p.fields["info.coach_opinion_potential_stars"]} size={13} /> }] : []),
    ...(has("info.morale") ? [{ key: "morale", label: lbl("info.morale"), value: f("info.morale"), render: (p: P) => <span className="whitespace-nowrap text-[13px]"><V v={p.fields["info.morale"]} /></span> }] : []),
    { key: "min", label: t("Minutes"), value: (p) => p.minutes, render: (p) => <span className="font-mono"><V v={p.minutes} /></span> },
    ...(has("stat.average_rating") ? [{ key: "rat", label: t("Rating"), value: f("stat.average_rating"), render: (p: P) => <Rating v={p.fields["stat.average_rating"]} /> }] : []),
    { key: "contract", label: t("Contract"), value: (p) => p.days_to_contract_expiry, render: (p) => <Contract p={p} /> },
    { key: "value", label: t("Value"), value: (p) => (p.market_value as any)?.max ?? null, render: (p) => <Money v={p.market_value} /> },
  ];
  const attrs = ATTR_GROUPS[attrGroup][1].filter((a) => has(`attr.${a}`));
  const attributes: Col[] = [nameCol, posCol, ...attrs.map((a) => ({
    key: a, label: abbr(a), title: lbl(`attr.${a}`), value: f(`attr.${a}`), cls: "text-center", render: (p: P) => <Attr value={p.fields[`attr.${a}`]} />,
  }))];
  const stats: Col[] = [nameCol, posCol, ...STATS.filter(has).map((k) => ({
    key: k, label: lbl(k), value: f(k), cls: "text-right", render: (p: P) => (k === "stat.average_rating" ? <Rating v={p.fields[k]} /> : <span className="font-mono"><V v={p.fields[k]} /></span>),
  })), ...(has("info.appearances_raw") ? [{ key: "apps", label: lbl("info.appearances_raw"), value: f("info.appearances_raw"), render: (p: P) => <span className="font-mono"><V v={p.fields["info.appearances_raw"]} /></span> }] : [])];

  if (ov.loading && !s) return <Loading loading />;
  return (
    <div>
      <h1 className="page-title">{t("Squad")}</h1>
      <p className="page-sub">{s?.players?.length ? t("{n} players in your latest squad import ({date}).", { n: s.summary.count, date: s.as_of }) : ""}</p>
      <ErrorBox error={ov.error} />
      {s && s.players.length === 0 ? (
        <Empty><p className="mb-3">{s.note} {t("Export the squad view from FM27 as CSV and import it.")}</p>
          <button className="btn go" onClick={() => nav("imports")}>{t("Import a file")}</button></Empty>
      ) : (<>
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <div className="seg" role="tablist">
            {TABS.map((k) => <button key={k} role="tab" aria-selected={tab === k} className="seg-item" onClick={() => setTab(k)}>
              {{ overview: t("Overview"), attributes: t("Attributes"), stats: t("Statistics"), contracts: t("Contracts & depth") }[k]}</button>)}
          </div>
          {tab !== "contracts" && (
            <div className="flex flex-wrap gap-1">
              {GROUP_ORDER.filter((g) => players.some((p) => p.position_groups.includes(g))).map((g) => (
                <button key={g} className={`pill ${groups.includes(g) ? "is-on" : ""}`}
                  onClick={() => setGroups(groups.includes(g) ? groups.filter((x) => x !== g) : [...groups, g])}>{groupShort(g)}</button>))}
            </div>)}
        </div>
        {tab === "attributes" && (
          <div className="mb-3 flex flex-wrap gap-1">
            {ATTR_GROUPS.map(([name, list], i) => list.some((a) => has(`attr.${a}`)) && (
              <button key={name} className={`pill ${attrGroup === i ? "is-on" : ""}`} style={{ fontFamily: "var(--font-sans)" }} onClick={() => setAttrGroup(i)}>{t(name)}</button>))}
          </div>)}
        {tab === "overview" && <PlayerTable rows={filtered} cols={overview} initial="pos" onOpen={(id) => nav("player", id)} />}
        {tab === "attributes" && <PlayerTable rows={filtered} cols={attributes} initial="pos" onOpen={(id) => nav("player", id)} dense />}
        {tab === "stats" && (STATS.some(has) ? <PlayerTable rows={filtered} cols={stats} initial="stat.minutes" onOpen={(id) => nav("player", id)} />
          : <Empty>{t("This squad export has no match statistics.")}</Empty>)}
        {tab === "contracts" && <ContractsAndDepth saveId={saveId} />}
      </>)}
    </div>
  );
}

function Rating({ v }: { v: unknown }) {
  if (typeof v !== "number") return <Dash />;
  const tone = v >= 7.2 ? "text-good" : v >= 6.8 ? "text-ink" : "text-warn";
  return <span className={`font-mono ${tone}`}>{v.toFixed(2).replace(".", getLang() === "pt" ? "," : ".")}</span>;
}

function Contract({ p }: { p: P }) {
  if (!p.contract_expiry) return <Dash />;
  const d = p.days_to_contract_expiry;
  const tone = d === null ? "" : d < 0 ? "text-bad" : d <= 183 ? "text-bad" : d <= 365 ? "text-warn" : "text-muted";
  return (
    <span className="whitespace-nowrap">
      <span className="font-mono text-[13px]">{p.contract_expiry.split("-").reverse().join("/")}</span>
      {d !== null && <span className={`ml-1.5 text-[12px] ${tone}`}>{d < 0 ? t("check date") : d < 365 ? t("{m} mo", { m: Math.max(0, Math.round(d / 30.4)) }) : t("{y} y", { y: (d / 365).toFixed(1).replace(".", ",") })}</span>}
    </span>
  );
}

function PlayerTable({ rows, cols, initial, onOpen, dense }: { rows: P[]; cols: Col[]; initial: string; onOpen: (id: string) => void; dense?: boolean }) {
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 }>({ key: initial, dir: initial === "pos" || initial === "name" ? 1 : -1 });
  const col = cols.find((c) => c.key === sort.key) ?? cols[0];
  const sorted = [...rows].sort((a, b) => {
    const va = col.value(a), vb = col.value(b);
    if (va === null || va === undefined) return 1;
    if (vb === null || vb === undefined) return -1;
    const c = typeof va === "string" ? va.localeCompare(vb) : va - vb;
    return c * sort.dir || a.name.localeCompare(b.name);
  });
  return (
    <div className="card !p-0 overflow-hidden">
      <div className="overflow-x-auto">
        <table className={`tbl tbl-players ${dense ? "tbl-dense" : ""}`}>
          <thead><tr>{cols.map((c) => (
            <th key={c.key} className={c.cls} title={c.title}>
              <button className="inline-flex items-center gap-1 hover:text-ink" onClick={() => setSort({ key: c.key, dir: sort.key === c.key ? (-sort.dir as 1 | -1) : c.key === "name" || c.key === "pos" ? 1 : -1 })}>
                {c.label}{sort.key === c.key && (sort.dir === 1 ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}
              </button>
            </th>))}</tr></thead>
          <tbody>{sorted.map((p) => (
            <tr key={p.player_id} className="cursor-pointer" onClick={() => onOpen(p.player_id)}>
              {cols.map((c) => <td key={c.key} className={c.cls}>{c.render(p)}</td>)}
            </tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}

function ContractsAndDepth({ saveId }: { saveId: string }) {
  const depth = useLoad(() => api.get<any>(`/saves/${saveId}/squad/depth`), [saveId]);
  const contracts = useLoad(() => api.get<any>(`/saves/${saveId}/squad/contracts`), [saveId]);
  const wages = useLoad(() => api.get<any>(`/saves/${saveId}/squad/wages`), [saveId]);
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <section className="card">
        <h2 className="card-title mb-1">{t("Contract watch")}</h2>
        {contracts.data && (<>
          <p className="mb-3 text-[13px] text-muted">{t("Contracts ending within {days} in-game days.", { days: contracts.data.window_days })}</p>
          {contracts.data.expiring.length === 0 ? <Empty>{t("None in the window.")}</Empty> : (
            <div className="space-y-1">{contracts.data.expiring.map((c: any) => (
              <a key={c.player_id} href={`#/player/${c.player_id}`} className="flex items-center justify-between rounded-[8px] px-2 py-2 hover:bg-raised">
                <span className="flex items-center gap-2.5"><Avatar name={c.name} size={28} />{c.name}</span>
                <span className="text-right"><span className="font-mono text-[13px]">{c.contract_expiry.split("-").reverse().join("/")}</span>
                  <span className={`ml-2 text-[12px] ${c.days_remaining <= 183 ? "text-bad" : "text-warn"}`}>{t("{days} days", { days: c.days_remaining })}</span></span>
              </a>))}</div>)}
          {contracts.data.contract_expiry_unknown_for.length > 0 && <p className="mt-3 text-[13px] text-warn">{t("Unknown expiry: {list}", { list: contracts.data.contract_expiry_unknown_for.join(", ") })}</p>}
        </>)}
      </section>
      <section className="card">
        <h2 className="card-title mb-1">{t("Positional depth")}</h2>
        {depth.data && (<>
          <p className="mb-3 text-[13px] text-muted">{depth.data.note}</p>
          <div className="space-y-2">{GROUP_ORDER.map((g) => {
            const v = depth.data.groups[g];
            return (
              <div key={g} className="flex items-start gap-3">
                <span className="w-14 shrink-0 pt-0.5"><PosChips groups={[g]} /></span>
                <span className={`w-6 shrink-0 font-mono text-[14px] ${v ? "" : "text-bad"}`}>{v?.count ?? 0}</span>
                <span className="text-[13px] leading-relaxed text-muted">{v ? v.players.map((p: any) => p.name).join(", ") : t("nobody")}</span>
              </div>);
          })}</div>
        </>)}
      </section>
      <section className="card lg:col-span-2">
        <h2 className="card-title mb-1">{t("Wage structure")}</h2>
        {wages.data && !wages.data.available && <p className="text-[14px] text-muted">{wages.data.reason} {t("Add the wage column to the squad view in FM27 to fill this in.")}</p>}
        {wages.data?.available && <p className="text-[14px]">{t("Total {total} {unit} · Top 3 share {top3}% · Top 5 share {top5}%", { total: wages.data.total, unit: wages.data.unit ?? "", top3: wages.data.top_3_share_pct, top5: wages.data.top_5_share_pct })}</p>}
      </section>
    </div>
  );
}
