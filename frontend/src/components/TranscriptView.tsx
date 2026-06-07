interface Props {
  transcript: string;
}

export function TranscriptView({ transcript }: Props) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6">
      <h3 className="font-semibold text-slate-700 mb-3">📝 Transcript</h3>
      <div className="max-h-96 overflow-y-auto">
        <p className="text-slate-600 leading-relaxed whitespace-pre-wrap text-sm">
          {transcript}
        </p>
      </div>
    </div>
  );
}
