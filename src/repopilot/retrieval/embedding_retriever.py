"""Rank the functions of a repository against a bug report using embeddings."""

import numpy as np

from repopilot.retrieval.retriever import tokenize_text

DEFAULT_MODEL = "all-MiniLM-L6-v2"


class EmbeddingIndex:
    """A searchable index in which each function is one embedding.

    `analysis_results` is the dictionary returned by analyze_directory().
    Files that failed analysis are listed in `errors`, keyed by file path.

    `model` is anything with an encode(list_of_texts) method returning one
    row of numbers per text. By default the DEFAULT_MODEL is loaded.
    """

    def __init__(self, analysis_results, model=None):
        if model is None:
            # Imported here because it is slow, and not needed when a model
            # is passed in (as the tests do).
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(DEFAULT_MODEL)
        self.model = model
        self.errors = {}
        self.documents = []

        for file_path, result in analysis_results.items():
            if result["error"] is not None:
                self.errors[file_path] = result["error"]
            for function in result["functions"]:
                self.documents.append((file_path, function))

        # A fixed order, so results don't depend on how the files were scanned.
        self.documents.sort(key=lambda d: (str(d[0]), d[1]["lineno"]))

        # Encode every function once, here, rather than on every search.
        texts = [
            function["qualname"].replace("<locals>.", "") + "\n" + function["source"]
            for _, function in self.documents
        ]
        self.vectors = self._encode(texts) if texts else None

    def search(self, query, top_k=5):
        """Return the `top_k` most similar functions, best first.

        The score is the cosine similarity, from -1 to 1. Unlike BM25, every
        function gets a score, so an unrelated query still returns results.
        A query with no letters or digits returns nothing. Equal scores are
        ordered by file path, then starting line.
        """
        # bool is a subclass of int, so True would otherwise pass as 1.
        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise TypeError(f"top_k must be an integer, got {type(top_k).__name__}")
        if top_k < 1:
            raise ValueError(f"top_k must be at least 1, got {top_k}")
        if not self.documents or not tokenize_text(query):
            return []

        query_vector = self._encode([query])[0]

        results = []
        for (file_path, function), vector in zip(self.documents, self.vectors):
            results.append({
                "file_path": file_path,
                "lineno": function["lineno"],
                "end_lineno": function["end_lineno"],
                "qualname": function["qualname"],
                # Both vectors have length 1, so the dot product is the cosine.
                "score": float(np.dot(vector, query_vector)),
                "source": function["source"],
            })

        results.sort(key=lambda r: (-r["score"], str(r["file_path"]), r["lineno"]))
        return results[:top_k]

    def _encode(self, texts):
        """Encode `texts` and scale each vector to length 1."""
        vectors = np.asarray(self.model.encode(texts), dtype=float)
        lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
        lengths[lengths == 0] = 1  # leave an all-zero vector as it is
        return vectors / lengths
