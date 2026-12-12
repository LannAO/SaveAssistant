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
  return <div className="my-2 rounded-md border border-red-200 bg-red-50 p-2 text-sm text-red-800">{error}</div>;
}

export function Loading({ loading }: { loading: boolean }) {
  return loading ? <div className="text-sm text-slate-500">{t("Loading…")}</div> : null;
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="rounded-md border border-dashed border-slate-300 p-4 text-sm text-slate-500">{children}</div>;
}

export function Card({ title, children, actions }: { title?: string; children: ReactNode; actions?: ReactNode }) {
  return (
    <section className="card mb-4">
      {(title || actions) && (
        <div className="mb-3 flex items-center justify-between">
          {title && <h2 className="text-lg font-semibold">{title}</h2>}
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
  if (v === null || v === undefined) return <span className="text-slate-400" title={t("not available")}>—</span>;
  if (typeof v === "number") return <>{fmtNumber(v, digits)}</>;
  if (typeof v === "boolean") return <>{v ? t("yes") : t("no")}</>;
  if (typeof v === "object") {
    const o = v as Record<string, unknown>;
    if ("min" in o && "max" in o) {
      const f = (x: unknown) => (typeof x === "number" ? fmtNumber(x, digits) : String(x));
      return <span title={t("range as exported")}>{o.min === o.max ? f(o.min) : `${f(o.min)}–${f(o.max)}`}</span>;
    }
    if ("raw" in o) return <>{String(o.raw)}</>;
    return <code className="text-xs">{JSON.stringify(v)}</code>;
  }
  return <>{String(v)}</>;
}

const BAND: Record<string, string> = {
  high: "bg-emerald-100 text-emerald-800",
  moderate: "bg-amber-100 text-amber-800",
  low: "bg-red-100 text-red-800",
  unknown: "bg-slate-100 text-slate-600",
};

export function Badge({ level, children }: { level: string; children?: ReactNode }) {
  return <span className={`rounded px-1.5 py-0.5 text-xs font-medium ${BAND[level] ?? BAND.unknown}`}>{children ?? tv(level)}</span>;
}

export function JsonEditor({ value, onChange, rows = 14 }: { value: string; onChange: (s: string) => void; rows?: number }) {
  let valid = true;
  try { JSON.parse(value); } catch { valid = false; }
  return (
    <div>
      <textarea className={`input w-full font-mono text-xs ${valid ? "" : "border-red-400"}`} rows={rows}
        value={value} onChange={(e) => onChange(e.target.value)} spellCheck={false} />
      {!valid && <div className="text-xs text-red-600">{t("Invalid JSON")}</div>}
    </div>
  );
}

export function Caveats({ items }: { items?: string[] }) {
  if (!items?.length) return null;
  return (
    <ul className="mb-3 list-disc rounded-md bg-amber-50 p-2 pl-6 text-xs text-amber-900">
      {items.map((c) => <li key={c}>{c}</li>)}
    </ul>
  );
}
