"""MemPalace with pictures: serve.py of the text version, but every batch is a folder of pictures and "mempalace mine <folder> --source media", as docs/embeddinggemma2.md shows. It has no field for the time
and the window of a screenshot, so the file gets them: the time as its date, both as its name. That is our way of handing them over."""
import base64, importlib.util, json, os, re, subprocess, sys, time

spec = importlib.util.spec_from_file_location("text_version", "/text_serve.py"); m = importlib.util.module_from_spec(spec); sys.modules["text_version"] = m; spec.loader.exec_module(m)
MEDIA = "/palace/pictures"; as_before = m.handle


def everything():
    if not os.path.exists(m.PALACE + "/chroma.sqlite3"):
        return []
    from mempalace.palace import ASSETS_COLLECTION_NAME, get_collection
    got = get_collection(m.PALACE, collection_name=ASSETS_COLLECTION_NAME).get(include=["documents", "metadatas"]); return [f"[{x.get('file_modified_at', '')[:19]}] {d}" for d, x in sorted(zip(got["documents"], got["metadatas"]), key=lambda p: p[1].get("file_modified_at", ""))]


def handle(path, body):
    if path == "/add":
        folder = f"{MEDIA}/{body['time'][:19].replace(':', '')}"; os.makedirs(folder)
        for s in body["pictures"]:
            window = re.sub(r"[^\w .,()-]+", " ", s["title"])[:120].strip(); file = f"{folder}/{s['t'][:10]} {s['t'][11:19].replace(':', '-')} {window}.jpg"
            with open(file, "xb") as f:
                f.write(base64.b64decode(s["data"]))
            at = time.mktime(time.strptime(s["t"][:19], "%Y-%m-%dT%H:%M:%S")); os.utime(file, (at, at))
        r = subprocess.run(["mempalace", "mine", folder, "--source", "media", "--wing", "screens"], capture_output=True, text=True, stdin=subprocess.DEVNULL); said = r.stdout + r.stderr; m.logging.info("mine: %s\n%s", r.returncode, said[-1500:])
        if r.returncode:
            raise RuntimeError(f"mempalace mine: {said.strip()[-400:]}")
        n = re.search(r"(\d+) indexed, (\d+) failed", said); return {"partial": n[0]} if n and int(n[2]) else {}
    if path == "/search":
        from mempalace.mcp_server import tool_search
        said = tool_search(body["question"], limit=m.MANY, include_media=True); return {"results": [{"text": r["text"], "time": r.get("file_modified_at") or r.get("filed_at"), "score": r["similarity"], "raw": r} for r in said["results"]], "query": body["question"]}
    if path == "/all":
        out = "/tmp/all.json"; r = subprocess.run([sys.executable, __file__, "all", out], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-400:])
        with open(out, encoding="utf-8") as f:
            return {"records": json.load(f)}
    return as_before(path, body)


m.handle = handle
if __name__ == "__main__":
    if sys.argv[1:2] == ["all"]:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(everything(), f)
    else:
        m.main()
