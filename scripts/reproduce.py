"""Recalculate selected PruneWarden results using only the accompanying CSVs."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import random
from statistics import median

ROOT = Path(__file__).resolve().parents[1]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def verify():
    files = set()
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        path = ROOT / name
        require(sha256(path.read_bytes()).hexdigest() == digest, name)
        files.add(path)
    require(set((ROOT / "data").glob("*.csv")) == files, "CSV inventory changed")


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def groups(records, *fields):
    result = defaultdict(list)
    for record in records:
        result[tuple(record[k] for k in fields)].append(record)
    return result


def suppliers():
    totals = defaultdict(lambda: [0] * 7)
    edges = defaultdict(lambda: [0, 0])
    for name in ("reads", "handoffs"):
        for r in rows(name):
            arm = r["backend"]
            case = r.get("scenario")
            study = r["workload"] if not case else "hot" if case == "G4" else "scripted"
            n = int(r.get("count", 1))
            if r["truth"] == "":
                require(study == "scripted" and not r["online"] and not r["replay"], "empty read")
                totals[arm, study, "online"][6] += n
                continue
            truth = int(r["truth"])
            for mode in ("online", "replay"):
                if not r[mode]:
                    require(arm.startswith("wf-") and mode == "replay", "missing answer")
                    continue
                pred = int(r[mode])
                counts = totals[arm, study, mode]
                for i, v in enumerate((1, (pred & truth).bit_count(), (pred & ~truth).bit_count(),
                                       (truth & ~pred).bit_count(), truth == pred)):
                    counts[i] += n * v
                if not case:
                    masks = edges[arm, study, mode, r["block"], r["consumer"]]
                    masks[0] |= truth
                    masks[1] |= pred
    for (arm, case, mode, _, _), (truth, pred) in edges.items():
        totals[arm, case, mode][5] += (pred & ~truth).bit_count()
    for (arm, study, mode), values in sorted(totals.items()):
        count, tp, fp, fn, exact, extra, empty = values
        yield dict(backend=arm, workload=study, mode=mode, positive=count, tp=tp, fp=fp, fn=fn,
                   precision=tp/(tp+fp), recall=tp/(tp+fn), f1=2*tp/(2*tp+fp+fn),
                   exact=exact, extra_edges=extra if study not in ("hot", "scripted") else "",
                   no_delivery=empty if mode == "online" and study == "scripted" else "")


def timing():
    # Keep the acquisition order of workload and backend groups for the shared PRNG.
    rng = random.Random(20261211)
    table = rows("timing")
    by_pair = {(r["workload"], r["backend"], r["boot"], r["pair"]): int(r["wall_ns"]) for r in table}
    require(len(by_pair) == len(table), "duplicate timing arm")
    for (suite, case, arm), runs in groups(table, "suite", "workload", "backend").items():
        boots = defaultdict(list)
        for r in runs:
            base = by_pair[case, "native", r["boot"], r["pair"]]
            boots[r["boot"]].append(int(r["wall_ns"]) / base - 1)
        blocks = list(boots.values())
        n, k = (10, 2) if suite == "micro" else (8, 3)
        require(len(blocks) == n and all(len(b) == k for b in blocks), case)
        if suite == "micro":
            sample = sorted(median(x for b in rng.choices(blocks, k=n) for x in b)
                            for _ in range(10000))
            lo, hi = sample[250], sample[9749]
        else:
            medians = [median(b) for b in blocks]
            lo, hi = min(medians), max(medians)
        sessions = [int(r["session_ns"]) for r in runs if r["session_ns"]]
        yield dict(suite=suite, workload=case, backend=arm, wall_ns=median(int(r["wall_ns"]) for r in runs),
                   change_pct=100*median(x for b in blocks for x in b), low_pct=100*lo, high_pct=100*hi,
                   interval="boot bootstrap 95%" if suite == "micro" else "boot range",
                   session_ns=median(sessions) if sessions else "")


def export_cost():
    for (case,), runs in groups(rows("export"), "workload").items():
        changes = [100*(int(r["state_ns"])/int(r["full_ns"])-1) for r in runs]
        require(len(changes) == 20, case)
        rng = random.Random(20261212)
        sample = sorted(median(rng.choices(changes, k=20)) for _ in range(10000))
        yield dict(workload=case, change_pct=median(changes), low_pct=sample[250], high_pct=sample[9749])


def retention():
    keys = ("series", "writes", "mode", "config")
    for key, runs in groups(rows("retention"), *keys).items():
        fields = ("lost", "answers", "window_ns", "session_ns")
        yield dict(zip(keys, key), runs=len(runs), complete=sum(int(r["healthy"]) for r in runs),
                   **{f: median(int(r[f]) for r in runs) for f in fields})


def paired_cells(records, config):
    cells = {(int(r["boot"]), int(r["block"]), r[config]): r for r in records}
    require(len(cells) == len(records), "duplicate handoff observation")
    arms = {r[config] for r in records}
    expected = {(i, j, arm) for i in range(1, 9) for j in range(2) for arm in arms}
    require(set(cells) == expected, "incomplete handoff block")
    return cells


def changes(cells, metric, numerator, denominator):
    return [[100 * (int(cells[i, j, numerator][metric]) / int(cells[i, j, denominator][metric]) - 1)
             for j in range(2)] for i in range(1, 9)]


def pooled(blocks):
    return median(x for pair in blocks for x in pair)


def binary_comparison():
    """Table 11 and the extra offset notification control. Bootstrap whole boots."""
    table = [r for r in rows("retention") if r["mode"] == "live"]
    for (series, count), records in sorted(groups(table, "series", "writes").items(),
                                            key=lambda x: (x[0][0], int(x[0][1]))):
        cells = paired_cells(records, "config")
        pairs = [("reads", "short")]
        if series == "notify" and count == "16384":
            pairs.append(("offset", "adaptive"))
        require(all(int(r["healthy"]) and int(r["answers"]) == 64 for r in records), "live answers")
        for a, b in pairs:
            for metric in ("window_ns", "session_ns"):
                boot_pairs = changes(cells, metric, a, b)
                rng = random.Random(f"r17:{series}-{count}-{a}-{b}-{metric}")
                draws = sorted(pooled(rng.choices(boot_pairs, k=8)) for _ in range(10000))
                medians = {arm + "_ms": median(int(r[metric]) for r in records if r["config"] == arm)/1e6
                           for arm in ("offset", "short", "full", "reads")}
                anchor = [int(r[metric]) for r in records if r["config"] == "adaptive"]
                yield dict(series=series, writes=count, metric=metric, numerator=a, denominator=b,
                           **medians, adaptive_ms=median(anchor)/1e6 if anchor else "",
                           change_pct=pooled(boot_pairs), low_pct=draws[250], high_pct=draws[9749])


def file_comparison():
    """Table S1. The range spans eight boot medians, without resampling."""
    table = rows("file_export")
    for count in (4, 64, 1024, 16384):
        group = [r for r in table if int(r["writes"]) == count]
        cells = paired_cells(group, "arm")
        require(len(cells) == 48, "file handoff cells")
        for key in ("trace_bytes", "gzip_bytes", "elapsed_ns", "session_ns"):
            boot_pairs = changes(cells, key, "reads", "offset")
            medians = {arm: median(int(r[key]) for r in group if r["arm"] == arm)
                       for arm in ("offset", "full", "reads")}
            yield dict(writes=count, metric=key, **medians, change_pct=pooled(boot_pairs),
                       min_boot_pct=min(map(median, boot_pairs)), max_boot_pct=max(map(median, boot_pairs)))


def capacity():
    for r in rows("capacity"):
        if r["case"].startswith("knee/"):
            tp, fp, fn = (int(r[f]) for f in ("tp", "fp", "fn"))
            yield dict(backend=r["backend"], k=int(r["truth"]), precision=tp/(tp+fp),
                       recall=tp/(tp+fn), overflow=int(r["overflow"]))


def check_results(result):
    reads = result["suppliers"]
    for arm in ("wf-reset", "t1", "t2", "t3"):
        scored = [r for r in reads if r["backend"] == arm and r["mode"] == "online"
                  and r["workload"] in ("append", "artifact", "sqlite", "pages")]
        count, tp, fp, fn, edges = [sum(r[k] for r in scored)
                                    for k in ("positive", "tp", "fp", "fn", "extra_edges")]
        require((count, tp, fn) == (225, 255, 0), arm)
        require((fp, edges) == ((330, 32) if arm == "wf-reset" else (30, 15)), arm)
        print(f"Handoffs {arm}: {fp} extra pairs, {edges} extra edges, {fn} missed pairs")
    hot = {r["mode"]: (r["positive"], r["fp"], r["fn"]) for r in reads
           if r["workload"] == "hot" and r["backend"] == "t1"}
    require(hot == {"online": (247486, 741890, 0), "replay": (247486, 66, 0)}, "contention")
    print("Contention (reads, FP, FN):", hot)
    for m in (4, 8, 16, 32):
        spill = min(r["k"] for r in result["capacity"] if r["backend"] == f"t1-m{m}" and r["overflow"])
        require(spill == m+1, f"capacity {m}")
    for r in result["timing"]:
        if r["workload"] == "read4k":
            print(f"Cached read {r['backend']}: {r['change_pct']:+.1f}%")
    delayed = [r for r in result["retention"] if r["mode"] == "batch" and r["config"] == "reads"]
    require(sum(r["complete"] for r in delayed) == 64 and all(r["answers"] == 64 for r in delayed),
            "deferred collection")
    require(len(result["binary_comparison"]) == 18 and len(result["file_comparison"]) == 16,
            "handoff comparisons")
    for r in rows("size"):
        total = sum(int(r[f]) for f in ("adapter_loc", "shared_engine_loc", "shared_headers_loc", "patch_added_loc"))
        print(f"Kernel lines {r['backend']}: {total}")
    require(sum(int(r["paired_events"]) for r in rows("portability")) == 284159, "preflights")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write recalculated tables to a directory")
    args = parser.parse_args()
    verify()
    reports = {fn.__name__: list(fn()) for fn in (suppliers, capacity, timing, export_cost, retention,
                                                       binary_comparison, file_comparison)}
    check_results(reports)
    if args.output:
        args.output.mkdir(exist_ok=True, parents=True)
        for name, data in reports.items():
            with (args.output / (name + ".csv")).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0]))
                w.writeheader()
                w.writerows(data)


if __name__ == "__main__":
    main()
