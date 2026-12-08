import json

import pytest

from repopilot.investigation.answer_parser import parse_answer


def make_reply(**changes):
    """A valid reply as JSON text. Pass keyword arguments to change fields."""
    data = {
        "suspect": "send_order_confirmation",
        "file_path": "notifications.py",
        "lineno": 5,
        "reason": "It is never called after payment.",
    }
    data.update(changes)
    return json.dumps(data)


def test_valid_identified_function():
    result = parse_answer(make_reply())

    assert result == {
        "suspect": "send_order_confirmation",
        "file_path": "notifications.py",
        "lineno": 5,
        "reason": "It is never called after payment.",
    }


def test_valid_insufficient_evidence():
    reply = make_reply(
        suspect=None,
        file_path=None,
        lineno=None,
        reason="The candidates do not show how the order is paid.",
    )

    result = parse_answer(reply)

    assert result["suspect"] is None
    assert result["file_path"] is None
    assert result["lineno"] is None
    assert result["reason"] == "The candidates do not show how the order is paid."


def test_reason_can_contain_a_colon():
    result = parse_answer(make_reply(reason="Note: it is broken"))

    assert result["reason"] == "Note: it is broken"


def test_whitespace_around_the_json_is_allowed():
    result = parse_answer("\n  " + make_reply() + "\n")

    assert result["suspect"] == "send_order_confirmation"


def test_malformed_json_is_rejected():
    with pytest.raises(ValueError, match="not valid JSON"):
        parse_answer('{"suspect": "f", ')


def test_reply_that_is_not_text_is_rejected():
    with pytest.raises(ValueError, match="must be text"):
        parse_answer(None)


def test_json_that_is_not_an_object_is_rejected():
    with pytest.raises(ValueError, match="JSON object"):
        parse_answer('["suspect", "reason"]')


@pytest.mark.parametrize("key", ["suspect", "file_path", "lineno", "reason"])
def test_missing_key_is_rejected(key):
    data = json.loads(make_reply())
    del data[key]

    with pytest.raises(ValueError, match="missing keys: " + key):
        parse_answer(json.dumps(data))


def test_unexpected_key_is_rejected():
    with pytest.raises(ValueError, match="unexpected keys: confidence"):
        parse_answer(make_reply(confidence=0.9))


@pytest.mark.parametrize(
    "changes",
    [
        {"suspect": 42},
        {"file_path": ["notifications.py"]},
        {"lineno": "5"},
        {"lineno": 5.5},
        {"reason": 123},
        {"reason": None},
    ],
)
def test_wrong_field_type_is_rejected(changes):
    with pytest.raises(ValueError):
        parse_answer(make_reply(**changes))


@pytest.mark.parametrize(
    "changes",
    [
        {"suspect": ""},
        {"file_path": ""},
        {"reason": ""},
        {"suspect": "   "},
        {"reason": "   "},
    ],
)
def test_empty_string_is_rejected(changes):
    with pytest.raises(ValueError, match="non-empty string"):
        parse_answer(make_reply(**changes))


@pytest.mark.parametrize("lineno", [0, -1, -100])
def test_zero_or_negative_lineno_is_rejected(lineno):
    with pytest.raises(ValueError, match="positive integer"):
        parse_answer(make_reply(lineno=lineno))


@pytest.mark.parametrize("lineno", [True, False])
def test_boolean_lineno_is_rejected(lineno):
    with pytest.raises(ValueError, match="positive integer"):
        parse_answer(make_reply(lineno=lineno))


@pytest.mark.parametrize(
    "changes",
    [
        {"suspect": None},
        {"file_path": None},
        {"lineno": None},
        {"suspect": None, "file_path": None},
        {"file_path": None, "lineno": None},
    ],
)
def test_mixed_null_and_filled_identification_is_rejected(changes):
    with pytest.raises(ValueError, match="all be filled in or all be null"):
        parse_answer(make_reply(**changes))


def test_text_before_the_json_is_rejected():
    with pytest.raises(ValueError, match="not valid JSON"):
        parse_answer("Here is my answer: " + make_reply())


def test_text_after_the_json_is_rejected():
    with pytest.raises(ValueError, match="not valid JSON"):
        parse_answer(make_reply() + " Hope this helps!")


def test_markdown_fences_are_rejected():
    with pytest.raises(ValueError, match="not valid JSON"):
        parse_answer("```json\n" + make_reply() + "\n```")
