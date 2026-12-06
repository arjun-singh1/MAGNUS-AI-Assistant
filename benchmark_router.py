"""Measure router responses only; never execute generated desktop tools."""
import argparse
import json
import math
import statistics
import time
from pathlib import Path
from app.config import AppConfig
from models.base import ModelRequest, ChatMessage
from models.model_router import ModelRouter

CASES = [("open chrome", "open_application"), ("open notepad", "open_application"),
         ("take a screenshot", "take_screenshot"), ("list files", "list_files"),
         ("search the web for Python", "search_web")]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repeats", type=int, default=10)
    p.add_argument("--live", action="store_true", help="Use configured API providers; may incur charges")
    p.add_argument("--output", type=Path, default=Path("reports/router_benchmark.json"))
    a = p.parse_args()
    if a.repeats < 1:
        p.error("repeats must be positive")
    router = ModelRouter(AppConfig() if a.live else AppConfig(primary_provider="simulation"))
    rows = []
    for _ in range(a.repeats):
        for prompt, expected in CASES:
            start = time.perf_counter()
            row = {"expected_tool": expected, "success": False, "correct_tool": False}
            try:
                response = router.generate(ModelRequest(messages=[ChatMessage(role="user", content=prompt)]))
                names = [t.name for t in response.tool_calls]
                usage = response.usage
                row.update(success=True, provider=response.provider,
                           correct_tool=names == [expected],
                           tokens=getattr(usage, "total_tokens", None))
            except Exception as exc:
                row["error_type"] = type(exc).__name__
            row["elapsed_ms"] = (time.perf_counter()-start)*1000
            events = router.get_recent_telemetry(1)
            row["fallback"] = bool(row["success"] and events and events[-1].get("is_fallback"))
            rows.append(row)
    latency = sorted(r["elapsed_ms"] for r in rows)
    n = len(rows)
    report = {"mode": "live_requested" if a.live else "simulation",
              "requests": n, "median_ms": statistics.median(latency),
              "p95_ms": latency[math.ceil(.95*n)-1],
              "response_rate": sum(r["success"] for r in rows)/n,
              "tool_selection_accuracy": sum(r["correct_tool"] for r in rows)/n,
              "fallback_rate": sum(r["fallback"] for r in rows)/n,
              "simulation_rate": sum(r.get("provider")=="simulation" for r in rows)/n,
              "live_response_rate": sum(r["success"] and r.get("provider")!="simulation" for r in rows)/n,
              "rows": rows,
              "note": "Router-only benchmark; simulation tokens are synthetic; no tools executed."}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}, indent=2))

if __name__ == "__main__":
    main()
