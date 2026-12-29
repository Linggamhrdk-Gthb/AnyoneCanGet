# Engine-in-the-loop simulation (software only)
Textbook **0D full-flow staged-combustion station model** plus a **1D isentropic de Laval nozzle**. It is not engine design, CAD, or firing hardware. Chamber pressure, temperatures, mixture split, and injector Δp are **inputs you can edit** at the top of `engine_sim.py`.
## Setup
```bash
python -m pip install -r requirements.txt
```
## Run
```bash
python engine_sim.py
```
Figures are written next to the script:
- `cycle_schematic.png` — component graph with p and T at each node
- `station_table.png` — same stations as a table
- `nozzle_flow.png` — radius, Mach, p/p0, T/T0 vs axial station
The terminal also prints the station table and nozzle-exit Mach, p, and T.
## What the model does
**Cycle (0D nodes):** fuel/ox tanks → pumps → fuel-rich and ox-rich preburners → turbines sized so shaft power matches the pumps → lumped regen heat pickup (energy only) → lumped injector pressure drop (not orifices) → main chamber → nozzle inlet stagnation.
**Nozzle (1D):** cosine chamber–throat–bell area profile, area–Mach relation (subsonic before the throat, supersonic after), isentropic p/p0 and T/T0.
Change the constants at the top of `engine_sim.py` (`P_MCC`, `T_MCC`, mass flows, pump discharges, `EXPANSION_RATIO`, …) and re-run. Do not treat those numbers as a real engine.
