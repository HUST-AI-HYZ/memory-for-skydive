"""Give the bundled server's existing memory agents the writer model, endpoint and key that are set now.

MIRIX keeps the settings of the first launch, so without this a mistake in .env could not be corrected.
"""

import json
import os
import sys
import urllib.request


def call(method, path, body=None, timeout=20):
    request = urllib.request.Request(
        os.environ["MIRIX_URL"].rstrip("/") + path, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-API-Key": os.environ["MIRIX_API_KEY"], "Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        return json.load(response)


def main():
    endpoint, key = os.environ["MIRIX_LLM_BASE_URL"], os.environ["MIRIX_LLM_API_KEY"]
    writer = {"model": os.environ["MIRIX_LLM_MODEL"], "model_endpoint": endpoint, "api_key": key}
    agent = next((a for a in call("GET", "/agents") if a["agent_type"] == "meta_memory_agent"), None)
    if agent is None or writer.items() <= agent["llm_config"].items():
        return
    # Without an agent list, MIRIX changes only these two settings and keeps every agent and memory.
    call("POST", "/agents/meta/initialize", {"update_agents": True, "config": {
        "llm_config": agent["llm_config"] | writer,
        "embedding_config": agent["embedding_config"] | {"embedding_endpoint": endpoint, "api_key": key},
    }})
    print(f"Memory writer updated to {writer['model']}.", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # a launch must not depend on this
        print(f"Could not check the memory writer ({type(error).__name__}). "
              "Is MIRIX running? Start it with ./mirix-server/setup.sh", file=sys.stderr)
