# AI data centers on the power grid: IEEE 39-bus study

How large can an AI data center be before it causes a voltage or loading problem, and how does the answer change with its location?

## Status
- [x] Step 1: AC power flow sweep of data center size and location (`step1_power_flow.py`)
- [ ] Step 2: transient response to fast data center power ramps, with and without storage
- [ ] Step 3: unit commitment with a data center load
- [ ] Step 4: learned warm starts for the unit commitment solver, with feasibility checks

## Run
```
pip install -r requirements.txt
python step1_power_flow.py
```
Results go to `results/`: `sweep.csv`, `hosting.csv` and `hosting.png`.

## Assumptions and limits
- 0.98 lagging power factor; sizes tested in 50 MW steps up to 1000 MW
- Generators share the added load in proportion to spare capacity. A different dispatch gives different results.
- All lines in service. N-1 contingencies would lower these numbers.
- Static test case, not a real network. Results are not a siting recommendation.
