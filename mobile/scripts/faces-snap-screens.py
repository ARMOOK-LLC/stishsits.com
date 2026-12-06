#!/usr/bin/env python3
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/workspace/stishsits-app/screens")
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8787"

def shot(page, name):
    page.wait_for_timeout(250)
    dest = OUT / f"{name}.png"
    page.screenshot(path=str(dest), full_page=False)
    print("wrote", dest, dest.stat().st_size)

init = """
(() => {
  const k = 'stishsits.v1';
  let s = {};
  try { s = JSON.parse(localStorage.getItem(k) || '{}'); } catch {}
  s.ageOk = true; s.rulesOk = true;
  s.nick = s.nick || 'StillSitting';
  if (s.points == null) s.points = 50;
  if (s.tickets == null) s.tickets = 3;
  if (!s.userId) s.userId = 'screen' + Math.random().toString(16).slice(2);
  localStorage.setItem(k, JSON.stringify(s));
})();
"""

with sync_playwright() as p:
    browser = p.chromium.launch(
        channel="chrome",
        headless=True,
        args=["--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"],
    )
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme="dark")
    ctx.add_init_script(init)
    page = ctx.new_page()
    page.on("pageerror", lambda e: print("PAGEERROR", e))
    page.on("console", lambda m: print("CONSOLE", m.type, m.text) if m.type in ("error", "warning") else None)

    # Sit + forced pop-in (long hold so we can shoot several frames)
    page.goto(f"{BASE}/?screen=sit&demo=1", wait_until="networkidle")
    page.wait_for_selector("#view-sit.on", timeout=8000)
    page.wait_for_timeout(600)
    page.evaluate("""() => {
      if (!window.StishFunnyFaces) throw new Error('StishFunnyFaces missing');
      if (!window.StishSnapshot) throw new Error('StishSnapshot missing');
      window.StishFunnyFaces.forcePop('wacky', 'Copy this face', 20000);
    }""")
    page.wait_for_timeout(700)
    shot(page, "faces-sit-pop")
    shot(page, "snap-sit")

    page.evaluate("() => window.StishFunnyFaces.forcePop('clown', 'Don\\'t laugh', 20000)")
    page.wait_for_timeout(700)
    shot(page, "faces-sit-clown")

    # Flash frozen mid-animation, then the action sheet
    page.evaluate("""() => {
      const stage = document.getElementById('stage');
      let el = stage.querySelector(':scope > .snap-flash');
      if (!el) { el = document.createElement('div'); el.className = 'snap-flash'; stage.append(el); }
      el.style.animation = 'none';
      el.style.opacity = '0.72';
    }""")
    shot(page, "snap-flash")
    page.evaluate("""() => {
      const el = document.querySelector('#stage > .snap-flash');
      if (el) { el.style.animation = ''; el.style.opacity = ''; }
    }""")
    page.click("#snapSitBtn")
    page.wait_for_selector(".snap-sheet", timeout=5000)
    page.wait_for_timeout(400)
    shot(page, "snap-sheet")

    # Set as profile picture, then wait for the sample Sit to reach the result screen
    page.click("[data-a='profile']")
    page.wait_for_timeout(400)

    try:
        page.wait_for_selector("#view-result.on", timeout=12000)
    except Exception:
        page.evaluate("() => { document.getElementById('stopBtn')?.click(); }")
        page.wait_for_selector("#view-result.on", timeout=8000)
    page.wait_for_timeout(800)
    shot(page, "snap-result")

    # Snapshot on the result screen too
    page.click("#snapResultBtn")
    page.wait_for_selector(".snap-sheet", timeout=5000)
    page.wait_for_timeout(400)
    shot(page, "snap-result-sheet")
    page.evaluate("""async () => {
      document.querySelectorAll('.snap-sheet').forEach((el) => el.remove());
      const last = window.StishSnapshot.last();
      if (last && last.blob) {
        await window.StishSnapshot.postPhotoToWall(last.blob, 'A snapshot from my Sit');
      }
    }""")
    page.wait_for_timeout(400)

    # Me view with profile picture
    page.click("nav button[data-go='me']")
    page.wait_for_selector("#view-me.on")
    page.wait_for_timeout(700)
    shot(page, "snap-me-avatar")

    # Wall photo (navigate explicitly in case the post already moved us)
    page.click("nav button[data-go='wall']")
    page.wait_for_selector("#view-wall.on")
    page.wait_for_timeout(900)
    shot(page, "snap-wall-photo")

    browser.close()
print("done")
