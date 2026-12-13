import pickle
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
TEST_CASES = [
    ("loop through array elements", ["for", "iterate", "loop"]),
    ("find the maximum value", ["max", "maximum", "largest"]),
    ("remove duplicates from a list", ["duplicate", "unique", "set"]),
]


def main():
    index = faiss.read_index(str(ROOT / "models" / "code_search.index"))
    with (ROOT / "models" / "snippets_metadata.pkl").open("rb") as file:
        snippets = pickle.load(file)

    model = SentenceTransformer("microsoft/codebert-base")

    for query, keywords in TEST_CASES:
        vector = model.encode([query], convert_to_numpy=True)
        distances, indices = index.search(
            np.asarray(vector, dtype="float32"), 5
        )

        matches = sum(
            any(word in snippets[int(i)]["code"].lower() for word in keywords)
            for i in indices[0]
        )
        print(f"{query}: {matches}/5 results contain expected keywords")


if __name__ == "__main__":
    main()