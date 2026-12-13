import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, Loading, V, useLoad } from "../components/ui";
import { t } from "../i18n";
import { groupLabel } from "./Performance";

export default function Squad({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ov = useLoad(() => api.get<any>(`/saves/${saveId}/squad`), [saveId]);
  const depth = useLoad(() => api.get<any>(`/saves/${saveId}/squad/depth`), [saveId]);
  const contracts = useLoad(() => api.get<any>(`/saves/${saveId}/squad/contracts`), [saveId]);
  const wages = useLoad(() => api.get<any>(`/saves/${saveId}/squad/wages`), [saveId]);
  const s = ov.data;
  return (
    <div>
      <h1 className="page-title">{t("Squad")}</h1>
      <Loading loading={ov.loading} /><ErrorBox error={ov.error} />
      {s && s.players.length === 0 && <div className="mb-5"><Empty>{s.note}</Empty></div>}
      {s && s.players.length > 0 && (
        <Card title={t("Current squad — {count} players (as of {date})", { count: s.summary.count, date: s.as_of })}>
          <table className="tbl">
            <thead><tr><th>{t("Player")}</th><th>{t("Positions")}</th><th>{t("Age")}</th><th>{t("Minutes")}</th><th>{t("Sample")}</th><th>{t("Wage")}</th><th>{t("Contract")}</th><th>{t("Value")}</th></tr></thead>
            <tbody>{s.players.map((p: any) => (
              <tr key={p.player_id}>
                <td><a className="text-accent hover:underline" href={`#/player/${p.player_id}`}>{p.name}</a></td>
                <td><V v={p.positions} /> <span className="text-[13px] text-muted">{p.position_groups.join(" ")}</span></td>
                <td><V v={p.age} /></td><td><V v={p.minutes} /></td><td><Badge level={p.sample.band} /></td>
                <td><V v={p.wage} /></td>
                <td><V v={p.contract_expiry} />{p.days_to_contract_expiry !== null && (p.days_to_contract_expiry < 0
                  ? <span className="text-[13px] text-bad"> {t("(before export date — check data)")}</span>
                  : <span className="text-[13px] text-muted"> {t("({days}d)", { days: p.days_to_contract_expiry })}</span>)}</td>
                <td><V v={p.market_value} /></td>
              </tr>))}
            </tbody>
          </table>
          <p className="mt-2 text-[13px] text-muted">{t("Sample bands use minutes thresholds {thresholds} (configurable defaults, not validated constants).", { thresholds: JSON.stringify(s.players[0].sample.thresholds) })}</p>
        </Card>
      )}
      <div className="grid gap-4 md:grid-cols-2">
        <Card title={t("Positional depth")}>
          {depth.data && (<>
            <p className="mb-2 text-[13px] text-muted">{depth.data.note}</p>
            {depth.data.shortages.map((x: any) => <div key={x.group} className="text-sm text-bad">{t("{group}: {have} of {required} required", { group: groupLabel(x.group), have: x.have, required: x.required })}</div>)}
            <table className="tbl"><tbody>{Object.entries(depth.data.groups).map(([g, v]: any) => (
              <tr key={g}><td className="font-medium">{groupLabel(g)}</td><td>{v.count}</td><td className="text-[13px]">{v.players.map((p: any) => p.name).join(", ")}</td></tr>))}
            </tbody></table></>)}
        </Card>
        <Card title={t("Contract watch")}>
          {contracts.data && (<>
            <p className="mb-2 text-[13px] text-muted">{t("Contracts ending within {days} in-game days.", { days: contracts.data.window_days })}</p>
            {contracts.data.expiring.length === 0 ? <Empty>{t("None in the window.")}</Empty> : (
              <table className="tbl"><tbody>{contracts.data.expiring.map((c: any) => (
                <tr key={c.player_id}><td>{c.name}</td><td>{c.contract_expiry}</td><td>{t("{days} days", { days: c.days_remaining })}</td></tr>))}
              </tbody></table>)}
            {contracts.data.expiry_before_export_date?.length > 0 && <p className="mt-2 text-[13px] text-bad">{t("Data check — contract date before the export date: {list}. Verify the import's in-game date and the contract column mapping.", { list: contracts.data.expiry_before_export_date.map((x: any) => `${x.name} (${x.contract_expiry})`).join(", ") })}</p>}
            {contracts.data.contract_expiry_unknown_for.length > 0 && <p className="mt-2 text-[13px] text-warn">{t("Unknown expiry: {list}", { list: contracts.data.contract_expiry_unknown_for.join(", ") })}</p>}
          </>)}
        </Card>
      </div>
      <Card title={t("Wage structure")}>
        {wages.data && !wages.data.available && <Empty>{wages.data.reason}</Empty>}
        {wages.data?.available && (
          <div>
            <div className="mb-2 text-sm">{t("Total {total} {unit} · Top 3 share {top3}% · Top 5 share {top5}%", { total: wages.data.total, unit: wages.data.unit ?? "", top3: wages.data.top_3_share_pct, top5: wages.data.top_5_share_pct })}</div>
            <div className="h-64"><ResponsiveContainer>
              <BarChart data={wages.data.by_player}><XAxis dataKey="name" hide /><YAxis stroke="#8891a1" tick={{ fill: "#8891a1", fontSize: 13 }} tickLine={false} axisLine={false} /><Tooltip cursor={{ fill: "rgba(233,237,243,.04)" }} contentStyle={{ background: "#1a2030", border: "1px solid rgba(233,237,243,.12)", borderRadius: 8, color: "#e9edf3" }} labelStyle={{ color: "#e9edf3" }} itemStyle={{ color: "#5ab9fc" }} /><Bar dataKey="wage" name={t("Wage")} fill="#5ab9fc" radius={[4, 4, 0, 0]} /></BarChart>
            </ResponsiveContainer></div>
            {wages.data.players_missing_wage.length > 0 && <p className="text-[13px] text-warn">{t("No wage value for: {list}", { list: wages.data.players_missing_wage.join(", ") })}</p>}
            <ul className="mt-2 text-[13px] text-muted">{wages.data.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>
          </div>
        )}
      </Card>
      <button className="btn-ghost" onClick={() => nav("performance")}>{t("Performance by position group")}</button>
    </div>
  );
}
