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
GRAPH = "benchmark.png"

# Colour-blind-safe in this order
COLORS = [
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
]
plt.rcParams["axes.prop_cycle"] = plt.cycler(color=COLORS)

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


def save_graph(results: list[dict]) -> None:
    panels = [
        ("95%", "P95 response time (ms)"),
        ("Requests/s", "Requests/sec"),
        ("Failures/s", "Failures/sec"),
    ]
    figure, axes = plt.subplots(3, figsize=(10, 11), sharex=True)

    for axis, (column, title) in zip(axes, panels):
        for result in results:
            history = result["history"]
            # Runs happen one after another, so align them on time since their own start
            start = number(history[0]["Timestamp"])
            axis.plot(
                [number(row["Timestamp"]) - start for row in history],
                [number(row[column]) for row in history],
                linewidth=2,
                label=f"{result['users']} users",
            )
        axis.set_title(title, loc="left")
        axis.set_ylim(bottom=0)
        axis.grid(True, alpha=0.3)
        axis.spines[["top", "right"]].set_visible(False)

    axes[-1].set_xlabel("Seconds since start of run")
    figure.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper right",
        ncols=len(results),
        frameon=False,
    )
    figure.tight_layout()
    figure.savefig(BENCHMARK_DIR / GRAPH, dpi=160)
    plt.close(figure)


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

### Performance Graph

![P95 response time, requests per second and failures per second for each user level](notif/docs/benchmarks/{GRAPH})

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
        default=[100, 175, 250],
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

            history = read_csv(Path(f"{prefix}_stats_history.csv"))

            if not history:
                raise RuntimeError(f"Locust history CSV is empty for {users} users.")

            results.append(
                {
                    "users": users,
                    "metrics": metrics,
                    "history": history,
                }
            )

    print("\nGenerating graph...")
    save_graph(results)

    print("Updating README...")
    update_readme(results, args)

    print("All benchmarks completed successfully.")
    print(f"README: {README}")
    print(f"Graph: {BENCHMARK_DIR / GRAPH}")


if __name__ == "__main__":
    main()
