import React, { useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import RedlineViewer from "./RedlineViewer";

const BFF = import.meta.env.VITE_BFF_URL || "";

type Detail = {
  id: string;
  title?: string;
  base_id?: string;
  amend_id?: string;
  html_url?: string;
  pdf_url?: string;
};

export default function EmendamentoDetail() {
  const { id } = useParams<{ id: string }>();
  const [sp, setSp] = useSearchParams();
  const [asOf, setAsOf] = useState<string>(sp.get("as_of") || "");
  const [detail, setDetail] = useState<Detail | null>(null);
  const [loading, setLoading] = useState(false);

  const url = useMemo(() => {
    const u = new URL(`${BFF}/emendamenti/${id}`, window.location.origin);
    if (asOf) u.searchParams.set("as_of", asOf);
    return u.toString().replace(window.location.origin, "");
  }, [id, asOf]);

  useEffect(() => {
    setLoading(true);
    fetch(url)
      .then((r) => r.json())
      .then((data) => setDetail(data))
      .finally(() => setLoading(false));
  }, [url]);

  function onAsOfChange(v: string) {
    setAsOf(v);
    sp.set("as_of", v);
    setSp(sp, { replace: true });
  }

  if (!id) return <div>Missing id.</div>;

  return (
    <div className="space-y-4">
      <div className="flex items-baseline gap-3">
        <h2 className="text-xl font-semibold">Dettaglio emendamento</h2>
        <div className="text-sm text-gray-500">{id}</div>
      </div>
      {loading && <div className="text-sm text-gray-500">Caricamento…</div>}
      {detail && (
        <>
          {detail.title && <div className="text-lg">{detail.title}</div>}
          <RedlineViewer htmlUrl={detail.html_url} pdfUrl={detail.pdf_url} asOf={asOf} onAsOfChange={onAsOfChange} />
        </>
      )}
    </div>
  );
}
