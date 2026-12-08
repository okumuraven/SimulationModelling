"""Tkinter desktop GUI for the Adaptive Traffic Flow Modeling and Simulation System."""

from __future__ import annotations

import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from .analysis import AnalysisModule
from .engine import SimulationEngine
from .models import (
    Approach,
    ControlMode,
    SignalState,
    SimulationConfig,
    SimulationResult,
    TimeSeriesSample,
)
from .scenarios import build_default_scenarios, run_all_scenarios
from .visualization import VisualizationModule

SIGNAL_HEX = {
    SignalState.GREEN: "#2ecc71",
    SignalState.YELLOW: "#f1c40f",
    SignalState.RED: "#e74c3c",
}


class TrafficSimulationApp:
    """Interactive Tkinter application for configuring, running, and visualizing traffic simulations."""

    def __init__(self, root: tk.Tk) -> None:
        """Build the application window, parameter controls, and output tabs."""
        self.root = root
        self.root.title("Adaptive Traffic Flow Modeling and Simulation System")
        self.root.geometry("1240x830")
        self.root.minsize(1060, 760)

        self.scenarios = build_default_scenarios()
        self.current_result: SimulationResult | None = None
        self.comparison_pair: tuple[SimulationResult, SimulationResult] | None = None
        self.all_scenario_results: List[SimulationResult] = []
        self.playback_index = 0
        self.is_playing = False
        self._after_id: str | None = None
        self._chart_canvas: FigureCanvasTkAgg | None = None

        self._configure_styles()
        self._init_variables()
        self._build_layout()

        # Run initial adaptive scenario so the UI starts populated with live data.
        self.on_scenario_selected()
        self.run_single_simulation()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Header.TLabel", font=("DejaVu Sans", 12, "bold"))
        style.configure("SubHeader.TLabel", font=("DejaVu Sans", 10, "bold"))
        style.configure("KPIValue.TLabel", font=("DejaVu Sans", 14, "bold"), foreground="#1b4f72")
        style.configure("KPILabel.TLabel", font=("DejaVu Sans", 9), foreground="#555555")
        style.configure("Accent.TButton", font=("DejaVu Sans", 10, "bold"))

    def _init_variables(self) -> None:
        self.var_scenario = tk.StringVar(value="Scenario 5: Adaptive Traffic Lights")
        self.var_control_mode = tk.StringVar(value=ControlMode.ADAPTIVE.value)
        self.var_uniform_rate = tk.StringVar(value="10.0")
        self.var_asymmetric = tk.BooleanVar(value=True)
        self.var_north_rate = tk.StringVar(value="22.0")
        self.var_south_rate = tk.StringVar(value="20.0")
        self.var_east_rate = tk.StringVar(value="4.0")
        self.var_west_rate = tk.StringVar(value="4.0")
        self.var_lanes = tk.StringVar(value="2")
        self.var_green = tk.StringVar(value="30.0")
        self.var_yellow = tk.StringVar(value="3.0")
        self.var_red = tk.StringVar(value="33.0")
        self.var_sim_time = tk.StringVar(value="600.0")
        self.var_capacity = tk.StringVar(value="60")
        self.var_chart_type = tk.StringVar(value="Queue Length vs Time (Fixed vs Adaptive)")
        self.var_status = tk.StringVar(value="Ready.")
        self.var_playback_info = tk.StringVar(value="t = 0.0 s")

    def _build_layout(self) -> None:
        main_pane = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        left_frame = ttk.Frame(main_pane, width=320, padding=8)
        right_frame = ttk.Frame(main_pane, padding=4)
        main_pane.add(left_frame, weight=0)
        main_pane.add(right_frame, weight=1)

        self._build_controls_panel(left_frame)
        self._build_results_notebook(right_frame)

        status_bar = ttk.Label(
            self.root,
            textvariable=self.var_status,
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(8, 3),
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _build_controls_panel(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Simulation Controls", style="Header.TLabel").pack(
            anchor=tk.W, pady=(0, 8)
        )

        # Scenario selector
        scen_frame = ttk.LabelFrame(parent, text="Scenario Preset", padding=6)
        scen_frame.pack(fill=tk.X, pady=(0, 6))
        scen_combo = ttk.Combobox(
            scen_frame,
            textvariable=self.var_scenario,
            values=list(self.scenarios.keys()) + ["Custom"],
            state="readonly",
        )
        scen_combo.pack(fill=tk.X)
        scen_combo.bind("<<ComboboxSelected>>", lambda _e: self.on_scenario_selected())

        # Control mode
        mode_frame = ttk.LabelFrame(parent, text="Signal Control Strategy", padding=6)
        mode_frame.pack(fill=tk.X, pady=(0, 6))
        ttk.Radiobutton(
            mode_frame,
            text="Fixed Traffic Lights",
            variable=self.var_control_mode,
            value=ControlMode.FIXED.value,
        ).pack(anchor=tk.W)
        ttk.Radiobutton(
            mode_frame,
            text="Adaptive Traffic Lights",
            variable=self.var_control_mode,
            value=ControlMode.ADAPTIVE.value,
        ).pack(anchor=tk.W)

        # Arrival rates
        arr_frame = ttk.LabelFrame(parent, text="Arrival Rates (vehicles/min)", padding=6)
        arr_frame.pack(fill=tk.X, pady=(0, 6))

        row0 = ttk.Frame(arr_frame)
        row0.pack(fill=tk.X, pady=2)
        ttk.Label(row0, text="Default Rate:").pack(side=tk.LEFT)
        ttk.Entry(row0, textvariable=self.var_uniform_rate, width=8).pack(side=tk.RIGHT)

        ttk.Checkbutton(
            arr_frame,
            text="Custom per-approach rates",
            variable=self.var_asymmetric,
            command=self._toggle_approach_entries,
        ).pack(anchor=tk.W, pady=(4, 2))

        grid = ttk.Frame(arr_frame)
        grid.pack(fill=tk.X)
        self.approach_entries: List[ttk.Entry] = []
        for idx, (label, var) in enumerate(
            [
                ("North:", self.var_north_rate),
                ("South:", self.var_south_rate),
                ("East:", self.var_east_rate),
                ("West:", self.var_west_rate),
            ]
        ):
            r, c = divmod(idx, 2)
            ttk.Label(grid, text=label).grid(row=r, column=c * 2, sticky=tk.W, padx=(2, 4), pady=2)
            ent = ttk.Entry(grid, textvariable=var, width=6)
            ent.grid(row=r, column=c * 2 + 1, sticky=tk.E, padx=(0, 8), pady=2)
            self.approach_entries.append(ent)
        self._toggle_approach_entries()

        # Road and timing parameters
        param_frame = ttk.LabelFrame(parent, text="Intersection & Timing", padding=6)
        param_frame.pack(fill=tk.X, pady=(0, 8))
        fields = [
            ("Number of Lanes:", self.var_lanes),
            ("Green Duration (s):", self.var_green),
            ("Yellow Duration (s):", self.var_yellow),
            ("Red Duration (s):", self.var_red),
            ("Simulation Time (s):", self.var_sim_time),
            ("Road Capacity (veh):", self.var_capacity),
        ]
        for row_idx, (label, var) in enumerate(fields):
            ttk.Label(param_frame, text=label).grid(row=row_idx, column=0, sticky=tk.W, pady=2)
            ttk.Entry(param_frame, textvariable=var, width=9).grid(
                row=row_idx, column=1, sticky=tk.E, pady=2
            )
        param_frame.columnconfigure(0, weight=1)

        # Action buttons
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, pady=4)
        ttk.Button(
            btn_frame,
            text="Run Simulation",
            style="Accent.TButton",
            command=self.run_single_simulation,
        ).pack(fill=tk.X, pady=2)
        ttk.Button(
            btn_frame,
            text="Compare Fixed vs. Adaptive",
            command=self.run_fixed_vs_adaptive,
        ).pack(fill=tk.X, pady=2)
        ttk.Button(
            btn_frame,
            text="Run All 5 Scenarios",
            command=self.run_scenarios_comparison,
        ).pack(fill=tk.X, pady=2)
        ttk.Button(
            btn_frame,
            text="Export CSV & Charts...",
            command=self.export_outputs,
        ).pack(fill=tk.X, pady=2)

    def _toggle_approach_entries(self) -> None:
        state = tk.NORMAL if self.var_asymmetric.get() else tk.DISABLED
        for ent in self.approach_entries:
            ent.configure(state=state)

    def _build_results_notebook(self, parent: ttk.Frame) -> None:
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_sim = ttk.Frame(self.notebook, padding=6)
        self.tab_metrics = ttk.Frame(self.notebook, padding=8)
        self.tab_charts = ttk.Frame(self.notebook, padding=6)
        self.tab_scenarios = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.tab_sim, text="Intersection Animation")
        self.notebook.add(self.tab_metrics, text="Performance Metrics")
        self.notebook.add(self.tab_charts, text="Charts & Graphs")
        self.notebook.add(self.tab_scenarios, text="Scenario Comparison")

        self._build_animation_tab()
        self._build_metrics_tab()
        self._build_charts_tab()
        self._build_scenarios_tab()

    def _build_animation_tab(self) -> None:
        ctrl = ttk.Frame(self.tab_sim)
        ctrl.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(ctrl, text="Play", width=8, command=self.start_playback).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl, text="Pause", width=8, command=self.pause_playback).pack(side=tk.LEFT, padx=2)
        ttk.Button(ctrl, text="Reset", width=8, command=self.reset_playback).pack(side=tk.LEFT, padx=2)

        self.playback_scale = ttk.Scale(
            ctrl,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            command=self._on_slider_move,
        )
        self.playback_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        ttk.Label(ctrl, textvariable=self.var_playback_info, width=16).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(
            self.tab_sim,
            bg="#eef2f3",
            highlightthickness=1,
            highlightbackground="#b0bec5",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw_intersection())

    def _build_metrics_tab(self) -> None:
        ttk.Label(self.tab_metrics, text="System Performance Indicators", style="Header.TLabel").pack(
            anchor=tk.W, pady=(0, 8)
        )

        kpi_grid = ttk.Frame(self.tab_metrics)
        kpi_grid.pack(fill=tk.X, pady=(0, 12))

        self.kpi_vars: Dict[str, tk.StringVar] = {}
        kpis = [
            ("avg_wait", "Average Waiting Time"),
            ("avg_queue", "Average Queue Length"),
            ("max_queue", "Maximum Queue Length"),
            ("throughput", "Vehicle Throughput"),
            ("density", "Traffic Density"),
            ("speed", "Average Vehicle Speed"),
            ("processed", "Vehicles Processed"),
            ("congestion", "Congestion Level"),
        ]
        for idx, (key, title) in enumerate(kpis):
            r, c = divmod(idx, 4)
            card = ttk.Frame(kpi_grid, relief=tk.RIDGE, padding=10)
            card.grid(row=r, column=c, sticky=tk.NSEW, padx=4, pady=4)
            kpi_grid.columnconfigure(c, weight=1)
            var = tk.StringVar(value="--")
            self.kpi_vars[key] = var
            ttk.Label(card, text=title, style="KPILabel.TLabel").pack(anchor=tk.W)
            ttk.Label(card, textvariable=var, style="KPIValue.TLabel").pack(anchor=tk.W, pady=(4, 0))

        ttk.Label(self.tab_metrics, text="Approach Breakdown", style="SubHeader.TLabel").pack(
            anchor=tk.W, pady=(6, 4)
        )
        cols = (
            "approach",
            "arrivals",
            "processed",
            "blocked",
            "avg_wait",
            "avg_queue",
            "max_queue",
            "throughput",
        )
        self.approach_tree = ttk.Treeview(self.tab_metrics, columns=cols, show="headings", height=6)
        headings = {
            "approach": "Approach",
            "arrivals": "Arrivals",
            "processed": "Processed",
            "blocked": "Blocked",
            "avg_wait": "Avg Wait (s)",
            "avg_queue": "Avg Queue",
            "max_queue": "Max Queue",
            "throughput": "Throughput (/min)",
        }
        for col in cols:
            self.approach_tree.heading(col, text=headings[col])
            self.approach_tree.column(col, width=100, anchor=tk.CENTER)
        self.approach_tree.pack(fill=tk.BOTH, expand=True)

    def _build_charts_tab(self) -> None:
        top = ttk.Frame(self.tab_charts)
        top.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(top, text="Select Chart:").pack(side=tk.LEFT, padx=(0, 6))
        chart_combo = ttk.Combobox(
            top,
            textvariable=self.var_chart_type,
            state="readonly",
            width=42,
            values=[
                "Queue Length vs Time (Fixed vs Adaptive)",
                "Queue Length per Approach vs Time",
                "Vehicle Count vs Time",
                "Traffic Density vs Time",
                "Scenario Comparison (All 5 Scenarios)",
            ],
        )
        chart_combo.pack(side=tk.LEFT)
        chart_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_selected_chart())

        self.chart_container = ttk.Frame(self.tab_charts)
        self.chart_container.pack(fill=tk.BOTH, expand=True)

    def _build_scenarios_tab(self) -> None:
        ttk.Label(
            self.tab_scenarios,
            text="Predefined Scenarios (Chapter 3 Section 3.6)",
            style="Header.TLabel",
        ).pack(anchor=tk.W, pady=(0, 6))

        cols = (
            "scenario",
            "mode",
            "arrivals",
            "processed",
            "avg_wait",
            "avg_queue",
            "max_queue",
            "throughput",
            "density",
            "speed",
            "congestion",
        )
        self.scenario_tree = ttk.Treeview(
            self.tab_scenarios, columns=cols, show="headings", height=12
        )
        headers = {
            "scenario": "Scenario",
            "mode": "Control",
            "arrivals": "Arrivals",
            "processed": "Processed",
            "avg_wait": "Avg Wait (s)",
            "avg_queue": "Avg Queue",
            "max_queue": "Max Queue",
            "throughput": "Tput (/min)",
            "density": "Density (/km)",
            "speed": "Speed (km/h)",
            "congestion": "Congestion",
        }
        widths = {"scenario": 210, "mode": 75, "congestion": 85}
        for col in cols:
            self.scenario_tree.heading(col, text=headers[col])
            self.scenario_tree.column(col, width=widths.get(col, 80), anchor=tk.CENTER)
        self.scenario_tree.column("scenario", anchor=tk.W)
        self.scenario_tree.pack(fill=tk.BOTH, expand=True)

    def on_scenario_selected(self) -> None:
        name = self.var_scenario.get()
        if name not in self.scenarios:
            return
        cfg = self.scenarios[name]
        self.var_control_mode.set(cfg.control_mode.value)
        self.var_uniform_rate.set(f"{cfg.arrival_rate:.1f}")
        if cfg.approach_arrival_rates:
            self.var_asymmetric.set(True)
            self.var_north_rate.set(f"{cfg.get_arrival_rate(Approach.NORTH):.1f}")
            self.var_south_rate.set(f"{cfg.get_arrival_rate(Approach.SOUTH):.1f}")
            self.var_east_rate.set(f"{cfg.get_arrival_rate(Approach.EAST):.1f}")
            self.var_west_rate.set(f"{cfg.get_arrival_rate(Approach.WEST):.1f}")
        else:
            self.var_asymmetric.set(False)
            for v in (
                self.var_north_rate,
                self.var_south_rate,
                self.var_east_rate,
                self.var_west_rate,
            ):
                v.set(f"{cfg.arrival_rate:.1f}")
        self._toggle_approach_entries()
        self.var_lanes.set(str(cfg.num_lanes))
        self.var_green.set(f"{cfg.green_duration:.1f}")
        self.var_yellow.set(f"{cfg.yellow_duration:.1f}")
        self.var_red.set(f"{cfg.red_duration:.1f}")
        self.var_sim_time.set(f"{cfg.simulation_time:.1f}")
        self.var_capacity.set(str(cfg.road_capacity))

    def _read_config(self) -> SimulationConfig:
        approach_rates: Dict[Approach, float] = {}
        if self.var_asymmetric.get():
            approach_rates = {
                Approach.NORTH: float(self.var_north_rate.get()),
                Approach.SOUTH: float(self.var_south_rate.get()),
                Approach.EAST: float(self.var_east_rate.get()),
                Approach.WEST: float(self.var_west_rate.get()),
            }
        cfg = SimulationConfig(
            scenario_name=self.var_scenario.get(),
            arrival_rate=float(self.var_uniform_rate.get()),
            approach_arrival_rates=approach_rates,
            num_lanes=int(self.var_lanes.get()),
            green_duration=float(self.var_green.get()),
            yellow_duration=float(self.var_yellow.get()),
            red_duration=float(self.var_red.get()),
            simulation_time=float(self.var_sim_time.get()),
            road_capacity=int(self.var_capacity.get()),
            control_mode=ControlMode(self.var_control_mode.get()),
        )
        cfg.validate()
        return cfg

    def run_single_simulation(self) -> None:
        """Execute simulation with current UI parameters and update all views."""
        self.pause_playback()
        try:
            cfg = self._read_config()
            result = SimulationEngine(cfg).run()
        except Exception as exc:
            messagebox.showerror("Invalid Configuration", str(exc))
            return

        self.current_result = result
        # Also compute paired opposite mode so Fixed vs Adaptive chart stays current.
        other_mode = (
            ControlMode.FIXED if cfg.control_mode == ControlMode.ADAPTIVE else ControlMode.ADAPTIVE
        )
        other_cfg = replace(
            cfg,
            control_mode=other_mode,
            scenario_name=f"{cfg.scenario_name} ({other_mode.value})",
        )
        other_result = SimulationEngine(other_cfg).run()
        if cfg.control_mode == ControlMode.FIXED:
            self.comparison_pair = (result, other_result)
        else:
            self.comparison_pair = (other_result, result)

        self._update_metrics_view(result)
        self.playback_scale.configure(to=max(0, len(result.samples) - 1))
        self.playback_index = min(len(result.samples) - 1, 60)
        self.playback_scale.set(self.playback_index)
        self._draw_intersection()
        self._render_selected_chart()
        m = result.metrics
        self.var_status.set(
            f"Completed '{cfg.scenario_name}' [{cfg.control_mode.value.upper()}]: "
            f"Processed={m.total_processed}/{m.total_arrivals}, "
            f"Avg Wait={m.average_waiting_time_s:.1f}s, Congestion={m.congestion_level}"
        )

    def run_fixed_vs_adaptive(self) -> None:
        """Run both Fixed and Adaptive modes under current traffic settings and show comparison."""
        self.run_single_simulation()
        if self.comparison_pair is None:
            return
        fixed_res, adaptive_res = self.comparison_pair
        self.var_chart_type.set("Queue Length vs Time (Fixed vs Adaptive)")
        self._render_selected_chart()
        self.notebook.select(self.tab_charts)
        mf, ma = fixed_res.metrics, adaptive_res.metrics
        self.var_status.set(
            f"Fixed Wait={mf.average_waiting_time_s:.1f}s (MaxQ={mf.max_queue_length}) vs "
            f"Adaptive Wait={ma.average_waiting_time_s:.1f}s (MaxQ={ma.max_queue_length})"
        )

    def run_scenarios_comparison(self) -> None:
        """Execute all five Chapter 3 scenarios and populate the comparison table."""
        try:
            sim_time = float(self.var_sim_time.get())
        except ValueError:
            sim_time = 600.0
        self.all_scenario_results = run_all_scenarios(simulation_time=sim_time)
        for item in self.scenario_tree.get_children():
            self.scenario_tree.delete(item)
        for res in self.all_scenario_results:
            m = res.metrics
            self.scenario_tree.insert(
                "",
                tk.END,
                values=(
                    m.scenario_name,
                    m.control_mode.value.capitalize(),
                    m.total_arrivals,
                    m.total_processed,
                    f"{m.average_waiting_time_s:.2f}",
                    f"{m.average_queue_length:.2f}",
                    m.max_queue_length,
                    f"{m.throughput_veh_per_min:.2f}",
                    f"{m.average_density_veh_per_km:.2f}",
                    f"{m.average_speed_kmh:.2f}",
                    m.congestion_level,
                ),
            )
        self.notebook.select(self.tab_scenarios)
        self.var_status.set("Executed all 5 scenarios from Chapter 3.")

    def export_outputs(self) -> None:
        """Export current simulation time-series CSV and PNG charts to a chosen folder."""
        if self.current_result is None:
            messagebox.showinfo("No Data", "Run a simulation first.")
            return
        target = filedialog.askdirectory(title="Select Export Directory")
        if not target:
            return
        out = Path(target)
        df = AnalysisModule.samples_to_dataframe(self.current_result.samples)
        csv_path = out / "simulation_timeseries.csv"
        df.to_csv(csv_path, index=False)

        if self.comparison_pair is not None:
            fig_q = VisualizationModule.plot_fixed_vs_adaptive_queue(*self.comparison_pair)
            fig_q.savefig(out / "queue_fixed_vs_adaptive.png", dpi=150, bbox_inches="tight")
        fig_c = VisualizationModule.plot_vehicle_count_vs_time(self.current_result)
        fig_c.savefig(out / "vehicle_count_vs_time.png", dpi=150, bbox_inches="tight")
        self.var_status.set(f"Exported CSV and PNG charts to {out}")

    def _update_metrics_view(self, result: SimulationResult) -> None:
        m = result.metrics
        self.kpi_vars["avg_wait"].set(f"{m.average_waiting_time_s:.2f} s")
        self.kpi_vars["avg_queue"].set(f"{m.average_queue_length:.2f} veh")
        self.kpi_vars["max_queue"].set(f"{m.max_queue_length} veh")
        self.kpi_vars["throughput"].set(f"{m.throughput_veh_per_min:.2f} /min")
        self.kpi_vars["density"].set(f"{m.average_density_veh_per_km:.2f} /km")
        self.kpi_vars["speed"].set(f"{m.average_speed_kmh:.2f} km/h")
        self.kpi_vars["processed"].set(f"{m.total_processed} / {m.total_arrivals}")
        self.kpi_vars["congestion"].set(m.congestion_level)

        for item in self.approach_tree.get_children():
            self.approach_tree.delete(item)
        for app in Approach:
            am = m.approach_metrics[app]
            self.approach_tree.insert(
                "",
                tk.END,
                values=(
                    app.value,
                    am.arrivals,
                    am.processed,
                    am.blocked,
                    f"{am.average_waiting_time_s:.2f}",
                    f"{am.average_queue_length:.2f}",
                    am.max_queue_length,
                    f"{am.throughput_veh_per_min:.2f}",
                ),
            )

    def _render_selected_chart(self) -> None:
        if self.current_result is None:
            return
        choice = self.var_chart_type.get()
        if choice == "Queue Length vs Time (Fixed vs Adaptive)" and self.comparison_pair is not None:
            fig = VisualizationModule.plot_fixed_vs_adaptive_queue(*self.comparison_pair)
        elif choice == "Queue Length per Approach vs Time":
            fig = VisualizationModule.plot_queue_length_vs_time(self.current_result)
        elif choice == "Vehicle Count vs Time":
            fig = VisualizationModule.plot_vehicle_count_vs_time(self.current_result)
        elif choice == "Traffic Density vs Time":
            if self.comparison_pair is not None:
                fig = VisualizationModule.plot_density_vs_time(*self.comparison_pair)
            else:
                fig = VisualizationModule.plot_density_vs_time(self.current_result)
        else:
            if not self.all_scenario_results:
                self.all_scenario_results = run_all_scenarios(
                    simulation_time=self.current_result.config.simulation_time
                )
            fig = VisualizationModule.plot_scenario_comparison(self.all_scenario_results)

        if self._chart_canvas is not None:
            self._chart_canvas.get_tk_widget().destroy()
        self._chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
        self._chart_canvas.draw()
        self._chart_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _on_slider_move(self, val: str) -> None:
        if self.current_result is None or not self.current_result.samples:
            return
        idx = int(float(val))
        self.playback_index = max(0, min(idx, len(self.current_result.samples) - 1))
        self._draw_intersection()

    def start_playback(self) -> None:
        if self.current_result is None or not self.current_result.samples:
            return
        if self.playback_index >= len(self.current_result.samples) - 1:
            self.playback_index = 0
        self.is_playing = True
        self._tick_playback()

    def pause_playback(self) -> None:
        self.is_playing = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

    def reset_playback(self) -> None:
        self.pause_playback()
        self.playback_index = 0
        self.playback_scale.set(0)
        self._draw_intersection()

    def _tick_playback(self) -> None:
        if not self.is_playing or self.current_result is None:
            return
        if self.playback_index < len(self.current_result.samples) - 1:
            self.playback_index += 1
            self.playback_scale.set(self.playback_index)
            self._draw_intersection()
            self._after_id = self.root.after(80, self._tick_playback)
        else:
            self.is_playing = False

    def _draw_intersection(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 520)
        h = max(c.winfo_height(), 420)
        cx, cy = w / 2, h / 2
        road_half = 48

        # Draw grass quadrants and asphalt roads
        c.create_rectangle(0, 0, w, h, fill="#d9e6d0", outline="")
        c.create_rectangle(cx - road_half, 0, cx + road_half, h, fill="#3b3f46", outline="")
        c.create_rectangle(0, cy - road_half, w, cy + road_half, fill="#3b3f46", outline="")

        # Center dashed lane dividers
        c.create_line(cx, 0, cx, cy - road_half, fill="#f7dc6f", width=2, dash=(8, 6))
        c.create_line(cx, cy + road_half, cx, h, fill="#f7dc6f", width=2, dash=(8, 6))
        c.create_line(0, cy, cx - road_half, cy, fill="#f7dc6f", width=2, dash=(8, 6))
        c.create_line(cx + road_half, cy, w, cy, fill="#f7dc6f", width=2, dash=(8, 6))

        # Stop lines
        c.create_line(cx - road_half, cy - road_half, cx, cy - road_half, fill="white", width=3)
        c.create_line(cx, cy + road_half, cx + road_half, cy + road_half, fill="white", width=3)
        c.create_line(cx + road_half, cy - road_half, cx + road_half, cy, fill="white", width=3)
        c.create_line(cx - road_half, cy, cx - road_half, cy + road_half, fill="white", width=3)

        if self.current_result is None or not self.current_result.samples:
            return

        sample: TimeSeriesSample = self.current_result.samples[self.playback_index]
        self.var_playback_info.set(f"t = {sample.time_s:.1f} s")

        # Draw traffic light boxes & signal colors
        light_positions = {
            Approach.NORTH: (cx - road_half - 18, cy - road_half - 18),
            Approach.SOUTH: (cx + road_half + 18, cy + road_half + 18),
            Approach.EAST: (cx + road_half + 18, cy - road_half - 18),
            Approach.WEST: (cx - road_half - 18, cy + road_half + 18),
        }
        for app, (lx, ly) in light_positions.items():
            color = SIGNAL_HEX[sample.signal_states[app]]
            c.create_oval(lx - 11, ly - 11, lx + 11, ly + 11, fill=color, outline="#111111", width=2)

        # Draw queued vehicles along each incoming lane
        lanes = max(1, self.current_result.config.num_lanes)
        self._draw_approach_queue(c, Approach.NORTH, sample.queue_lengths[Approach.NORTH], cx, cy, road_half, lanes)
        self._draw_approach_queue(c, Approach.SOUTH, sample.queue_lengths[Approach.SOUTH], cx, cy, road_half, lanes)
        self._draw_approach_queue(c, Approach.EAST, sample.queue_lengths[Approach.EAST], cx, cy, road_half, lanes)
        self._draw_approach_queue(c, Approach.WEST, sample.queue_lengths[Approach.WEST], cx, cy, road_half, lanes)

        # Overlay HUD box
        hud = (
            f"Mode: {self.current_result.config.control_mode.value.upper()}   |   "
            f"Time: {sample.time_s:.0f}s   |   "
            f"NS: {sample.signal_states[Approach.NORTH].value}   |   "
            f"EW: {sample.signal_states[Approach.EAST].value}   |   "
            f"Total Queued: {sample.total_queue_length}   |   "
            f"Processed: {sample.cumulative_processed}   |   "
            f"Speed: {sample.average_speed_kmh:.1f} km/h"
        )
        c.create_rectangle(10, 10, w - 10, 36, fill="#1b2631", outline="")
        c.create_text(w / 2, 23, text=hud, fill="white", font=("DejaVu Sans", 9, "bold"))

        # Approach queue labels (positioned cleanly outside the asphalt lanes)
        c.create_text(cx - road_half - 58, 56, text=f"North Q: {sample.queue_lengths[Approach.NORTH]}", fill="#1b2631", font=("DejaVu Sans", 10, "bold"))
        c.create_text(cx + road_half + 58, h - 22, text=f"South Q: {sample.queue_lengths[Approach.SOUTH]}", fill="#1b2631", font=("DejaVu Sans", 10, "bold"))
        c.create_text(w - 72, cy - road_half - 20, text=f"East Q: {sample.queue_lengths[Approach.EAST]}", fill="#1b2631", font=("DejaVu Sans", 10, "bold"))
        c.create_text(72, cy + road_half + 20, text=f"West Q: {sample.queue_lengths[Approach.WEST]}", fill="#1b2631", font=("DejaVu Sans", 10, "bold"))

    @staticmethod
    def _draw_approach_queue(
        c: tk.Canvas,
        approach: Approach,
        count: int,
        cx: float,
        cy: float,
        road_half: float,
        lanes: int,
    ) -> None:
        visible = min(count, 24)
        step = 15
        for i in range(visible):
            lane_idx = i % lanes
            rank = i // lanes
            lane_offset = 10 + lane_idx * (road_half - 14) / max(lanes, 1)
            if approach == Approach.NORTH:
                x = cx - lane_offset - 8
                y = cy - road_half - 16 - rank * step
                c.create_rectangle(x - 6, y - 5, x + 6, y + 5, fill="#3498db", outline="#1b4f72")
            elif approach == Approach.SOUTH:
                x = cx + lane_offset + 8
                y = cy + road_half + 16 + rank * step
                c.create_rectangle(x - 6, y - 5, x + 6, y + 5, fill="#e67e22", outline="#784212")
            elif approach == Approach.EAST:
                x = cx + road_half + 16 + rank * step
                y = cy - lane_offset - 8
                c.create_rectangle(x - 5, y - 6, x + 5, y + 6, fill="#2ecc71", outline="#145a32")
            else:
                x = cx - road_half - 16 - rank * step
                y = cy + lane_offset + 8
                c.create_rectangle(x - 5, y - 6, x + 5, y + 6, fill="#9b59b6", outline="#4a235a")


def launch_gui() -> None:
    """Create the Tk root window and start the simulation GUI event loop."""
    root = tk.Tk()
    TrafficSimulationApp(root)
    root.mainloop()
