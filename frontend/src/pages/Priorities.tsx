import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Badge, Card, Empty, ErrorBox, errorText, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

const SEV: Record<string, string> = { high: "low", medium: "moderate", low: "high" };

export default function Priorities({ saveId }: { saveId: string; nav: Nav }) {
  const [closed, setClosed] = useState(false);
  const p = useLoad(() => api.get<any[]>(`/saves/${saveId}/priorities?include_closed=${closed}`), [saveId, closed]);
  const recs = useLoad(() => api.get<any[]>(`/saves/${saveId}/recommendations`), [saveId]);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [title, setTitle] = useState(""); const [sev, setSev] = useState("medium"); const [cat, setCat] = useState("other");
  const run = async () => { try { const r = await api.post<any>(`/saves/${saveId}/monitor/run`); setMsg(t("Monitoring: {created} new, {refreshed} refreshed with new evidence, {unchanged} unchanged.", r)); p.reload(); } catch (e) { setErr(errorText(e)); } };
  const patch = async (id: string, body: object) => { try { await api.patch(`/saves/${saveId}/priorities/${id}`, body); p.reload(); } catch (e) { setErr(errorText(e)); } };
  const add = async () => { try { await api.post(`/saves/${saveId}/priorities`, { title, category: cat, severity: sev, evidence: { source: "user" } }); setTitle(""); p.reload(); } catch (e) { setErr(errorText(e)); } };
  const recStatus = async (id: string, status: string) => { try { await api.post(`/saves/${saveId}/recommendations/${id}/status`, { status }); recs.reload(); } catch (e) { setErr(errorText(e)); } };
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Priorities & action board")}</h1>
      <div className="mb-3 flex items-center gap-2">
        <button className="btn" onClick={run}>{t("Run monitoring")}</button>
        <label className="text-sm"><input type="checkbox" checked={closed} onChange={(e) => setClosed(e.target.checked)} /> {t("show closed")}</label>
        {msg && <span className="text-sm text-slate-600">{msg}</span>}
      </div>
      <ErrorBox error={err} />
      <Card title={t("Board")}>
        {p.data?.length === 0 && <Empty>{t("No priorities.")}</Empty>}
        {p.data?.map((x) => (
          <div key={x.id} className="mb-2 rounded-md border border-slate-200 p-2">
            <div className="flex items-center justify-between gap-2">
              <div><Badge level={SEV[x.severity]}>{tv(x.severity)}</Badge> <b>{x.title}</b> <span className="text-xs text-slate-500">{tv(x.category)} · {tv(x.source)} · {tv(x.status)}</span></div>
              <div className="flex gap-1">
                <select className="input" value={x.severity} onChange={(e) => patch(x.id, { severity: e.target.value })}>{["high", "medium", "low"].map((s) => <option key={s} value={s}>{tv(s)}</option>)}</select>
                <select className="input" value={x.status} onChange={(e) => patch(x.id, { status: e.target.value })}>{["open", "in_progress", "resolved", "dismissed"].map((s) => <option key={s} value={s}>{tv(s)}</option>)}</select>
              </div>
            </div>
            {x.diagnosis && <div className="mt-1 text-sm">{x.diagnosis}</div>}
            <details className="text-xs"><summary>{t("Evidence & history")}</summary><pre className="whitespace-pre-wrap">{JSON.stringify(x.evidence, null, 1)}</pre>
              {x.history.map((h: any, i: number) => <div key={i}>{h.at.slice(0, 16)} {h.author}: {JSON.stringify(h.change)}</div>)}</details>
          </div>))}
        <div className="mt-3 flex gap-2">
          <input className="input flex-1" placeholder={t("Add your own priority")} value={title} onChange={(e) => setTitle(e.target.value)} />
          <input className="input w-32" value={cat} onChange={(e) => setCat(e.target.value)} />
          <select className="input" value={sev} onChange={(e) => setSev(e.target.value)}>{["high", "medium", "low"].map((s) => <option key={s} value={s}>{tv(s)}</option>)}</select>
          <button className="btn" disabled={!title} onClick={add}>{t("Add")}</button>
        </div>
      </Card>
      <Card title={t("Recommendations")}>
        {recs.data?.length === 0 && <Empty>{t("No recommendations recorded.")}</Empty>}
        {recs.data?.map((r) => (
          <div key={r.id} className="mb-2 rounded-md border border-slate-200 p-2 text-sm">
            <div className="flex justify-between"><div><Badge level={r.confidence}>{t("{level} confidence", { level: tv(r.confidence) })}</Badge> <b>{r.summary}</b> <span className="text-xs text-slate-500">{r.topic} · {tv(r.author)} · {tv(r.status)}</span></div>
              <select className="input" value={r.status} onChange={(e) => recStatus(r.id, e.target.value)}>{["open", "accepted", "modified", "rejected", "expired", "withdrawn"].map((s) => <option key={s} value={s}>{tv(s)}</option>)}</select></div>
            {r.problem && <div><span className="text-slate-500">{t("Problem:")}</span> {r.problem}</div>}
            <div><span className="text-slate-500">{t("Reasoning:")}</span> {r.rationale}</div>
            <details className="text-xs"><summary>{t("Evidence, alternatives, risks")}</summary>
              <div>{t("Confidence reasons:")} {r.confidence_reasons.join("; ")}</div><div>{t("Evidence:")} {JSON.stringify(r.evidence)}</div>
              <div>{t("Alternatives:")} {r.alternatives.join("; ") || "—"}</div><div>{t("Risks:")} {r.risks.join("; ") || "—"}</div>
              <div>{t("Methodology:")} {r.methodology_version}</div></details>
          </div>))}
        <p className="text-xs text-slate-500">{t("To record what you actually decided, use the Decisions page (accepted / modified / rejected / independent).")}</p>
      </Card>
    </div>
  );
}
