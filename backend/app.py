import math
import pickle
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

import faiss
import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT / "frontend"
INDEX_PATH = ROOT / "models" / "code_search.index"
METADATA_PATH = ROOT / "models" / "snippets_metadata.pkl"
NOTICES_PATH = ROOT / "THIRD_PARTY_NOTICES.md"
MODEL_NAME = "microsoft/codebert-base"
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

SOURCE_REPOSITORIES = (
    (
        "data/requests/",
        "https://github.com/psf/requests/blob/611c6162cbc4ac2020a2f91c7cfa4f3abf9bbb60/",
    ),
    (
        "data/flask/",
        "https://github.com/pallets/flask/blob/d086db856be187255b8ec61ef409357393020f32/",
    ),
    (
        "data/scikit-learn/",
        "https://github.com/scikit-learn/scikit-learn/blob/e316dbeeebfd8f38cf293d6443ce81aaa33686d3/",
    ),
)

QUERY_EXPANSIONS = {
    "loop": {"for", "while", "iterate", "iteration"},
    "iterate": {"loop", "for", "while", "iteration"},
    "array": {"list", "sequence", "ndarray", "values"},
    "element": {"item", "value", "entry"},
    "elements": {"items", "values", "entries"},
    "maximum": {"max", "largest", "argmax"},
    "largest": {"max", "maximum", "argmax"},
    "duplicate": {"duplicates", "unique", "deduplicate", "set"},
    "duplicates": {"duplicate", "unique", "deduplicate", "set"},
    "remove": {"delete", "drop", "filter", "deduplicate"},
    "deduplicate": {"duplicate", "duplicates", "unique"},
}

app = FastAPI(
    title="Semantic Code Search",
    description="Search Python snippets using semantic and keyword ranking.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

index = None
snippets = []
model = None
document_terms = []
document_frequencies = Counter()
average_document_length = 0.0


def _tokens(text):
    return [token.lower() for token in TOKEN_RE.findall(text)]


def _expanded_terms(query):
    terms = set(_tokens(query))
    for term in list(terms):
        terms.update(QUERY_EXPANSIONS.get(term, set()))
    return terms


def _source_url(file_path):
    normalized = str(file_path).replace("\\", "/")
    for prefix, base_url in SOURCE_REPOSITORIES:
        if normalized.startswith(prefix):
            relative_path = quote(normalized[len(prefix):], safe="/")
            return base_url + relative_path
    return None


def _bm25_scores(query):
    count = len(document_terms)
    if not count:
        return []

    terms = _expanded_terms(query)
    scores = []
    k1 = 1.5
    b = 0.75

    for frequencies, length in document_terms:
        score = 0.0
        for term in terms:
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            document_frequency = document_frequencies[term]
            inverse_frequency = math.log(
                1.0 + (count - document_frequency + 0.5) / (document_frequency + 0.5)
            )
            denominator = frequency + k1 * (
                1.0 - b + b * length / max(average_document_length, 1.0)
            )
            score += inverse_frequency * frequency * (k1 + 1.0) / denominator
        scores.append(score)

    return scores


@app.on_event("startup")
def load_search_resources():
    global index, snippets, model, document_terms, document_frequencies, average_document_length

    if not INDEX_PATH.is_file() or not METADATA_PATH.is_file():
        raise RuntimeError(
            "Search files are missing. Expected models/code_search.index and "
            "models/snippets_metadata.pkl."
        )

    index = faiss.read_index(str(INDEX_PATH))
    with METADATA_PATH.open("rb") as file:
        snippets = pickle.load(file)

    if index.ntotal != len(snippets):
        raise RuntimeError(
            "The FAISS index and snippet metadata do not have the same number of items."
        )

    print("Loading CodeBERT model...")
    model = SentenceTransformer(MODEL_NAME)

    document_terms = []
    document_frequencies = Counter()
    total_length = 0

    for snippet in snippets:
        text = str(snippet.get("code", "")) + " " + str(snippet.get("file", ""))
        frequencies = Counter(_tokens(text))
        length = sum(frequencies.values())
        document_terms.append((frequencies, length))
        document_frequencies.update(frequencies.keys())
        total_length += length

    average_document_length = total_length / max(len(document_terms), 1)
    print("Search is ready: " + str(len(snippets)) + " snippets loaded.")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/licenses", include_in_schema=False)
def third_party_notices():
    if not NOTICES_PATH.is_file():
        raise HTTPException(status_code=404, detail="Third-party notices are unavailable.")
    return FileResponse(NOTICES_PATH, media_type="text/markdown")


@app.get("/api/health")
def health():
    return {
        "status": "ready" if index is not None else "starting",
        "snippets": len(snippets),
        "model": MODEL_NAME,
    }


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=2, max_length=300),
    limit: int = Query(10, ge=1, le=25),
):
    if index is None or model is None:
        raise HTTPException(status_code=503, detail="Search is still starting.")
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(status_code=400, detail="Enter at least two characters.")

    query_vector = model.encode([query], convert_to_numpy=True)
    query_vector = np.asarray(query_vector, dtype=np.float32)
    candidate_count = min(100, index.ntotal)
    _, semantic_indices = index.search(query_vector, candidate_count)

    # Reciprocal-rank fusion balances semantic matches with exact code vocabulary.
    fused_scores = {}
    for rank, position in enumerate(semantic_indices[0], start=1):
        if position >= 0:
            position = int(position)
            fused_scores[position] = fused_scores.get(position, 0.0) + 1.0 / (60 + rank)

    lexical_scores = _bm25_scores(query)
    lexical_order = sorted(
        range(len(lexical_scores)),
        key=lambda position: lexical_scores[position],
        reverse=True,
    )
    lexical_rank = 0
    for position in lexical_order:
        if lexical_scores[position] <= 0:
            break
        lexical_rank += 1
        fused_scores[position] = fused_scores.get(position, 0.0) + 1.0 / (60 + lexical_rank)
        if lexical_rank >= 100:
            break

    ranked = sorted(fused_scores, key=fused_scores.get, reverse=True)[:limit]
    results = []
    for rank, position in enumerate(ranked, start=1):
        item = snippets[position]
        source_path = item.get("file", "Unknown file")
        results.append({
            "rank": rank,
            "file": source_path,
            "source_url": _source_url(source_path),
            "lines": item.get("lines", ""),
            "score": round(fused_scores[position], 5),
            "code": item.get("code", ""),
        })

    return {"query": query, "count": len(results), "results": results}

