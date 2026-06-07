interface Props {
  currentStep: string;
  progress: number;
  stepNames: Record<string, string>;
}

const STEP_ORDER = ['transcribe', 'extract_qa', 'feedback', 'review', 'learning_plan'];

export function ProgressPanel({ currentStep, progress, stepNames }: Props) {
  const currentIdx = STEP_ORDER.indexOf(currentStep);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6">
      <h3 className="font-semibold text-slate-700 mb-4">Analysis Progress</h3>

      {/* Progress Bar */}
      <div className="w-full bg-slate-200 rounded-full h-2.5 mb-6">
        <div
          className="bg-indigo-600 h-2.5 rounded-full transition-all duration-700"
          style={{ width: `${Math.round(progress * 100)}%` }}
        />
      </div>

      {/* Steps */}
      <div className="space-y-3">
        {STEP_ORDER.map((step, i) => {
          const done = i < currentIdx;
          const active = i === currentIdx;
          const pending = i > currentIdx;

          return (
            <div key={step} className="flex items-center gap-3">
              <div className={`
                w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold shrink-0
                ${done ? 'bg-green-100 text-green-600' : ''}
                ${active ? 'bg-indigo-100 text-indigo-600 animate-pulse' : ''}
                ${pending ? 'bg-slate-100 text-slate-400' : ''}
              `}>
                {done ? '✓' : i + 1}
              </div>
              <span className={`
                text-sm
                ${done ? 'text-green-700' : ''}
                ${active ? 'text-indigo-700 font-medium' : ''}
                ${pending ? 'text-slate-400' : ''}
              `}>
                {stepNames[step]}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
