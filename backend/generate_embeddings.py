import json
import pickle
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "code_snippets.json"
MODELS_DIR = PROJECT_ROOT / "models"
MODEL_NAME = "microsoft/codebert-base"


def main():
    MODELS_DIR.mkdir(exist_ok=True)

    with DATA_PATH.open("r", encoding="utf-8") as file:
        snippets = json.load(file)

    print(f"Snippets to embed: {len(snippets)}")

    print("Loading CodeBERT; the first run downloads the model...")
    model = SentenceTransformer(MODEL_NAME)

    code_texts = [snippet["code"] for snippet in snippets]
    embeddings = model.encode(
        code_texts,
        batch_size=16,
        show_progress_bar=True,
        convert_to_numpy=True,
    )
    embeddings = np.asarray(embeddings, dtype="float32")
    print(f"Embedding shape: {embeddings.shape}")

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    faiss.write_index(index, str(MODELS_DIR / "code_search.index"))

    with (MODELS_DIR / "snippets_metadata.pkl").open("wb") as file:
        pickle.dump(snippets, file)

    print(f"FAISS vectors saved: {index.ntotal}")
    print(f"Files saved in: {MODELS_DIR}")


if __name__ == "__main__":
    main()