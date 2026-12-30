"""Checks every skill in this repository: python .github/scripts/check_skills.py

Each top-level folder is one skill. Its SKILL.md needs frontmatter that is valid
YAML, a name that is the folder's name, a description that fits, and some
instructions. Links between files have to lead somewhere.
"""
import pathlib
import re
import sys
from urllib.parse import unquote

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
# The limits of the Agent Skills format.
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
MAX_NAME, MAX_DESCRIPTION = 64, 1024
FRONTMATTER = re.compile(r"---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)(.*)", re.S)
LINK = re.compile(r"\]\(<?([^)\s>]+)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)


def check_skill(folder):
    file = folder / "SKILL.md"
    if not file.is_file():
        return ["it has no SKILL.md"]
    match = FRONTMATTER.match(file.read_text(encoding="utf-8"))
    if not match:
        return ["SKILL.md does not start with frontmatter between two --- lines"]
    try:
        meta = yaml.safe_load(match[1])
    except yaml.YAMLError as error:
        return ["the frontmatter is not valid YAML: " + " ".join(str(error).split())]
    if not isinstance(meta, dict):
        return ["the frontmatter has no fields"]
    problems = []
    name, description = meta.get("name"), meta.get("description")
    if name != folder.name:
        problems.append(f"its name is {name!r}, not the folder's name")
    if not NAME.fullmatch(folder.name) or len(folder.name) > MAX_NAME:
        problems.append(f"the name takes a-z, 0-9 and single hyphens, up to {MAX_NAME} characters")
    if not isinstance(description, str) or not description.strip():
        problems.append("it has no description")
    elif len(description) > MAX_DESCRIPTION:
        problems.append(f"the description has {len(description)} characters, the most is {MAX_DESCRIPTION}")
    if not match[2].strip():
        problems.append("it has no instructions under the frontmatter")
    return problems


def check_links(file):
    problems = []
    for target in LINK.findall(CODE.sub("", file.read_text(encoding="utf-8"))):
        path = unquote(target.split("#")[0])
        if path and not re.match(r"[a-z][a-z0-9+.-]*:", path, re.I) and not (file.parent / path).exists():
            problems.append(f"the link to {target} leads nowhere")
    return problems


def main():
    skills = sorted(p for p in ROOT.iterdir() if p.is_dir() and not p.name.startswith("."))
    problems = [f"{skill.name}: {problem}" for skill in skills for problem in check_skill(skill)]
    for file in sorted(ROOT.rglob("*.md")):
        if ".git" not in file.relative_to(ROOT).parts:
            problems += [f"{file.relative_to(ROOT)}: {problem}" for problem in check_links(file)]
    if not skills:
        problems.append("there are no skills here")
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print("Checked: " + ", ".join(skill.name for skill in skills))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
