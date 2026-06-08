"""
Export interview analysis results to Markdown or PDF.
"""

import os
from datetime import datetime


def export_markdown(results: dict, output_dir: str = "outputs") -> str:
    """Generate a structured Markdown report from analysis results."""
    
    transcript = results.get("transcript", "")
    qa_pairs = results.get("qa_pairs", [])
    review = results.get("review", {})
    learning_plan = results.get("learning_plan", {})
    position = results.get("position", "N/A")
    company = results.get("company", "N/A")
    
    md = f"""# 🎯 面试复盘报告

**应聘职位:** {position}  
**目标公司:** {company}  
**生成日期:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 📝 完整转录

{transcript}

---

## ❓ 问答详情

"""
    
    for i, qa in enumerate(qa_pairs, 1):
        md += f"### 问题{i}: {qa.get('question', 'N/A')}\n\n"
        md += f"**类别:** {qa.get('category', 'N/A')}\n\n"
        md += f"**你的回答:**\n{qa.get('answer', 'N/A')}\n\n"
        
        feedback = qa.get("feedback", {})
        if feedback:
            md += f"**评分:** {feedback.get('score', 'N/A')}/10\n\n"
            md += "**亮点:**\n"
            for s in feedback.get("strengths", []):
                md += f"- {s}\n"
            md += "\n**不足:**\n"
            for w in feedback.get("weaknesses", []):
                md += f"- {w}\n"
            md += f"\n**参考答案:**\n{feedback.get('reference_answer', 'N/A')}\n\n"
            md += "**改进建议:**\n"
            for tip in feedback.get("improvement_tips", []):
                md += f"- {tip}\n"
        
        md += "\n---\n\n"
    
    md += "## 📊 综合评估\n\n"
    md += f"**综合评分:** {review.get('overall_score', 'N/A')}/10\n\n"
    md += f"**总结:** {review.get('summary', 'N/A')}\n\n"
    
    md += "### 核心优势\n"
    for s in review.get("top_strengths", []):
        md += f"- {s}\n"
    
    md += "\n### 关键不足\n"
    for w in review.get("critical_weaknesses", []):
        md += f"- **{w.get('area', 'N/A')}** ({w.get('severity', 'N/A')}): {w.get('evidence', '')}\n"
    
    cat_scores = review.get("category_scores", {})
    if cat_scores:
        md += "\n### 分类评分\n"
        cat_names = {"technical": "技术能力", "behavioral": "行为面试", "communication": "沟通表达", "problem_solving": "问题解决"}
        md += "| 类别 | 评分 |\n|------|------|\n"
        for cat, score in cat_scores.items():
            label = cat_names.get(cat, cat.replace('_', ' ').title())
            md += f"| {label} | {score or 'N/A'} |\n"
    
    md += "\n## 📖 学习计划\n\n"
    md += f"**重点领域:** {', '.join(learning_plan.get('focus_areas', []))}\n\n"
    
    for week in learning_plan.get("weekly_plan", []):
        md += f"### 第{week.get('week', '?')}周: {week.get('theme', 'N/A')}\n\n"
        md += f"**目标:** {', '.join(week.get('goals', []))}\n\n"
        for task in week.get("daily_tasks", []):
            md += f"- **{task.get('day', '?')}** — {task.get('task', 'N/A')} ({task.get('duration_minutes', '?')} 分钟)\n"
        md += f"\n**检查点:** {week.get('checkpoint', 'N/A')}\n\n"
    
    md += "### 推荐资源\n"
    for r in learning_plan.get("recommended_resources", []):
        md += f"- **{r.get('title', 'N/A')}** ({r.get('type', 'N/A')}): {r.get('why', '')}\n"
    
    os.makedirs(output_dir, exist_ok=True)
    filename = f"interview_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md)
    
    return filepath


def export_pdf(md_path: str) -> str:
    """Convert a Markdown report to PDF using fpdf2 (fallback, recommend browser print)."""
    from fpdf import FPDF
    
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Try to load a CJK font for Chinese characters
    font_paths = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    
    font_loaded = False
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                pdf.add_font("CJK", "", fp, uni=True)
                font_loaded = True
                break
            except Exception:
                continue
    
    font_name = "CJK" if font_loaded else "Helvetica"
    pdf.set_font(font_name, "", 10)
    w = pdf.w - 2 * pdf.l_margin
    
    for line in lines:
        line = line.rstrip()
        
        if not line:
            pdf.ln(4)
            continue
        
        # Headers
        if line.startswith("# "):
            pdf.set_font_size(18)
            pdf.ln(4)
            pdf.cell(w, 10, line[2:], ln=True)
            pdf.set_font_size(10)
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.set_font_size(14)
            pdf.ln(3)
            pdf.cell(w, 8, line[3:], ln=True)
            pdf.set_font_size(10)
            pdf.ln(1)
        elif line.startswith("### "):
            pdf.set_font_size(12)
            pdf.ln(2)
            pdf.cell(w, 7, line[4:], ln=True)
            pdf.set_font_size(10)
        # Divider
        elif line.strip() == "---" or line.strip().startswith("---"):
            pdf.cell(w, 2, "", ln=True)
            pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
            pdf.ln(3)
        # Bullet points
        elif line.startswith("- ") or line.startswith("* "):
            text = line[2:]
            x = pdf.get_x()
            pdf.cell(5, 5, "-")
            pdf.set_x(x + 5)
            pdf.multi_cell(w - 5, 5, text)
        # Bold labels
        elif line.startswith("**"):
            pdf.set_font(font_name, "", 10)
            pdf.multi_cell(w, 5, line.replace("**", ""))
            pdf.set_font(font_name, "", 10)
        # Table rows
        elif "|" in line and line.count("|") >= 2:
            cells = [c.strip() for c in line.split("|") if c.strip() and not c.strip().startswith("---")]
            if cells:
                col_w = w / len(cells)
                for cell in cells:
                    pdf.cell(col_w, 6, cell[:30])
                pdf.ln()
        # Normal text
        else:
            try:
                pdf.multi_cell(w, 5, line)
            except Exception:
                safe = line.encode("ascii", errors="replace").decode("ascii")
                pdf.multi_cell(w, 5, safe)
    
    pdf_path = md_path.replace(".md", ".pdf")
    pdf.output(pdf_path)
    return pdf_path
