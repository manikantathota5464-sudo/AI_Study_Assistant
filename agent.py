"""
agent.py - The brain of our Personal AI Study Assistant Agent.

What it is:
    The coordinator that decides WHICH tool to use and runs it.
Why we need it:
    Without an agent, the user would always have to pick the right tool manually.
    With an agent, the student can just type naturally (e.g., "Quiz me on loops")
    and the LLM automatically chooses the Quiz Generator Tool.

The 5-step agent flow:
    1. Accept the user's message.
    2. Ask the LLM to understand what the user wants.
    3. Select the matching tool from TOOL_REGISTRY.
    4. Execute that Python tool function.
    5. Return the result (and tool details) back to app.py.
"""

from llm import ask_llm_json
from tools import TOOL_REGISTRY, get_tool_descriptions


def choose_tool(
    user_input: str,
    selected_tool: str = "auto",
    history: list[dict] | None = None,
) -> dict:
    """
    Decide which tool should handle the student's request.

    If the student manually chose a tool in the sidebar (anything other than "auto"),
    we respect that choice right away. Otherwise, we ask the LLM to pick one.
    """
    # Manual selection skips the routing LLM call (faster and cheaper).
    if selected_tool != "auto" and selected_tool in TOOL_REGISTRY:
        return {
            "tool": selected_tool,
            "reason": "Manually selected by you in the sidebar.",
            "clean_input": user_input.strip(),
        }

    tool_list = get_tool_descriptions()

    system_prompt = (
        "You are an AI routing agent inside a student study assistant.\n"
        "Read the student's latest message and pick the ONE best tool from this list:\n"
        f"{tool_list}\n\n"
        "Rules:\n"
        '- Choose "notes" when the student asks for study notes or revision notes.\n'
        '- Choose "quiz" when the student asks for a quiz, MCQs, or practice questions.\n'
        '- Choose "planner" when the student asks for a timetable, schedule, or study plan.\n'
        '- Choose "summarizer" when the student asks to summarize pasted text or material.\n'
        '- Choose "qa" for general questions, explanations, or follow-up questions.\n\n'
        "Return ONLY valid JSON with these keys:\n"
        "{\n"
        '  "tool": "qa | notes | quiz | planner | summarizer",\n'
        '  "reason": "One short sentence explaining why this tool fits best",\n'
        '  "clean_input": "The core topic, question, or full text to pass to the tool"\n'
        "}"
    )

    decision = ask_llm_json(
        system_prompt=system_prompt,
        user_prompt=user_input.strip(),
        temperature=0.0,
        history=history,
    )

    chosen_key = str(decision.get("tool", "qa")).strip().lower()
    if chosen_key not in TOOL_REGISTRY:
        # Safe fallback in case the LLM ever returns an unknown key.
        chosen_key = "qa"

    reason = str(decision.get("reason", "Selected automatically by the AI agent.")).strip()
    clean_input = str(decision.get("clean_input", "")).strip() or user_input.strip()

    return {
        "tool": chosen_key,
        "reason": reason,
        "clean_input": clean_input,
    }


def run_agent(
    user_input: str,
    selected_tool: str = "auto",
    history: list[dict] | None = None,
) -> dict:
    """
    Run the complete 5-step AI Agent workflow and return a structured result.

    Raises:
        ValueError: If the user sent an empty message.
        LLMError:   If the Gemini API call fails.
    """
    # Step 1: Accept and validate the user's message.
    cleaned_message = user_input.strip()
    if not cleaned_message:
        raise ValueError("Please type a question or study request before clicking Send.")

    # Steps 2 & 3: Understand the request and select the best tool.
    decision = choose_tool(
        user_input=cleaned_message,
        selected_tool=selected_tool,
        history=history,
    )
    tool_key = decision["tool"]
    tool_info = TOOL_REGISTRY[tool_key]

    # Step 4: Execute the chosen Python tool function.
    tool_function = tool_info["function"]
    # Keep the full original message for summarizer so nothing important is cut out.
    tool_input = cleaned_message if tool_key == "summarizer" else decision["clean_input"]
    tool_result = tool_function(tool_input, history=history)

    # Step 5: Return the complete result back to the Streamlit UI.
    return {
        "tool_key": tool_result["tool_key"],
        "tool_name": tool_result["tool_name"],
        "reason": decision["reason"],
        "output": tool_result["formatted_output"],
        "data": tool_result["data"],
    }
