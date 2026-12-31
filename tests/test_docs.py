"""全部 Markdown 的連結都要連得到：檔案在 repo 裡（大小寫也相同），標題也存在。"""

import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ *```.*?^ *```", re.S | re.M)
LINK = re.compile(r"\]\(([^)\n]+)\)")
# 用完整的網址連到這個 repo 的 main 時也檢查；指到固定版本的不檢查，那一版不會再變
OURS = re.compile(r"https://github\.com/ALL-GGininder/UDC/blob/main/")


def anchors(text: str) -> set[str]:
    """GitHub 給每個標題的錨點；重複的標題後面加 -1、-2。"""
    found: dict[str, int] = {}
    for title in re.findall(r"^#{1,6} (.+)$", FENCE.sub("", text), re.M):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).strip().lower()
        name = "".join("-" if c == " " else c for c in plain if c.isalnum() or c in " -_")
        found[name] = found.get(name, 0) + 1
    return {name if n == 0 else f"{name}-{n}" for name, count in found.items() for n in range(count)}


def broken(pages: dict[str, str], files: set[str]) -> list[str]:
    """pages 是每一頁的內容；files 是 repo 裡全部的檔案。Windows 不分大小寫，所以不問檔案系統。"""
    places = files | {parent.as_posix() for name in files for parent in Path(name).parents}
    marks = {name: anchors(text) for name, text in pages.items()}
    wrong = []
    for page, text in pages.items():
        for link in LINK.findall(re.sub(r"`[^`\n]*`", "", FENCE.sub("", text))):
            if re.search(r"\s", link):  # 空白要寫成 %20，否則 GitHub 不會當成連結
                wrong.append(f"{page}：{link}")
                continue
            ours = OURS.match(link)
            if not ours and re.match(r"\w+:", link):
                continue
            name, _, anchor = unquote(link[ours.end():] if ours else link).partition("#")
            target = posixpath.normpath(posixpath.join("" if ours else posixpath.dirname(page), name)) if name else page
            if target not in places or (anchor and target in marks and anchor not in marks[target]):
                wrong.append(f"{page}：{link}")
    return wrong


def test_broken_links_are_found():
    ours = "https://github.com/ALL-GGininder/UDC/blob"
    pages = {
        "a/甲.md": "# 說「好」 A\n[1](#說好-a) [2](#沒有) [3](乙.md) [4](https://example.invalid/) [5](../B.md) [6](../b.md#c)\n```\n[7](丙.md)\n```\n",
        "b.md": f"# C\n[1](a/) [2]({ours}/main/a/甲.md#沒有) [3]({ours}/v1.0.0/b.md#沒有)\n",
        "丁 1.md": "# D\n[1](丁%201.md#d) [2](丁 1.md)\n",
    }
    assert broken(pages, set(pages)) == [
        "a/甲.md：#沒有", "a/甲.md：乙.md", "a/甲.md：../B.md", f"b.md：{ours}/main/a/甲.md#沒有", "丁 1.md：丁 1.md",
    ]


def test_every_link_in_the_documents_works():
    # 還沒 git add 的新檔案也算，提交之前就能檢查；.gitignore 排除的不算
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True, encoding="utf-8",
    ).stdout
    files = {name for name in listed.split("\0") if name and (ROOT / name).exists()}
    pages = {name: (ROOT / name).read_text(encoding="utf-8") for name in files if name.endswith(".md")}
    assert "docs/README.md" in pages
    assert broken(pages, files) == []
