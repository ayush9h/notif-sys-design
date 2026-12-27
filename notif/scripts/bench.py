from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
README = ROOT.parent / "README.md"
BENCHMARK_DIR = ROOT / "docs" / "benchmarks"

START_MARKER = "<!-- BENCHMARK-RESULTS:START -->"
END_MARKER = "<!-- BENCHMARK-RESULTS:END -->"


def read_csv(path: Path) -> list[dict]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def number(value: str | None, default: float = 0) -> float:
    try:
        return float(value or default)
    except (ValueError, TypeError):
        return default


def find_aggregate(rows: list[dict]) -> dict:
    for row in rows:
        if row.get("Name") == "Aggregated":
            return row

    raise RuntimeError("Aggregated Locust statistics were not found.")


def save_graph(
    x: list[float],
    y: list[float],
    title: str,
    x_label: str,
    y_label: str,
    output: Path,
) -> None:
    plt.figure(figsize=(10, 4.5))
    plt.plot(x, y, linewidth=1.8)
    plt.title(title)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(output, dpi=160)
    plt.close()


def generate_graphs(prefix: Path) -> None:
    history_file = Path(f"{prefix}_stats_history.csv")
    rows = read_csv(history_file)

    if not rows:
        raise RuntimeError("Locust history CSV is empty.")

    timestamps = list(range(len(rows)))

    response_times = [number(row.get("95%")) for row in rows]
    requests_per_second = [number(row.get("Requests/s")) for row in rows]
    failures_per_second = [number(row.get("Failures/s")) for row in rows]

    save_graph(
        timestamps,
        response_times,
        "P95 Response Time",
        "Time (samples)",
        "Response time (ms)",
        BENCHMARK_DIR / "response-time.png",
    )

    save_graph(
        timestamps,
        requests_per_second,
        "Requests Per Second",
        "Time (samples)",
        "Requests/sec",
        BENCHMARK_DIR / "requests-per-second.png",
    )

    save_graph(
        timestamps,
        failures_per_second,
        "Failures Per Second",
        "Time (samples)",
        "Failures/sec",
        BENCHMARK_DIR / "failures.png",
    )


def update_readme(metrics: dict, args: argparse.Namespace) -> None:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    total = number(metrics.get("Request Count"))
    failures = number(metrics.get("Failure Count"))
    failure_rate = (failures / total * 100) if total else 0

    content = f"""
## Performance & Load Testing

Latest automated Locust benchmark.

**Last run:** {timestamp}

### Test configuration

| Parameter | Value |
|---|---:|
| Endpoints | `POST /v1/user/signup`, `POST /v1/user/subscribe` |
| Target | `{args.host}` |
| Concurrent users | {args.users} |
| Spawn rate | {args.spawn_rate} users/sec |
| Duration | {args.run_time} |

### Results

| Metric | Result |
|---|---:|
| Total requests | {int(total):,} |
| Failed requests | {int(failures):,} |
| Failure rate | {failure_rate:.2f}% |
| Requests/sec | {number(metrics.get("Requests/s")):.2f} |
| Average latency | {number(metrics.get("Average Response Time")):.2f} ms |
| Median latency | {number(metrics.get("Median Response Time")):.2f} ms |
| P50 latency | {number(metrics.get("50%")):.2f} ms |
| P95 latency | {number(metrics.get("95%")):.2f} ms |
| P99 latency | {number(metrics.get("99%")):.2f} ms |
| Maximum latency | {number(metrics.get("Max Response Time")):.2f} ms |

### Performance graphs

**P95 Response Time**

![Response time](notif/docs/benchmarks/response-time.png)

**Requests Per Second**

![Requests per second](notif/docs/benchmarks/requests-per-second.png)

**Failures Per Second**

![Failures per second](notif/docs/benchmarks/failures.png)

*Results depend on the machine, network, infrastructure and workload. They represent this specific test run.*
""".strip()

    readme = README.read_text(encoding="utf-8")

    if START_MARKER in readme and END_MARKER in readme:
        before, remainder = readme.split(START_MARKER, 1)
        _, after = remainder.split(END_MARKER, 1)
        readme = before + START_MARKER + "\n\n" + content + "\n\n" + END_MARKER + after
    else:
        readme = (
            readme.rstrip()
            + "\n\n"
            + START_MARKER
            + "\n\n"
            + content
            + "\n\n"
            + END_MARKER
            + "\n"
        )

    README.write_text(readme, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run Locust and automatically publish benchmark results."
    )
    parser.add_argument("--host", default="http://localhost:8080")
    parser.add_argument("--users", type=int, default=100)
    parser.add_argument("--spawn-rate", type=float, default=10)
    parser.add_argument("--run-time", default="5m")
    parser.add_argument("--locustfile", default="scripts/locustfile.py")

    args = parser.parse_args()

    if not README.exists():
        parser.error(f"README not found: {README}")

    BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "locust",
        "-f",
        str(ROOT / args.locustfile),
        "--host",
        args.host,
        "--headless",
        # Failed requests are a result to report, not a reason to discard the run.
        "--exit-code-on-error",
        "0",
        "-u",
        str(args.users),
        "-r",
        str(args.spawn_rate),
        "-t",
        args.run_time,
    ]

    print("Starting Locust benchmark...")

    # Locust's CSVs are only needed to build the graphs and README.
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp) / "sign-up"
        subprocess.run([*command, "--csv", str(prefix)], cwd=ROOT, check=True)

        metrics = find_aggregate(read_csv(Path(f"{prefix}_stats.csv")))

        print("Generating graphs...")
        generate_graphs(prefix)

    print("Updating README...")
    update_readme(metrics, args)

    print("Benchmark completed successfully.")
    print(f"README: {README}")
    print(f"Graphs: {BENCHMARK_DIR}")


if __name__ == "__main__":
    main()
