"""Generate clean, executive-grade Card 01 (Idea_Submission.pdf) and Card 04 (Pitch_Deck.pptx & Pitch_Deck.pdf)."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt


DOCS_DIR = Path(__file__).resolve().parent


def build_idea_pdf() -> Path:
    out_path = DOCS_DIR / "Idea_Submission.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    sec_style = ParagraphStyle(
        "SecHead",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        textColor=colors.HexColor("#0369a1"),
        spaceBefore=9,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.4,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
    )

    banner = Table(
        [
            [Paragraph("<font size=16 color='#ffffff'><b>GraminVega: Edge-AI Speed &amp; Blind-Curve Warning System</b></font>", styles["Normal"])],
            [Paragraph("<font size=9.2 color='#bae6fd'>Card 01: Idea Submission  |  Theme 1: Safer Speeds on Rural Roads &amp; Highways  |  IIT Madras 2027</font>", styles["Normal"])],
        ],
        colWidths=[7.05 * inch],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )

    kpi = Table(
        [
            [
                Paragraph("<b><font size=12 color='#0369a1'>70.8%</font></b><br/><font size=7.8 color='#475569'>Rural Road Deaths (2024)</font>", body_style),
                Paragraph("<b><font size=12 color='#15803d'>&#8377;4,200</font></b><br/><font size=7.8 color='#475569'>Solar Node (190x Cheaper)</font>", body_style),
                Paragraph("<b><font size=12 color='#0369a1'>-23% MAE</font></b><br/><font size=7.8 color='#475569'>Night Glare Ablation Gain</font>", body_style),
                Paragraph("<b><font size=12 color='#0369a1'>135+ FPS</font></b><br/><font size=7.8 color='#475569'>CPU-Only Edge Inference</font>", body_style),
            ]
        ],
        colWidths=[1.76 * inch] * 4,
    )
    kpi.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f9ff")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#7dd3fc")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bae6fd")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    page1_sections = [
        ("1. Theme", "Theme 1: Safer Speeds on Rural Roads and Highways (Road Safety Innovation Challenge & Hackathon 2027)."),
        ("2. Problem Definition",
         "Rural highways and blind curves in India suffer from severe over-speeding where drivers cannot judge whether their stopping distance exceeds the available sight distance—especially at night or in monsoon rain. Conventional Doppler radar gantries cost ₹8,00,000+ per site, require grid power and fiber, and only issue post-facto challans after a crash has already occurred."),
        ("3. Road Users and Place",
         "Protects two-wheeler riders (46.2% of deaths), passenger car occupants, pedestrians (20.6%), and slow tractor/cattle crossings on unlit two-lane rural and National Highways (e.g., NH-55 Angul–Cuttack rural stretch), especially during night hours and monsoon fog."),
        ("4. Proposed Solution (GraminVega)",
         "A ₹4,200 solar-powered roadside Edge-AI node using a single monocular camera. It maps vehicles onto a calibrated road plane via 4-point perspective homography + YOLOv8n/Kalman tracking, classifies ambient visibility (Clear Day, Night Glare, Monsoon Fog), computes fail-safe IRC:73 Stopping Sight Distance (SSD95) plus horizontal curve lateral skid limits and a 35 km/h VRU protection cap, detects abrupt-deceleration crashes for 108 dispatch, and flashes an upstream solar LED beacon via HardwareBeaconBridge."),
        ("5. Novelty",
         "1) Proactive physics-driven prevention before the curve rather than post-facto challans. 2) Weather-adaptive IRC:73 safety limits (automatically lowering friction f: 0.35 to 0.25 and raising reaction time 2.5s to 3.0s). 3) Heteroscedastic Kalman uncertainty (v95 = v + 1.96*sigma_v) + class-aware braking + 108 crash-impulse detection at 190x lower cost than radar."),
    ]

    page2_sections = [
        ("6. Road Safety Impact",
         "Targets a 25–40% reduction in excessive-speed curve approaches at rural blackspots while protecting VRUs (35 km/h cap) and accelerating 108 crash alerts (< 5s). Measurable KPIs: (a) 85th-percentile approach speed reduction (km/h), (b) % of critical SSD95 violations calmed before curve entry, and (c) 6-month pilot crash reduction."),
        ("7. Evidence & Honest Benchmarks",
         "MoRTH 2024 data: 70.8% rural deaths, ~70% over-speeding crashes, and 36.6% deaths on NHs. Our reproducible benchmark (evaluate.py) achieves 75% recall / 7.90 km/h MAE in Clear Day, 100% recall / 11.40 km/h MAE in Monsoon Fog, and 100% recall / 11.15 km/h MAE in Night Glare (-23% error vs. 14.48 km/h baseline), while honestly reporting 50% recall under low-mount pillar occlusion (mitigated by 4.5m pole mount). Live cloud app covers 5 exact OpenStreetMap Indian corridors (NH55 Odisha, NH48 Mumbai–Pune R=89.4m, NH44 Bengaluru–Hosur) at https://graminvega-road-safety.vercel.app (13/13 pytest passing, 0 warnings)."),
        ("8. Feasibility & Deployment",
         "Total BOM is ₹4,200 per solar node (Edge SBC ₹1,650 + 1080p Cam ₹850 + 10W Solar/LiFePO4 ₹1,100 + LED Beacon ₹600). Installs on existing roadside poles in < 2 hours by Gram Panchayats, State PWDs, or NHAI concessionaires with zero recurring fiber cost."),
    ]

    bench_tbl = Table(
        [
            ["Condition", "Recall", "Speed MAE", "Avg FPS", "Mitigation / Notes"],
            ["Clear Day - Blind Curve", "75% (3/4)", "7.90 km/h", "135.9", "Baseline IRC:73 f = 0.35"],
            ["Unlit Night - High-Beam Glare", "100% (2/2)", "11.15 km/h", "110.1", "-23% MAE via specular clamping"],
            ["Monsoon Rain & Fog (f = 0.25)", "100% (2/2)", "11.40 km/h", "90.8", "Auto-tightens safe curve speed"],
            ["Rural Market - Pillar Occlusion", "50% (1/2)", "6.60 km/h", "135.7", "Solved by 4.5m elevated pole mount"],
        ],
        colWidths=[2.1 * inch, 0.9 * inch, 0.95 * inch, 0.75 * inch, 2.35 * inch],
    )
    bench_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0369a1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8.4),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    bom_tbl = Table(
        [
            ["Component (Per Blind-Curve Node)", "Specification", "Est. Cost (INR)"],
            ["Edge Compute SBC", "Raspberry Pi Zero 2W / Refurbished SBC", "₹1,650"],
            ["Camera & Weatherproof Housing", "1080p Wide-Angle + IP65 Enclosure", "₹850"],
            ["Off-Grid Solar Power", "10W Solar Panel + 12V LiFePO4 + MPPT", "₹1,100"],
            ["Roadside Warning Actuator", "High-Brightness Amber/Red LED + Relay", "₹600"],
            ["Total GraminVega Node (vs. ₹8,00,000+ Radar)", "190x Lower Capital Cost", "₹4,200"],
        ],
        colWidths=[2.5 * inch, 3.15 * inch, 1.4 * inch],
    )
    bom_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f0fdf4")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    story = [banner, Spacer(1, 10), kpi, Spacer(1, 8)]
    for head, text in page1_sections:
        story.append(Paragraph(head, sec_style))
        story.append(Paragraph(text, body_style))

    story.append(PageBreak())
    for head, text in page2_sections:
        story.append(Paragraph(head, sec_style))
        story.append(Paragraph(text, body_style))
    fig1 = DOCS_DIR / "figures" / "real_yolov8_detection.png"
    fig2 = DOCS_DIR / "figures" / "irc73_ssd_curve.png"
    if fig1.exists() and fig2.exists():
        figs = Table(
            [[
                RLImage(str(fig1), width=3.4 * inch, height=1.91 * inch),
                RLImage(str(fig2), width=3.4 * inch, height=1.95 * inch),
            ]],
            colWidths=[3.52 * inch, 3.52 * inch],
        )
        story.append(Spacer(1, 8))
        story.append(figs)
    story.append(Spacer(1, 8))
    story.append(Paragraph("Reproducible Multi-Condition Benchmark (evaluate.py)", sec_style))
    story.append(bench_tbl)
    story.append(Spacer(1, 8))
    story.append(Paragraph("Field Hardware Bill of Materials (BOM)", sec_style))
    story.append(bom_tbl)

    doc.build(story)
    return out_path


SLIDES_DATA = [
    {
        "tag": "01 / NOVELTY",
        "title": "Proactive Physics-Driven Speed Calming",
        "left_head": "What Makes GraminVega Different",
        "left": [
            "Replaces static speed signs & post-facto ₹8L radar challans with real-time prevention.",
            "Computes IRC:73 Stopping Sight Distance (SSD95) from Kalman uncertainty (v + 1.96σ_v).",
            "Auto-adapts friction (0.35 → 0.25) & reaction time (2.5s → 3.0s) in rain or night glare.",
            "Class-aware braking physics for 2-wheelers, cars, and heavy trucks/tractors.",
        ],
        "cards": [("190x", "Cheaper than radar gantries"), ("₹4,200", "Solar Edge-AI node BOM"), ("-23%", "Night glare MAE reduction")],
    },
    {
        "tag": "02 / THE PROBLEM",
        "title": "Rural Blind Curves & Over-Speeding Crisis",
        "left_head": "National Evidence (MoRTH 2024)",
        "left": [
            "70.8% of India's road deaths occur in rural areas; ~70% involve over-speeding.",
            "National Highways carry 36.6% of deaths on 31% of accidents—unlit curves & mixed traffic.",
            "Drivers misjudge stopping distance at night and in monsoon fog.",
            "₹8,00,000+ Doppler radar gantries cannot scale to lakhs of rural highway kilometers.",
        ],
        "cards": [("70.8%", "Deaths in rural areas"), ("46.2%", "Two-wheeler fatalities"), ("36.3", "Deaths per 100 crashes")],
    },
    {
        "tag": "03 / THE SOLUTION",
        "title": "How GraminVega Works: Camera → Physics → Beacon",
        "left_head": "4-Stage Edge-AI Pipeline",
        "left": [
            "1. Monocular 1080p Cam + 4-Point Road-Plane Homography (7m × 90m).",
            "2. YOLOv8n / Specular-Clamped MOG2 + Hungarian-Kalman Velocity & σ_v.",
            "3. IRC:73 SSD95 + Lateral Curve Skid Limit + 35 km/h VRU Protection Cap.",
            "4. HardwareBeaconBridge (LED) + Abrupt-Deceleration 108 Crash Alert.",
        ],
        "cards": [("135+ FPS", "CPU-only edge speed"), ("< 2 min", "4-pt site calibration"), ("0 W", "Grid power required")],
    },
    {
        "tag": "04 / CURRENT STAGE",
        "title": "Working PoC, 5 Indian Highways & Real Video AI",
        "left_head": "Verified Deliverables",
        "left": [
            "Live Cloud App: graminvega-road-safety.vercel.app (5 OSM corridors: NH55, NH48, NH44).",
            "Local Edge PoC: YOLOv8n + 3x3 Homography + Cropped Car 1/Car 2 Incident Log + CSV.",
            "13/13 pytest unit & property tests passing (0 warnings) + GitHub Actions CI.",
            "Includes advanced_its.py (DCP fog, DPDP blur, head-on TTC, LoRaWAN, iRAD SHA-256).",
        ],
        "cards": [("13 / 13", "Pytest passing (0 warn)"), ("5 Hwys", "Exact OSM + H.264 feeds"), ("42s", "H.264 real-footage demo")],
    },
    {
        "tag": "05 / HONEST RESULTS",
        "title": "Multi-Condition Benchmarks & Ablation",
        "left_head": "Observed Metrics (evaluate.py)",
        "left": [
            "Clear Day Curve: 75% recall (3/4), 7.90 km/h MAE, 135.9 FPS.",
            "Monsoon Fog/Rain: 100% recall (2/2), 11.40 km/h MAE, 90.8 FPS.",
            "Night Glare Ablation: Specular clamping cuts MAE 14.48 → 11.15 km/h (-23%).",
            "Known Failure: Low-mount pillar occlusion drops recall to 50% → fixed by 4.5m pole mount.",
        ],
        "cards": [("11.15", "Night MAE (km/h)"), ("100%", "Fog/Night recall"), ("4.5m", "Pole-mount occlusion fix")],
    },
    {
        "tag": "06 / SAFETY IMPACT",
        "title": "Measurable Road Safety Outcomes & KPIs",
        "left_head": "Target Corridor Impact",
        "left": [
            "Targets 25–40% reduction in excessive-speed blind-curve approaches.",
            "KPI 1: 85th-percentile approach speed drop (km/h) at treated blackspots.",
            "KPI 2: % of critical SSD95 violations calmed before curve entry.",
            "KPI 3: Reduction in head-on and run-off-road crashes over 6-month pilot.",
        ],
        "cards": [("25–40%", "Target speeding drop"), ("85th %ile", "Primary speed KPI"), ("24/7", "Incident CSV audit log")],
    },
    {
        "tag": "07 / FEASIBILITY",
        "title": "Deployment Economics: ₹4,200 vs ₹8,00,000+",
        "left_head": "Bill of Materials (Per Node)",
        "left": [
            "Raspberry Pi Zero 2W / Refurbished Edge SBC: ₹1,650.",
            "1080p Wide-Angle Camera + IP65 Weatherproof Housing: ₹850.",
            "10W Solar Panel + 12V LiFePO4 Battery + Charge Controller: ₹1,100.",
            "High-Brightness Amber/Red Solar LED Beacon + Relay: ₹600.",
        ],
        "cards": [("₹4,200", "Total GraminVega BOM"), ("₹8,00,000+", "Conventional Radar Gantry"), ("< 2 hrs", "Pole installation time")],
    },
    {
        "tag": "08 / SCALABILITY",
        "title": "Scaling Across Districts & NHAI Corridors",
        "left_head": "Corridor Deployment Model",
        "left": [
            "₹8 Lakh budget protects 1 radar gantry OR 190 rural blind curves.",
            "Zero-fiber architecture: optional LoRaWAN/4G batches anonymous violation heatmaps.",
            "Deployers: Gram Panchayats, State PWDs, NHAI concessionaires, District Collectors.",
            "Handles mixed Indian traffic: two-wheelers, cars, buses, and tractors.",
        ],
        "cards": [("190", "Curves per ₹8L budget"), ("NH-55", "Target Odisha pilot"), ("0", "Cloud lock-in required")],
    },
    {
        "tag": "09 / TEAM",
        "title": "Team & Technical Capabilities",
        "left_head": "Execution & Ownership",
        "left": [
            "Bhogathi Chaitanya Kumar Reddy — Edge-AI, Computer Vision & Transportation Physics.",
            "Built end-to-end: YOLOv8n + Kalman SSD95 + FastAPI + Vercel Cloud + GitHub CI.",
            "Full open-source reproducibility with zero proprietary dependencies.",
        ],
        "cards": [("Python/CV", "YOLOv8n + OpenCV"), ("Physics", "IRC:73 SSD95 Engine"), ("Cloud/Edge", "FastAPI + Vercel")],
    },
    {
        "tag": "10 / ROADMAP",
        "title": "Roadmap: From Working PoC to NH-55 Pilot",
        "left_head": "6-Month Execution Plan",
        "left": [
            "Month 1: Package IP65 solar enclosure + 4.5m pole mount + physical LED relay.",
            "Months 2–3: 10-node shadow pilot on NH-55 Odisha blind curves with State PWD/NHAI.",
            "Months 4–6: Add IR-pass night headlight clustering to cut night MAE below 5 km/h.",
            "Support Needed: Pilot permission on 5–10 rural blackspots & baseline speed logs.",
        ],
        "cards": [("M1", "IP65 Field Enclosure"), ("M2–3", "10-Node NH-55 Pilot"), ("M4–6", "IR Night Upgrade")],
    },
]


def build_pitch_pptx() -> Path:
    out_path = DOCS_DIR / "Pitch_Deck.pptx"
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    c_bg = RGBColor(10, 15, 25)
    c_card = RGBColor(18, 26, 42)
    c_accent = RGBColor(56, 189, 248)
    c_green = RGBColor(34, 197, 94)
    c_white = RGBColor(238, 244, 252)
    c_muted = RGBColor(148, 163, 184)

    for idx, s in enumerate(SLIDES_DATA, start=1):
        slide = prs.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = c_bg

        # Top accent strip
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
        bar.fill.solid()
        bar.fill.fore_color.rgb = c_accent
        bar.line.fill.background()

        # Tag
        tag_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.32), Inches(4.0), Inches(0.35))
        tp = tag_box.text_frame.paragraphs[0]
        tp.text = s["tag"]
        tp.font.name = "Calibri"
        tp.font.size = Pt(13)
        tp.font.bold = True
        tp.font.color.rgb = c_green

        # Title
        t_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.68), Inches(11.8), Inches(0.75))
        t_tf = t_box.text_frame
        t_tf.word_wrap = True
        tp0 = t_tf.paragraphs[0]
        tp0.text = s["title"]
        tp0.font.name = "Calibri"
        tp0.font.size = Pt(27)
        tp0.font.bold = True
        tp0.font.color.rgb = c_white

        # Left content card
        l_card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(1.65), Inches(8.05), Inches(4.95))
        l_card.fill.solid()
        l_card.fill.fore_color.rgb = c_card
        l_card.line.color.rgb = RGBColor(38, 52, 78)

        l_tb = slide.shapes.add_textbox(Inches(1.05), Inches(1.9), Inches(7.45), Inches(4.45))
        ltf = l_tb.text_frame
        ltf.word_wrap = True
        lh = ltf.paragraphs[0]
        lh.text = s["left_head"]
        lh.font.name = "Calibri"
        lh.font.size = Pt(18)
        lh.font.bold = True
        lh.font.color.rgb = c_accent
        lh.space_after = Pt(16)

        for b in s["left"]:
            p = ltf.add_paragraph()
            p.text = f"•  {b}"
            p.font.name = "Calibri"
            p.font.size = Pt(15.5)
            p.font.color.rgb = c_white
            p.space_after = Pt(14)

        # Right side: embed authentic engineering figure on Slide 3 & Slide 6, KPI cards on others
        fig_det = DOCS_DIR / "figures" / "real_yolov8_detection.png"
        fig_ssd = DOCS_DIR / "figures" / "irc73_ssd_curve.png"
        if idx == 3 and fig_det.exists():
            slide.shapes.add_picture(str(fig_det), Inches(8.95), Inches(1.85), width=Inches(3.75))
            cap = slide.shapes.add_textbox(Inches(8.95), Inches(4.15), Inches(3.75), Inches(0.6))
            cp = cap.text_frame.paragraphs[0]
            cp.text = "Real Highway Output: YOLOv8n + 4-Pt ROI + SSD95"
            cp.font.name = "Calibri"
            cp.font.size = Pt(12)
            cp.font.color.rgb = c_muted
        elif idx == 6 and fig_ssd.exists():
            slide.shapes.add_picture(str(fig_ssd), Inches(8.95), Inches(1.85), width=Inches(3.75))
            cap = slide.shapes.add_textbox(Inches(8.95), Inches(4.15), Inches(3.75), Inches(0.6))
            cp = cap.text_frame.paragraphs[0]
            cp.text = "IRC:73 SSD Curve (Dry f=0.35 vs Wet f=0.25)"
            cp.font.name = "Calibri"
            cp.font.size = Pt(12)
            cp.font.color.rgb = c_muted
        else:
            for ci, (big, desc) in enumerate(s["cards"]):
                top_y = Inches(1.65 + ci * 1.70)
                rc = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.05), top_y, Inches(3.55), Inches(1.50))
                rc.fill.solid()
                rc.fill.fore_color.rgb = c_card
                rc.line.color.rgb = c_accent

                rtb = slide.shapes.add_textbox(Inches(9.28), top_y + Inches(0.22), Inches(3.1), Inches(1.1))
                rtf = rtb.text_frame
                rtf.word_wrap = True
                p1 = rtf.paragraphs[0]
                p1.text = big
                p1.font.name = "Calibri"
                p1.font.size = Pt(28)
                p1.font.bold = True
                p1.font.color.rgb = c_accent
                p2 = rtf.add_paragraph()
                p2.text = desc
                p2.font.name = "Calibri"
                p2.font.size = Pt(13)
                p2.font.color.rgb = c_muted

        # Footer
        f_box = slide.shapes.add_textbox(Inches(0.75), Inches(6.92), Inches(11.8), Inches(0.35))
        fp = f_box.text_frame.paragraphs[0]
        fp.text = f"GraminVega  |  Road Safety Hackathon 2027 (IIT Madras)  |  Slide {idx} / {len(SLIDES_DATA)}"
        fp.font.name = "Calibri"
        fp.font.size = Pt(11.5)
        fp.font.color.rgb = c_muted

    prs.save(str(out_path))
    return out_path


def build_pitch_pdf() -> Path:
    out_path = DOCS_DIR / "Pitch_Deck.pdf"
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=landscape(A4),
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.45 * inch,
    )
    styles = getSampleStyleSheet()
    tag_style = ParagraphStyle("Tag", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#16a34a"), fontName="Helvetica-Bold")
    h_style = ParagraphStyle("SlideH", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#0f172a"), spaceAfter=12)
    b_style = ParagraphStyle("SlideB", parent=styles["Normal"], fontSize=12.5, leading=18.5, textColor=colors.HexColor("#1e293b"), spaceAfter=9)
    f_style = ParagraphStyle("SlideF", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"))

    story = []
    for idx, s in enumerate(SLIDES_DATA, start=1):
        story.append(Paragraph(s["tag"], tag_style))
        story.append(Paragraph(s["title"], h_style))
        bullets_flow = [Paragraph(f"<b>{s['left_head']}</b>", b_style)]
        for b in s["left"]:
            bullets_flow.append(Paragraph(f"&bull;&nbsp;&nbsp;{b}", b_style))

        fig_det = DOCS_DIR / "figures" / "real_yolov8_detection.png"
        fig_ssd = DOCS_DIR / "figures" / "irc73_ssd_curve.png"
        if idx == 3 and fig_det.exists():
            right_col = RLImage(str(fig_det), width=3.1 * inch, height=1.74 * inch)
        elif idx == 6 and fig_ssd.exists():
            right_col = RLImage(str(fig_ssd), width=3.1 * inch, height=1.78 * inch)
        else:
            kpi_rows = [[Paragraph(f"<font size=18 color='#0369a1'><b>{big}</b></font><br/><font size=9 color='#475569'>{desc}</font>", styles["Normal"])] for big, desc in s["cards"]]
            right_col = Table(kpi_rows, colWidths=[2.7 * inch])
            right_col.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f9ff")),
                        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#38bdf8")),
                        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bae6fd")),
                        ("TOPPADDING", (0, 0), (-1, -1), 11),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
                        ("LEFTPADDING", (0, 0), (-1, -1), 12),
                    ]
                )
            )

        layout = Table([[bullets_flow, right_col]], colWidths=[7.1 * inch, 3.1 * inch])
        layout.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(layout)
        story.append(Spacer(1, 18))
        story.append(Paragraph(f"GraminVega  |  Road Safety Hackathon 2027 (IIT Madras)  —  Slide {idx} / {len(SLIDES_DATA)}", f_style))
        if idx < len(SLIDES_DATA):
            story.append(PageBreak())

    doc.build(story)
    return out_path


if __name__ == "__main__":
    p1 = build_idea_pdf()
    p2 = build_pitch_pptx()
    p3 = build_pitch_pdf()
    print(f"Generated: {p1.name}, {p2.name}, {p3.name}")
