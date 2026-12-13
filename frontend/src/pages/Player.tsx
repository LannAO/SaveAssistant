import { ArrowLeft, Ban, Crosshair, Eye } from "lucide-react";
import { useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { ATTR_GROUPS, AbilityBar, Attr, Avatar, Dash, Fact, Money, PosChips, Stars, fieldLabel } from "../components/fm";
import { Badge, ErrorBox, Loading, V, errorText, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

const SHOWN = new Set(["name", "age", "positions", "nationality", "club", "competition", "status", "market_value", "wage",
  "contract_expiry", "date_of_birth", "height_cm", "asking_price", "info.current_ability", "info.potential_ability",
  "info.coach_opinion_current_stars", "info.coach_opinion_potential_stars"]);
const MARK_ICONS = { target: Crosshair, watch: Eye, discarded: Ban } as const;

const date = (s: unknown) => (typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s) ? s.split("-").reverse().join("/") : s);

export default function PlayerPage({ saveId, playerId, nav }: { saveId: string; nav: Nav; playerId: string }) {
  const p = useLoad(() => api.get<any>(`/saves/${saveId}/players/${playerId}`), [playerId]);
  const labels = useLoad(() => api.get<Record<string, string>>(`/saves/${saveId}/field-labels`), [saveId]);
  const ctx = useLoad(() => api.get<any>(`/saves/${saveId}/players/${playerId}/competition-context`), [playerId]);
  const dec = useLoad(() => api.get<any[]>(`/saves/${saveId}/decisions?player_id=${playerId}`), [playerId]);
  const [showAll, setShowAll] = useState(false);
  const d = p.data;
  if (!d) return <><Loading loading={p.loading} /><ErrorBox error={p.error} /></>;
  const data: Record<string, any> = d.latest?.data ?? {};
  const lbl = (f: string) => fieldLabel(labels.data, f);
  const groups: string[] = d.latest?.position_groups ?? [];
  const posRaw = typeof data.positions === "object" ? data.positions?.raw : data.positions;
  const isGk = groups.includes("GK");
  const statLbl = (k: string) => lbl(k.startsWith("stat.") ? k : `stat.${k}`);
  const per90 = Object.entries(d.performance.per90 ?? {}).filter(([, v]: any) => typeof v.raw === "number" && v.raw !== 0);
  const metrics = Object.entries(ctx.data?.metrics ?? {}).filter(([, v]: any) => typeof v.per90 === "number" && v.per90 !== 0);
  const attrGroups = ATTR_GROUPS.filter(([name]) => name !== "Goalkeeping" || isGk).map(([name, list]) => [name, list.filter((a) => typeof data[`attr.${a}`] === "number")] as const).filter(([, l]) => l.length);
  const others = Object.entries(data).filter(([k, v]) => !SHOWN.has(k) && !k.startsWith("attr.") && v !== null && v !== undefined && v !== "");
  const info = others.filter(([k]) => !k.startsWith("stat."));
  const stats = others.filter(([k]) => k.startsWith("stat."));

  return (
    <div>
      <button className="mb-3 inline-flex items-center gap-1.5 text-[14px] text-muted hover:text-ink" onClick={() => history.back()}>
        <ArrowLeft size={15} /> {t("Back")}</button>

      <section className="card mb-5">
        <div className="flex flex-wrap items-start gap-5">
          <Avatar name={d.name} size={64} />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-[26px] font-semibold tracking-tight">{d.name}</h1>
              <PosChips groups={groups} raw={posRaw} />
            </div>
            <p className="mt-1 text-[14px] text-muted">
              {[data.club, data.competition, data.nationality].filter(Boolean).join(" · ")}
              {data.status ? ` · ${data.status}` : ""}
            </p>
            <p className="mt-1 text-[13px] text-faint">
              {d.in_current_squad ? t("In current squad") : t("Not in current squad")} · {t("latest data {date} ({scope})", { date: date(d.latest?.as_of) as string, scope: tv(d.latest?.scope) })}
            </p>
          </div>
          {!d.in_current_squad && <MarkBox saveId={saveId} playerId={playerId} />}
        </div>
        <div className="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-line pt-4 sm:grid-cols-3 lg:grid-cols-6">
          <Fact label={t("Age")}>{data.age ?? <Dash />}{data.date_of_birth && <span className="ml-1.5 text-[13px] text-muted">{date(data.date_of_birth) as string}</span>}</Fact>
          <Fact label={t("Current")}><Stars value={data["info.coach_opinion_current_stars"]} /></Fact>
          <Fact label={t("Potential")}><Stars value={data["info.coach_opinion_potential_stars"]} /></Fact>
          <Fact label={t("Ability")}><AbilityBar ca={data["info.current_ability"]} pa={data["info.potential_ability"]} /></Fact>
          <Fact label={t("Value")}><Money v={data.market_value} /></Fact>
          <Fact label={t("Wage")}><Money v={data.wage} suffix={t("/wk")} /></Fact>
          <Fact label={t("Contract")}>{data.contract_expiry ? date(data.contract_expiry) as string : <Dash />}</Fact>
          <Fact label={t("Asking price")}><Money v={data.asking_price} /></Fact>
          <Fact label={t("Height")}>{typeof data.height_cm === "number" ? `${data.height_cm} cm` : <Dash />}</Fact>
          <Fact label={t("Minutes")}><V v={d.performance.minutes} /></Fact>
        </div>
      </section>

      {attrGroups.length > 0 ? (
        <section className="card mb-5">
          <h2 className="card-title mb-4">{t("Attributes")}</h2>
          <div className="grid gap-x-8 gap-y-6 sm:grid-cols-2 lg:grid-cols-4">
            {attrGroups.map(([name, list]) => (
              <div key={name}>
                <div className="mb-2 text-[12px] font-semibold uppercase tracking-[0.08em] text-muted">{t(name)}</div>
                <div className="space-y-1">{list.map((a) => (
                  <div key={a} className="flex items-center justify-between gap-3 text-[14px]">
                    <span className="truncate">{lbl(`attr.${a}`)}</span><Attr value={data[`attr.${a}`]} />
                  </div>))}</div>
              </div>))}
          </div>
        </section>
      ) : (
        <section className="card mb-5 text-[14px] text-muted">{t("No attributes in the latest export for this player (scouting knowledge may be incomplete).")}</section>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="card">
          <h2 className="card-title mb-3">{t("Profile data")}</h2>
          <KV rows={info.slice(0, showAll ? undefined : 14)} lbl={lbl} />
          {info.length > 14 && <button className="mt-2 text-[13px] text-accent" onClick={() => setShowAll(!showAll)}>{showAll ? t("Show less") : t("Show all {n}", { n: info.length })}</button>}
        </section>
        <section className="card">
          <h2 className="card-title mb-3">{t("Match statistics")}</h2>
          {stats.length ? <div className="max-h-[420px] overflow-y-auto pr-1"><KV rows={stats} lbl={lbl} /></div> : <p className="text-[14px] text-muted">{t("No match statistics in the latest export.")}</p>}
        </section>

        <section className="card">
          <h2 className="card-title mb-1">{t("Output per 90")} <Badge level={d.performance.sample.band} /></h2>
          {per90.length === 0 && <p className="text-[14px] text-muted">{t("No non-zero match output yet.")}</p>}
          <div className="max-h-[420px] overflow-y-auto pr-1"><table className="tbl"><tbody>{per90.map(([k, v]: any) => (
            <tr key={k}><td>{statLbl(k)}</td><td className="text-right"><V v={v.raw} /> <span className="text-faint">{t("raw")}</span></td><td className="text-right" title={v.reason ?? ""}><V v={v.value} /> <span className="text-faint">{t("p90")}</span></td></tr>))}</tbody></table></div>
        </section>
        <section className="card">
          <h2 className="card-title mb-1">{t("Competitive context")}</h2>
          {ctx.data && (<div className="text-[14px]">
            <div className="text-muted">{t("Competition")}: <V v={ctx.data.competition} /> · {t("your competition")}: <V v={ctx.data.own_competition} /></div>
            <div className="my-1 text-muted">{ctx.data.transferability.assessed ? ctx.data.transferability.note : ctx.data.transferability.reason}</div>
            {metrics.length > 0 && (
              <div className="max-h-[420px] overflow-y-auto pr-1"><table className="tbl"><thead><tr><th>{t("Metric")}</th><th>{t("p90")}</th><th>{t("Pct in competition")}</th><th>{t("Pct all imported")}</th></tr></thead><tbody>
                {metrics.map(([k, v]: any) => (
                  <tr key={k}><td>{statLbl(k)}</td><td><V v={v.per90} /></td>
                    <td title={v.percentile_within_competition.reason ?? ""}><V v={v.percentile_within_competition.value} /></td>
                    <td title={v.percentile_all_imported.reason ?? ""}><V v={v.percentile_all_imported.value} /></td></tr>))}
              </tbody></table></div>)}
            <p className="mt-1 text-[13px] text-faint">{ctx.data.caveat}</p>
          </div>)}
        </section>
        <section className="card">
          <h2 className="card-title mb-2">{t("Observed development")}</h2>
          {d.development.note ? <p className="text-[14px] text-muted">{d.development.note}</p> : (
            <div className="text-[14px]">
              <div className="mb-2 text-[13px] text-muted">{date(d.development.from) as string} → {date(d.development.to) as string}</div>
              {Object.entries(d.development.changed).map(([k, v]: any) => (
                <div key={k} className="flex justify-between py-0.5"><span>{lbl(k.includes(".") ? k : `attr.${k}`)}</span>
                  <span className="font-mono">{v.from} → {v.to} <span className={v.change > 0 ? "text-good" : "text-bad"}>({v.change > 0 ? "+" : ""}{v.change})</span></span></div>))}
              {Object.keys(d.development.changed).length === 0 && <div className="text-muted">{t("No attribute changes observed.")}</div>}
            </div>)}
        </section>
        <section className="card">
          <h2 className="card-title mb-2">{t("Snapshot history")}</h2>
          <table className="tbl"><thead><tr><th>{t("In-game date")}</th><th>{t("Scope")}</th><th>{t("Club")}</th><th>{t("Minutes")}</th></tr></thead>
            <tbody>{d.history.map((h: any) => <tr key={h.snapshot_id}><td>{date(h.as_of) as string}</td><td>{tv(h.scope)}</td><td><V v={h.club} /></td><td><V v={h.minutes} /></td></tr>)}</tbody></table>
          <h3 className="mb-1 mt-4 text-[13px] font-semibold text-muted">{t("Decisions involving this player")}</h3>
          {dec.data?.length ? dec.data.map((x) => (
            <button key={x.id} className="block text-left text-[14px] hover:text-accent" onClick={() => nav("decisions")}>{x.decided_on ?? x.period_label ?? ""} · {x.title}</button>))
            : <p className="text-[14px] text-muted">{t("None recorded.")}</p>}
        </section>
      </div>
    </div>
  );
}

function KV({ rows, lbl }: { rows: [string, any][]; lbl: (f: string) => string }) {
  return (
    <dl className="divide-y divide-line text-[14px]">
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between gap-4 py-1.5">
          <dt className="text-muted">{lbl(k)}</dt><dd className="text-right font-mono text-[13px]"><V v={typeof v === "string" ? date(v) : v} /></dd>
        </div>))}
    </dl>
  );
}

function MarkBox({ saveId, playerId }: { saveId: string; playerId: string }) {
  const hist = useLoad(() => api.get<any[]>(`/saves/${saveId}/scouting/${playerId}/marks`), [playerId]);
  const [note, setNote] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const last = hist.data?.length ? hist.data[hist.data.length - 1] : null;
  const current = last && last.status !== "none" ? last.status : null;
  const set = async (status: string) => {
    setErr(null);
    try {
      await api.post(`/saves/${saveId}/scouting/${playerId}/mark`, { status: current === status ? "none" : status, note: note || null });
      setNote("");
      hist.reload();
    } catch (e) { setErr(errorText(e)); }
  };
  const label = { target: t("Target"), watch: t("Watch"), discarded: t("Discarded") } as const;
  return (
    <div className="w-full rounded-[10px] border border-line bg-raised/40 p-3 sm:w-[300px]">
      <div className="mb-2 flex gap-1.5">
        {(Object.keys(MARK_ICONS) as (keyof typeof MARK_ICONS)[]).map((k) => {
          const Icon = MARK_ICONS[k];
          return <button key={k} data-testid={`profile-mark-${k}`} className={`btn-icon sm flex-1 !w-auto gap-1.5 px-2 ${current === k ? "is-on" : ""}`} onClick={() => set(k)}>
            <Icon size={14} /><span className="text-[13px]">{label[k]}</span></button>;
        })}
      </div>
      <input className="input w-full !py-1.5 text-[13px]" placeholder={t("Note (optional), saved with the next mark")} value={note} onChange={(e) => setNote(e.target.value)} />
      <ErrorBox error={err} />
      {hist.data && hist.data.length > 0 && (
        <ul className="mt-2 max-h-28 space-y-0.5 overflow-y-auto text-[12px] text-muted">
          {[...hist.data].reverse().map((h, i) => (
            <li key={i}>{h.at.slice(0, 10).split("-").reverse().join("/")} · {h.status === "none" ? t("mark removed") : label[h.status as keyof typeof label] ?? h.status}{h.note ? ` — ${h.note}` : ""}</li>))}
        </ul>)}
    </div>
  );
}
