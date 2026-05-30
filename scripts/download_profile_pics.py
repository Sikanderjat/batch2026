"""
Download Profile Pictures from Instagram (Playwright)
======================================================
Uses a real browser to login to Instagram and download profile pics.
On first run, a visible browser opens for you to login manually.
After that, the saved session is reused automatically.

Usage:
    python scripts/download_profile_pics.py
"""

import os
import sys
import io
import re
import time
import json
import requests
import openpyxl
from pathlib import Path
from urllib.parse import urlparse

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# --- Configuration -----------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
EXCEL_PATH = BASE_DIR / "Batch2022 (1).xlsx"
OUTPUT_DIR = BASE_DIR / "profile_pics"
PROGRESS_FILE = OUTPUT_DIR / "_progress.json"
SESSION_DIR = OUTPUT_DIR / "_browser_session"

# Ensure output directory exists
OUTPUT_DIR.mkdir(exist_ok=True)

# Instagram credentials — read from environment variables
INSTA_USERNAME = os.getenv("INSTA_USERNAME")
INSTA_PASSWORD = os.getenv("INSTA_PASSWORD")
if not INSTA_USERNAME or not INSTA_PASSWORD:
    print("ERROR: Set INSTA_USERNAME and INSTA_PASSWORD environment variables.")
    sys.exit(1)


# --- Helpers -----------------------------------------------------------------

def sanitize_filename(name: str) -> str:
    """Create a safe filename from a student name."""
    name = name.strip().lower()
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'[\s]+', '_', name)
    return name


def load_progress() -> dict:
    """Load download progress to support resuming."""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, 'r') as f:
            return json.load(f)
    return {"instagram": {}}


def save_progress(progress: dict):
    """Save download progress."""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, indent=2)


def download_image(url: str, save_path: Path) -> bool:
    """Download an image from a URL and save it."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30, stream=True)
        response.raise_for_status()

        content_type = response.headers.get('content-type', '')

        # Determine extension from content type
        ext = '.jpg'  # default
        if 'png' in content_type:
            ext = '.png'
        elif 'webp' in content_type:
            ext = '.webp'

        final_path = save_path.with_suffix(ext)
        with open(final_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        size_kb = final_path.stat().st_size / 1024
        print(f"    [OK] Saved ({size_kb:.1f} KB): {final_path.name}")
        return True

    except Exception as e:
        print(f"    [FAIL] Download failed: {e}")
        return False


def extract_instagram_username(url: str) -> str | None:
    """Extract username from an Instagram URL."""
    if not url:
        return None
    url = url.split('?')[0].rstrip('/')
    parsed = urlparse(url)
    path_parts = [p for p in parsed.path.split('/') if p]
    if path_parts:
        return path_parts[0]
    return None


# --- Instagram Login via Playwright ------------------------------------------

def login_instagram(playwright):
    """
    Login to Instagram using Playwright.
    First run: opens a VISIBLE browser for manual login + challenge handling.
    Subsequent runs: reuses the saved session (headless).
    """
    has_session = SESSION_DIR.exists() and any(SESSION_DIR.iterdir())

    if has_session:
        # Try reusing saved session (headless)
        print("  Found saved session, trying headless...")
        try:
            browser = playwright.chromium.launch_persistent_context(
                str(SESSION_DIR),
                headless=True,
                channel="chrome",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 720}
            )
            page = browser.pages[0] if browser.pages else browser.new_page()
            page.goto("https://www.instagram.com/", wait_until="networkidle", timeout=30000)
            time.sleep(3)

            if "login" not in page.url.lower():
                print("  [OK] Session restored - logged in!")
                return browser, page
            else:
                print("  [!] Session expired, opening browser for fresh login...")
                browser.close()
        except Exception as e:
            print(f"  [!] Session restore failed: {e}")

    # Open a VISIBLE browser for the user to login manually
    print("\n  ===================================================")
    print("  A Chrome window will open for you to login.")
    print("  Please login to Instagram in that window.")
    print("  The script will continue automatically after login.")
    print("  ===================================================\n")

    browser = playwright.chromium.launch_persistent_context(
        str(SESSION_DIR),
        headless=False,  # VISIBLE browser
        channel="chrome",  # Use installed Chrome
        args=["--start-maximized", "--auto-open-devtools-for-tabs=false"],
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 720},
        no_viewport=False
    )
    page = browser.pages[0] if browser.pages else browser.new_page()
    page.goto("https://www.instagram.com/accounts/login/", wait_until="networkidle", timeout=30000)
    time.sleep(3)

    # Try auto-filling credentials and clicking login
    try:
        username_input = page.query_selector('input[name="username"]')
        password_input = page.query_selector('input[name="password"]')
        if username_input and password_input:
            username_input.fill(INSTA_USERNAME)
            password_input.fill(INSTA_PASSWORD)
            time.sleep(1)
            # Try to click the login button automatically
            login_btn = page.query_selector('button[type="submit"]')
            if login_btn:
                login_btn.click()
                print("  Auto-filled credentials and clicked Login.")
            else:
                print("  Auto-filled credentials. Click 'Log In' in the browser.")
    except Exception:
        print("  Could not auto-fill. Please type your credentials manually.")

    # Wait for the user to complete login (check every 3 seconds)
    print("  Waiting for login to complete...")
    print("  (If Instagram asks for verification, complete it in the browser)")
    max_wait = 300  # 5 minutes
    waited = 0
    while waited < max_wait:
        time.sleep(3)
        waited += 3
        current_url = page.url.lower()

        # Only the actual login page path means we're not logged in yet
        # After login, Instagram goes to /accounts/onetap/, feed, or home
        is_login_page = "/accounts/login" in current_url
        is_challenge = "/challenge/" in current_url

        if not is_login_page and not is_challenge:
            print(f"  [OK] Login detected! (redirected to: {page.url})")
            break
        if waited % 15 == 0:
            print(f"    Still waiting... ({waited}s / {max_wait}s) - current: {page.url}")
    else:
        print("  [TIMEOUT] Login took too long. Please try again.")
        browser.close()
        return None, None

    # Dismiss popups
    time.sleep(2)
    try:
        not_now = page.query_selector('button:has-text("Not Now")')
        if not_now:
            not_now.click()
            time.sleep(2)
        not_now = page.query_selector('button:has-text("Not Now")')
        if not_now:
            not_now.click()
            time.sleep(1)
    except Exception:
        pass

    print("  Session saved for future runs!")
    return browser, page


# --- Profile Pic Downloader --------------------------------------------------

def download_instagram_pics(students: list, progress: dict):
    """Download profile pictures from Instagram using Playwright."""
    print("\n" + "=" * 60)
    print("  INSTAGRAM PROFILE PICTURES")
    print("=" * 60)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser, page = login_instagram(pw)
        if not browser or not page:
            print("  [FAIL] Could not login. Aborting.")
            return

        success_count = 0
        fail_count = 0
        skip_count = 0

        for student in students:
            sno = student['sno']
            name = student['name']
            insta_url = student['instagram']

            if not insta_url:
                continue

            filename = f"{sno}_{sanitize_filename(name)}"
            file_key = f"{sno}_{name}"

            # Check if already downloaded
            if file_key in progress.get("instagram", {}):
                skip_count += 1
                continue

            username = extract_instagram_username(insta_url)
            if not username:
                print(f"\n  [{sno}] {name}: Could not extract username from {insta_url}")
                fail_count += 1
                continue

            print(f"\n  [{sno}] {name} (@{username})")

            try:
                profile_url = f"https://www.instagram.com/{username}/"
                page.goto(profile_url, wait_until="networkidle", timeout=20000)
                time.sleep(2)

                img_url = None

                # Method 1: Look for profile pic in header
                header_img = page.query_selector('header img')
                if header_img:
                    src = header_img.get_attribute("src")
                    if src and "data:image" not in src:
                        img_url = src

                # Method 2: Look for profile pic via canvas/image with alt containing name
                if not img_url:
                    all_imgs = page.query_selector_all("img")
                    for img in all_imgs:
                        alt = (img.get_attribute("alt") or "").lower()
                        src = img.get_attribute("src") or ""
                        if ("profile" in alt or username.lower() in alt or "photo" in alt) \
                                and "data:image" not in src and src:
                            img_url = src
                            break

                # Method 3: Extract from page source (JSON data)
                if not img_url:
                    content = page.content()
                    matches = re.findall(r'"profile_pic_url_hd"\s*:\s*"(.*?)"', content)
                    if matches:
                        img_url = matches[0].replace("\\u0026", "&").replace("\\/", "/")
                    else:
                        matches = re.findall(r'"profile_pic_url"\s*:\s*"(.*?)"', content)
                        if matches:
                            img_url = matches[0].replace("\\u0026", "&").replace("\\/", "/")

                if img_url:
                    save_path = OUTPUT_DIR / filename
                    if download_image(img_url, save_path):
                        progress.setdefault("instagram", {})[file_key] = {
                            "username": username,
                            "filename": filename,
                        }
                        save_progress(progress)
                        success_count += 1
                    else:
                        fail_count += 1
                else:
                    print(f"    [!] Could not find profile image")
                    fail_count += 1

                # Rate limiting
                time.sleep(2)

            except Exception as e:
                print(f"    [FAIL] Error: {e}")
                fail_count += 1
                time.sleep(3)

        browser.close()

    print(f"\n  Results: {success_count} downloaded, {fail_count} failed, {skip_count} skipped")


# --- Main --------------------------------------------------------------------

def read_students_from_excel() -> list:
    """Read student data from the Excel file."""
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb.active

    students = []
    for row in range(2, ws.max_row + 1):
        sno = ws.cell(row, 1).value
        name = ws.cell(row, 2).value
        email = ws.cell(row, 3).value
        insta = ws.cell(row, 4).value

        if not name or not email:
            continue

        students.append({
            'sno': sno,
            'name': str(name).strip(),
            'email': str(email).strip(),
            'instagram': str(insta).strip() if insta else None,
        })

    return students


def main():
    print("=" * 60)
    print("   Profile Picture Downloader (Instagram)")
    print("=" * 60)
    print(f"\n  Excel file: {EXCEL_PATH}")
    print(f"  Output dir: {OUTPUT_DIR}")

    # Read students
    students = read_students_from_excel()
    insta_count = sum(1 for s in students if s['instagram'])

    print(f"\n  Found {len(students)} students")
    print(f"  {insta_count} with Instagram URLs")

    # Load progress
    progress = load_progress()
    already_done = len(progress.get("instagram", {}))

    if already_done:
        print(f"\n  Previous progress: {already_done} already downloaded")
        print("  (Delete _progress.json to re-download all)")

    # Download Instagram profile pics
    download_instagram_pics(students, progress)

    # Final summary
    print("\n" + "=" * 60)
    print("  ALL DONE!")
    print("=" * 60)

    # Count actual files
    image_files = [f for f in OUTPUT_DIR.iterdir() if f.suffix in ('.jpg', '.jpeg', '.png', '.webp')]
    print(f"\n  Total images in {OUTPUT_DIR.name}/: {len(image_files)}")

    if image_files:
        print("\n  Downloaded files:")
        for f in sorted(image_files):
            size_kb = f.stat().st_size / 1024
            print(f"    - {f.name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
