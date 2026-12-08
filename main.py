"""Entry point for launching the GUI or running batch simulation experiments."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from traffic_sim.gui import launch_gui
from traffic_sim.scenarios import run_all_scenarios, run_volume_sweep
from traffic_sim.visualization import VisualizationModule


def run_experiments(output_dir: Path, simulation_time: float = 600.0) -> None:
    """Run all Chapter 3 scenarios and volume sweeps, saving summary CSVs and charts."""
    output_dir.mkdir(parents=True, exist_ok=True)
    scenario_results = run_all_scenarios(simulation_time=simulation_time)
    sweep_results = run_volume_sweep(simulation_time=simulation_time)

    rows = []
    for res in scenario_results:
        m = res.metrics
        rows.append(
            {
                "Scenario": m.scenario_name,
                "Control Mode": m.control_mode.value.capitalize(),
                "Arrivals": m.total_arrivals,
                "Processed": m.total_processed,
                "Blocked": m.total_blocked,
                "Avg Waiting Time (s)": round(m.average_waiting_time_s, 2),
                "Max Waiting Time (s)": round(m.max_waiting_time_s, 2),
                "Avg Queue Length (veh)": round(m.average_queue_length, 2),
                "Max Queue Length (veh)": m.max_queue_length,
                "Throughput (veh/min)": round(m.throughput_veh_per_min, 2),
                "Traffic Density (veh/km)": round(m.average_density_veh_per_km, 2),
                "Avg Speed (km/h)": round(m.average_speed_kmh, 2),
                "Congestion Level": m.congestion_level,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(output_dir / "scenario_summary.csv", index=False)
    chart_paths = VisualizationModule.save_all_report_charts(
        scenario_results, sweep_results, output_dir
    )

    print("Scenario Results:")
    print(df.to_string(index=False))
    print("\nSaved charts:")
    for name, path in chart_paths.items():
        print(f"  {name}: {path}")


def main() -> None:
    """Parse CLI arguments and launch either GUI or batch experiment runner."""
    parser = argparse.ArgumentParser(
        description="Adaptive Traffic Flow Modeling and Simulation System"
    )
    parser.add_argument(
        "--run-experiments",
        action="store_true",
        help="Run all scenarios and volume sweeps without opening the GUI.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory to store exported CSVs and charts.",
    )
    parser.add_argument(
        "--sim-time",
        type=float,
        default=600.0,
        help="Simulation duration in seconds (default: 600).",
    )
    args = parser.parse_args()

    if args.run_experiments:
        run_experiments(args.output_dir, simulation_time=args.sim_time)
    else:
        launch_gui()


if __name__ == "__main__":
    main()
