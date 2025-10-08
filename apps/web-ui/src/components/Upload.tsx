import React, { useCallback, useState } from "react";

const BFF = import.meta.env.VITE_BFF_URL || "";

export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const onFile = useCallback((f: File | null) => {
    setFile(f);
    setStatus(f ? `Selezionato: ${f.name}` : "");
  }, []);

  async function send() {
    if (!file || busy) return;
    setBusy(true);
    const fd = new FormData(); fd.append("file", file);
    try {
      const res = await fetch(`${BFF}/upload`, { method: "POST", body: fd });
      const data = await res.json();
      setStatus(`Caricato: ${data.url}`);
    } catch (e: any) {
      setStatus(`Errore upload: ${e?.message || e}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="p-4 border rounded-2xl">
      <input type="file" onChange={e => onFile(e.target.files?.[0] ?? null)} />
      <button className="ml-2 px-3 py-1 rounded-xl border" onClick={send} disabled={!file || busy}>{busy ? "…" : "Upload"}</button>
      <div className="mt-2 text-sm">{status}</div>
    </div>
  );
}
