import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, Loading, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

export default function Dashboard({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ctx = useLoad(() => api.get(`/saves/${saveId}/memory/context`), [saveId]);
  const c = ctx.data;
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Dashboard")}</h1>
      <Loading loading={ctx.loading} /><ErrorBox error={ctx.error} />
      {c && (
        <div className="grid gap-4 md:grid-cols-3">
          <Card title={t("Current save")}>
            <dl className="text-sm">
              <dt className="text-slate-500">{t("Latest in-game date")}</dt><dd className="mb-2">{c.latest_game_date ?? t("no imports yet")}</dd>
              <dt className="text-slate-500">{t("Current squad")}</dt><dd className="mb-2">{t("{count} players", { count: c.current_squad_size })}</dd>
              <dt className="text-slate-500">{t("Competition")}</dt><dd>{c.own_competition ?? "—"}</dd>
            </dl>
          </Card>
          <Card title={t("Imports")} actions={<button className="btn-ghost" onClick={() => nav("imports")}>{t("Open")}</button>}>
            <div className="text-sm">{t("{imported} of {total} files imported", { imported: c.imports.imported, total: c.imports.total })}</div>
            <ul className="mt-2 text-xs text-slate-600">
              {c.imports.latest.map((b: any) => <li key={b.id}>{b.filename} · {tv(b.scope)} · {tv(b.status)}</li>)}
            </ul>
          </Card>
          <Card title={t("Plan & identity")} actions={<button className="btn-ghost" onClick={() => nav("club")}>{t("Edit")}</button>}>
            <div className="text-sm">{t("Sporting identity")}: {c.sporting_identity.version ? `v${c.sporting_identity.version}` : t("not recorded")}</div>
            <div className="text-sm">{t("Strategic plan")}: {c.strategic_plan.version ? `v${c.strategic_plan.version}` : t("not recorded")}</div>
          </Card>
          <div className="md:col-span-3">
            <Card title={t("Open priorities")} actions={<button className="btn-ghost" onClick={() => nav("priorities")}>{t("Board")}</button>}>
              {c.open_priorities.length === 0 ? <Empty>{t("No open priorities. Run monitoring from the Priorities page.")}</Empty> : (
                <ul className="space-y-1 text-sm">
                  {c.open_priorities.map((p: any) => (
                    <li key={p.id}><Badge level={p.severity === "high" ? "low" : p.severity === "medium" ? "moderate" : "high"}>{tv(p.severity)}</Badge> {p.title}</li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
