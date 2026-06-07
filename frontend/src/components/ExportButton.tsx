import { useState } from 'react';

interface Props {
  sessionId: string;
}

export function ExportButton({ sessionId }: Props) {
  const [exporting, setExporting] = useState(false);

  const handleExport = async (format: 'md' | 'pdf') => {
    setExporting(true);
    try {
      const res = await fetch(`/api/export/${sessionId}?format=${format}`);
      const data = await res.json();
      if (data.file) {
        alert(`Report exported to:\n${data.file}`);
      }
    } catch {
      alert('Export failed');
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="flex gap-2">
      <button
        onClick={() => handleExport('md')}
        disabled={exporting}
        className="px-4 py-2 bg-slate-700 text-white rounded-lg text-sm font-medium hover:bg-slate-800 transition-colors disabled:opacity-50"
      >
        {exporting ? 'Exporting...' : '📥 Export Markdown'}
      </button>
      <button
        onClick={() => handleExport('pdf')}
        disabled={exporting}
        className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors disabled:opacity-50"
      >
        📄 Export PDF
      </button>
    </div>
  );
}
