import math

import pytest

from repopilot.analysis.analyzer import analyze_directory, get_function_details
from repopilot.retrieval import retriever
from repopilot.retrieval.retriever import STOPWORDS, BM25Index, tokenize_bm25, tokenize_text


def function(qualname, source, lineno=1):
    """A record with the fields the retriever uses."""
    return {
        "qualname": qualname,
        "source": source,
        "lineno": lineno,
        "end_lineno": lineno + source.count("\n"),
    }


def analysis(**files):
    """Build analyze_directory()-style output from lists of records."""
    return {f"{name}.py": {"functions": records, "error": None} for name, records in files.items()}


def names(results):
    return [result["qualname"] for result in results]


@pytest.mark.parametrize(
    ("text", "tokens"),
    [
        ("calculate_discount", ["calculate", "discount"]),
        ("calculateTotal", ["calculate", "total"]),
        ("PaymentService.process_payment", ["payment", "service", "process", "payment"]),
        ("HTTPServer parseURL", ["http", "server", "parse", "url"]),
        ("utf8Decoder sha256", ["utf8", "decoder", "sha256"]),
        ("__init__ MAX_VALUE", ["init", "max", "value"]),
        ("total = price*0.9  # Café!", ["total", "price", "0", "9", "café"]),
        ("", []),
    ],
)
def test_tokenize_text(text, tokens):
    assert tokenize_text(text) == tokens


def test_each_function_becomes_one_document():
    records = get_function_details(
        "class PaymentService:\n"
        "    def process_payment(self, amount):\n"
        "        return amount\n"
        "\n"
        "def refund(amount):\n"
        "    return -amount\n"
    )
    files = {"shop.py": {"functions": records, "error": None}}

    index = BM25Index(files)

    assert len(index.documents) == 2
    payment = index.documents[0]
    assert payment["path"] == "shop.py"
    assert payment["function"] == records[0]  # all the analyzer's metadata
    assert payment["text"] == (
        "PaymentService.process_payment\n"
        "    def process_payment(self, amount):\n"
        "        return amount"
    )
    assert index.errors == {}


def test_most_relevant_function_ranks_first():
    index = BM25Index(analysis(shop=[
        function("send_email", "def send_email(to):\n    pass", 1),
        function("calculate_discount", "def calculate_discount(price):\n    return price", 4),
        function("calculate_tax", "def calculate_tax(amount):\n    return amount", 7),
    ]))

    results = index.search("Discount calculation is wrong; calculate discount")

    assert names(results) == ["calculate_discount", "calculate_tax"]
    assert results[0]["score"] > results[1]["score"]


def test_result_contains_location_and_source():
    index = BM25Index(analysis(shop=[function("pay", "def pay():\n    pass", 10)]))

    [result] = index.search("pay")

    assert result.pop("score") > 0
    assert result == {
        "file_path": "shop.py",
        "lineno": 10,
        "end_lineno": 11,
        "qualname": "pay",
        "source": "def pay():\n    pass",
    }


def test_score_matches_the_bm25_formula():
    # Documents (qualname + source tokens): [alpha, x, x] and [beta, y, y, y, y].
    # The names are not "a" and "b" because "a" is a stopword and would be dropped.
    index = BM25Index(analysis(m=[function("alpha", "x x", 1), function("beta", "y y y y", 2)]))

    [result] = index.search("x")

    idf = math.log(1 + (2 - 1 + 0.5) / (1 + 0.5))
    length_factor = 1 - 0.75 + 0.75 * 3 / 4  # length 3, average (3 + 5) / 2
    assert result["score"] == pytest.approx(idf * 2 * 2.5 / (2 + 1.5 * length_factor))


def test_rare_terms_weigh_more_than_common_ones():
    index = BM25Index(analysis(m=[
        function("a", "common filler", 1),
        function("b", "rare filler", 2),
        function("c", "common filler", 3),
        function("d", "common filler", 4),
    ]))

    assert names(index.search("common rare"))[0] == "b"


def test_shorter_function_wins_when_term_counts_are_equal():
    index = BM25Index(analysis(m=[
        function("long", "refund " + "other " * 50, 1),
        function("short", "refund other", 2),
    ]))

    assert names(index.search("refund")) == ["short", "long"]


def test_repeated_query_words_do_not_change_scores():
    index = BM25Index(analysis(m=[function("pay", "def pay(): pass")]))

    assert index.search("pay pay pay") == index.search("pay")


def test_nesting_marker_is_not_searchable():
    index = BM25Index(analysis(m=[function("outer.<locals>.inner", "def inner(): pass")]))

    assert index.search("locals") == []
    assert names(index.search("outer")) == ["outer.<locals>.inner"]


def test_duplicate_names_are_kept_apart():
    source = "def clear():\n    pass"
    index = BM25Index(analysis(
        a=[function("clear", source, 1), function("clear", source, 5)],
        b=[function("clear", source, 1)],
    ))

    results = index.search("clear")

    assert [(r["file_path"], r["lineno"]) for r in results] == [("a.py", 1), ("a.py", 5), ("b.py", 1)]


def test_ties_do_not_depend_on_input_order():
    source = "def clear():\n    pass"
    files = analysis(
        b=[function("clear", source, 9), function("clear", source, 2)],
        a=[function("clear", source, 3)],
    )
    reordered = {path: files[path] for path in reversed(list(files))}

    results = BM25Index(files).search("clear")

    assert results == BM25Index(reordered).search("clear")
    assert [(r["file_path"], r["lineno"]) for r in results] == [("a.py", 3), ("b.py", 2), ("b.py", 9)]


@pytest.mark.parametrize("query", ["", "   \n", "!!! ___ ...", "nothingmatches"])
def test_query_without_matches_returns_nothing(query):
    index = BM25Index(analysis(m=[function("pay", "def pay(): pass")]))

    assert index.search(query) == []


@pytest.mark.parametrize("files", [{}, analysis(empty=[])], ids=["no-files", "no-functions"])
def test_empty_index_returns_nothing(files):
    assert BM25Index(files).search("pay") == []


def test_top_k_limits_results():
    index = BM25Index(analysis(m=[function("pay", "def pay(): pass", n) for n in range(1, 9)]))

    assert len(index.search("pay")) == 5
    assert len(index.search("pay", top_k=2)) == 2
    assert len(index.search("pay", top_k=100)) == 8


@pytest.mark.parametrize(
    ("top_k", "error"),
    [(0, ValueError), (-1, ValueError), (1.5, TypeError), ("3", TypeError), (None, TypeError), (True, TypeError)],
)
def test_invalid_top_k_is_rejected(top_k, error):
    with pytest.raises(error, match="top_k"):
        BM25Index({}).search("pay", top_k=top_k)


def test_indexes_analyzer_output_and_keeps_errors(tmp_path):
    good = tmp_path / "payments.py"
    broken = tmp_path / "broken.py"
    good.write_text(
        "class PaymentService:\n"
        "    def process_payment(self, amount):\n"
        "        return amount\n",
        encoding="utf-8",
    )
    broken.write_text("def broken(:\n", encoding="utf-8")
    files = analyze_directory(str(tmp_path))
    # Deleting the sources proves the retriever does not read them again.
    good.unlink()
    broken.unlink()

    index = BM25Index(files)
    [result] = index.search("payment fails")

    assert result["qualname"] == "PaymentService.process_payment"
    assert (result["file_path"], result["lineno"], result["end_lineno"]) == (str(good), 2, 3)
    assert list(index.errors) == [str(broken)]
    assert index.errors[str(broken)]["type"] == "SyntaxError"


# --- stopword filtering -------------------------------------------------------


def test_tokenize_bm25_removes_stopwords():
    assert tokenize_bm25("The cart is in the shop and it is empty") == ["cart", "shop", "empty"]


@pytest.mark.parametrize("word", ["not", "no", "never", "without"])
def test_negation_words_are_not_stopwords(word):
    assert word not in STOPWORDS
    assert tokenize_bm25(f"Payment {word} received") == ["payment", word, "received"]


def test_tokenize_bm25_still_splits_snake_case_and_camel_case():
    assert tokenize_bm25("calculate_total and calculateTotal") == ["calculate", "total", "calculate", "total"]
    assert tokenize_bm25("HTTPServer of parseURL") == ["http", "server", "parse", "url"]


def test_tokenize_text_itself_still_keeps_stopwords():
    # embedding_retriever.py relies on tokenize_text() for query validation.
    assert tokenize_text("the cart is in the shop") == ["the", "cart", "is", "in", "the", "shop"]


def test_indexed_documents_do_not_contain_stopwords():
    index = BM25Index(analysis(m=[function("pay_the_bill", "refund of the total")]))

    counts = index.documents[0]["term_counts"]

    assert set(counts) == {"pay", "bill", "refund", "total"}
    assert index.documents[0]["length"] == 4


def test_query_made_only_of_stopwords_matches_nothing():
    index = BM25Index(analysis(m=[function("pay", "def pay(): return the_total")]))

    assert index.search("the of is in") == []


def test_bm25_uses_the_filtered_tokenizer_for_documents_and_query(monkeypatch):
    seen = []

    def spy(text):
        seen.append(text)
        return retriever.tokenize_text(text)

    monkeypatch.setattr(retriever, "tokenize_bm25", spy)

    index = BM25Index(analysis(m=[function("pay", "def pay(): pass")]))
    index.search("payment fails")

    assert seen == ["pay\ndef pay(): pass", "payment fails"]
