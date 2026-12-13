// Football-specific display pieces: stars, 1-20 attributes, positions,
// money, ability bars, player avatar. Missing values always render as "—".
import { Star, StarHalf } from "lucide-react";
import type { ReactNode } from "react";
import { locale, t } from "../i18n";

export const Dash = () => <span className="text-faint" title={t("not available")}>—</span>;

/** 0.5–5 staff stars, as exported. */
export function Stars({ value, size = 15 }: { value: number | null | undefined; size?: number }) {
  if (value === null || value === undefined) return <Dash />;
  const full = Math.floor(value);
  const half = value - full >= 0.5;
  return (
    <span className="inline-flex items-center gap-px align-[-2px]" title={t("{n} stars", { n: String(value).replace(".", locale().startsWith("pt") ? "," : ".") })}
      aria-label={t("{n} stars", { n: String(value) })}>
      {Array.from({ length: 5 }, (_, i) => {
        if (i < full) return <Star key={i} size={size} className="fill-gold text-gold" strokeWidth={1.5} />;
        if (i === full && half) return (
          <span key={i} className="relative inline-flex">
            <Star size={size} className="text-line-strong" strokeWidth={1.5} />
            <StarHalf size={size} className="absolute inset-0 fill-gold text-gold" strokeWidth={1.5} />
          </span>);
        return <Star key={i} size={size} className="text-line-strong" strokeWidth={1.5} />;
      })}
    </span>
  );
}

export function attrTone(v: number): string {
  if (v >= 16) return "var(--color-a5)";
  if (v >= 13) return "var(--color-a4)";
  if (v >= 10) return "var(--color-a3)";
  if (v >= 6) return "var(--color-a2)";
  return "var(--color-a1)";
}

/** One FM attribute value (1–20) as a coloured tile. */
export function Attr({ value }: { value: unknown }) {
  if (typeof value !== "number") return <Dash />;
  return (
    <span className="inline-flex h-6 min-w-7 items-center justify-center rounded-[6px] px-1 font-mono text-[13px] font-semibold"
      style={{ color: attrTone(value), background: `color-mix(in oklab, ${attrTone(value)} 14%, transparent)` }}>{value}</span>
  );
}

const GROUP_PT: Record<string, string> = {
  GK: "GR", CB: "ZAG", FB: "LAT", WB: "ALA", DM: "VOL", CM: "MC", WM: "ME/MD", AM: "MEI", W: "PON", ST: "ATA",
};
const GROUP_TONE: Record<string, string> = {
  GK: "#f0c060", CB: "#5ab9fc", FB: "#5ab9fc", WB: "#5ab9fc", DM: "#5fd4a0", CM: "#5fd4a0", WM: "#5fd4a0",
  AM: "#c79bff", W: "#ff9f7a", ST: "#ff8a8a",
};

export function groupShort(g: string) { return GROUP_PT[g] ?? g; }

/** Position groups as small coloured tags (defence blue, midfield green, attack warm). */
export function PosChips({ groups, raw, max }: { groups: string[]; raw?: string | null; max?: number }) {
  if (!groups.length) return raw ? <span className="text-[13px] text-muted">{raw}</span> : <Dash />;
  const shown = max ? groups.slice(0, max) : groups;
  return (
    <span className={`inline-flex gap-1 ${max ? "flex-nowrap" : "flex-wrap"}`} title={raw ?? ""}>
      {shown.map((g) => (
        <span key={g} className="rounded-[5px] px-1.5 py-px font-mono text-[12px] font-semibold tracking-wide"
          style={{ color: GROUP_TONE[g] ?? "inherit", background: `color-mix(in oklab, ${GROUP_TONE[g] ?? "#8891a1"} 15%, transparent)` }}>
          {groupShort(g)}
        </span>
      ))}
      {shown.length < groups.length && <span className="px-0.5 font-mono text-[12px] text-muted">+{groups.length - shown.length}</span>}
    </span>
  );
}

/** Euro amounts the way FM shows them: 950 mil €, 3,5 M €. */
export function money(n: number): string {
  const loc = locale();
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toLocaleString(loc, { maximumFractionDigits: 2 })} M €`;
  if (Math.abs(n) >= 1_000) return `${(n / 1_000).toLocaleString(loc, { maximumFractionDigits: 1 })} mil €`;
  return `${n.toLocaleString(loc)} €`;
}

export function Money({ v, suffix }: { v: unknown; suffix?: string }) {
  if (v === null || v === undefined) return <Dash />;
  if (typeof v === "number") return <span className="whitespace-nowrap">{money(v)}{suffix}</span>;
  const o = v as { min?: number; max?: number };
  if (typeof o.min !== "number" || typeof o.max !== "number") return <Dash />;
  return (
    <span className="whitespace-nowrap" title={t("range as exported")}>
      {o.min === o.max ? money(o.min) : <>{money(o.min).replace(/ (M|mil) €$/, o.max >= 1e6 === o.min >= 1e6 ? "" : " $1 €")}–{money(o.max)}</>}{suffix}
    </span>
  );
}

/** Upper end of a money value, for sorting and filtering. */
export function moneyMax(v: unknown): number | null {
  if (typeof v === "number") return v;
  if (v && typeof v === "object" && typeof (v as any).max === "number") return (v as any).max;
  return null;
}

/** Current/potential ability (FM's 1–200 scale) as two stacked bars. */
export function AbilityBar({ ca, pa }: { ca: unknown; pa: unknown }) {
  if (typeof ca !== "number" && typeof pa !== "number") return <Dash />;
  const pct = (x: unknown) => (typeof x === "number" ? Math.max(0, Math.min(100, x / 2)) : 0);
  return (
    <span className="inline-flex items-center gap-2" title={t("Current ability {ca} · potential {pa} (scale 1–200)", { ca: String(ca ?? "—"), pa: String(pa ?? "—") })}>
      <span className="relative h-1.5 w-20 overflow-hidden rounded-full bg-raised">
        <span className="absolute inset-y-0 left-0 rounded-full bg-accent/30" style={{ width: `${pct(pa)}%` }} />
        <span className="absolute inset-y-0 left-0 rounded-full bg-accent" style={{ width: `${pct(ca)}%` }} />
      </span>
      <span className="font-mono text-[13px] text-muted">{typeof ca === "number" ? ca : "—"}<span className="text-faint">/{typeof pa === "number" ? pa : "—"}</span></span>
    </span>
  );
}

const AVATAR_TONES = ["#5ab9fc", "#5fd4a0", "#f0c060", "#c79bff", "#ff9f7a", "#7ad3f0"];

export function Avatar({ name, size = 32 }: { name: string; size?: number }) {
  const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  const tone = AVATAR_TONES[[...name].reduce((a, c) => a + c.charCodeAt(0), 0) % AVATAR_TONES.length];
  return (
    <span className="inline-flex shrink-0 items-center justify-center rounded-full font-semibold"
      style={{ width: size, height: size, fontSize: size * 0.38, color: tone, background: `color-mix(in oklab, ${tone} 16%, transparent)` }}>
      {initials}
    </span>
  );
}

/** A small labelled figure for profile headers. */
export function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <div className="text-[13px] text-muted">{label}</div>
      <div className="mt-0.5 truncate text-[15px]">{children}</div>
    </div>
  );
}

// FM attribute groups (canonical attr.* names used by the shipped mappings).
export const ATTR_GROUPS: [string, string[]][] = [
  ["Technical", ["corners", "crossing", "dribbling", "finishing", "first_touch", "free_kick_taking", "heading", "long_shots", "long_throws", "marking", "passing", "penalty_taking", "tackling", "technique"]],
  ["Mental", ["aggression", "anticipation", "bravery", "composure", "concentration", "decisions", "determination", "flair", "leadership", "off_the_ball", "positioning", "teamwork", "vision", "work_rate"]],
  ["Physical", ["acceleration", "agility", "balance", "jumping_reach", "natural_fitness", "pace", "stamina", "strength"]],
  ["Goalkeeping", ["aerial_reach", "command_of_area", "communication", "eccentricity", "handling", "kicking", "one_on_ones", "punching", "reflexes", "rushing_out", "throwing"]],
  ["Hidden", ["adaptability", "ambition", "consistency", "controversy", "dirtiness", "important_matches", "injury_proneness", "loyalty", "pressure", "professionalism", "sportsmanship", "temperament", "versatility"]],
];

/** Label of a canonical field: the column name from the user's own export when known. */
export function fieldLabel(labels: Record<string, string> | null | undefined, field: string): string {
  return labels?.[field] ?? field.replace(/^(attr|stat|info)\./, "").replace(/_/g, " ");
}
