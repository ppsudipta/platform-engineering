"""Record the actual local Grafana dashboard from the disposable Compose exercise."""
import os
import subprocess
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    out = Path("evidence")
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=tmp, record_video_size={"width": 1920, "height": 1080})
        page = ctx.new_page()
        login = page.request.post("http://127.0.0.1:3000/login", data={"user": "admin", "password": os.environ["GRAFANA_ADMIN_PASSWORD"]})
        assert login.ok, login.status
        end = int(time.time() * 1000)
        page.goto(f"http://127.0.0.1:3000/d/platform-lab/platform-lab?from={end-120000}&to={end}&kiosk&theme=dark")
        page.get_by_text("Synthetic error ratio", exact=True).first.wait_for(timeout=30000)
        page.locator("canvas").first.wait_for(timeout=30000)
        page.wait_for_timeout(4000)
        assert "No data" not in page.locator("body").inner_text()
        # This editorial caption sits above the real Grafana UI, not over its charts.
        page.evaluate("""() => {
            const label = document.createElement('div');
            label.id = 'recording-caption';
            Object.assign(label.style,{position:'fixed',top:'10px',left:'50%',transform:'translateX(-50%)',zIndex:'99999',maxWidth:'75%',padding:'10px 20px',border:'1px solid #8899aa',borderRadius:'5px',font:'bold 20px system-ui',color:'#f5f7fa',background:'#0d1724',pointerEvents:'none'});
            document.body.append(label);
        }""")
        def caption(text):
            page.locator("#recording-caption").evaluate("(node, text) => node.textContent = text", text)
        caption("Local Grafana · actual synthetic HTTP traffic and health")
        page.wait_for_timeout(4000)
        # Hover real timeseries panels and inspect their native tooltips.
        panels = [("Request rate", "Request rate · observe workload activity"),
                  ("Synthetic error ratio", "Error ratio · inspect injected failures and recovery"),
                  ("Work handler p95", "Handler latency · observe the local request duration"),
                  ("Scrape health", "Prometheus scrape health · inspect collector availability")]
        canvases = page.locator("canvas")
        for idx,(title,label) in enumerate(panels):
            caption(label)
            panel = page.get_by_text(title, exact=True).first
            panel.scroll_into_view_if_needed()
            # Select a visible Grafana canvas by proximity to the panel heading.
            bounds = panel.bounding_box()
            choices = [canvases.nth(c).bounding_box() for c in range(canvases.count())]
            choices = [b for b in choices if b and b["width"] > 200 and b["height"] > 80]
            assert bounds and choices, title
            box = min(choices, key=lambda b: abs(b["x"]-bounds["x"])+abs(b["y"]-bounds["y"]))
            for frac in (0.2,0.4,0.6,0.8):
                page.mouse.move(box["x"]+box["width"]*frac, box["y"]+box["height"]*0.46, steps=10)
                page.wait_for_timeout(1300)
        page.mouse.move(15, 15)
        caption("Observed locally · controlled faults, independent kind rollout")
        page.wait_for_timeout(4500)
        page.screenshot(path=out/"grafana-walkthrough-preview.png")
        video = page.video
        ctx.close()
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",video.path(),"-vf","fps=30","-c:v","libx264","-crf","22","-preset","medium","-pix_fmt","yuv420p","-movflags","+faststart",str(out/"grafana-walkthrough.mp4")],check=True)
        browser.close()

if __name__ == "__main__":
    main()
