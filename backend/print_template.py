"""
Generate a print-optimized HTML page that mirrors the frontend web layout.
Uses Tailwind CSS CDN to preserve the same beautiful design when printing to PDF.
"""

from datetime import datetime


def generate_print_html(results: dict) -> str:
    """Build a complete, ready-to-print HTML page from analysis results."""

    transcript = results.get("transcript", "")
    qa_pairs = results.get("qa_pairs", [])
    review = results.get("review", {})
    learning_plan = results.get("learning_plan", {})
    position = results.get("position", "未指定")
    company = results.get("company", "未指定")

    # ── Review Dashboard ──────────────────────────────────────────
    overall_score = review.get("overall_score", 0)
    if overall_score >= 8:
        score_color = "text-green-600"
        score_bg = "bg-green-50"
    elif overall_score >= 5:
        score_color = "text-amber-600"
        score_bg = "bg-amber-50"
    else:
        score_color = "text-red-600"
        score_bg = "bg-red-50"

    severity_labels = {"high": "严重", "medium": "中等", "low": "轻微"}
    severity_styles = {
        "high": "bg-red-100 text-red-700",
        "medium": "bg-amber-100 text-amber-700",
        "low": "bg-blue-100 text-blue-700",
    }

    cat_names = {
        "technical": "技术能力",
        "behavioral": "行为面试",
        "communication": "沟通表达",
        "problem_solving": "问题解决",
    }

    # ── Build strengths list ──────────────────────────────────────
    strengths_html = ""
    for s in review.get("top_strengths", []):
        strengths_html += f'<li class="flex gap-2 text-sm text-slate-700"><span class="text-green-500">▸</span> {_escape(s)}</li>'

    # ── Build weaknesses list ─────────────────────────────────────
    weaknesses_html = ""
    for w in review.get("critical_weaknesses", []):
        sev = w.get("severity", "low")
        sev_style = severity_styles.get(sev, severity_styles["low"])
        sev_label = severity_labels.get(sev, sev)
        weaknesses_html += f'''
        <li class="text-sm">
          <div class="flex items-center gap-2">
            <span class="px-2 py-0.5 rounded text-xs font-bold {sev_style}">{sev_label}</span>
            <span class="font-medium text-slate-800">{_escape(w.get("area", ""))}</span>
          </div>
          <p class="text-slate-500 mt-1 ml-1">{_escape(w.get("evidence", ""))}</p>
        </li>'''

    # ── Build category scores ─────────────────────────────────────
    cat_scores_html = ""
    cat_scores = review.get("category_scores", {})
    if cat_scores:
        for cat, score in cat_scores.items():
            label = cat_names.get(cat, cat.replace("_", " ").title())
            cat_scores_html += f'''
            <div class="text-center">
              <p class="text-xs font-medium text-slate-400 mb-1">{label}</p>
              <p class="text-2xl font-bold text-slate-700">{score or "-"}</p>
            </div>'''

    # ── Build Q&A cards ───────────────────────────────────────────
    qa_html = ""
    if qa_pairs:
        qa_html += f'<h2 class="text-2xl font-bold text-slate-800 mb-4">❓ 问答详情（{len(qa_pairs)} 组）</h2>'
        for i, qa in enumerate(qa_pairs, 1):
            feedback = qa.get("feedback", {})
            score = feedback.get("score", "N/A")
            q_score = int(score) if isinstance(score, (int, float)) and score != "N/A" else 0
            if q_score >= 8:
                q_score_color = "text-green-600 bg-green-50"
            elif q_score >= 5:
                q_score_color = "text-amber-600 bg-amber-50"
            else:
                q_score_color = "text-red-600 bg-red-50"

            strengths_items = ""
            for s in feedback.get("strengths", []):
                strengths_items += f"<li>{_escape(s)}</li>"
            weaknesses_items = ""
            for w in feedback.get("weaknesses", []):
                weaknesses_items += f"<li>{_escape(w)}</li>"
            tips_items = ""
            for t in feedback.get("improvement_tips", []):
                tips_items += f"<li>{_escape(t)}</li>"

            qa_html += f'''
            <div class="bg-white rounded-xl border border-slate-200 p-6">
              <div class="flex items-start justify-between mb-3">
                <div class="flex-1">
                  <span class="text-xs font-medium text-slate-400">问题 {i} · {_escape(qa.get("category", ""))}</span>
                  <h3 class="text-lg font-semibold text-slate-800 mt-1">{_escape(qa.get("question", ""))}</h3>
                </div>
                <div class="{q_score_color} rounded-lg px-3 py-2 text-center ml-4">
                  <p class="text-xs font-medium">评分</p>
                  <p class="text-xl font-bold">{score}<span class="text-sm">/10</span></p>
                </div>
              </div>
              <div class="bg-slate-50 rounded-lg p-4 mb-4">
                <p class="text-xs font-medium text-slate-400 mb-1">你的回答</p>
                <p class="text-sm text-slate-700 leading-relaxed">{_escape(qa.get("answer", ""))}</p>
              </div>
              <details open>
                <summary class="font-semibold text-indigo-700 cursor-pointer text-sm">💡 AI 专业反馈</summary>
                <div class="mt-3 space-y-3">
                  <div>
                    <p class="text-xs font-medium text-green-600 mb-1">✅ 亮点</p>
                    <ul class="list-disc list-inside text-sm text-slate-700 space-y-1">{strengths_items}</ul>
                  </div>
                  <div>
                    <p class="text-xs font-medium text-red-500 mb-1">⚠️ 不足</p>
                    <ul class="list-disc list-inside text-sm text-slate-700 space-y-1">{weaknesses_items}</ul>
                  </div>
                  <div class="bg-indigo-50 rounded-lg p-4">
                    <p class="text-xs font-medium text-indigo-700 mb-1">📝 参考答案</p>
                    <p class="text-sm text-slate-700 leading-relaxed">{_escape(feedback.get("reference_answer", ""))}</p>
                  </div>
                  <div>
                    <p class="text-xs font-medium text-amber-600 mb-1">🔧 改进建议</p>
                    <ul class="list-disc list-inside text-sm text-slate-700 space-y-1">{tips_items}</ul>
                  </div>
                </div>
              </details>
            </div>'''

    # ── Build Learning Plan ───────────────────────────────────────
    learning_html = ""
    if learning_plan:
        focus_tags = ""
        for area in learning_plan.get("focus_areas", []):
            focus_tags += f'<span class="px-3 py-1 bg-indigo-50 text-indigo-700 rounded-full text-sm font-medium">{_escape(area)}</span>'

        weeks_html = ""
        for week in learning_plan.get("weekly_plan", []):
            daily_html = ""
            for t in week.get("daily_tasks", []):
                daily_html += f'''
                <div class="flex gap-3 text-sm">
                  <span class="font-medium text-slate-600 w-20 shrink-0">{_escape(t.get("day", ""))}</span>
                  <span class="text-slate-700">{_escape(t.get("task", ""))}</span>
                  <span class="text-slate-400 ml-auto">{t.get("duration_minutes", "?")}分钟</span>
                </div>'''

            weeks_html += f'''
            <div class="bg-white rounded-xl border border-slate-200 p-6">
              <h3 class="font-bold text-lg text-slate-800 mb-1">第{week.get("week", "?")}周: {_escape(week.get("theme", ""))}</h3>
              <p class="text-sm text-slate-500 mb-3">{_escape(" · ".join(week.get("goals", [])))}</p>
              <div class="space-y-2">
                {daily_html}
              </div>
              <p class="mt-3 text-sm text-green-700 bg-green-50 rounded-lg p-2">✅ 检查点: {_escape(week.get("checkpoint", ""))}</p>
            </div>'''

        resources_html = ""
        for r in learning_plan.get("recommended_resources", []):
            resources_html += f'''
            <div class="bg-white rounded-lg border border-slate-200 p-4">
              <p class="font-medium text-slate-800">{_escape(r.get("title", ""))}</p>
              <p class="text-xs text-slate-400 mt-1">{_escape(r.get("type", ""))} — {_escape(r.get("why", ""))}</p>
            </div>'''

        learning_html = f'''
        <h2 class="text-2xl font-bold text-slate-800 mb-4">📖 四周学习计划</h2>
        <div class="space-y-4">
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <h3 class="font-semibold text-indigo-700 mb-2">重点领域</h3>
            <div class="flex flex-wrap gap-2">{focus_tags}</div>
          </div>
          {weeks_html}
        </div>
        <h3 class="text-xl font-bold text-slate-800 mt-6 mb-3">📚 推荐资源</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          {resources_html}
        </div>'''

    # ── Assemble final HTML ───────────────────────────────────────
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>面试复盘报告 — {_escape(position)} @ {_escape(company)}</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    @page {{
      size: A4;
      margin: 12mm;
    }}
    @media print {{
      body {{ background: white !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
      details > summary ~ * {{ display: block !important; }}
      details[open] {{ border: none !important; }}
      .no-print {{ display: none !important; }}
    }}
  </style>
</head>
<body class="bg-slate-50 font-sans">
  <!-- Header -->
  <header class="bg-white border-b-2 border-slate-200 px-6 py-5 mb-8">
    <div class="max-w-5xl mx-auto flex items-center justify-between">
      <div class="flex items-center gap-3">
        <span class="text-3xl">🎯</span>
        <div>
          <h1 class="text-2xl font-bold text-slate-800">面试复盘报告</h1>
          <p class="text-sm text-slate-500">应聘职位: {_escape(position)} · 目标公司: {_escape(company)} · {now_str}</p>
        </div>
      </div>
      <div class="no-print text-sm text-slate-400">按 Ctrl+P / ⌘P 即可保存为 PDF</div>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-6 space-y-8">
    <!-- Review Dashboard -->
    <section>
      <h2 class="text-2xl font-bold text-slate-800 mb-4">📊 综合评估</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div class="{score_bg} rounded-xl p-6 text-center">
          <p class="text-sm font-medium text-slate-500">综合评分</p>
          <p class="text-5xl font-bold mt-2 {score_color}">{overall_score}<span class="text-2xl">/10</span></p>
        </div>
        <div class="md:col-span-2 bg-white rounded-xl border border-slate-200 p-6">
          <p class="text-sm font-medium text-slate-500 mb-2">总体评价</p>
          <p class="text-slate-700 leading-relaxed">{_escape(review.get("summary", ""))}</p>
        </div>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <div class="bg-white rounded-xl border border-slate-200 p-6">
          <h3 class="font-semibold text-green-700 mb-3">✅ 核心优势</h3>
          <ul class="space-y-2">{strengths_html}</ul>
        </div>
        <div class="bg-white rounded-xl border border-slate-200 p-6">
          <h3 class="font-semibold text-red-700 mb-3">⚠️ 关键不足</h3>
          <ul class="space-y-3">{weaknesses_html}</ul>
        </div>
      </div>
      {"" if not cat_scores else f'<div class="bg-white rounded-xl border border-slate-200 p-6"><h3 class="font-semibold text-slate-700 mb-4">分类得分</h3><div class="grid grid-cols-2 md:grid-cols-4 gap-4">{cat_scores_html}</div></div>'}
    </section>

    <!-- Q&A Detail -->
    <section class="space-y-4">
      {qa_html}
    </section>

    <!-- Learning Plan -->
    <section>
      {learning_html}
    </section>

    <!-- Transcript (collapsible) -->
    {"" if not transcript else f'''
    <section>
      <details class="bg-white rounded-xl border border-slate-200 p-4">
        <summary class="font-semibold text-slate-700 cursor-pointer">📝 完整转写文本</summary>
        <div class="mt-4 bg-slate-50 rounded-lg p-4 max-h-96 overflow-y-auto">
          <p class="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{_escape(transcript)}</p>
        </div>
      </details>
    </section>'''}

    <!-- Footer -->
    <footer class="text-center text-xs text-slate-400 py-8 border-t border-slate-200">
      由 面试复盘助手 AI 生成 · {now_str}
    </footer>
  </main>

  <script>
    // Auto-trigger print dialog after page loads
    window.addEventListener('load', () => {{
      setTimeout(() => window.print(), 800);
    }});
  </script>
</body>
</html>"""


def _escape(text: str) -> str:
    """Basic HTML escaping for user-generated content."""
    if not isinstance(text, str):
        text = str(text)
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )
