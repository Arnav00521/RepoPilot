from repopilot.prompt_builder import build_prompt


def test_prompt_contains_the_bug_report():
    results = [{"qualname": "f", "source": "def f(): pass"}]

    prompt = build_prompt("payment failed", results)

    assert "payment failed" in prompt


def test_prompt_contains_the_function_source():
    results = [{"qualname": "f", "source": "def f(): pass"}]

    prompt = build_prompt("payment failed", results)

    assert "def f(): pass" in prompt

def test_functions_are_numbered_in_order():
    results = [
        {"qualname": "first_function", "source": "def first_function(): pass"},
        {"qualname": "second_function", "source": "def second_function(): pass"},
    ]

    prompt = build_prompt("some bug", results)

    assert "[1] first_function" in prompt
    assert "[2] second_function" in prompt