import React, { useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import Chat from "./components/Chat";
import Upload from "./components/Upload";
import TemplatesGrid from "./components/TemplatesGrid";
import EmendamentoDetail from "./components/EmendamentoDetail";

export default function App() {
  const [asOf, setAsOf] = useState<string>("");

  return (
    <BrowserRouter>
      <div className="max-w-5xl mx-auto p-6 font-[Inter,system-ui]">
        <header className="flex items-center gap-6 mb-6">
          <h1 className="text-2xl font-bold">mcp Graph‑RAG</h1>
          <nav className="flex gap-4 text-sm">
            <Link to="/">Chat</Link>
            <Link to="/emendamenti">Emendamenti</Link>
            <Link to="/upload">Upload</Link>
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <label className="text-sm text-gray-600">as‑of</label>
            <input type="date" value={asOf} onChange={(e) => setAsOf(e.target.value)} className="border rounded p-1" />
          </div>
        </header>

        <Routes>
          <Route path="/" element={<Chat asOf={asOf} />} />
          <Route path="/upload" element={<Upload />} />
          <Route path="/emendamenti" element={<TemplatesGrid />} />
          <Route path="/emendamenti/:id" element={<EmendamentoDetail />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
