import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

const BFF = import.meta.env.VITE_BFF_URL || "";

type Item = { id: string; title: string; subtitle?: string; score?: number; source_id?: string; snippet?: string };

export default function TemplatesGrid() {
  const [items, setItems] = useState<Item[]>([]);
  const [q, setQ] = useState("modifiche abrogazioni trasparenza rimborsi");
  const [asOf, setAsOf] = useState<string>("");
  const [loading, setLoading] = useState(false);

  const url = useMemo(() => {
    const u = new URL(`${BFF}/emendamenti`, window.location.origin);
    if (q) u.searchParams.set("q", q);
    if (asOf) u.searchParams.set("as_of", asOf);
    return u.toString().replace(window.location.origin, "");
  }, [q, asOf]);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    fetch(url)
      .then((r) => r.json())
      .then((data) => { if (!ignore) setItems(data.items || []); })
      .finally(() => setLoading(false));
    return () => { ignore = true; };
  }, [url]);

  return (
    <div className="space-y-3">
      <div className="flex gap-3 items-end">
        <div className="flex-1">
          <label className="text-sm text-gray-600">Ricerca</label>
          <input className="block w-full border rounded p-2" value={q} onChange={e => setQ(e.target.value)} />
        </div>
        <div>
          <label className="text-sm text-gray-600">as‑of</label>
          <input type="date" className="block border rounded p-2" value={asOf} onChange={e => setAsOf(e.target.value)} />
        </div>
      </div>

      {loading && <div className="text-sm text-gray-500">Caricamento…</div>}

      <div className="grid md:grid-cols-2 gap-4">
        {items.map((it) => (
          <Link key={it.id} to={`/emendamenti/${encodeURIComponent(it.id)}`} className="block border rounded p-4 hover:bg-gray-50">
            <div className="text-sm text-gray-500">{it.source_id}</div>
            <div className="font-medium">{it.title}</div>
            {it.subtitle && <div className="text-sm text-gray-600">{it.subtitle}</div>}
            {it.snippet && <div className="text-sm mt-2 line-clamp-3">{it.snippet}</div>}
            {typeof it.score === "number" && <div className="text-xs text-gray-500 mt-2">score: {it.score.toFixed(2)}</div>}
          </Link>
        ))}
      </div>
    </div>
  );
}
