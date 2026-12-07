from repopilot.answer_parser import parse_answer
from repopilot.prompt_builder import build_prompt


def investigate(bug_report, results, llm):
    """Ask the LLM which retrieved function is most likely buggy."""
    prompt = build_prompt(bug_report, results)
    answer = llm.complete(prompt)
    return parse_answer(answer)