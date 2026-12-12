import { useState } from "react";
import type { Save } from "../App";
import { api } from "../api";
import { Card, Empty, ErrorBox, Loading, errorText, useLoad } from "../components/ui";

export default function Saves({ onSelect }: { onSelect: (s: Save) => void }) {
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
    <div className="mx-auto max-w-2xl p-8">
      <h1 className="mb-1 text-2xl font-bold">Save Assistant</h1>
      <p className="mb-6 text-sm text-slate-600">Each save keeps its own isolated memory. Choose one or create a new one.</p>
      <Card title="Your saves">
        <Loading loading={loading} /><ErrorBox error={error} />
        {data?.length === 0 && <Empty>No saves yet.</Empty>}
        <ul className="divide-y divide-slate-100">
          {data?.map((s) => (
            <li key={s.id} className="flex items-center justify-between py-2">
              <div><div className="font-medium">{s.name}</div><div className="text-sm text-slate-500">{s.club_name}</div></div>
              <button className="btn" onClick={() => onSelect(s)}>Open</button>
            </li>
          ))}
        </ul>
      </Card>
      <Card title="New save">
        <div className="flex flex-wrap gap-2">
          <input className="input flex-1" placeholder="Save name" value={name} onChange={(e) => setName(e.target.value)} />
          <input className="input flex-1" placeholder="Club (optional)" value={club} onChange={(e) => setClub(e.target.value)} />
          <button className="btn" disabled={!name.trim()} onClick={create}>Create</button>
        </div>
        <ErrorBox error={err} />
      </Card>
    </div>
  );
}
