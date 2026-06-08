import { useState, useEffect } from 'react';

interface Props {
  currentStep: string;
  progress: number;
  status?: string;
  stepNames: Record<string, string>;
}

const STEP_ORDER = ['transcribe', 'extract_qa', 'feedback', 'review', 'learning_plan'];

export function ProgressPanel({ currentStep, progress, status, stepNames }: Props) {
  const [elapsed, setElapsed] = useState(0);

  // Elapsed time counter
  useEffect(() => {
    const start = Date.now();
    const timer = setInterval(() => {
      setElapsed(Math.floor((Date.now() - start) / 1000));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const minutes = Math.floor(elapsed / 60);
  const seconds = elapsed % 60;
  const pct = Math.round(progress * 100);

  const currentIdx = STEP_ORDER.indexOf(currentStep);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-700">分析进度</h3>
        <span className="text-sm text-slate-400 tabular-nums">
          ⏱ {minutes}:{seconds.toString().padStart(2, '0')}
        </span>
      </div>

      {/* Progress Bar */}
      <div className="w-full bg-slate-200 rounded-full h-3 mb-2 overflow-hidden">
        <div
          className="h-3 rounded-full transition-all duration-1000 ease-out"
          style={{
            width: `${pct}%`,
            background: 'linear-gradient(90deg, #6366f1, #8b5cf6, #a78bfa)',
          }}
        />
      </div>
      <p className="text-right text-xs text-slate-400 mb-5">{pct}%</p>

      {/* Status message */}
      {status && (
        <div className="bg-indigo-50 border border-indigo-100 rounded-lg px-4 py-2 mb-5 text-sm text-indigo-700 animate-pulse">
          {status}
        </div>
      )}

      {/* Steps */}
      <div className="space-y-3">
        {STEP_ORDER.map((step, i) => {
          const done = i < currentIdx;
          const active = i === currentIdx;
          const pending = i > currentIdx;

          return (
            <div key={step} className="flex items-center gap-3">
              {/* Step indicator */}
              <div className={`
                w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold shrink-0 transition-all duration-500
                ${done ? 'bg-green-500 text-white shadow-md shadow-green-200' : ''}
                ${active ? 'bg-indigo-500 text-white shadow-md shadow-indigo-200 animate-pulse' : ''}
                ${pending ? 'bg-slate-100 text-slate-400 border border-slate-200' : ''}
              `}>
                {done ? '✓' : active ? (
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                ) : i + 1}
              </div>
              {/* Step label */}
              <div className="flex-1">
                <span className={`
                  text-sm transition-colors duration-300
                  ${done ? 'text-green-700' : ''}
                  ${active ? 'text-indigo-700 font-semibold' : ''}
                  ${pending ? 'text-slate-400' : ''}
                `}>
                  {stepNames[step]}
                </span>
              </div>
              {/* Done check or pending */}
              {done && <span className="text-green-400 text-xs">完成</span>}
              {active && <span className="text-indigo-400 text-xs animate-pulse">进行中</span>}
            </div>
          );
        })}
      </div>
    </div>
  );
}
