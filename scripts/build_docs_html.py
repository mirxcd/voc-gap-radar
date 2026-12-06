"""Convert the Markdown docs to browser-friendly HTML."""

from __future__ import annotations

from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]

FILES = [
    (ROOT / "docs" / "project_one_pager.md", ROOT / "docs" / "project_one_pager.html", "项目一页说明"),
    (ROOT / "docs" / "boss_message.md", ROOT / "docs" / "boss_message.html", "BOSS 沟通话术"),
    (ROOT / "docs" / "gitee_upload.md", ROOT / "docs" / "gitee_upload.html", "Gitee 上传步骤"),
    (ROOT / "docs" / "research_memo.md", ROOT / "docs" / "research_memo.html", "研究 Memo"),
    (ROOT / "docs" / "demo_script.md", ROOT / "docs" / "demo_script.html", "6 分钟面试脚本"),
    (ROOT / "docs" / "interview_qa.md", ROOT / "docs" / "interview_qa.html", "面试问答准备"),
    (ROOT / "data" / "my_report.md", ROOT / "data" / "my_report.html", "VOC Gap Radar 分析报告"),
]

CSS = """
:root { color-scheme: light; }
body {
  margin: 0;
  background: #f6f8fb;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei",
    "PingFang SC", "Noto Sans CJK SC", sans-serif;
  line-height: 1.75;
}
main {
  max-width: 900px;
  margin: 32px auto 80px;
  padding: 42px 52px;
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
}
h1 { font-size: 2rem; margin: 0 0 1.2rem; letter-spacing: -0.02em; }
h2 { font-size: 1.35rem; margin-top: 2rem; padding-bottom: 0.3rem; border-bottom: 1px solid #e5e7eb; }
h3 { font-size: 1.08rem; margin-top: 1.5rem; }
p, li { font-size: 0.98rem; }
blockquote {
  margin: 1rem 0;
  padding: 0.7rem 1rem;
  border-left: 4px solid #2563eb;
  background: #eff6ff;
  color: #1e3a8a;
  border-radius: 0 8px 8px 0;
}
code {
  background: #f1f5f9;
  padding: 0.12rem 0.35rem;
  border-radius: 4px;
  font-size: 0.9em;
}
pre {
  background: #0f172a;
  color: #e2e8f0;
  padding: 16px 18px;
  border-radius: 10px;
  overflow-x: auto;
}
pre code { background: transparent; color: inherit; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: 0.92rem; }
th, td { border: 1px solid #e5e7eb; padding: 8px 10px; text-align: left; vertical-align: top; }
th { background: #f8fafc; }
a { color: #2563eb; }
hr { border: none; border-top: 1px solid #e5e7eb; margin: 2rem 0; }

@media print {
  @page { size: A4; margin: 12mm; }
  body { background: #ffffff; }
  main {
    max-width: none;
    margin: 0;
    padding: 0;
    box-shadow: none;
    border-radius: 0;
  }
  h1 { font-size: 1.55rem; }
  h2 { font-size: 1.15rem; margin-top: 1.2rem; }
  h3 { font-size: 1rem; }
  p, li { font-size: 0.9rem; }
  table { font-size: 0.82rem; }
  pre { font-size: 0.78rem; }
  a { color: #000000; text-decoration: none; }
  h2, h3 { page-break-after: avoid; }
  table, pre, blockquote { page-break-inside: avoid; }
}
"""

TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<main>
{content}
</main>
</body>
</html>
"""


def main() -> None:
    for source, target, title in FILES:
        if not source.exists():
            print(f"skip (missing): {source}")
            continue
        text = source.read_text(encoding="utf-8")
        content = markdown.markdown(
            text,
            extensions=["tables", "fenced_code", "toc", "sane_lists"],
        )
        target.write_text(
            TEMPLATE.format(title=title, css=CSS, content=content),
            encoding="utf-8",
        )
        print(f"wrote {target}")


if __name__ == "__main__":
    main()
