"""Capture a real provisioned Grafana dashboard and render live kubectl output."""
import html
import os
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path("evidence")
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 810})
    page.goto("http://127.0.0.1:3000/login")
    page.locator('input[name="user"]').fill("admin")
    page.locator('input[type="password"]').fill(os.environ["GRAFANA_ADMIN_PASSWORD"])
    page.locator('button[type="submit"]').first.click()
    page.wait_for_url("http://127.0.0.1:3000/", timeout=25000)
    page.goto("http://127.0.0.1:3000/d/platform-lab/platform-lab?from=now-2m&to=now&kiosk&theme=dark")
    page.get_by_text("Synthetic error ratio", exact=True).first.wait_for()
    page.locator("canvas").first.wait_for()
    page.wait_for_timeout(4000)
    assert "No data" not in page.locator("body").inner_text()
    page.screenshot(path=out / "grafana.png")
    page = browser.new_page(viewport={"width": 1440, "height": 810})
    commands = ["kubectl get deployment,pods", "kubectl get service/platform-lab,pdb/platform-lab"]
    report = ""
    for cmd in commands:
        result = subprocess.check_output(cmd.split(), text=True)
        print(result)
        report += "<b>$ " + cmd + "</b>\n" + html.escape(result) + "\n"
    page.set_content("""<style>body{background:#101a2b;color:#edf4ff;padding:48px;font:22px/1.55 monospace}b{color:#65e6c2}h1{font:600 40px sans-serif}</style><b>PLATFORM ENGINEERING / KIND</b><h1>Rollout and availability policy</h1><pre>""" + report + "</pre>")
    page.screenshot(path=out / "kubernetes.png")
    browser.close()
