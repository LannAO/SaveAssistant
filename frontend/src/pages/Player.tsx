import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, ErrorBox, Loading, V, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

export default function PlayerPage({ saveId, playerId }: { saveId: string; nav: Nav; playerId: string }) {
  const p = useLoad(() => api.get<any>(`/saves/${saveId}/players/${playerId}`), [playerId]);
  const ctx = useLoad(() => api.get<any>(`/saves/${saveId}/players/${playerId}/competition-context`), [playerId]);
  const dec = useLoad(() => api.get<any[]>(`/saves/${saveId}/decisions?player_id=${playerId}`), [playerId]);
  const d = p.data;
  if (!d) return <><Loading loading={p.loading} /><ErrorBox error={p.error} /></>;
  const entries = Object.entries(d.latest?.data ?? {});
  return (
    <div>
      <h1 className="text-2xl font-bold">{d.name}</h1>
      <p className="mb-4 text-sm text-slate-500">{d.in_current_squad ? t("In current squad") : t("Not in current squad")} · {t("latest data {date} ({scope})", { date: d.latest?.as_of, scope: tv(d.latest?.scope) })}</p>
      <div className="grid gap-4 md:grid-cols-2">
        <Card title={t("Latest observed data")}>
          <table className="tbl"><tbody>{entries.map(([k, v]) => <tr key={k}><td className="text-slate-500">{tv(`field.${k}`) === `field.${k}` ? k : tv(`field.${k}`)}</td><td><V v={v} /></td></tr>)}</tbody></table>
        </Card>
        <div>
          <Card title={t("Output per 90")}>
            <div className="mb-2 text-sm">{t("Minutes")} <V v={d.performance.minutes} /> <Badge level={d.performance.sample.band} /></div>
            <table className="tbl"><tbody>{Object.entries(d.performance.per90).map(([k, v]: any) => (
              <tr key={k}><td>{k}</td><td><V v={v.raw} /> {t("raw")}</td><td title={v.reason ?? ""}><V v={v.value} /> {t("p90")}</td></tr>))}</tbody></table>
          </Card>
          <Card title={t("Competitive context")}>
            {ctx.data && (<div className="text-sm">
              <div>{t("Competition")}: <V v={ctx.data.competition} /> · {t("your competition")}: <V v={ctx.data.own_competition} /></div>
              <div className="my-1">{t("Transferability")}: {ctx.data.transferability.assessed ? ctx.data.transferability.note : ctx.data.transferability.reason}</div>
              <table className="tbl"><thead><tr><th>{t("Metric")}</th><th>{t("p90")}</th><th>{t("Pct in competition")}</th><th>{t("Pct all imported")}</th></tr></thead><tbody>
                {Object.entries(ctx.data.metrics ?? {}).map(([k, v]: any) => (
                  <tr key={k}><td>{k}</td><td><V v={v.per90} /></td>
                    <td title={v.percentile_within_competition.reason ?? ""}><V v={v.percentile_within_competition.value} /></td>
                    <td title={v.percentile_all_imported.reason ?? ""}><V v={v.percentile_all_imported.value} /></td></tr>))}
              </tbody></table>
              <p className="mt-1 text-xs text-slate-500">{ctx.data.caveat}</p>
            </div>)}
          </Card>
          <Card title={t("Observed development")}>
            {d.development.note ? <div className="text-sm text-slate-500">{d.development.note}</div> : (
              <div className="text-sm">
                <div className="mb-1 text-xs text-slate-500">{d.development.from} → {d.development.to}</div>
                {Object.entries(d.development.changed).map(([k, v]: any) => <div key={k}>{k}: {v.from} → {v.to} ({v.change > 0 ? "+" : ""}{v.change})</div>)}
                {Object.keys(d.development.changed).length === 0 && <div>{t("No attribute changes observed.")}</div>}
              </div>)}
          </Card>
        </div>
      </div>
      <Card title={t("Snapshot history")}>
        <table className="tbl"><thead><tr><th>{t("In-game date")}</th><th>{t("Scope")}</th><th>{t("Club")}</th><th>{t("Competition")}</th><th>{t("Minutes")}</th></tr></thead>
          <tbody>{d.history.map((h: any) => <tr key={h.snapshot_id}><td>{h.as_of}</td><td>{tv(h.scope)}</td><td><V v={h.club} /></td><td><V v={h.competition} /></td><td><V v={h.minutes} /></td></tr>)}</tbody></table>
      </Card>
      <Card title={t("Decisions involving this player")}>
        {dec.data?.length ? dec.data.map((x) => <div key={x.id} className="text-sm">{x.decided_on ?? x.period_label ?? ""} · {x.title} ({tv(x.origin)})</div>) : <div className="text-sm text-slate-500">{t("None recorded.")}</div>}
      </Card>
    </div>
  );
}
