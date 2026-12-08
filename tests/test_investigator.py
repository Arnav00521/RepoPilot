import pytest

from repopilot.investigation.investigator import investigate


class FakeLLM:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def complete(self, prompt):
        self.prompts.append(prompt)
        return self.reply


def make_results():
    return [
        {
            "qualname": "remove_item",
            "file_path": "cart.py",
            "lineno": 14,
            "end_lineno": 16,
            "source": "def remove_item(cart, name): ...",
        }
    ]


GOOD_REPLY = '{"suspect": "remove_item", "file_path": "cart.py", "lineno": 14, "reason": "It never removes the item."}'


def test_returns_the_parsed_answer():
    llm = FakeLLM(GOOD_REPLY)

    result = investigate("item still visible", make_results(), llm)

    assert result["suspect"] == "remove_item"
    assert result["lineno"] == 14


def test_llm_receives_the_prompt():
    llm = FakeLLM(GOOD_REPLY)

    investigate("item still visible", make_results(), llm)

    assert len(llm.prompts) == 1
    assert "item still visible" in llm.prompts[0]


def test_prompt_sent_to_the_llm_contains_the_candidate_code():
    llm = FakeLLM(GOOD_REPLY)

    investigate("item still visible", make_results(), llm)

    assert "def remove_item(cart, name): ..." in llm.prompts[0]


def test_bad_reply_from_the_llm_is_rejected():
    llm = FakeLLM("I think the bug is in remove_item.")

    with pytest.raises(ValueError, match="not valid JSON"):
        investigate("item still visible", make_results(), llm)


def test_invented_location_is_rejected():
    reply = '{"suspect": "pay_all", "file_path": "pay.py", "lineno": 99, "reason": "x"}'
    llm = FakeLLM(reply)

    with pytest.raises(ValueError, match="not in the candidates"):
        investigate("item still visible", make_results(), llm)


def test_real_location_with_wrong_name_is_rejected():
    reply = '{"suspect": "add_item", "file_path": "cart.py", "lineno": 14, "reason": "x"}'
    llm = FakeLLM(reply)

    with pytest.raises(ValueError, match="does not match"):
        investigate("item still visible", make_results(), llm)


def test_insufficient_evidence_answer_is_accepted():
    reply = '{"suspect": null, "file_path": null, "lineno": null, "reason": "Not enough code shown."}'
    llm = FakeLLM(reply)

    result = investigate("item still visible", make_results(), llm)

    assert result["suspect"] is None
    assert result["reason"] == "Not enough code shown."


def test_path_objects_in_results_still_match():
    from pathlib import Path

    results = make_results()
    results[0]["file_path"] = Path("cart.py")
    llm = FakeLLM(GOOD_REPLY)

    result = investigate("item still visible", results, llm)

    assert result["suspect"] == "remove_item"
