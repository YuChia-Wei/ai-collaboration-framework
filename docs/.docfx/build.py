"""Build the DocFX site from the tracked product manuals."""

import argparse
import json
import posixpath
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

SITE = Path(__file__).resolve().parent
DOCS = SITE.parent
REPO = DOCS.parent
BLOB = "https://github.com/YuChia-Wei/ai-collaboration-framework/blob/main/"
LINK = re.compile(r"(\]\()([^\s)]+)(\))")


def web_path(path):
    return re.sub(r"(^|/)README\.md$", r"\1index.md", path)


def prepare(path, tracked):
    """Leave GitHub Markdown usable in place. Only rewrite links in the staging copy."""
    def rewrite(match):
        target = match[2]
        if target.startswith("#") or urlsplit(target).scheme:
            return match[0]
        file, sep, anchor = target.partition("#")
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(path), file))
        if rel not in tracked:
            raise ValueError(f"{path}: unknown target {target}")
        if rel.startswith("docs/"):
            url = web_path(file)
        elif rel.startswith(("src/", ".dev/", ".ai/")):
            url = BLOB + rel
        else:
            raise ValueError(f"{path}: unexpected source link {target}")
        return match[1] + url + sep + anchor + match[3]

    lines = []
    fence = None
    for line in (REPO / path).read_text(encoding="utf-8-sig").splitlines(keepends=True):
        marker = re.match(r"^ *(`{3,}|~{3,})", line)
        if marker and fence is None:
            fence = marker[1]
        elif fence and line.strip() == fence:
            fence = None
        lines.append(line if fence else LINK.sub(rewrite, line))
    return "".join(lines)


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(file.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if attrs.get(key):
                self.links.append(attrs[key])


def validate(output, manuals):
    if (output / "public/search-worker.min.js").read_bytes() != (SITE / "search-worker.js").read_bytes():
        raise ValueError("The DocFX template did not include the Chinese search worker.")
    pages = {file.relative_to(output).as_posix(): Page(file) for file in output.rglob("*.html")}
    expected = {web_path(path[5:])[:-3] + ".html" for path in manuals}
    missing = expected - {urlsplit(link).path for link in pages["guide/toc.html"].links}
    if missing:
        raise ValueError(f"Missing from guide navigation: {sorted(missing)}")
    index = json.loads((output / "index.json").read_text(encoding="utf-8-sig"))
    indexed = {item["href"] for item in index.values()}
    expected_index = {"index.html"} | {"guide/" + path for path in expected}
    if indexed != expected_index:
        raise ValueError(f"Search index differs from site: {sorted(indexed ^ expected_index)}")
    broken = []
    for path, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path))) if url.path else path
            if target.startswith(("/", "../")) or not (output / target).is_file():
                broken.append((path, link))
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                broken.append((path, link))
    if broken:
        raise ValueError(f"{len(broken)} unresolved links: {broken[:10]}")
    print(f"Checked {len(manuals)} manuals and local links in {len(pages)} HTML files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New directory outside the checkout")
    parser.add_argument("--docfx", default="docfx", help="Path to the DocFX executable")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(REPO) or output.exists():
        parser.error("Choose a new output directory outside the repository.")
    tool = shutil.which(args.docfx)
    if not tool:
        parser.error("Install DocFX or pass --docfx with its executable path.")
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=REPO
    ).decode().split("\0"))
    manuals = sorted(p for p in tracked if p.startswith("docs/") and p.endswith(".md")
                     and not p.startswith("docs/.docfx/"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        stage = Path(folder)
        for name in ("docfx.json", "toc.yml", "mark.svg", "layers.svg"):
            shutil.copyfile(SITE / name, stage / name)
        shutil.copytree(SITE / "theme", stage / "theme")
        shutil.copyfile(SITE / "search-worker.js", stage / "theme/public/search-worker.min.js")
        landing = (SITE / "landing.html").read_text(encoding="utf-8")
        (stage / "index.md").write_text(
            "---\n_layout: landing\ntitle: 開發者指南\n---\n\n" + landing, encoding="utf-8")
        for path in manuals:
            dest = stage / "guide" / web_path(path[5:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(prepare(path, tracked), encoding="utf-8")
        shutil.copyfile(SITE / "guide.yml", stage / "guide/toc.yml")
        subprocess.run([tool, "build", "docfx.json", "--disableGitFeatures",
                        "--warningsAsErrors", "--output", str(output)], cwd=stage, check=True)
    # DocFX records the absolute staging path here. The browser never needs it.
    (output / "manifest.json").unlink()
    validate(output, manuals)


if __name__ == "__main__":
    main()
