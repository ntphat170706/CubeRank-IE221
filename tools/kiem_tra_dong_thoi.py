"""Đọc bảng hạng và kiểm tra các kết nối SSE trên máy chủ tạm ở 127.0.0.1."""

import asyncio
import socket
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx
import uvicorn

from Nhom22_Demo import tao_ban_cham


def doc_bang_hang(url):
    with httpx.Client(trust_env=False, headers={"Connection": "close"}, timeout=12) as client:
        expected = client.get(url + "/rankings").raise_for_status().json()
        assert expected["version"] == 79 and len(expected["rows"]) == 16

        def doc(_):
            response = client.get(url + "/rankings")
            if response.status_code == 200:
                assert response.json() == expected
            return response.status_code

        for workers, n in [(1, 40), (2, 40), (10, 200)]:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                status = Counter(pool.map(doc, range(n)))
            print(f"{workers} luồng, {n} yêu cầu: {dict(status)}")
            assert status[200] == n


async def xem_truc_tiep(base, url, so_nguoi=20):
    cho_ghi = [asyncio.Event() for _ in range(so_nguoi)]
    async with httpx.AsyncClient(trust_env=False, timeout=12) as client:
        auth = await client.post(
            base + "/auth/login", json={"username": "admin", "password": "Rubik22-BTC"}
        )
        headers = {"Authorization": "Bearer " + auth.raise_for_status().json()["access_token"]}
        board = (await client.get(url + "/rankings")).raise_for_status().json()
        k = next(row["id"] for row in board["rows"] if row["name"] == "Thí sinh K")

        async def xem(san_sang):
            async with client.stream("GET", url + "/stream") as stream:
                stream.raise_for_status()
                async for line in stream.aiter_lines():
                    if line == "data: 79,live":
                        san_sang.set()
                    if line == "data: 80,live":
                        result = (await client.get(url + "/rankings")).raise_for_status().json()
                        assert result["version"] == 80
                        return next(row["rank"] for row in result["rows"] if row["id"] == k)
                raise RuntimeError("Kênh SSE đóng trước khi có phiên bản 80")

        async with asyncio.TaskGroup() as group:
            khan_gia = [group.create_task(xem(event)) for event in cho_ghi]
            async with asyncio.timeout(20):
                await asyncio.gather(*(event.wait() for event in cho_ghi))
            response = await client.post(
                f"{url}/cards/{k}/attempts", json={"version": 79, "raw_cs": 681}, headers=headers
            )
            assert response.status_code == 201
        assert all(task.result() == 2 for task in khan_gia)
        print(f"{so_nguoi} kết nối SSE đều nhận bản 80 và đọc được K hạng 2.")


def kiem_tra():
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}/api"
        server = uvicorn.Server(uvicorn.Config(tao_ban_cham(tmp), log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(0.1)
            if not server.started:
                raise RuntimeError("Máy chủ chưa khởi động")
            catalog = httpx.get(base + "/catalog", trust_env=False).raise_for_status().json()
            rid = next(r["id"] for r in catalog["rounds"] if r["source"] == "demo")
            url = f"{base}/rounds/{rid}"
            doc_bang_hang(url)
            asyncio.run(xem_truc_tiep(base, url))
        finally:
            server.should_exit = True
            thread.join(timeout=8)


if __name__ == "__main__":
    kiem_tra()
