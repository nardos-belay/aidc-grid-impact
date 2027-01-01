"""Step 1: steady-state impact of an AI data center load on the IEEE 39-bus system.

For each existing load bus, add a data center of growing size, solve an AC power
flow, and record the lowest bus voltage and the highest branch loading.

Assumptions (change them and see what happens):
  * data center power factor is 0.98 lagging
  * generators share the extra load in proportion to their spare capacity
  * generator reactive power limits are enforced
  * limits: bus voltage >= 0.94 pu, line and transformer loading <= 100 %
  * all lines in service (no N-1 contingencies yet)
"""
from pathlib import Path
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandapower as pp
import pandapower.networks as nw
import pandas as pd

POWER_FACTOR = 0.98
V_MIN = 0.94
LOADING_MAX = 100.0
SIZES_MW = range(0, 1001, 50)
OUT = Path(__file__).parent / "results"


def solve(bus: int, size_mw: float) -> dict:
    """Add one data center at `bus` and solve the AC power flow."""
    net = nw.case39()
    headroom = (net.gen.max_p_mw - net.gen.p_mw).clip(lower=0)
    if size_mw > headroom.sum():
        raise ValueError("data center is larger than the spare generation")
    net.gen["p_mw"] += size_mw * headroom / headroom.sum()
    q_mvar = size_mw * math.tan(math.acos(POWER_FACTOR))
    pp.create_load(net, bus, p_mw=size_mw, q_mvar=q_mvar, name="AI data center")
    row = {"bus": bus + 1, "size_mw": size_mw}  # +1 gives the usual IEEE bus number
    try:
        pp.runpp(net, enforce_q_lims=True)
    except pp.LoadflowNotConverged:
        return {**row, "converged": False}
    return {
        **row,
        "converged": True,
        "v_dc_bus": net.res_bus.vm_pu.at[bus],
        "v_min": net.res_bus.vm_pu.min(),
        "max_line_loading": net.res_line.loading_percent.max(),
        "max_trafo_loading": net.res_trafo.loading_percent.max(),
        "losses_mw": net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum(),
    }


def main() -> None:
    OUT.mkdir(exist_ok=True)
    buses = sorted(nw.case39().load.bus.unique())
    df = pd.DataFrame([solve(b, s) for b in buses for s in SIZES_MW])
    df["ok"] = (
        df.converged
        & (df.v_min >= V_MIN)
        & (df.max_line_loading <= LOADING_MAX)
        & (df.max_trafo_loading <= LOADING_MAX)
    )
    df.to_csv(OUT / "sweep.csv", index=False)

    # Largest tested size reached before the first violation at each bus
    def hosting(g):
        bad = g.loc[~g.ok, "size_mw"]
        return g.size_mw.max() if bad.empty else bad.min() - 50

    cap = df.groupby("bus")[["size_mw", "ok"]].apply(hosting).sort_values()
    cap.rename("hosting_mw").to_csv(OUT / "hosting.csv")
    print(cap.to_string())

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(cap.index.astype(str), cap.values, color="#004C99")
    ax.set(xlabel="Bus with the data center", ylabel="Largest size without violation (MW)",
           title="IEEE 39-bus: data center size before a limit is reached")
    fig.tight_layout()
    fig.savefig(OUT / "hosting.png", dpi=150)


if __name__ == "__main__":
    main()
