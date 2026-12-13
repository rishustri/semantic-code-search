import pickle
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "microsoft/codebert-base"


def main():
    print("Loading index and snippets...")
    index = faiss.read_index(str(PROJECT_ROOT / "models" / "code_search.index"))

    with (PROJECT_ROOT / "models" / "snippets_metadata.pkl").open("rb") as file:
        snippets = pickle.load(file)

    print("Loading CodeBERT...")
    model = SentenceTransformer(MODEL_NAME)

    queries = [
        "iterate through a list",
        "find the maximum value",
        "convert a list to a dictionary",
    ]

    for query in queries:
        query_vector = model.encode([query], convert_to_numpy=True)
        query_vector = np.asarray(query_vector, dtype="float32")
        distances, indices = index.search(query_vector, 3)

        print(f"\nQuery: {query}")
        for rank, (distance, snippet_index) in enumerate(
            zip(distances[0], indices[0]), start=1
        ):
            snippet = snippets[int(snippet_index)]
            print(f"\n#{rank} — distance: {distance:.2f}")
            print(f"File: {snippet['file']} | Lines: {snippet['lines']}")
            print("\n".join(snippet["code"].splitlines()[:4]))

    print("\nSearch check finished.")


if __name__ == "__main__":
    main()