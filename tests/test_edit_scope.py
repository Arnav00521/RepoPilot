import pytest

from repopilot.repair.edit_scope import find_edit_lines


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
