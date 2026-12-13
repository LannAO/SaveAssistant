import { useEffect, useState } from "react";
import { checkUpdate, installUpdate, openUrl, type UpdateInfo } from "../desktop";
import { t } from "../i18n";

const DISMISSED = "updateDismissed";

/** Offers a newer published version of the desktop app. Silent when offline,
 *  up to date, outside the desktop app, or dismissed for that version. */
export default function UpdateBanner() {
  const [info, setInfo] = useState<UpdateInfo | null>(null);
  const [state, setState] = useState<"idle" | "installing" | "error">("idle");
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    checkUpdate().then((u) => {
      if (u?.available && u.latest && localStorage.getItem(DISMISSED) !== u.latest) setInfo(u);
    }).catch(() => undefined);
  }, []);

  if (!info) return null;
  const later = () => { localStorage.setItem(DISMISSED, info.latest ?? ""); setInfo(null); };
  const install = async () => {
    if (!info.asset_url) return;
    setState("installing"); setErr(null);
    const r = await installUpdate(info.asset_url);
    if (!r.ok) { setState("error"); setErr(r.error ?? ""); }
  };

  return (
    <aside role="status" data-testid="update-banner"
      className="card fixed bottom-6 right-6 z-50 w-[380px] shadow-[0_12px_40px_rgba(0,0,0,0.45)]">
      <div className="label">{t("New version")}</div>
      <p className="mt-1 text-[17px] font-medium tracking-[-0.02em]">
        {t("Save Assistant {latest} is available", { latest: info.latest ?? "" })}
      </p>
      <p className="text-[13px] text-muted">{t("You have version {current}. Your saves are kept.", { current: info.current })}</p>
      {info.notes && (
        <div className="mt-3">
          <button className="btn-ghost no-arrow" onClick={() => setOpen(!open)}>{open ? t("Hide changes") : t("What changed")}</button>
          {open && <Notes text={info.notes} />}
        </div>
      )}
      {state === "installing" && <p className="mt-3 text-[13px] text-muted">{t("Downloading… the app will close and reopen by itself.")}</p>}
      {err && <p className="note note--bad mt-3 text-[13px]" role="alert">{t("The update could not be installed: {error}", { error: err })}</p>}
      <div className="mt-4 flex items-center gap-4">
        {info.can_install
          ? <button className="btn go" disabled={state === "installing"} onClick={install}>{t("Update now")}</button>
          : <button className="btn go" onClick={() => openUrl(info.page)}>{t("Open download page")}</button>}
        <button className="btn-ghost no-arrow" disabled={state === "installing"} onClick={later}>{t("Later")}</button>
      </div>
    </aside>
  );
}

/** Release notes as written in CHANGELOG.md: "- " items and **bold** only. */
function Notes({ text }: { text: string }) {
  const bold = (line: string) => line.split(/\*\*(.+?)\*\*/g).map((part, i) => (i % 2 ? <strong key={i} className="font-medium text-ink">{part}</strong> : part));
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  return (
    <ul className="mt-2 max-h-56 list-disc space-y-1.5 overflow-auto rounded-[8px] bg-raised py-3 pl-8 pr-3 text-[13px] leading-relaxed text-muted">
      {lines.map((l, i) => <li key={i}>{bold(l.replace(/^[-*]\s+/, ""))}</li>)}
    </ul>
  );
}
