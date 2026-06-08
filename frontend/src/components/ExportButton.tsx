import { useState } from 'react';

interface Props {
  sessionId: string;
}

export function ExportButton({ sessionId }: Props) {
  const [exporting, setExporting] = useState(false);

  const handleExportMarkdown = async () => {
    setExporting(true);
    try {
      const res = await fetch(`/api/export/${sessionId}?format=md`);
      const data = await res.json();
      if (data.file) {
        alert(`报告已导出到:\n${data.file}`);
      }
    } catch {
      alert('导出失败');
    } finally {
      setExporting(false);
    }
  };

  const handleExportPdf = () => {
    // Open the print-optimized HTML page in a new tab
    // The page auto-triggers the browser's Print dialog → user can "Save as PDF"
    window.open(`/api/print/${sessionId}`, '_blank');
  };

  return (
    <div className="flex gap-2">
      <button
        onClick={handleExportMarkdown}
        disabled={exporting}
        className="px-4 py-2 bg-slate-700 text-white rounded-lg text-sm font-medium hover:bg-slate-800 transition-colors disabled:opacity-50"
      >
        {exporting ? '导出中...' : '📥 导出 Markdown'}
      </button>
      <button
        onClick={handleExportPdf}
        className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
      >
        📄 导出 PDF
      </button>
    </div>
  );
}
