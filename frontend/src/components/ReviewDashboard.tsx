import type { Review } from '../types';

interface Props {
  review: Review;
}

const catNames: Record<string, string> = {
  technical: '技术能力',
  behavioral: '行为面试',
  communication: '沟通表达',
  problem_solving: '问题解决',
};

export function ReviewDashboard({ review }: Props) {
  const scoreColor =
    review.overall_score >= 8 ? 'text-green-600' :
    review.overall_score >= 5 ? 'text-amber-600' :
    'text-red-600';

  const scoreBg =
    review.overall_score >= 8 ? 'bg-green-50' :
    review.overall_score >= 5 ? 'bg-amber-50' :
    'bg-red-50';

  const severityLabels: Record<string, string> = {
    high: '严重',
    medium: '中等',
    low: '轻微',
  };

  return (
    <section>
      <h2 className="text-2xl font-bold text-slate-800 mb-4">📊 综合评估</h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        {/* Overall Score */}
        <div className={`${scoreBg} rounded-xl p-6 text-center`}>
          <p className="text-sm font-medium text-slate-500">综合评分</p>
          <p className={`text-5xl font-bold mt-2 ${scoreColor}`}>{review.overall_score}<span className="text-2xl">/10</span></p>
        </div>

        {/* Summary */}
        <div className="md:col-span-2 bg-white rounded-xl border border-slate-200 p-6">
          <p className="text-sm font-medium text-slate-500 mb-2">总体评价</p>
          <p className="text-slate-700 leading-relaxed">{review.summary}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Strengths */}
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-green-700 mb-3">✅ 核心优势</h3>
          <ul className="space-y-2">
            {review.top_strengths.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-slate-700">
                <span className="text-green-500">▸</span> {s}
              </li>
            ))}
          </ul>
        </div>

        {/* Weaknesses */}
        <div className="bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-red-700 mb-3">⚠️ 关键不足</h3>
          <ul className="space-y-3">
            {review.critical_weaknesses.map((w, i) => (
              <li key={i} className="text-sm">
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-0.5 rounded text-xs font-bold ${
                    w.severity === 'high' ? 'bg-red-100 text-red-700' :
                    w.severity === 'medium' ? 'bg-amber-100 text-amber-700' :
                    'bg-blue-100 text-blue-700'
                  }`}>
                    {severityLabels[w.severity] || w.severity}
                  </span>
                  <span className="font-medium text-slate-800">{w.area}</span>
                </div>
                <p className="text-slate-500 mt-1 ml-1">{w.evidence}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Category Scores */}
      {review.category_scores && Object.keys(review.category_scores).length > 0 && (
        <div className="mt-6 bg-white rounded-xl border border-slate-200 p-6">
          <h3 className="font-semibold text-slate-700 mb-4">分类得分</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {Object.entries(review.category_scores).map(([cat, score]) => (
              <div key={cat} className="text-center">
                <p className="text-xs font-medium text-slate-400 mb-1">
                  {catNames[cat] || cat.replace('_', ' ')}
                </p>
                <p className="text-2xl font-bold text-slate-700">{score ?? '-'}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
