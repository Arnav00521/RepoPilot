import ast
import textwrap
from types import SimpleNamespace

import pytest

from repopilot.analysis import analyzer
from repopilot.analysis.analyzer import analyze_directory, analyze_file, get_function_details

SAMPLE = (
    "class PaymentService:\n"
    "    def process_payment(self, amount):\n"
    "        return amount * 1.18\n"
    "\n"
    "def calculate_discount(price):\n"
    "    return price * 0.9\n"
)


def test_analyze_file_extracts_functions_and_methods(tmp_path):
    path = tmp_path / "sample.py"
    path.write_bytes(SAMPLE.encode("utf-8"))

    result = analyze_file(path)

    assert result["error"] is None
    assert result["functions"] == [
        {
            "name": "process_payment",
            "qualname": "PaymentService.process_payment",
            "class": "PaymentService",
            "is_async": False,
            "signature": "(self, amount)",
            "lineno": 2,
            "end_lineno": 3,
            "source": "    def process_payment(self, amount):\n        return amount * 1.18",
        },
        {
            "name": "calculate_discount",
            "qualname": "calculate_discount",
            "class": None,
            "is_async": False,
            "signature": "(price)",
            "lineno": 5,
            "end_lineno": 6,
            "source": "def calculate_discount(price):\n    return price * 0.9",
        },
    ]


def test_analyze_file_decodes_utf8_regardless_of_locale(tmp_path):
    # Plain open() uses the locale encoding (cp1252 on most Windows setups),
    # which garbles "é" and "✓" and cannot decode "Á" or "←" at all.
    source = "def greet():\n    return 'café ✓ Á ←'\n"
    path = tmp_path / "unicode.py"
    path.write_bytes(source.encode("utf-8"))

    result = analyze_file(path)

    assert result["error"] is None
    assert result["functions"][0]["source"] == "def greet():\n    return 'café ✓ Á ←'"


@pytest.mark.parametrize(
    "content",
    [
        b"\xef\xbb\xbf" + "def f():\n    return 'é'\n".encode("utf-8"),
        "# -*- coding: latin-1 -*-\ndef f():\n    return 'é'\n".encode("latin-1"),
    ],
    ids=["utf8-bom", "latin1-declaration"],
)
def test_analyze_file_honours_bom_and_encoding_declaration(tmp_path, content):
    path = tmp_path / "encoded.py"
    path.write_bytes(content)

    result = analyze_file(path)

    assert result["error"] is None
    assert result["functions"][0]["source"] == "def f():\n    return 'é'"


@pytest.mark.parametrize(
    ("code", "error_type", "lineno"),
    [
        ("def broken(:\n    pass\n", "SyntaxError", 1),
        ("def f():\nreturn 1\n", "IndentationError", 2),
    ],
)
def test_analyze_file_reports_syntax_errors(tmp_path, capsys, code, error_type, lineno):
    path = tmp_path / "broken.py"
    path.write_bytes(code.encode("utf-8"))

    result = analyze_file(path)

    assert result["functions"] == []
    assert result["error"]["type"] == error_type
    assert result["error"]["message"]
    assert result["error"]["lineno"] == lineno
    assert isinstance(result["error"]["offset"], int)
    assert capsys.readouterr().out == ""  # reported in the result, not printed


@pytest.mark.parametrize(
    ("content", "error_type"),
    [
        # Invalid UTF-8 after the first two lines fails while reading.
        (b"x = 1\ny = 2\nz = '\xff'\n", "UnicodeDecodeError"),
        # In the first two lines, tokenize treats it as a bad encoding declaration.
        (b"x = '\xff'\n", "SyntaxError"),
        (b"# -*- coding: no-such-codec -*-\nx = 1\n", "SyntaxError"),
        (b"# coding: rot13\nx = 1\n", "LookupError"),
        (b"x = 1\x00\n", "SyntaxError"),
    ],
    ids=["invalid-utf8", "invalid-utf8-in-header", "unknown-encoding", "non-text-codec", "null-byte"],
)
def test_analyze_file_reports_undecodable_files(tmp_path, content, error_type):
    path = tmp_path / "bad.py"
    path.write_bytes(content)

    result = analyze_file(path)

    assert result["functions"] == []
    assert result["error"]["type"] == error_type
    assert result["error"]["message"]


def test_analyze_file_reports_missing_file(tmp_path):
    result = analyze_file(tmp_path / "missing.py")

    assert result["functions"] == []
    assert result["error"]["type"] == "FileNotFoundError"
    assert result["error"]["lineno"] is None
    assert result["error"]["offset"] is None


def test_analyze_file_reports_permission_error(tmp_path, monkeypatch):
    # A real unreadable file can't be created reliably (Windows ignores chmod,
    # root ignores permissions), so simulate the failing open.
    def deny(path):
        raise PermissionError(13, "Permission denied", str(path))

    monkeypatch.setattr(analyzer, "tokenize", SimpleNamespace(open=deny))

    result = analyze_file(tmp_path / "locked.py")

    assert result["functions"] == []
    assert result["error"]["type"] == "PermissionError"
    assert "Permission denied" in result["error"]["message"]


@pytest.mark.parametrize("exception", [RecursionError, MemoryError])
def test_analyze_file_reports_parser_limits(tmp_path, monkeypatch, exception):
    # ast.parse() raises these for extremely deeply nested code, but the depth
    # that triggers them varies between Python versions, so simulate it.
    def too_deep(code):
        raise exception("too deeply nested")

    path = tmp_path / "generated.py"
    path.write_bytes(b"x = 1\n")
    monkeypatch.setattr(analyzer, "get_function_details", too_deep)

    result = analyze_file(path)

    assert result["functions"] == []
    assert result["error"]["type"] == exception.__name__


def test_analyze_directory_continues_past_bad_files(tmp_path):
    good = tmp_path / "good.py"
    broken = tmp_path / "broken.py"
    undecodable = tmp_path / "pkg" / "undecodable.py"
    undecodable.parent.mkdir()
    good.write_bytes(SAMPLE.encode("utf-8"))
    broken.write_bytes(b"def broken(:\n")
    undecodable.write_bytes(b"x = 1\ny = 2\nz = '\xff'\n")
    (tmp_path / "notes.txt").write_bytes(b"not python")

    results = analyze_directory(str(tmp_path))

    assert set(results) == {str(good), str(broken), str(undecodable)}
    assert results[str(good)]["error"] is None
    assert "calculate_discount" in [f["qualname"] for f in results[str(good)]["functions"]]
    assert results[str(broken)]["error"]["type"] == "SyntaxError"
    assert results[str(undecodable)]["error"]["type"] == "UnicodeDecodeError"


# --- get_function_details: traversal and record contents ---------------------


def extract(code):
    """Run get_function_details() on an indented triple-quoted snippet."""
    return get_function_details(textwrap.dedent(code))


def test_nested_classes_and_functions_get_qualified_names():
    functions = extract("""
        class Outer:
            class Inner:
                def method(self):
                    pass

            def helper_method(self):
                def helper():
                    pass

        def outer():
            class Local:
                def m(self):
                    pass

            def inner():
                pass
    """)

    assert [(f["name"], f["qualname"], f["class"]) for f in functions] == [
        ("method", "Outer.Inner.method", "Outer.Inner"),
        ("helper_method", "Outer.helper_method", "Outer"),
        ("helper", "Outer.helper_method.<locals>.helper", None),
        ("outer", "outer", None),
        ("m", "outer.<locals>.Local.m", "outer.<locals>.Local"),
        ("inner", "outer.<locals>.inner", None),
    ]


def test_async_functions_and_methods_are_found():
    functions = extract("""
        async def fetch(url):
            pass

        class Client:
            async def get(self):
                pass

            def close(self):
                pass
    """)

    assert [(f["qualname"], f["is_async"]) for f in functions] == [
        ("fetch", True),
        ("Client.get", True),
        ("Client.close", False),
    ]


def test_decorators_are_included_in_line_range_and_source():
    cached, name = get_function_details(
        "import functools\n"
        "\n"
        "@functools.lru_cache(\n"
        "    maxsize=None,\n"
        ")\n"
        "@staticmethod\n"
        "def cached(x):\n"
        "    return x\n"
        "\n"
        "class Service:\n"
        "    @property\n"
        "    def name(self):\n"
        "        return 'svc'\n"
    )

    assert (cached["lineno"], cached["end_lineno"]) == (3, 8)
    assert cached["source"] == (
        "@functools.lru_cache(\n"
        "    maxsize=None,\n"
        ")\n"
        "@staticmethod\n"
        "def cached(x):\n"
        "    return x"
    )
    assert (name["lineno"], name["end_lineno"]) == (11, 13)
    assert name["source"] == "    @property\n    def name(self):\n        return 'svc'"


@pytest.mark.parametrize(
    ("code", "signature"),
    [
        ("def f(): pass", "()"),
        ("def f(*, key): pass", "(*, key)"),
        (
            "def f(a, /, b: int = 1, *args: str, c, d=None, **kw) -> dict[str, int]: pass",
            "(a, /, b: int=1, *args: str, c, d=None, **kw) -> dict[str, int]",
        ),
        ("class C:\n    def m(self, x) -> None: pass", "(self, x) -> None"),
    ],
    ids=["no-arguments", "keyword-only", "all-argument-kinds", "method"],
)
def test_signature_is_complete(code, signature):
    assert get_function_details(code)[0]["signature"] == signature


def test_definitions_sharing_a_qualname_are_all_kept():
    functions = extract("""
        class Temperature:
            @property
            def celsius(self):
                return self._c

            @celsius.setter
            def celsius(self, value):
                self._c = value

        if sys.platform == "win32":
            def clear():
                pass
        else:
            def clear():
                pass
    """)

    assert [(f["qualname"], f["signature"], f["lineno"]) for f in functions] == [
        ("Temperature.celsius", "(self)", 3),
        ("Temperature.celsius", "(self, value)", 7),
        ("clear", "()", 12),
        ("clear", "()", 15),
    ]


def test_functions_inside_control_flow_blocks_are_found():
    functions = extract("""
        try:
            import ujson as json
        except ImportError:
            def fallback_loads(s):
                pass
        else:
            def fast_loads(s):
                pass
        finally:
            def cleanup():
                pass

        if TYPE_CHECKING:
            def typed():
                pass
        elif DEBUG:
            def debug():
                pass

        with lock:
            def locked():
                pass

        for _ in items:
            def looped():
                pass

        while running:
            def waiting():
                pass

        match command:
            case "go":
                def go():
                    pass

        class Config:
            if DEBUG:
                def verbose(self):
                    pass
    """)

    assert [(f["qualname"], f["class"]) for f in functions] == [
        ("fallback_loads", None),
        ("fast_loads", None),
        ("cleanup", None),
        ("typed", None),
        ("debug", None),
        ("locked", None),
        ("looped", None),
        ("waiting", None),
        ("go", None),
        ("Config.verbose", "Config"),
    ]


def test_long_elif_chain_does_not_hit_the_recursion_limit():
    # Each elif is an ast.If nested inside the previous one, so 1,200 branches
    # nest about 1,200 levels deep: past Python's default recursion limit of
    # 1,000, which a recursive traversal would exceed.
    branches = "".join(f"elif x == {i}:\n    pass\n" for i in range(1, 1200))
    code = "if x == 0:\n    pass\n" + branches + "else:\n    def handler():\n        pass\n"

    functions = get_function_details(code)

    assert [f["qualname"] for f in functions] == ["handler"]
    assert functions[0]["source"] == "    def handler():\n        pass"


def test_records_are_in_source_order_and_lambdas_are_ignored():
    functions = extract("""
        def first():
            def second():
                pass

        square = lambda x: x * x

        class A:
            def third(self):
                pass

        def fourth():
            pass
    """)

    assert [f["name"] for f in functions] == ["first", "second", "third", "fourth"]


def test_source_is_not_shifted_by_form_feeds_or_line_separators():
    # str.splitlines() treats these as line breaks but Python does not, which
    # used to shift the source of every function after them.
    code = (
        "def a():\n"
        "    return 1\n"
        "\x0c\n"
        "class B:\n"
        "    # a line separator \N{LINE SEPARATOR} inside a comment\n"
        "    def c(self):\n"
        "        return 2\n"
    )

    a, c = get_function_details(code)

    assert a["source"] == "def a():\n    return 1"
    assert (c["lineno"], c["source"]) == (6, "    def c(self):\n        return 2")


def test_every_source_spans_its_line_range_and_parses():
    functions = extract("""
        import functools

        @functools.cache
        def top(a, *args, **kwargs):
            return a

        class Outer:
            class Inner:
                @staticmethod
                async def method(x):
                    def helper():
                        return x
                    return helper

            def __init__(self):
                if True:
                    def maybe():
                        pass
    """)

    assert len(functions) == 5
    for record in functions:
        assert record["source"].count("\n") == record["end_lineno"] - record["lineno"]
        ast.parse(textwrap.dedent(record["source"]))  # a complete, valid definition
