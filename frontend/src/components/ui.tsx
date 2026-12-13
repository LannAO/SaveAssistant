import { useCallback, useEffect, useState, type ReactNode } from "react";
import { ApiError } from "../api";
import { locale, t, tv } from "../i18n";

export function useLoad<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    fn()
      .then(setData)
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(reload, [reload]);
  return { data, error, loading, reload, setData };
}

export function errorText(e: unknown): string {
  if (e instanceof ApiError) return `${e.code}: ${e.message}`;
  return e instanceof Error ? e.message : String(e);
}

export function ErrorBox({ error }: { error: string | null }) {
  if (!error) return null;
  return <div className="note note--bad my-3" role="alert">{error}</div>;
}

export function Loading({ loading }: { loading: boolean }) {
  return loading ? <div className="py-2 text-sm text-muted" role="status">{t("Loading…")}</div> : null;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="rounded-[12px] border border-dashed border-line-strong px-5 py-6 text-sm text-muted">{children}</div>;
}

export function Card({ title, children, actions }: { title?: string; children: ReactNode; actions?: ReactNode }) {
  return (
    <section className="card mb-5">
      {(title || actions) && (
        <div className="mb-4 flex min-h-8 items-center justify-between gap-3">
          {title && <h2 className="card-title">{title}</h2>}
          <div className="flex gap-2">{actions}</div>
        </div>
      )}
      {children}
    </section>
  );
}

/** Renders a missing value explicitly — never as 0. */
export function fmtNumber(n: number, digits = 2): string {
  if (Number.isInteger(n)) return Math.abs(n) >= 10000 ? n.toLocaleString(locale()) : String(n);
  return n.toLocaleString(locale(), { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function V({ v, digits = 2 }: { v: unknown; digits?: number }) {
  if (v === null || v === undefined) return <span className="text-faint" title={t("not available")}>—</span>;
  if (typeof v === "number") return <>{fmtNumber(v, digits)}</>;
  if (typeof v === "boolean") return <>{v ? t("yes") : t("no")}</>;
  if (typeof v === "object") {
    const o = v as Record<string, unknown>;
    if ("min" in o && "max" in o) {
      const f = (x: unknown) => (typeof x === "number" ? fmtNumber(x, digits) : String(x));
      return <span title={t("range as exported")}>{o.min === o.max ? f(o.min) : `${f(o.min)}–${f(o.max)}`}</span>;
    }
    if ("raw" in o) return <>{String(o.raw)}</>;
    return <code className="text-[13px]">{JSON.stringify(v)}</code>;
  }
  return <>{String(v)}</>;
}

const BAND: Record<string, string> = {
  high: "text-good",
  moderate: "text-warn",
  low: "text-bad",
  unknown: "text-muted",
};

export function Badge({ level, children }: { level: string; children?: ReactNode }) {
  return <span className={`chip ${BAND[level] ?? BAND.unknown}`}>{children ?? tv(level)}</span>;
}

export function JsonEditor({ value, onChange, rows = 14 }: { value: string; onChange: (s: string) => void; rows?: number }) {
  let valid = true;
  try { JSON.parse(value); } catch { valid = false; }
  return (
    <div>
      <textarea className={`input w-full font-mono text-[13px] ${valid ? "" : "border-bad"}`} rows={rows}
        value={value} onChange={(e) => onChange(e.target.value)} spellCheck={false} />
      {!valid && <div className="text-[13px] text-bad">{t("Invalid JSON")}</div>}
    </div>
  );
}

export function Caveats({ items }: { items?: string[] }) {
  if (!items?.length) return null;
  return (
    <ul className="note mb-4 list-disc space-y-1 pl-8">
      {items.map((c) => <li key={c}>{c}</li>)}
    </ul>
  );
}
