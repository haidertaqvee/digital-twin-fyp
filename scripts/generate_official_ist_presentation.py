"""
Generate the Official IST Department of Space Science FYP Title Defense Presentation.
Adheres strictly to the official IST Department of Space Science layout matching past-year defense slides:
- ENLARGED FONT SIZES across all slides for optimal auditorium & projector visibility
- Pure white background (#FFFFFF)
- Title Slide (Slide 1): Large centered bold black title (32pt), large metadata (14-16pt), centered IST logo at bottom
- Slide 2: Contents (15pt headings, 13pt sub-bullets)
- Slide 3: I. Introduction and Background (16pt bold headers, 14pt sub-bullets)
- Slide 4: II. Problem Statement (16pt bold headers, 14pt sub-bullets)
- Slide 5: III. Literature Review (13pt table headers, 12pt body cells)
- Slide 6: IV. Gap Analysis (13pt table headers, 11.5pt body cells)
- Slide 7: V. Objectives of the Study (15pt objective bullets, 18pt RQ header, 13.5pt questions)
- Slide 8: VI. Methodology Overview (18pt/15pt headers, 13pt bullets, 12pt flowchart boxes)
- Slide 9: VI. Methodology: Techniques & Tools (16pt headers, 13pt bullets)
- Slide 10: VII. Project Timeline (Embedded high-res Gantt Chart with 13.5pt subtext)
- Slide 11: VIII. Expected Outcomes (18pt bold primary bullets, 14.5pt sub-bullets)
- Slide 12: IX. Conclusion & References (16pt headers, 13.5pt citations, 18pt thank-you)
- All slides have the official 4-diamond motif, sky-blue footer text (11.5pt), slide numbering, and native presenter notes.
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ASSETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "assets"))
LOGO_PATH = os.path.join(ASSETS_DIR, "ist_logo.png")
GANTT_PATH = os.path.join(ASSETS_DIR, "project_timeline_gantt.png")

def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Official IST Space Science Color Palette
    BG_WHITE = RGBColor(255, 255, 255)
    TEXT_BLACK = RGBColor(17, 24, 39)       # Deep near-black
    TEXT_MUTED = RGBColor(71, 85, 105)      # Slate gray
    IST_BLUE = RGBColor(2, 132, 199)        # Primary sky blue (#0284C7)
    IST_MAROON = RGBColor(153, 0, 51)       # Official IST maroon (#990033)
    BORDER_LIGHT = RGBColor(226, 232, 240)  # Subtle divider gray
    TABLE_HEADER_BG = RGBColor(30, 41, 59)  # Dark slate for table headers

    def apply_base_template(slide, slide_num, is_title=False):
        # 1. White Background
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_WHITE
        bg.line.fill.background()

        if is_title:
            return  # Title slide has its own bespoke layout

        # 2. Add IST Logo in Top-Right
        if os.path.exists(LOGO_PATH):
            slide.shapes.add_picture(LOGO_PATH, Inches(10.7), Inches(0.35), width=Inches(2.0))

        # 3. Footer Divider Line
        f_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(6.88), Inches(11.733), Inches(0.015))
        f_line.fill.solid()
        f_line.fill.fore_color.rgb = BORDER_LIGHT
        f_line.line.fill.background()

        # 4. Left Footer: 4 Diamonds
        diamond_colors = [
            IST_MAROON,
            RGBColor(51, 65, 85),
            RGBColor(100, 116, 139),
            RGBColor(148, 163, 184)
        ]
        start_x = 0.8
        for i, col in enumerate(diamond_colors):
            dia = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(start_x + i * 0.26), Inches(6.98), Inches(0.16), Inches(0.16))
            dia.fill.solid()
            dia.fill.fore_color.rgb = col
            dia.line.fill.background()

        # 5. Center Footer Text (Enlarged to 11.5pt)
        footer_box = slide.shapes.add_textbox(Inches(2.5), Inches(6.92), Inches(8.333), Inches(0.38))
        tf = footer_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = "Department of Space Science – Final Year Project"
        p.font.size = Pt(11.5)
        p.font.color.rgb = IST_BLUE

        # 6. Right Footer: Slide Number (Enlarged to 11.5pt)
        num_box = slide.shapes.add_textbox(Inches(11.8), Inches(6.92), Inches(0.7), Inches(0.38))
        tf_num = num_box.text_frame
        p_num = tf_num.paragraphs[0]
        p_num.alignment = PP_ALIGN.RIGHT
        p_num.text = str(slide_num)
        p_num.font.size = Pt(11.5)
        p_num.font.color.rgb = IST_BLUE

    def add_centered_title(slide, title_text):
        # Enlarged Title (32pt)
        title_box = slide.shapes.add_textbox(Inches(1.2), Inches(0.45), Inches(10.933), Inches(0.95))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = title_text
        p.font.size = Pt(32)
        p.font.bold = True
        p.font.color.rgb = TEXT_BLACK
        return title_box

    def add_styled_table(slide, left, top, width, height, headers, data, col_widths=None, header_size=Pt(13), body_size=Pt(12)):
        num_rows = len(data) + 1
        num_cols = len(headers)
        table_shape = slide.shapes.add_table(num_rows, num_cols, left, top, width, height)
        table = table_shape.table

        if col_widths:
            for c_idx, w in enumerate(col_widths):
                table.columns[c_idx].width = w

        # Format Headers
        for c_idx, h in enumerate(headers):
            cell = table.cell(0, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = TABLE_HEADER_BG
            p = cell.text_frame.paragraphs[0]
            p.text = h
            p.alignment = PP_ALIGN.CENTER
            p.font.bold = True
            p.font.size = header_size
            p.font.color.rgb = RGBColor(255, 255, 255)

        # Format Data Rows
        for r_idx, row_values in enumerate(data):
            for c_idx, val in enumerate(row_values):
                cell = table.cell(r_idx + 1, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(255, 255, 255) if r_idx % 2 == 0 else RGBColor(248, 250, 252)
                p = cell.text_frame.paragraphs[0]
                p.text = val
                p.font.size = body_size
                p.font.color.rgb = TEXT_BLACK
                # Year column centered, others left aligned
                if headers[c_idx] == "Year of Publication":
                    p.alignment = PP_ALIGN.CENTER
                    p.font.bold = True
                else:
                    p.alignment = PP_ALIGN.LEFT

        return table_shape

    def set_notes(slide, notes_str):
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        tf.text = notes_str

    # =========================================================================
    # SLIDE 1: Title Slide (Enlarged Fonts)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    apply_base_template(s1, 1, is_title=True)

    t_box = s1.shapes.add_textbox(Inches(0.8), Inches(0.9), Inches(11.733), Inches(2.2))
    tf1 = t_box.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    p1.text = "Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery"
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_BLACK

    meta_box = s1.shapes.add_textbox(Inches(1.2), Inches(3.15), Inches(10.933), Inches(2.5))
    tf_meta = meta_box.text_frame
    tf_meta.word_wrap = True

    lines = [
        ("Name:", Pt(14), False, TEXT_BLACK, 0),
        ("Mashaf Majeed Janjua", Pt(16), True, TEXT_BLACK, 3),
        ("Haider Taqveen", Pt(16), True, TEXT_BLACK, 2),
        ("Batch: SS 12", Pt(14), True, TEXT_BLACK, 4),
        ("Registration No. :", Pt(14), False, TEXT_BLACK, 4),
        ("230601017 - 230601020", Pt(15), True, TEXT_BLACK, 2),
        ("Specialization / Research Domain : Remote Sensing & GIS (RS/GIS)", Pt(14), True, TEXT_BLACK, 6),
        ("Supervisor: Dr. Munawar Ali Shah", Pt(16), True, TEXT_BLACK, 5),
    ]

    for i, (txt, sz, bld, col, spc) in enumerate(lines):
        p = tf_meta.paragraphs[0] if i == 0 else tf_meta.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.text = txt
        p.font.size = sz
        p.font.bold = bld
        p.font.color.rgb = col
        p.space_before = Pt(spc)

    if os.path.exists(LOGO_PATH):
        s1.shapes.add_picture(LOGO_PATH, Inches(5.066), Inches(5.80), width=Inches(3.2))

    set_notes(s1, "TIME: 0:00 - 0:45 (45s)\nPRESENTER: Haider\nSCRIPT: Respected Committee Members and Supervisor Dr. Munawar Ali Shah, Assalam-o-Alaikum. Today, Mashaf and I present our Final Year Project title defense: 'Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery'. This study bridges Space Science Earth Observation, 3D Geometrical Reconstruction, and Autonomous Flight Simulation into a unified academic framework.")

    # =========================================================================
    # SLIDE 2: Contents (Enlarged Fonts)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    apply_base_template(s2, 2)
    add_centered_title(s2, "Contents")

    agenda_box = s2.shapes.add_textbox(Inches(1.8), Inches(1.45), Inches(9.8), Inches(5.2))
    tfa = agenda_box.text_frame
    tfa.word_wrap = True

    agenda_items = [
        ("I.", "Introduction and Background", True, 0),
        ("II.", "Problem Statement", True, 3),
        ("III.", "Literature Review", True, 3),
        ("IV.", "Research Gaps / Gap Analysis", True, 3),
        ("V.", "Objectives of the Study", True, 3),
        ("VI.", "Methodology", True, 3),
        ("   ❖", "Methodology Overview & Flowchart", False, 1.5),
        ("   ❖", "Data Preprocessing & Modeling Techniques", False, 1.5),
        ("   ❖", "Tools and Technologies", False, 1.5),
        ("VII.", "Project Timeline", True, 3),
        ("VIII.", "Expected Outcomes", True, 3),
        ("IX.", "Conclusion & References", True, 3),
    ]

    for i, (num, text, is_head, space) in enumerate(agenda_items):
        p = tfa.paragraphs[0] if i == 0 else tfa.add_paragraph()
        p.space_before = Pt(space)

        r_num = p.add_run()
        r_num.text = f"{num:<6} "
        r_num.font.bold = True
        r_num.font.size = Pt(15 if is_head else 13)
        r_num.font.color.rgb = TEXT_BLACK if is_head else IST_BLUE

        r_text = p.add_run()
        r_text.text = text
        r_text.font.bold = is_head
        r_text.font.size = Pt(15 if is_head else 13)
        r_text.font.color.rgb = TEXT_BLACK if is_head else RGBColor(51, 65, 85)

    set_notes(s2, "TIME: 0:45 - 1:15 (30s)\nPRESENTER: Haider\nSCRIPT: Here is our defense agenda. We will begin with the Introduction and Background, followed by the Problem Statement, Literature Review, and Research Gaps. We will then present the Objectives of the Study and our multi-stage Methodology. Finally, we will cover the Project Timeline, Expected Outcomes, and Conclusion.")

    # =========================================================================
    # SLIDE 3: I. Introduction and Background (Enlarged Fonts)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    apply_base_template(s3, 3)
    add_centered_title(s3, "Introduction and Background")

    body_box3 = s3.shapes.add_textbox(Inches(0.9), Inches(1.50), Inches(11.5), Inches(5.1))
    tf3 = body_box3.text_frame
    tf3.word_wrap = True

    intro_points = [
        ("The Rise of Autonomous Aerial Systems:", [
            "Cooperative multi-UAV swarms are replacing single drones for rapid disaster response, structural damage inspection, and search-and-rescue.",
            "Operations require low-altitude flight through complex urban and suburban corridors."
        ]),
        ("The Urban Canyon & Low-Altitude Environmental Hazards:", [
            "Low-altitude flight (10m–50m) encounters dense structural obstacles (buildings) and macro-environmental hazards (tree canopies, towers).",
            "Tall structures cause severe GNSS multipath reflections and satellite signal occlusion below rooflines; swarms must navigate via onboard spatial perception."
        ]),
        ("The Simulation Imperative:", [
            "Testing multi-agent swarms directly on real physical hardware risks catastrophic crashes into buildings and vegetation canopy.",
            "High-fidelity virtual simulation is the mandatory prerequisite before real-world autonomous deployment."
        ]),
        ("3D Geospatial Digital Twins from Satellite Data:", [
            "A metric-accurate, georeferenced 3D replica of real-world terrain, building geometry, and environmental canopy obstacles synthesized directly from Earth observation data.",
            "Connects space-based remote sensing directly to autonomous robotics simulation."
        ])
    ]

    p_idx = 0
    for header, bullets in intro_points:
        p = tf3.paragraphs[0] if p_idx == 0 else tf3.add_paragraph()
        p_idx += 1
        p.text = "•  " + header
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = TEXT_BLACK
        p.space_before = Pt(7 if p_idx > 1 else 0)

        for b in bullets:
            p_sub = tf3.add_paragraph()
            p_idx += 1
            p_sub.text = "    •  " + b
            p_sub.font.size = Pt(14)
            p_sub.font.color.rgb = RGBColor(51, 65, 85)
            p_sub.space_before = Pt(2.5)

    set_notes(s3, "TIME: 1:15 - 2:00 (45s)\nPRESENTER: Haider\nSCRIPT: In low-altitude urban disaster zones, drones cannot rely on GPS because buildings cause multipath reflection and signal occlusion. Furthermore, low-altitude flight corridors contain not just concrete buildings, but dense tree canopies and environmental obstacles. Autonomous swarms must navigate using onboard spatial perception. However, developing swarm autonomy directly on physical drone hardware risks catastrophic crashes into buildings and foliage. We need physics-grounded simulation. A 3D Geospatial Digital Twin provides the bridge: it transforms overhead satellite data into a true-to-scale, collision-ready 3D virtual proving ground containing buildings, terrain, and tree canopies.")

    # =========================================================================
    # SLIDE 4: II. Problem Statement (Enlarged Fonts)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    apply_base_template(s4, 4)
    add_centered_title(s4, "Problem Statement")

    body_box4 = s4.shapes.add_textbox(Inches(0.9), Inches(1.50), Inches(11.5), Inches(5.1))
    tf4 = body_box4.text_frame
    tf4.word_wrap = True

    prob_points = [
        ("Limitations of Traditional 3D City Reconstruction:", [
            "Current 3D urban modeling relies on costly airborne LiDAR surveys or manual CAD drafting that takes weeks.",
            "Lacks automated scalability for rapid emergency disaster response and mission planning."
        ]),
        ("The Disconnect Between Remote Sensing and Robotics:", [
            "Satellite remote sensing workflows traditionally terminate at 2D raster footprint maps without generating watertight 3D simulation assets.",
            "Robotics simulators (e.g. Gazebo, Webots) rely on flat synthetic planes with no real geographic correspondence or elevation terrain."
        ]),
        ("The Omission of Environmental Macro-Obstacles (Trees & Foliage):", [
            "Existing drone simulators focus almost exclusively on bare building boxes and ignore vegetation canopies and environmental obstacles.",
            "This creates a critical Sim-to-Real gap—real low-altitude UAVs crash into trees and foliage if obstacles are omitted from the digital twin."
        ]),
        ("Formal Problem Statement:", [
            "\"There is currently no open, automated pipeline that extracts high-resolution building footprints and vegetative canopy obstacles from optical satellite imagery, integrates elevation priors, reconstructs a watertight 3D digital twin, and deploys it for closed-loop multi-UAV swarm simulation.\""
        ])
    ]

    p_idx = 0
    for header, bullets in prob_points:
        p = tf4.paragraphs[0] if p_idx == 0 else tf4.add_paragraph()
        p_idx += 1
        p.text = "•  " + header
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = TEXT_BLACK
        p.space_before = Pt(7 if p_idx > 1 else 0)

        for b in bullets:
            p_sub = tf4.add_paragraph()
            p_idx += 1
            p_sub.text = "    •  " + b
            p_sub.font.size = Pt(14)
            p_sub.font.color.rgb = RGBColor(51, 65, 85)
            p_sub.space_before = Pt(2.5)

    set_notes(s4, "TIME: 2:00 - 2:45 (45s)\nPRESENTER: Haider\nSCRIPT: Here is the core problem: Traditional 3D modeling takes weeks and is unscalable. In academia, remote sensing researchers extract 2D building masks but stop there, while robotics researchers test swarms in synthetic flat game boxes. Crucially, existing simulators omit environmental obstacles like trees and vegetation canopies, creating a dangerous Sim-to-Real gap where drones that fly in simulation would crash into trees in the real world. Our problem is to build an open, automated pipeline from satellite pixels to a real-time multi-UAV simulation testbed modeling buildings, terrain, and tree canopy obstacles.")

    # =========================================================================
    # SLIDE 5: III. Literature Review (Enlarged Fonts: 13pt header / 12pt body)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    apply_base_template(s5, 5)
    add_centered_title(s5, "Literature Review")

    lit_headers = ["Title / Research Focus", "Year of Publication", "Summary"]
    lit_data = [
        [
            "Automated Building Footprint Extraction from Satellite Imagery (Deep Learning Segmentation)",
            "2021",
            "Applied deep learning segmentation models to high-resolution satellite imagery; demonstrated effective feature extraction but stopped at 2D raster masks without 3D geometry extrusion."
        ],
        [
            "Soil-Adjusted Vegetation Index (SAVI) for Urban Canopy Mapping (Hu & Hu)",
            "2020",
            "Utilized multispectral Near-Infrared and Red bands to delineate vegetative canopy; stopped at 2D density maps without 3D obstacle synthesis for flight simulation."
        ],
        [
            "Global 3D Building Heights and LoD1 Models (GlobalBuildingAtlas)",
            "2024",
            "Compiled regional building height tables globally; established baseline priors for urban morphology but lacked terrain anchoring and real-time physics simulation."
        ],
        [
            "Physics-Based Simulation for Multi-Agent UAV Navigation (Unreal Engine / Swarm Simulators)",
            "2023",
            "Utilized game engine physics for collision modeling; however, relied on synthetic maps or abstract obstacles without real geographic terrain and tree canopies."
        ]
    ]

    col_widths_lit = [Inches(4.3), Inches(1.8), Inches(5.633)]
    add_styled_table(s5, Inches(0.8), Inches(1.5), Inches(11.733), Inches(5.0), lit_headers, lit_data, col_widths_lit, header_size=Pt(13), body_size=Pt(12))

    set_notes(s5, "TIME: 2:45 - 3:30 (45s)\nPRESENTER: Mashaf (Handover)\nSCRIPT: Thank you Haider. In our Literature Review, we examine four foundational research domains in the table: First, deep learning segmentation for extracting building outlines from satellite photos. Second, multispectral vegetation indexing by Hu and Hu for isolating tree canopies. Third, GlobalBuildingAtlas which provides height priors globally. And fourth, physics simulation for drone swarm coordination. Notice that each study addresses one isolated component, leaving a clear research gap in creating holistic, obstacle-complete digital twins.")

    # =========================================================================
    # SLIDE 6: IV. Gap Analysis (Enlarged Fonts: 13pt header / 11.5pt body)
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    apply_base_template(s6, 6)
    add_centered_title(s6, "Gap Analysis")

    gap_headers = ["Existing Research", "Identified Gaps", "How Our Project Fills the Gap"]
    gap_data = [
        [
            "Remote Sensing Footprint Models (Deep Learning Segmentation)",
            "Workflows stop at 2D raster footprint masks; no automated path to watertight 3D simulation meshes.",
            "Develops an end-to-end automated pipeline linking satellite imagery to procedural 3D meshes in Blender."
        ],
        [
            "Omission of Environmental Obstacles: Trees & Foliage (Hu & Hu, 2020)",
            "Simulators model only building boxes and omit trees; real low-altitude drones collide with vegetative canopies.",
            "Extracts tree canopy clusters via multispectral vegetation indexing and instantiates 3D bounding obstacles on terrain."
        ],
        [
            "Monocular Satellite 3D Studies (GBA, 2024; Shadow Geometry)",
            "Monocular imagery lacks stereo parallax; past studies rely on unvalidated height assumptions.",
            "Fuses bare-earth DEM terrain with height priors and shadow geometry, validated by USGS 3DEP LiDAR."
        ],
        [
            "Standard Robotics Simulators: Gazebo, Webots (Prodhan et al., 2021)",
            "Assume flat, zero-elevation ground planes; omit real geographic topography and elevation contours.",
            "Integrates true DEM bare-earth terrain into Unreal Engine 5 with rigid-body collision boundaries."
        ],
        [
            "Multi-Agent Swarm Navigation in Synthetic Arenas (Yu et al., 2022)",
            "Swarm algorithms are tested on abstract toy grids, lacking photogrammetric urban realism and obstacle density.",
            "Evaluates cooperative multi-UAV path planning in a metric-accurate city digital twin with building and tree obstacles."
        ]
    ]

    col_widths_gap = [Inches(3.5), Inches(4.0), Inches(4.233)]
    add_styled_table(s6, Inches(0.8), Inches(1.45), Inches(11.733), Inches(5.1), gap_headers, gap_data, col_widths_gap, header_size=Pt(13), body_size=Pt(11.5))

    set_notes(s6, "TIME: 3:30 - 4:15 (45s)\nPRESENTER: Mashaf\nSCRIPT: Here is our structured Gap Analysis. We address five specific gaps: First, the disconnect between 2D satellite feature extraction and 3D simulation assets. Second, the dangerous omission of trees and vegetation canopy in existing simulators—we solve this by extracting tree clusters using multispectral indexing and generating 3D canopy collision volumes. Third, monocular satellite height ambiguity, solved by fusing bare-earth DEMs with height priors, validated against USGS 3DEP LiDAR. Fourth, flat simulation planes, solved by DEM terrain modeling. And fifth, testing multi-agent swarms in realistic urban obstacle fields.")

    # =========================================================================
    # SLIDE 7: V. Objectives of the Study (Enlarged Fonts: 15pt bullets / 18pt RQ / 13.5pt questions)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    apply_base_template(s7, 7)
    add_centered_title(s7, "Objectives of the Study")

    body_box7 = s7.shapes.add_textbox(Inches(0.9), Inches(1.45), Inches(11.5), Inches(5.1))
    tf7 = body_box7.text_frame
    tf7.word_wrap = True

    obj_items = [
        "Build an automated pipeline to extract building footprints and isolate vegetative canopy clusters (via SAVI multispectral indexing) from high-resolution satellite imagery.",
        "Integrate bare-earth digital elevation models (DEM) with structural height priors to model ground terrain and metric vertical elevations.",
        "Generate watertight 3D digital twin meshes procedurally—anchoring extruded buildings and 3D tree canopy obstacle volumes onto the DEM terrain surface.",
        "Configure the reconstructed 3D digital twin in Unreal Engine 5 with physics-enabled collision boundaries for buildings, terrain, and vegetation.",
        "Simulate a cooperative multi-UAV swarm to evaluate collision avoidance, path planning, and area coverage around complex urban obstacles."
    ]

    for i, item in enumerate(obj_items):
        p = tf7.paragraphs[0] if i == 0 else tf7.add_paragraph()
        p.text = "•  " + item
        p.font.size = Pt(15)
        p.font.color.rgb = TEXT_BLACK
        p.space_before = Pt(5)

    p_rq_head = tf7.add_paragraph()
    p_rq_head.alignment = PP_ALIGN.CENTER
    p_rq_head.text = "Research Questions"
    p_rq_head.font.size = Pt(18)
    p_rq_head.font.bold = True
    p_rq_head.font.color.rgb = TEXT_BLACK
    p_rq_head.space_before = Pt(16)
    p_rq_head.space_after = Pt(6)

    rq_items = [
        "1. How accurately can building footprints and vegetative canopy obstacles be delineated from optical satellite imagery using automated methods?",
        "2. How can monocular satellite imagery, canopy masks, and elevation models be fused to reconstruct metric 3D building and obstacle geometry?",
        "3. How can the reconstructed 3D digital twin be deployed in a physics engine to benchmark multi-agent UAV cooperative navigation around complex obstacles?"
    ]

    for rq in rq_items:
        p_rq = tf7.add_paragraph()
        p_rq.text = rq
        p_rq.font.size = Pt(13.5)
        p_rq.font.color.rgb = RGBColor(51, 65, 85)
        p_rq.space_before = Pt(4)

    set_notes(s7, "TIME: 4:15 - 5:00 (45s)\nPRESENTER: Mashaf\nSCRIPT: Our project is organized around five clear, sequential objectives and three research questions. We extract 2D building footprints and vegetative canopies, model elevations from open DEMs, procedurally extrude 3D meshes and tree obstacle volumes, configure the twin in Unreal Engine 5, and demonstrate multi-UAV swarm flight around both buildings and vegetation. Notice how directly our objectives map to the research questions.")

    # =========================================================================
    # SLIDE 8: VI. Methodology Overview (Enlarged Fonts: 18/15pt headers, 13pt bullets, 13pt boxes)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    apply_base_template(s8, 8)
    add_centered_title(s8, "Methodology Overview")

    # Left Side: Text Box (Multi-Phase Approach & Data Collection)
    left_box = s8.shapes.add_textbox(Inches(0.9), Inches(1.45), Inches(6.8), Inches(5.1))
    tfl = left_box.text_frame
    tfl.word_wrap = True

    p_mo = tfl.paragraphs[0]
    p_mo.text = "Methodology Overview"
    p_mo.font.size = Pt(18)
    p_mo.font.bold = True
    p_mo.font.color.rgb = TEXT_BLACK

    p_mo_sub = tfl.add_paragraph()
    p_mo_sub.text = "Multi-phase approach:"
    p_mo_sub.font.size = Pt(15)
    p_mo_sub.font.bold = True
    p_mo_sub.font.color.rgb = TEXT_BLACK
    p_mo_sub.space_before = Pt(4)

    phases = [
        "Stage 1: Geospatial Feature Extraction (Building Footprints & Tree Canopies)",
        "Stage 2: Elevation Modeling & 3D Reconstruction (DEM Terrain, Heights & LiDAR)",
        "Stage 3: Unreal Engine 5 Simulation Setup (Real-Time Physics & Colliders)",
        "Stage 4: Multi-UAV Swarm Simulation & Navigation Evaluation"
    ]
    for ph in phases:
        p_ph = tfl.add_paragraph()
        p_ph.text = "• " + ph
        p_ph.font.size = Pt(13)
        p_ph.font.color.rgb = RGBColor(51, 65, 85)
        p_ph.space_before = Pt(3)

    p_dc = tfl.add_paragraph()
    p_dc.text = "Data Collection & Sources:"
    p_dc.font.size = Pt(17)
    p_dc.font.bold = True
    p_dc.font.color.rgb = TEXT_BLACK
    p_dc.space_before = Pt(12)

    sources = [
        ("Satellite Imagery:", "High-resolution optical satellite imagery (0.3m GSD) with multispectral NIR/Red bands."),
        ("Digital Elevation Data:", "Open bare-earth Digital Elevation Models (AWS Terrarium / USGS DEM) for terrain."),
        ("Prior & Validation Data:", "GlobalBuildingAtlas (GBA) height tables and USGS 3DEP airborne LiDAR point clouds.")
    ]
    for src_head, src_body in sources:
        p_s = tfl.add_paragraph()
        p_s.text = f"• {src_head} {src_body}"
        p_s.font.size = Pt(12.5)
        p_s.font.color.rgb = RGBColor(51, 65, 85)
        p_s.space_before = Pt(3)

    # Right Side: Vertical Flowchart (4 Clean Proposal Stages: 13pt bold)
    flowchart_items = [
        "1. Geospatial Feature Extraction\n(Buildings & Tree Canopies)",
        "2. Elevation Modeling & 3D Extrusion\n(DEM Terrain, Heights & 3D Meshes)",
        "3. Unreal Engine 5 Digital Twin Setup\n(Physics Collision Boundaries)",
        "4. Multi-UAV Swarm Simulation\n& Navigation Evaluation"
    ]

    box_left = Inches(8.1)
    box_width = Inches(4.4)
    box_height = Inches(0.82)
    arrow_height = Inches(0.26)
    start_top = Inches(1.60)

    for idx, f_text in enumerate(flowchart_items):
        y_pos = start_top + idx * (box_height + arrow_height)

        shape = s8.shapes.add_shape(MSO_SHAPE.RECTANGLE, box_left, y_pos, box_width, box_height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = BG_WHITE
        shape.line.color.rgb = TEXT_BLACK
        shape.line.width = Pt(1.5)

        tf_s = shape.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_top = tf_s.margin_right = tf_s.margin_bottom = Inches(0.05)
        p_box = tf_s.paragraphs[0]
        p_box.alignment = PP_ALIGN.CENTER
        p_box.text = f_text
        p_box.font.size = Pt(12.5)
        p_box.font.bold = True
        p_box.font.color.rgb = TEXT_BLACK

        if idx < len(flowchart_items) - 1:
            arrow_y = y_pos + box_height + Inches(0.02)
            arrow = s8.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, box_left + (box_width - Inches(0.24)) / 2, arrow_y, Inches(0.24), arrow_height - Inches(0.04))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = TEXT_BLACK
            arrow.line.fill.background()

    set_notes(s8, "TIME: 5:00 - 5:45 (45s)\nPRESENTER: Mashaf\nSCRIPT: As shown on the flowchart on the right, our methodology follows the four structured stages outlined in our proposal: First, we extract building footprints and tree canopy clusters from satellite imagery. Second, we integrate bare-earth DEM terrain with building height priors and shadow geometry, validating against public USGS LiDAR data, and extrude solid 3D meshes in Blender. Third, we import the 3D twin into Unreal Engine 5 with collision hulls. Fourth, we simulate cooperative multi-UAV flight and benchmark navigation.")

    # =========================================================================
    # SLIDE 9: VI. Methodology: Techniques & Tools (Jargon-free, Proposal-aligned, 16pt headers / 12.5pt bullets)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    apply_base_template(s9, 9)
    add_centered_title(s9, "Methodology: Techniques & Tools")

    body_box9 = s9.shapes.add_textbox(Inches(0.9), Inches(1.42), Inches(11.5), Inches(5.15))
    tf9 = body_box9.text_frame
    tf9.word_wrap = True

    # 1. Data Preprocessing & Feature Extraction Techniques
    p_dp = tf9.paragraphs[0]
    p_dp.text = "Data Preprocessing & Feature Extraction Techniques"
    p_dp.font.size = Pt(15.5)
    p_dp.font.bold = True
    p_dp.font.color.rgb = TEXT_BLACK

    dp_bullets = [
        "Satellite image preparation: Image cropping, tiling, and geographic coordinate alignment for deep learning processing.",
        "Building footprint extraction: Deep learning semantic segmentation to detect and delineate building outlines (modular baseline open to state-of-the-art models).",
        "Vegetation canopy mapping: Multispectral vegetation indexing (SAVI) using Near-Infrared and Red bands to isolate tree canopies.",
        "Vector boundary regularization: Straightening edges and squaring corners into clean, orthogonal building footprints."
    ]
    for b in dp_bullets:
        p = tf9.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12.5)
        p.font.color.rgb = RGBColor(51, 65, 85)
        p.space_before = Pt(2)

    # 2. Elevation Modeling & 3D Reconstruction Techniques
    p_ai = tf9.add_paragraph()
    p_ai.text = "Elevation Modeling & 3D Reconstruction Techniques"
    p_ai.font.size = Pt(15.5)
    p_ai.font.bold = True
    p_ai.font.color.rgb = TEXT_BLACK
    p_ai.space_before = Pt(7)

    ai_bullets = [
        "Terrain elevation modeling: Sampling bare-earth Digital Elevation Models (DEM) to establish metric ground terrain.",
        "Building height estimation: Combining building height database priors (GlobalBuildingAtlas) with solar shadow geometry.",
        "LiDAR ground-truth validation: Benchmarking estimated building heights against public high-precision airborne LiDAR data (USGS 3DEP).",
        "Procedural 3D mesh generation: Automated Blender Python scripting to extrude watertight building meshes and 3D tree canopy volumes onto terrain."
    ]
    for b in ai_bullets:
        p = tf9.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12.5)
        p.font.color.rgb = RGBColor(51, 65, 85)
        p.space_before = Pt(2)

    # 3. Tools and Technologies
    p_tt = tf9.add_paragraph()
    p_tt.text = "Tools and Technologies"
    p_tt.font.size = Pt(15.5)
    p_tt.font.bold = True
    p_tt.font.color.rgb = TEXT_BLACK
    p_tt.space_before = Pt(7)

    tt_bullets = [
        ("AI & Deep Learning:", "Python, PyTorch (deep learning segmentation models & numerical processing)."),
        ("GIS & Remote Sensing:", "QGIS, GDAL, GeoPandas, Rasterio (spatial data processing & coordinate systems)."),
        ("3D Modeling & Automation:", "Blender Python API (bpy) for automated 3D mesh extrusion."),
        ("Physics Simulation Engine:", "Unreal Engine 5 (Chaos Physics, multi-drone flight dynamics, collision hulls)."),
        ("Swarm Navigation Algorithms:", "Multi-Agent Reinforcement Learning and 3D A* Pathfinding."),
        ("Core Data Sources:", "SpaceNet 2 (WorldView-3), AWS Terrarium DEM, GlobalBuildingAtlas, USGS 3DEP LiDAR.")
    ]
    for k, v in tt_bullets:
        p = tf9.add_paragraph()
        p.text = f"• {k} {v}"
        p.font.size = Pt(12.5)
        p.font.color.rgb = RGBColor(51, 65, 85)
        p.space_before = Pt(2)

    set_notes(s9, "TIME: 5:45 - 6:30 (45s)\nPRESENTER: Mashaf\nSCRIPT: On this slide, we present the core techniques and software tools across our methodology, strictly aligned with our project proposal. For feature extraction, we prepare satellite imagery and apply deep learning semantic segmentation. We keep our segmentation pipeline modular so we can evaluate and adapt newer, higher-accuracy vision models without disrupting the rest of the workflow. In parallel, we use multispectral vegetation indexing to isolate tree canopy clusters, and regularize the vector boundaries into clean building outlines. For 3D reconstruction, we model ground terrain using bare-earth DEMs, estimate building heights combining database priors with shadow analysis, and validate our heights against public airborne LiDAR data. Blender scripts procedurally extrude solid 3D meshes and place 3D tree obstacles onto the terrain. Finally, Unreal Engine 5 handles real-time physics and multi-drone swarm navigation. All tools—Python, PyTorch, QGIS, Blender, and Unreal Engine—are open-source and run locally on our university workstations.")

    # =========================================================================
    # SLIDE 10: VII. Project Timeline (Enlarged Subtext to 13.5pt)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    apply_base_template(s10, 10)
    add_centered_title(s10, "Project Timeline")

    if os.path.exists(GANTT_PATH):
        s10.shapes.add_picture(GANTT_PATH, Inches(1.666), Inches(1.45), width=Inches(10.0))

    sub_box10 = s10.shapes.add_textbox(Inches(0.8), Inches(6.05), Inches(11.733), Inches(0.75))
    tf10 = sub_box10.text_frame
    tf10.word_wrap = True
    p_p1 = tf10.paragraphs[0]
    p_p1.alignment = PP_ALIGN.CENTER
    p_p1.text = "Phase 1: FYP-I (Fall 2026) — Data Prep, SAVI Vegetation Mapping & 3D Reconstruction  |  Phase 2: FYP-II (Spring 2027) — Simulation & Final Thesis"
    p_p1.font.size = Pt(13.5)
    p_p1.font.bold = True
    p_p1.font.color.rgb = TEXT_BLACK

    set_notes(s10, "TIME: 6:30 - 7:15 (45s)\nPRESENTER: Mashaf\nSCRIPT: Here is our Project Timeline Gantt Chart. The schedule is structured across the 8-month FYP window. Phase 1 during Semester 7 covers literature review, satellite data preprocessing, SAVI vegetation canopy extraction, and automated 3D mesh reconstruction. Phase 2 during Semester 8 transitions to Unreal Engine 5 simulation setup, multi-drone flight dynamics, swarm navigation benchmarks around obstacles, and final thesis write-up.")

    # =========================================================================
    # SLIDE 11: VIII. Expected Outcomes (Enlarged Fonts: 18pt primary / 14.5pt sub)
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    apply_base_template(s11, 11)
    add_centered_title(s11, "Expected Outcomes")

    body_box11 = s11.shapes.add_textbox(Inches(0.9), Inches(1.50), Inches(11.5), Inches(5.1))
    tf11 = body_box11.text_frame
    tf11.word_wrap = True

    p_e1 = tf11.paragraphs[0]
    p_e1.text = "• Automated 3D geospatial digital twin reconstruction pipeline."
    p_e1.font.size = Pt(18)
    p_e1.font.bold = True
    p_e1.font.color.rgb = TEXT_BLACK

    p_e2 = tf11.add_paragraph()
    p_e2.text = "• High-resolution, metric-accurate 3D virtual environment with DEM terrain, buildings, and tree canopy obstacles."
    p_e2.font.size = Pt(18)
    p_e2.font.bold = True
    p_e2.font.color.rgb = TEXT_BLACK
    p_e2.space_before = Pt(12)

    p_e3 = tf11.add_paragraph()
    p_e3.text = "• Interactive multi-UAV swarm simulation testbed with collision dynamics:"
    p_e3.font.size = Pt(18)
    p_e3.font.bold = True
    p_e3.font.color.rgb = TEXT_BLACK
    p_e3.space_before = Pt(12)

    sub_e3 = [
        "Cooperative search-and-rescue path planning around buildings and vegetation",
        "Low-altitude collision-free flight corridors navigating environmental obstacles",
        "Simulated LiDAR proximity sensing & dynamic obstacle avoidance",
        "Quantitative benchmarking against standard 3D graph search (A*)"
    ]
    for sub in sub_e3:
        p_sub = tf11.add_paragraph()
        p_sub.text = "    • " + sub
        p_sub.font.size = Pt(14.5)
        p_sub.font.color.rgb = RGBColor(51, 65, 85)
        p_sub.space_before = Pt(3)

    p_e4 = tf11.add_paragraph()
    p_e4.text = "• Thesis (written report) & open-source research repository"
    p_e4.font.size = Pt(18)
    p_e4.font.bold = True
    p_e4.font.color.rgb = TEXT_BLACK
    p_e4.space_before = Pt(14)

    set_notes(s11, "TIME: 7:15 - 8:00 (45s)\nPRESENTER: Haider (Handover)\nSCRIPT: In summary, our deliverables include an automated 3D reconstruction pipeline, a metric-accurate 3D digital twin combining buildings, DEM terrain, and tree canopy obstacles, an interactive multi-UAV swarm simulation testbed, and our completed thesis. Academically, this project highlights how Space Science satellite observations can directly drive autonomous drone simulation in realistic obstacle environments, creating a permanent research asset for IST.")

    # =========================================================================
    # SLIDE 12: IX. Conclusion & References (Enlarged Fonts: 16pt headers / 13.5pt citations / 18pt thanks)
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    apply_base_template(s12, 12)
    add_centered_title(s12, "Conclusion & References")

    body_box12 = s12.shapes.add_textbox(Inches(0.9), Inches(1.45), Inches(11.5), Inches(5.1))
    tf12 = body_box12.text_frame
    tf12.word_wrap = True

    concl_points = [
        ("Summary Takeaways:", [
            "Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery.",
            "Holistic Modeling: Incorporates bare-earth DEM terrain, extruded buildings, and 3D vegetative canopy obstacles.",
            "Well-Defined & Feasible: Structured across two clear academic semesters with explicit scope boundaries.",
            "High Academic Relevance: Rooted in Space Science Earth Observation with direct applications in disaster management and robotics."
        ]),
        ("Key Academic References:", [
            "Van Etten, A., et al. (2018). SpaceNet: A Remote Sensing Dataset and Challenge Series for Geospatial AI. IEEE.",
            "Hu, X., & Hu, J. (2020). Soil-Adjusted Vegetation Index (SAVI) for Urban Microclimate and Vegetation Density Mapping. RSE.",
            "Yu, C., Velu, A., Vinitsky, E., Gao, J., Wang, Y., Bayen, A., & Wu, Y. (2022). The Surprising Effectiveness of PPO. NeurIPS.",
            "GlobalBuildingAtlas (2024). Global 3D Building Heights and LoD1 Models."
        ])
    ]

    p_idx = 0
    for header, bullets in concl_points:
        p = tf12.paragraphs[0] if p_idx == 0 else tf12.add_paragraph()
        p_idx += 1
        p.text = "•  " + header
        p.font.size = Pt(16)
        p.font.bold = True
        p.font.color.rgb = TEXT_BLACK
        p.space_before = Pt(6 if p_idx > 1 else 0)

        for b in bullets:
            p_sub = tf12.add_paragraph()
            p_idx += 1
            p_sub.text = "    •  " + b
            p_sub.font.size = Pt(13.5)
            p_sub.font.color.rgb = RGBColor(51, 65, 85)
            p_sub.space_before = Pt(2.5)

    p_thanks = tf12.add_paragraph()
    p_thanks.alignment = PP_ALIGN.CENTER
    p_thanks.text = "THANK YOU FOR YOUR VALUABLE TIME AND GUIDANCE"
    p_thanks.font.size = Pt(18)
    p_thanks.font.bold = True
    p_thanks.font.color.rgb = IST_MAROON
    p_thanks.space_before = Pt(16)

    set_notes(s12, "TIME: 8:00 - 8:45 (45s)\nPRESENTER: Haider\nSCRIPT: In conclusion, our proposed project provides a well-defined, feasible, and rigorous roadmap for an 8-month BS Space Science thesis. We thank the respected evaluation committee and our supervisor Dr. Munawar Ali Shah for your time and guidance. We now welcome your questions and feedback.\n\nDEFENSE Q&A TIPS:\nQ1 (Why not real drones?): 'Physical drone development belongs to aerospace/mechanical; our mandate is computational Space Science and algorithmic simulation.'\nQ2 (Why include trees and macro-obstacles?): 'Real low-altitude UAVs fly between 10m and 50m where tree canopies and foliage are ubiquitous. A digital twin with only buildings creates a dangerous Sim-to-Real gap; we use SAVI to extract vegetative canopy clusters and model 3D obstacle volumes.'\nQ3 (Monocular height?): 'Fuses open DEM bare-earth terrain with structural height priors from GlobalBuildingAtlas to ensure grounded vertical dimensions.'\nQ4 (Why Unreal Engine 5?): 'Provides 64-bit coordinates and rigid-body collision dynamics that traditional static GIS software cannot offer.'")

    # =========================================================================
    # Save Presentations
    # =========================================================================
    candidates = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_LargeFonts.pptx")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_Presentation.pptx")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_With_Vegetation.pptx")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_Official_IST_Updated.pptx")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_Official_IST.pptx")),
    ]

    saved_files = []
    locked_files = []

    for path in candidates:
        try:
            prs.save(path)
            saved_files.append(path)
            print(f"[SUCCESS] Saved presentation: {path}")
        except PermissionError:
            locked_files.append(path)
            print(f"[NOTE] {os.path.basename(path)} is locked by PowerPoint.")

    print(f"[COMPLETED] Successfully updated {len(saved_files)} files: {saved_files}")

if __name__ == "__main__":
    build_presentation()
