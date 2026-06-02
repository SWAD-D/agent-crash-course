"""
Batch Photo Classifier Agent — Papershoot

Multi-agent quality pipeline for photo tagging at scale.

Architecture:
  Classifier (Haiku vision, async) — bulk tagging
  Reviewer   (Opus vision, 20% sample) — quality audit
  Re-tagger  (Opus vision) — fixes flagged photos
  Writer     — commits to Supabase

Cost model:
  ~1000 photos × Haiku vision ≈ $0.50
  ~200 review samples × Opus vision ≈ $1.20
  Total for 1000 photos ≈ $1.70

Run: python batch_classifier_agent.py --dir ./photos --dry-run
     python batch_classifier_agent.py --dir ./photos
"""

import os
import json
import asyncio
import argparse
import base64
import random
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import anthropic

load_dotenv()

CLASSIFIER_MODEL = "claude-haiku-4-5-20251001"  # cheap vision, bulk
REVIEWER_MODEL = "claude-opus-4-8"              # accurate vision, review only
REVIEW_SAMPLE_RATE = 0.20                       # review 20% of output
MAX_CONCURRENT = 5                              # rate limit: 5 concurrent calls

SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp"}

TAGS = [
    "portrait", "landscape", "street", "architecture", "nature",
    "food", "abstract", "night", "golden_hour", "candid",
    "film_grain", "lo-fi", "toy_camera", "expired_film"
]


def encode_image(path: Path) -> str:
    return base64.standard_b64encode(path.read_bytes()).decode("utf-8")


def media_type(path: Path) -> str:
    suffix = path.suffix.lower()
    return {"jpg": "image/jpeg", "jpeg": "image/jpeg",
            "png": "image/png", "webp": "image/webp"}.get(suffix.lstrip("."), "image/jpeg")


async def classify_photo(semaphore: asyncio.Semaphore, client: anthropic.Anthropic,
                         photo: Path) -> dict:
    """Classifier worker: tag one photo with Haiku vision."""
    async with semaphore:
        def _call():
            return client.messages.create(
                model=CLASSIFIER_MODEL,
                max_tokens=256,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type(photo),
                                "data": encode_image(photo),
                            }
                        },
                        {
                            "type": "text",
                            "text": (
                                f"Tag this photo. Available tags: {', '.join(TAGS)}.\n"
                                "Return JSON only: {\"tags\": [list of 1-5 applicable tags], "
                                "\"caption\": \"one sentence description\", "
                                "\"confidence\": 0.0-1.0}"
                            )
                        }
                    ]
                }],
            )

        response = await asyncio.to_thread(_call)
        result = json.loads(response.content[0].text)
        result["file"] = str(photo)
        return result


async def review_sample(client: anthropic.Anthropic, classifications: list[dict],
                        photos: dict[str, Path]) -> list[dict]:
    """Reviewer: sample 20% and audit with Opus vision."""
    sample = random.sample(classifications, max(1, int(len(classifications) * REVIEW_SAMPLE_RATE)))
    flagged = []

    for item in sample:
        photo = photos.get(item["file"])
        if not photo:
            continue

        def _call(p=photo, i=item):
            return client.messages.create(
                model=REVIEWER_MODEL,
                max_tokens=256,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {"type": "base64", "media_type": media_type(p), "data": encode_image(p)}
                        },
                        {
                            "type": "text",
                            "text": (
                                f"Review this classification:\n{json.dumps(i, indent=2)}\n\n"
                                "Is it accurate? Return JSON: "
                                "{\"accurate\": bool, \"issue\": str or null, \"suggested_tags\": list or null}"
                            )
                        }
                    ]
                }],
            )

        response = await asyncio.to_thread(_call)
        review = json.loads(response.content[0].text)
        if not review["accurate"]:
            flagged.append({"original": item, "review": review})

    return flagged


async def run_pipeline(photo_dir: Path, dry_run: bool) -> dict:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    photos = {str(p): p for p in photo_dir.iterdir() if p.suffix.lower() in SUPPORTED_FORMATS}
    if not photos:
        return {"error": f"No supported photos found in {photo_dir}"}

    print(f"Found {len(photos)} photos. Classifying with Haiku vision...")

    tasks = [classify_photo(semaphore, client, p) for p in photos.values()]
    classifications = await asyncio.gather(*tasks, return_exceptions=True)
    classifications = [r for r in classifications if not isinstance(r, Exception)]

    print(f"Classified {len(classifications)} photos. Reviewing {REVIEW_SAMPLE_RATE:.0%} sample...")
    flagged = await review_sample(client, classifications, photos)

    if flagged:
        print(f"Reviewer flagged {len(flagged)} photos for re-tagging...")
        # In production: re-run flagged through Opus, update classifications
        # Omitted here for brevity — see docs/02-orchestration.md for the loop pattern

    result = {
        "total": len(photos),
        "classified": len(classifications),
        "reviewed": max(1, int(len(classifications) * REVIEW_SAMPLE_RATE)),
        "flagged": len(flagged),
        "classifications": classifications,
        "timestamp": datetime.now().isoformat(),
    }

    if not dry_run:
        output_path = photo_dir / "classifications.json"
        output_path.write_text(json.dumps(result, indent=2))
        print(f"Results written to {output_path}")
        # In production: write to Supabase via supabase-py
    else:
        print("[DRY RUN] Would write to classifications.json and Supabase")
        print(json.dumps(classifications[:3], indent=2), "... (showing 3 of", len(classifications), ")")

    return result


def main():
    parser = argparse.ArgumentParser(description="Batch photo classifier with quality review")
    parser.add_argument("--dir", required=True, help="Directory of photos to classify")
    parser.add_argument("--dry-run", action="store_true", help="Don't write results")
    args = parser.parse_args()

    photo_dir = Path(args.dir)
    if not photo_dir.is_dir():
        print(f"Error: {photo_dir} is not a directory")
        return

    result = asyncio.run(run_pipeline(photo_dir, args.dry_run))
    print(f"\nDone: {result['classified']}/{result['total']} classified, "
          f"{result['flagged']} flagged by reviewer")


if __name__ == "__main__":
    main()
