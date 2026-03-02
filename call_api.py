import sys
import json
from urllib.request import urlopen, Request


BASE = "http://127.0.0.1:5000"


def call(path: str, method: str = "GET", body: dict | None = None) -> str:
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    with urlopen(req) as resp:
        return resp.read().decode("utf-8")


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: call_api.py [health|load|pareto <context>|recommend <context>]")
        return
    cmd = sys.argv[1]
    if cmd == "health":
        print(call("/health"))
    elif cmd == "load":
        print(call("/load", method="POST", body={}))
    elif cmd == "pareto":
        ctx = sys.argv[2] if len(sys.argv) > 2 else "default_context"
        print(call(f"/pareto/{ctx}"))
    elif cmd == "recommend":
        ctx = sys.argv[2] if len(sys.argv) > 2 else "default_context"
        payload = {"context": ctx, "current_params": {"temp": 90.0, "speed": 540.0, "hold": 40.0}, "current_trace": [60.0 + (i % 10) * 2.5 for i in range(40)]}
        print(call("/recommend", method="POST", body=payload))
    else:
        print("unknown")


if __name__ == "__main__":
    main()
