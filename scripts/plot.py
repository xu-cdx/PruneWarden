"""Draw the capacity and handoff comparisons. Requires Matplotlib."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reproduce import capacity, suppliers, verify

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path("results"))
args = parser.parse_args()
verify()
args.output.mkdir(parents=True, exist_ok=True)
fig, (left, right) = plt.subplots(1, 2, figsize=(10, 3.9), layout="constrained")
curves = list(capacity())
for name, label, style, color in (
    ("t1-m4", "M = 4", "o-", "#a0440b"),
    ("t1-m8", "M = 8", "s-", "#d98700"),
    ("t1-m16", "M = 16", "^-", "#00776d"),
    ("t1-m32", "M = 32", "D-", "#344878"),
    ("t2", "Both trees", "--", "#20252c"),
):
    points = sorted((r["k"], 100*r["precision"]) for r in curves if r["backend"] == name)
    if name == "t2":
        other = sorted((r["k"], 100*r["precision"]) for r in curves if r["backend"] == "t3")
        if points != other:
            raise ValueError("tree series differ")
    left.plot(*zip(*points), style, color=color, ms=4, label=label)
left.set_xscale("log", base=2)
left.set_xticks([4, 8, 16, 32, 64, 128, 256], ["4", "8", "16", "32", "64", "128", "256"])
left.set(xlabel="Live extents", ylabel="Precision (%)", ylim=(0, 105), title="E2  Fragmentation")
left.legend(loc="lower left", fontsize=8, frameon=False)
values = list(suppliers())
cases = ["append", "artifact", "pages", "sqlite"]
def fp(arm):
    return [next(r["fp"] for r in values if r["backend"] == arm and r["workload"] == case
                 and r["mode"] == "online") for case in cases]
if not fp("t1") == fp("t2") == fp("t3"):
    raise ValueError("range counts differ")
for delta, arm, label, color in ((-.19, "wf-reset", "WF-reset", "#52617e"), (.19, "t1", "Each range backend", "#00776d")):
    bars = right.bar([i+delta for i in range(4)], fp(arm), .37, label=label, color=color)
    right.bar_label(bars, padding=2)
right.set_xticks(range(4), ["Report", "Revision", "Pages", "SQLite"])
right.set(ylabel="False read–supplier pairs", title="E3  File handoffs", ylim=(0, 175))
right.legend(loc="upper left", fontsize=8, frameon=False)
for ax in (left, right):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.18)
    ax.set_axisbelow(True)
fig.savefig(args.output / "comparisons.pdf", metadata={"CreationDate": None})
