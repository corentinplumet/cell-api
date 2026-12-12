"""What the teams read (help(), --help, the error messages, the docs site) points at nothing they can't reach: no
file, name or setting of the cells' own software, and no package index where the name isn't ours."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# the cells' software, its settings and its machines; an install from a package index (the name isn't claimed there)
UNREACHABLE = re.compile(
    r"docs/api\.md|jetson|cell\.yaml|cell_gateway|192\.168\.|172\.31\.|forgis|gateway_token|cell_data"
    r"|pip install \"?cell[-_]api(?![^\"\n]*@)",  # an install without its URL: a package index's
    re.IGNORECASE,
)


def read() -> list[Path]:
    files = [
        *ROOT.glob("cell_api/*.py"),
        *ROOT.glob("examples/*.py"),
        *ROOT.glob("tests/*.py"),
        *ROOT.glob("docs/**/*.md"),  # get-started/ too
        ROOT / "README.md",
        ROOT / "mkdocs.yml",
    ]
    return [f for f in files if f.name != Path(__file__).name]


def test_what_the_teams_read_points_at_nothing_they_cant_reach():
    found = [
        f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
        for path in read()
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if UNREACHABLE.search(line)
    ]
    assert found == []
