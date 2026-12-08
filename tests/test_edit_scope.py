import pytest

from repopilot.repair.edit_scope import check_edit_scope, find_edit_lines


CONTENT = "a = 1\nb = 2\nc = 3\n"


def test_one_line_edit():
    assert find_edit_lines(CONTENT, "b = 2") == (2, 2)


def test_edit_on_the_first_line():
    assert find_edit_lines(CONTENT, "a = 1") == (1, 1)


def test_edit_spanning_two_lines():
    assert find_edit_lines(CONTENT, "b = 2\nc = 3") == (2, 3)


def test_trailing_line_break_does_not_move_the_end():
    assert find_edit_lines(CONTENT, "b = 2\n") == (2, 2)


def test_last_line_with_trailing_line_break():
    assert find_edit_lines(CONTENT, "c = 3\n") == (3, 3)


def test_text_that_is_not_in_the_file_raises():
    with pytest.raises(ValueError):
        find_edit_lines(CONTENT, "z = 9")


# A small file with three functions.
# Lines: 1-2 is a(), 4-6 is b(), 8-9 is c().
CODE = (
    "def a():\n"
    "    return 1\n"
    "\n"
    "def b():\n"
    "    x = 1\n"
    "    return x\n"
    "\n"
    "def c():\n"
    "    return 3\n"
)

# The suspect is b(), lines 4 to 6 of shop.py.
SUSPECT = {"file_path": "shop.py", "lineno": 4, "end_lineno": 6}


def make_edit(old_text, file_path="shop.py"):
    return {
        "file_path": file_path,
        "old_text": old_text,
        "new_text": "something else",
        "reason": "test",
    }


def test_edit_inside_the_suspect_is_accepted():
    check_edit_scope(make_edit("x = 1"), CODE, SUSPECT)


def test_edit_covering_the_whole_suspect_is_accepted():
    old_text = "def b():\n    x = 1\n    return x"

    check_edit_scope(make_edit(old_text), CODE, SUSPECT)


def test_edit_in_another_function_is_rejected():
    with pytest.raises(ValueError, match="lines 2-2"):
        check_edit_scope(make_edit("return 1"), CODE, SUSPECT)


def test_edit_that_starts_before_the_suspect_is_rejected():
    old_text = "return 1\n\ndef b():"

    with pytest.raises(ValueError):
        check_edit_scope(make_edit(old_text), CODE, SUSPECT)


def test_edit_that_runs_past_the_end_of_the_suspect_is_rejected():
    old_text = "return x\n\ndef c():"

    with pytest.raises(ValueError):
        check_edit_scope(make_edit(old_text), CODE, SUSPECT)


def test_edit_in_a_different_file_is_rejected():
    with pytest.raises(ValueError, match="different file"):
        check_edit_scope(make_edit("x = 1", file_path="orders.py"), CODE, SUSPECT)


def test_same_file_written_in_another_style_is_accepted():
    check_edit_scope(make_edit("x = 1", file_path="./shop.py"), CODE, SUSPECT)
