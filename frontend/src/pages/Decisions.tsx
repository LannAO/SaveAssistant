import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Card, Empty, ErrorBox, JsonEditor, errorText, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

const CATEGORIES = ["transfer_in", "transfer_out", "loan_in", "loan_out", "contract_renewal", "release", "youth_promotion", "tactical_change", "squad_role", "staff", "financial", "other"];
const ORIGINS = (): [string, string][] => [["independent", t("My own decision (no recommendation)")], ["ai_accepted", t("Followed a recommendation")], ["ai_modified", t("Modified a recommendation")], ["ai_rejected", t("Rejected a recommendation")]];
const STAGE_TEMPLATES: Record<string, object> = {
  diagnosis: { problem: "", evidence: [] },
  projection: { scenarios: [{ option: "", expected: "", risks: "" }], note: null },
  monitoring: { observation: "", evidence: [] },
  outcome_evaluation: { observed_outcome: "", decision_quality: "unclear", decision_quality_rationale: "", execution_quality: "unclear", outcome_quality: "unclear", external_circumstances: [], evidence: [] },
  learning: { lesson: "", applies_to: [] },
};

export default function Decisions({ saveId }: { saveId: string; nav: Nav }) {
  const list = useLoad(() => api.get<any[]>(`/saves/${saveId}/decisions`), [saveId]);
  const recs = useLoad(() => api.get<any[]>(`/saves/${saveId}/recommendations?status=open`), [saveId]);
  const [form, setForm] = useState({ title: "", category: "other", origin: "independent", recommendation_id: "", decision: "", justification: "", decided_on: "", period_label: "", is_retroactive: false });
  const [err, setErr] = useState<string | null>(null);
  const set = (k: string) => (e: any) => setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const create = async () => {
    try {
      setErr(null);
      await api.post(`/saves/${saveId}/decisions`, {
        title: form.title, category: form.category, origin: form.origin,
        recommendation_id: form.origin === "independent" ? null : form.recommendation_id || null,
        human_decision: { decision: form.decision, justification: form.justification || null },
        decided_on: form.decided_on || null, period_label: form.period_label || null, is_retroactive: form.is_retroactive,
      });
      setForm({ ...form, title: "", decision: "", justification: "" }); list.reload(); recs.reload();
    } catch (e) { setErr(errorText(e)); }
  };
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Decisions")}</h1>
      <Card title={t("Record a decision")}>
        <div className="grid gap-2 text-sm md:grid-cols-2">
          <input className="input" placeholder={t("Title")} value={form.title} onChange={set("title")} />
          <select className="input" value={form.category} onChange={set("category")}>{CATEGORIES.map((c) => <option key={c} value={c}>{tv(c)}</option>)}</select>
          <select className="input" value={form.origin} onChange={set("origin")}>{ORIGINS().map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
          {form.origin !== "independent" && <select className="input" value={form.recommendation_id} onChange={set("recommendation_id")}>
            <option value="">{t("choose recommendation…")}</option>{recs.data?.map((r) => <option key={r.id} value={r.id}>{r.summary}</option>)}</select>}
          <textarea className="input md:col-span-2" placeholder={t("What did you decide?")} value={form.decision} onChange={set("decision")} />
          <textarea className="input md:col-span-2" placeholder={t("Why? (optional — never required)")} value={form.justification} onChange={set("justification")} />
          <label>{t("In-game date")} <input type="date" className="input" value={form.decided_on} onChange={set("decided_on")} /></label>
          <input className="input" placeholder={t("or period (e.g. 'summer window, season 1')")} value={form.period_label} onChange={set("period_label")} />
          <label><input type="checkbox" checked={form.is_retroactive} onChange={set("is_retroactive")} /> {t("Made before Save Assistant was used")}</label>
        </div>
        <button className="btn mt-2" disabled={!form.title || !form.decision} onClick={create}>{t("Record")}</button>
        <ErrorBox error={err} />
      </Card>
      <Card title={t("Decision history")}>
        {list.data?.length === 0 && <Empty>{t("No decisions recorded.")}</Empty>}
        {list.data?.map((d) => <DecisionItem key={d.id} saveId={saveId} d={d} reload={list.reload} />)}
      </Card>
    </div>
  );
}

function DecisionItem({ saveId, d, reload }: { saveId: string; d: any; reload: () => void }) {
  const [stage, setStage] = useState("monitoring");
  const [text, setText] = useState(JSON.stringify(STAGE_TEMPLATES.monitoring, null, 2));
  const [err, setErr] = useState<string | null>(null);
  const add = async () => { try { setErr(null); await api.post(`/saves/${saveId}/decisions/${d.id}/entries`, { stage, content: JSON.parse(text) }); reload(); } catch (e) { setErr(errorText(e)); } };
  return (
    <details className="mb-2 rounded-md border border-slate-200 p-2">
      <summary className="cursor-pointer text-sm"><b>{d.title}</b> <span className="text-xs text-slate-500">{tv(d.category)} · {tv(d.origin)}{d.is_retroactive ? ` · ${t("retroactive")}` : ""} · {d.decided_on ?? d.period_label ?? ""} · {t("stages:")} {d.stages_completed.map(tv).join(" → ")}</span></summary>
      <div className="mt-2 space-y-1 text-sm">
        {d.entries.map((e: any) => (
          <div key={e.id} className={e.superseded ? "text-slate-400 line-through" : ""}>
            <span className="font-medium">{tv(e.stage)}</span> <span className="text-xs text-slate-500">({tv(e.author)}, {e.created_at.slice(0, 10)})</span>: <code className="text-xs">{JSON.stringify(e.content)}</code>
          </div>))}
      </div>
      <div className="mt-2">
        <select className="input" value={stage} onChange={(e) => { setStage(e.target.value); setText(JSON.stringify(STAGE_TEMPLATES[e.target.value], null, 2)); }}>
          {Object.keys(STAGE_TEMPLATES).map((s) => <option key={s} value={s}>{tv(s)}</option>)}</select>
        <p className="my-1 text-xs text-slate-500">{t("Outcome evaluation keeps decision quality (judged on what was known at the time) separate from outcome quality.")}</p>
        <JsonEditor value={text} onChange={setText} rows={6} />
        <button className="btn mt-1" onClick={add}>{t("Add entry")}</button>
        <ErrorBox error={err} />
      </div>
    </details>
  );
}
