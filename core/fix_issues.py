"""Read-only Python syntax and line-length audit for first-party source."""

from __future__ import annotations

import argparse
import ast
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRECTORIES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "precision_beast",
    "archive_research",
    "archive_separated",
    "cosmic-epoch-epoch-1.0.12",
    "Electrum-4.8.2",
    "resources",
    "starlite_env",
    "~",
}


def get_all_python_files(root_dir: Path = ROOT) -> list[Path]:
    """Return first-party Python files without descending into vendored trees."""
    files: list[Path] = []
    for current, directories, filenames in os.walk(root_dir, followlinks=False):
        directories[:] = sorted(
            name for name in directories
            if name not in EXCLUDED_DIRECTORIES and not (Path(current) / name).is_symlink()
        )
        files.extend(Path(current) / name for name in filenames if name.endswith(".py"))
    return sorted(files, key=lambda path: path.as_posix().casefold())


def check_syntax(file_path: Path) -> str | None:
    """Return a parse error, or None when the source is syntactically valid."""
    try:
        ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
        return str(exc)
    return None


def check_line_lengths(file_path: Path, max_length: int = 120) -> list[tuple[int, int]]:
    """Return line numbers and lengths for lines exceeding the selected limit."""
    return [
        (line_number, len(line.rstrip("\r\n")))
        for line_number, line in enumerate(file_path.read_text(encoding="utf-8").splitlines(keepends=True), 1)
        if len(line.rstrip("\r\n")) > max_length
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only STARLITE Python source audit")
    parser.add_argument("--max-line", type=int, default=120, help="maximum reported line length")
    args = parser.parse_args()
    if args.max_line < 40:
        parser.error("--max-line must be at least 40")

    python_files = get_all_python_files()
    syntax_errors = 0
    long_lines = 0
    for file_path in python_files:
        relative_path = file_path.relative_to(ROOT)
        syntax_error = check_syntax(file_path)
        if syntax_error:
            print(f"SYNTAX {relative_path}: {syntax_error}")
            syntax_errors += 1
            continue
        for line_number, length in check_line_lengths(file_path, args.max_line):
            print(f"LONG_LINE {relative_path}:{line_number}: {length} characters")
            long_lines += 1

    print(
        f"Audited {len(python_files)} first-party Python files: "
        f"{syntax_errors} syntax errors, {long_lines} long lines."
    )
    return 1 if syntax_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
