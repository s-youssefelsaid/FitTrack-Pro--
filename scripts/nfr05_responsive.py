import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:5055")
OUT = sys.argv[1] if len(sys.argv) > 1 else "nfr05"
PAGES = [("Dashboard", "/dashboard"), ("Goals", "/goals/"), ("Log Workout", "/workouts/new"),
         ("History", "/history/"), ("Log Meal", "/nutrition/"), ("Weight", "/weight/"),
         ("Routines", "/routines/"), ("Reports", "/reports/")]
WIDTHS = [360, 768, 1366]

CHECK = """() => {
  const doc = document.documentElement;
  const noHScroll = doc.scrollWidth <= window.innerWidth + 1;
  const controls = [...document.querySelectorAll('button, input, select, a.btn, textarea')]
    .filter(e => e.offsetParent !== null && !e.closest('.table-wrap'));
  const clipped = controls.filter(e => {
    const r = e.getBoundingClientRect();
    return r.right > window.innerWidth + 1 || r.left < -1;
  }).length;
  const charts = [...document.querySelectorAll('canvas')]
    .filter(c => c.getBoundingClientRect().width < 200).length;
  return { noHScroll, clipped, smallCharts: charts };
}"""


def run(browser_type, name):
    results = []
    browser = browser_type.launch()
    for width in WIDTHS:
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto(BASE + "/login")
        page.fill("#email", "mona@example.com")
        page.fill("#password", "Fittrack123")
        page.click("button[type=submit]")
        page.wait_for_load_state()
        for label, url in PAGES:
            page.goto(BASE + url)
            page.wait_for_timeout(600)
            r = page.evaluate(CHECK)
            ok = r["noHScroll"] and r["clipped"] == 0 and r["smallCharts"] == 0
            shot = f"{OUT}/{name}_{width}_{label.replace(' ', '_')}.png"
            page.screenshot(path=shot, full_page=False)
            results.append({"browser": name, "width": width, "page": label, "pass": ok, **r})
        page.close()
    browser.close()
    return results


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    all_results = []
    with sync_playwright() as p:
        for bt, name in ((p.chromium, "chromium"), (p.firefox, "firefox"), (p.webkit, "webkit")):
            try:
                all_results += run(bt, name)
            except Exception as exc:
                print(f"{name}: not available ({str(exc).splitlines()[0]})")
    json.dump(all_results, open(f"{OUT}/results.json", "w"), indent=1)
    passed = sum(r["pass"] for r in all_results)
    print(f"{passed}/{len(all_results)} checks passed")
    for r in all_results:
        if not r["pass"]:
            print("FAIL", r)
