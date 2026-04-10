#!/usr/bin/env python3
"""Capture responsive screenshots of the Streamlit dashboard at fixed viewports.

Prerequisites:
  pip install playwright
  playwright install chromium

Run the app locally first (from repo root):
  streamlit run dashboard/app.py --server.port 8501

Then:
  python3 scripts/capture_responsive_screenshots.py

Outputs PNGs under docs/responsive-screenshots/ (git-tracked only if you commit them).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "responsive-screenshots"

VIEWPORTS = (
    ("desktop_1440", 1440, 900),
    ("laptop_1024", 1024, 768),
    ("tablet_768", 768, 1024),
    ("mobile_375", 375, 812),
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture responsive screenshots via Playwright.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8501",
        help="Streamlit base URL (no trailing slash)",
    )
    parser.add_argument(
        "--path",
        default="",
        help="URL path after base, e.g. Översikt or empty for default landing page",
    )
    parser.add_argument(
        "--wait-ms",
        type=int,
        default=4000,
        help="Extra wait after load for Streamlit to render (ms)",
    )
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "Playwright is not installed. Run:\n"
            "  pip install playwright\n"
            "  playwright install chromium",
            file=sys.stderr,
        )
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    url = args.base_url.rstrip("/") + ("/" + args.path.lstrip("/") if args.path else "")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, width, height in VIEWPORTS:
            page = browser.new_page(viewport={"width": width, "height": height})
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            except Exception as exc:
                print(f"Failed to load {url}: {exc}", file=sys.stderr)
                browser.close()
                return 2
            page.wait_for_timeout(args.wait_ms)
            out_path = OUT_DIR / f"overview_{name}.png"
            page.screenshot(path=str(out_path), full_page=True)
            print(f"Wrote {out_path.relative_to(ROOT)}")
            page.close()
        browser.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
