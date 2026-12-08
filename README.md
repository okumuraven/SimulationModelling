# Adaptive Traffic Flow Modeling and Simulation System

**Taita Taveta University — Department of Informatics and Computing**  
Simulation and Modeling Project: a discrete-event Python simulation system and interactive Tkinter desktop application for modeling urban four-way intersections and comparing **Fixed** vs. **Adaptive** traffic-light control strategies.

![Interactive Tkinter GUI](outputs/gui_screenshot_animation.png)

---

## Features

- **Discrete-Event Engine (`SimPy`)**: Models Poisson vehicle arrivals (`North`, `South`, `East`, `West`), multi-lane saturation discharge (`2.0 s / num_lanes`), FIFO queues, and road-capacity limits.
- **Fixed vs. Adaptive Signal Control**:
  - **Fixed Mode**: Alternates North–South (`NS`) and East–West (`EW`) phases on fixed Green/Yellow/Red durations.
  - **Adaptive Mode**: Dynamically scales green duration (`10 s` to `60 s`) in proportion to live phase queue lengths and ends green early when the active queue clears while opposing traffic waits.
- **Interactive Tkinter GUI**: Configure arrival rates (uniform or per-approach), lanes, signal timings, capacity, and duration; play back intersection animations; inspect KPI cards; view Matplotlib charts; and export CSV/PNG results.
- **Automated Experiments & Documentation**: Runs all 5 Chapter 3 scenarios plus traffic-volume sweeps, exports charts, and builds `DOCUMENTATION.docx`.

---

## How to Run

### Prerequisites
- **Python 3.10+** (tested on Python 3.13)
- **Tkinter** (included with standard Python on Windows/macOS; on Debian/Ubuntu Linux install via `sudo apt install python3-tk` if missing)

### 1. Clone the Repository
```bash
git clone https://github.com/okumuraven/SimulationModelling.git
cd SimulationModelling
```

### 2. Create a Virtual Environment & Install Dependencies
On Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Launch the Interactive Desktop GUI
```bash
python main.py
```
Inside the GUI:
1. Choose a **Scenario Preset** (or enable **Custom per-approach rates**).
2. Select **Fixed Traffic Lights** or **Adaptive Traffic Lights**.
3. Click **Run Simulation**, **Compare Fixed vs. Adaptive**, or **Run All 5 Scenarios**.
4. Use **Play / Pause / Reset** on the **Intersection Animation** tab, or switch to **Performance Metrics**, **Charts & Graphs**, and **Scenario Comparison**.

### 4. Run Batch Experiments & Generate Charts (CLI)
To run all five scenarios and arrival-volume sweeps headlessly and save `scenario_summary.csv` plus 6 PNG figures to `outputs/`:
```bash
python main.py --run-experiments --output-dir outputs --sim-time 600
```

### 5. Run Automated Tests
```bash
pytest -v
```

### 6. (Optional) Rebuild `DOCUMENTATION.docx`
After modifying parameters or regenerating `outputs/`:
```bash
python scripts/build_documentation.py
```

---

## Project Structure

```text
SimulationModelling/
├── main.py                         # CLI & GUI entry point
├── requirements.txt                # Python dependencies
├── pyproject.toml                  # Project & pytest configuration
├── DOCUMENTATION.docx              # Complete project report with tables, charts & screenshots
├── scripts/
│   └── build_documentation.py      # Reproducible Word documentation builder
├── traffic_sim/
│   ├── models.py                   # Configurations, enums, vehicle & metric dataclasses
│   ├── vehicle_generator.py        # Poisson vehicle arrival process
│   ├── queue_manager.py            # Per-approach FIFO queues & capacity limits
│   ├── traffic_light.py            # Fixed & adaptive 2-phase signal controller
│   ├── engine.py                   # SimPy discrete-event simulation engine
│   ├── data_collector.py           # 1-second telemetry & speed-density sampler
│   ├── analysis.py                 # KPI calculation & DataFrame conversion
│   ├── scenarios.py                # Chapter 3 scenarios (1–5) & volume sweep
│   ├── visualization.py            # Matplotlib chart generators
│   └── gui.py                      # Tkinter desktop application
├── tests/
│   └── test_simulation.py          # 9 pytest verification tests (Chapter 5 Table 5.1)
└── outputs/                        # Generated CSV summaries, charts & GUI screenshots
```

---

## Sample Experimental Results (600 s Simulation)

| Scenario | Control Mode | Processed / Arrivals | Avg Wait (s) | Avg Queue (veh) | Max Queue (veh) | Throughput (veh/min) | Congestion Level |
|---|---|---:|---:|---:|---:|---:|---|
| Scenario 1: Low Traffic | Fixed | 163 / 164 | 13.59 | 3.84 | 12 | 16.3 | Low |
| Scenario 2: Medium Traffic | Fixed | 362 / 369 | 14.49 | 9.19 | 21 | 36.2 | Low |
| Scenario 3: High Traffic | Fixed | 688 / 709 | 16.95 | 20.55 | 37 | 68.8 | Moderate |
| Scenario 4: Fixed Traffic Lights (Asymmetric) | Fixed | 456 / 481 | 16.09 | 13.20 | 36 | 45.6 | Moderate |
| Scenario 5: Adaptive Traffic Lights (Asymmetric) | Adaptive | 474 / 481 | **8.23** | **6.92** | **21** | **47.4** | **Low** |

Under asymmetric peak traffic (`North = 22`, `South = 20`, `East = 4`, `West = 4` veh/min), Adaptive Control reduced average waiting time by **48.9%** and maximum queue length by **41.7%**.

---

## Project Team

| Name | Registration Number |
|---|---|
| Okumu Joseph | IC211-0889/2023 |
| Peter Misik | IC211-0915/2023 |
| Omar Brian | IC211-0819/2023 |
| Lagat Rodgers | IC211-0918/2023 |
| Nancy Aduda | IC211-0921/2023 |
