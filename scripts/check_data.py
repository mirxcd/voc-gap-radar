"""Validate a review CSV before running the analysis.

Usage:
    .venv\\Scripts\\python.exe scripts\\check_data.py data\\my_reviews.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import load_reviews


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "my_reviews.csv"
    if not path.exists():
        print(f"[FAILED] 找不到文件：{path}")
        print("请把 CSV 放到 data/my_reviews.csv，或把路径作为参数传入。")
        raise SystemExit(1)

    raw = pd.read_csv(path)
    df = load_reviews(path)
    blocking: list[str] = []
    warnings: list[str] = []

    print(f"文件：{path}")
    print(f"原始行数：{len(raw)}")
    print(f"有效行数：{len(df)}")
    if len(df) < len(raw):
        warnings.append(f"有 {len(raw) - len(df)} 行因为正文为空被忽略。")

    if df.empty:
        print("[FAILED] 没有有效评论。")
        raise SystemExit(1)

    products = df.groupby(["product_id", "product_name"]).size().sort_values(ascending=False)
    print(f"\n产品数：{len(products)}")
    for (pid, pname), count in products.items():
        print(f"  - {pname} ({pid}): {count} 条")
        if count < 20:
            warnings.append(f"{pname} 只有 {count} 条，建议至少 20 条，最好 30-50 条。")

    if len(products) < 2:
        blocking.append("只有 1 个产品，无法做竞品差距分析，至少需要 2 个产品。")

    print("\n评分分布：")
    dist = df["rating"].value_counts().sort_index()
    for rating, count in dist.items():
        print(f"  {int(rating)} 星: {count} 条")

    if df["rating"].isna().any():
        warnings.append(f"有 {int(df['rating'].isna().sum())} 条评论没有有效评分。")

    duplicates = int(df["body"].astype(str).str.strip().duplicated().sum())
    if duplicates:
        warnings.append(f"发现 {duplicates} 条重复正文，建议去重。")

    low = int((df["rating"] <= 2).sum())
    high = int((df["rating"] >= 4).sum())
    total = len(df)
    print(f"\n差评（1-2 星）：{low} 条（{low / total:.0%}）")
    print(f"好评（4-5 星）：{high} 条（{high / total:.0%}）")
    if low == 0:
        warnings.append("没有差评，无法分析痛点。")
    if high == 0:
        warnings.append("没有好评，无法分析满意点。")
    if total and (low / total < 0.2 or high / total < 0.2):
        warnings.append("差评或好评占比过低，建议补充另一侧样本，保持大致平衡。")

    print("\n" + "=" * 50)
    if blocking:
        print("必须处理：")
        for item in blocking:
            print(f"  [ ] {item}")
    if warnings:
        print("建议处理：")
        for item in warnings:
            print(f"  [!] {item}")

    if blocking:
        print("\n[FAILED] 请先处理上面的“必须处理”问题。")
        raise SystemExit(1)
    if warnings:
        print("\n[OK] 可以跑分析，但建议先处理上面的提醒。")
    else:
        print("\n[OK] 数据检查通过，可以上传到 app 跑分析了。")


if __name__ == "__main__":
    main()
