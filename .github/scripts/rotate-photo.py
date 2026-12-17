import json
import random
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.request import urlopen


GALLERY_URL = "https://edwintakahashi.com"
PHOTO_BLOCK = re.compile(
    r'(?P<indent> +)<img src="(?P<url>https://edwintakahashi\.com/photos/thumbs/[^"\n]+)" '
    r'width="600" alt="[^"\n]*" /><br />\n'
    r'(?P=indent)<sub><em>\d{4}-\d{2}-\d{2}</em></sub>'
)


def main():
    readme = Path("README.md")
    original = readme.read_text(encoding="utf-8")
    matches = list(PHOTO_BLOCK.finditer(original))
    if len(matches) != 1:
        raise SystemExit("Expected exactly one gallery photo and date in README.md")
    current = matches[0]

    with urlopen(f"{GALLERY_URL}/", timeout=20) as response:
        gallery = response.read().decode("utf-8")
    data_start = re.search(r"window\.__PHOTOS__\s*=\s*", gallery)
    if data_start is None:
        raise SystemExit("Could not find the gallery photo list")
    photos, _ = json.JSONDecoder().raw_decode(gallery[data_start.end():])

    candidates = []
    for photo in photos:
        thumbnail = photo.get("thumbSrc") or ""
        if not re.fullmatch(r"/photos/thumbs/[\w.-]+\.(?:jpe?g|png|webp)", thumbnail):
            continue
        url = GALLERY_URL + thumbnail
        if url == current["url"]:
            continue
        try:
            captured = date.fromisoformat((photo.get("date") or "").split("T", 1)[0])
        except ValueError:
            continue
        candidates.append((url, captured, (photo.get("alt") or "").strip()))

    if not candidates:
        print("No different gallery photo with a date; keeping the current photo.")
        return

    url, captured, alt = random.choice(candidates)
    if not alt or re.fullmatch(r"[\d\s:-]+", alt):
        alt = "Photograph from my gallery"
    with urlopen(url, timeout=20) as response:
        if response.headers.get_content_maintype() != "image":
            raise SystemExit("The selected thumbnail did not return an image")

    indent = current["indent"]
    replacement = (
        f'{indent}<img src="{url}" width="600" alt="{escape(alt)}" /><br />\n'
        f'{indent}<sub><em>{captured.isoformat()}</em></sub>'
    )
    readme.write_text(
        original[:current.start()] + replacement + original[current.end():],
        encoding="utf-8",
    )
    print(f"Selected gallery thumbnail for {captured.isoformat()}: {url}")


if __name__ == "__main__":
    main()
