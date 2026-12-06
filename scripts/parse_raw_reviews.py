"""Parse a pasted review text file into the app's CSV format.

The parser expects blocks like:

    Product Name Portable Blender ...
    5星：review text...
    ---
    4星：another review...
    Product Name 2 Portable Blender ...
    ...

It is intentionally tolerant: product headers are detected by the phrase
"Portable Blender", and review starts by a rating marker like "5星：".
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IN = ROOT / "data" / "raw.txt"
DEFAULT_OUT = ROOT / "data" / "my_reviews.csv"

PRODUCT_RE = re.compile(r"^\s*(.+?Portable Blender.+?)\s*$", re.IGNORECASE)
REVIEW_RE = re.compile(r"^\s*([1-5１-５])\s*星\s*[：:]\s*(.*)$")
DATE_RE = re.compile(r"(20\d{2})[./-](\d{1,2})[./-](\d{1,2})\s*$")
DATE_RE_ODD = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{1,2})\.(\d{1,2})\s*$")
FULLWIDTH = str.maketrans("１２３４５", "12345")


def clean_body(lines: list[str]) -> tuple[str, str]:
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    date_value = ""
    match = DATE_RE.search(text)
    if match:
        year, month, day = match.groups()
        date_value = f"{year}-{int(month):02d}-{int(day):02d}"
        text = text[: match.start()].strip()
    else:
        odd = DATE_RE_ODD.search(text)
        if odd:
            first, second, month, day = odd.groups()
            # Common OCR/typo: 2.25.6.5 -> 2025-06-05
            if first == "2" and len(second) == 2:
                date_value = f"20{second}-{int(month):02d}-{int(day):02d}"
                text = text[: odd.start()].strip()

    return text.strip(), date_value


def make_title(body: str) -> str:
    candidate = re.sub(r"^[⭐\s]+", "", body)
    candidate = re.sub(r"\s+", " ", candidate).strip()
    if not candidate:
        return "用户评论"
    return candidate[:60] + ("…" if len(candidate) > 60 else "")


def parse(path: Path) -> list[dict[str, str]]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    rows: list[dict[str, str]] = []

    products: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        if PRODUCT_RE.match(line):
            products.append((index, line.strip()))

    if not products:
        raise SystemExit("没有找到产品标题。请确保每个产品标题里包含 'Portable Blender'。")

    for product_index, (start, product_name) in enumerate(products):
        end = products[product_index + 1][0] if product_index + 1 < len(products) else len(lines)
        block = lines[start + 1 : end]
        pid = chr(ord("A") + product_index)
        current_rating: int | None = None
        current_lines: list[str] = []
        review_number = 0

        def flush() -> None:
            nonlocal current_rating, current_lines, review_number
            if current_rating is None:
                return
            body, date_value = clean_body(current_lines)
            if body:
                review_number += 1
                rows.append(
                    {
                        "review_id": f"{pid}-{review_number:03d}",
                        "product_id": pid,
                        "product_name": product_name,
                        "rating": str(current_rating),
                        "title": make_title(body),
                        "body": body,
                        "asin": "",
                        "date": date_value,
                        "variant": "",
                    }
                )

        for line in block:
            match = REVIEW_RE.match(line)
            if match:
                flush()
                current_rating = int(match.group(1).translate(FULLWIDTH))
                current_lines = [match.group(2)]
            elif current_rating is not None:
                current_lines.append(line)

        flush()

    return rows


def main() -> None:
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_IN
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT
    if not input_path.exists():
        raise SystemExit(f"找不到输入文件：{input_path}")

    rows = parse(input_path)
    if not rows:
        raise SystemExit("没有解析到评论。请检查文本格式。")

    fieldnames = [
        "review_id",
        "product_id",
        "product_name",
        "rating",
        "title",
        "body",
        "asin",
        "date",
        "variant",
    ]
    with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["product_name"]] = counts.get(row["product_name"], 0) + 1

    print(f"写入：{output_path}")
    print(f"总评论数：{len(rows)}")
    for name, count in counts.items():
        print(f"  - {name}: {count} 条")


if __name__ == "__main__":
    main()
