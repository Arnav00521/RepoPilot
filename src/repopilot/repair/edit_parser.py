import json 

REQUIRED_KEYS ={"file_path","old_text","new_text","reason"}

def _check_text(name, value):
    """Check that value is a non-empty string."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"'{name}' must be a non-empty string")

def parse_edit(answer):
    """Read the LLM's JSON reply and return it as a checked dictionary."""
    if not isinstance(answer, str):
        raise ValueError("The reply must be text")

    try:
        data = json.loads(answer)
    except json.JSONDecodeError as error:
        raise ValueError(f"The reply is not valid JSON: {error}")

    if not isinstance(data, dict):
        raise ValueError("The reply must be a JSON object")

    missing = sorted(REQUIRED_KEYS - data.keys())
    unexpected = sorted(data.keys() - REQUIRED_KEYS)
    if missing:
        raise ValueError(f"The reply is missing keys: {', '.join(missing)}")
    if unexpected:
        raise ValueError(f"The reply has unexpected keys: {', '.join(unexpected)}")

    _check_text("file_path", data["file_path"])
    _check_text("old_text", data["old_text"])
    _check_text("new_text", data["new_text"])
    _check_text("reason", data["reason"])

    if data["old_text"] == data["new_text"]:
        raise ValueError("'old_text' and 'new_text' must be different")
    
    return {key: data[key] for key in ("file_path", "old_text", "new_text", "reason")}

