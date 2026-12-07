import pytest
from repopilot.answer_parser import parse_answer


def test_reads_suspect_and_reason():
    answer = "SUSPECT: send_order_confirmation\nREASON: It is never called."

    result = parse_answer(answer)

    assert result["suspect"] == "send_order_confirmation"
    assert result["reason"] == "It is never called."


def test_reason_can_contain_a_colon():
    answer = "SUSPECT: f\nREASON: Note: it is broken"

    result = parse_answer(answer)

    assert result["reason"] == "Note: it is broken"


def test_reply_with_one_line_is_rejected():
    with pytest.raises(ValueError):
        parse_answer("I think the problem is in place_order.")


def test_second_line_without_reason_label_is_rejected():
    with pytest.raises(ValueError):
        parse_answer("SUSPECT: f\nbecause")
