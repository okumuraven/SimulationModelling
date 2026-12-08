"""Build the updated, properly formatted DOCUMENTATION.docx with real results and figures."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


def set_cell_shading(cell, fill_hex: str) -> None:
    """Apply background shading color to a table cell."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    """Apply padding inside a table cell (in dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def add_styled_table(
    doc: Document,
    headers: Sequence[str],
    rows: Iterable[Sequence[object]],
    col_widths: Sequence[float] | None = None,
    font_size_pt: float = 9.5,
    horiz_pad_dxa: int = 110,
) -> None:
    """Create a clean academic table with navy header and alternating row shading."""
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    def _prevent_row_split(row) -> None:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))

    _prevent_row_split(table.rows[0])
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        set_cell_shading(cell, "1B365D")
        set_cell_margins(cell, 80, 80, horiz_pad_dxa, horiz_pad_dxa)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(str(text))
        run.bold = True
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = RGBColor(255, 255, 255)
        if col_widths:
            cell.width = Inches(col_widths[idx])

    for r_idx, row_data in enumerate(rows):
        row = table.add_row()
        _prevent_row_split(row)
        row_cells = row.cells
        bg = "F4F7FA" if r_idx % 2 == 1 else "FFFFFF"
        for idx, val in enumerate(row_data):
            cell = row_cells[idx]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 65, 65, horiz_pad_dxa, horiz_pad_dxa)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(str(val))
            run.font.size = Pt(font_size_pt)
            if col_widths:
                cell.width = Inches(col_widths[idx])

    doc.add_paragraph()


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=1)
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(27, 54, 93)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(40, 80, 130)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)


def add_body(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.size = Pt(11)
    r = p.add_run(text)
    r.font.size = Pt(11)


def add_bullet(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.bold = True
        r_pre.font.size = Pt(11)
    r = p.add_run(text)
    r.font.size = Pt(11)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.0) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r = p_cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(80, 80, 80)


def add_page_number_footer(doc: Document) -> None:
    """Add centered page numbers to footer (excluding cover page via different_first_page)."""
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Page ")
    run.font.size = Pt(9)
    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    p._p.append(fldSimple)


def build_document(output_path: Path, outputs_dir: Path) -> None:
    doc = Document()

    # Global Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    for section in doc.sections:
        section.top_margin = Inches(0.9)
        section.bottom_margin = Inches(0.9)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    add_page_number_footer(doc)

    # ------------------------------------------------------------------
    # COVER PAGE
    # ------------------------------------------------------------------
    for line, size, color in [
        ("TAITA TAVETA UNIVERSITY", 16, RGBColor(27, 54, 93)),
        ("DEPARTMENT OF INFORMATICS AND COMPUTING", 13, RGBColor(40, 80, 130)),
        ("SIMULATION AND MODELING PROJECT", 12, RGBColor(70, 70, 70)),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(line)
        r.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = color

    doc.add_paragraph()
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(24)
    p_title.paragraph_format.space_after = Pt(12)
    r_title = p_title.add_run(
        "ADAPTIVE TRAFFIC FLOW MODELING AND SIMULATION SYSTEM\nFOR URBAN INTERSECTIONS"
    )
    r_title.bold = True
    r_title.font.size = Pt(18)
    r_title.font.color.rgb = RGBColor(27, 54, 93)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(28)
    r_sub = p_sub.add_run("PROJECT DOCUMENTATION")
    r_sub.bold = True
    r_sub.font.size = Pt(13)

    members = [
        ("Okumu Joseph", "IC211-0889/2023"),
        ("Peter Misik", "IC211-0915/2023"),
        ("Omar Brian", "IC211-0819/2023"),
        ("Lagat Rodgers", "IC211-0918/2023"),
        ("Nancy Aduda", "IC211-0921/2023"),
    ]
    add_styled_table(
        doc,
        headers=["STUDENT NAME", "REGISTRATION NUMBER"],
        rows=members,
        col_widths=[3.4, 2.6],
    )

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(36)
    r_date = p_date.add_run("DECEMBER 2026")
    r_date.bold = True
    r_date.font.size = Pt(11)

    doc.add_page_break()

    # ------------------------------------------------------------------
    # TABLE OF CONTENTS
    # ------------------------------------------------------------------
    add_heading_1(doc, "TABLE OF CONTENTS")
    toc_entries = [
        "ABSTRACT",
        "CHAPTER ONE: INTRODUCTION",
        "    1.1 Background of the Study",
        "    1.2 Problem Statement",
        "    1.3 General Objective",
        "    1.4 Specific Objectives",
        "    1.5 Research Questions",
        "    1.6 Scope of the Project",
        "    1.7 Significance of the Project",
        "    1.8 Limitations",
        "CHAPTER TWO: LITERATURE REVIEW",
        "    2.1 Introduction",
        "    2.2 Traffic Flow Modeling",
        "    2.3 Traffic Simulation",
        "    2.4 Traffic-Light Simulation",
        "    2.5 Adaptive Traffic Control",
        "CHAPTER THREE: METHODOLOGY",
        "    3.1 Development Methodology",
        "    3.2 System Inputs",
        "    3.3 System Outputs",
        "    3.4 Proposed System Architecture",
        "    3.5 Simulation Model",
        "    3.6 Traffic Scenarios",
        "CHAPTER FOUR: SYSTEM DESIGN AND IMPLEMENTATION",
        "    4.1 Development Tools",
        "    4.2 Main System Modules",
        "    4.3 Simulation Algorithm",
        "    4.4 Performance Metrics",
        "CHAPTER FIVE: TESTING AND RESULTS",
        "    5.1 System Testing",
        "    5.2 Experimental Results and Analysis",
        "CHAPTER SIX: CONCLUSION AND RECOMMENDATIONS",
        "    6.1 Conclusion",
        "    6.2 Recommendations",
        "REFERENCES",
        "APPENDIX A: PROJECT IMPLEMENTATION NOTES AND SCREENSHOTS",
    ]
    for entry in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.05
        run = p.add_run(entry)
        run.font.size = Pt(9.5)
        if not entry.startswith("    "):
            run.bold = True

    doc.add_page_break()

    # ------------------------------------------------------------------
    # ABSTRACT
    # ------------------------------------------------------------------
    add_heading_1(doc, "ABSTRACT")
    add_body(
        doc,
        "Urban traffic congestion is a major operational challenge caused by increasing vehicle "
        "volumes, limited road capacity, uneven directional demand, and inflexible traffic-light "
        "timing. Traditional traffic management approaches frequently rely on fixed traffic-light "
        "schedules that do not respond to changing queue conditions.",
    )
    add_body(
        doc,
        "This project presents the design and implementation of an Adaptive Traffic Flow Modeling "
        "and Simulation System for urban four-way intersections using Python, SimPy, NumPy, "
        "Pandas, Matplotlib, and Tkinter. The system models Poisson vehicle arrivals, road "
        "capacity limits, multi-lane queue discharge, traffic-light signal phases (Green, Yellow, "
        "and Red), and queue-responsive adaptive signal timing.",
    )
    add_body(
        doc,
        "Users can configure arrival rates, lane counts, signal timings, road capacity, and "
        "simulation duration through an interactive desktop interface, visualize live queue "
        "dynamics on an animated intersection canvas, and export performance metrics and charts. "
        "Experimental evaluation across five traffic scenarios demonstrates that under asymmetric "
        "peak traffic (North=22, South=20, East=4, West=4 veh/min), adaptive control reduced "
        "average waiting time by 48.9% (from 16.09 s to 8.23 s) and maximum queue length by "
        "41.7% (from 36 to 21 vehicles) compared to fixed-time control.",
    )
    add_body(
        doc,
        "Traffic Flow, Discrete-Event Simulation, Modeling, Traffic Congestion, Adaptive "
        "Traffic Lights, Urban Intersections, Python, SimPy.",
        bold_prefix="Keywords: ",
    )

    # ------------------------------------------------------------------
    # CHAPTER ONE
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER ONE: INTRODUCTION")

    add_heading_2(doc, "1.1 Background of the Study")
    add_body(
        doc,
        "Traffic congestion occurs when the number of vehicles using a road approaches or "
        "exceeds the road's capacity to accommodate them efficiently. Congestion results in "
        "increased travel times, long vehicle queues, elevated fuel consumption, and commuter "
        "delays.",
    )
    add_body(
        doc,
        "Urban intersections are critical bottlenecks because vehicles arriving from competing "
        "directions share limited road space. Traffic lights regulate these conflicting streams "
        "by allocating right-of-way in timed phases.",
    )
    add_body(
        doc,
        "However, fixed traffic-light schedules often underperform when traffic volumes vary "
        "throughout the day or differ sharply across approaches. For example, one corridor may "
        "accumulate a long queue while the cross street carries very few vehicles, yet both "
        "directions receive identical green durations.",
    )
    add_body(
        doc,
        "Computer modeling and discrete-event simulation provide a safe, repeatable, and "
        "cost-effective environment for studying intersection behavior without disrupting live "
        "road traffic. Different control strategies can therefore be evaluated rigorously using "
        "measurable performance indicators before field deployment.",
    )

    add_heading_2(doc, "1.2 Problem Statement")
    add_body(
        doc,
        "Urban intersections frequently experience severe traffic congestion due to high vehicle "
        "arrival rates, limited road capacity, inefficient signal timing, and uneven directional "
        "distribution of traffic between intersecting roads.",
    )
    add_body(
        doc,
        "Using a fixed traffic-light schedule causes unnecessary delays whenever one approach "
        "builds a long queue while the opposing approach has few or no waiting vehicles. Testing "
        "alternative traffic-management strategies directly on active public roads is costly, "
        "disruptive, and potentially unsafe.",
    )
    add_body(
        doc,
        "Therefore, a computer-based simulation model is required to represent urban "
        "intersection dynamics and evaluate fixed versus adaptive signal-control strategies in a "
        "controlled environment.",
    )

    add_heading_2(doc, "1.3 General Objective")
    add_body(
        doc,
        "To develop a traffic flow modeling and simulation system for analyzing vehicle movement "
        "and evaluating fixed and adaptive traffic-control strategies at urban intersections.",
    )

    add_heading_2(doc, "1.4 Specific Objectives")
    for item in [
        "Develop a computational model representing vehicle movement at a four-way urban intersection.",
        "Simulate stochastic vehicle arrival and lane-based departure under varying traffic volumes.",
        "Model traffic-light operation across Green, Yellow, and Red signal states.",
        "Measure vehicle waiting time, queue length, throughput, traffic density, and average speed.",
        "Implement an adaptive traffic-light strategy that adjusts green duration using live queue lengths.",
        "Provide graphical visualizations and an interactive user interface for simulation analysis.",
        "Compare intersection performance across low, medium, high, fixed, and adaptive scenarios.",
    ]:
        add_bullet(doc, item)

    add_heading_2(doc, "1.5 Research Questions")
    for idx, q in enumerate(
        [
            "How can vehicle movement and queuing at an urban intersection be modeled computationally?",
            "How does vehicle arrival rate affect queue buildup and traffic congestion?",
            "How does traffic-light timing influence average vehicle waiting time?",
            "How does adaptive traffic-light control reduce queue lengths under uneven demand?",
            "Which traffic volume regimes produce the highest congestion levels?",
            "How can simulation outputs assist planners in evaluating traffic-management strategies?",
        ],
        start=1,
    ):
        add_body(doc, f"{idx}. {q}")

    add_heading_2(doc, "1.6 Scope of the Project")
    add_body(
        doc,
        "The project focuses on discrete-event simulation of traffic at a theoretical four-way "
        "urban intersection (North, South, East, and West approaches). The system models "
        "per-approach arrival rates, FIFO vehicle queues, road capacity, number of lanes, "
        "signal states, green/yellow/red durations, vehicle waiting time, throughput, traffic "
        "density, and average vehicle speed. The system operates strictly as an analytical "
        "simulation environment rather than interfacing with physical roadside signal hardware.",
    )

    add_heading_2(doc, "1.7 Significance of the Project")
    add_bullet(doc, "Provides a risk-free testbed for evaluating signal timing policies.", "Traffic Management Authorities: ")
    add_bullet(doc, "Demonstrates practical discrete-event simulation and queuing analysis.", "Researchers and Students: ")
    add_bullet(doc, "Supports capacity planning by showing how lane count and volume impact delay.", "Urban Planners: ")
    add_bullet(doc, "Integrates software engineering, statistics, and mathematical modeling.", "Academic Institution: ")

    add_heading_2(doc, "1.8 Limitations")
    add_body(
        doc,
        "The simulation abstracts away external real-world disturbances such as inclement "
        "weather, traffic collisions, pedestrian crossings, road construction, heterogeneous "
        "driver reaction times, turning conflicts, and emergency-vehicle preemption. Parameters "
        "and arrival rates are generated synthetically rather than ingested from live roadside "
        "sensors.",
    )

    # ------------------------------------------------------------------
    # CHAPTER TWO
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER TWO: LITERATURE REVIEW")

    add_heading_2(doc, "2.1 Introduction")
    add_body(
        doc,
        "This chapter reviews core concepts in traffic flow theory, discrete-event traffic "
        "simulation, signalized intersection control, adaptive timing strategies, and "
        "performance evaluation.",
    )

    add_heading_2(doc, "2.2 Traffic Flow Modeling")
    add_body(
        doc,
        "Traffic flow modeling expresses vehicle movement mathematically and computationally "
        "using four primary macroscopic variables: flow (q), speed (v), density (k), and "
        "headway. The fundamental traffic flow relationship is given by:",
    )
    p_eq = doc.add_paragraph()
    p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_eq = p_eq.add_run("q = v × k")
    r_eq.bold = True
    r_eq.font.size = Pt(12)
    add_body(
        doc,
        "where q represents traffic flow (vehicles/hour), v represents space-mean speed (km/h), "
        "and k represents traffic density (vehicles/km). Under Greenshields' linear speed-density "
        "model implemented in this system, average speed decreases linearly from free-flow "
        "speed (50 km/h) as approach density approaches jam capacity.",
    )

    add_heading_2(doc, "2.3 Traffic Simulation")
    add_body(
        doc,
        "Discrete-event traffic simulation models individual vehicle arrivals, queue formation, "
        "and signal state changes as chronological events. By varying input parameters such as "
        "arrival rate or lane count under controlled random seeds, analysts can compare "
        "alternative control strategies reliably.",
    )

    add_heading_2(doc, "2.4 Traffic-Light Simulation")
    add_body(
        doc,
        "Standard intersection traffic signals cycle through three states across orthogonal "
        "phases (North-South and East-West):",
    )
    add_bullet(doc, "Vehicles on the active phase discharge through the intersection according to lane saturation headway.", "Green: ")
    add_bullet(doc, "Transition clearance interval warning approaching drivers before right-of-way changes.", "Yellow (Amber): ")
    add_bullet(doc, "Vehicles must stop and join the approach queue.", "Red: ")

    add_heading_2(doc, "2.5 Adaptive Traffic Control")
    add_body(
        doc,
        "Adaptive traffic-signal control dynamically adjusts green phase durations based on "
        "real-time queue measurements. In this project's controller, each phase receives a "
        "minimum green interval (10 s) and can extend up to a maximum bound (60 s) in proportion "
        "to its share of total waiting vehicles. Furthermore, if the active phase queue clears "
        "while opposing traffic is waiting, the controller terminates green early to prevent "
        "wasted green time.",
    )

    # ------------------------------------------------------------------
    # CHAPTER THREE
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER THREE: METHODOLOGY")

    add_heading_2(doc, "3.1 Development Methodology")
    add_body(
        doc,
        "The project followed an iterative engineering lifecycle comprising requirements "
        "analysis, mathematical modeling, modular architecture design, Python implementation, "
        "automated unit and integration testing, scenario experimentation, and documentation.",
    )

    add_heading_2(doc, "3.2 System Inputs")
    add_styled_table(
        doc,
        headers=["Input Parameter", "Description", "Default / Range"],
        rows=[
            ("Vehicle arrival rate", "Vehicles arriving per minute (global or per approach N/S/E/W)", "4–24 veh/min"),
            ("Number of lanes", "Available discharge lanes per intersection approach", "2 lanes (1–4)"),
            ("Green duration", "Base duration of the green signal phase", "30.0 s"),
            ("Red duration", "Base opposing red interval per phase cycle", "33.0 s"),
            ("Yellow duration", "Amber transition interval between phases", "3.0 s"),
            ("Simulation time", "Total simulated time horizon", "600.0 s (10 min)"),
            ("Road capacity", "Maximum queued vehicles supported per approach", "60 vehicles"),
            ("Control mode", "Signal timing strategy (Fixed or Adaptive)", "Fixed / Adaptive"),
        ],
        col_widths=[1.8, 3.1, 1.4],
    )

    add_heading_2(doc, "3.3 System Outputs")
    for out_item in [
        "Average and maximum vehicle waiting time (seconds)",
        "Average and maximum queue length (vehicles)",
        "Vehicle throughput (vehicles/minute) and total vehicles processed",
        "Average traffic density (vehicles/km) and average speed (km/h)",
        "Per-approach breakdown metrics and qualitative congestion level (Low, Moderate, High, Severe)",
        "Time-series CSV exports and comparative Matplotlib charts",
    ]:
        add_bullet(doc, out_item)

    add_heading_2(doc, "3.4 Proposed System Architecture")
    p_arch = doc.add_paragraph()
    p_arch.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_arch.paragraph_format.space_before = Pt(6)
    p_arch.paragraph_format.space_after = Pt(8)
    r_arch = p_arch.add_run(
        "USER (Tkinter GUI / CLI)  →  INPUT PARAMETERS  →  TRAFFIC MODEL  →  "
        "SIMPY ENGINE  →  DATA COLLECTION  →  ANALYSIS  →  CHARTS & REPORTS"
    )
    r_arch.bold = True
    r_arch.font.size = Pt(10)
    r_arch.font.color.rgb = RGBColor(27, 54, 93)

    add_heading_2(doc, "3.5 Simulation Model")
    add_body(
        doc,
        "The modeled intersection contains four approaches: North, South, East, and West, "
        "grouped into two non-conflicting phases (North-South and East-West). Vehicles arrive "
        "according to independent Poisson processes (exponential inter-arrival times) and enter "
        "FIFO queues bounded by road capacity. During a Green phase, vehicles discharge at a "
        "saturation headway of 2.0 seconds divided by the number of lanes (e.g., 1.0 s per "
        "vehicle for 2 lanes). The Data Collection module samples state every 1.0 second.",
    )

    add_heading_2(doc, "3.6 Traffic Scenarios")
    add_bullet(doc, "Uniform arrival rate of 4 veh/min per approach under Fixed timing.", "Scenario 1 (Low Traffic): ")
    add_bullet(doc, "Uniform arrival rate of 10 veh/min per approach under Fixed timing.", "Scenario 2 (Medium Traffic): ")
    add_bullet(doc, "Uniform arrival rate of 18 veh/min per approach under Fixed timing.", "Scenario 3 (High Traffic): ")
    add_bullet(doc, "Asymmetric peak demand (North=22, South=20, East=4, West=4 veh/min) with Fixed 30 s green.", "Scenario 4 (Fixed Traffic Lights): ")
    add_bullet(doc, "Identical asymmetric peak demand managed by queue-responsive Adaptive timing (10–60 s green).", "Scenario 5 (Adaptive Traffic Lights): ")

    # ------------------------------------------------------------------
    # CHAPTER FOUR
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER FOUR: SYSTEM DESIGN AND IMPLEMENTATION")

    add_heading_2(doc, "4.1 Development Tools")
    add_styled_table(
        doc,
        headers=["Tool / Library", "Version / Type", "Purpose in System"],
        rows=[
            ("Python", "3.13", "Core programming language"),
            ("SimPy", "4.1.2", "Discrete-event simulation engine and process scheduling"),
            ("NumPy", "System package", "Statistical aggregation and numerical calculations"),
            ("Pandas", "System package", "Tabular time-series structuring and CSV export"),
            ("Matplotlib", "System package", "Publication-quality analytical plots and GUI charts"),
            ("Tkinter", "Standard library", "Interactive desktop GUI and 2D intersection canvas"),
            ("pytest", "9.2.0", "Automated verification and unit/integration testing"),
            ("VS Code", "IDE", "Code editing, debugging, and project workspace management"),
        ],
        col_widths=[1.6, 1.3, 3.4],
    )

    add_heading_2(doc, "4.2 Main System Modules")
    modules = [
        ("Vehicle Generator (vehicle_generator.py): ", "Generates arriving vehicles via seeded exponential inter-arrival times."),
        ("Traffic-Light Controller (traffic_light.py): ", "Manages NS/EW signal states in Fixed or Adaptive mode."),
        ("Queue Manager (queue_manager.py): ", "Maintains per-approach FIFO queues, capacity checks, and departure timestamps."),
        ("Simulation Engine (engine.py): ", "Orchestrates SimPy arrival, departure, signal, and sampling processes."),
        ("Data Collection Module (data_collector.py): ", "Records 1-second snapshots of queues, signals, throughput, density, and speed."),
        ("Analysis Module (analysis.py): ", "Computes waiting times, queue bounds, throughput, congestion class, and DataFrames."),
        ("Visualization Module (visualization.py): ", "Generates comparative Matplotlib figures for reports and GUI embedding."),
        ("User Interface (gui.py): ", "Provides parameter controls, live animated playback, KPI cards, and CSV/PNG export."),
    ]
    for prefix, desc in modules:
        add_bullet(doc, desc, prefix)

    add_heading_2(doc, "4.3 Simulation Algorithm")
    algo = (
        "START\n"
        "  Initialize simulation parameters (arrival rates, lanes, timings, capacity, mode)\n"
        "  Initialize SimPy environment, approach queues, and signal controller (NS=GREEN, EW=RED)\n"
        "  Spawn arrival, departure, controller, and telemetry processes\n"
        "  WHILE simulation_time < T_end:\n"
        "      On vehicle arrival: enqueue if queue_length < road_capacity else record blocked\n"
        "      IF approach signal is GREEN and queue is non-empty:\n"
        "          Discharge head vehicle every (saturation_headway / num_lanes) seconds\n"
        "      IF control_mode is ADAPTIVE:\n"
        "          Compute target green duration from Q_active / (Q_active + Q_opposing)\n"
        "          Switch early if active queue clears while opposing vehicles wait\n"
        "      Record queue lengths, cumulative arrivals/processed, density, and speed\n"
        "  END WHILE\n"
        "  Compute final summary metrics and render charts / GUI views\n"
        "END"
    )
    p_code = doc.add_paragraph()
    p_code.paragraph_format.left_indent = Inches(0.3)
    p_code.paragraph_format.space_before = Pt(4)
    p_code.paragraph_format.space_after = Pt(8)
    r_code = p_code.add_run(algo)
    r_code.font.name = "DejaVu Sans Mono"
    r_code.font.size = Pt(9)

    add_heading_2(doc, "4.4 Performance Metrics")
    add_bullet(doc, "Mean time vehicles spend waiting in approach queues before discharge (s).", "Average Waiting Time: ")
    add_bullet(doc, "Mean and peak number of vehicles waiting across approaches.", "Queue Length: ")
    add_bullet(doc, "Number of vehicles successfully clearing the intersection per minute.", "Throughput: ")
    add_bullet(doc, "Concentration of queued vehicles along the 0.5 km modeled approach (veh/km).", "Traffic Density: ")
    add_bullet(doc, "Mean speed derived from Greenshields' speed-density relationship (km/h).", "Average Speed: ")

    # ------------------------------------------------------------------
    # CHAPTER FIVE
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER FIVE: TESTING AND RESULTS")

    add_heading_2(doc, "5.1 System Testing")
    add_body(
        doc,
        "Automated verification was conducted using pytest (tests/test_simulation.py). All 9 "
        "test cases covering vehicle generation, signal states, queue limits, adaptive timing, "
        "telemetry collection, chart generation, and input validation passed.",
    )
    add_styled_table(
        doc,
        headers=["Test Case", "Expected Result", "Observed Status"],
        rows=[
            ("Vehicle generation", "Vehicles are generated proportionally to arrival rate", "PASSED"),
            ("Red light behavior", "Arriving vehicles join the queue and cannot depart on RED", "PASSED"),
            ("Green light behavior", "Queued vehicles discharge smoothly during GREEN", "PASSED"),
            ("Queue calculation", "Accurate queue length tracking and road capacity enforcement", "PASSED"),
            ("Signal timer", "Traffic light transitions GREEN → YELLOW → RED on schedule", "PASSED"),
            ("Adaptive control", "Signal timing responds to queue imbalance and cuts delay", "PASSED"),
            ("Data collection", "Simulation statistics are recorded at every sample interval", "PASSED"),
            ("Graph generation", "All 6 PNG charts are generated and saved without errors", "PASSED"),
            ("Input validation", "Invalid negative/zero parameters raise ValueError", "PASSED"),
        ],
        col_widths=[1.6, 3.6, 1.1],
    )

    add_heading_2(doc, "5.2 Experimental Results and Analysis")
    summary_csv = outputs_dir / "scenario_summary.csv"
    df_sum = pd.read_csv(summary_csv)

    table_rows = []
    for _, row in df_sum.iterrows():
        table_rows.append(
            [
                row["Scenario"].replace("Scenario ", "S"),
                row["Control Mode"],
                f"{int(row['Processed'])}/{int(row['Arrivals'])}",
                f"{row['Avg Waiting Time (s)']:.2f}",
                f"{row['Avg Queue Length (veh)']:.2f}",
                int(row["Max Queue Length (veh)"]),
                f"{row['Throughput (veh/min)']:.1f}",
                f"{row['Traffic Density (veh/km)']:.2f}",
                f"{row['Avg Speed (km/h)']:.2f}",
                row["Congestion Level"],
            ]
        )

    add_styled_table(
        doc,
        headers=[
            "Scenario",
            "Mode",
            "Proc/Arr",
            "Wait (s)",
            "Avg Q",
            "Max Q",
            "Tput",
            "Dens",
            "Speed",
            "Level",
        ],
        rows=table_rows,
        col_widths=[1.48, 0.72, 0.65, 0.56, 0.48, 0.48, 0.48, 0.48, 0.52, 0.65],
        font_size_pt=8.5,
        horiz_pad_dxa=55,
    )

    add_body(
        doc,
        "The experimental results demonstrate clear differences across traffic regimes and "
        "control strategies. As arrival volume rises from Low (Scenario 1) to High (Scenario 3), "
        "average queue length increases from 3.84 to 20.55 vehicles and average speed drops from "
        "49.20 km/h to 45.72 km/h. Most notably, comparing Scenario 4 (Fixed) and Scenario 5 "
        "(Adaptive) under identical asymmetric demand (481 arrivals), Adaptive Control reduced "
        "average waiting time from 16.09 s to 8.23 s (a 48.9% reduction), lowered maximum queue "
        "length from 36 to 21 vehicles (-41.7%), improved congestion classification from Moderate "
        "to Low, and increased processed vehicles from 456 to 474.",
    )

    figures = [
        ("fig1_vehicle_count_vs_time.png", "Figure 5.1: Cumulative vehicle arrivals vs. processed throughput under High Traffic (Scenario 3)."),
        ("fig2_queue_length_fixed_vs_adaptive.png", "Figure 5.2: Total queue length over time comparing Fixed Timing (Scenario 4) vs. Adaptive Control (Scenario 5)."),
        ("fig3_waiting_time_vs_volume.png", "Figure 5.3: Average waiting time vs. total traffic volume for Fixed and Adaptive signal control."),
        ("fig4_throughput_vs_volume.png", "Figure 5.4: Intersection throughput vs. total traffic volume across control strategies."),
        ("fig5_density_vs_time.png", "Figure 5.5: Traffic density over time under Fixed vs. Adaptive control."),
        ("fig6_scenario_comparison.png", "Figure 5.6: Summary comparison of average waiting time and throughput across Scenarios 1–5."),
    ]
    for fname, caption in figures:
        fpath = outputs_dir / fname
        if fpath.exists():
            add_figure(doc, fpath, caption, width_in=5.9)

    # ------------------------------------------------------------------
    # CHAPTER SIX
    # ------------------------------------------------------------------
    add_heading_1(doc, "CHAPTER SIX: CONCLUSION AND RECOMMENDATIONS")

    add_heading_2(doc, "6.1 Conclusion")
    add_body(
        doc,
        "The Adaptive Traffic Flow Modeling and Simulation System was successfully designed, "
        "implemented in Python using SimPy and Tkinter, and validated against nine automated "
        "system tests and five traffic scenarios. Quantitative results confirm that adaptive "
        "queue-responsive signal timing substantially reduces vehicle delays, queue accumulation, "
        "and traffic density compared to fixed schedules, particularly when directional demand "
        "is uneven. The project illustrates how simulation provides an effective, zero-risk "
        "decision-support tool for urban traffic engineering.",
    )

    add_heading_2(doc, "6.2 Recommendations")
    for rec in [
        "Integrate live roadside loop-detector or camera-based vehicle counts as real-time arrival inputs.",
        "Extend the engine from a single isolated junction to a coordinated multi-intersection corridor.",
        "Incorporate machine-learning traffic prediction (e.g., reinforcement learning or short-term flow forecasting).",
        "Add priority preemption phases for emergency vehicles and public transit buses.",
        "Include pedestrian crossing phases and turning-movement lane groups (left/through/right).",
        "Deploy a web-based monitoring dashboard alongside the desktop GUI for remote traffic studies.",
    ]:
        add_bullet(doc, rec)

    # ------------------------------------------------------------------
    # REFERENCES
    # ------------------------------------------------------------------
    add_heading_1(doc, "REFERENCES")
    refs = [
        "Banks, J., Carson, J. S., Nelson, B. L., & Nicol, D. M. (2014). Discrete-Event System Simulation (5th ed.). Pearson.",
        "Greenshields, B. D. (1935). A study of traffic capacity. Highway Research Board Proceedings, 14, 448–477.",
        "Transportation Research Board. (2016). Highway Capacity Manual (6th ed.). National Academies Press.",
        "Python Software Foundation. (2025). Python 3.13 Documentation & Tkinter GUI Reference. https://docs.python.org/3/",
        "Team SimPy. (2024). SimPy 4.1 Discrete-Event Simulation for Python. https://simpy.readthedocs.io/",
        "Harris, C. R., et al. (2020). Array programming with NumPy. Nature, 585, 357–362.",
        "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. Computing in Science & Engineering, 9(3), 90–95.",
        "McKinney, W. (2010). Data structures for statistical computing in Python (Pandas). Proceedings of SciPy, 56–61.",
        "Papageorgiou, M., Diakaki, C., Dinopoulou, V., Kotsialos, A., & Wang, Y. (2003). Review of road traffic control strategies. Proceedings of the IEEE, 91(12), 2043–2067.",
    ]
    for idx, ref in enumerate(refs, start=1):
        add_body(doc, f"[{idx}] {ref}")

    # ------------------------------------------------------------------
    # APPENDIX A
    # ------------------------------------------------------------------
    doc.add_page_break()
    add_heading_1(doc, "APPENDIX A: PROJECT IMPLEMENTATION NOTES AND SCREENSHOTS")
    add_body(
        doc,
        "The complete project codebase is organized under the traffic_sim/ Python package "
        "(models.py, vehicle_generator.py, queue_manager.py, traffic_light.py, engine.py, "
        "data_collector.py, analysis.py, visualization.py, scenarios.py, gui.py), launched via "
        "main.py and verified by tests/test_simulation.py.",
    )

    for fname, caption in [
        ("gui_screenshot_animation.png", "Figure A.1: Interactive Tkinter GUI displaying live intersection animation and simulation controls."),
        ("gui_screenshot_scenarios.png", "Figure A.2: Tkinter Scenario Comparison view showing observed metrics for Scenarios 1–5."),
    ]:
        fpath = outputs_dir / fname
        if fpath.exists():
            add_figure(doc, fpath, caption, width_in=6.1)

    p_sup = doc.add_paragraph()
    p_sup.paragraph_format.space_before = Pt(16)
    p_sup.add_run("Project Supervisor Comments: ______________________________________________________").bold = True
    for _ in range(2):
        p_line = doc.add_paragraph("__________________________________________________________________________________")
        p_line.paragraph_format.space_after = Pt(10)

    doc.save(output_path)
    print(f"Saved updated documentation to {output_path}")


if __name__ == "__main__":
    build_document(
        output_path=Path("DOCUMENTATION.docx"),
        outputs_dir=Path("outputs"),
    )
