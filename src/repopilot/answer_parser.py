def parse_answer(answer):
    """Read the LLM's reply and return its suspect function and reason."""
    lines = answer.split("\n")

    if len(lines) < 2:
        raise ValueError("The reply must have two lines: SUSPECT and REASON")
    if not lines[0].startswith("SUSPECT: "):
        raise ValueError("The first line must start with 'SUSPECT: '")
    if not lines[1].startswith("REASON: "):
        raise ValueError("The second line must start with 'REASON: '")

    suspect = lines[0].split(": ", 1)[1]
    reason = lines[1].split(": ", 1)[1]

    return {"suspect": suspect, "reason": reason}
