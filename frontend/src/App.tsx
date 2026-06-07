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
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');

  const [transcript, setTranscript] = useState('');
  const [qaPairs, setQaPairs] = useState<QAPair[]>([]);
  const [review, setReview] = useState<Review | null>(null);
  const [learningPlan, setLearningPlan] = useState<LearningPlan | null>(null);
  const [expandedQA, setExpandedQA] = useState<number | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  const handleUploaded = useCallback((id: string) => {
    console.log("[App] handleUploaded, sessionId:", id);
    setSessionId(id);
    setStep('analyzing');
    setError('');
  }, []);

  // Inline SSE logic - use ssId to avoid closure issues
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
    transcribe: '🎙️ Transcribing audio...',
    extract_qa: '❓ Extracting Q&A pairs...',
    feedback: '💬 Generating professional feedback...',
    review: '📊 Creating overall review...',
    learning_plan: '📖 Building learning plan...',
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🎯</span>
            <div>
              <h1 className="text-xl font-bold text-slate-800">Interview Coach</h1>
              <p className="text-sm text-slate-500">AI-Powered Interview Review Assistant</p>
            </div>
          </div>
          {step === 'results' && (
            <ExportButton sessionId={sessionId!} />
          )}
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        {step === 'upload' && (
          <UploadPage onUploaded={handleUploaded} />
        )}

        {step === 'analyzing' && (
          <div className="space-y-6">
            <ProgressPanel currentStep={analysisStep} progress={progress} stepNames={stepNames} />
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
            {review && <ReviewDashboard review={review} />}
            {qaPairs.length > 0 && (
              <section>
                <h2 className="text-2xl font-bold text-slate-800 mb-4">
                  ❓ Questions & Answers ({qaPairs.length})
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
                <summary className="font-semibold text-slate-700 cursor-pointer">📝 Full Transcript</summary>
                <div className="mt-4"><TranscriptView transcript={transcript} /></div>
              </details>
            )}
            {learningPlan && (
              <section>
                <h2 className="text-2xl font-bold text-slate-800 mb-4">📖 4-Week Learning Plan</h2>
                <div className="space-y-4">
                  <div className="bg-white rounded-xl border border-slate-200 p-6">
                    <h3 className="font-semibold text-indigo-700 mb-2">Focus Areas</h3>
                    <div className="flex flex-wrap gap-2">
                      {learningPlan.focus_areas.map((area, i) => (
                        <span key={i} className="px-3 py-1 bg-indigo-50 text-indigo-700 rounded-full text-sm font-medium">{area}</span>
                      ))}
                    </div>
                  </div>
                  {learningPlan.weekly_plan.map((week) => (
                    <div key={week.week} className="bg-white rounded-xl border border-slate-200 p-6">
                      <h3 className="font-bold text-lg text-slate-800 mb-1">Week {week.week}: {week.theme}</h3>
                      <p className="text-sm text-slate-500 mb-3">{week.goals.join(' · ')}</p>
                      <div className="space-y-2">
                        {week.daily_tasks.map((t, i) => (
                          <div key={i} className="flex gap-3 text-sm">
                            <span className="font-medium text-slate-600 w-20 shrink-0">{t.day}</span>
                            <span className="text-slate-700">{t.task}</span>
                            <span className="text-slate-400 ml-auto">{t.duration_minutes}m</span>
                          </div>
                        ))}
                      </div>
                      <p className="mt-3 text-sm text-green-700 bg-green-50 rounded-lg p-2">✅ Checkpoint: {week.checkpoint}</p>
                    </div>
                  ))}
                </div>
              </section>
            )}
            <div className="flex justify-center"><ExportButton sessionId={sessionId!} /></div>
          </div>
        )}
      </main>
    </div>
  );
}
