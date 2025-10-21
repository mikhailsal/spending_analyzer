import sys
from pathlib import Path
import subprocess


def get_project_root() -> Path:
    # This file is at tools/spending_analyzer/tests/test_stage10_docs.py
    # parents[0]=.../tests, [1]=.../spending_analyzer, [2]=.../tools, [3]=.../ai-chatting
    return Path(__file__).resolve().parents[3]


def get_sa_dir() -> Path:
    # spending_analyzer tool dir at tools/spending_analyzer
    return Path(__file__).resolve().parents[1]


def test_readme_has_faq():
    sa_dir = get_sa_dir()
    readme = sa_dir / "README.md"
    content = readme.read_text(encoding="utf-8")
    assert "## FAQ" in content


def test_categories_rules_minimal_set_present():
    sa_dir = get_sa_dir()
    rules_path = sa_dir / "categories.rules"
    lines = [
        line.strip() for line in rules_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert len(lines) >= 2
    categories = set()
    for line in lines:
        # Split from the right to handle masks like 're:...'
        parts = line.rsplit(":", maxsplit=2)
        if len(parts) == 3:
            # parts = [mask, category, goal]
            categories.add(parts[-2])
    # Expect at least the minimal two categories (Такси merged into Транспорт)
    assert {"Продукты", "Транспорт"}.issubset(categories)


def test_cli_help_shows_examples():
    root = get_project_root()
    result = subprocess.run(
        [sys.executable, "-m", "tools.spending_analyzer", "--help"],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=True,
    )
    output = result.stdout
    assert "Examples" in output or "examples" in output.lower()
