import { useState, useRef, useEffect, type DragEvent, type ChangeEvent } from 'react';

interface Props {
  onUploaded: (sessionId: string) => void;
}

interface ProviderConfig {
  value: string;
  label: string;
  defaultModel: string;
  defaultBaseUrl: string;
}

const ALL_PROVIDERS: ProviderConfig[] = [
  {
    value: 'openai',
    label: 'OpenAI',
    defaultModel: 'gpt-4o',
    defaultBaseUrl: 'https://api.openai.com/v1',
  },
  {
    value: 'deepseek',
    label: 'DeepSeek',
    defaultModel: 'deepseek-chat',
    defaultBaseUrl: 'https://api.deepseek.com',
  },
  {
    value: 'siliconflow',
    label: '硅基流动 (SiliconFlow)',
    defaultModel: 'Pro/deepseek-ai/DeepSeek-V3',
    defaultBaseUrl: 'https://api.siliconflow.cn/v1',
  },
  {
    value: 'bailian',
    label: '百炼 (DashScope)',
    defaultModel: 'qwen-plus',
    defaultBaseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
  },
  {
    value: 'custom',
    label: '🛠️ 自定义',
    defaultModel: '',
    defaultBaseUrl: '',
  },
];

export function UploadPage({ onUploaded }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [position, setPosition] = useState('');
  const [company, setCompany] = useState('');
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const [provider, setProvider] = useState('openai');
  const [customModel, setCustomModel] = useState('');
  const [customBaseUrl, setCustomBaseUrl] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Track which providers have keys configured on the backend
  const [configuredProviders, setConfiguredProviders] = useState<string[]>([]);
  const [loadingProviders, setLoadingProviders] = useState(true);

  useEffect(() => {
    fetch('/api/providers')
      .then(r => r.json())
      .then(data => {
        const configured: string[] = data.providers || [];
        setConfiguredProviders(configured);
        // Auto-select first configured provider
        if (configured.length > 0 && !configured.includes(provider)) {
          setProvider(configured[0]);
        }
      })
      .catch(() => setConfiguredProviders([]))
      .finally(() => setLoadingProviders(false));
  }, []);

  const currentProvider = ALL_PROVIDERS.find(p => p.value === provider)!;
  const isConfigured = configuredProviders.includes(provider);

  const handleFile = (f: File | null) => {
    if (f && f.type.startsWith('audio/')) {
      setFile(f);
    }
  };

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    handleFile(e.dataTransfer.files[0]);
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);

    const model = customModel || currentProvider.defaultModel;
    const baseUrl = customBaseUrl || currentProvider.defaultBaseUrl;

    const form = new FormData();
    form.append('file', file);
    form.append('position', position);
    form.append('company', company);
    form.append('llm_provider', provider);
    if (model) form.append('llm_model', model);
    if (baseUrl) form.append('llm_base_url', baseUrl);

    try {
      const res = await fetch('/api/upload', { method: 'POST', body: form });
      if (!res.ok) {
        const err = await res.json();
        alert(err.detail || 'Upload failed');
        setUploading(false);
        return;
      }
      const data = await res.json();
      onUploaded(data.session_id);
      console.log("[UploadPage] onUploaded called with sessionId:", data.session_id);
    } catch {
      alert('Upload failed');
      setUploading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center">
        <h2 className="text-3xl font-bold text-slate-800">Upload Your Interview Recording</h2>
        <p className="mt-2 text-slate-500">Get AI-powered feedback on your interview performance</p>
      </div>

      {/* LLM Provider Selector */}
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-1">
          🤖 LLM Platform
        </label>
        {loadingProviders ? (
          <p className="text-sm text-slate-400">Loading configured providers...</p>
        ) : configuredProviders.length === 0 ? (
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 text-sm text-amber-800">
            ⚠️ No API keys configured on the backend.
            Copy <code className="bg-amber-100 px-1 rounded">backend/.env.example</code> to{' '}
            <code className="bg-amber-100 px-1 rounded">backend/.env</code> and fill in your keys.
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
            {ALL_PROVIDERS.map((p) => {
              const available = configuredProviders.includes(p.value);
              return (
                <button
                  key={p.value}
                  type="button"
                  disabled={!available}
                  onClick={() => setProvider(p.value)}
                  className={`
                    px-3 py-2 rounded-lg text-sm font-medium border transition-all
                    ${!available ? 'opacity-40 cursor-not-allowed border-slate-100 bg-slate-50 text-slate-400' : ''}
                    ${available && provider === p.value
                      ? 'border-indigo-500 bg-indigo-50 text-indigo-700'
                      : ''}
                    ${available && provider !== p.value
                      ? 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
                      : ''}
                  `}
                >
                  {p.label}
                  {!available && ' 🔒'}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Status indicator */}
      {!loadingProviders && isConfigured && (
        <div className="flex items-center gap-2 text-sm text-green-700 bg-green-50 rounded-lg px-4 py-2">
          <span>✅</span>
          <span>Using <strong>{currentProvider.label}</strong> — API key configured on backend</span>
        </div>
      )}

      {/* Job Info */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Position</label>
          <input
            type="text"
            value={position}
            onChange={(e) => setPosition(e.target.value)}
            placeholder="e.g. Frontend Engineer"
            className="w-full px-4 py-2.5 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent outline-none"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Company</label>
          <input
            type="text"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="e.g. ByteDance"
            className="w-full px-4 py-2.5 border border-slate-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent outline-none"
          />
        </div>
      </div>

      {/* Advanced Settings */}
      <button
        type="button"
        onClick={() => setShowAdvanced(!showAdvanced)}
        className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
      >
        {showAdvanced ? '▾ Hide' : '▸ Show'} Advanced Settings
      </button>

      {showAdvanced && (
        <div className="grid grid-cols-2 gap-4 bg-slate-50 rounded-lg p-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Model Name
            </label>
            <input
              type="text"
              value={customModel}
              onChange={(e) => setCustomModel(e.target.value)}
              placeholder={currentProvider.defaultModel || 'e.g. gpt-4o'}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
            />
            <p className="text-xs text-slate-400 mt-1">
              Default: {currentProvider.defaultModel || 'none'}
            </p>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              API Base URL
            </label>
            <input
              type="text"
              value={customBaseUrl}
              onChange={(e) => setCustomBaseUrl(e.target.value)}
              placeholder={currentProvider.defaultBaseUrl || 'https://...'}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
            />
            <p className="text-xs text-slate-400 mt-1">
              Default: {currentProvider.defaultBaseUrl || 'none'}
            </p>
          </div>
        </div>
      )}

      {/* Drop Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`
          border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-all
          ${dragOver ? 'border-indigo-400 bg-indigo-50' : 'border-slate-300 hover:border-indigo-300 hover:bg-slate-50'}
          ${file ? 'bg-green-50 border-green-300' : ''}
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept="audio/*"
          className="hidden"
          onChange={(e: ChangeEvent<HTMLInputElement>) => handleFile(e.target.files?.[0] ?? null)}
        />
        {file ? (
          <div>
            <span className="text-3xl">🎵</span>
            <p className="mt-2 font-semibold text-slate-700">{file.name}</p>
            <p className="text-sm text-slate-500">{(file.size / 1024 / 1024).toFixed(1)} MB</p>
          </div>
        ) : (
          <div>
            <span className="text-4xl">📁</span>
            <p className="mt-3 font-medium text-slate-600">Drag & drop an audio file here</p>
            <p className="text-sm text-slate-400 mt-1">or click to browse (MP3, WAV, M4A, etc.)</p>
          </div>
        )}
      </div>

      {/* Upload Button */}
      <button
        onClick={handleUpload}
        disabled={!file || !isConfigured || uploading}
        className={`
          w-full py-3 rounded-lg font-semibold text-white transition-all
          ${file && isConfigured && !uploading
            ? 'bg-indigo-600 hover:bg-indigo-700 cursor-pointer'
            : 'bg-slate-300 cursor-not-allowed'}
        `}
      >
        {uploading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            Uploading...
          </span>
        ) : !isConfigured ? (
          'Configure API Key on Backend First 🔒'
        ) : (
          'Start Analysis 🚀'
        )}
      </button>
    </div>
  );
}
