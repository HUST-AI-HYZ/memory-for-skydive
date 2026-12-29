"""Calls to the model, always through the proxy. The runner's own calls are labelled in headers."""
from __future__ import annotations

import asyncio, base64, json, time
from typing import Any

import httpx


STEP = 10.0                                                # seconds between two looks at a pause


class NotTheirFault(RuntimeError):
    """The run cannot go on, and no system is to blame. Such an error is never counted as a loss."""


class SpendLimit(NotTheirFault):
    pass


class ProxyGone(NotTheirFault):
    pass


class AccountFull(NotTheirFault):
    """The account was used up or a spending limit reached, and somebody did not wait for the end of the pause."""


class Client:
    def __init__(self, proxy: str, secret: str, condition: str, rep: int, retries: int = 4):
        self.token = f"bench-{secret}-{condition}-r{rep}"; self.proxy = proxy.rstrip("/"); self.retries = retries; self.not_waited = 0; self.named = lambda other: Client(proxy, secret, other, rep, retries)      # the same run, booked under another condition
        self.http = httpx.AsyncClient(timeout=660, trust_env=False, headers={"Authorization": f"Bearer {self.token}"})

    async def close(self) -> None:
        await self.http.aclose()

    async def phase(self, phase: str, item: str = "") -> None:
        r = await self.http.post(self.proxy + "/_bench/phase", json={"phase": phase, "item": item}); r.raise_for_status()

    async def look(self) -> dict:
        for _ in range(3):
            try:
                return (await self.http.get(self.proxy + "/_bench/status")).json()
            except httpx.TransportError as e:
                error = e; await asyncio.sleep(0.5)
        raise ProxyGone(f"the proxy does not answer ({type(error).__name__})")

    async def status(self) -> dict:
        now = await self.look()
        if now["paused_until"] > time.time():              # the proxy needs a moment to see that a caller has gone
            await asyncio.sleep(2.5); now = await self.look()
        return now

    async def wait(self) -> None:
        """Before every new piece of work: comes back when the run does not pause."""
        while (left := (await self.status())["paused_until"] - time.time()) > 0:
            await asyncio.sleep(min(STEP, left))

    async def new_store(self) -> None:
        """What was given up before concerns an earlier store of this repetition."""
        self.not_waited = (await self.status())["not_waited"]

    async def check(self) -> None:
        """After every piece of work: has the proxy refused a call because of the spend limit, or was one given up in a pause?"""
        now = await self.status()
        if now["stopped"]:
            raise SpendLimit("the spend limit of this run is reached")
        before, self.not_waited = self.not_waited, now["not_waited"]
        if self.not_waited > before:
            raise AccountFull("a call was given up in a pause of the run")

    async def chat(self, phase: str, item: str, model: str, messages: list[dict], max_tokens: int, **more: Any) -> tuple[str, str]:
        """(answer, error). The same request is sent again after a passing failure; every try is in the ledger."""
        body = {"model": model, "messages": messages, "max_completion_tokens": max_tokens, **more}; error = ""; attempt = 0
        while attempt <= self.retries:
            await self.wait(); before = (await self.status())["not_waited"]
            try:
                r = await self.http.post(self.proxy + "/v1/chat/completions", json=body, headers={"X-Bench-Phase": phase, "X-Bench-Item": item})
                if r.status_code == 200:
                    choice = r.json()["choices"][0]; calls = choice["message"].get("tool_calls") if more.get("tools") else None; text = json.dumps([c["function"] for c in calls]) if calls else choice["message"].get("content") or ""
                    return text, "" if text else f"empty answer ({choice.get('finish_reason')})"
                if r.status_code == 402:
                    raise SpendLimit(r.json()["error"]["message"])
                error = f"HTTP {r.status_code}"
                if r.status_code < 500 and r.status_code not in (408, 409, 425, 429):
                    break
            except httpx.HTTPError as e:
                error = type(e).__name__
            if (await self.status())["not_waited"] > before:      # that was not a try
                continue
            await asyncio.sleep(min(60, 2 * 2**attempt)); attempt += 1
        return "", error


def picture(jpeg: bytes) -> dict:
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()}}
