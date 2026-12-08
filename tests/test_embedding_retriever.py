import pytest

from repopilot.retrieval.embedding_retriever import EmbeddingIndex


class FakeModel:
    """Stands in for a real model: each text's vector is chosen by a keyword."""

    VECTORS = {
        "discount": [3.0, 0.0],
        "tax": [1.0, 1.0],
        "email": [0.0, 5.0],
        "blank": [0.0, 0.0],
    }

    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(list(texts))
        return [next(v for word, v in self.VECTORS.items() if word in text) for text in texts]


def function(qualname, lineno=1):
    return {
        "qualname": qualname,
        "source": f"def {qualname}():\n    pass",
        "lineno": lineno,
        "end_lineno": lineno + 1,
    }


def analysis(**files):
    return {f"{name}.py": {"functions": records, "error": None} for name, records in files.items()}


SHOP = analysis(shop=[function("send_email", 1), function("add_tax", 4), function("discount", 7)])


def test_results_are_ranked_by_cosine_similarity():
    results = EmbeddingIndex(SHOP, model=FakeModel()).search("discount is wrong")

    assert [r["qualname"] for r in results] == ["discount", "add_tax", "send_email"]
    # Vector length must not matter, only direction.
    assert [r["score"] for r in results] == pytest.approx([1.0, 2 ** -0.5, 0.0])


def test_result_has_the_same_fields_as_bm25():
    [result] = EmbeddingIndex(SHOP, model=FakeModel()).search("discount", top_k=1)

    assert result.pop("score") == pytest.approx(1.0)
    assert result == {
        "file_path": "shop.py",
        "lineno": 7,
        "end_lineno": 8,
        "qualname": "discount",
        "source": "def discount():\n    pass",
    }


def test_functions_are_encoded_only_once():
    model = FakeModel()
    index = EmbeddingIndex(SHOP, model=model)

    index.search("discount")
    index.search("email")

    assert [len(call) for call in model.calls] == [3, 1, 1]


def test_ties_are_ordered_by_path_then_line():
    files = analysis(b=[function("tax", 9), function("tax", 2)], a=[function("tax", 3)])

    results = EmbeddingIndex(files, model=FakeModel()).search("tax")

    assert [(r["file_path"], r["lineno"]) for r in results] == [("a.py", 3), ("b.py", 2), ("b.py", 9)]


def test_zero_vector_scores_zero():
    [result] = EmbeddingIndex(analysis(m=[function("blank")]), model=FakeModel()).search("tax")

    assert result["score"] == 0.0


@pytest.mark.parametrize("query", ["", "  \n", "!!!"])
def test_empty_query_returns_nothing(query):
    assert EmbeddingIndex(SHOP, model=FakeModel()).search(query) == []


def test_empty_index_never_calls_the_model():
    model = FakeModel()

    assert EmbeddingIndex({}, model=model).search("tax") == []
    assert model.calls == []


@pytest.mark.parametrize(("top_k", "error"), [(0, ValueError), (1.5, TypeError), (True, TypeError)])
def test_invalid_top_k_is_rejected(top_k, error):
    with pytest.raises(error, match="top_k"):
        EmbeddingIndex({}, model=FakeModel()).search("tax", top_k=top_k)


def test_analysis_errors_are_kept():
    error = {"type": "SyntaxError", "message": "bad", "lineno": 1, "offset": 1}
    files = {"broken.py": {"functions": [], "error": error}}

    assert EmbeddingIndex(files, model=FakeModel()).errors == {"broken.py": error}
