import React from "react";

type Props = {
  htmlUrl?: string;
  pdfUrl?: string;
  asOf: string;
  onAsOfChange: (v: string) => void;
};

// Placeholder component for RedlineViewer
export default function RedlineViewer({ htmlUrl, pdfUrl, asOf, onAsOfChange }: Props) {
  return (
    <div className="border rounded-lg p-4 bg-gray-50">
      <h3 className="font-semibold mb-2">Redline Viewer (Placeholder)</h3>
      <div className="flex items-center gap-2 mb-2">
        <label className="text-sm">as-of:</label>
        <input type="date" value={asOf} onChange={(e) => onAsOfChange(e.target.value)} className="border rounded p-1" />
      </div>
      <p>This component will display the redline comparison.</p>
      {htmlUrl && (
        <a href={htmlUrl} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">
          View HTML
        </a>
      )}
      {pdfUrl && (
        <a href={pdfUrl} target="_blank" rel="noopener noreferrer" className="ml-4 text-blue-600 hover:underline">
          View PDF
        </a>
      )}
      {!htmlUrl && !pdfUrl && <p className="text-sm text-gray-500 mt-2">No document URLs provided.</p>}
    </div>
  );
}
