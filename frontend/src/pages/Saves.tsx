import { useState, type ReactNode } from "react";
import type { Save } from "../App";
import { api } from "../api";
import { Empty, ErrorBox, Loading, errorText, useLoad } from "../components/ui";
import { t } from "../i18n";

export default function Saves({ onSelect, langSwitch, brand }: { onSelect: (s: Save) => void; langSwitch?: ReactNode; brand?: ReactNode }) {
  const { data, error, loading, reload } = useLoad(() => api.get<Save[]>("/saves"), []);
  const [name, setName] = useState("");
  const [club, setClub] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const create = async () => {
    try {
      const s = await api.post<Save>("/saves", { name, club_name: club || null });
      setName(""); setClub(""); reload(); onSelect(s);
    } catch (e) { setErr(errorText(e)); }
  };
  return (
    <div className="min-h-screen">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-8">{brand}{langSwitch}</div>
      </header>
      <div className="page-enter mx-auto max-w-5xl px-8 py-12"><div>
        <h1 className="page-title">{t("Your saves")}</h1>
        <p className="page-sub">{t("Each save keeps its own isolated memory. Choose one or create a new one.")}</p>
        <div className="grid gap-8 lg:grid-cols-[1fr_360px]">
          <section aria-label={t("Your saves")}>
            <Loading loading={loading} /><ErrorBox error={error} />
            {data?.length === 0 && <Empty>{t("No saves yet.")}</Empty>}
            <ul className="grid gap-3">
              {data?.map((s) => (
                <li key={s.id}>
                  <button className="card is-link flex w-full items-center justify-between gap-4 text-left" onClick={() => onSelect(s)}>
                    <span className="min-w-0">
                      <span className="block truncate text-[17px] font-medium">{s.name}</span>
                      <span className="block truncate text-sm text-muted">{s.club_name ?? "\u00a0"}</span>
                    </span>
                    <span className="btn-ghost pointer-events-none shrink-0">{t("Open")}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
          <section className="card h-fit">
            <h2 className="card-title mb-4">{t("New save")}</h2>
            <div className="grid gap-3">
              <label className="grid gap-1.5"><span className="label">{t("Save name")}</span>
                <input className="input" placeholder={t("Save name")} value={name} onChange={(e) => setName(e.target.value)} data-testid="save-name" /></label>
              <label className="grid gap-1.5"><span className="label">{t("Club (optional)")}</span>
                <input className="input" value={club} onChange={(e) => setClub(e.target.value)} /></label>
              <button className="btn mt-1 w-full" disabled={!name.trim()} onClick={create} data-testid="save-create">{t("Create")}</button>
            </div>
            <ErrorBox error={err} />
          </section>
        </div>
      </div></div>
    </div>
  );
}
