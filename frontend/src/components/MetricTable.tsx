import { t, tv } from "../i18n";
import { Badge, V } from "./ui";

export function MetricTable({ rows, metrics, extra }: { rows: any[]; metrics: string[]; extra?: (r: any) => React.ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="tbl">
        <thead><tr><th>{t("Player")}</th><th>{t("Competition")}</th><th>{t("Minutes")}</th><th>{t("Sample")}</th>
          {metrics.map((m) => <th key={m}>{m.replace("stat.", "")}</th>)}{extra && <th />}</tr></thead>
        <tbody>{rows.map((r) => (
          <tr key={r.player_id}>
            <td><a className="text-blue-700 hover:underline" href={`#/player/${r.player_id}`}>{r.name}</a><div className="text-xs text-slate-500">{tv(r.scope)}</div></td>
            <td><V v={r.competition} /></td><td><V v={r.minutes} /></td><td><Badge level={r.sample.band} /></td>
            {metrics.map((m) => {
              const x = r.metrics[m];
              return (
                <td key={m} title={x.reason ?? x.percentile_reason ?? ""}>
                  <V v={x.value} />
                  <div className="text-xs text-slate-500">{x.basis === "per90" ? t("p90") : t("raw")}{x.percentile !== null && x.percentile !== undefined ? ` · P${x.percentile}` : ""}</div>
                </td>);
            })}
            {extra && <td>{extra(r)}</td>}
          </tr>))}
        </tbody>
      </table>
    </div>
  );
}
