import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "flax-sentence-embeddings/st-codesearch-distilroberta-base"
QUERIES = [
    "loop through array elements",
    "find the maximum value",
    "remove duplicates from a list",
]

with (ROOT / "data" / "code_snippets.json").open(encoding="utf-8") as f:
    snippets = json.load(f)

print(f"Loading code-search model: {MODEL_NAME}")
model = SentenceTransformer(MODEL_NAME)
code_texts = [item["code"] for item in snippets]

print(f"Embedding all {len(code_texts)} snippets in memory; saved files are untouched.")
vectors = model.encode(
    code_texts,
    batch_size=16,
    show_progress_bar=True,
    convert_to_numpy=True,
)
vectors = np.asarray(vectors, dtype=np.float32)
faiss.normalize_L2(vectors)

index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)

for query in QUERIES:
    query_vector = model.encode([query], convert_to_numpy=True)
    query_vector = np.asarray(query_vector, dtype=np.float32)
    faiss.normalize_L2(query_vector)
    scores, positions = index.search(query_vector, 5)

    print(f"\nQuery: {query}")
    for rank, (score, position) in enumerate(zip(scores[0], positions[0]), start=1):
        item = snippets[int(position)]
        print(f"\n#{rank} | similarity: {score:.3f}")
        print(f"File: {item['file']} | Lines: {item['lines']}")
        print(str(item["code"])[:500])

