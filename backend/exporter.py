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
    
    md = f"""# 🎯 Interview Review Report

**Position:** {position}  
**Company:** {company}  
**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 📝 Transcript

{transcript}

---

## ❓ Q&A Pairs

"""
    
    for i, qa in enumerate(qa_pairs, 1):
        md += f"### Q{i}: {qa.get('question', 'N/A')}\n\n"
        md += f"**Category:** {qa.get('category', 'N/A')}\n\n"
        md += f"**Your Answer:**\n{qa.get('answer', 'N/A')}\n\n"
        
        feedback = qa.get("feedback", {})
        if feedback:
            md += f"**Score:** {feedback.get('score', 'N/A')}/10\n\n"
            md += "**Strengths:**\n"
            for s in feedback.get("strengths", []):
                md += f"- {s}\n"
            md += "\n**Weaknesses:**\n"
            for w in feedback.get("weaknesses", []):
                md += f"- {w}\n"
            md += f"\n**Reference Answer:**\n{feedback.get('reference_answer', 'N/A')}\n\n"
            md += "**Improvement Tips:**\n"
            for tip in feedback.get("improvement_tips", []):
                md += f"- {tip}\n"
        
        md += "\n---\n\n"
    
    md += "## 📊 Overall Review\n\n"
    md += f"**Overall Score:** {review.get('overall_score', 'N/A')}/10\n\n"
    md += f"**Summary:** {review.get('summary', 'N/A')}\n\n"
    
    md += "### Top Strengths\n"
    for s in review.get("top_strengths", []):
        md += f"- {s}\n"
    
    md += "\n### Critical Weaknesses\n"
    for w in review.get("critical_weaknesses", []):
        md += f"- **{w.get('area', 'N/A')}** ({w.get('severity', 'N/A')}): {w.get('evidence', '')}\n"
    
    cat_scores = review.get("category_scores", {})
    if cat_scores:
        md += "\n### Category Scores\n"
        md += "| Category | Score |\n|----------|-------|\n"
        for cat, score in cat_scores.items():
            md += f"| {cat.replace('_', ' ').title()} | {score or 'N/A'} |\n"
    
    md += "\n## 📖 Learning Plan\n\n"
    md += f"**Focus Areas:** {', '.join(learning_plan.get('focus_areas', []))}\n\n"
    
    for week in learning_plan.get("weekly_plan", []):
        md += f"### Week {week.get('week', '?')}: {week.get('theme', 'N/A')}\n\n"
        md += f"**Goals:** {', '.join(week.get('goals', []))}\n\n"
        for task in week.get("daily_tasks", []):
            md += f"- **{task.get('day', '?')}** — {task.get('task', 'N/A')} ({task.get('duration_minutes', '?')} min)\n"
        md += f"\n**Checkpoint:** {week.get('checkpoint', 'N/A')}\n\n"
    
    md += "### Recommended Resources\n"
    for r in learning_plan.get("recommended_resources", []):
        md += f"- **{r.get('title', 'N/A')}** ({r.get('type', 'N/A')}): {r.get('why', '')}\n"
    
    os.makedirs(output_dir, exist_ok=True)
    filename = f"interview_review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md)
    
    return filepath


def export_pdf(md_path: str) -> str:
    """Convert a Markdown report to PDF using fpdf2."""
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
