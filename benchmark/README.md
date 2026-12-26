# Search benchmark

This scores a search system on real questions, so a change can be judged by a number instead of a hunch.

```bash
uv run --group benchmark benchmark/run.py            # keyword search and today's semantic search
uv run --group benchmark benchmark/run.py keyword    # keyword search only, no model download
uv run --group benchmark pytest benchmark            # worked examples of the scoring
```

## How it works

1. `queries.json` holds the test questions. For each one, a person has graded the courses that should come back: **3** is exactly what they wanted, **2** is clearly useful, **1** is loosely related. Any other course counts as 0.
2. `run.py` sends every query to each search system and keeps the top 10.
3. `metrics.py` compares each top 10 with the grades.

## The three scores

Take the query "CPSC 335". CPSC 335 has grade 3. CPSC 535 has grade 1, because its description recommends CPSC 335. Keyword search returns CPSC 535 first and CPSC 335 second.

| Score | Question it answers | Here |
|---|---|---|
| **Recall@10** | Did we find the relevant courses at all? | 2 of 2 found = **1.00** |
| **MRR@10** | How far down is the first best answer? | Position 2, so 1/2 = **0.50** |
| **nDCG@10** | Are the best courses at the top? | **0.71** |

nDCG in three moves:

- **Gain:** a grade is worth 2^grade − 1. Grade 3 is worth 7 and grade 1 is worth 1, so great answers count far more than loose ones.
- **Discount:** divide by log2(position + 1). Position 1 divides by 1, position 2 by 1.585. The lower a course sits, the less it adds.
- **Normalize:** divide by the score of a perfect order, so every query is out of 1.

Ours is 1/1 + 7/1.585 = 5.416. Perfect is 7/1 + 1/1.585 = 7.631. And 5.416 / 7.631 = 0.71.

Use recall to judge the step that *finds* candidates, and nDCG to judge the step that *orders* them. A reranker can't rescue a course that was never found.

## First results

| System | nDCG@10 | Recall@10 | MRR@10 |
|---|---|---|---|
| Keyword search (plain BM25) | 0.38 | 0.40 | 0.35 |
| Today's semantic search | 0.68 | 0.72 | 0.65 |

Semantic search wins overall, but it scores 0.04 on "CPSC 335" and 0.00 on "MATH 338", where keyword search scores 0.71 and 0.50. Each system finds courses the other misses, which is the case for combining them.

## What this benchmark can't tell you yet

- Twelve queries is a small sample. One query can move the average by up to 0.08, so small differences mean little.
- An ungraded course scores 0 even if it's a good answer. When you add a search system, read its new results and grade the good ones. This is called pooling, and skipping it favors the older systems.
- The keyword system is the simplest possible version. It treats "databases" and "database" as different words, and it lets filler like "how" and "do" add to a score. Step 2 fixes both, and these scores will show how much that helps.
- If you tune until these 12 queries look perfect, you've fitted the test. Keep some queries aside and only score them at the end.

## Try it

1. Before you run anything, guess which queries keyword search will fail and why. Then run it.
2. Read the grades in `queries.json` and change any you disagree with. They started as Claude's drafts.
3. Run `uv run --group benchmark benchmark/run.py today --show`. A `-` means nobody has graded that course for that query. Find the ones that deserve a grade and add them. That's pooling.
4. Add three queries you would really have typed as a CSUF student, and grade them.

You're ready to move on when you can answer these without looking:

- Why use nDCG when you already have recall?
- Keyword search scores 0.71 on "CPSC 335". What single swap makes it 1.0?
- Why might a better search system score *worse* on this benchmark at first?
