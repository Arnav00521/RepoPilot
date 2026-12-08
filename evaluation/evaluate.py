import sys
sys.path.insert(0, "src")   # so Python can find the repopilot package

from repopilot.analysis.analyzer import analyze_directory
from repopilot.retrieval.retriever import BM25Index
from repopilot.retrieval.embedding_retriever import EmbeddingIndex
from repopilot.retrieval.hybrid_retriever import HybridIndex

cases = [
    {"report": "Payment done, but no notification received", "expected": "send_order_confirmation"},
    {"report": "Deleted an item from cart but it's still visible", "expected": "remove_item"},
    {"report": "Cart page shows the item gone, but the bill still charges for it", "expected": "cart_subtotal"},
    {"report": "Entered my discount code but nothing got cheaper", "expected": "apply_coupon"},
    {"report": "Bought 12 of the same pen and got no bulk price", "expected": "calculate_bulk_discount"},
    {"report": "I was charged more tax than I should have been", "expected": "calculate_tax"},
    {"report": "My card number is correct but checkout keeps rejecting it", "expected": "process_payment"},
    {"report": "I got back more money than I originally paid", "expected": "refund_payment"},
    {"report": "I can't get into my account even with the right password", "expected": "check_login"},
    {"report": "My order was cancelled even though it had already been sent out", "expected": "cancel_order"},
    {"report": "Express parcel arrived later than the date promised", "expected": "estimate_delivery_date"},
    {"report": "Someone signed up with a made-up email address and it let them", "expected": "validate_email"},
]


# Harder reports: written the way a customer talks, avoiding words used in the code.
hard_cases = [
    {"report": "I got my cash returned and then it happened a second time", "expected": "refund_payment"},
    {"report": "The app won't let me in", "expected": "check_login"},
    {"report": "Two accounts got made for the same person", "expected": "register_user"},
    {"report": "Bought a dozen and nothing was knocked off", "expected": "calculate_bulk_discount"},
    {"report": "Stuff I threw out of my basket keeps coming back", "expected": "remove_item"},
    {"report": "My parcel left the warehouse but I never got a way to follow it", "expected": "send_shipping_update"},
    {"report": "The package turned up a week after I ordered, not when it said", "expected": "estimate_delivery_date"},
]


def find_rank(names, expected):
    """Position (1 = first) of `expected` in `names`, or None if it's missing."""
    for position, name in enumerate(names, start=1):
        if name == expected:
            return position
    return None


def hit_at(rank, k):
    """True if the correct answer was in the top k."""
    if rank is None:
        return False
    return rank <= k


def reciprocal_rank(rank):
    """1 divided by the rank, or 0 if the answer wasn't found."""
    if rank is None:
        return 0
    return 1 / rank


def evaluate(index, cases, k=3, show=False):
    hits = 0
    rr_total = 0
    for case in cases:
        results = index.search(case["report"], top_k=10)
        names = [r["qualname"] for r in results]
        rank = find_rank(names, case["expected"])
        if show:
            print(f"  rank {rank}: {case['report']}")
        if hit_at(rank, k):
            hits += 1
        rr_total += reciprocal_rank(rank)
    return hits / len(cases), rr_total / len(cases)


if __name__ == "__main__":
    files = analyze_directory("demo_repos/shop")
    bm25 = BM25Index(files)
    embeddings = EmbeddingIndex(files)
    indexes = {"BM25": bm25, "Embeddings": embeddings, "Hybrid": HybridIndex(bm25, embeddings)}
    for set_name, case_set in {"EASY reports": cases, "HARD reports": hard_cases}.items():
        print("=====", set_name, "=====")
        for name, index in indexes.items():
            print(name)
            recall, mrr = evaluate(index, case_set, show=True)
            print(f"  Recall@3 = {recall:.2f}   MRR = {mrr:.2f}\n")
