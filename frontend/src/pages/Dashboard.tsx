import { Check, ChevronRight } from "lucide-react";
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
  const sc = useLoad(() => api.get<any>(`/saves/${saveId}/scouting`), [saveId]);
  const c = ctx.data;
  const marked = (sc.data?.players ?? []).filter((p: any) => p.mark);
  const steps = c ? [
    { done: c.current_squad_size > 0, title: t("Import your squad"), text: t("In FM27, open your squad view, export it as CSV and drop it on the Imports page."), go: "imports" },
    { done: (sc.data?.total ?? 0) > 0, title: t("Import a scouting list"), text: t("Export a recruitment search or shortlist view as CSV and import it too."), go: "imports" },
    { done: marked.length > 0, title: t("Mark your targets"), text: t("In Scouting, compare scouted players with your squad and mark targets or players to watch."), go: "scout" },
    { done: !!c.sporting_identity.version, title: t("Describe your club's identity"), text: t("Write down the style and the plan; the Sporting Director uses it in every answer."), go: "club" },
  ] : [];
  return (
    <div>
      <h1 className="page-title">{t("Dashboard")}</h1>
      <p className="page-sub">{t("Where the save stands today, from your imported data.")}</p>
      <Loading loading={ctx.loading} /><ErrorBox error={ctx.error} />
      {c && (
        <>
          {steps.some((x) => !x.done) && (
            <section className="card mb-5" data-testid="getting-started">
              <h2 className="card-title mb-1">{t("Getting started")}</h2>
              <p className="mb-3 text-[14px] text-muted">{t("{done} of {total} done. Each step uses only your own exported data.", { done: steps.filter((x) => x.done).length, total: steps.length })}</p>
              <ol className="grid gap-2 md:grid-cols-2">
                {steps.map((x, i) => (
                  <li key={i}>
                    <button className={`flex w-full items-start gap-3 rounded-[10px] border border-line p-3 text-left transition-colors hover:border-line-strong ${x.done ? "opacity-60" : ""}`} onClick={() => nav(x.go)}>
                      <span className={`mt-0.5 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[13px] font-semibold ${x.done ? "bg-good/15 text-good" : "bg-accent/15 text-accent"}`}>
                        {x.done ? <Check size={14} /> : i + 1}</span>
                      <span className="min-w-0 flex-1"><span className="block text-[15px] font-medium">{x.title}</span>
                        <span className="block text-[13px] text-muted">{x.text}</span></span>
                      {!x.done && <ChevronRight size={16} className="mt-1 shrink-0 text-muted" />}
                    </button>
                  </li>))}
              </ol>
            </section>)}
          <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label={t("Latest in-game date")} value={c.latest_game_date ?? "—"} sub={c.latest_game_date ? null : t("no imports yet")} />
            <Stat label={t("Current squad")} value={c.current_squad_size} sub={c.own_competition ?? t("Competition") + ": —"} />
            <Stat label={t("Scouted players")} value={sc.data?.total ?? "—"} sub={t("{n} marked as target", { n: marked.filter((p: any) => p.mark.status === "target").length })} />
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
