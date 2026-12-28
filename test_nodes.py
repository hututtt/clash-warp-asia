#!/usr/bin/env python3
"""Delay-test every proxy in pool.yaml through a local mihomo instance.

Stdlib only. Starts mihomo, calls its external-controller delay API for each
proxy (real request to generate_204 through the node), writes results.json
and results.md, then kills mihomo. Designed for GitHub Actions.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

TEST_URL = "https://cp.cloudflare.com/generate_204"


def parse_pool(path):
    """Extract name/type/server/port per proxy from pool.yaml.

    Minimal parser for the generated pool.yaml layout (no PyYAML dependency):
    items under `proxies:` start with `- name:`, fields are 2-space indented.
    """
    proxies = []
    current = None
    in_proxies = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("proxies:"):
                in_proxies = True
                continue
            if in_proxies and line and not line[0].isspace() and not line.startswith("-"):
                break  # next top-level key (proxy-groups:)
            if not in_proxies:
                continue
            if line.startswith("- name:"):
                current = {"name": _scalar(line.split(":", 1)[1])}
                proxies.append(current)
            elif current is not None and line.startswith("  ") and not line.startswith("   "):
                key, _, val = line.strip().partition(":")
                if key in ("type", "server", "port") and key not in current:
                    current[key] = _scalar(val)
    for p in proxies:
        try:
            p["port"] = int(p.get("port", 0))
        except (TypeError, ValueError):
            p["port"] = 0
    return proxies


def _scalar(val):
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
        val = val[1:-1]
    return val


def wait_api(api, proc, deadline_s=30):
    end = time.time() + deadline_s
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"mihomo exited early with code {proc.returncode}")
        try:
            with urllib.request.urlopen(f"http://{api}/version", timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("mihomo API did not become ready in time")


def test_one(api, proxy, timeout_ms):
    name = proxy["name"]
    q = urllib.parse.urlencode({"url": TEST_URL, "timeout": timeout_ms})
    url = f"http://{api}/proxies/{urllib.parse.quote(name, safe='')}/delay?{q}"
    result = {
        "name": name,
        "type": proxy.get("type", ""),
        "server": proxy.get("server", ""),
        "port": proxy.get("port", 0),
        "delay_ms": None,
        "error": None,
    }
    try:
        with urllib.request.urlopen(url, timeout=timeout_ms / 1000 + 10) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        delay = data.get("delay")
        if isinstance(delay, (int, float)) and delay > 0:
            result["delay_ms"] = int(delay)
        else:
            result["error"] = f"unexpected response: {data}"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace").strip()
        result["error"] = body or f"HTTP {e.code}"
    except Exception as e:  # timeout, connection reset, etc.
        result["error"] = f"{type(e).__name__}: {e}"
    return result


def write_results(results, json_path, md_path):
    alive = [r for r in results if r["delay_ms"] is not None]
    generated_at = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "generated_at": generated_at,
        "total": len(results),
        "alive": len(alive),
        "results": results,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    lines = [
        "# Node delay results",
        "",
        f"- Generated: {generated_at} (UTC)",
        f"- Test URL: {TEST_URL}",
        f"- Total: {len(results)}  Alive: {len(alive)}  "
        f"Failed: {len(results) - len(alive)}",
        "",
        "Note: tested from the GitHub Actions runner (outside China). "
        "Alive here means the node works globally; China-side reachability "
        "still needs on-device verification.",
        "",
        "## Alive nodes (fastest first)",
        "",
        "| Delay (ms) | Name | Type | Server | Port |",
        "| ---: | --- | --- | --- | ---: |",
    ]
    for r in alive:
        name = r["name"].replace("|", "\\|")
        lines.append(
            f"| {r['delay_ms']} | {name} | {r['type']} | "
            f"{r['server']} | {r['port']} |")
    if not alive:
        lines.append("| - | (none) | - | - | - |")
    lines.append("")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return len(alive)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Delay-test all proxies in pool.yaml via mihomo API.")
    ap.add_argument("--mihomo", default="./mihomo",
                    help="path to mihomo binary (default: ./mihomo)")
    ap.add_argument("--pool", default="pool.yaml",
                    help="pool config path (default: pool.yaml)")
    ap.add_argument("--api", default="127.0.0.1:9090",
                    help="mihomo external-controller (default: 127.0.0.1:9090)")
    ap.add_argument("--timeout", type=int, default=5000,
                    help="per-node delay timeout in ms (default: 5000)")
    ap.add_argument("--concurrency", type=int, default=20,
                    help="parallel delay tests (default: 20)")
    ap.add_argument("--out-json", default="results.json")
    ap.add_argument("--out-md", default="results.md")
    args = ap.parse_args(argv)

    proxies = parse_pool(args.pool)
    if not proxies:
        print(f"no proxies parsed from {args.pool}", file=sys.stderr)
        return 1
    print(f"testing {len(proxies)} proxies, concurrency={args.concurrency}, "
          f"timeout={args.timeout}ms")

    tmpdir = tempfile.mkdtemp(prefix="mihomo-test-")
    log_path = os.path.join(tmpdir, "mihomo.log")
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(
            [os.path.abspath(args.mihomo), "-d", tmpdir,
             "-f", os.path.abspath(args.pool)],
            stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_api(args.api, proc)
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=args.concurrency) as ex:
            results = list(ex.map(
                lambda p: test_one(args.api, p, args.timeout), proxies))
    except Exception:
        try:
            with open(log_path, encoding="utf-8", errors="replace") as f:
                tail = f.read()[-2000:]
            print(f"--- mihomo log tail ---\n{tail}", file=sys.stderr)
        except OSError:
            pass
        raise
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)

    results.sort(key=lambda r: (r["delay_ms"] is None,
                                r["delay_ms"] if r["delay_ms"] is not None else 0,
                                r["name"]))
    alive = write_results(results, args.out_json, args.out_md)
    print(f"done: {alive}/{len(results)} alive -> "
          f"{args.out_json}, {args.out_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
