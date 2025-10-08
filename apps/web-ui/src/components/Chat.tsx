import React, { useEffect, useMemo, useRef, useState } from "react";

type Message = { role: "user" | "assistant"; content: string };

type Props = { asOf?: string };

const BFF = import.meta.env.VITE_BFF_URL || ""; // empty = same origin

export default function Chat({ asOf }: Props) {
  const [q, setQ] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const canSend = useMemo(() => q.trim().length > 0 && !loading, [q, loading]);

  async function ask() {
    if (!canSend) return;
    setLoading(true);
    const userMsg: Message = { role: "user", content: q };
    setMessages((m) => [...m, userMsg, { role: "assistant", content: "" }]);
    setQ("");

    try {
      abortRef.current?.abort();
      const ac = new AbortController();
      abortRef.current = ac;

      const res = await fetch(`${BFF}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: userMsg.content, as_of_date: asOf || undefined }),
        signal: ac.signal,
      });
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let acc = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        acc += decoder.decode(value, { stream: true });
        // Streamed JSONL or plain text – append verbatim for now
        setMessages((m) => {
          const clone = [...m];
          const last = clone[clone.length - 1];
          if (last && last.role === "assistant") {
            last.content = acc;
          }
          return clone;
        });
      }
    } catch (e: any) {
      setMessages((m) => [...m, { role: "assistant", content: `Errore: ${e?.message || e}` }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="flex gap-2 items-end">
        <textarea
          rows={2}
          placeholder="Es. Quali sono gli obblighi dell'Operatore?"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="flex-1 border rounded p-2"
        />
        <button onClick={ask} disabled={!canSend} className="px-4 py-2 rounded bg-black text-white disabled:opacity-50">
          {loading ? "…" : "Chiedi"}
        </button>
      </div>

      <div ref={listRef} className="mt-4 space-y-3 max-h-[60vh] overflow-auto border rounded p-3 bg-white">
        {messages.length === 0 && <div className="text-sm text-gray-500">Nessun messaggio ancora.</div>}
        {messages.map((m, i) => (
          <div key={i} className="whitespace-pre-wrap">
            <div className="text-xs text-gray-500 mb-1">{m.role === "user" ? "Tu" : "Assistente"}</div>
            <div>{m.content || <span className="text-gray-400">(in attesa…)</span>}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
