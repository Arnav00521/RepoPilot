"""Combine the BM25 and embedding rankings with Reciprocal Rank Fusion (RRF)."""


def rrf_scores(rankings, k=60):
    """Add up RRF points for every item.

    `rankings` is a list of ranked lists (best first). An item earns
    1 / (k + position) from each list it appears in, and nothing from a list
    it is missing from. The k keeps first place from dominating.
    """
    scores = {}
    for items in rankings:
        for position, item in enumerate(items, start=1):
            scores[item] = scores.get(item, 0) + 1 / (k + position)
    return scores


class HybridIndex:
    """Searches with two indexes and fuses their rankings.

    `bm25_index` and `embedding_index` are any objects with
    search(query, top_k) returning the usual result dictionaries.
    """

    def __init__(self, bm25_index, embedding_index):
        self.indexes = [bm25_index, embedding_index]

    def search(self, query, top_k=5, depth=20, k=60):
        """Return the `top_k` best functions after fusing both rankings.

        Each index is asked for its top `depth` results (at least `top_k`),
        so the two lists have a chance to overlap. The score in each result
        is the RRF total, which is small (about 0.03 at most) and is not
        comparable with BM25 or cosine scores.
        """
        # bool is a subclass of int, so True would otherwise pass as 1.
        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise TypeError(f"top_k must be an integer, got {type(top_k).__name__}")
        if top_k < 1:
            raise ValueError(f"top_k must be at least 1, got {top_k}")

        rankings = []
        found = {}  # (file path, start line) -> result, so same-named functions stay apart
        for index in self.indexes:
            keys = []
            for result in index.search(query, top_k=max(depth, top_k)):
                key = (result["file_path"], result["lineno"])
                keys.append(key)
                found.setdefault(key, result)
            rankings.append(keys)

        scores = rrf_scores(rankings, k)
        fused = [dict(found[key], score=score) for key, score in scores.items()]
        fused.sort(key=lambda r: (-r["score"], str(r["file_path"]), r["lineno"]))
        return fused[:top_k]
