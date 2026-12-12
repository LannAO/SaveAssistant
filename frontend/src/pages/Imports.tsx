import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Card, Empty, ErrorBox, JsonEditor, Loading, V, errorText, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

const slug = (h: string) => h.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "col";

/** Draft mapping from a real file's headers: every column kept as info.* text.
 *  The user then assigns canonical fields and types from what the data shows. */
function draftMapping(header: string[], filename: string) {
  return {
    name: filename.replace(/\.[^.]+$/, ""),
    description: "Draft generated from real headers — edit fields, types and identity before saving.",
    source_notes: "FM27 view: ?, language: ?",
    columns: header.map((h) => ({ header: h, field: `info.${slug(h)}`, type: "text" })),
    identity: { strategy: "composite", fields: ["name", "date_of_birth"] },
    missing_tokens: ["", "-"],
    decimal_separator: ".",
    thousands_separator: "",
    position_parser: "raw",
  };
}

/** Positional draft: for exports whose header line does not describe the
 *  columns (seen in a real FM27 export). Columns are read by position; the
 *  exact header line is kept only to recognise the file. */
function draftPositional(header: string[], filename: string) {
  const d = draftMapping(header, filename);
  return {
    ...d,
    header_mode: "by_position",
    file_header: header,
    columns: header.map((h, i) => ({ position: i, header: `column ${i}`, field: `info.col_${i}`, type: "text" })),
  };
}

export default function Imports({ saveId }: { saveId: string; nav: Nav }) {
  const list = useLoad(() => api.get<any[]>(`/saves/${saveId}/imports`), [saveId]);
  const mappings = useLoad(() => api.get<any[]>("/mappings"), []);
  const reviews = useLoad(() => api.get<any[]>(`/saves/${saveId}/identity-reviews`), [saveId]);
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">{t("Imports")}</h1>
      <Upload saveId={saveId} onDone={(id) => { list.reload(); setSelected(id); }} />
      <Card title={t("Files")}>
        <Loading loading={list.loading} /><ErrorBox error={list.error} />
        {list.data?.length === 0 ? <Empty>{t("No files uploaded yet.")}</Empty> : (
          <table className="tbl">
            <thead><tr><th>{t("File")}</th><th>{t("Scope")}</th><th>{t("In-game date")}</th><th>{t("Rows")}</th><th>{t("Status")}</th><th /></tr></thead>
            <tbody>
              {list.data?.map((b) => (
                <tr key={b.id}>
                  <td>{b.filename}</td><td>{tv(b.scope)}</td><td><V v={b.game_date} /></td><td>{b.row_count}</td>
                  <td>{tv(b.status)}</td>
                  <td><button className="btn-ghost" onClick={() => setSelected(b.id)}>{t("Details")}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      {selected && (
        <BatchDetail key={selected} saveId={saveId} batchId={selected} mappings={mappings.data ?? []}
          onChange={() => { list.reload(); reviews.reload(); }} onMappingSaved={mappings.reload} />
      )}
      <Reviews saveId={saveId} data={reviews.data} reload={reviews.reload} />
      <MappingList data={mappings.data} />
    </div>
  );
}

function Upload({ saveId, onDone }: { saveId: string; onDone: (id: string) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [scope, setScope] = useState("own_squad");
  const [gameDate, setGameDate] = useState("");
  const [label, setLabel] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const send = async () => {
    if (!file) return;
    const f = new FormData();
    f.append("file", file); f.append("scope", scope);
    if (gameDate) f.append("game_date", gameDate);
    if (label) f.append("label", label);
    try {
      setErr(null);
      const b = await api.upload<any>(`/saves/${saveId}/imports`, f);
      setMsg(b.duplicate_of_existing ? t("This exact file was already uploaded; showing the existing import.") : t("Uploaded and profiled."));
      onDone(b.id);
    } catch (e) { setErr(errorText(e)); }
  };
  return (
    <Card title={t("Upload a real FM27 export (.csv)")}>
      <div className="flex flex-wrap items-end gap-2 text-sm">
        <input type="file" accept=".csv,text/csv,text/plain" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <label>{t("Scope")} <select className="input" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="own_squad">{tv("own_squad")}</option><option value="scouting">{tv("scouting")}</option><option value="other">{tv("other")}</option>
        </select></label>
        <label>{t("In-game date")} <input type="date" className="input" value={gameDate} onChange={(e) => setGameDate(e.target.value)} /></label>
        <input className="input" placeholder={t("Label (optional)")} value={label} onChange={(e) => setLabel(e.target.value)} />
        <button className="btn" disabled={!file} onClick={send}>{t("Upload")}</button>
      </div>
      <p className="mt-2 text-xs text-slate-500">{t("Send the file exactly as the game wrote it; re-saving in a spreadsheet can change encoding and number formats.")}</p>
      {msg && <div className="mt-2 text-sm text-emerald-700">{msg}</div>}
      <ErrorBox error={err} />
    </Card>
  );
}

function BatchDetail({ saveId, batchId, mappings, onChange, onMappingSaved }:
  { saveId: string; batchId: string; mappings: any[]; onChange: () => void; onMappingSaved: () => void }) {
  const b = useLoad(() => api.get<any>(`/saves/${saveId}/imports/${batchId}`), [batchId]);
  const issues = useLoad(() => api.get<any[]>(`/saves/${saveId}/imports/${batchId}/issues`), [batchId]);
  const [mappingId, setMappingId] = useState("");
  const [gameDate, setGameDate] = useState("");
  const [draft, setDraft] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [monitorRun, setMonitorRun] = useState<{ created: number; refreshed: number; unchanged: number } | null>(null);
  const batch = b.data;
  const apply = async () => {
    try {
      setErr(null);
      const res = await api.post<any>(`/saves/${saveId}/imports/${batchId}/apply`, { mapping_id: mappingId || null, game_date: gameDate || null });
      setMonitorRun(res.monitor ?? null);
      b.reload(); issues.reload(); onChange();
    } catch (e) { setErr(errorText(e)); }
  };
  const saveDraft = async () => {
    try { setErr(null); const m = await api.post<any>("/mappings", JSON.parse(draft!)); setMappingId(m.id); setDraft(null); onMappingSaved(); }
    catch (e) { setErr(errorText(e)); }
  };
  if (!batch) return <Card><Loading loading={b.loading} /><ErrorBox error={b.error} /></Card>;
  const r = batch.report ?? {};
  return (
    <Card title={t("Import: {name}", { name: batch.filename })}>
      <div className="mb-3 grid gap-2 text-sm md:grid-cols-4">
        <div>{t("Encoding:")} <b>{batch.encoding}</b></div><div>{t("Delimiter:")} <b>{JSON.stringify(batch.delimiter)}</b></div>
        <div>{t("Rows:")} <b>{batch.row_count}</b></div><div>{t("Status:")} <b>{tv(batch.status)}</b></div>
      </div>
      {batch.status === "imported" ? (
        <div className="mb-3 rounded-md bg-slate-50 p-3 text-sm">
          <div className="font-semibold">{t("Import report (mapping {name} v{version})", { name: r.mapping?.name, version: r.mapping?.version })}</div>
          <div>{t("Imported {imported} · Rejected {rejected} · Waiting for identity review {queued_for_review} · New players {new_players} · Matched {matched_players}", r)}</div>
          {r.unmapped_headers?.length > 0 && <div className="text-xs text-slate-600">{t("Unmapped headers (kept in raw data):")} {r.unmapped_headers.join(", ")}</div>}
          {r.mapped_headers_absent?.length > 0 && <div className="text-xs text-amber-700">{t("Mapped headers absent from file:")} {r.mapped_headers_absent.join(", ")}</div>}
          {monitorRun && (
            <div className="mt-1" data-testid="monitor-summary">
              {t("Monitoring ran automatically: {created} new · {refreshed} updated · {unchanged} unchanged priorities.", monitorRun)}{" "}
              <a className="underline" href="#/priorities">{t("Open priorities")}</a>
            </div>
          )}
        </div>
      ) : (
        <div className="mb-3 space-y-2">
          <div className="flex flex-wrap items-end gap-2 text-sm">
            <label>{t("Mapping")} <select className="input" value={mappingId} onChange={(e) => setMappingId(e.target.value)}>
              <option value="">{r.candidate_mappings?.length === 1 ? `auto: ${r.candidate_mappings[0].name}` : t("choose…")}</option>
              {mappings.filter((m) => m.is_active).map((m) => <option key={m.id} value={m.id}>{m.name} v{m.version}</option>)}
            </select></label>
            {!batch.game_date && <label>{t("In-game date")} <input type="date" className="input" value={gameDate} onChange={(e) => setGameDate(e.target.value)} /></label>}
            <button className="btn" onClick={apply}>{t("Apply mapping & import")}</button>
            <button className="btn-ghost" onClick={() => setDraft(JSON.stringify(draftMapping(batch.header, batch.filename), null, 2))}>{t("Draft mapping from this file")}</button>
            <button className="btn-ghost" title={t("Use when the column profile shows that headers do not describe the values under them")}
              onClick={() => setDraft(JSON.stringify(draftPositional(batch.header, batch.filename), null, 2))}>{t("Draft by position")}</button>
          </div>
          {draft !== null && (
            <div>
              <p className="text-xs text-slate-600">{t('Assign each column a canonical field (name, source_uid, date_of_birth, club, competition, positions, wage, contract_expiry, market_value, status, attr.*, stat.* with stat_kind, info.*) and a type (text, int, float, percent, money, money_range, date, int_range, position_list, bool), based on the profile below. Check the samples: if a header does not describe its values, use "Draft by position".')}</p>
              <JsonEditor value={draft} onChange={setDraft} rows={18} />
              <button className="btn mt-2" onClick={saveDraft}>{t("Save mapping")}</button>
            </div>
          )}
        </div>
      )}
      <ErrorBox error={err} />
      <details open={batch.status !== "imported"}>
        <summary className="cursor-pointer text-sm font-semibold">{t("Column profile ({n} columns)", { n: batch.profile?.column_count })}</summary>
        <table className="tbl mt-2">
          <thead><tr><th>#</th><th>{t("Header")}</th><th>{t("Non-empty")}</th><th>{t("Kinds")}</th><th>{t("Symbols")}</th><th>{t("Samples")}</th></tr></thead>
          <tbody>
            {batch.profile?.columns.map((c: any) => (
              <tr key={c.index}>
                <td>{c.index}</td><td><code>{c.header}</code></td><td>{c.non_empty}</td>
                <td className="text-xs">{Object.entries(c.kinds).map(([k, v]) => `${k}:${v}`).join(" ")}</td>
                <td className="text-xs">{c.symbols_seen.join(" ")}</td>
                <td className="text-xs">{c.sample_values.join(" · ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <details className="mt-3">
        <summary className="cursor-pointer text-sm font-semibold">{t("Issues ({n})", { n: issues.data?.length ?? 0 })}</summary>
        <table className="tbl mt-2">
          <thead><tr><th>{t("Line")}</th><th>{t("Column")}</th><th>{t("Severity")}</th><th>{t("Code")}</th><th>{t("Message")}</th><th>{t("Raw")}</th></tr></thead>
          <tbody>
            {issues.data?.map((i, n) => (
              <tr key={n}><td><V v={i.row_number} /></td><td><V v={i.column} /></td><td>{tv(i.severity)}</td><td>{i.code}</td><td>{i.message}</td><td><V v={i.raw_value} /></td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </Card>
  );
}

function Reviews({ saveId, data, reload }: { saveId: string; data: any[] | null; reload: () => void }) {
  const [err, setErr] = useState<string | null>(null);
  if (!data?.length) return null;
  const resolve = async (id: string, body: object) => {
    try { await api.post(`/saves/${saveId}/identity-reviews/${id}/resolve`, body); reload(); }
    catch (e) { setErr(errorText(e)); }
  };
  return (
    <Card title={t("Identity reviews ({n})", { n: data.length })}>
      <p className="mb-2 text-sm text-slate-600">{t("These rows look like an existing player but their identity details differ. Nothing was merged; you decide.")}</p>
      <ErrorBox error={err} />
      {data.map((r) => (
        <div key={r.id} className="mb-2 rounded-md border border-slate-200 p-2 text-sm">
          <div><b>{r.observed.values.name}</b> ({t("line {n}", { n: r.row_number })}) — {r.reason}</div>
          <div className="mt-1 flex flex-wrap gap-2">
            {r.candidate_player_ids.map((pid: string) => (
              <button key={pid} className="btn-ghost" onClick={() => resolve(r.id, { player_id: pid })}>{t("Same player as {id}", { id: pid.slice(0, 8) })}</button>
            ))}
            <button className="btn-ghost" onClick={() => resolve(r.id, { create_new: true })}>{t("A different player")}</button>
          </div>
        </div>
      ))}
    </Card>
  );
}

function MappingList({ data }: { data: any[] | null }) {
  if (!data?.length) return <Card title={t("Mappings")}><Empty>{t("No mappings yet. Upload a real export, then draft a mapping from its headers.")}</Empty></Card>;
  return (
    <Card title={t("Mappings")}>
      <table className="tbl">
        <thead><tr><th>{t("Name")}</th><th>{t("Version")}</th><th>{t("Active")}</th><th>{t("Columns")}</th><th>{t("Identity")}</th></tr></thead>
        <tbody>{data.map((m) => (
          <tr key={m.id}><td>{m.name}</td><td>{m.version}</td><td><V v={m.is_active} /></td><td>{m.definition.columns.length}</td>
            <td>{m.definition.identity.strategy}: {m.definition.identity.fields.join(", ")}</td></tr>
        ))}</tbody>
      </table>
    </Card>
  );
}
