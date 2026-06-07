# 🎯 Interview Coach — AI 面试复盘助手

上传面试录音 → AI 自动转写、提取问答、专业反馈、综合复盘、制定学习计划。

## 核心功能

- 🎙️ **语音转写** — Whisper 本地运行，隐私安全，支持中英文混合
- ❓ **问答提取** — LLM 自动识别面试官提问和候选人回答
- 💬 **专业反馈** — 逐题评分、优缺点分析、参考回答、改进建议
- 📊 **综合复盘** — 整体评分、优势总结、薄弱环节定位
- 📖 **学习计划** — 4 周针对性提升方案 + 推荐资源
- 📥 **报告导出** — Markdown / PDF 一键导出

## 技术架构

```
┌──────────────┐     ┌─────────────────────────────────┐
│  React 前端   │────▶│  FastAPI 后端 (LangGraph Agent)  │
│  SSE 实时进度 │     │                                 │
└──────────────┘     └──────┬──────────────────┬───────┘
                            │                  │
                     ┌──────▼──────┐   ┌───────▼──────┐
                     │   Whisper   │   │   LLM API    │
                     │  本地转写    │   │  百炼/OpenAI  │
                     └─────────────┘   └──────────────┘
```

| 层级 | 技术栈 |
|------|--------|
| 前端 | React 18 + Vite + TypeScript + Tailwind CSS |
| 后端 | FastAPI + Python 3.12 |
| Agent | LangGraph StateGraph (5 节点顺序管道) |
| 转写 | OpenAI Whisper (本地 MPS 加速) |
| LLM | 支持 OpenAI / DeepSeek / 硅基流动 / 百炼 |

## 快速开始

### 1. 环境准备

```bash
# 创建 conda 环境
conda create -n interview-coach python=3.12 -y
conda activate interview-coach

# 安装依赖
cd backend
pip install -r requirements.txt

# macOS 还需安装 FFmpeg
brew install ffmpeg

# 前端
cd ../frontend
npm install
```

### 2. 配置 API Key

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入你要用的平台 API Key
# 例如只配置百炼：
#   BAILIAN_API_KEY=sk-xxxxxxxx
```

### 3. 启动

```bash
# 终端 1 — 后端
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# 终端 2 — 前端
cd frontend
npm run dev
```

打开 http://localhost:5173 即可使用。

## 支持的 LLM 平台

| 平台 | 环境变量 | 默认模型 |
|------|---------|---------|
| OpenAI | `OPENAI_API_KEY` | gpt-4o |
| DeepSeek | `DEEPSEEK_API_KEY` | deepseek-chat |
| 硅基流动 | `SILICONFLOW_API_KEY` | Pro/deepseek-ai/DeepSeek-V3 |
| 百炼 | `BAILIAN_API_KEY` | qwen-plus |
| 自定义 | `CUSTOM_LLM_API_KEY` | 手动配置 |

## 项目结构

```
interview-coach/
├── backend/
│   ├── main.py            # FastAPI 路由 + SSE + 会话管理
│   ├── config.py           # API Key 配置
│   ├── audio_utils.py      # 音频预处理
│   ├── transcriber.py      # Whisper 转写
│   ├── prompts.py          # Prompt 模板
│   ├── exporter.py         # Markdown/PDF 导出
│   └── graph/              # LangGraph Agent 工作流
│       ├── state.py        #   状态定义
│       ├── nodes.py        #   5 个节点
│       └── workflow.py     #   图编排
├── frontend/
│   └── src/
│       ├── App.tsx          # 主组件 (含内联 SSE)
│       └── components/      # 6 个 UI 组件
└── outputs/                 # 导出报告
```

## License

MIT © CupJoker
