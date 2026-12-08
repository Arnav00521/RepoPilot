from repopilot.investigation.answer_parser import parse_answer
from repopilot.investigation.prompt_builder import build_prompt


def check_answer(answer, results):
    """Reject an answer that names a function we did not give the LLM."""
    if answer["suspect"] is None:
        return

    names = {(str(r["file_path"]), r["lineno"]): r["qualname"] for r in results}
    pair = (answer["file_path"], answer["lineno"])

    if pair not in names:
        raise ValueError("The LLM named a location that was not in the candidates")
    if names[pair] != answer["suspect"]:
        raise ValueError("The LLM's function name does not match its location")


def investigate(bug_report, results, llm):
    """Ask the LLM which retrieved function is most likely buggy."""
    prompt = build_prompt(bug_report, results)
    reply = llm.complete(prompt)
    answer = parse_answer(reply)
    check_answer(answer, results)
    return answer
