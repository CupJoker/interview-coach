# 开发日志

## 2026-06-07 — 项目启动

### 环境搭建
- 创建 conda 环境 `interview-coach`（Python 3.12）
- 安装 FFmpeg、Whisper、FastAPI、LangGraph、fpdf2
- 前端：React 18 + Vite + TypeScript + Tailwind CSS

### 架构决策
- **后端**: FastAPI + SSE 流式推送分析进度
- **Agent**: LangGraph StateGraph，5 个节点顺序执行
  - transcribe → extract_qa → feedback → review → learning_plan
- **转写**: Whisper `base` 模型（145MB），Apple MPS 加速
- **LLM**: 百炼平台 API，密钥在后端 `.env` 配置
- **PDF 导出**: fpdf2（放弃 WeasyPrint，避免系统库依赖）

### 已解决问题
- React StrictMode 导致 SSE 双重断开 → 移除 StrictMode
- SSE 超时过短 → 延长至 300s
- Whisper `medium` 下载太慢 → 换成 `base`
- WeasyPrint 需要 GTK/Pango → 换成 fpdf2

### Git
- 仓库: https://github.com/CupJoker/interview-coach
- 分支: `master`
- `.env` 已加入 `.gitignore`

### 后续计划
- Phase 2: 手写 Agent 框架（深入理解 Agent 原理）
- Phase 3: 条件路由、说话人分离、SQLite 持久化

## 2026-06-07（续）— 全面中文化 + 打印 PDF

### 中文化
- 所有 Prompt 模板改为中文指令，强制 LLM 输出中文（JSON key 保持英文兼容前端）
- 前端所有组件标签中文化：上传页、进度条、问答卡片、评估面板、学习计划
- 导出 Markdown 章节标题中文化

### PDF 方案改进
- 新增 🖨️ 打印报告 按钮，利用浏览器原生打印 → 另存为 PDF，完美保留网页排版
- 添加 `@media print` CSS 样式，隐藏按钮、优化打印排版
- 后端 fpdf2 保留作为备选方案

## 2026-06-07（续二）— PDF 导出重构：从 fpdf2 到浏览器打印

### 问题
- fpdf2 生成的 PDF 是纯文本 dump，无卡片、无颜色、无排版
- 网页上的漂亮卡片（评分颜色、优势/不足卡片、圆角边框）在 PDF 中全部丢失

### 解决方案
- 新增 `backend/print_template.py`：用和前端完全一致的 Tailwind CSS class 生成打印专用 HTML 页面
- 新增 `GET /api/print/{session_id}` 路由：返回带完整样式的 HTML
- 修改 `ExportButton.tsx`：点击"导出 PDF" → 打开新标签页 → 自动弹出浏览器打印对话框 → 用户"另存为 PDF"
- 打印 PDF 完美保留网页的卡片式排版、颜色、评分样式
- `@media print` CSS 自动隐藏按钮、优化边距

### 涉及文件
- `backend/print_template.py`（新建）
- `backend/main.py`（新增 /api/print 路由）
- `frontend/src/components/ExportButton.tsx`（PDF 按钮改用 window.open）

## 2026-06-07（续三）— 持久化存储 + 转写精度 + 输出目录

### 持久化存储
- 新增 `backend/session_store.py`：文件 JSON 存储（`data/sessions/{id}.json`）
- 启动时自动加载已有 sessions，重启不丢失
- 线程安全（`threading.Lock`），增量写入
- `main.py` 替换内存 dict 为 `SessionStore` 实例

### 转写精度提升
- 前端 `UploadPage.tsx` 新增 Whisper 模型选择器
  - Tiny / Base / Small / Medium（默认推荐） / Large-v3（最准）
  - 显示模型大小和适用场景
- 上传时 `form.append('whisper_model', selectedModel)` 传给后端
- 后端 `main.py` 接收 `whisper_model` 参数，传入 Agent state → Whisper 转写节点

### 输出目录管理
- `backend/config.py` 新增 `get_output_dir()`（支持 `.env` 的 `OUTPUT_DIR` 配置）
- `GET /api/config` 向前端暴露当前输出目录绝对路径
- 前端 `App.tsx` 结果页顶部展示 `📁 输出目录: /path/to/outputs`
- 所有导出统一使用该目录

### 涉及文件
- `backend/session_store.py`（新建）
- `backend/config.py`（+get_output_dir）
- `backend/main.py`（SessionStore、/api/config、whisper_model）
- `frontend/src/components/UploadPage.tsx`（Whisper 模型选择器）
- `frontend/src/App.tsx`（输出目录展示）

## 2026-06-08 — 转写引擎替换：Whisper → FunASR Paraformer

### 问题
- Whisper 对中文转写精度差，错别字多（如"易鹏"→"一旁"）
- 无标点恢复，输出是连续文字块
- 模型下载极慢（~50KB/s，1.5GB 需数小时）

### 解决
- 替换为阿里 FunASR Paraformer Large（中文专用 ASR）
- 模型：`iic/speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-pytorch`
- 内置 VAD（语音活动检测）+ 标点恢复
- ModelScope 国内下载 ~25MB/s，约 1GB，45 秒完成
- Apple MPS 加速推理

### 效果对比
- 标点：✅ 自动添加，。！等
- 错字率：✅ 大幅降低
- 速度：✅ 实时率约 0.1x（10 秒音频 ≈ 1 秒推理）

### 涉及文件
- `backend/transcriber.py`（重写，Whisper → FunASR）
- `frontend/src/components/UploadPage.tsx`（模型选择器更新为 Paraformer）

## 2026-06-08（续）— 进度面板增强

### 问题
分析过程中进度条体验差——每步之间长时间卡住不动，用户无法感知进度。

### 解决
- **后端 main.py**：在 feedback 节点内逐条推送子进度
  - 每分析完一组 Q&A 就推送 SSE 事件
  - 进度条从 40% 平滑推进到 60%
  - 状态消息如 "正在分析第 3/5 组问答..."
- **前端 ProgressPanel.tsx** 重写：
  - ⏱ 实时耗时计数器
  - 渐变色进度条 + 百分比显示
  - 进行中的步骤有旋转动画 + 脉冲效果
  - 已完成步骤显示绿色 ✓
  - 状态消息区域（蓝色背景 + 脉冲）
- **App.tsx** + **types/index.ts**：新增 `status` 字段传递

### 涉及文件
- `backend/main.py`（feedback 子步骤 SSE 推送）
- `frontend/src/components/ProgressPanel.tsx`（重写）
- `frontend/src/App.tsx`（传递 status）
- `frontend/src/types/index.ts`（SSEEvent 加 status）

## 2026-06-08（续二）— 学习计划升级：技能缺口驱动

### 问题
旧版学习计划太泛（"提升技术能力"、"多看多练"），没有针对面试暴露的具体技能短板来制定。

### 解决
- 重写 `learning_plan_prompt`：
  - 新增 `skill_gap_analysis`：每个弱点 → 缺失技能 → 当前水平 → 目标水平 → 重要性
  - 新增 `learning_path_summary`：整体路线概述
  - 每周新增 `skill_focus`：本周重点提升的具体技能
  - 每天任务要求学习+练习结合，给出具体资源和关键词
  - 检查点要求可衡量标准（如"能独立解释 PagedAttention 机制"）
- 前端新增展示：
  - 🎯 技能缺口分析表（弱点→技能→当前/目标水平→重要性，五列表格）
  - 🗺️ 学习路线总览（渐变背景卡片）
  - 每周显示重点技能标签

### 涉及文件
- `backend/prompts.py`（重写 learning_plan_prompt）
- `frontend/src/types/index.ts`（新增 SkillGap 接口）
- `frontend/src/App.tsx`（新增技能分析+路线总览展示）

## 2026-06-08（续三）— 文本上传 + 转录自动保存

### 改进
- **支持文本文件上传**（`.txt`, `.md`）：上传文本后直接作为转录内容，跳过 Paraformer 转写
  - 前端：文件选择器接受音频和文本，文本文件显示 📄 + "跳过转写"标签
  - 后端：检测文件扩展名，文本文件直接读取 UTF-8 内容作为 transcript
- **转录自动保存**：每次转写完成后，自动保存 `{原文件名}_transcript.md` 到 outputs 目录
  - 下次想重新分析同一段面试，直接上传这个 `.md` 文件即可跳过转写

### 涉及文件
- `backend/main.py`（upload 端点兼容文本文件，_run_analysis 传新字段）
- `backend/graph/state.py`（新增 pre_transcript, original_filename）
- `backend/graph/nodes.py`（transcribe_node 支持文本跳过+自动保存）
- `frontend/src/components/UploadPage.tsx`（文件接受类型+文案+图标）

## 2026-06-08（续四）— 转写加速 + 稳定性修复

### Paraformer MPS 加速
- 切回 `device="mps"`（Apple GPU），CPU 推理太慢（9分钟音频要10+分钟）
- 关闭 `noisereduce` 降噪（Paraformer 自带 VAD，额外降噪浪费1-2分钟）
- 实测：9分钟面试录音，纯转写 55 秒完成

### Session 断点续传
- 每个 Agent 节点完成后立即落盘部分结果（`store.update`）
- uvicorn --reload 重启不会丢失已产生的分析数据
- print/export 路由兼容部分结果

### 文本上传优化
- 文本上传不再重复保存 `_transcript.md`（来源就是文本，没必要）
- 仅音频转写后自动保存
- 后端日志区分 "Using uploaded text, skipping..." vs 正常转写
- 前端进度条区分 "已读取文本内容，跳过转写" vs "音频转写完成"

## 当前架构总结

```
frontend (React + Vite + Tailwind) :5173
    │
    ├── POST /api/upload    → 上传音频/文本
    ├── GET  /api/analyze   → SSE 流式推送分析进度
    ├── GET  /api/print     → 打印页面（浏览器另存PDF）
    ├── GET  /api/export    → 导出 Markdown
    ├── GET  /api/config    → 输出目录等配置
    └── GET  /api/providers → 可用 LLM 平台

backend (FastAPI + LangGraph) :8000
    │
    ├── transcribe  → FunASR Paraformer（MPS） / 文本跳过
    ├── extract_qa  → LLM 提取问答对
    ├── feedback    → LLM 逐条生成专业反馈（实时推送子进度）
    ├── review      → LLM 综合复盘（评分+优势+不足）
    └── learning_plan → LLM 技能缺口分析 + 4周渐进学习计划

存储:
    ├── data/sessions/{id}.json → 持久化（重启不丢失）
    └── outputs/                → 导出的 .md / .pdf / _transcript.md
```

## 2026-06-08（续五）— 并行反馈 + 步骤标签修复

### LLM 调用并行化
- 反馈节点（feedback_node）从串行改为并行：`ThreadPoolExecutor` 同时调用百炼 API
- 原来：N 个问答对 → N 次串行 LLM 调用（每次 5-15s，总计 25-75s）
- 现在：N 个问答对 → 并发调用（总计 ~10s）
- 整体分析耗时从 2-3 分钟降到 1-1.5 分钟

### 步骤标签误导修复
- 文本上传也显示"🎙️ 音频转写中" → 改为中性"📝 转录处理"
- 具体是"已读取文本内容，跳过转写"还是"音频转写完成"由蓝色状态消息区分
- 文本上传确实跳过了转写（已验证 session 数据：pre_transcript 6419 字，audio_path 为空）

### 涉及文件
- `backend/graph/nodes.py`（feedback_node 并行化）
- `backend/main.py`（简化反馈进度推送）
- `frontend/src/App.tsx`（步骤标签中性化）
