"""Rank the functions of a repository against a bug report using BM25."""

import math
import re
from collections import Counter

# Runs of letters and digits. "_" is left out, so snake_case splits here.
WORD = re.compile(r"[^\W_]+")
# The empty position inside a camelCase word: "calculate|Total", "HTTP|Server".
CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
STOPWORDS = frozenset(
    "a an the and or but if of to in on at for with from by as is are was were be been "
    "it its this that these those i me my we our you your they them their do does did "
    "has have had so than then there when while what which who will would can "
    "could should just got get still also into about".split()
)


def tokenize_text(text):
    """Split text or code into lowercase search tokens."""
    tokens = []
    for word in WORD.findall(text):
        # Split on case changes first: lowercasing would erase them.
        tokens.extend(part.lower() for part in CAMEL_BOUNDARY.split(word))
    return tokens


def tokenize_bm25(text):
    """Like tokenize_text(), but without stopwords. Used by BM25 only."""
    return [token for token in tokenize_text(text) if token not in STOPWORDS]


class BM25Index:
    """A searchable index in which each function is one document.

    `analysis_results` is the dictionary returned by analyze_directory().
    Nothing is read from disk. Files that failed analysis are listed in
    `errors`, keyed by file path.

    Each entry of `documents` is a dict with:
        "path"         the file the function is in
        "text"         what gets searched: the function's qualname and source
        "function"     the analyzer's record for the function, unchanged
        "term_counts"  how often each token occurs in "text"
        "length"       how many tokens "text" has
    A document is identified by its path and starting line, not its qualname:
    qualnames can repeat, e.g. a property's getter and setter.

    k1 controls how much repeating a term keeps adding to the score.
    b controls how strongly long functions are penalised (0 = not at all).
    """

    def __init__(self, analysis_results, k1=1.5, b=0.75):
        self.k1 = k1
        self.b = b
        self.errors = {}
        self.documents = []

        for file_path, result in analysis_results.items():
            if result["error"] is not None:
                self.errors[file_path] = result["error"]
            for function in result["functions"]:
                # "<locals>" marks nesting; it is not a word from the code.
                qualname = function["qualname"].replace("<locals>", "")
                text = qualname + "\n" + function["source"]
                tokens = tokenize_bm25(text)
                self.documents.append({
                    "path": file_path,
                    "text": text,
                    "function": function,
                    "term_counts": Counter(tokens),
                    "length": len(tokens),
                })

        total_length = sum(document["length"] for document in self.documents)
        self.average_length = total_length / len(self.documents) if self.documents else 0.0

        # In how many documents does each term appear?
        self.document_frequency = Counter()
        for document in self.documents:
            self.document_frequency.update(document["term_counts"].keys())

    def search(self, query, top_k=5):
        """Return up to `top_k` matching functions, best first.

        Functions sharing no token with the query are left out, so the list
        can be shorter than `top_k`, or empty. Equal scores are ordered by
        file path, then starting line. Raises TypeError if `top_k` is not an
        integer and ValueError if it is less than 1.
        """
        # bool is a subclass of int, so True would otherwise pass as 1.
        if not isinstance(top_k, int) or isinstance(top_k, bool):
            raise TypeError(f"top_k must be an integer, got {type(top_k).__name__}")
        if top_k < 1:
            raise ValueError(f"top_k must be at least 1, got {top_k}")

        # Drop repeated query words but keep their order. A set would add the
        # scores up in an order that can change from one run to the next.
        terms = list(dict.fromkeys(tokenize_bm25(query)))

        results = []
        for document in self.documents:
            score = self._score(terms, document)
            if score > 0:
                function = document["function"]
                results.append({
                    "file_path": document["path"],
                    "lineno": function["lineno"],
                    "end_lineno": function["end_lineno"],
                    "qualname": function["qualname"],
                    "score": score,
                    "source": function["source"],
                })

        results.sort(key=lambda r: (-r["score"], str(r["file_path"]), r["lineno"]))
        return results[:top_k]

    def _score(self, terms, document):
        score = 0.0
        for term in terms:
            frequency = document["term_counts"][term]  # a Counter gives 0 if absent
            if frequency == 0:
                continue
            # Rare terms weigh more. The "1 +" (as in Lucene) keeps the weight
            # positive even for a term found in most documents.
            containing = self.document_frequency[term]
            idf = math.log(1 + (len(self.documents) - containing + 0.5) / (containing + 0.5))
            # Longer-than-average documents need more occurrences to score the same.
            length_factor = 1 - self.b + self.b * document["length"] / self.average_length
            score += idf * frequency * (self.k1 + 1) / (frequency + self.k1 * length_factor)
        return score
