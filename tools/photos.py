"""Prepare the local photography gallery. Publishing is a separate, explicit step."""

import argparse
import hashlib
import html
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "photography" / "gallery"
MANIFEST = GALLERY / "gallery.json"


def shared_photo(link):
    if urlsplit(link).hostname not in ("photos.app.goo.gl", "photos.google.com"):
        raise ValueError("Expected a Google Photos share link")
    with urlopen(link, timeout=30) as response:
        page = response.read().decode("utf-8")
    match = re.search(r'<meta property="og:image" content="([^"]+)"', page)
    if not match:
        raise ValueError("No public preview. Check the share link or use a local file.")
    url = html.unescape(match[1])
    if not re.fullmatch(r"https://lh\d+\.googleusercontent\.com/.+", url):
        raise ValueError("Unexpected preview host")
    # The share card specifies a cropped thumbnail. Fetch a bounded, uncropped copy once.
    url = url.split("=")[0] + "=w2400-h2400"
    with urlopen(url, timeout=30) as response:
        return Image.open(io.BytesIO(response.read()))


def render(source, key):
    original = shared_photo(source) if source.startswith("https://") else Image.open(ROOT / Path(source).expanduser())
    with original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    image.info.clear()
    image.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
    image.save(GALLERY / f"{key}.webp", quality=87)
    width, height = image.size
    image.thumbnail((900, 900), Image.Resampling.LANCZOS)
    image.save(GALLERY / f"{key}-small.webp", quality=80)
    return {"width": width, "height": height, "smallWidth": image.width}


def prepare():
    links = ROOT / "photos.txt"
    if not links.is_file():
        raise SystemExit("Create photos.txt in the repository root first.")
    lines = links.read_text().splitlines()
    sources = {
        hashlib.sha256(s.encode()).hexdigest()[:16]: s
        for s in map(str.strip, lines) if s
    }
    if not sources:
        raise SystemExit("Add one Google Photos link or local photo path per line to photos.txt.")
    GALLERY.mkdir(parents=True, exist_ok=True)
    previous = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []
    # Preserve the hand-edited order and captions; append new photos in input order.
    photos = {p["id"]: p for p in previous if p["id"] in sources}
    for number, (key, source) in enumerate(sources.items(), 1):
        thumbnail = GALLERY / f"{key}-small.webp"
        try:
            regenerate = key not in photos or not thumbnail.is_file() or not (GALLERY / f"{key}.webp").is_file()
            if regenerate:
                sizes = render(source, key)
                photos.setdefault(key, {"id": key, "title": "", "alt": ""}).update(sizes)
                print(f"{number:02d}  {key}  {sizes['width']} x {sizes['height']}", flush=True)
            # Let Masonry compare colors without downloading every image on page load.
            if regenerate or "rgb" not in photos[key]:
                with Image.open(thumbnail) as image:
                    photos[key]["rgb"] = image.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
        except (OSError, ValueError) as error:
            raise SystemExit(f"Photo {number}: {error}") from None
    temp = MANIFEST.with_suffix(".tmp")
    temp.write_text(json.dumps(list(photos.values()), indent=2, ensure_ascii=False) + "\n")
    temp.replace(MANIFEST)
    print(f"{len(photos)} photos ready. Review order, titles and alt text in {MANIFEST.relative_to(ROOT)}.")


def publish(account):
    if not re.fullmatch(r"[a-z0-9]{3,24}", account):
        raise SystemExit("Use the storage account name, not a URL or an access key.")
    if not MANIFEST.is_file():
        raise SystemExit("Run python3 tools/photos.py to prepare the gallery first.")
    photos = json.loads(MANIFEST.read_text())
    if not photos or any(not p.get("alt", "").strip() for p in photos):
        raise SystemExit("Review the gallery and add alt text for each photo before publishing.")
    expected = {GALLERY / f"{p['id']}{s}.webp" for p in photos for s in ("", "-small")}
    if expected != set(GALLERY.rglob("*.webp")):
        raise SystemExit("The WebP files don't match gallery.json. Check the upload folder first.")
    options = ["--account-name", account, "--auth-mode", "login", "--overwrite", "true",
               "--only-show-errors", "--output", "none"]
    # Publish the manifest last so it never refers to a pending upload.
    subprocess.run(["az", "storage", "blob", "upload-batch", *options, "--destination", "gallery",
                    "--source", GALLERY, "--pattern", "*.webp", "--content-type", "image/webp",
                    "--content-cache-control", "public, max-age=86400"], check=True)
    subprocess.run(["az", "storage", "blob", "upload", *options, "--container-name", "gallery",
                    "--file", MANIFEST, "--name", MANIFEST.name, "--content-type", "application/json",
                    "--content-cache-control", "no-cache"], check=True)

    base = f"https://{account}.blob.core.windows.net/gallery/"
    origin = "https://zoeadams.net"
    try:
        request = Request(base + MANIFEST.name, headers={"Origin": origin})
        with urlopen(request, timeout=30) as response:
            if response.headers.get("Access-Control-Allow-Origin") not in (origin, "*"):
                raise SystemExit(f"Uploaded, but Blob CORS must allow GET from {origin}.")
            if json.load(response) != photos:
                raise SystemExit("The public manifest does not match the local gallery.")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Uploaded, but the public manifest could not be read. Check Blob access: {error}") from None
    (GALLERY.parent / "source.json").write_text(json.dumps({"base": base}) + "\n")
    print(f"Published {base}gallery.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", metavar="ACCOUNT", help="Upload the reviewed gallery to Azure Blob Storage")
    args = parser.parse_args()
    if args.publish:
        publish(args.publish)
    else:
        prepare()
