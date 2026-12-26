"""Reproducible DEAP training with shared trials and independent validation."""
import argparse
import hashlib
import json
import math
import random
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from statistics import mean, pstdev
from tempfile import NamedTemporaryFile
from time import perf_counter

from deap import tools

from ai import BASE, DEFAULT, EXTENDED
from fitness_game import play, read_sequence, sequence


def normalize(weights):
    norm = math.hypot(*weights)
    return [w / norm for w in weights] if norm else list(weights)


def evaluate(task):
    weights, seeds, limit, gamma, path = task
    results = []
    for seed in seeds:
        if path:
            start = seed * limit
            pieces = read_sequence(path)[start:start + limit]
        else:
            pieces = sequence(seed, limit)
        results.append(play(weights, pieces, gamma))
    return results


def fitness(results, risk):
    lines = [result.lines for result in results]
    return mean(lines) - risk * pstdev(lines)


def offspring(ranked, options, generation):
    # A separate random stream per generation also makes resumption deterministic.
    random.seed(options.seed + generation)
    children = [row["weights"][:] for row in ranked[:options.elite]]
    count = options.population - len(children)
    selected = tools.selTournament(ranked, count, tournsize=3, fit_attr="fitness")
    parents = [row["weights"][:] for row in selected]
    for first, second in zip(parents[::2], parents[1::2]):
        if random.random() < options.crossover:
            tools.cxTwoPoint(first, second)
    sigma = 0.01 + 0.3 * (1 - generation / options.generations)
    for weights in parents:
        if random.random() < options.mutation:
            tools.mutGaussian(weights, mu=0, sigma=sigma, indpb=1 / len(weights))
        children.append(normalize(weights))
    return children


def write_json(path, data):
    with NamedTemporaryFile("w", dir=path.parent, delete=False) as file:
        json.dump(data, file, indent=2, allow_nan=False)
    Path(file.name).replace(path)


def score_population(population, seeds, options, mapper, path=None):
    tasks = [(weights, seeds, options.limit, options.gamma, path) for weights in population]
    records = []
    for weights, results in zip(population, mapper(evaluate, tasks)):
        records.append(Record(weights=weights, fitness=fitness(results, options.risk),
                              games=[result._asdict() for result in results]))
    return sorted(records, key=lambda row: row.fitness, reverse=True)


class Record(dict):
    # DEAP's tournament selector reads an attribute. Keep the checkpoint plain JSON.
    @property
    def fitness(self):
        return self["fitness"]


def train(options):
    directory = Path(options.output)
    directory.mkdir(parents=True, exist_ok=True)
    checkpoint = directory / "state.json"
    best_path = directory / "best.json"
    settings = {key: value for key, value in vars(options).items()
                if key not in ("output", "workers", "resume", "plot")}
    if options.figures:
        settings["sha256"] = hashlib.sha256(Path(options.figures).read_bytes()).hexdigest()
        needed = (options.generations + 1) * options.games * options.limit
        if len(read_sequence(options.figures)) < needed:
            raise ValueError(f"Need {needed} pieces for disjoint training trials")
    validation = [f'validation-{options.seed}-{i}' for i in range(options.validation)]
    if options.resume:
        state = json.loads(checkpoint.read_text())
        if state["settings"] != settings:
            raise ValueError("Resume requires identical training settings and input")
        ranked = [Record(row) for row in state["population"]]
        write_json(best_path, state["best"])
    else:
        if checkpoint.exists() or best_path.exists():
            raise FileExistsError("Use --resume or choose another --output directory")
        rng = random.Random(options.seed)
        preset = {7: BASE, 9: DEFAULT, 15: EXTENDED}[options.features]
        population = [normalize(preset)]
        for _ in range(options.population - 1):
            population.append(normalize([rng.uniform(-1, 1) for _ in preset]))
        state = {"settings": settings, "generation": -1, "history": [],
                 "validation_seeds": validation, "best": None}

    context = ProcessPoolExecutor(options.workers) if options.workers > 1 else nullcontext()
    with context as pool:
        mapper = pool.map if pool else map
        for generation in range(state["generation"] + 1, options.generations + 1):
            if generation:
                population = offspring(ranked, options, generation)
            start = generation * options.games
            if not options.figures:
                start += options.seed
            seeds = list(range(start, start + options.games))
            # Re-evaluate the entire population including unchanged elites.
            before = perf_counter()
            ranked = score_population(population, seeds, options, mapper, options.figures)
            elapsed = perf_counter() - before
            candidate = score_population([ranked[0]["weights"]], validation, options, mapper)[0]
            if state["best"] is None or candidate.fitness > state["best"]["fitness"]:
                state["best"] = dict(candidate, gamma=options.gamma, generation=generation,
                                     validation_seeds=validation)
            summary = dict(generation=generation, seeds=seeds, maximum=ranked[0].fitness,
                           average=mean(row.fitness for row in ranked),
                           validation=candidate.fitness, weights=ranked[0]["weights"],
                           diversity=len({tuple(row["weights"]) for row in ranked}))
            state["history"].append(summary)
            state.update(generation=generation, population=ranked)
            write_json(checkpoint, state)
            write_json(best_path, state["best"])
            if options.plot:
                plot_history(state["history"], directory)
            pieces = sum(game["pieces"] for row in ranked for game in row["games"])
            print(f"gen={generation} max={ranked[0].fitness:.2f} avg={summary['average']:.2f} "
                  f"validation={candidate.fitness:.2f} population={elapsed:.2f}s "
                  f"pieces/s={pieces / elapsed:.0f}", flush=True)
    return state


def plot_history(history, directory):
    import matplotlib.pyplot as plt

    fig, (fitness_axis, diversity_axis, weights_axis) = plt.subplots(
        3, 1, figsize=(9, 8), sharex=True, layout="constrained")
    for name in ("maximum", "average", "validation"):
        fitness_axis.plot([item[name] for item in history], label=name, marker=".")
    fitness_axis.set_ylabel("Fitness")
    fitness_axis.legend()
    diversity_axis.plot([item["diversity"] for item in history], marker=".")
    diversity_axis.set_ylabel("Unique genomes")
    for i, series in enumerate(zip(*(item["weights"] for item in history))):
        weights_axis.plot(series, label=str(i + 1), marker=".")
    weights_axis.legend(ncol=5, fontsize=8)
    weights_axis.set_ylabel("Winner weights")
    weights_axis.set_xlabel("Generation")
    fig.savefig(directory / "fitness.png")
    plt.close(fig)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--population", type=int, default=50)
    parser.add_argument("--generations", type=int, default=15)
    parser.add_argument("--games", type=int, default=5)
    parser.add_argument("--validation", type=int, default=5)
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--features", type=int, choices=[7, 9, 15], default=9)
    parser.add_argument("--elite", type=int, default=2)
    parser.add_argument("--crossover", type=float, default=0.85)
    parser.add_argument("--mutation", type=float, default=0.2)
    parser.add_argument("--risk", type=float, default=0.2)
    parser.add_argument("--gamma", type=float, default=0)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--figures", help="Use consecutive blocks from a piece file")
    parser.add_argument("--output", default="checkpoints")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--plot", action="store_true")
    options = parser.parse_args(argv)
    if min(options.workers, options.limit, options.games, options.validation) < 1:
        parser.error("workers, limit, games and validation must be positive")
    if options.population < 2 or not 0 <= options.elite < options.population:
        parser.error("Require population >= 2 and 0 <= elite < population")
    if options.generations < 0 or options.seed < 0:
        parser.error("generations and seed must be non-negative")
    if not all(0 <= v <= 1 for v in (options.gamma, options.mutation, options.crossover, options.risk)):
        parser.error("gamma, mutation, crossover and risk must be between 0 and 1")
    return options


if __name__ == "__main__":
    train(parse_args())
