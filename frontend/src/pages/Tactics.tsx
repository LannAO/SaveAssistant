import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { DocEditor } from "../components/DocEditor";
import { Card, ErrorBox, JsonEditor, V, errorText, useLoad } from "../components/ui";
import { t } from "../i18n";

const TEMPLATE = {
  formation: "", team_instructions: [], notes: null,
  slots: [{ slot_id: "s1", position: "GK", side: "", role: null, duty: null, player_id: null, instructions: [] }],
};

export default function Tactics({ saveId }: { saveId: string; nav: Nav }) {
  const [name, setName] = useState("default");
  const [tick, setTick] = useState(0);
  const a = useLoad(() => api.get<any>(`/saves/${saveId}/tactics/${name}/analysis`), [saveId, name, tick]);
  const squad = useLoad(() => api.get<any>(`/saves/${saveId}/squad`), [saveId]);
  const [changes, setChanges] = useState('[\n  {"slot_id": "s1", "player_id": null}\n]');
  const [wi, setWi] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const runWhatIf = async () => { try { setErr(null); setWi(await api.post(`/saves/${saveId}/tactics/${name}/what-if`, { changes: JSON.parse(changes) })); } catch (e) { setErr(errorText(e)); } };
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Tactics")}</h1>
      <div className="mb-3 text-sm">{t("Tactic name")} <input className="input" value={name} onChange={(e) => setName(e.target.value || "default")} /></div>
      <DocEditor saveId={saveId} kind="tactical_setup" name={name} title={t("Tactical setup \"{name}\"", { name })} template={TEMPLATE} onSaved={() => setTick(tick + 1)}
        help={t("Enter your tactic from the game: position codes GK, D, WB, DM, M, AM, ST with side R/L/C where it applies, your role and duty names, and the player_id of each assigned player (listed below).")} />
      <Card title={t("Player ids (current squad)")}>
        <div className="grid grid-cols-2 gap-x-4 text-xs md:grid-cols-3">{squad.data?.players?.map((p: any) => <div key={p.player_id}><code>{p.player_id}</code> {p.name}</div>)}</div>
      </Card>
      <Card title={t("Structural analysis")}>
        {a.error && <div className="text-sm text-slate-500">{a.error}</div>}
        {a.data && (<>
          <p className="mb-2 text-xs text-slate-500">{a.data.limits}</p>
          {a.data.issues.map((i: any, n: number) => <div key={n} className="text-sm text-amber-800">⚠ {i.slot_id ? `${i.slot_id}: ` : ""}{i.issue}</div>)}
          <table className="tbl mt-2"><thead><tr><th>{t("Slot")}</th><th>{t("Pos")}</th><th>{t("Role / duty")}</th><th>{t("Player")}</th><th>{t("Listed for position")}</th><th>{t("Role fit")}</th><th>{t("Alternatives")}</th></tr></thead>
            <tbody>{a.data.slots.map((s: any) => (
              <tr key={s.slot_id}><td>{s.slot_id}</td><td>{s.position} {s.side}</td><td><V v={s.role} /> / <V v={s.duty} /></td>
                <td><V v={s.player_name ?? s.player_status} /></td><td><V v={s.listed_for_position} /></td>
                <td title={JSON.stringify(s.role_profile ?? {})}><V v={s.role_profile?.score} />{s.role_profile?.weight_coverage !== undefined && <span className="text-xs text-slate-500"> {t("(coverage {value})", { value: s.role_profile.weight_coverage })}</span>}</td>
                <td>{s.depth.alternatives_listed_for_position}</td></tr>))}</tbody></table>
        </>)}
      </Card>
      <Card title={t("What-if (hypothesis)")}>
        <p className="mb-2 text-xs text-slate-600">{t("Change slots and compare the structural checks. This is not a match-engine simulation.")}</p>
        <JsonEditor value={changes} onChange={setChanges} rows={5} />
        <button className="btn mt-2" onClick={runWhatIf}>{t("Compare")}</button>
        <ErrorBox error={err} />
        {wi && (<div className="mt-2 text-sm">
          <div className="font-semibold">{t("Resolved")}</div>{wi.issues_resolved.map((i: any, n: number) => <div key={n}>✓ {i.issue}</div>)}
          <div className="font-semibold">{t("Introduced")}</div>{wi.issues_introduced.map((i: any, n: number) => <div key={n}>✗ {i.issue}</div>)}
        </div>)}
      </Card>
    </div>
  );
}
