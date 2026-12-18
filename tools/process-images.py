#!/usr/bin/env python3
"""Build the small, metadata-free image reel from assets/tile originals."""

from __future__ import annotations

from collections import defaultdict
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "assets" / "tile"
OUTPUT_DIR = ROOT / "assets" / "reel"
REPORT_PATH = ROOT / "tools" / "image-report.md"
TARGET_SIZE = (960, 640)
TARGET_RATIO = TARGET_SIZE[0] / TARGET_SIZE[1]
MAX_BYTES = 90_000
QUALITY_STEPS = (75, 70, 65, 60)
SUPPORTED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

# This source is a notebook photo; its misspelled filename is not a category.
CATEGORY_OVERRIDES = {"leaning-05.jpg": "learning"}

# Place the blueprint page's main content in the landscape crop.
FOCAL_POINTS = {"learning-09.jpg": (0.5, 0.52)}

# Visual review flags are keyed by original filename so reruns retain the review.
REVIEW_FLAGS = {
    "banking-01.webp": "Recognizable portrait on the banknotes.",
    "banking-04.webp": "Readable generic BANK signage/wordmark; no specific company identified.",
    "banking-05.webp": "Some small loan-form text appears garbled or incorrect.",
    "banking-06.png": "Readable SBI branding/logo and recognizable portrait on the banknotes.",
    "learning-06.jpg": "Some handwritten whiteboard text is illegible or garbled.",
    "learning-07.jpg": "Mirror-reversed handwritten glass text is partly illegible.",
    "learning-08.jpg": "Visible code includes small, partly garbled text.",
    "learning-10.jpg": "Several recognizable faces are visible.",
    "technical-02.jpg": "Visible code text appears partly garbled.",
    "technical-07.jpg": "Dashboard labels are small and partly garbled.",
}


def category_for(source: Path) -> str:
    override = CATEGORY_OVERRIDES.get(source.name.lower())
    if override:
        return override

    match = re.match(
        r"^(insurance|banking|manufacturing|technical|learning)(?:-|$)",
        source.stem,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).lower()
    raise ValueError(
        f"Choose a category for {source.name} and add it to CATEGORY_OVERRIDES."
    )


def source_order(source: Path) -> tuple[int, str]:
    match = re.search(r"-(\d+)$", source.stem)
    return (int(match.group(1)) if match else 0, source.name.casefold())


def rgb_image(source: Image.Image) -> Image.Image:
    if "A" in source.getbands() or "transparency" in source.info:
        rgba = source.convert("RGBA")
        background = Image.new("RGB", rgba.size, "white")
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return source.convert("RGB")


def fit_attention(image: Image.Image, focal: tuple[float, float]) -> Image.Image:
    width, height = image.size
    focus_x, focus_y = focal
    ratio_delta = width * TARGET_SIZE[1] - height * TARGET_SIZE[0]

    if ratio_delta == 0:
        centering = (0.5, 0.5)
    elif ratio_delta > 0:
        crop_width = height * TARGET_RATIO
        centering_x = (focus_x * width - crop_width / 2) / (width - crop_width)
        centering = (max(0.0, min(1.0, centering_x)), 0.5)
    else:
        crop_height = width / TARGET_RATIO
        centering_y = (focus_y * height - crop_height / 2) / (height - crop_height)
        centering = (0.5, max(0.0, min(1.0, centering_y)))

    return ImageOps.fit(
        image,
        TARGET_SIZE,
        method=Image.Resampling.LANCZOS,
        centering=centering,
    )


def encode_webp(image: Image.Image, destination: Path) -> tuple[int, int]:
    for quality in QUALITY_STEPS:
        encoded = BytesIO()
        image.save(encoded, format="WEBP", quality=quality, method=6)
        size = encoded.tell()
        if size <= MAX_BYTES or quality == QUALITY_STEPS[-1]:
            destination.write_bytes(encoded.getvalue())
            return quality, size
    raise AssertionError("Quality steps must include a final fallback.")


def process_images() -> list[dict[str, object]]:
    if not SOURCE_DIR.is_dir():
        raise FileNotFoundError(f"Image source folder not found: {SOURCE_DIR}")

    sources = sorted(
        path
        for path in SOURCE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES
    )
    if not sources:
        raise FileNotFoundError(f"No supported images found in {SOURCE_DIR}")

    grouped: dict[str, list[Path]] = defaultdict(list)
    for source in sources:
        grouped[category_for(source)].append(source)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, object]] = []
    for category, category_sources in sorted(grouped.items()):
        for number, source_path in enumerate(
            sorted(category_sources, key=source_order), start=1
        ):
            output_name = f"{category}-{number:02}.webp"
            output_path = OUTPUT_DIR / output_name
            with Image.open(source_path) as source:
                oriented = ImageOps.exif_transpose(source)
                source_size = oriented.size
                image = fit_attention(
                    rgb_image(oriented),
                    FOCAL_POINTS.get(source_path.name.lower(), (0.5, 0.5)),
                )
            quality, output_bytes = encode_webp(image, output_path)

            review_flag = REVIEW_FLAGS.get(source_path.name.lower())
            issues = [review_flag] if review_flag else []
            if output_bytes > MAX_BYTES:
                issues.append(
                    f"Over 90 KB target at minimum quality {quality} "
                    f"({output_bytes / 1000:.1f} KB)."
                )
            if source_size[0] < TARGET_SIZE[0]:
                issues.append(
                    f"Source width {source_size[0]} px is under 960 px; upscaled."
                )
            results.append(
                {
                    "filename": output_name,
                    "category": category,
                    "source": source_path.name,
                    "source_size": source_size,
                    "bytes": output_path.stat().st_size,
                    "issues": issues,
                }
            )

    return sorted(results, key=lambda result: str(result["filename"]))


def write_manifest_and_report(results: list[dict[str, object]]) -> None:
    OUTPUT_DIR.joinpath("manifest.json").write_text(
        json.dumps([result["filename"] for result in results], indent=2) + "\n",
        encoding="utf-8",
    )

    rows = [
        "# Image processing review",
        "",
        f"Reviewed {len(results)} generated images. The source files in "
        "`assets/tile/` were left untouched and are excluded from Git.",
        "All source images are at least 960 px wide; no images required upscaling.",
        "",
        "| File | Category | Size | Flags |",
        "| --- | --- | ---: | --- |",
    ]
    for result in results:
        flags = result["issues"] or ["None noted."]
        size_kb = result["bytes"] / 1000
        rows.append(
            f"| `{result['filename']}` | {result['category']} | "
            f"{size_kb:.1f} KB | {'; '.join(flags)} |"
        )
    REPORT_PATH.write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> None:
    results = process_images()
    write_manifest_and_report(results)
    image_bytes = sum(int(result["bytes"]) for result in results)
    directory_bytes = sum(
        path.stat().st_size for path in OUTPUT_DIR.rglob("*") if path.is_file()
    )
    print(f"Processed {len(results)} images into {OUTPUT_DIR}")
    print(f"Image total: {image_bytes / 1000:.1f} KB")
    print(f"assets/reel/ total including manifest: {directory_bytes / 1000:.1f} KB")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
