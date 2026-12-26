"""Score each search system on the graded queries.

    uv run --group benchmark benchmark/run.py            # both systems
    uv run --group benchmark benchmark/run.py keyword    # one system, no model download
    uv run --group benchmark benchmark/run.py today --show     # list each top 10 with its grades
"""

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

from metrics import ndcg, recall, reciprocal_rank

ROOT = Path(__file__).parent
DATA = ROOT.parent / "data"
METRICS = {"nDCG@10": ndcg, "recall@10": recall, "MRR@10": reciprocal_rank}

Search = Callable[[str], list[str]]


def keyword() -> Search:
    """BM25 over the course code, department, title and description."""
    from rank_bm25 import BM25Okapi

    def words(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    catalog = json.loads((DATA / "processed_2025-2026_catalog.json").read_text())
    fields = ("course_code", "department", "title", "description")
    bm25 = BM25Okapi([words(" ".join(c[f] for f in fields)) for c in catalog])

    def search(query: str) -> list[str]:
        scores = bm25.get_scores(words(query))
        best = sorted(range(len(catalog)), key=lambda i: -scores[i])[:10]
        return [catalog[i]["course_code"] for i in best if scores[i] > 0]

    return search


def today() -> Search:
    """The live /search endpoint's lookup, with its default level range."""
    from langchain_community.vectorstores import FAISS
    from langchain_huggingface import HuggingFaceEmbeddings

    db = FAISS.load_local(
        str(DATA / "faiss_index"),
        HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2"),
        allow_dangerous_deserialization=True,
    )
    levels = {
        "$and": [{"course_level": {"$gte": 100}}, {"course_level": {"$lte": 599}}]
    }

    def search(query: str) -> list[str]:
        results = db.similarity_search(query, k=10, filter=levels)
        return [r.metadata["course_code"] for r in results]

    return search


SYSTEMS = {"keyword": keyword, "today": today}


def main() -> None:
    show = "--show" in sys.argv
    names = [arg for arg in sys.argv[1:] if arg != "--show"] or list(SYSTEMS)
    if unknown := set(names) - set(SYSTEMS):
        sys.exit(f"Unknown system: {', '.join(unknown)}. Choose from {', '.join(SYSTEMS)}.")
    queries = json.loads((ROOT / "queries.json").read_text())
    catalog = json.loads((DATA / "processed_2025-2026_catalog.json").read_text())
    titles = {course["course_code"]: course["title"] for course in catalog}
    for name in names:
        search = SYSTEMS[name]()
        rows = []
        print(f"\n{name}\n{'':42}" + "".join(f"{m:>11}" for m in METRICS) + "  top result")
        for q in queries:
            ranked = search(q["query"])
            scores = [metric(ranked, q["grades"]) for metric in METRICS.values()]
            rows.append(scores)
            top = ranked[0] if ranked else "nothing"
            print(f"{q['query']:42}" + "".join(f"{s:11.2f}" for s in scores) + f"  {top}")
            if show:
                for code in ranked:
                    print(f"    {q['grades'].get(code, '-')}  {code:10} {titles[code]}")
        means = [sum(column) / len(rows) for column in zip(*rows)]
        print(f"{'AVERAGE':42}" + "".join(f"{m:11.2f}" for m in means))


if __name__ == "__main__":
    main()
