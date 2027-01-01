"""
tools.py - Study tools powered by the real Google Gemini API.

Keeps all 5 original tool functions used by agent.py (Ask AI page),
plus adds upgraded tools for:
    - Smart Notes Generator (rich structured notes + formulas + tables + diagrams + chart data)
    - Advanced Quiz Generator (MCQ, Multi-Select, True/False, difficulty, marks, subtopics)
    - Visual Learning Studio (flowcharts, concept maps, mind maps, charts, step-by-step visuals)
"""

from llm import ask_llm, ask_llm_json
from services.export_service import build_note_markdown


def _safe_table_cell(value: object) -> str:
    """Prevent pipe characters or newlines from breaking a Markdown table."""
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def _check_input(text: str) -> str:
    """Remove extra spaces and ensure the student typed something."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Please enter a question, topic, or study text first.")
    return cleaned


# ---------------------------------------------------------------------------
# Tool 1: Question Answering Tool
# ---------------------------------------------------------------------------
def answer_question(question: str, history: list[dict] | None = None) -> dict:
    """Answer educational questions and explain hard topics in simple English."""
    cleaned_question = _check_input(question)

    system_prompt = (
        "You are a friendly, patient tutor helping a student.\n"
        "Explain the answer in clear, simple English.\n"
        "Use short paragraphs, everyday examples or analogies when helpful, "
        "and a brief step-by-step breakdown for complex ideas."
    )

    answer = ask_llm(
        system_prompt=system_prompt,
        user_prompt=cleaned_question,
        history=history,
    )

    return {
        "tool_key": "qa",
        "tool_name": "Question Answering Tool",
        "formatted_output": answer,
        "data": {
            "question": cleaned_question,
            "answer": answer,
        },
    }


# ---------------------------------------------------------------------------
# Tool 2: Notes Generator Tool (Original chat-friendly version)
# ---------------------------------------------------------------------------
def generate_notes(topic_or_text: str, history: list[dict] | None = None) -> dict:
    """Generate clean, structured study notes in JSON and format them as Markdown."""
    cleaned_input = _check_input(topic_or_text)

    system_prompt = (
        "You are an expert study-notes creator for students.\n"
        "Create concise, easy-to-revise notes in simple English.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "title": "Short title for the topic",\n'
        '  "overview": "2-3 sentence simple introduction",\n'
        '  "key_points": ["Key point 1", "Key point 2"],\n'
        '  "examples": ["Simple example 1", "Simple example 2"],\n'
        '  "quick_recap": "1-2 sentence memory summary"\n'
        "}"
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Create study notes for:\n{cleaned_input}",
        temperature=0.3,
        history=history,
    )

    formatted = build_note_markdown(data, topic=cleaned_input)
    return {
        "tool_key": "notes",
        "tool_name": "Notes Generator Tool",
        "formatted_output": formatted,
        "data": data,
    }


# ---------------------------------------------------------------------------
# Upgraded Smart Notes Generator (for Notes Generator page + PDF/DOCX/TXT/MD)
# ---------------------------------------------------------------------------
def generate_smart_notes(subject: str, topic: str, detail_level: str = "Comprehensive") -> dict:
    """Generate complete Smart Notes with definitions, formulas, tables, diagrams, charts, and exam Qs."""
    clean_topic = _check_input(topic)
    clean_subject = subject.strip() or "General"

    system_prompt = (
        "You are an expert educator creating publication-grade Smart Study Notes.\n"
        f"Subject: {clean_subject}. Detail level: {detail_level}.\n"
        "Return ONLY valid JSON matching this exact schema (use empty lists if a field like formulas truly does not apply):\n"
        "{\n"
        '  "title": "Clear title",\n'
        '  "overview": "Simple, engaging 3-4 sentence overview",\n'
        '  "sections": [\n'
        '    {"heading": "Subheading", "explanation": "Clear simple explanation", "bullet_points": ["Point 1", "Point 2"]}\n'
        "  ],\n"
        '  "definitions": [{"term": "Term", "definition": "Clear beginner-friendly definition"}],\n'
        '  "key_points": ["Takeaway 1", "Takeaway 2", "Takeaway 3"],\n'
        '  "examples": ["Real-world example 1", "Real-world example 2"],\n'
        '  "formulas": [{"name": "Formula Name", "equation": "E = mc^2", "description": "Meaning of symbols"}],\n'
        '  "comparison_table": {"title": "Comparison title", "headers": ["Aspect", "Concept A", "Concept B"], "rows": [["Row 1", "...", "..."]]},\n'
        '  "flowchart_steps": ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"],\n'
        '  "mind_map": [{"label": "Branch 1", "subtopics": ["Sub A", "Sub B"]}, {"label": "Branch 2", "subtopics": ["Sub C", "Sub D"]}],\n'
        '  "chart_data": {"title": "Meaningful topic comparison chart", "chart_type": "bar", "labels": ["Item 1", "Item 2", "Item 3"], "values": [20, 50, 30], "x_label": "Category", "y_label": "Metric"},\n'
        '  "exam_questions": [{"question": "Important exam question?", "answer_hint": "Key points to include in the answer"}],\n'
        '  "quick_revision": "Crisp 3-5 sentence summary for last-minute revision."\n'
        "}\n"
        "Make all chart numbers realistic and educationally accurate for the topic (e.g., approximate composition percentages, timeline milestones, or relative comparisons)."
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Generate complete Smart Study Notes for the topic: {clean_topic}",
        temperature=0.35,
    )
    markdown = build_note_markdown(data, subject=clean_subject, topic=clean_topic)
    return {"data": data, "markdown": markdown}


# ---------------------------------------------------------------------------
# Tool 3: Quiz Generator Tool (Original chat-friendly version)
# ---------------------------------------------------------------------------
def generate_quiz(topic_or_text: str, history: list[dict] | None = None) -> dict:
    """Generate multiple-choice practice questions with answers and explanations."""
    cleaned_input = _check_input(topic_or_text)

    system_prompt = (
        "You are a quiz generator for students.\n"
        "Create clear multiple-choice practice questions in simple English.\n"
        "If the student specifies a number of questions, follow it (between 1 and 10). "
        "Otherwise create 5 questions.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "title": "Quiz title",\n'
        '  "questions": [\n'
        "    {\n"
        '      "question": "Question text?",\n'
        '      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],\n'
        '      "correct_answer": "A) ...",\n'
        '      "explanation": "Simple reason why this answer is right"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Generate a practice quiz for:\n{cleaned_input}",
        temperature=0.4,
        history=history,
    )

    lines = [f"### {data.get('title', 'Practice Quiz')}"]
    questions = data.get("questions", [])
    if not questions:
        lines.append("\nNo quiz questions were generated. Please try rephrasing your topic.")
    else:
        for index, item in enumerate(questions, start=1):
            if not isinstance(item, dict):
                continue
            lines.append(f"\n**Q{index}. {item.get('question', '')}**")
            for option in item.get("options", []):
                lines.append(f"- {option}")

    return {
        "tool_key": "quiz",
        "tool_name": "Quiz Generator Tool",
        "formatted_output": "\n".join(lines),
        "data": data,
    }


# ---------------------------------------------------------------------------
# Upgraded Advanced Quiz Generator (Quiz Center)
# ---------------------------------------------------------------------------
def generate_advanced_quiz(
    subject: str,
    topic: str,
    difficulty: str = "Medium",
    num_questions: int = 5,
    question_types: list[str] | None = None,
    marks_per_question: float = 5.0,
) -> list[dict]:
    """Generate MCQ, Multiple-Select, and True/False questions with marks & subtopic tags."""
    clean_topic = _check_input(topic)
    clean_subject = subject.strip() or "General"
    count = max(1, min(20, int(num_questions)))
    allowed = question_types or ["mcq", "multi_select", "true_false"]
    allowed_text = ", ".join(allowed)

    system_prompt = (
        "You are an expert exam-question author.\n"
        f"Subject: {clean_subject}. Difficulty: {difficulty}. Create EXACTLY {count} questions.\n"
        f"Allowed question types (use a good mix from this list): {allowed_text}.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "questions": [\n'
        "    {\n"
        '      "type": "mcq",\n'
        '      "question": "Clear question text?",\n'
        '      "subtopic": "Specific subtopic name",\n'
        '      "options": ["Option 1", "Option 2", "Option 3", "Option 4"],\n'
        '      "correct_answer": "Option 1",\n'
        '      "correct_answers": ["Option 1"],\n'
        f'      "marks": {marks_per_question},\n'
        '      "explanation": "Clear explanation of the correct answer."\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Strict rules:\n"
        '- For "true_false", options MUST be ["True", "False"] and correct_answer MUST be "True" or "False".\n'
        '- For "mcq", provide 4 distinct options and set correct_answer to the EXACT string of the single right option.\n'
        '- For "multi_select", provide 4 distinct options and set correct_answers to a list of 2 or 3 EXACT option strings that are right.\n'
        "- Never include option letters like 'A) ' unless they match identically in correct_answer/correct_answers."
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Generate {count} {difficulty} questions about: {clean_topic}",
        temperature=0.4,
    )

    questions = data.get("questions", [])
    cleaned_questions: list[dict] = []
    for q in questions:
        if not isinstance(q, dict) or not q.get("question"):
            continue
        q_type = str(q.get("type", "mcq")).lower().strip()
        if q_type not in ("mcq", "multi_select", "true_false"):
            q_type = "mcq"
        options = [str(o).strip() for o in (q.get("options") or []) if str(o).strip()]
        if q_type == "true_false":
            options = ["True", "False"]
        if len(options) < 2:
            continue
        cleaned_questions.append(
            {
                "type": q_type,
                "question": str(q["question"]).strip(),
                "subtopic": str(q.get("subtopic") or clean_topic).strip(),
                "options": options,
                "correct_answer": str(q.get("correct_answer") or options[0]).strip(),
                "correct_answers": [str(a).strip() for a in (q.get("correct_answers") or []) if str(a).strip()],
                "marks": float(marks_per_question),
                "explanation": str(q.get("explanation") or "").strip(),
            }
        )

    if not cleaned_questions:
        raise ValueError("Gemini did not return valid quiz questions. Please try again.")
    return cleaned_questions[:count]


# ---------------------------------------------------------------------------
# Visual Learning Studio Generator
# ---------------------------------------------------------------------------
def generate_visual_explanation(subject: str, topic: str) -> dict:
    """Ask Gemini for structured flowchart, concept map, mind map, chart, and step-by-step data."""
    clean_topic = _check_input(topic)
    clean_subject = subject.strip() or "General"

    system_prompt = (
        "You are a visual learning designer for students.\n"
        f"Subject: {clean_subject}.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "title": "Visual Learning Title",\n'
        '  "summary": "2-sentence overview",\n'
        '  "flowchart_steps": ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"],\n'
        '  "concept_map": {\n'
        '    "nodes": [{"id": "n0", "label": "Core Topic", "detail": "Short explanation"}, {"id": "n1", "label": "Concept A", "detail": "..."}],\n'
        '    "edges": [{"from": "n0", "to": "n1", "label": "leads to"}]\n'
        "  },\n"
        '  "mind_map": [{"label": "Main Branch", "subtopics": ["Sub 1", "Sub 2"]}],\n'
        '  "chart_data": {"title": "Relevant data chart", "chart_type": "bar", "labels": ["A", "B", "C"], "values": [25, 50, 25], "x_label": "Category", "y_label": "Value"},\n'
        '  "step_by_step": [{"step": "Step title", "explanation": "Simple visual explanation", "key_takeaway": "Short takeaway"}]\n'
        "}\n"
        "Include 5-7 concept_map nodes connected to n0, 4-6 mind_map branches, and 4-5 step_by_step items."
    )

    return ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Create a visual learning breakdown for: {clean_topic}",
        temperature=0.3,
    )


# ---------------------------------------------------------------------------
# Tool 4: Study Planner Tool
# ---------------------------------------------------------------------------
def create_study_plan(request: str, history: list[dict] | None = None) -> dict:
    """Create a realistic daily study timetable with breaks and practical tips."""
    cleaned_input = _check_input(request)

    system_prompt = (
        "You are a supportive study-schedule planner for students.\n"
        "Build a realistic daily study timetable that includes short breaks.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "goal": "Short description of the study goal",\n'
        '  "total_hours": "e.g., 4 hours",\n'
        '  "schedule": [\n'
        "    {\n"
        '      "time_slot": "9:00 AM - 9:50 AM",\n'
        '      "subject": "Subject or Break",\n'
        '      "task": "Specific activity to do",\n'
        '      "tip": "Short focus tip",\n'
        '      "minutes": 50\n'
        "    }\n"
        "  ],\n"
        '  "study_advice": ["Helpful tip 1", "Helpful tip 2"]\n'
        "}"
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Create a daily study timetable for:\n{cleaned_input}",
        temperature=0.3,
        history=history,
    )

    lines = [f"### Daily Study Plan: {data.get('goal', 'Study Schedule')}"]
    if data.get("total_hours"):
        lines.append(f"**Total Study Time:** {data['total_hours']}")

    schedule = data.get("schedule", [])
    if schedule:
        lines.append("\n| Time | Subject | Task | Tip |")
        lines.append("| --- | --- | --- | --- |")
        for slot in schedule:
            if not isinstance(slot, dict):
                continue
            time_slot = _safe_table_cell(slot.get("time_slot", ""))
            subject = _safe_table_cell(slot.get("subject", ""))
            task = _safe_table_cell(slot.get("task", ""))
            tip = _safe_table_cell(slot.get("tip", ""))
            lines.append(f"| {time_slot} | {subject} | {task} | {tip} |")

    advice = data.get("study_advice", [])
    if advice:
        lines.append("\n**Helpful Study Tips:**")
        lines.extend(f"- {tip}" for tip in advice)

    return {
        "tool_key": "planner",
        "tool_name": "Study Planner Tool",
        "formatted_output": "\n".join(lines),
        "data": data,
    }


# ---------------------------------------------------------------------------
# Tool 5: Text Summarizer Tool
# ---------------------------------------------------------------------------
def summarize_text(text: str, history: list[dict] | None = None) -> dict:
    """Summarize long study material into a short summary, takeaways, and key terms."""
    cleaned_input = _check_input(text)

    system_prompt = (
        "You are a study-material summarizer for students.\n"
        "Make long or dense text simple, accurate, and easy to remember.\n"
        "Return ONLY valid JSON with this exact structure:\n"
        "{\n"
        '  "title": "Short title for the summary",\n'
        '  "short_summary": "A clear 3-4 sentence summary in simple English",\n'
        '  "key_takeaways": ["Main takeaway 1", "Main takeaway 2"],\n'
        '  "important_terms": [{"term": "Word", "meaning": "Simple meaning"}]\n'
        "}"
    )

    data = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=f"Summarize this study material:\n{cleaned_input}",
        temperature=0.2,
        history=history,
    )

    lines = [f"### Summary: {data.get('title', 'Study Material')}"]
    if data.get("short_summary"):
        lines.append(f"\n{data['short_summary']}")

    takeaways = data.get("key_takeaways", [])
    if takeaways:
        lines.append("\n**Key Takeaways:**")
        lines.extend(f"- {point}" for point in takeaways)

    terms = data.get("important_terms", [])
    if terms:
        lines.append("\n**Important Terms:**")
        for item in terms:
            if isinstance(item, dict) and item.get("term"):
                lines.append(f"- **{item['term']}:** {item.get('meaning', '')}")

    return {
        "tool_key": "summarizer",
        "tool_name": "Text Summarizer Tool",
        "formatted_output": "\n".join(lines),
        "data": data,
    }


# ---------------------------------------------------------------------------
# Tool Registry (used by agent.py to discover and run tools by name)
# ---------------------------------------------------------------------------
TOOL_REGISTRY = {
    "qa": {
        "name": "Question Answering Tool",
        "description": "Answers educational questions and explains difficult topics in simple English.",
        "function": answer_question,
    },
    "notes": {
        "name": "Notes Generator Tool",
        "description": "Creates structured study notes with overview, key points, examples, and recap.",
        "function": generate_notes,
    },
    "quiz": {
        "name": "Quiz Generator Tool",
        "description": "Generates multiple-choice practice questions, answers, and explanations.",
        "function": generate_quiz,
    },
    "planner": {
        "name": "Study Planner Tool",
        "description": "Creates a realistic daily study timetable or schedule with breaks and tips.",
        "function": create_study_plan,
    },
    "summarizer": {
        "name": "Text Summarizer Tool",
        "description": "Summarizes pasted paragraphs, articles, or chapters into short takeaways and key terms.",
        "function": summarize_text,
    },
}


def get_tool_descriptions() -> str:
    """Build a readable list of tools to show the LLM when deciding what to run."""
    return "\n".join(
        f'- "{key}": {info["name"]} - {info["description"]}'
        for key, info in TOOL_REGISTRY.items()
    )
