"""Visualization module generating Matplotlib figures for simulation analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from .analysis import AnalysisModule
from .models import ControlMode, SimulationResult

# Consistent academic palette
COLOR_ARRIVALS = "#1f77b4"
COLOR_PROCESSED = "#2ca02c"
COLOR_FIXED = "#d62728"
COLOR_ADAPTIVE = "#1b7837"
APPROACH_COLORS = {
    "north_queue": "#1f77b4",
    "south_queue": "#ff7f0e",
    "east_queue": "#2ca02c",
    "west_queue": "#9467bd",
}


class VisualizationModule:
    """Builds and saves charts required by Chapter 5 Section 5.2."""

    @staticmethod
    def _style_axis(ax: plt.Axes, title: str, xlabel: str, ylabel: str) -> None:
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
        ax.set_xlabel(xlabel, fontsize=9.5)
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    @classmethod
    def plot_vehicle_count_vs_time(cls, result: SimulationResult) -> Figure:
        """Plot cumulative arrivals and processed vehicles against simulation time."""
        df = AnalysisModule.samples_to_dataframe(result.samples)
        fig = Figure(figsize=(7.5, 4.2), dpi=130)
        ax = fig.add_subplot(111)
        ax.plot(
            df["time_s"],
            df["cumulative_arrivals"],
            label="Cumulative Arrivals",
            color=COLOR_ARRIVALS,
            linewidth=2.0,
        )
        ax.plot(
            df["time_s"],
            df["cumulative_processed"],
            label="Vehicles Processed (Throughput)",
            color=COLOR_PROCESSED,
            linewidth=2.0,
        )
        ax.fill_between(
            df["time_s"],
            df["cumulative_processed"],
            df["cumulative_arrivals"],
            color="#ff9896",
            alpha=0.28,
            label="Vehicles Queued in System",
        )
        cls._style_axis(
            ax,
            f"Vehicle Count vs. Time ({result.config.scenario_name})",
            "Simulation Time (s)",
            "Cumulative Vehicle Count",
        )
        ax.legend(frameon=True, fontsize=8.5)
        fig.tight_layout()
        return fig

    @classmethod
    def plot_queue_length_vs_time(cls, result: SimulationResult) -> Figure:
        """Plot per-approach queue lengths against simulation time."""
        df = AnalysisModule.samples_to_dataframe(result.samples)
        fig = Figure(figsize=(7.5, 4.2), dpi=130)
        ax = fig.add_subplot(111)
        labels = {
            "north_queue": "North",
            "south_queue": "South",
            "east_queue": "East",
            "west_queue": "West",
        }
        for col, label in labels.items():
            ax.plot(
                df["time_s"],
                df[col],
                label=label,
                color=APPROACH_COLORS[col],
                linewidth=1.6,
            )
        cls._style_axis(
            ax,
            f"Queue Length per Approach vs. Time ({result.config.scenario_name})",
            "Simulation Time (s)",
            "Queue Length (vehicles)",
        )
        ax.legend(frameon=True, ncol=2, fontsize=8.5)
        fig.tight_layout()
        return fig

    @classmethod
    def plot_fixed_vs_adaptive_queue(
        cls,
        fixed_result: SimulationResult,
        adaptive_result: SimulationResult,
    ) -> Figure:
        """Compare total queue length over time between Fixed and Adaptive control."""
        df_f = AnalysisModule.samples_to_dataframe(fixed_result.samples)
        df_a = AnalysisModule.samples_to_dataframe(adaptive_result.samples)
        fig = Figure(figsize=(7.8, 4.3), dpi=130)
        ax = fig.add_subplot(111)
        ax.plot(
            df_f["time_s"],
            df_f["total_queue_length"],
            label=f"Fixed Timing (Avg={fixed_result.metrics.average_queue_length:.1f} veh)",
            color=COLOR_FIXED,
            linewidth=2.0,
        )
        ax.plot(
            df_a["time_s"],
            df_a["total_queue_length"],
            label=f"Adaptive Control (Avg={adaptive_result.metrics.average_queue_length:.1f} veh)",
            color=COLOR_ADAPTIVE,
            linewidth=2.0,
        )
        cls._style_axis(
            ax,
            "Total Queue Length: Fixed Timing vs. Adaptive Control",
            "Simulation Time (s)",
            "Total Queued Vehicles (All Approaches)",
        )
        ax.legend(frameon=True, fontsize=8.5)
        fig.tight_layout()
        return fig

    @classmethod
    def plot_density_vs_time(
        cls,
        fixed_result: SimulationResult,
        adaptive_result: SimulationResult | None = None,
    ) -> Figure:
        """Plot average traffic density vs. time (optionally comparing Fixed vs. Adaptive)."""
        df_f = AnalysisModule.samples_to_dataframe(fixed_result.samples)
        fig = Figure(figsize=(7.5, 4.2), dpi=130)
        ax = fig.add_subplot(111)
        if adaptive_result is not None:
            df_a = AnalysisModule.samples_to_dataframe(adaptive_result.samples)
            ax.plot(
                df_f["time_s"],
                df_f["traffic_density_veh_per_km"],
                label="Fixed Timing",
                color=COLOR_FIXED,
                linewidth=1.8,
            )
            ax.plot(
                df_a["time_s"],
                df_a["traffic_density_veh_per_km"],
                label="Adaptive Control",
                color=COLOR_ADAPTIVE,
                linewidth=1.8,
            )
            title = "Traffic Density vs. Time (Fixed vs. Adaptive)"
        else:
            ax.plot(
                df_f["time_s"],
                df_f["traffic_density_veh_per_km"],
                label=fixed_result.config.scenario_name,
                color="#1f77b4",
                linewidth=1.8,
            )
            title = f"Traffic Density vs. Time ({fixed_result.config.scenario_name})"
        cls._style_axis(ax, title, "Simulation Time (s)", "Traffic Density (veh/km)")
        ax.legend(frameon=True, fontsize=8.5)
        fig.tight_layout()
        return fig

    @classmethod
    def plot_volume_metrics(
        cls,
        sweep_results: Dict[ControlMode, List[tuple[float, SimulationResult]]],
    ) -> tuple[Figure, Figure]:
        """Generate (waiting time vs volume) and (throughput vs volume) figures."""
        rates_f = [r * 4 for r, _ in sweep_results[ControlMode.FIXED]]
        wait_f = [res.metrics.average_waiting_time_s for _, res in sweep_results[ControlMode.FIXED]]
        tput_f = [res.metrics.throughput_veh_per_min for _, res in sweep_results[ControlMode.FIXED]]

        rates_a = [r * 4 for r, _ in sweep_results[ControlMode.ADAPTIVE]]
        wait_a = [res.metrics.average_waiting_time_s for _, res in sweep_results[ControlMode.ADAPTIVE]]
        tput_a = [res.metrics.throughput_veh_per_min for _, res in sweep_results[ControlMode.ADAPTIVE]]

        fig_wait = Figure(figsize=(7.5, 4.2), dpi=130)
        ax1 = fig_wait.add_subplot(111)
        ax1.plot(rates_f, wait_f, "o-", color=COLOR_FIXED, linewidth=2.0, label="Fixed Timing")
        ax1.plot(rates_a, wait_a, "s-", color=COLOR_ADAPTIVE, linewidth=2.0, label="Adaptive Control")
        cls._style_axis(
            ax1,
            "Average Waiting Time vs. Total Traffic Volume",
            "Total Arrival Volume (vehicles/min across 4 approaches)",
            "Average Waiting Time (s)",
        )
        ax1.legend(frameon=True, fontsize=8.5)
        fig_wait.tight_layout()

        fig_tput = Figure(figsize=(7.5, 4.2), dpi=130)
        ax2 = fig_tput.add_subplot(111)
        ax2.plot(rates_f, tput_f, "o-", color=COLOR_FIXED, linewidth=2.0, label="Fixed Timing")
        ax2.plot(rates_a, tput_a, "s-", color=COLOR_ADAPTIVE, linewidth=2.0, label="Adaptive Control")
        cls._style_axis(
            ax2,
            "Intersection Throughput vs. Total Traffic Volume",
            "Total Arrival Volume (vehicles/min across 4 approaches)",
            "Throughput (vehicles/min)",
        )
        ax2.legend(frameon=True, fontsize=8.5)
        fig_tput.tight_layout()

        return fig_wait, fig_tput

    @classmethod
    def plot_scenario_comparison(cls, results: List[SimulationResult]) -> Figure:
        """Generate a grouped bar summary comparing waiting time and throughput across scenarios."""
        names = [r.metrics.scenario_name.replace("Scenario ", "S") for r in results]
        waits = [r.metrics.average_waiting_time_s for r in results]
        throughputs = [r.metrics.throughput_veh_per_min for r in results]
        x = np.arange(len(names))

        fig = Figure(figsize=(8.6, 4.5), dpi=130)
        ax1 = fig.add_subplot(121)
        bars1 = ax1.bar(x, waits, color=["#4c72b0", "#dd8452", "#c44e52", "#d62728", "#1b7837"])
        ax1.set_xticks(x)
        ax1.set_xticklabels(names, rotation=20, ha="right", fontsize=8)
        cls._style_axis(ax1, "Avg Waiting Time by Scenario", "Scenario", "Wait Time (s)")
        for bar in bars1:
            h = bar.get_height()
            ax1.annotate(f"{h:.1f}", (bar.get_x() + bar.get_width() / 2, h),
                         ha="center", va="bottom", fontsize=7.5)

        ax2 = fig.add_subplot(122)
        bars2 = ax2.bar(x, throughputs, color=["#4c72b0", "#dd8452", "#c44e52", "#d62728", "#1b7837"])
        ax2.set_xticks(x)
        ax2.set_xticklabels(names, rotation=20, ha="right", fontsize=8)
        cls._style_axis(ax2, "Throughput by Scenario", "Scenario", "Throughput (veh/min)")
        for bar in bars2:
            h = bar.get_height()
            ax2.annotate(f"{h:.1f}", (bar.get_x() + bar.get_width() / 2, h),
                         ha="center", va="bottom", fontsize=7.5)

        fig.tight_layout()
        return fig

    @classmethod
    def save_all_report_charts(
        cls,
        scenario_results: List[SimulationResult],
        sweep_results: Dict[ControlMode, List[tuple[float, SimulationResult]]],
        output_dir: str | Path,
    ) -> Dict[str, Path]:
        """Generate and save all Chapter 5 charts to output_dir, returning file paths."""
        matplotlib.use("Agg", force=False)
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)

        # Scenario 4 = Fixed asymmetric, Scenario 5 = Adaptive asymmetric
        fixed_asym = scenario_results[3]
        adaptive_asym = scenario_results[4]
        high_traffic = scenario_results[2]

        fig_count = cls.plot_vehicle_count_vs_time(high_traffic)
        fig_queue = cls.plot_fixed_vs_adaptive_queue(fixed_asym, adaptive_asym)
        fig_wait, fig_tput = cls.plot_volume_metrics(sweep_results)
        fig_density = cls.plot_density_vs_time(fixed_asym, adaptive_asym)
        fig_compare = cls.plot_scenario_comparison(scenario_results)

        paths = {
            "vehicle_count_vs_time": out / "fig1_vehicle_count_vs_time.png",
            "queue_length_vs_time": out / "fig2_queue_length_fixed_vs_adaptive.png",
            "waiting_time_vs_volume": out / "fig3_waiting_time_vs_volume.png",
            "throughput_vs_volume": out / "fig4_throughput_vs_volume.png",
            "density_vs_time": out / "fig5_density_vs_time.png",
            "scenario_comparison": out / "fig6_scenario_comparison.png",
        }
        figures = {
            "vehicle_count_vs_time": fig_count,
            "queue_length_vs_time": fig_queue,
            "waiting_time_vs_volume": fig_wait,
            "throughput_vs_volume": fig_tput,
            "density_vs_time": fig_density,
            "scenario_comparison": fig_compare,
        }
        for key, fig in figures.items():
            fig.savefig(paths[key], dpi=150, bbox_inches="tight")
            plt.close(fig)

        return paths
