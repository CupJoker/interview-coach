import { useState, useCallback, useEffect, useRef } from 'react';
import type { AppStep, SSEEvent, QAPair, Review, LearningPlan } from './types';
import { UploadPage } from './components/UploadPage';
import { ProgressPanel } from './components/ProgressPanel';
import { TranscriptView } from './components/TranscriptView';
import { QACard } from './components/QACard';
import { ReviewDashboard } from './components/ReviewDashboard';
import { ExportButton } from './components/ExportButton';

export default function App() {
  const [step, setStep] = useState<AppStep>('upload');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [analysisStep, setAnalysisStep] = useState('');
  const [analysisStatus, setAnalysisStatus] = useState('');
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');

  const [transcript, setTranscript] = useState('');
  const [qaPairs, setQaPairs] = useState<QAPair[]>([]);
  const [review, setReview] = useState<Review | null>(null);
  const [learningPlan, setLearningPlan] = useState<LearningPlan | null>(null);
  const [expandedQA, setExpandedQA] = useState<number | null>(null);
  const [outputDir, setOutputDir] = useState('');

  const abortRef = useRef<AbortController | null>(null);

  const handleUploaded = useCallback((id: string) => {
    console.log("[App] handleUploaded, sessionId:", id);
    setSessionId(id);
    setStep('analyzing');
    setError('');
  }, []);

  // Fetch backend config (output dir) on mount
  useEffect(() => {
    fetch('/api/config')
      .then(r => r.json())
      .then(cfg => setOutputDir(cfg.output_dir || ''))
      .catch(() => {});
  }, []);

  useEffect(() => {
    console.log("[App SSE] useEffect, sessionId:", sessionId);
    if (!sessionId) return;

    const controller = new AbortController();
    abortRef.current = controller;

    (async () => {
      try {
        console.log("[App SSE] fetching...");
        const response = await fetch(`/api/analyze/${sessionId}`, {
          signal: controller.signal,
        });
        console.log("[App SSE] status:", response.status);

        if (!response.ok || !response.body) {
          setError(`HTTP ${response.status}`);
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                console.log("[App SSE] event:", data.step || data.message);

                setAnalysisStep(data.step || '');
                if (data.status) setAnalysisStatus(data.status);
                setProgress(data.progress || 0);
                if (data.transcript) setTranscript(data.transcript);
                if (data.qa_pairs) setQaPairs(data.qa_pairs);
                if (data.review) setReview(data.review);
                if (data.learning_plan) setLearningPlan(data.learning_plan);

                if (data.message === 'Analysis complete') {
                  setStep('results');
                  setProgress(1);
                }
              } catch {}
            }
          }
        }
      } catch (err: any) {
        if (err.name !== 'AbortError') {
          console.error("[App SSE] error:", err.message);
          setError(err.message || 'Connection failed');
        }
      }
    })();

    return () => {
      console.log("[App SSE] cleanup");
      controller.abort();
    };
  }, [sessionId]);

  const stepNames: Record<string, string> = {
    transcribe: '📝 转录处理',
    extract_qa: '❓ 提取问答对',
    feedback: '💬 生成专业反馈',
    review: '📊 综合复盘分析',
    learning_plan: '📖 制定学习计划',
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🎯</span>
            <div>
              <h1 className="text-xl font-bold text-slate-800">面试复盘助手</h1>
              <p className="text-sm text-slate-500">AI 驱动的面试录音分析与学习助手</p>
            </div>
          </div>
          <div className="flex gap-2 no-print">
            {step === 'results' && (
              <>
                <button
                  onClick={() => window.print()}
                  className="px-4 py-2 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700 transition-colors"
                >
                  🖨️ 打印报告
                </button>
                <ExportButton sessionId={sessionId!} />
              </>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        {step === 'upload' && (
          <UploadPage onUploaded={handleUploaded} />
        )}

        {step === 'analyzing' && (
          <div className="space-y-6">
            <ProgressPanel currentStep={analysisStep} progress={progress} status={analysisStatus} stepNames={stepNames} />
            {error && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-700">
                ⚠️ {error}
              </div>
            )}
            {transcript && <TranscriptView transcript={transcript} />}
          </div>
        )}

        {step === 'results' && (
          <div className="space-y-8">
            {outputDir && (
              <div className="bg-white border border-slate-200 rounded-lg px-4 py-2 text-sm text-slate-500 flex items-center gap-2">
                📁 输出目录: <code className="bg-slate-100 px-1.5 py-0.5 rounded text-slate-700">{outputDir}</code>
              </div>
            )}
            {review && <ReviewDashboard review={review} />}
            {qaPairs.length > 0 && (
              <section>
                <h2 className="text-2xl font-bold text-slate-800 mb-4">
                  ❓ 问答详情（{qaPairs.length} 组）
                </h2>
                <div className="space-y-4">
                  {qaPairs.map((qa, i) => (
                    <QACard key={i} qa={qa} index={i}
                      expanded={expandedQA === i}
                      onToggle={() => setExpandedQA(expandedQA === i ? null : i)} />
                  ))}
                </div>
              </section>
            )}
            {transcript && (
              <details className="bg-white rounded-xl border border-slate-200 p-4">
                <summary className="font-semibold text-slate-700 cursor-pointer">📝 完整转写文本</summary>
                <div className="mt-4"><TranscriptView transcript={transcript} /></div>
              </details>
            )}
            {learningPlan && (
              <section>
                <h2 className="text-2xl font-bold text-slate-800 mb-4">📖 技能提升学习计划</h2>

                {/* Learning Path Summary */}
                {learningPlan.learning_path_summary && (
                  <div className="bg-gradient-to-r from-indigo-50 to-purple-50 rounded-xl border border-indigo-200 p-6 mb-6">
                    <h3 className="font-semibold text-indigo-700 mb-2">🗺️ 学习路线总览</h3>
                    <p className="text-slate-700 leading-relaxed">{learningPlan.learning_path_summary}</p>
                  </div>
                )}

                {/* Skill Gap Analysis */}
                {learningPlan.skill_gap_analysis && learningPlan.skill_gap_analysis.length > 0 && (
                  <div className="bg-white rounded-xl border border-slate-200 p-6 mb-6">
                    <h3 className="font-semibold text-slate-700 mb-4">🎯 技能缺口分析</h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-slate-200 text-left">
                            <th className="py-2 pr-3 font-medium text-slate-500">面试暴露的弱点</th>
                            <th className="py-2 pr-3 font-medium text-slate-500">缺失的技能</th>
                            <th className="py-2 pr-3 font-medium text-slate-500">当前</th>
                            <th className="py-2 pr-3 font-medium text-slate-500">目标</th>
                            <th className="py-2 font-medium text-slate-500">重要性</th>
                          </tr>
                        </thead>
                        <tbody>
                          {learningPlan.skill_gap_analysis.map((gap, i) => (
                            <tr key={i} className="border-b border-slate-100">
                              <td className="py-2 pr-3 text-slate-700">{gap.weakness}</td>
                              <td className="py-2 pr-3 font-medium text-indigo-700">{gap.missing_skill}</td>
                              <td className="py-2 pr-3">
                                <span className="px-2 py-0.5 bg-slate-100 text-slate-600 rounded text-xs">{gap.current_level}</span>
                              </td>
                              <td className="py-2 pr-3">
                                <span className="px-2 py-0.5 bg-green-50 text-green-700 rounded text-xs">{gap.target_level}</span>
                              </td>
                              <td className="py-2 text-slate-600 text-xs">{gap.importance}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Focus Areas */}
                <div className="space-y-4">
                  <div className="bg-white rounded-xl border border-slate-200 p-6">
                    <h3 className="font-semibold text-indigo-700 mb-2">重点领域</h3>
                    <div className="flex flex-wrap gap-2">
                      {learningPlan.focus_areas.map((area, i) => (
                        <span key={i} className="px-3 py-1 bg-indigo-50 text-indigo-700 rounded-full text-sm font-medium">{area}</span>
                      ))}
                    </div>
                  </div>
                  {learningPlan.weekly_plan.map((week) => (
                    <div key={week.week} className="bg-white rounded-xl border border-slate-200 p-6">
                      <h3 className="font-bold text-lg text-slate-800 mb-1">第{week.week}周: {week.theme}</h3>
                      {week.skill_focus && (
                        <p className="text-sm text-indigo-600 font-medium mb-2">🎯 重点技能: {week.skill_focus}</p>
                      )}
                      <p className="text-sm text-slate-500 mb-3">{week.goals.join(' · ')}</p>
                      <div className="space-y-2">
                        {week.daily_tasks.map((t, i) => (
                          <div key={i} className="flex gap-3 text-sm">
                            <span className="font-medium text-slate-600 w-20 shrink-0">{t.day}</span>
                            <span className="text-slate-700">{t.task}</span>
                            <span className="text-slate-400 ml-auto">{t.duration_minutes}分钟</span>
                          </div>
                        ))}
                      </div>
                      <p className="mt-3 text-sm text-green-700 bg-green-50 rounded-lg p-2">✅ 检查点: {week.checkpoint}</p>
                    </div>
                  ))}
                </div>
              </section>
            )}
            <div className="flex justify-center gap-3 no-print">
              <button
                onClick={() => window.print()}
                className="px-6 py-3 bg-emerald-600 text-white rounded-lg font-medium hover:bg-emerald-700 transition-colors"
              >
                🖨️ 打印报告（可保存为 PDF）
              </button>
              <ExportButton sessionId={sessionId!} />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
