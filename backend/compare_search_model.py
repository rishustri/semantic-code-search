import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

with open("data/code_snippets.json", encoding="utf-8") as f:
    snippets = json.load(f)

# Pick a repeatable random sample so this test stays small.
rng = np.random.default_rng(42)
sample_size = min(300, len(snippets))
chosen = np.sort(rng.choice(len(snippets), size=sample_size, replace=False))
sample = [snippets[int(i)] for i in chosen]
code_texts = [item["code"] for item in sample]

model = SentenceTransformer(
    "flax-sentence-embeddings/st-codesearch-distilroberta-base"
)

vectors = model.encode(
    code_texts, batch_size=16, show_progress_bar=True, convert_to_numpy=True
)
vectors = np.asarray(vectors, dtype=np.float32)
faiss.normalize_L2(vectors)

index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)

queries = [
    "loop through array elements",
    "find the maximum value",
    "remove duplicates from a list",
]

for query in queries:
    query_vector = model.encode([query], convert_to_numpy=True)
    query_vector = np.asarray(query_vector, dtype=np.float32)
    faiss.normalize_L2(query_vector)
    scores, matches = index.search(query_vector, 3)

    print(f"\nQuery: {query}")
    for rank, (score, position) in enumerate(
        zip(scores[0], matches[0]), start=1
    ):
        item = sample[int(position)]
        print(f"\n#{rank}  score: {score:.3f}")
        print(f"File: {item['file']} | Lines: {item['lines']}")
        print(str(item["code"])[:500])