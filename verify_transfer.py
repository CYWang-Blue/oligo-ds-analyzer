"""Exercise exact, residual and excessive transfers on a local synthetic run."""

import csv
import io
import json
import os
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright


def edit(page, label, text):
    box = page.get_by_role("textbox", name=label).first
    box.fill(text)
    box.press("Control+Enter")
    page.wait_for_timeout(1200)
    page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")


def export(page, name):
    with page.expect_download() as event:
        page.get_by_text("Download run", exact=True).click()
    if os.environ.get("EVIDENCE_DIR"):
        event.value.save_as(Path(os.environ["EVIDENCE_DIR"]) / (name + ".zip"))
    with zipfile.ZipFile(event.value.path()) as z:
        cfg = json.loads(z.read("settings.json"))
        rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
        assert (
            cfg["interpretation"]["assumptions"]["transfer"]
            in z.read("README.txt").decode()
        )
    return cfg, next(r for r in reversed(rows) if r["Series"] == "Theory")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
    page = browser.new_page(viewport={"width": 1366, "height": 850})
    page.set_default_timeout(45000)
    page.goto("http://127.0.0.1:8501")
    page.get_by_text("Download run", exact=True).wait_for()
    page.get_by_text("3 · Depletion & transfer", exact=True).click()
    page.get_by_text("Draw · n=30", exact=True).wait_for()
    control = page.get_by_role("combobox", name="Change", exact=True)
    control.evaluate("e=>e.scrollIntoView({block:'center'})")
    page.wait_for_timeout(900)
    control.click()
    page.get_by_role("option", name="Transfer / compensate").click()
    page.get_by_text("Signed percentage points", exact=False).wait_for()

    def vector(value):
        edit(page, "Change vector", f"P1,-{value}\nP2,{value}\nP3,0\nP4,0")

    vector("0.23")
    edit(
        page,
        "Peak inputs",
        "P1,0.23,0.23,1,1,0.22,1\nP2,64.18,64.18,0,2,0.22,1\nP3,35.59,35.59,0,3,0.22,1\nP4,0,0,0,4,0.22,1",
    )
    cfg, row = export(page, "full")
    assert cfg["exact_reference_percent"][0] == "23/100"
    assert (
        float(row["Area_P1"]) == 0
        and row["S/R"] == ""
        and abs(float(row["Similarity %"]) - 99.77) < 1e-12
    )
    print("Full transfer OK", row["Area_P1"], "undefined S/R", row["Similarity %"])
    vector("0.22999999999999999999")
    cfg, row = export(page, "trace")
    assert float(row["Area_P1"]) == 1e-20 and float(row["S/R"]) > 0
    print("Trace OK", row["Area_P1"], row["S/R"])
    vector("0.23000000000000000001")
    page.get_by_text("Transfer exceeds available area.", exact=True).wait_for()
    page.get_by_text("Download run", exact=True).wait_for(state="hidden")
    print("Overdraw blocked and export unavailable")
    browser.close()
