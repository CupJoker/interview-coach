import type { QAPair } from '../types';

interface Props {
  qa: QAPair;
  index: number;
  expanded: boolean;
  onToggle: () => void;
}

const categoryLabels: Record<string, string> = {
  technical: '技术',
  behavioral: '行为',
  background: '背景',
  scenario: '场景',
};

const categoryColors: Record<string, string> = {
  technical: 'bg-blue-50 text-blue-700',
  behavioral: 'bg-purple-50 text-purple-700',
  background: 'bg-amber-50 text-amber-700',
  scenario: 'bg-emerald-50 text-emerald-700',
};

export function QACard({ qa, index, expanded, onToggle }: Props) {
  const fb = qa.feedback;

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* Header */}
      <button
        onClick={onToggle}
        className="w-full px-6 py-4 flex items-center gap-4 text-left hover:bg-slate-50 transition-colors"
      >
        <span className="text-lg font-bold text-slate-300 w-6">Q{index + 1}</span>
        <div className="flex-1 min-w-0">
          <p className="font-medium text-slate-800 truncate">{qa.question}</p>
          <div className="flex items-center gap-2 mt-1">
            <span className={`text-xs px-2 py-0.5 rounded-full ${categoryColors[qa.category] || 'bg-slate-100 text-slate-600'}`}>
              {categoryLabels[qa.category] || qa.category}
            </span>
            {fb && (
              <span className={`text-xs font-bold ${fb.score >= 7 ? 'text-green-600' : fb.score >= 4 ? 'text-amber-600' : 'text-red-600'}`}>
                {fb.score}/10 分
              </span>
            )}
          </div>
        </div>
        <span className="text-slate-400 text-xl">{expanded ? '▾' : '▸'}</span>
      </button>

      {/* Expanded Content */}
      {expanded && (
        <div className="px-6 pb-6 border-t border-slate-100 space-y-4 pt-4">
          {/* Answer */}
          <div>
            <h4 className="text-sm font-semibold text-slate-500 mb-1">你的回答</h4>
            <p className="text-slate-700 text-sm leading-relaxed">{qa.answer}</p>
          </div>

          {/* Feedback */}
          {fb && (
            <>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-green-50 rounded-lg p-3">
                  <h4 className="text-sm font-semibold text-green-700 mb-1">✅ 亮点</h4>
                  <ul className="list-disc list-inside text-sm text-green-800 space-y-1">
                    {fb.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div className="bg-red-50 rounded-lg p-3">
                  <h4 className="text-sm font-semibold text-red-700 mb-1">⚠️ 不足</h4>
                  <ul className="list-disc list-inside text-sm text-red-800 space-y-1">
                    {fb.weaknesses.map((w, i) => <li key={i}>{w}</li>)}
                  </ul>
                </div>
              </div>

              <div className="bg-indigo-50 rounded-lg p-4">
                <h4 className="text-sm font-semibold text-indigo-700 mb-2">💡 参考答案</h4>
                <p className="text-sm text-indigo-900 leading-relaxed">{fb.reference_answer}</p>
              </div>

              <div>
                <h4 className="text-sm font-semibold text-slate-500 mb-2">🔧 改进建议</h4>
                <ul className="list-decimal list-inside text-sm text-slate-700 space-y-1">
                  {fb.improvement_tips.map((tip, i) => <li key={i}>{tip}</li>)}
                </ul>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
