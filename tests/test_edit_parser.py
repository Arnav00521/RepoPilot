import json

import pytest

from repopilot.repair.edit_parser import parse_edit


def make_reply(**changes):
    reply = {
        "file_path": "discounts.py",
        "old_text": "if quantity > 10:",
        "new_text": "if quantity >= 10:",
        "reason": "ten items should qualify",
    }
    reply.update(changes)
    return json.dumps(reply)


def test_valid_edit_is_returned():
    result = parse_edit(make_reply())

    assert result["file_path"] == "discounts.py"
    assert result["old_text"] == "if quantity > 10:"
    assert result["new_text"] == "if quantity >= 10:"
    assert result["reason"] == "ten items should qualify"


def test_text_that_is_not_json_is_rejected():
    with pytest.raises(ValueError):
        parse_edit("not json")


def test_json_list_instead_of_object_is_rejected():
    with pytest.raises(ValueError):
        parse_edit("[1, 2]")


def test_missing_key_is_rejected():
    with pytest.raises(ValueError):
        parse_edit('{"file_path": "a.py"}')


def test_extra_key_is_rejected():
    with pytest.raises(ValueError):
        parse_edit(make_reply(extra="x"))


def test_empty_old_text_is_rejected():
    with pytest.raises(ValueError):
        parse_edit(make_reply(old_text=""))


def test_identical_old_and_new_text_is_rejected():
    with pytest.raises(ValueError):
        parse_edit(make_reply(new_text="if quantity > 10:"))


def test_reply_that_is_not_text_is_rejected():
    with pytest.raises(ValueError):
        parse_edit(None)