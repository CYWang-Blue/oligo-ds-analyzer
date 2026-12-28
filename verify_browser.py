from playwright.sync_api import sync_playwright, expect
import zipfile, csv, io, time, json, os
from pathlib import Path


def check_notes(z, cfg):
    notes = cfg["interpretation"]
    text = z.read("README.txt").decode()
    assert all(v in text for section in notes.values() for v in section.values())
    assert "Synthetic, non-confidential" in text and "No acceptance criteria" in text
    assert "Unknown areas" in text and "confirmed reference partition" in text
    assert "Closure couples" in text
    if cfg["merged"]:
        assert "Individual peak information is lost" in text
        assert "normalized intact" in text and "six_draws" not in notes["cautions"]
    else:
        assert "lognormal" in text and "nor confidence intervals" in text


def keep(info, name):
    if os.environ.get("EVIDENCE_DIR"):
        info.value.save_as(Path(os.environ["EVIDENCE_DIR"]) / name)


def check_whole(page, btn):
    # Reset swaps widget identities. Wait for Streamlit to retire the old DOM.
    merged = page.get_by_text("Contains merged or coeluting peaks", exact=True)
    page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")
    expect(merged).to_have_count(1, timeout=30000)
    merged.click()
    page.get_by_text("Confirm common groups before comparison.", exact=True).wait_for()
    page.get_by_text("I confirm common grouping", exact=True).click()
    page.get_by_text(
        "S/R undefined without a confirmed reference partition.", exact=True
    ).wait_for()
    allocation = page.get_by_text(
        "I confirm fixed early allocations for all mixed groups", exact=True
    )
    expect(allocation).to_have_count(1, timeout=30000)
    allocation.click()
    page.get_by_text(
        "S/R undefined without a confirmed reference partition.", exact=True
    ).wait_for(state="hidden")
    control = page.get_by_role("combobox", name="Variation source")
    control.evaluate("e=>e.scrollIntoView({block:'center'})")
    page.wait_for_timeout(900)
    control.click()
    page.get_by_role("option", name="Whole rows").click()
    page.get_by_text("Reference draw · n=1", exact=True).wait_for()
    for label, text in [
        ("Reference replicates", "P2,P1,P3,P4\n2,1,3,4\n4,3,2,1"),
        ("Sample replicates", "P1,P2,P3,P4\n4,1,3,2\n1,2,4,3\n3,1,1,5"),
    ]:
        box = page.get_by_role("textbox", name=label).first
        box.fill(text)
        box.press("Control+Enter")
        page.get_by_text(
            (
                "Reference draw · n=2"
                if label.startswith("Ref")
                else "Sample draw · n=3"
            ),
            exact=True,
        ).wait_for()
    with page.expect_download() as info:
        btn.click()
    keep(info, "whole.zip")
    with zipfile.ZipFile(info.value.path()) as z:
        cfg = json.loads(z.read("settings.json"))
        check_notes(z, cfg)
        rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
    assert cfg["common_groups_confirmed"] and cfg["merged_allocation_confirmed"]
    assert cfg["early"] == [1, 1, 0, 0] and cfg["partition"] == "Manual"
    assert len(rows) == 7
    for kind, count in [("reference", 2), ("sample", 3)]:
        entry = cfg[kind + "_replicates"]
        assert cfg[kind + "_count"] == count
        output = [row for row in rows if row["Series"] == kind.capitalize() + " draw"]
        assert len(output) == len(entry["input_rows"]) == count
        for raw, closed, row in zip(
            entry["input_rows"], entry["normalized_percent"], output, strict=True
        ):
            by_id = dict(zip(entry["input_ids"], raw))
            expected = [100 * by_id[k] / sum(raw) for k in cfg["ids"]]
            assert expected == closed == [float(row["Area_" + k]) for k in cfg["ids"]]
    print("Whole rows replay OK, 2 reference and 3 sample rows")
    allocation = page.get_by_text(
        "I confirm fixed early allocations for all mixed groups", exact=True
    )
    common = page.get_by_text("I confirm common grouping", exact=True)
    missing = page.get_by_text(
        "S/R undefined without a confirmed reference partition.", exact=True
    )
    blocked = page.get_by_text("Confirm common groups before comparison.", exact=True)
    box = page.get_by_role("textbox", name="Peak inputs").first
    edited = box.input_value().replace("25.0,1,1,", "25.0,0.5,1,")
    box.fill(edited)
    box.press("Control+Enter")
    missing.wait_for()
    for state in ["pending", "reconfirmed"]:
        if state == "reconfirmed":
            expect(allocation).to_have_count(1, timeout=30000)
            allocation.click()
            missing.wait_for(state="hidden")
        page.locator('[data-testid="stStatusWidget"]').wait_for(state="hidden")
        # The partition notice appears before the new download is rendered.
        sr = "undefined" if state == "pending" else "1.33333"
        page.get_by_text(
            f"Export ready · Reference 0.0 · S/R {sr} ·", exact=False
        ).wait_for()
        with page.expect_download() as info:
            btn.click()
        keep(info, state + ".zip")
        with zipfile.ZipFile(info.value.path()) as z:
            cfg = json.loads(z.read("settings.json"))
            rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
        assert cfg["common_groups_confirmed"]
        assert cfg["merged_allocation_confirmed"] == (state == "reconfirmed")
        if state == "pending":
            assert cfg["early"] is None and all(r["S/R"] == "" for r in rows)
        else:
            assert (
                cfg["early"] == [0.5, 1, 0, 0]
                and abs(float(rows[0]["S/R"]) - 50 / 37.5) < 1e-10
            )
    common.click()
    blocked.wait_for()
    btn.wait_for(state="hidden")
    common.click()
    missing.wait_for()
    expect(allocation).to_have_count(1, timeout=30000)
    allocation.click()
    missing.wait_for(state="hidden")
    box.fill(edited.replace("P1,", "Other,"))
    box.press("Control+Enter")
    blocked.wait_for()
    btn.wait_for(state="hidden")
    print("Early edit, undefined and reconfirmed ZIPs, revocation and changed ID OK")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True)
    for w in (1366, 390):
        page = b.new_page(viewport=dict(width=w, height=850))
        page.set_default_timeout(45000)
        t = time.monotonic()
        page.goto("http://127.0.0.1:8501")
        btn = page.get_by_text("Download run", exact=True)
        btn.wait_for()
        print(
            w,
            round(time.monotonic() - t, 2),
            page.evaluate("document.documentElement.scrollWidth"),
        )
        page.get_by_text("3 · Depletion & transfer", exact=True).click()
        page.get_by_text("Draw · n=30", exact=True).wait_for()
        with page.expect_download() as info:
            btn.click()
        keep(info, f"sweep-{w}.zip")
        z = zipfile.ZipFile(info.value.path())
        rows = list(csv.DictReader(io.StringIO(z.read("results.csv").decode())))
        print(z.namelist(), len(rows))
        cfg = json.loads(z.read("settings.json"))
        check_notes(z, cfg)
        assert cfg["amplitudes"] == [0, 0.25, 0.5, 0.75, 1] and cfg["vector"] == [
            -1,
            0,
            0,
            0,
        ]
        observed = []
        for metric in ["Similarity %", "S/R"]:
            for op in [min, max]:
                observed.append(
                    op(rows[2:], key=lambda row: float(row[metric]))["Point"]
                )
        assert (
            cfg["overlay_points"]
            == cfg["extreme_points"]
            == list(dict.fromkeys(observed))
        )
        assert len(rows) == 37
        assert all(
            abs(sum(float(v) for k, v in r.items() if k.startswith("Area_")) - 100)
            < 1e-9
            for r in rows
        )
        assert page.evaluate("document.documentElement.scrollWidth") <= w
        page.get_by_text("Reset synthetic example", exact=True).click()
        page.get_by_text("Reference draw · n=6", exact=True).wait_for()
        if w == 1366:
            check_whole(page, btn)
        page.close()
    b.close()
