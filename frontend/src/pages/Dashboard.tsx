import type { ReactNode } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, Loading, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

function Stat({ label, value, sub }: { label: string; value: ReactNode; sub?: ReactNode }) {
  return (
    <div className="card">
      <div className="label">{label}</div>
      <div className="stat mt-2">{value}</div>
      {sub && <div className="mt-1 text-sm text-muted">{sub}</div>}
    </div>
  );
}

const SEV_LEVEL: Record<string, string> = { high: "low", medium: "moderate", low: "high" };

export default function Dashboard({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ctx = useLoad(() => api.get<any>(`/saves/${saveId}/memory/context`), [saveId]);
  const c = ctx.data;
  return (
    <div>
      <h1 className="page-title">{t("Dashboard")}</h1>
      <p className="page-sub">{t("Where the save stands today, from your imported data.")}</p>
      <Loading loading={ctx.loading} /><ErrorBox error={ctx.error} />
      {c && (
        <>
          <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label={t("Latest in-game date")} value={c.latest_game_date ?? "—"} sub={c.latest_game_date ? null : t("no imports yet")} />
            <Stat label={t("Current squad")} value={c.current_squad_size} sub={c.own_competition ?? t("Competition") + ": —"} />
            <Stat label={t("Imports")} value={`${c.imports.imported}/${c.imports.total}`} sub={t("files imported")} />
            <Stat label={t("Priorities open")} value={c.open_priorities.length} sub={t("from monitoring and your own notes")} />
          </div>
          <div className="grid gap-5 lg:grid-cols-[1fr_380px]">
            <Card title={t("Priorities open")} actions={<button className="btn-ghost" onClick={() => nav("priorities")}>{t("Board")}</button>}>
              {c.open_priorities.length === 0 ? <Empty>{t("No open priorities. Run monitoring from the Priorities page.")}</Empty> : (
                <ul className="divide-y divide-line">
                  {c.open_priorities.map((p: any) => (
                    <li key={p.id} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                      <Badge level={SEV_LEVEL[p.severity] ?? "unknown"}>{tv(p.severity)}</Badge>
                      <span className="text-[15px]">{p.title}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
            <div>
              <Card title={t("Plan & identity")} actions={<button className="btn-ghost" onClick={() => nav("club")}>{t("Edit")}</button>}>
                <dl className="grid grid-cols-[1fr_auto] gap-y-2 text-[15px]">
                  <dt className="text-muted">{t("Sporting identity")}</dt>
                  <dd className="figure">{c.sporting_identity.version ? `v${c.sporting_identity.version}` : t("not recorded")}</dd>
                  <dt className="text-muted">{t("Strategic plan")}</dt>
                  <dd className="figure">{c.strategic_plan.version ? `v${c.strategic_plan.version}` : t("not recorded")}</dd>
                </dl>
              </Card>
              <Card title={t("Imports")} actions={<button className="btn-ghost" onClick={() => nav("imports")}>{t("Open")}</button>}>
                {c.imports.latest.length === 0 ? <Empty>{t("No files uploaded yet.")}</Empty> : (
                  <ul className="divide-y divide-line text-sm">
                    {c.imports.latest.map((b: any) => (
                      <li key={b.id} className="flex items-center justify-between gap-3 py-2 first:pt-0 last:pb-0">
                        <span className="min-w-0 truncate">{b.filename}</span>
                        <span className="shrink-0 text-muted">{tv(b.scope)} · {tv(b.status)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
