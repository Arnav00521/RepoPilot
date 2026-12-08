import pytest

from repopilot.retrieval.hybrid_retriever import HybridIndex, rrf_scores


class StubIndex:
    """Returns a fixed ranking, whatever the query."""

    def __init__(self, *names):
        self.names = names

    def search(self, query, top_k=5):
        # The line number comes from the name, so one function has one position
        # in every index, as it would in a real file.
        return [
            {"file_path": "f.py", "lineno": sum(map(ord, name)), "end_lineno": 0, "qualname": name,
             "score": 1.0, "source": f"def {name}(): pass"}
            for name in self.names
        ][:top_k]


def names(results):
    return [r["qualname"] for r in results]


def test_rrf_scores_match_the_hand_calculation():
    scores = rrf_scores([["a", "b", "c"], ["b", "c", "a"]])

    assert scores["a"] == pytest.approx(1 / 61 + 1 / 63)
    assert scores["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert scores["c"] == pytest.approx(1 / 63 + 1 / 62)
    assert sorted(scores, key=scores.get, reverse=True) == ["b", "a", "c"]


def test_item_in_only_one_list_still_scores():
    assert rrf_scores([["a"], ["b"]]) == {"a": pytest.approx(1 / 61), "b": pytest.approx(1 / 61)}


def test_no_rankings_gives_no_scores():
    assert rrf_scores([]) == {}


def test_function_found_by_both_beats_each_ones_own_favourite():
    bm25 = StubIndex("only_bm25", "both")
    embeddings = StubIndex("only_embeddings", "both")

    assert names(HybridIndex(bm25, embeddings).search("q")) == ["both", "only_bm25", "only_embeddings"]


def test_result_keeps_the_usual_fields_with_the_rrf_score():
    [result] = HybridIndex(StubIndex("pay"), StubIndex("pay")).search("q", top_k=1)

    assert result["score"] == pytest.approx(2 / 61)
    assert {key: result[key] for key in result if key != "score"} == {
        "file_path": "f.py", "lineno": sum(map(ord, "pay")), "end_lineno": 0, "qualname": "pay",
        "source": "def pay(): pass",
    }


def test_same_name_in_different_places_is_not_merged():
    class Two:
        def search(self, query, top_k=5):
            return [{"file_path": p, "lineno": 1, "end_lineno": 1, "qualname": "clear",
                     "score": 1.0, "source": ""} for p in ("a.py", "b.py")]

    results = HybridIndex(Two(), Two()).search("q")

    assert [r["file_path"] for r in results] == ["a.py", "b.py"]


def test_top_k_limits_results_and_both_indexes_are_asked_for_more():
    asked = []

    class Spy(StubIndex):
        def search(self, query, top_k=5):
            asked.append(top_k)
            return super().search(query, top_k)

    results = HybridIndex(Spy("a", "b", "c"), Spy("c", "b", "a")).search("q", top_k=2)

    assert len(results) == 2
    assert asked == [20, 20]


def test_no_results_from_either_index():
    assert HybridIndex(StubIndex(), StubIndex()).search("q") == []


@pytest.mark.parametrize(("top_k", "error"), [(0, ValueError), (1.5, TypeError), (True, TypeError)])
def test_invalid_top_k_is_rejected(top_k, error):
    with pytest.raises(error, match="top_k"):
        HybridIndex(StubIndex(), StubIndex()).search("q", top_k=top_k)
