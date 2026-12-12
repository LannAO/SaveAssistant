import { useState } from "react";
import type { Nav } from "../App";
import { api, qs } from "../api";
import { MetricTable } from "../components/MetricTable";
import { Caveats, Card, ErrorBox, Loading, useLoad } from "../components/ui";

export const GROUPS = ["GK", "CB", "FB", "WB", "DM", "CM", "WM", "AM", "W", "ST"];

export default function Performance({ saveId }: { saveId: string; nav: Nav }) {
  const [group, setGroup] = useState("ST");
  const [scope, setScope] = useState("all");
  const t = useLoad(() => api.get<any>(`/saves/${saveId}/performance${qs({ group, pool_scope: scope })}`), [saveId, group, scope]);
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Performance analytics</h1>
      <div className="mb-4 flex gap-2 text-sm">
        <select className="input" value={group} onChange={(e) => setGroup(e.target.value)}>{GROUPS.map((g) => <option key={g}>{g}</option>)}</select>
        <select className="input" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="all">All imported players</option><option value="own_squad">Current squad</option><option value="scouting">Scouted only</option>
        </select>
      </div>
      <Loading loading={t.loading} /><ErrorBox error={t.error} />
      {t.data && (
        <Card title={`${group}: ${t.data.pool_size} players (${t.data.percentile_pool_size} with enough minutes for percentiles)`}>
          <Caveats items={t.data.caveats} />
          <MetricTable rows={t.data.rows} metrics={t.data.metrics} />
          <p className="mt-2 text-xs text-slate-500">Count statistics are per 90 minutes; rates are shown as exported. Percentiles are mid-rank within this pool and only for players outside the low-minutes band. Method versions: {Object.values(t.data.methodology).join(", ")}.</p>
        </Card>
      )}
    </div>
  );
}
