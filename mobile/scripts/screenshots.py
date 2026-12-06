#!/usr/bin/env python3
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/workspace/stishsits-app/screens")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8787"

def shot(page, name):
    page.wait_for_timeout(350)
    dest = OUT / f"{name}.png"
    page.screenshot(path=str(dest), full_page=False)
    print("wrote", dest, dest.stat().st_size)

with sync_playwright() as p:
    browser = p.chromium.launch(
        channel="chrome",
        headless=True,
        args=["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"],
    )
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme="dark")
    page = ctx.new_page()
    page.on("pageerror", lambda e: print("PAGEERROR", e))
    page.on("console", lambda m: print("CONSOLE", m.type, m.text) if m.type in ("error", "warning") else None)

    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(700)
    shot(page, "01-home")

    # Wall first (seeded clips, no gate)
    page.click("nav button[data-go='wall']")
    page.wait_for_selector("#view-wall.on")
    page.wait_for_timeout(1000)
    shot(page, "07-wall")

    page.click("nav button[data-go='me']")
    page.wait_for_selector("#view-me.on")
    page.fill("#nick", "StillSitting")
    page.evaluate("document.getElementById('nick').blur()")
    page.wait_for_timeout(400)
    shot(page, "08-me")

    # Sample sit: tap demo, accept rules, watch the sit
    page.click("nav button[data-go='home']")
    page.wait_for_selector("#view-home.on")
    page.click("#demoCta")
    page.wait_for_selector("#view-rules.on")
    shot(page, "02-rules")
    page.evaluate("document.getElementById('rulesOk').scrollIntoView({block:'center'})")
    page.check("#ageOk")
    page.check("#rulesOk")
    page.wait_for_timeout(200)
    shot(page, "03-rules-agreed")
    page.click("#rulesGo")
    page.wait_for_selector("#view-sit.on", timeout=8000)
    page.wait_for_timeout(1200)
    shot(page, "04-sit-start")
    page.wait_for_timeout(3200)
    shot(page, "05-sit-prompt")
    page.wait_for_selector("#view-result.on", timeout=15000)
    page.wait_for_timeout(900)
    shot(page, "06-result")
    page.check("#wallConsent")
    page.fill("#caption", "The nose itch always wins.")
    page.click("#postWall")
    page.wait_for_selector("#view-wall.on", timeout=8000)
    page.wait_for_timeout(900)
    shot(page, "07-wall-after-post")

    browser.close()
print("done")
