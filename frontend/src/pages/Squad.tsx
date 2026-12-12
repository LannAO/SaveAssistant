import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, Loading, V, useLoad } from "../components/ui";

export default function Squad({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ov = useLoad(() => api.get<any>(`/saves/${saveId}/squad`), [saveId]);
  const depth = useLoad(() => api.get<any>(`/saves/${saveId}/squad/depth`), [saveId]);
  const contracts = useLoad(() => api.get<any>(`/saves/${saveId}/squad/contracts`), [saveId]);
  const wages = useLoad(() => api.get<any>(`/saves/${saveId}/squad/wages`), [saveId]);
  const s = ov.data;
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Squad</h1>
      <Loading loading={ov.loading} /><ErrorBox error={ov.error} />
      {s && s.players.length === 0 && <Empty>{s.note}</Empty>}
      {s && s.players.length > 0 && (
        <Card title={`Current squad — ${s.summary.count} players (as of ${s.as_of})`}>
          <table className="tbl">
            <thead><tr><th>Player</th><th>Positions</th><th>Age</th><th>Minutes</th><th>Sample</th><th>Wage</th><th>Contract</th><th>Value</th></tr></thead>
            <tbody>{s.players.map((p: any) => (
              <tr key={p.player_id}>
                <td><a className="text-blue-700 hover:underline" href={`#/player/${p.player_id}`}>{p.name}</a></td>
                <td><V v={p.positions} /> <span className="text-xs text-slate-500">{p.position_groups.join(" ")}</span></td>
                <td><V v={p.age} /></td><td><V v={p.minutes} /></td><td><Badge level={p.sample.band} /></td>
                <td><V v={p.wage} /></td>
                <td><V v={p.contract_expiry} />{p.days_to_contract_expiry !== null && (p.days_to_contract_expiry < 0
                  ? <span className="text-xs text-red-700"> (before export date — check data)</span>
                  : <span className="text-xs text-slate-500"> ({p.days_to_contract_expiry}d)</span>)}</td>
                <td><V v={p.market_value} /></td>
              </tr>))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-slate-500">Sample bands use minutes thresholds {JSON.stringify(s.players[0].sample.thresholds)} (configurable defaults, not validated constants).</p>
        </Card>
      )}
      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Positional depth">
          {depth.data && (<>
            <p className="mb-2 text-xs text-slate-500">{depth.data.note}</p>
            {depth.data.shortages.map((x: any) => <div key={x.group} className="text-sm text-red-700">{x.group}: {x.have} of {x.required} required</div>)}
            <table className="tbl"><tbody>{Object.entries(depth.data.groups).map(([g, v]: any) => (
              <tr key={g}><td className="font-medium">{g}</td><td>{v.count}</td><td className="text-xs">{v.players.map((p: any) => p.name).join(", ")}</td></tr>))}
            </tbody></table></>)}
        </Card>
        <Card title="Contract watch">
          {contracts.data && (<>
            <p className="mb-2 text-xs text-slate-500">Contracts ending within {contracts.data.window_days} in-game days.</p>
            {contracts.data.expiring.length === 0 ? <Empty>None in the window.</Empty> : (
              <table className="tbl"><tbody>{contracts.data.expiring.map((c: any) => (
                <tr key={c.player_id}><td>{c.name}</td><td>{c.contract_expiry}</td><td>{c.days_remaining} days</td></tr>))}
              </tbody></table>)}
            {contracts.data.expiry_before_export_date?.length > 0 && <p className="mt-2 text-xs text-red-700">Data check — contract date before the export date: {contracts.data.expiry_before_export_date.map((x: any) => `${x.name} (${x.contract_expiry})`).join(", ")}. Verify the import's in-game date and the contract column mapping.</p>}
            {contracts.data.contract_expiry_unknown_for.length > 0 && <p className="mt-2 text-xs text-amber-700">Unknown expiry: {contracts.data.contract_expiry_unknown_for.join(", ")}</p>}
          </>)}
        </Card>
      </div>
      <Card title="Wage structure">
        {wages.data && !wages.data.available && <Empty>{wages.data.reason}</Empty>}
        {wages.data?.available && (
          <div>
            <div className="mb-2 text-sm">Total {wages.data.total} {wages.data.unit ?? ""} · Top 3 share {wages.data.top_3_share_pct}% · Top 5 share {wages.data.top_5_share_pct}%</div>
            <div className="h-64"><ResponsiveContainer>
              <BarChart data={wages.data.by_player}><XAxis dataKey="name" hide /><YAxis /><Tooltip /><Bar dataKey="wage" fill="#334155" /></BarChart>
            </ResponsiveContainer></div>
            {wages.data.players_missing_wage.length > 0 && <p className="text-xs text-amber-700">No wage value for: {wages.data.players_missing_wage.join(", ")}</p>}
            <ul className="mt-2 text-xs text-slate-500">{wages.data.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>
          </div>
        )}
      </Card>
      <button className="btn-ghost" onClick={() => nav("performance")}>Performance by position group →</button>
    </div>
  );
}
