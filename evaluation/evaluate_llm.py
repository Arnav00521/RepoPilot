import sys
import time

sys.path.insert(0, "src")

from evaluate import cases, hard_cases
from repopilot.analysis.analyzer import analyze_directory
from repopilot.retrieval.retriever import BM25Index
from repopilot.retrieval.embedding_retriever import EmbeddingIndex
from repopilot.retrieval.hybrid_retriever import HybridIndex
from repopilot.llm.groq_llm import GroqLLM
from repopilot.investigation.investigator import investigate

PAUSE_SECONDS = 15        # keeps us under Groq's per-minute limit
NUMBER_OF_REPORTS = None  # set to 3 for a quick trial, None for all 19


def run_case(case, index, llm):
    results = index.search(case["report"], top_k=3)

    try:
        answer = investigate(case["report"], results, llm)
    except ValueError as error:
        return "rejected", str(error)

    if answer["suspect"] is None:
        return "abstained", answer
    if answer["suspect"] == case["expected"]:
        return "correct", answer
    return "wrong", answer


def main():
    files = analyze_directory("demo_repos/shop")
    bm25 = BM25Index(files)
    embeddings = EmbeddingIndex(files)
    hybrid = HybridIndex(bm25, embeddings)
    llm = GroqLLM()

    all_cases = (cases + hard_cases)[:NUMBER_OF_REPORTS]
    counts = {"correct": 0, "wrong": 0, "abstained": 0, "rejected": 0}

    for case in all_cases:
        outcome, detail = run_case(case, hybrid, llm)
        counts[outcome] += 1
        print(outcome, "-", case["report"])
        if outcome != "correct":
            print("    expected:", case["expected"])
            print("    detail:", detail)
        time.sleep(PAUSE_SECONDS)

    print(counts)


if __name__ == "__main__":
    main()