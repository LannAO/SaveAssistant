import { useState } from "react";
import type { Nav } from "../App";
import { api, qs } from "../api";
import { MetricTable } from "../components/MetricTable";
import { Caveats, Card, ErrorBox, Loading, useLoad } from "../components/ui";
import { getLang, t, tv } from "../i18n";

export const GROUPS = ["GK", "CB", "FB", "WB", "DM", "CM", "WM", "AM", "W", "ST"];

/** Label of a position group: translated name plus the internal code. */
export const groupLabel = (g: string) => (getLang() === "pt" ? `${tv(`group.${g}`)} (${g})` : g);

export default function Performance({ saveId }: { saveId: string; nav: Nav }) {
  const [group, setGroup] = useState("ST");
  const [scope, setScope] = useState("all");
  const r = useLoad(() => api.get<any>(`/saves/${saveId}/performance${qs({ group, pool_scope: scope })}`), [saveId, group, scope]);
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Performance analytics")}</h1>
      <div className="mb-4 flex gap-2 text-sm">
        <select className="input" value={group} onChange={(e) => setGroup(e.target.value)}>{GROUPS.map((g) => <option key={g} value={g}>{groupLabel(g)}</option>)}</select>
        <select className="input" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="all">{t("All imported players")}</option><option value="own_squad">{t("Current squad")}</option><option value="scouting">{t("Scouted only")}</option>
        </select>
      </div>
      <Loading loading={r.loading} /><ErrorBox error={r.error} />
      {r.data && (
        <Card title={t("{group}: {pool} players ({with_minutes} with enough minutes for percentiles)", { group: groupLabel(group), pool: r.data.pool_size, with_minutes: r.data.percentile_pool_size })}>
          <Caveats items={r.data.caveats} />
          <MetricTable rows={r.data.rows} metrics={r.data.metrics} />
          <p className="mt-2 text-xs text-slate-500">{t("Count statistics are per 90 minutes; rates are shown as exported. Percentiles are mid-rank within this pool and only for players outside the low-minutes band. Method versions: {versions}.", { versions: Object.values(r.data.methodology).join(", ") })}</p>
        </Card>
      )}
    </div>
  );
}
