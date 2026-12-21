"""Check the human translations of distributed Skill entries without rewriting them."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    return path.read_text(encoding="utf-8")


def check(root):
    manuals = root / "docs/skills"
    translations = manuals / "translations"
    manifest = read(root / "src/distribution/manifest.yaml")
    # Match package roots, not the individual members of a package.
    ids = re.findall(r"^  source: src/skills/([\w-]+)$", manifest, re.M)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Empty or ambiguous Skill catalog. Check manifest layout.")
    catalog = read(manuals / "README.md")
    errors = []
    for extra in sorted({p.stem for p in translations.glob("*.md")} - set(ids)):
        errors.append(f"{extra}: translation outside the catalog")
    for key in ids:
        package = root / "src/skills" / key
        source = read(package / "SKILL.md")
        version = re.search(r"^version: (\S+)$", read(package / "skill-package.yaml"), re.M)
        page = translations / f"{key}.md"
        if not page.is_file() or not version:
            errors.append(f"{key}: missing translation or unreadable package version")
            continue
        translated = read(page)
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        marker = f"<!-- source-sha256: {digest} -->"
        if translated.count("<!-- source-sha256:") != 1 or marker not in translated:
            errors.append(f"{key}: review the changed English entry before recording {marker}")
        if f"`{key}@{version[1]}`" not in translated:
            errors.append(f"{key}: expected package version {version[1]}")
        prefix = f"../../../src/skills/{key}/"
        links = re.findall(r"\]\(([^)]+)\)", source)
        expected = [prefix + "SKILL.md", f"../{key}.md", "../README.md"]
        expected.extend(prefix + link for link in links)
        if re.findall(r"\]\(([^)]+)\)", translated) != expected:
            errors.append(f"{key}: check navigation and original reference targets")
        body = translated.partition("**技能描述**")[2]
        code = r"`([^`]+)`"
        if not re.search(r"[一-鿿]", body) or re.findall(code, source) != re.findall(code, body):
            errors.append(f"{key}: missing description or changed inline code")
        # The translated description occupies the original title block.
        original = source.partition("\n---\n")[2].strip()
        for pattern in (r"\n\n+", r"^(?:##+|\d+\.|-) "):
            if re.findall(pattern, original, re.M) != re.findall(pattern, body.strip(), re.M):
                errors.append(f"{key}: check paragraph, heading and list structure")
                break
        guide = read(manuals / f"{key}.md")
        targets = (f"](../../src/skills/{key}/SKILL.md)", f"](translations/{key}.md)")
        row = next((line for line in catalog.splitlines() if line.startswith(f"| [{key}]({key}.md)")), "")
        if any(link not in guide or link not in row for link in targets) or f"| {version[1]} |" not in row:
            errors.append(f"{key}: check catalog version and links in catalog and guide")
    if errors:
        raise ValueError("\n".join(errors))
    print(f"Checked {len(ids)} Skill translations.")


if __name__ == "__main__":
    check(ROOT)
