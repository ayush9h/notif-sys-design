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


def generate_graphs(prefix: Path, users: int) -> dict[str, str]:
    history_file = Path(f"{prefix}_stats_history.csv")
    rows = read_csv(history_file)

    if not rows:
        raise RuntimeError(f"Locust history CSV is empty for {users} users.")

    timestamps = [number(row.get("Timestamp"), i) for i, row in enumerate(rows)]

    response_times = [number(row.get("95%")) for row in rows]
    requests_per_second = [number(row.get("Requests/s")) for row in rows]
    failures_per_second = [number(row.get("Failures/s")) for row in rows]

    graphs = {
        "response": f"response-time-{users}-users.png",
        "throughput": f"requests-per-second-{users}-users.png",
        "failures": f"failures-{users}-users.png",
    }

    save_graph(
        timestamps,
        response_times,
        f"P95 Response Time ({users} Users)",
        "Timestamp",
        "Response time (ms)",
        BENCHMARK_DIR / graphs["response"],
    )

    save_graph(
        timestamps,
        requests_per_second,
        f"Requests Per Second ({users} Users)",
        "Timestamp",
        "Requests/sec",
        BENCHMARK_DIR / graphs["throughput"],
    )

    save_graph(
        timestamps,
        failures_per_second,
        f"Failures Per Second ({users} Users)",
        "Timestamp",
        "Failures/sec",
        BENCHMARK_DIR / graphs["failures"],
    )

    return graphs


def update_readme(results: list[dict], args: argparse.Namespace) -> None:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    table_rows = []

    for result in results:
        metrics = result["metrics"]

        total = number(metrics.get("Request Count"))
        failures = number(metrics.get("Failure Count"))
        failure_rate = failures / total * 100 if total else 0

        table_rows.append(
            f"| {result['users']} | "
            f"{int(total):,} | "
            f"{int(failures):,} | "
            f"{failure_rate:.2f}% | "
            f"{number(metrics.get('Requests/s')):.2f} | "
            f"{number(metrics.get('Average Response Time')):.2f} ms | "
            f"{number(metrics.get('50%')):.2f} ms | "
            f"{number(metrics.get('95%')):.2f} ms | "
            f"{number(metrics.get('99%')):.2f} ms |"
        )

    graph_sections = []

    for result in results:
        users = result["users"]
        graphs = result["graphs"]

        graph_sections.append(
            f"""
### {users} Concurrent Users

| Performance Metric | Graph |
|---|---|
| P95 Response Time | ![P95 Response Time](notif/docs/benchmarks/{graphs["response"]}) |
| Requests Per Second | ![Requests Per Second](notif/docs/benchmarks/{graphs["throughput"]}) |
| Failures Per Second | ![Failures Per Second](notif/docs/benchmarks/{graphs["failures"]}) |
"""
        )

    content = f"""
## Performance & Load Testing

Automated load testing using [Locust](https://locust.io/).

**Last benchmark:** {timestamp}

### Test Configuration

| Parameter | Value |
|---|---:|
| Endpoints | `POST /v1/signup`, `POST /v1/subscribe` |
| Target | `{args.host}` |
| Concurrent users | {", ".join(map(str, args.users))} |
| Spawn rate | {args.spawn_rate} users/sec |
| Duration per test | {args.run_time} |
| Load testing tool | Locust |

### Performance Comparison

| Users | Requests | Failures | Failure Rate | Req/sec | Avg Latency | P50 | P95 | P99 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(table_rows)}

### Performance Graphs

{"".join(graph_sections)}

*These benchmarks are measurements of a specific environment and should not be treated as universal performance guarantees.*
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
    parser.add_argument(
        "--users",
        nargs="+",
        type=int,
        default=[250],
        help="Concurrent user levels to benchmark.",
    )
    parser.add_argument("--spawn-rate", type=float, default=10)
    parser.add_argument("--run-time", default="5m")
    parser.add_argument("--locustfile", default="scripts/locustfile.py")

    args = parser.parse_args()

    if not README.exists():
        parser.error(f"README not found: {README}")

    BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    with tempfile.TemporaryDirectory() as tmp:
        for users in args.users:
            print(f"\nStarting benchmark with {users} concurrent users...")

            prefix = Path(tmp) / f"benchmark-{users}"

            command = [
                sys.executable,
                "-m",
                "locust",
                "-f",
                str(ROOT / args.locustfile),
                "--host",
                args.host,
                "--headless",
                "--exit-code-on-error",
                "0",
                "-u",
                str(users),
                "-r",
                str(args.spawn_rate),
                "-t",
                args.run_time,
            ]

            subprocess.run(
                [*command, "--csv", str(prefix)],
                cwd=ROOT,
                check=True,
            )

            metrics = find_aggregate(read_csv(Path(f"{prefix}_stats.csv")))

            print(f"Generating graphs for {users} users...")

            graphs = generate_graphs(prefix, users)

            results.append(
                {
                    "users": users,
                    "metrics": metrics,
                    "graphs": graphs,
                }
            )

    print("\nUpdating README...")
    update_readme(results, args)

    print("All benchmarks completed successfully.")
    print(f"README: {README}")
    print(f"Graphs: {BENCHMARK_DIR}")


if __name__ == "__main__":
    main()
