import { useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import { Card, ErrorBox, JsonEditor, errorText } from "./ui";

/** Edit a versioned document. Saving always creates a new version. */
export function DocEditor({ saveId, kind, name = "default", title, template, help, onSaved }:
  { saveId: string; kind: string; name?: string; title: string; template: object; help?: string; onSaved?: () => void }) {
  const [text, setText] = useState(JSON.stringify(template, null, 2));
  const [current, setCurrent] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [reason, setReason] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const load = () => {
    api.get(`/saves/${saveId}/documents/${kind}/${name}`)
      .then((d) => { setCurrent(d); setText(JSON.stringify(d.body, null, 2)); })
      .catch(() => { setCurrent(null); setText(JSON.stringify(template, null, 2)); });
    api.get<any[]>(`/saves/${saveId}/documents/${kind}/${name}/history`).then(setHistory).catch(() => setHistory([]));
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(load, [saveId, kind, name]);
  const save = async () => {
    try {
      setErr(null);
      await api.post(`/saves/${saveId}/documents/${kind}/${name}`, { body: JSON.parse(text), change_reason: reason || null });
      setReason(""); load(); onSaved?.();
    } catch (e) { setErr(errorText(e)); }
  };
  return (
    <Card title={title} actions={<span className="text-[13px] text-muted">{current ? t("current v{version}", { version: current.version }) : t("not recorded")}</span>}>
      {help && <p className="mb-2 text-[13px] text-muted">{help}</p>}
      <JsonEditor value={text} onChange={setText} />
      <div className="mt-2 flex gap-2">
        <input className="input flex-1" placeholder={t("Reason for change (optional)")} value={reason} onChange={(e) => setReason(e.target.value)} />
        <button className="btn" onClick={save}>{t("Save as new version")}</button>
      </div>
      <ErrorBox error={err} />
      {history.length > 1 && (
        <details className="mt-2 text-[13px]"><summary>{t("History ({count} versions — previous versions are kept)", { count: history.length })}</summary>
          {history.map((h) => <div key={h.id}>v{h.version} · {h.created_at.slice(0, 16)} · {h.change_reason ?? "—"}</div>)}
        </details>
      )}
    </Card>
  );
}
