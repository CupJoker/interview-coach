"""
Prompt templates for the interview coach agent.
All output MUST be in Chinese (Simplified Chinese / 简体中文).
JSON field names remain in English for frontend compatibility,
but all text VALUES must be in Chinese.
"""

# ── Global language instruction ────────────────────────────────────

LANG_RULE = """
⚠️ CRITICAL LANGUAGE RULE:
- ALL text values in your JSON output MUST be in Simplified Chinese (简体中文).
- Do NOT output English. The user is a Chinese speaker.
- JSON field names (keys) must remain in English as given.
- All string values: questions, answers, feedback, summaries, plans, tips, resource names — EVERYTHING in Chinese.
"""


def extract_qa_prompt(transcript: str, position: str = "", company: str = "") -> tuple[str, str]:
    system = f"""你是一位专业的面试分析师。你的任务是从面试转录文本中提取所有问答对。

{LANG_RULE}

规则：
1. 识别面试官提出的每一个问题以及应聘者的对应回答。
2. 如果应聘者的回答跨越了转录文本的多个段落，请将它们合并。
3. 忽略寒暄、问候和非面试对话。
4. 仅输出合法的 JSON —— 不要 markdown，不要注释。

输出格式：
{{
  "qa_pairs": [
    {{
      "id": 1,
      "question": "面试官的原问题（翻译为中文）",
      "answer": "应聘者的完整回答",
      "category": "technical|behavioral|background|scenario|other"
    }}
  ]
}}"""
    
    context = f"应聘职位: {position or '未指定'}\n公司: {company or '未指定'}"
    user = f"面试背景:\n{context}\n\n转录文本:\n{transcript}\n\n请提取所有问答对，以 JSON 格式输出。"
    
    return system, user


def feedback_prompt(question: str, answer: str, position: str = "") -> tuple[str, str]:
    system = f"""你是一位资深职业教练和技术面试官。针对面试问题和应聘者的回答，提供专业、可操作的反馈。

{LANG_RULE}

请按以下 JSON 格式输出：
{{
  "score": <1-10 整数，打分>,
  "strengths": ["亮点1（中文）", "亮点2（中文）"],
  "weaknesses": ["不足1（中文）", "不足2（中文）"],
  "reference_answer": "针对这个问题的优秀回答范例（中文）",
  "improvement_tips": ["改进建议1（中文）", "改进建议2（中文）"]
}}

评分标准：清晰度、深度、相关性、结构。诚实但富有建设性。"""
    
    context = f"应聘职位: {position or '通用'}"
    user = f"{context}\n\n面试官问题:\n{question}\n\n应聘者回答:\n{answer}\n\n请给出详细反馈，以 JSON 格式输出。"
    
    return system, user


def review_prompt(all_feedback: str, position: str = "", company: str = "") -> tuple[str, str]:
    system = f"""你是一位资深面试教练，正在进行全面的面试复盘。分析所有问答的反馈，识别模式、整体优势和关键弱点。

{LANG_RULE}

以 JSON 格式输出：
{{
  "overall_score": <1-10>,
  "summary": "2-3句总体评价（中文）",
  "top_strengths": ["优势1（中文）", "优势2（中文）", "优势3（中文）"],
  "critical_weaknesses": [
    {{
      "area": "弱点类别（中文）",
      "severity": "high|medium|low",
      "evidence": "哪些问题体现了这个弱点（中文）"
    }}
  ],
  "category_scores": {{
    "technical": <1-10 或 null>,
    "behavioral": <1-10 或 null>,
    "communication": <1-10>,
    "problem_solving": <1-10>
  }}
}}"""
    
    context = f"应聘职位: {position or '未指定'}\n公司: {company or '未指定'}"
    user = f"{context}\n\n所有问答的反馈:\n{all_feedback}\n\n请给出全面的复盘分析，以 JSON 格式输出。"
    
    return system, user


def learning_plan_prompt(weaknesses: str, position: str = "") -> tuple[str, str]:
    system = f"""你是一位资深技术导师和学习路径设计师。你的任务是根据面试中暴露的**专业技能短板**，制定一份可执行、循序渐进的技能提升计划。

{LANG_RULE}

## 核心要求

1. **技能缺口映射**：分析每个弱点背后的具体技能缺失，量化技能等级（入门/熟练/精通）
2. **渐进路线**：从基础→进阶→实战，每周围绕一个主题递进
3. **具体内容**：明确要学什么、怎么学、学到什么程度算合格
4. **实战导向**：每天的任务应该包含学习+练习，不是纯阅读
5. **可衡量**：每个检查点要有明确的完成标准

## 输出 JSON 格式

{{
  "skill_gap_analysis": [
    {{
      "weakness": "面试中暴露的弱点（中文）",
      "missing_skill": "缺失的具体技能名称（中文）",
      "current_level": "当前水平（入门/了解/熟练）",
      "target_level": "目标水平（熟练/精通）",
      "importance": "为什么这个技能对该职位重要（中文）"
    }}
  ],
  "focus_areas": ["重点学习领域1", "重点学习领域2"],
  "weekly_plan": [
    {{
      "week": 1,
      "theme": "本周学习主题（中文，如：大模型推理优化基础）",
      "skill_focus": "本周重点提升的技能（中文）",
      "goals": ["具体学习目标1", "具体学习目标2"],
      "daily_tasks": [
        {{
          "day": "周一",
          "task": "具体学习+练习任务（中文，如：阅读 vLLM 论文第3章，理解 PagedAttention 原理，并用 Jupyter 复现关键代码）",
          "duration_minutes": 90,
          "resources": ["具体资源名称或搜索关键词"]
        }}
      ],
      "checkpoint": "本周完成标准（中文，如：能独立解释 PagedAttention 的 KV Cache 管理机制，能用 vLLM 部署一个模型并压测）"
    }}
  ],
  "learning_path_summary": "整体学习路线说明（中文，200字以内，说清楚从哪开始→经过什么→达到什么水平）",
  "recommended_resources": [
    {{
      "title": "资源名称（中文）",
      "type": "book|course|paper|website|video|github",
      "url": "可选链接",
      "why": "为什么推荐这个资源（与该职位的关联，中文）"
    }}
  ]
}}

## 技能与职位关联示例
- 如果应聘"大模型推理工程师"但回答中暴露"不清楚 vLLM 的 Continuous Batching 原理"→ 学习计划应包含推理引擎原理、调度策略、显存管理等
- 如果应聘"前端工程师"但回答中暴露"不清楚 React Fiber 架构"→ 学习计划应包含 React 内部原理、性能优化、源码阅读
- 如果是通用弱点（如表达不清晰）→ 也要给出具体训练方法（STAR 法则练习、录音自检等）

请用中文输出所有字符串值，JSON key 保持英文。"""

    user = f"应聘职位: {position or '未指定'}\n\n面试中识别到的专业能力弱点:\n{weaknesses}\n\n请制定一份详细的技能提升学习计划，以 JSON 格式输出。"

    return system, user
