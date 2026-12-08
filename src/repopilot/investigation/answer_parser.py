import json

REQUIRED_KEYS = {"suspect", "file_path", "lineno", "reason"}


def _check_text(name, value):
    """Check that value is a non-empty string."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"'{name}' must be a non-empty string")


def _check_text_or_none(name, value):
    """Check that value is None or a non-empty string."""
    if value is not None:
        _check_text(name, value)


def parse_answer(answer):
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

    _check_text_or_none("suspect", data["suspect"])
    _check_text_or_none("file_path", data["file_path"])
    _check_text("reason", data["reason"])

    lineno = data["lineno"]
    if lineno is not None:
        # bool is a kind of int in Python, so True would pass without this check
        if isinstance(lineno, bool) or not isinstance(lineno, int) or lineno < 1:
            raise ValueError("'lineno' must be a positive integer or null")

    identification = [data["suspect"], data["file_path"], data["lineno"]]
    nulls = sum(1 for value in identification if value is None)
    if nulls not in (0, 3):
        raise ValueError(
            "'suspect', 'file_path' and 'lineno' must all be filled in or all be null"
        )

    return {key: data[key] for key in ("suspect", "file_path", "lineno", "reason")}
