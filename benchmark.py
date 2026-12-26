"""Compare policies on paired, held-out piece streams."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean, median
from time import perf_counter

from ai import BASE, DEFAULT, EXTENDED, load_model
from fitness_game import play, sequence


def trial(task):
    seed, limit, model, gamma = task
    name, weights = model
    pieces = sequence(seed, limit)
    start = perf_counter()
    result = play(weights, pieces, gamma)
    elapsed = perf_counter() - start
    return (name, gamma, seed, *result, elapsed, elapsed * 1000 / max(result.pieces, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1000000)
    parser.add_argument("--games", type=int, default=30)
    parser.add_argument("--limit", type=int, default=10000)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--gamma", type=float, nargs="+", default=[0, 0.5, 1])
    parser.add_argument("--models", nargs="+", default=["base", "default"])
    parser.add_argument("--output", default="benchmark.csv")
    args = parser.parse_args()
    if min(args.games, args.limit, args.workers) < 1 or any(not 0 <= g <= 1 for g in args.gamma):
        parser.error("Use positive limits and gamma between 0 and 1")
    presets = {"base": BASE, "default": DEFAULT, "extended": EXTENDED}
    models = [(name, presets[name] if name in presets else load_model(name)[0])
              for name in args.models]
    seeds = range(args.seed, args.seed + args.games)
    tasks = product(seeds, [args.limit], models, args.gamma)
    groups = {}
    with open(args.output, "x", newline="") as output, ProcessPoolExecutor(args.workers) as pool:
        writer = csv.writer(output)
        writer.writerow(["model", "gamma", "seed", "pieces", "lines", "score",
                         "survived", "seconds", "ms_per_piece"])
        for row in pool.map(trial, tasks):
            writer.writerow(row)
            output.flush()
            groups.setdefault(row[:2], []).append(row)
    for (name, gamma), rows in groups.items():
        print(f"{name} gamma={gamma}: median pieces={median(r[3] for r in rows)}, "
              f"limit={sum(r[6] for r in rows)}/{len(rows)}, "
              f"mean lines={mean(r[4] for r in rows):.2f}, "
              f"mean score={mean(r[5] for r in rows):.0f}, "
              f"ms/piece={mean(r[8] for r in rows):.3f}")


if __name__ == "__main__":
    main()
