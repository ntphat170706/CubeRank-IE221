"""Kiểm thử hai cửa sổ Chrome độc lập. Chạy python -m tests.browser_check."""

import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

from app.db import ROOT
from app.main import create_app


def check(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        viewer = browser.new_page(viewport={"width": 1370, "height": 900})
        manager = browser.new_page()
        errors = []
        for page in (viewer, manager):
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            expect(page.locator("#headline")).to_contain_text("6,81")
        viewer.screenshot(path=ROOT / "runtime" / "desktop.png")
        manager.click("#auth")
        manager.fill("#user", "admin")
        manager.fill("#pass", "demo-only-test")
        manager.click("#credentials .primary")
        manager.click("#enter")
        manager.fill("#seconds", "6,81")
        manager.click("#solve .primary")
        expect(viewer.locator("#headline")).to_contain_text("hạng 2")
        viewer.get_by_role("button", name="Thí sinh K", exact=True).click()
        expect(viewer.locator("#calculation")).to_contain_text("6,01 giây")
        expect(viewer.locator("#attemptDetails .counted")).to_have_count(3)
        expect(viewer.locator("#rankReason")).to_contain_text("5,71")
        viewer.screenshot(path=ROOT / "runtime" / "explanation.png")
        viewer.click("#explanation .close")
        manager.click("#enter")
        k = (
            manager.locator("#candidate option")
            .filter(has_text="Thí sinh K")
            .get_attribute("value")
        )
        manager.select_option("#candidate", k)
        manager.select_option("#attempt", "5")
        manager.fill("#seconds", "6,85")
        manager.fill("#reason", "Đối chiếu phiếu gốc")
        manager.click("#solve .primary")
        expect(viewer.locator("#headline")).to_contain_text("hạng 3")
        # Ngắt kênh SSE, thay đổi điểm rồi kết nối lại để lấy phiên bản mới nhất.
        viewer.evaluate("stream.close()")
        manager.click("#enter")
        manager.select_option("#candidate", k)
        manager.select_option("#attempt", "5")
        manager.fill("#seconds", "6,81")
        manager.fill("#reason", "Kiểm thử kết nối lại")
        manager.click("#solve .primary")
        expect(manager.locator("#headline")).to_contain_text("hạng 2")
        expect(viewer.locator("#headline")).to_contain_text("hạng 3")
        viewer.click("#now")
        expect(viewer.locator("#headline")).to_contain_text("hạng 2")
        viewer.click("#play")
        expect(viewer.locator("#state")).to_contain_text("XEM LẠI")
        viewer.click("#now")
        expect(viewer.locator("#headline")).to_contain_text("hạng 2")
        viewer.set_viewport_size({"width": 390, "height": 852})
        viewer.screenshot(path=ROOT / "runtime" / "mobile.png")
        assert viewer.evaluate("document.documentElement.scrollWidth<=innerWidth")
        viewer.select_option("#pick", label="VN 2025 · 3×3 · Chung kết")
        expect(viewer.locator("#state")).to_contain_text("ĐÃ CHỐT")
        viewer.locator("#seek").press("ArrowLeft")
        expect(viewer.locator("#version")).to_contain_text("v79 / v80")
        expect(viewer.locator("#headline")).to_contain_text("vượt Thí sinh VN")
        # Sau hai lượt DNS, K bị DNF. DNF là trạng thái, không có đơn vị giây.
        for number in ("1", "2"):
            manager.click("#enter")
            manager.select_option("#candidate", k)
            manager.select_option("#attempt", number)
            manager.select_option("#kind", "DNS")
            manager.fill("#reason", "Kiểm tra cách hiển thị DNS")
            manager.click("#solve .primary")
            expect(manager.locator("#version")).to_contain_text(f"v{82 + int(number)} /")
        expect(manager.locator("#headline")).to_contain_text("DNF")
        expect(manager.locator("#headline")).not_to_contain_text("DNF giây")
        assert not errors, errors
        browser.close()
        print("Browser OK: login, SSE, correction, replay, desktop + mobile")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        (ROOT / "runtime").mkdir(exist_ok=True)
        sock.bind(("127.0.0.1", 0))
        app = create_app(Path(tmp) / "browser.db", admin_password="demo-only-test")
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.1)
            check("http://127.0.0.1:" + str(sock.getsockname()[1]))
        finally:
            server.should_exit = True
            thread.join(timeout=8)
