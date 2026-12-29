#!/usr/bin/env python3
"""A model that costs nothing: answers like the responses endpoint of the gateway, with opensky's actions from a script, so that the
agent, the proxy, the desktop and the recorder can be rehearsed for hours. It does not look at the pictures.

usage: standin.py [--listen 127.0.0.1:18742] [--script desk|edda] [--seconds 4] [--minutes 0] [--faults] [--log file]
  --seconds   how long an answer takes, plus or minus a third
  --minutes   after so many minutes it says that it is done (0: never)
  --faults    now and then what a real gateway or a model does: 429, 500, an answer that never begins or stops in the middle without an end,
              no gateway at all for four minutes, an account whose limit is reached (for --gone seconds), a connection that breaks in the
              middle, arguments that are no JSON, a question, starting a program that is not there, "done" too early, nothing"""
import argparse, asyncio, json, os, random, sys, time
from pathlib import Path

from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parent)); import standin_scripts  # noqa: E402

FAULTS = ("429", "500", "429 for long", "never ends", "stops in the middle", "gone", "used up", "breaks", "no json", "ask", "open_app", "early done", "empty")
FAULTS = tuple(f for f in FAULTS if f in os.environ.get("LOOP_FAULTS", f).split(","))      # LOOP_FAULTS="gone,429": only these; LOOP_FAULT_FROM=120: none in the first two minutes
PROGRAM = """const r = await tools.desktop(%s); for (const line of String(r).split("\\n")) line.startsWith("data:image/") ? image(line) : text(line);"""      # how opensky tells the model to call its tool from a small program


def action(step: dict) -> dict:
    """One step of the script as an action of opensky. Both count in thousandths of the screen."""
    k = step["type"]; at = {"effect": "none", **{a: step[a] for a in ("x", "y") if a in step}}
    if k in ("click", "double_click", "right_click", "move"):
        return {"action": k, **at}
    if k == "key" and not any(p[:1] == "f" and p[1:].isdigit() for p in step["keys"].split("+")):
        return {"action": "press", "text": step["keys"], "effect": "none"}
    return {"type": {"action": "type", "text": step.get("text") or " ", "effect": "none"}, "scroll": {"action": "scroll", **at, "dy": step.get("amount", 0) * 120}, "open": {"action": "open", "text": step.get("text"), "effect": "none"}}.get(k, {"action": "wait", "effect": "none"})


class Model:
    def __init__(self, a):
        self.a = a; self.rng = random.Random(7); self.steps = standin_scripts.play(a.script, self.rng); self.n = 0; self.t0 = None; self.fault = ""; self.left = 0; self.kinds = iter(()); self.next_fault = float(os.environ.get("LOOP_FAULT_FROM", 0)); self.gone = self.empty = 0.0; self.log = open(a.log, "a") if a.log else None

    def note(self, **row):
        if self.log:
            self.log.write(json.dumps({"real": round(time.time(), 3), **row}) + "\n"); self.log.flush()

    def choose_fault(self) -> str:
        """The next fault, about one in four minutes; each kind once before any comes again."""
        now = time.time() - self.t0
        if self.left:
            self.left -= 1; return self.fault
        if not self.a.faults or now < self.next_fault:
            return ""
        kind = next(self.kinds, None)
        if kind is None:
            self.kinds = iter(self.rng.sample(FAULTS, len(FAULTS))); kind = next(self.kinds)
        self.next_fault = now + self.a.every * self.rng.uniform(0.7, 1.3); self.fault = kind; self.left = {"429": 2, "500": 1, "429 for long": 12}.get(kind, 0); return kind

    async def chat(self, request: web.Request) -> web.StreamResponse:
        body = await request.json(); self.t0 = self.t0 or time.time(); fault = self.choose_fault(); item = request.headers.get("X-Bench-Item", ""); self.n += 1
        if fault:
            self.note(n=self.n, fault=fault)
        if fault == "gone" or time.time() < self.gone:
            self.gone = max(self.gone, time.time() + self.a.gone if fault == "gone" and self.gone < time.time() else self.gone); request.transport.abort(); return web.Response()
        if fault == "used up" or time.time() < self.empty:
            self.empty = max(self.empty, time.time() + self.a.gone if fault == "used up" and self.empty < time.time() else self.empty)
            return web.json_response({"error": {"type": "usage_limit_reached", "message": "The usage limit has been reached", "resets_in_seconds": int(self.empty - time.time()) + 1}}, status=429)
        if fault.startswith("429"):
            return web.json_response({"error": {"message": "Rate limit reached, try again shortly", "type": "rate_limit_error", "code": "rate_limit_exceeded"}}, status=429)
        if fault == "500":
            return web.json_response({"error": {"message": "auth_unavailable: no auth available", "type": "server_error"}}, status=500)
        await asyncio.sleep(self.a.seconds * self.rng.uniform(0.67, 1.33))
        if fault == "never ends":
            await asyncio.sleep(400)
        done = self.a.minutes and time.time() - self.t0 > self.a.minutes * 60; say = "All the jobs in the list are done." if done else {"ask": "Shall I send this?", "early done": "Everything is finished.", "empty": ""}.get(fault)
        if fault == "open_app":
            steps = [{"type": "open", "text": "calculator"}]
        else:                                                                # one to three actions; nothing after one that changes the screen a lot
            steps = [next(self.steps)]
            while len(steps) < 3 and steps[-1]["type"] in ("type", "scroll", "key", "move") and self.rng.random() < 0.5:
                steps.append(next(self.steps))
        args = json.dumps({"steps": list(map(action, steps))} if fault != "no json" else None)[: -3 if fault == "no json" else None]
        if request.transport is None or request.transport.is_closing():          # the caller has given up in the meantime
            return web.Response()
        self.note(n=self.n, item=item, says=say, args=None if say is not None else args); n = self.n; size = len(json.dumps(body)) // 400; usage = {"input_tokens": size, "output_tokens": 40, "total_tokens": size + 40, "input_tokens_details": {"cached_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}}
        r = web.StreamResponse(headers={"Content-Type": "text/event-stream"}); await r.prepare(request)

        async def send(kind: str, **more):
            await r.write(f"event: {kind}\ndata: {json.dumps({'type': kind, **more})}\n\n".encode())
        await send("response.created", response={"id": f"resp_{n}", "model": body["model"]})
        if fault == "stops in the middle":
            await asyncio.sleep(1200)
        if fault == "breaks":
            await send("response.output_item.added", output_index=0, item={"type": "custom_tool_call", "id": f"ctc_{n}", "call_id": f"call_{n}", "name": "exec", "input": ""}); request.transport.abort(); return r
        items = [{"type": "custom_tool_call", "id": f"ctc_{n}", "call_id": f"call_{n}", "name": "exec", "namespace": "functions", "input": PROGRAM % args, "status": "completed"}] if say is None else [{"type": "message", "id": f"msg_{n}", "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": say, "annotations": []}]}] if say else []
        for i, x in enumerate(items):
            await send("response.output_item.added", output_index=i, item=x); await send("response.output_item.done", output_index=i, item=x)
        await send("response.completed", response={"id": f"resp_{n}", "model": body["model"], "output": items, "usage": usage}); await r.write_eof(); return r


def main():
    ap = argparse.ArgumentParser(); add = ap.add_argument; add("--listen", default="127.0.0.1:18742"); add("--script", default="desk"); add("--seconds", type=float, default=4.0); add("--minutes", type=float, default=0); add("--gone", type=float, default=float(os.environ.get("LOOP_GONE", 240))); add("--faults", action="store_true"); add("--every", type=float, default=240, help="seconds between two faults"); add("--log"); a = ap.parse_args()
    app = web.Application(client_max_size=64 * 2**20); app.router.add_post("/v1/responses", Model(a).chat); host, port = a.listen.rsplit(":", 1); web.run_app(app, host=host, port=int(port), print=None, access_log=None)


if __name__ == "__main__":
    main()
