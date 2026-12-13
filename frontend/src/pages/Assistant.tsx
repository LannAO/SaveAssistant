import { useEffect, useState } from "react";
import type { Nav } from "../App";
import { api } from "../api";
import { Card, ErrorBox, errorText, useLoad } from "../components/ui";
import { t, tv } from "../i18n";

export default function Assistant({ saveId }: { saveId: string; nav: Nav }) {
  const health = useLoad(() => api.get<any>("/health"), []);
  const convs = useLoad(() => api.get<any[]>(`/saves/${saveId}/conversations`), [saveId]);
  const [conv, setConv] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [last, setLast] = useState<any>(null);

  useEffect(() => {
    if (conv) api.get<any>(`/saves/${saveId}/conversations/${conv}`).then((c) => setMessages(c.messages)).catch((e) => setErr(errorText(e)));
  }, [conv, saveId]);

  const send = async () => {
    setBusy(true); setErr(null);
    try {
      let id = conv;
      if (!id) { id = (await api.post<any>(`/saves/${saveId}/conversations`, { title: text.slice(0, 60) })).id; setConv(id); convs.reload(); }
      const r = await api.post<any>(`/saves/${saveId}/conversations/${id}/messages`, { text });
      setLast(r); setText("");
      setMessages((await api.get<any>(`/saves/${saveId}/conversations/${id}`)).messages);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };

  return (
    <div className="grid gap-4 md:grid-cols-[14rem_1fr]">
      <div>
        <button className="btn mb-2 w-full" onClick={() => { setConv(null); setMessages([]); setLast(null); }}>{t("New conversation")}</button>
        {convs.data?.map((c) => <button key={c.id} className={`mb-1 block w-full truncate rounded px-2 py-1 text-left text-sm ${c.id === conv ? "bg-raised" : "hover:bg-raised"}`} onClick={() => setConv(c.id)}>{c.title ?? c.id.slice(0, 8)}</button>)}
      </div>
      <div>
        <h1 className="page-title">{t("Sporting Director")}</h1>
        <p className="page-sub">{t("Answers come from the save's data through audited tools. It advises; you decide and act in the game.")}</p>
        {health.data && !health.data.assistant_configured && (
          <div className="note mb-4">{t("No AI provider configured on the server (set SAVE_ASSISTANT_AI_PROVIDER=anthropic and credentials). Every other page works without it.")}</div>
        )}
        <Card>
          <div className="space-y-3">
            {messages.map((m) => (
              <div key={m.seq} className={m.role === "user" ? "text-right" : ""}>
                {m.blocks.map((b: any, i: number) => b.type === "text" ? (
                  <div key={i} className={`inline-block max-w-3xl whitespace-pre-wrap rounded-[12px] px-4 py-2.5 text-left text-[15px] leading-relaxed ${m.role === "user" ? "bg-accent text-accent-ink" : "border border-line bg-raised"}`}>{b.text}</div>
                ) : (
                  <div key={i} className="font-mono text-[13px] text-muted">⚙ {b.name} {Object.keys(b.input ?? {}).length ? JSON.stringify(b.input) : ""}</div>
                ))}
                {m.validation?.unverified_numbers?.length > 0 && (
                  <div className="mt-1 text-[13px] text-warn">⚠ {t("Numbers not found in any tool result: {list} — treat with caution.", { list: m.validation.unverified_numbers.join(", ") })}</div>
                )}
              </div>
            ))}
            {messages.length === 0 && <div className="text-sm text-muted">{t("Ask about your squad, a player, a tactical problem, recruitment or a decision. You can also tell it about your plans and past decisions.")}</div>}
          </div>
          <div className="mt-4 flex gap-2">
            <textarea className="input flex-1" rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder={t("Message the Sporting Director…")}
              onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && text.trim()) send(); }} />
            <button className="btn" disabled={busy || !text.trim()} onClick={send}>{busy ? t("Thinking…") : t("Send")}</button>
          </div>
          <ErrorBox error={err} />
          {last && <div className="mt-2 text-[13px] text-muted">{t("{n} tool call(s) · status {status}", { n: last.validation.tool_calls, status: tv(last.validation.status) })}</div>}
        </Card>
      </div>
    </div>
  );
}
