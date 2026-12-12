import { useState } from "react";
import type { Nav } from "../App";
import { api, qs } from "../api";
import { MetricTable } from "../components/MetricTable";
import { Caveats, Card, Empty, ErrorBox, Loading, V, useLoad } from "../components/ui";
import { t, tv } from "../i18n";
import { GROUPS, groupLabel } from "./Performance";

const infoLabel = (k: string) => {
  const key = `field.${k}`;
  return tv(key) === key ? k.replace(/^info\./, "") : tv(key);
};

export default function Recruitment({ saveId }: { saveId: string; nav: Nav }) {
  const [f, setF] = useState({ group: "ST", max_age: "", max_wage: "", max_value: "", competition: "", sort_by: "" });
  const [q, setQ] = useState(f);
  const r = useLoad(() => api.get<any>(`/saves/${saveId}/recruitment${qs(q)}`), [saveId, JSON.stringify(q)]);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Recruitment")}</h1>
      <Card title={t("Need and constraints")}>
        <div className="flex flex-wrap gap-2 text-sm">
          <select className="input" value={f.group} onChange={set("group")}>{GROUPS.map((g) => <option key={g} value={g}>{groupLabel(g)}</option>)}</select>
          <input className="input w-24" placeholder={t("max age")} value={f.max_age} onChange={set("max_age")} />
          <input className="input w-28" placeholder={t("max wage")} value={f.max_wage} onChange={set("max_wage")} />
          <input className="input w-28" placeholder={t("max value")} value={f.max_value} onChange={set("max_value")} />
          <input className="input" placeholder={t("competition")} value={f.competition} onChange={set("competition")} />
          <select className="input" value={f.sort_by} onChange={set("sort_by")}>
            <option value="">{t("sort by name")}</option>{(r.data?.candidates?.length ? Object.keys(r.data.squad_baseline) : []).map((m: string) => <option key={m} value={m}>{m}</option>)}
          </select>
          <button className="btn" onClick={() => setQ(f)} data-testid="recruit-search">{t("Search")}</button>
        </div>
        <p className="mt-2 text-xs text-slate-500">{t("No composite ranking: candidates are compared metric by metric with your current squad players in the same group.")}</p>
      </Card>
      <Loading loading={r.loading} /><ErrorBox error={r.error} />
      {r.data && (
        <Card title={t("{count} candidate(s)", { count: r.data.candidates_total })}>
          <Caveats items={r.data.caveats} />
          <div className="mb-2 text-xs text-slate-600">{t("Squad baseline")}: {Object.entries(r.data.squad_baseline).map(([m, b]: any) => t("{metric}: median {median}, best {best} ({players})", { metric: m, median: b.median ?? "—", best: b.best ?? "—", players: b.squad_players })).join(" · ")}</div>
          {r.data.candidates.length === 0 ? <Empty>{t("No scouted players match. Import scouting exports first.")}</Empty> :
            <MetricTable rows={r.data.candidates} metrics={Object.keys(r.data.squad_baseline)} extra={(c) => (
              <div className="text-xs">
                {t("age")} <V v={c.age} /> · {t("wage")} <V v={c.wage} /> · {t("value")} <V v={c.market_value} />
                {c.status && <> · {t("status")} <V v={c.status} /></>}
                {c.filter_notes?.length > 0 && <span className="text-amber-700"> · {c.filter_notes.join(", ")}</span>}
                {c.info && Object.keys(c.info).length > 0 && (
                  <div className="text-slate-500">
                    {Object.entries(c.info).filter(([, x]) => x !== null).map(([k, x]) => (
                      <span key={k} className="mr-2">{infoLabel(k)}: <V v={x} /></span>))}
                  </div>
                )}
              </div>)} />}
          {r.data.excluded.length > 0 && <details className="mt-2 text-xs"><summary>{t("Excluded ({count})", { count: r.data.excluded.length })}</summary>
            {r.data.excluded.map((e: any) => <div key={e.name}>{e.name}: {e.reasons.join(", ")}</div>)}</details>}
        </Card>
      )}
    </div>
  );
}
