import ast
import json
from pathlib import Path

from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPOSITORIES = ("requests", "flask", "scikit-learn")


def extract_functions(filepath: Path) -> list[dict]:
    try:
        source = filepath.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    snippets = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        code = ast.get_source_segment(source, node)
        if not code:
            continue

        lines = code.splitlines()
        if 3 <= len(lines) <= 30 and len(code) > 50:
            snippets.append({
                "code": code,
                "file": filepath.relative_to(PROJECT_ROOT).as_posix(),
                "lines": len(lines),
                "has_docstring": ast.get_docstring(node) is not None,
            })

    return snippets


def main():
    all_snippets = []

    for repo_name in REPOSITORIES:
        repo_path = DATA_DIR / repo_name
        if not repo_path.is_dir():
            print(f"Skipping missing folder: {repo_path}")
            continue

        py_files = list(repo_path.rglob("*.py"))
        print(f"\nProcessing {repo_name}: {len(py_files)} Python files")

        for filepath in tqdm(py_files, desc=repo_name):
            all_snippets.extend(extract_functions(filepath))

    output_path = DATA_DIR / "code_snippets.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(all_snippets, file, indent=2, ensure_ascii=False)

    count = len(all_snippets)
    docstring_count = sum(item["has_docstring"] for item in all_snippets)
    average_lines = sum(item["lines"] for item in all_snippets) / count if count else 0

    print(f"\nSnippets extracted: {count}")
    print(f"With docstrings: {docstring_count}")
    print(f"Average lines per snippet: {average_lines:.1f}")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()