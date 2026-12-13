import { CheckCircle2, FileUp, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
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

export default function Imports({ saveId, nav }: { saveId: string; nav: Nav }) {
  const list = useLoad(() => api.get<any[]>(`/saves/${saveId}/imports`), [saveId]);
  const mappings = useLoad(() => api.get<any[]>("/mappings"), []);
  const reviews = useLoad(() => api.get<any[]>(`/saves/${saveId}/identity-reviews`), [saveId]);
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <div>
      <h1 className="page-title">{t("Imports")}</h1>
      <p className="page-sub">{t("Export a view from FM27 as CSV and drop it here. Known formats (squad, recruitment) are recognised and imported in one step.")}</p>
      <QuickImport saveId={saveId} lastDate={list.data?.find((b) => b.game_date)?.game_date ?? ""} nav={nav}
        onDone={(id, needsMapping) => { list.reload(); reviews.reload(); if (needsMapping) setSelected(id); }} />
      <details className="mb-5">
        <summary className="cursor-pointer text-[14px] text-muted hover:text-ink">{t("Advanced: upload with a manual mapping")}</summary>
        <div className="mt-3"><Upload saveId={saveId} onDone={(id) => { list.reload(); setSelected(id); }} /></div>
      </details>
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

function QuickImport({ saveId, lastDate, nav, onDone }: { saveId: string; lastDate: string; nav: Nav; onDone: (id: string, needsMapping: boolean) => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [gameDate, setGameDate] = useState<string | null>(null);
  const [scope, setScope] = useState("");
  const [askScope, setAskScope] = useState(false);
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);
  const date = gameDate ?? lastDate;
  const pick = (f: File | null | undefined) => { if (f) { setFile(f); setResult(null); setErr(null); setAskScope(false); setScope(""); } };
  const send = async () => {
    if (!file || !date) return;
    const f = new FormData();
    f.append("file", file); f.append("game_date", date);
    if (scope) f.append("scope", scope);
    setBusy(true); setErr(null);
    try {
      const b = await api.upload<any>(`/saves/${saveId}/imports/quick`, f);
      setResult(b); setFile(null);
      onDone(b.id, b.status !== "imported");
    } catch (e: any) {
      if (e?.code === "validation_failed" && !scope && /scope|reconhecido|recognised/i.test(e.message)) setAskScope(true);
      setErr(errorText(e));
    } finally { setBusy(false); }
  };
  const r = result?.report;
  return (
    <section className="card mb-5">
      <div
        className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-[12px] border-2 border-dashed px-6 py-8 text-center transition-colors ${drag ? "border-accent bg-accent/5" : "border-line hover:border-line-strong"}`}
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}>
        {file ? <FileUp size={28} className="text-accent" /> : <UploadCloud size={28} className="text-muted" />}
        <div className="text-[15px] font-medium">{file ? file.name : t("Drop a .csv here or click to choose")}</div>
        <div className="text-[13px] text-muted">{file ? t("{kb} KB", { kb: Math.ceil(file.size / 1024) }) : t("Send the file exactly as the game wrote it.")}</div>
        <input ref={input} data-testid="quick-file" type="file" accept=".csv,text/csv,text/plain" className="hidden" onChange={(e) => pick(e.target.files?.[0])} />
      </div>
      <div className="mt-4 flex flex-wrap items-end gap-3">
        <label className="text-[13px] text-muted">{t("In-game date of the export")}
          <input type="date" data-testid="quick-date" className="input mt-1 block" value={date} onChange={(e) => setGameDate(e.target.value)} /></label>
        {askScope && (
          <label className="text-[13px] text-muted">{t("What does this file contain?")}
            <select className="input mt-1 block" value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="">{t("Choose…")}</option>
              <option value="own_squad">{tv("own_squad")}</option><option value="scouting">{tv("scouting")}</option><option value="other">{tv("other")}</option>
            </select></label>)}
        <button className="btn go" data-testid="quick-import" disabled={!file || !date || busy || (askScope && !scope)} onClick={send}>
          {busy ? t("Importing…") : t("Import")}</button>
        {!date && file && <span className="text-[13px] text-warn">{t("Set the in-game date shown in FM when you exported.")}</span>}
      </div>
      {err && !askScope && <ErrorBox error={err} />}
      {askScope && <p className="mt-2 text-[13px] text-warn">{err}</p>}
      {result && (
        <div className="mt-4 rounded-[10px] border border-line bg-raised/40 p-4 text-[14px]" data-testid="quick-result">
          {result.duplicate_of_existing ? <p>{t("This exact file was already uploaded; showing the existing import.")}</p>
            : result.status === "imported" ? (<>
              <p className="flex items-center gap-2 font-medium text-good"><CheckCircle2 size={17} /> {t("Imported {n} players as {scope}.", { n: r?.imported ?? 0, scope: tv(result.scope) })}</p>
              <p className="mt-1 text-muted">{t("{new} new, {matched} already known, {review} waiting for identity review, {rejected} rejected.", { new: r?.new_players ?? 0, matched: r?.matched_players ?? 0, review: r?.queued_for_review ?? 0, rejected: r?.rejected ?? 0 })}</p>
              <div className="mt-3 flex gap-2">
                {result.scope === "own_squad" && <button className="btn" onClick={() => nav("squad")}>{t("Open squad")}</button>}
                {result.scope === "scouting" && <button className="btn" onClick={() => nav("scout")}>{t("Open scouting")}</button>}
                <button className="btn-ghost" onClick={() => nav("dashboard")}>{t("Dashboard")}</button>
              </div>
            </>) : <p className="text-warn">{t("The file was received but needs a mapping: see the details below.")}</p>}
        </div>)}
    </section>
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
      <p className="mt-2 text-[13px] text-muted">{t("Send the file exactly as the game wrote it; re-saving in a spreadsheet can change encoding and number formats.")}</p>
      {msg && <div className="mt-2 text-sm text-good">{msg}</div>}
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
        <div className="mb-3 rounded-md bg-raised p-3 text-sm">
          <div className="font-medium">{t("Import report (mapping {name} v{version})", { name: r.mapping?.name, version: r.mapping?.version })}</div>
          <div>{t("Imported {imported} · Rejected {rejected} · Waiting for identity review {queued_for_review} · New players {new_players} · Matched {matched_players}", r)}</div>
          {r.unmapped_headers?.length > 0 && <div className="text-[13px] text-muted">{t("Unmapped headers (kept in raw data):")} {r.unmapped_headers.join(", ")}</div>}
          {r.mapped_headers_absent?.length > 0 && <div className="text-[13px] text-warn">{t("Mapped headers absent from file:")} {r.mapped_headers_absent.join(", ")}</div>}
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
              <p className="text-[13px] text-muted">{t('Assign each column a canonical field (name, source_uid, date_of_birth, club, competition, positions, wage, contract_expiry, market_value, status, attr.*, stat.* with stat_kind, info.*) and a type (text, int, float, percent, money, money_range, date, int_range, position_list, bool), based on the profile below. Check the samples: if a header does not describe its values, use "Draft by position".')}</p>
              <JsonEditor value={draft} onChange={setDraft} rows={18} />
              <button className="btn mt-2" onClick={saveDraft}>{t("Save mapping")}</button>
            </div>
          )}
        </div>
      )}
      <ErrorBox error={err} />
      <details open={batch.status !== "imported"}>
        <summary className="cursor-pointer text-sm font-medium">{t("Column profile ({n} columns)", { n: batch.profile?.column_count })}</summary>
        <table className="tbl mt-2">
          <thead><tr><th>#</th><th>{t("Header")}</th><th>{t("Non-empty")}</th><th>{t("Kinds")}</th><th>{t("Symbols")}</th><th>{t("Samples")}</th></tr></thead>
          <tbody>
            {batch.profile?.columns.map((c: any) => (
              <tr key={c.index}>
                <td>{c.index}</td><td><code>{c.header}</code></td><td>{c.non_empty}</td>
                <td className="text-[13px]">{Object.entries(c.kinds).map(([k, v]) => `${k}:${v}`).join(" ")}</td>
                <td className="text-[13px]">{c.symbols_seen.join(" ")}</td>
                <td className="text-[13px]">{c.sample_values.join(" · ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
      <details className="mt-3">
        <summary className="cursor-pointer text-sm font-medium">{t("Issues ({n})", { n: issues.data?.length ?? 0 })}</summary>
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
      <p className="mb-2 text-sm text-muted">{t("These rows look like an existing player but their identity details differ. Nothing was merged; you decide.")}</p>
      <ErrorBox error={err} />
      {data.map((r) => (
        <div key={r.id} className="mb-2 rounded-md border border-line p-2 text-sm">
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
