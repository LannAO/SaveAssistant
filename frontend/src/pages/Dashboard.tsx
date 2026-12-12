import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, Loading, useLoad } from "../components/ui";

export default function Dashboard({ saveId, nav }: { saveId: string; nav: Nav }) {
  const ctx = useLoad(() => api.get(`/saves/${saveId}/memory/context`), [saveId]);
  const c = ctx.data;
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Dashboard</h1>
      <Loading loading={ctx.loading} /><ErrorBox error={ctx.error} />
      {c && (
        <div className="grid gap-4 md:grid-cols-3">
          <Card title="Save">
            <dl className="text-sm">
              <dt className="text-slate-500">Latest in-game date</dt><dd className="mb-2">{c.latest_game_date ?? "no imports yet"}</dd>
              <dt className="text-slate-500">Current squad</dt><dd className="mb-2">{c.current_squad_size} players</dd>
              <dt className="text-slate-500">Competition</dt><dd>{c.own_competition ?? "—"}</dd>
            </dl>
          </Card>
          <Card title="Imports" actions={<button className="btn-ghost" onClick={() => nav("imports")}>Open</button>}>
            <div className="text-sm">{c.imports.imported} of {c.imports.total} files imported</div>
            <ul className="mt-2 text-xs text-slate-600">
              {c.imports.latest.map((b: any) => <li key={b.id}>{b.filename} · {b.scope} · {b.status}</li>)}
            </ul>
          </Card>
          <Card title="Plan & identity" actions={<button className="btn-ghost" onClick={() => nav("club")}>Edit</button>}>
            <div className="text-sm">Sporting identity: {c.sporting_identity.version ? `v${c.sporting_identity.version}` : "not recorded"}</div>
            <div className="text-sm">Strategic plan: {c.strategic_plan.version ? `v${c.strategic_plan.version}` : "not recorded"}</div>
          </Card>
          <div className="md:col-span-3">
            <Card title="Open priorities" actions={<button className="btn-ghost" onClick={() => nav("priorities")}>Board</button>}>
              {c.open_priorities.length === 0 ? <Empty>No open priorities. Run monitoring from the Priorities page.</Empty> : (
                <ul className="space-y-1 text-sm">
                  {c.open_priorities.map((p: any) => (
                    <li key={p.id}><Badge level={p.severity === "high" ? "low" : p.severity === "medium" ? "moderate" : "high"}>{p.severity}</Badge> {p.title}</li>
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
