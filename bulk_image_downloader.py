"""
bulk_image_downloader.py
Downloads images from multiple engines (Bing, Flickr, Google if available).
Rotates keywords, rate-limits, deduplicates using image hashing, and stops at target_count.
"""

import os
import time
import hashlib
from pathlib import Path
from icrawler.builtin import BingImageCrawler, FlickrImageCrawler, GoogleImageCrawler
from PIL import Image
import imagehash

# CONFIG
TARGET = 800                   # desired minimum images
OUT_DIR = "bottle_dataset"     # output folder
KEYWORDS = [
    "water bottle",
    "plastic water bottle",
    "empty water bottle",
    "steel water bottle",
    "metal water bottle",
    "transparent water bottle",
    "bottle on table",
    "bottle on floor",
    "bottle side view",
    "bottle closeup",
    "sports water bottle",
    "reusable water bottle",
    "disposable water bottle",
    "bottle in hand",
    "bottle on desk",
    "bottle outdoor",
    "bottle indoor",
    "bottle with cap",
    "open water bottle",
    "filled water bottle"
]
ENGINES = ["bing", "flickr", "google"]   # order of preference
PER_KEYWORD_LIMIT = 150                  # max attempt per keyword per engine (script stops early when TARGET reached)
WAIT_BETWEEN_REQUESTS = 0.5              # seconds between requests (icrawler will still manage)
MAX_RETRIES_ENGINE = 1                   # if engine fails, continue to next

# Helpers
Path(OUT_DIR).mkdir(parents=True, exist_ok=True)
hashes = set()
downloaded = 0

def is_duplicate(img_path):
    try:
        img = Image.open(img_path).convert("RGB")
        h = str(imagehash.phash(img))
        if h in hashes:
            return True
        hashes.add(h)
        return False
    except Exception:
        return False

def cleanup_and_count():
    global downloaded
    # remove corrupt files and duplicates
    files = list(Path(OUT_DIR).glob("**/*"))
    files = [f for f in files if f.is_file()]
    hashes.clear()
    kept = 0
    for f in files:
        try:
            if is_duplicate(f):
                f.unlink()
            else:
                kept += 1
        except Exception:
            try:
                f.unlink()
            except Exception:
                pass
    downloaded = kept
    return kept

def run_bing(keyword, limit, save_dir):
    crawler = BingImageCrawler(storage={'root_dir': save_dir})
    crawler.crawl(keyword=keyword, max_num=limit, min_size=(50,50))

def run_flickr(keyword, limit, save_dir):
    crawler = FlickrImageCrawler(storage={'root_dir': save_dir})
    crawler.crawl(keyword=keyword, max_num=limit)

def run_google(keyword, limit, save_dir):
    crawler = GoogleImageCrawler(storage={'root_dir': save_dir})
    crawler.crawl(keyword=keyword, max_num=limit, min_size=(50,50))

engine_map = {
    "bing": run_bing,
    "flickr": run_flickr,
    "google": run_google
}

# MAIN
print("Start download. Target:", TARGET)
for keyword in KEYWORDS:
    if downloaded >= TARGET:
        break
    safe_kw = keyword.replace(" ", "_")
    for engine in ENGINES:
        if downloaded >= TARGET:
            break
        save_subdir = os.path.join(OUT_DIR, f"{safe_kw}__{engine}")
        os.makedirs(save_subdir, exist_ok=True)
        attempts = 0
        success = False
        while attempts <= MAX_RETRIES_ENGINE:
            try:
                print(f"[{engine.upper()}] -> '{keyword}'  saving to {save_subdir}  (attempt {attempts+1})")
                engine_map[engine](keyword, PER_KEYWORD_LIMIT, save_subdir)
                success = True
                break
            except Exception as e:
                print(f"Engine {engine} failed for '{keyword}' -> {e}")
                attempts += 1
                time.sleep(2)
        # small pause and cleanup/dedupe after each engine run
        time.sleep(WAIT_BETWEEN_REQUESTS)
        print("Cleaning and deduplicating...")
        downloaded = cleanup_and_count()
        print("Downloaded so far:", downloaded)
        # safety short sleep
        time.sleep(1)

# If still under target, augment by re-downloading with broader keywords
if downloaded < TARGET:
    print("Under target after first pass. Running wider keyword search with 'bottle' root keywords.")
    extra_kw = ["bottle", "drinking bottle", "water bottle product", "clear bottle", "bottle pack", "glass water bottle"]
    for keyword in extra_kw:
        if downloaded >= TARGET:
            break
        for engine in ENGINES:
            if downloaded >= TARGET:
                break
            save_subdir = os.path.join(OUT_DIR, f"{keyword.replace(' ', '_')}__{engine}")
            try:
                print(f"[{engine.upper()}] extra -> '{keyword}'")
                engine_map[engine](keyword, PER_KEYWORD_LIMIT, save_subdir)
            except Exception as e:
                print("failed:", e)
            time.sleep(WAIT_BETWEEN_REQUESTS)
            downloaded = cleanup_and_count()
            print("Downloaded so far:", downloaded)
            time.sleep(1)

print("Final cleanup...")
downloaded = cleanup_and_count()
print("Total images available:", downloaded)
print("Saved in folder:", os.path.abspath(OUT_DIR))
