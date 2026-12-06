"""Generate a small, reproducible synthetic Amazon-review sample.

The data is intentionally synthetic so the demo runs offline. Every row carries
`true_theme` and `true_sentiment` for demo aggregation and evaluation only; the
live pipeline never reads those columns.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sample_reviews.csv"
GOLD_OUT = ROOT / "gold_set.csv"

PRODUCTS = [
    {"id": "A", "name": "FreshGo 便携榨汁机", "asin": "B0FRESHGO1"},
    {"id": "B", "name": "BlendGo 2 便携榨汁机", "asin": "B0BLENDGO2"},
    {"id": "C", "name": "JuiceMate Mini 便携榨汁机", "asin": "B0JUICEMATE3"},
]

# (theme, sentiment, weight)
WEIGHTS = {
    "A": [
        ("blending_power", "pain", 0.18),
        ("battery_life", "pain", 0.16),
        ("capacity", "pain", 0.08),
        ("durability", "pain", 0.08),
        ("noise", "pain", 0.10),
        ("price_value", "pain", 0.03),
        ("customer_service", "pain", 0.03),
        ("cleaning", "delight", 0.10),
        ("leakage", "delight", 0.12),
        ("portability", "delight", 0.06),
        ("design", "delight", 0.03),
        ("charging", "delight", 0.03),
    ],
    "B": [
        ("blending_power", "delight", 0.22),
        ("battery_life", "delight", 0.18),
        ("portability", "delight", 0.10),
        ("design", "delight", 0.06),
        ("cleaning", "delight", 0.04),
        ("noise", "pain", 0.15),
        ("price_value", "pain", 0.09),
        ("customer_service", "pain", 0.08),
        ("durability", "pain", 0.04),
        ("capacity", "pain", 0.04),
    ],
    "C": [
        ("blending_power", "delight", 0.18),
        ("capacity", "delight", 0.08),
        ("price_value", "delight", 0.08),
        ("design", "delight", 0.02),
        ("leakage", "pain", 0.20),
        ("cleaning", "pain", 0.14),
        ("charging", "pain", 0.10),
        ("durability", "pain", 0.10),
        ("noise", "pain", 0.10),
    ],
}

TITLES = {
    ("blending_power", "pain"): ["Couldn't handle frozen fruit", "Weak blades", "Not for ice"],
    ("blending_power", "delight"): ["Surprisingly powerful", "Crushed ice with no problem", "Great for smoothies"],
    ("battery_life", "pain"): ["Battery dies too fast", "Barely lasts two blends", "Needs charging constantly"],
    ("battery_life", "delight"): ["Battery lasts all week", "Great battery life", "One charge, many smoothies"],
    ("leakage", "pain"): ["Leaked in my bag", "The seal failed", "Not leak-proof"],
    ("leakage", "delight"): ["No leaks so far", "Toss it in my bag", "Seal works great"],
    ("cleaning", "pain"): ["Hard to clean", "Food gets stuck", "Cleaning is a chore"],
    ("cleaning", "delight"): ["Rinses clean in seconds", "Easy to clean", "No scrubbing needed"],
    ("noise", "pain"): ["Very loud", "Sounds like a lawn mower", "Too noisy for the office"],
    ("noise", "delight"): ["Quieter than expected", "Not too loud", "Discreet enough"],
    ("portability", "pain"): ["Too bulky to carry", "Not travel-friendly", "Heavy for its size"],
    ("portability", "delight"): ["Perfect for travel", "Fits in my bag", "Take it everywhere"],
    ("capacity", "pain"): ["Smaller than expected", "Too small for one smoothie", "Cup is tiny"],
    ("capacity", "delight"): ["Perfect single serving", "Good size for one", "Fits my routine"],
    ("charging", "pain"): ["Charging port is awkward", "Cable falls out", "Slow to charge"],
    ("charging", "delight"): ["USB-C is convenient", "Charges fast", "Easy to charge"],
    ("durability", "pain"): ["Motor died after two weeks", "Feels cheap", "Not built to last"],
    ("durability", "delight"): ["Feels solid", "Well-made", "No issues after a month"],
    ("customer_service", "pain"): ["Support never replied", "Return process is a nightmare", "No help at all"],
    ("customer_service", "delight"): ["Support replaced it quickly", "Great customer service", "They stood behind it"],
    ("design", "pain"): ["Looks cheap in person", "Color is off", "Ugly design"],
    ("design", "delight"): ["Looks great on my desk", "Love the color", "Nice design"],
    ("price_value", "pain"): ["Overpriced", "Not worth the money", "Too expensive for what it does"],
    ("price_value", "delight"): ["Great value", "Worth every penny", "Good price for the quality"],
}

BODIES = {
    ("blending_power", "pain"): [
        "Tried to blend {blend_item} and it left big chunks. The blades just spin and nothing happens.",
        "I wanted a quick smoothie with {blend_item}, but it couldn't handle it. My old blender did fine.",
        "The motor bogs down with {blend_item}. I have to shake it constantly and still get pieces.",
        "It says it can crush ice, but {blend_item} came out mostly whole. Very disappointing.",
    ],
    ("blending_power", "delight"): [
        "Crushed {blend_item} without any problem. Surprisingly powerful for its size.",
        "I use it for {blend_item} every morning and it comes out smooth. No chunks at all.",
        "Handles frozen fruit and ice easily. Better than I expected.",
        "The blades are stronger than they look. {blend_item} was no challenge.",
    ],
    ("battery_life", "pain"): [
        "A full charge barely lasts {n} blends. It died halfway through my {item}.",
        "The battery is the weak point. I charge it every night and still run out.",
        "After {duration}, the battery holds less and less. I can't rely on it.",
        "It died in the middle of making {item}. Now I have to carry a power bank.",
    ],
    ("battery_life", "delight"): [
        "I get {n} blends per charge. Great for a week of gym smoothies.",
        "The battery lasts longer than I expected. I only charge it once a week.",
        "Used it every day for {duration} and still had charge left.",
        "One charge got me through a whole trip. Very convenient.",
    ],
    ("leakage", "pain"): [
        "It leaked all over my {place}. The seal came loose after a few uses.",
        "The lid doesn't seal properly. I found {item} in my bag.",
        "Leaked in my {place} even when I tightened the lid. Not safe to carry.",
        "The seal is the weak point. It dripped onto my laptop.",
    ],
    ("leakage", "delight"): [
        "No leaks so far. I toss it in my {place} with a laptop and don't worry.",
        "The seal is tight. I carry it in my {place} every day.",
        "Never leaked once, even with {item} inside.",
        "Finally a portable blender that doesn't leak in my {place}.",
    ],
    ("cleaning", "pain"): [
        "The blade base is hard to clean. {food} gets stuck under the blades.",
        "Cleaning takes longer than making the smoothie. {food} hides in the corners.",
        "You need a bottle brush to clean it properly. Not convenient at the office.",
        "The gasket traps {food} and starts to smell after a few days.",
    ],
    ("cleaning", "delight"): [
        "Rinses clean in seconds. Much easier than my old bullet blender.",
        "Add water and a drop of soap, blend, and it's clean. No scrubbing.",
        "The cup and blade are easy to separate. Cleaning is not a problem.",
        "I clean it at the office sink in under a minute.",
    ],
    ("noise", "pain"): [
        "It works, but it's loud enough that my {person} asked what was happening.",
        "Sounds like a lawn mower. I can't use it in the office.",
        "The noise is worse than the blending. My {person} can hear it in the next room.",
        "For a small blender it is surprisingly loud. I avoid using it early in the morning.",
    ],
    ("noise", "delight"): [
        "Quieter than I expected. I can use it in the office without bothering anyone.",
        "Not silent, but much quieter than my old blender.",
        "The noise is acceptable for a portable blender.",
        "I was worried about the noise, but it's fine for a quick blend.",
    ],
    ("portability", "pain"): [
        "Too bulky to carry in my {place}. It takes up half the space.",
        "It's heavier than it looks. Not something I want to carry all day.",
        "The cup doesn't fit in my car holder. Not as portable as advertised.",
        "I bought it for travel but it's too big for my {place}.",
    ],
    ("portability", "delight"): [
        "Fits in my {place} and doesn't take up much space.",
        "I take it to the gym, office, and on trips. Very portable.",
        "Light enough to carry all day. The size is perfect.",
        "It fits in my cup holder and my {place}. Exactly what I wanted.",
    ],
    ("capacity", "pain"): [
        "The cup is smaller than expected. I have to make two batches for one smoothie.",
        "It only holds enough for a small snack, not a meal replacement.",
        "The capacity is too small for my protein shake. I need a bigger cup.",
        "I wish it held more. One blend is not enough for breakfast.",
    ],
    ("capacity", "delight"): [
        "Perfect single-serving size. Fits in my bag and my routine.",
        "The capacity is just right for one smoothie.",
        "Good size for a snack or a light breakfast.",
        "I like that it's small. It doesn't take up counter space.",
    ],
    ("charging", "pain"): [
        "The charging port is awkward and the cable falls out. USB-C would be better.",
        "It takes forever to charge. I can't use it while it's charging.",
        "The charging cable is short and proprietary. Annoying to travel with.",
        "Charging is unreliable. Sometimes it doesn't connect at all.",
    ],
    ("charging", "delight"): [
        "USB-C charging is fast and convenient. I use the same cable as my phone.",
        "Charges quickly and the port is easy to reach.",
        "I like that it uses USB-C. One less cable to carry.",
        "Charging is simple and fast. No complaints.",
    ],
    ("durability", "pain"): [
        "The motor started smelling burnt after two weeks. Not built to last.",
        "The plastic cracked after a month. I expected better quality.",
        "It feels cheap and the blade wobbles. I don't trust it.",
        "Stopped working after {duration}. Support said it was normal wear.",
    ],
    ("durability", "delight"): [
        "Feels solid and well-made. No issues after a month.",
        "I've used it daily for {duration} and it still works like new.",
        "The build quality is better than the price suggests.",
        "No cracks, no weird smells. Holding up well.",
    ],
    ("customer_service", "pain"): [
        "Support never answered my email. The return process is a nightmare.",
        "I tried to get a replacement and got ignored for two weeks.",
        "Customer service is useless. They blamed me for the leak.",
        "No response after three emails. I gave up.",
    ],
    ("customer_service", "delight"): [
        "Support replaced my unit quickly, no questions asked.",
        "Customer service was responsive and helpful.",
        "They stood behind the product and sent a new seal.",
        "I had an issue and they fixed it within a week.",
    ],
    ("design", "pain"): [
        "Looks cheaper in person than in the photos. The color is off.",
        "The design is awkward. The button is hard to press.",
        "It looks nice but feels flimsy. Style over substance.",
    ],
    ("design", "delight"): [
        "Looks great on my desk. The color is exactly as pictured.",
        "I get compliments on it. The design is clean and modern.",
        "Small, cute, and easy to store. I like the look.",
        "The design is simple and doesn't look out of place in the office.",
    ],
    ("price_value", "pain"): [
        "Overpriced for what it does. You can get a better blender for less.",
        "Not worth the money. The motor is weak and the cup is small.",
        "I regret paying this much. A basic blender would do more.",
        "Too expensive for a product that leaks.",
    ],
    ("price_value", "delight"): [
        "Great value for the price. Does everything I need.",
        "Worth every penny. I use it every day.",
        "Good price for the quality. I would buy it again.",
        "I was hesitant, but it's worth it for the convenience.",
    ],
}

OPENINGS_PAIN = [
    "Bought this for {occasion}, but I'm disappointed.",
    "I've been using this for {duration} and it's not holding up.",
    "Wanted a portable blender for {occasion}, but this isn't it.",
    "Got this as a gift and finally tried it.",
    "After reading the reviews, I expected more.",
    "Honest review after {duration} of use.",
]

OPENINGS_DELIGHT = [
    "Bought this for {occasion}.",
    "I've been using this for {duration} and I'm impressed.",
    "Wanted a portable blender for {occasion} and this fits the bill.",
    "Got this as a gift and finally tried it.",
    "I use it mainly for {occasion}.",
    "Honest review after {duration} of use.",
]

OPENINGS_NEUTRAL = [
    "Bought this for {occasion}.",
    "I've been using this for {duration}.",
    "Wanted a portable blender for {occasion}.",
    "Got this as a gift and finally tried it.",
    "I use it mainly for {occasion}.",
]

CLOSINGS = {
    "pain": ["Would not buy again.", "Two stars because the concept is good.", "Hope they fix this in the next version.", "Save your money."],
    "neutral": ["It's okay, nothing special.", "Does the job, but I'm not impressed.", "Mixed feelings."],
    "delight": ["Would recommend for light use.", "Happy with the purchase.", "Does exactly what I needed.", "No regrets."],
}

ITEMS = ["frozen berries", "ice cubes", "frozen mango", "protein powder", "baby food", "leafy greens", "coffee", "a protein shake"]
BLEND_ITEMS = ["frozen berries", "ice cubes", "frozen mango", "baby food", "leafy greens", "coffee", "a protein shake"]
PLACES = ["backpack", "gym bag", "desk", "car seat", "lunch bag"]
PEOPLE = ["coworker", "roommate", "wife", "kid"]
FOODS = ["berry seeds", "protein powder", "spinach", "peanut butter"]
NUMBERS = ["two", "three", "four"]
DURATIONS = ["a week", "two weeks", "a month", "three months"]
OCCASIONS = ["the office", "the gym", "travel", "making baby food", "my protein shakes"]
VARIANTS = ["White", "Black", "Mint", "Pink", "标准版"]


def allocate(weights: list[tuple[str, str, float]], n: int) -> list[tuple[str, str]]:
    raw = {(theme, sentiment): weight * n for theme, sentiment, weight in weights}
    counts = {key: int(value) for key, value in raw.items()}
    remainder = n - sum(counts.values())
    fractions = sorted(raw.items(), key=lambda item: item[1] - int(item[1]), reverse=True)
    for key, _ in fractions[:remainder]:
        counts[key] += 1
    result: list[tuple[str, str]] = []
    for key, count in counts.items():
        result.extend([key] * count)
    return result


def rating_for(sentiment: str, rng: random.Random) -> int:
    if sentiment == "pain":
        return rng.choice([1, 2, 2, 2, 3])
    if sentiment == "delight":
        return rng.choice([5, 5, 5, 4, 4, 3])
    return rng.choice([3, 3, 4, 2])


def main() -> None:
    rng = random.Random(42)
    start = date(2026, 8, 1)
    rows: list[dict[str, object]] = []

    for product in PRODUCTS:
        assignments = allocate(WEIGHTS[product["id"]], 40)
        rng.shuffle(assignments)
        for index, (theme, sentiment) in enumerate(assignments, start=1):
            body = rng.choice(BODIES[(theme, sentiment)])
            body = body.format(
                item=rng.choice(ITEMS),
                blend_item=rng.choice(BLEND_ITEMS),
                place=rng.choice(PLACES),
                person=rng.choice(PEOPLE),
                food=rng.choice(FOODS),
                n=rng.choice(NUMBERS),
                duration=rng.choice(DURATIONS),
            )
            openings = (
                OPENINGS_PAIN
                if sentiment == "pain"
                else OPENINGS_DELIGHT
                if sentiment == "delight"
                else OPENINGS_NEUTRAL
            )
            opening = rng.choice(openings).format(
                occasion=rng.choice(OCCASIONS),
                duration=rng.choice(DURATIONS),
            )
            closing = rng.choice(CLOSINGS[sentiment])
            text = f"{opening} {body}"
            if rng.random() < 0.45:
                text = f"{text} {closing}"

            review_date = start + timedelta(days=rng.randint(0, 120))
            rows.append(
                {
                    "review_id": f"{product['id']}-{index:03d}",
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "asin": product["asin"],
                    "rating": rating_for(sentiment, rng),
                    "title": rng.choice(TITLES[(theme, sentiment)]),
                    "body": text,
                    "date": review_date.isoformat(),
                    "variant": rng.choice(VARIANTS),
                    "verified": rng.random() < 0.8,
                    "helpful_votes": int(rng.choice([0, 0, 0, 1, 2, 3, 5, 8, 12, 20, 35, 50])),
                    "true_theme": theme,
                    "true_sentiment": sentiment,
                }
            )

    rng.shuffle(rows)

    with OUT.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # A small gold set: 2 pain reviews and 1 delight review per product per top theme.
    gold: list[dict[str, str]] = []
    for product in PRODUCTS:
        product_rows = [row for row in rows if row["product_id"] == product["id"]]
        by_theme: dict[str, list[dict[str, object]]] = {}
        for row in product_rows:
            by_theme.setdefault(str(row["true_theme"]), []).append(row)
        for theme, items in sorted(by_theme.items()):
            picked = [row for row in items if row["true_sentiment"] == "pain"][:2]
            if not picked:
                picked = items[:2]
            for row in picked:
                gold.append(
                    {
                        "review_id": str(row["review_id"]),
                        "expected_theme": theme,
                        "expected_sentiment": str(row["true_sentiment"]),
                    }
                )

    with GOLD_OUT.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=["review_id", "expected_theme", "expected_sentiment"])
        writer.writeheader()
        writer.writerows(gold)

    print(f"Wrote {len(rows)} reviews to {OUT}")
    print(f"Wrote {len(gold)} gold rows to {GOLD_OUT}")


if __name__ == "__main__":
    main()
