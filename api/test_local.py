"""
Local API test — run with: python test_local.py
Tests all major endpoints against localhost:8000
"""
import httpx
import asyncio
import random

BASE = "http://localhost:8000"
EMAIL = f"test{random.randint(1000,9999)}@jarvis.com"
PASSWORD = "test1234"
NAME = "JARVIS Tester"


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as c:

        # ── Health ────────────────────────────────────────────────────────────
        r = await c.get("/check")
        assert r.status_code == 200
        print(f"✓ GET /check          → {r.json()}")

        r = await c.get("/health")
        assert r.status_code == 200
        print(f"✓ GET /health         → {r.json()}")

        r = await c.get("/api/v1/models")
        assert r.status_code == 200
        print(f"✓ GET /models         → {len(r.json()['models'])} models")

        # ── Auth: Register ────────────────────────────────────────────────────
        r = await c.post("/api/v1/auth/register", json={
            "email": EMAIL, "password": PASSWORD, "name": NAME
        })
        assert r.status_code == 201, f"Register failed: {r.text}"
        data = r.json()
        token = data["access_token"]
        print(f"✓ POST /auth/register → user: {data['user']['email']}")

        headers = {"Authorization": f"Bearer {token}"}

        # ── Auth: Login ───────────────────────────────────────────────────────
        r = await c.post("/api/v1/auth/token",
            data={"username": EMAIL, "password": PASSWORD},
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        assert r.status_code == 200, f"Login failed: {r.text}"
        print(f"✓ POST /auth/token    → login OK")

        # ── Auth: /me ─────────────────────────────────────────────────────────
        r = await c.get("/api/v1/auth/me", headers=headers)
        assert r.status_code == 200
        print(f"✓ GET  /auth/me       → {r.json()['name']} / {r.json()['email']}")

        # ── Chat ──────────────────────────────────────────────────────────────
        print(f"\n  Sending chat message to Groq (may take a few seconds)...")
        r = await c.post("/api/v1/chat/chat", headers=headers, json={
            "messages": [{"role": "user", "content": "Say hello in exactly 5 words."}],
            "model": "llama-3.1-8b-instant",
            "max_tokens": 512
        })
        assert r.status_code == 200, f"Chat failed: {r.text}"
        chat_data = r.json()
        conv_id = chat_data["conversation_id"]
        reply = chat_data["message"]["content"]
        tokens = chat_data["usage"].get("total_tokens", 0)
        latency = round(chat_data["latency_ms"])
        print(f"✓ POST /chat/chat     → \"{reply[:60]}\"")
        print(f"  tokens={tokens}  latency={latency}ms  conv_id={conv_id[:8]}...")

        # ── Conversations ─────────────────────────────────────────────────────
        r = await c.get("/api/v1/chat/conversations", headers=headers)
        assert r.status_code == 200
        convs = r.json()["conversations"]
        print(f"✓ GET  /conversations → {len(convs)} saved")

        # ── Get specific conversation ─────────────────────────────────────────
        r = await c.get(f"/api/v1/chat/conversations/{conv_id}", headers=headers)
        assert r.status_code == 200
        msgs = r.json()["messages"]
        print(f"✓ GET  /conversations/{conv_id[:8]}... → {len(msgs)} messages")

        # ── Analytics ─────────────────────────────────────────────────────────
        r = await c.get("/api/v1/analytics/stats", headers=headers)
        assert r.status_code == 200
        stats = r.json()
        print(f"✓ GET  /analytics/stats → msgs={stats['total_messages']} tokens={stats['total_tokens']}")

        r = await c.get("/api/v1/analytics/dashboard", headers=headers)
        assert r.status_code == 200
        dash = r.json()
        print(f"✓ GET  /analytics/dashboard → today_msgs={dash['stats']['today_messages']}")

        # ── Logout ────────────────────────────────────────────────────────────
        r = await c.post("/api/v1/auth/logout", headers=headers)
        assert r.status_code == 200
        print(f"✓ POST /auth/logout   → {r.json()}")

        print(f"\n{'='*50}")
        print(f"  ALL TESTS PASSED ✓")
        print(f"  API is working correctly on localhost:8000")
        print(f"  Docs: http://localhost:8000/docs")
        print(f"{'='*50}")


if __name__ == "__main__":
    asyncio.run(main())
