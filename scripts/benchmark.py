import argparse
import asyncio
import json
import statistics

from byp.engine.driver import BrowserDriver


async def run_benchmark(
    target_url: str, iterations: int, session_name: str
) -> dict | None:
    print(f"Benchmarking {target_url} ({iterations} iterations)...")

    driver = BrowserDriver(session_name=session_name, solve_captchas=True)

    for i in range(iterations):
        print(f"  Iteration {i + 1}/{iterations}...", end="", flush=True)
        try:
            await driver.launch(headless=True)
            async with driver:
                await driver.navigate(target_url, max_solve_time=60)
            print(" Done.")
        except Exception as e:
            print(f" Failed: {e}")

    # Parse telemetry
    telemetry_file = driver.session_manager.get_path() / "telemetry.jsonl"
    if not telemetry_file.exists():
        print("No telemetry file found.")
        return None

    durations: list[float] = []
    outcomes: list[bool] = []

    with open(telemetry_file, "r") as f:
        for line in f:
            event = json.loads(line)
            if (
                event["event_type"] == "captcha_solve"
                and event["metadata"]["url"] in target_url
            ):
                durations.append(event["metadata"]["duration"])
                # New schema: outcomes is a list of (captcha_type, success) tuples
                for _captcha_type, success in event["metadata"]["outcomes"]:
                    outcomes.append(success)

    if not durations:
        print(f"No captcha solve events recorded for {target_url}")
        return {
            "target": target_url,
            "success_rate": 0.0,
            "avg_time": 0.0,
            "p50": 0.0,
            "p90": 0.0,
            "count": 0,
        }

    success_rate = outcomes.count(True) / len(outcomes) if outcomes else 0
    avg_time = statistics.mean(durations)
    p50 = statistics.median(durations)
    p90 = (
        statistics.quantiles(durations, n=10)[8]
        if len(durations) >= 2
        else durations[0]
    )

    return {
        "target": target_url,
        "success_rate": success_rate,
        "avg_time": avg_time,
        "p50": p50,
        "p90": p90,
        "count": len(durations),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="byp Performance Benchmark")
    parser.add_argument(
        "--iterations", type=int, default=5, help="Number of iterations per target"
    )
    parser.add_argument("--session", type=str, default="benchmark", help="Session name")
    args = parser.parse_args()

    targets = [
        "https://cloudflare.com/5xx-error-landing",  # Triggers CF if blocked, or just a page to test navigation
        "https://www.google.com/recaptcha/api2/demo",
    ]

    results = []
    for target in targets:
        res = asyncio.run(run_benchmark(target, args.iterations, args.session))
        if res:
            results.append(res)

    print("\nBenchmark Results:")
    print(
        f"{'Target':<50} | {'Success':<8} | {'Avg (s)':<8} | {'P50 (s)':<8} | {'P90 (s)':<8}"
    )
    print("-" * 95)
    for r in results:
        print(
            f"{r['target']:<50} | {r['success_rate']:>7.0%} | {r['avg_time']:>7.2f} | {r['p50']:>7.2f} | {r['p90']:>7.2f}"
        )


if __name__ == "__main__":
    main()
