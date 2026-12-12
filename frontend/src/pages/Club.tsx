import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { DocEditor } from "../components/DocEditor";
import { Card, ErrorBox, errorText, useLoad } from "../components/ui";
import { t } from "../i18n";

const IDENTITY = {
  style_of_play: null, tactical_principles: [], preferred_formations: [], playing_intensity: null,
  possession_preference: null, defensive_approach: null, recruitment_philosophy: null,
  player_profile_preferences: [], development_philosophy: null, youth_priorities: [],
  financial_principles: [], sporting_ambition: null, current_reality_notes: null,
};
const PLAN = () => ({
  horizons: [
    { key: "immediate", label: t("Immediate"), description: null }, { key: "very_short", label: t("Very short-term"), description: null },
    { key: "short", label: t("Short-term"), description: null }, { key: "medium", label: t("Medium-term"), description: null },
    { key: "long", label: t("Long-term"), description: null },
  ],
  objectives: [], indispensable_player_ids: [], available_for_sale_player_ids: [], recruitment_priorities: [],
  financial_constraints: [], youth_development: [], notes: null,
});

export default function Club({ saveId }: { saveId: string; nav: Nav }) {
  const consistency = useLoad(() => api.get<any>(`/saves/${saveId}/plan/consistency`), [saveId]);
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Sporting identity & strategic plan")}</h1>
      <p className="mb-4 text-sm text-slate-600">{t("Desired identity and plans are your input. Every save creates a new version; earlier versions stay in the history. You can also describe these to the Sporting Director in conversation.")}</p>
      <DocEditor saveId={saveId} kind="sporting_identity" title={t("Sporting identity (desired)")} template={IDENTITY}
        help={t("Describe the club you want to build. 'current_reality_notes' is for how the club is today, so the gap can be discussed.")} />
      <DocEditor saveId={saveId} kind="strategic_plan" title={t("Strategic plan")} template={PLAN()} onSaved={consistency.reload}
        help={t("Horizon boundaries are yours to define (description). Objectives: (id, horizon, description, category, status, related_player_ids). Player ids come from player pages.")} />
      <Card title={t("Plan consistency check")}>
        <ErrorBox error={consistency.error} />
        {consistency.data && !consistency.data.available && <div className="text-sm text-slate-500">{consistency.data.reason}</div>}
        {consistency.data?.findings?.length === 0 && <div className="text-sm text-emerald-700">{t("No contradictions found.")}</div>}
        {consistency.data?.findings?.map((f: any, i: number) => <div key={i} className="text-sm">⚠ {f.name ? `${f.name}: ` : ""}{f.detail}</div>)}
      </Card>
      <DocEditor saveId={saveId} kind="squad_requirements" title={t("Squad requirements")} template={{ min_players_per_group: {}, notes: null }}
        help={t("Minimum players per position group (GK, CB, FB, WB, DM, CM, WM, AM, W, ST). Shortages are only flagged against what you set here.")} />
      <Levels saveId={saveId} />
      <Roles saveId={saveId} />
    </div>
  );
}

function Levels({ saveId }: { saveId: string }) {
  const l = useLoad(() => api.get<any[]>(`/saves/${saveId}/competition-levels`), [saveId]);
  const [c, setC] = useState(""); const [lv, setLv] = useState("1"); const [err, setErr] = useState<string | null>(null);
  const add = async () => { try { await api.put(`/saves/${saveId}/competition-levels`, { competition: c, level: Number(lv) }); setC(""); l.reload(); } catch (e) { setErr(errorText(e)); } };
  return (
    <Card title={t("Competition levels (optional)")}>
      <p className="mb-2 text-xs text-slate-600">{t("Your own ordinal ranking (1 = highest). Save Assistant has no league-strength data; without these, transferability is reported as not assessed. Use the competition names exactly as they appear in your exports.")}</p>
      {l.data?.map((x) => <div key={x.competition} className="text-sm">{x.level} · {x.competition}</div>)}
      <div className="mt-2 flex gap-2"><input className="input flex-1" placeholder={t("competition")} value={c} onChange={(e) => setC(e.target.value)} />
        <input className="input w-20" type="number" min={1} value={lv} onChange={(e) => setLv(e.target.value)} />
        <button className="btn" disabled={!c} onClick={add}>{t("Set")}</button></div>
      <ErrorBox error={err} />
    </Card>
  );
}

function Roles({ saveId }: { saveId: string }) {
  const r = useLoad(() => api.get<any[]>(`/saves/${saveId}/role-profiles`), [saveId]);
  const [role, setRole] = useState(""); const [attrs, setAttrs] = useState('{\n  "attr.example": 1\n}'); const [err, setErr] = useState<string | null>(null);
  const add = async () => { try { await api.post(`/saves/${saveId}/role-profiles`, { role, attributes: JSON.parse(attrs) }); setRole(""); r.reload(); } catch (e) { setErr(errorText(e)); } };
  return (
    <Card title={t("Role profiles")}>
      <p className="mb-2 text-xs text-slate-600">{t("Define which attributes (as named in your mappings) matter for a tactical role, with positive weights. Used for transparent role-fit scores in tactical analysis.")}</p>
      {r.data?.map((p) => <div key={p.id} className="text-sm">{p.role} v{p.version}: {Object.entries(p.attributes).map(([k, w]) => `${k}×${w}`).join(", ")}</div>)}
      <input className="input mt-2 w-full" placeholder={t("role name (as you use it in the tactic)")} value={role} onChange={(e) => setRole(e.target.value)} />
      <textarea className="input mt-2 w-full font-mono text-xs" rows={4} value={attrs} onChange={(e) => setAttrs(e.target.value)} />
      <button className="btn mt-2" disabled={!role} onClick={add}>{t("Save role profile")}</button>
      <ErrorBox error={err} />
    </Card>
  );
}
