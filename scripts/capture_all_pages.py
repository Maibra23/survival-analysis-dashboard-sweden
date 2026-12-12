"""Screenshot every dashboard page (light/dark, desktop/mobile/tablet) with Playwright.

Run the app first (streamlit run dashboard/app.py), then:

  python scripts/capture_all_pages.py http://localhost:8501 docs/screenshots/after \
      --modes light,dark --sizes desktop,mobile --mr-steps

``--chrome`` points to a Chrome/Chromium binary if Playwright's bundled browser
is not installed. Used for the QA pass in docs/UX_UI_MODERNIZATION_PLAN.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGES = [
    ("01_oversikt", ""),
    ("02_min_relation", "pg_min_relation"),
    ("03_overlevnadskurvor", "pg_survival_curves"),
    ("04_riskfunktioner", "pg_hazard_rates"),
    ("05_konkurrerande_risker", "pg_competing_risks"),
    ("06_undergruppsjamforelse", "pg_subgroup_comparison"),
    ("07_modellvalidering", "pg_model_validation"),
    ("08_scb_aggregatdata", "pg_scb_overlay"),
    ("09_avancerad_analys", "pg_advanced_explorer"),
]
SIZES = {"desktop": (1440, 900), "mobile": (390, 844), "tablet": (820, 1180)}


def wait_ready(page, extra_ms: int) -> None:
    page.wait_for_selector('[data-testid="stMain"]', timeout=120_000)
    # Wait until Streamlit is no longer running the script.
    for _ in range(240):
        running = page.locator('[data-testid="stStatusWidget"]').count()
        if running == 0:
            break
        page.wait_for_timeout(500)
    page.wait_for_timeout(extra_ms)


def full_height(page) -> int:
    return int(
        page.evaluate(
            """() => {
              const m = document.querySelector('[data-testid="stMain"]');
              const inner = m ? m.scrollHeight : 0;
              return Math.max(inner, document.body.scrollHeight);
            }"""
        )
    )


def set_dark(page) -> None:
    toggle = page.locator('[data-testid="stSidebar"] [data-testid="stCheckbox"], [data-testid="stSidebar"] .stToggle').first
    toggle.click()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("out")
    ap.add_argument("--modes", default="light")
    ap.add_argument("--sizes", default="desktop")
    ap.add_argument("--pages", default="")
    ap.add_argument("--wait", type=int, default=2500)
    ap.add_argument("--mr-steps", action="store_true", help="also capture Min Relation steps 2 and 3")
    ap.add_argument("--chrome", default="", help="optional path to a Chrome/Chromium executable")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    wanted = set(filter(None, a.pages.split(",")))
    with sync_playwright() as p:
        launch = {"headless": True}
        if a.chrome:
            launch["executable_path"] = a.chrome
        browser = p.chromium.launch(**launch)
        for size in a.sizes.split(","):
            w, h = SIZES[size]
            for mode in a.modes.split(","):
                ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                page = ctx.new_page()
                page.goto(a.base, wait_until="domcontentloaded")
                wait_ready(page, a.wait)
                if mode == "dark":
                    set_dark(page)
                    wait_ready(page, a.wait)
                for name, path in PAGES:
                    if wanted and name not in wanted:
                        continue
                    # Navigate through sidebar/page links to keep session (theme) state.
                    if path:
                        link = page.locator(f'a[href$="/{path}"]:visible').first
                        if link.count() == 0:
                            page.goto(a.base.rstrip("/") + "/" + path, wait_until="domcontentloaded")
                            wait_ready(page, a.wait)
                            if mode == "dark":
                                set_dark(page)
                                wait_ready(page, a.wait)
                        else:
                            link.click()
                    else:
                        ov = page.locator('[data-testid="stSidebar"] a[href]:visible').filter(has_text="Översikt")
                        if ov.count():
                            ov.first.click()
                    wait_ready(page, a.wait)
                    hh = full_height(page)
                    page.set_viewport_size({"width": w, "height": min(max(h, hh + 40), 16000)})
                    page.wait_for_timeout(1200)
                    fn = out / f"{name}_{size}_{mode}.png"
                    page.screenshot(path=str(fn), full_page=False)
                    print("wrote", fn, file=sys.stderr)
                    page.set_viewport_size({"width": w, "height": h})
                    if a.mr_steps and name == "02_min_relation":
                        shoot_mr_steps(page, out, size, mode, w, h, a.wait)
                ctx.close()
        browser.close()
    return 0


def shoot_mr_steps(page, out, size, mode, w, h, wait):
    btns = page.locator('[data-testid="stMain"] button')
    # Click the first domain selection button
    for i in range(btns.count()):
        t = btns.nth(i).inner_text()
        if "Romantisk" in t or "Välj" in t:
            btns.nth(i).click()
            break
    wait_ready(page, wait)
    hh = full_height(page)
    page.set_viewport_size({"width": w, "height": min(max(h, hh + 40), 16000)})
    page.wait_for_timeout(800)
    page.screenshot(path=str(out / f"02b_min_relation_step2_{size}_{mode}.png"))
    page.set_viewport_size({"width": w, "height": h})
    btns = page.locator('[data-testid="stMain"] button')
    for i in range(btns.count()):
        t = btns.nth(i).inner_text()
        if "Beräkna" in t:
            btns.nth(i).click()
            break
    wait_ready(page, wait + 2000)
    hh = full_height(page)
    page.set_viewport_size({"width": w, "height": min(max(h, hh + 40), 16000)})
    page.wait_for_timeout(1200)
    page.screenshot(path=str(out / f"02c_min_relation_result_{size}_{mode}.png"))
    page.set_viewport_size({"width": w, "height": h})


if __name__ == "__main__":
    raise SystemExit(main())
