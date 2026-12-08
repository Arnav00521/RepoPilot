from repopilot.repair.edit_parser import REQUIRED_KEYS
from repopilot.repair.repair_prompt import REPAIR_INSTRUCTIONS, build_repair_prompt


SUSPECT = {
    "file_path": "discounts.py",
    "lineno": 19,
    "end_lineno": 24,
    "source": "def calculate_bulk_discount(quantity, unit_price):\n    if quantity > 10:\n        pass",
}
BUG_REPORT = "I bought exactly ten pens and got no bulk discount"
TEST_OUTPUT = "assert 20.0 == 19.0"


def make_prompt():
    return build_repair_prompt(BUG_REPORT, SUSPECT, TEST_OUTPUT)


def test_prompt_contains_the_bug_report():
    assert BUG_REPORT in make_prompt()


def test_prompt_contains_the_suspect_code():
    assert SUSPECT["source"] in make_prompt()


def test_prompt_contains_the_file_path_and_line_numbers():
    prompt = make_prompt()

    assert "file_path: discounts.py" in prompt
    assert "lines: 19-24" in prompt


def test_prompt_contains_the_test_output():
    assert TEST_OUTPUT in make_prompt()


def test_code_is_fenced_between_begin_and_end_markers():
    prompt = make_prompt()

    begin = prompt.index("BEGIN CODE")
    end = prompt.index("END CODE")
    assert begin < prompt.index(SUSPECT["source"]) < end


def test_test_output_is_fenced_between_begin_and_end_markers():
    prompt = make_prompt()

    begin = prompt.index("BEGIN OUTPUT")
    end = prompt.index("END OUTPUT")
    assert begin < prompt.index(TEST_OUTPUT) < end


def test_parts_come_in_the_expected_order():
    prompt = make_prompt()

    positions = [
        prompt.index(BUG_REPORT),
        prompt.index("BEGIN CODE"),
        prompt.index("BEGIN OUTPUT"),
        prompt.index(REPAIR_INSTRUCTIONS),
    ]
    assert positions == sorted(positions)


def test_prompt_ends_with_the_instructions():
    assert make_prompt().endswith(REPAIR_INSTRUCTIONS)


def test_instructions_ask_for_json_only_and_untrusted_data():
    assert "ONLY valid JSON" in REPAIR_INSTRUCTIONS
    assert "untrusted data" in REPAIR_INSTRUCTIONS
    assert "exactly once" in REPAIR_INSTRUCTIONS


def test_json_example_has_every_key_that_parse_edit_requires():
    example = REPAIR_INSTRUCTIONS.split("using exactly these keys:")[1]

    for key in REQUIRED_KEYS:
        assert f'"{key}":' in example
