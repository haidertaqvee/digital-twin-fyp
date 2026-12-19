"""
Generate 16:9 Academic PowerPoint Presentation for FYP Title Defense.
Department of Space Science, Institute of Space Technology (IST), Islamabad.
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():7. Immediate Milestone Roadmap
October 2026: Final Year Project Title Defense presentation and formal committee approval.
November 2026: SAM 2 zero-shot boundary snapping pipeline integration on U-Net predicted bounding boxes.
December 2026: Fused GBA height prior + shadow geometry extraction; validation against USGS 3DEP LiDAR.
January 2027: Automated headless Blender Python (bpy) mesh extrusion and manifold healing pipeline.
February 2027: Unreal Engine 5.4 ingestion, simplified convex collider setup, and draped satellite terrain.
March 2027: MAPPO multi-UAV swarm training in the reconstructed digital twin; benchmarking against 3D A*.
April 2027: Final thesis writing, code release, and defense presentation.
    prs = Presentation()
    # 16:9 Widescreen dimensions
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]
October 2026: Final Year Project Title Defense presentation and formal committee approval.
November 2026: SAM 2 zero-shot boundary snapping pipeline integration on U-Net predicted bounding boxes.
December 2026: Fused GBA height prior + shadow geometry extraction; validation against USGS 3DEP LiDAR.
January 2027: Automated headless Blender Python (bpy) mesh extrusion and manifold healing pipeline.
February 2027: Unreal Engine 5.4 ingestion, simplified convex collider setup, and draped satellite terrain.
March 2027: MAPPO multi-UAV swarm training in the reconstructed digital twin; benchmarking against 3D A*.
April 2027: Final thesis writing, code release, and defense presentation.
    # Color Palette
    BG_COLOR = RGBColor(11, 17, 32)       # Deep slate navy
    CARD_BG = RGBColor(21, 31, 53)        # Card navy
    CARD_BORDER = RGBColor(37, 56, 92)    # Border line
    ACCENT_BLUE = RGBColor(37, 99, 235)   # Accent blue
    ACCENT_CYAN = RGBColor(56, 189, 248)  # Highlight cyan
    ACCENT_GREEN = RGBColor(16, 185, 129) # Success green
    TEXT_WHITE = RGBColor(248, 250, 252)  # Primary text
    TEXT_MUTED = RGBColor(148, 163, 184)  # Secondary text
    TEXT_GOLD = RGBColor(245, 158, 11)    # Attention gold

    def set_slide_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_COLOR
        bg.line.fill.background()
        return bg

    def add_header(slide, title_text, section_text=None, time_badge=""):
        # Header banner text
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(1.1))
        tf = header_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p_sec = tf.paragraphs[0]
        p_sec.text = (section_text.upper() if section_text else "FINAL YEAR PROJECT DEFENSE") + (" · " + time_badge if time_badge else "")
        p_sec.font.size = Pt(11)
        p_sec.font.bold = True
        p_sec.font.color.rgb = ACCENT_CYAN

        p_title = tf.add_paragraph()
        p_title.text = title_text
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_WHITE
        p_title.space_before = Pt(4)

        # Thin dividing accent line
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.5), Inches(11.733), Inches(0.02))
        line.fill.solid()
        line.fill.fore_color.rgb = CARD_BORDER
        line.line.fill.background()

    def add_card(slide, left, top, width, height, title="", items=None, border_color=None):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = border_color if border_color else CARD_BORDER
        card.line.width = Pt(1.5)

        tb = slide.shapes.add_textbox(left + Inches(0.25), top + Inches(0.2), width - Inches(0.5), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        if title:
            p_head = tf.paragraphs[0]
            p_head.text = title
            p_head.font.size = Pt(14)
            p_head.font.bold = True
            p_head.font.color.rgb = ACCENT_CYAN
            p_head.space_after = Pt(8)

        if items:
            for i, item in enumerate(items):
                p = tf.add_paragraph() if (title or i > 0) else tf.paragraphs[0]
                p.text = "• " + item
                p.font.size = Pt(12)
                p.font.color.rgb = TEXT_WHITE
                p.space_before = Pt(4)
                p.space_after = Pt(4)
        return card, tf

    def set_notes(slide, notes_str):
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        tf.text = notes_str

    # =========================================================================
    # SLIDE 1: Title Slide
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_background(s1)

    t_box = s1.shapes.add_textbox(Inches(1.0), Inches(1.0), Inches(11.3), Inches(3.2))
    tf1 = t_box.text_frame
    tf1.word_wrap = True

    p0 = tf1.paragraphs[0]
    p0.text = "INSTITUTE OF SPACE TECHNOLOGY (IST), ISLAMABAD"
    p0.font.size = Pt(13)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_CYAN
    p0.space_after = Pt(12)

    p1 = tf1.add_paragraph()
    p1.text = "Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery"
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE
    p1.space_after = Pt(12)

    p2 = tf1.add_paragraph()
    p2.text = "Final Year Project Title Defense Proposal · BS Space Science (Remote Sensing & GIS Specialization)"
    p2.font.size = Pt(14)
    p2.font.color.rgb = TEXT_MUTED

    # Presenters Card
    add_card(s1, Inches(1.0), Inches(4.5), Inches(5.4), Inches(2.2),
             title="Candidate Presenters / Team:",
             items=[
                 "Mashaf Majeed Janjua  (Reg. No. 230601017)",
                 "Haider Taqveen        (Reg. No. 230601020)",
                 "Department of Space Science, IST Islamabad",
                 "Contact: {230601017, 230601020}@ist.edu.pk"
             ],
             border_color=ACCENT_BLUE)

    # Supervisor Card
    add_card(s1, Inches(6.8), Inches(4.5), Inches(5.5), Inches(2.2),
             title="Project Supervision & Duration:",
             items=[
                 "Supervisor: Dr. Munawar Ali Shah",
                 "Designation: Assistant Professor, Space Science",
                 "Specialization: Ph.D. in Geodesy and GNSS (100+ Publications)",
                 "Academic Window: 8 Months (Fall 2026 – Spring 2027)"
             ],
             border_color=ACCENT_GREEN)

    set_notes(s1, "TIME: 0:00 - 0:30 (30s)\nPRESENTER: Haider\nSCRIPT: Respected Committee Members and Supervisor Dr. Munawar Ali Shah, Assalam-o-Alaikum. Today, Mashaf and I present our Final Year Project proposal: 'Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery'. This project bridges Space Science Earth Observation, 3D Geometrical Reconstruction, and Autonomous Robotics into a single, reproducible pipeline.")

    # =========================================================================
    # SLIDE 2: Point 1 — Introduction & Background
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_background(s2)
    add_header(s2, "Introduction & Motivation", "Point 1: Introduction", "[0:30 - 1:15]")

    add_card(s2, Inches(0.8), Inches(1.8), Inches(5.6), Inches(2.6),
             title="The Rise of Urban UAV Swarms",
             items=[
                 "Urban aerial operations are rapidly transitioning from single drones to cooperative multi-UAV swarms.",
                 "Critical applications: Rapid post-disaster damage assessment, urban flood rescue, and structural monitoring.",
                 "Low-altitude flight requires drones to navigate narrow corridors below building rooflines."
             ])

    add_card(s2, Inches(6.8), Inches(1.8), Inches(5.7), Inches(2.6),
             title="The GNSS-Denied Urban Canyon",
             items=[
                 "Dense high-rise structures cause severe GNSS multipath reflections, signal attenuation, and loss of lock.",
                 "Drones cannot rely on GPS for tight spatial positioning.",
                 "Swarms must navigate using onboard rangefinders (LiDAR) and learned cooperative spatial policies."
             ])

    add_card(s2, Inches(0.8), Inches(4.6), Inches(11.733), Inches(2.3),
             title="The Simulation Imperative & Geospatial Digital Twins",
             items=[
                 "Training Multi-Agent Reinforcement Learning (MARL) requires millions of continuous environmental interaction steps.",
                 "Physical drone testing is economically and logistically prohibitive due to inevitable catastrophic crashes.",
                 "A 3D Geospatial Digital Twin provides an accurate, photorealistic virtual replica of a physical city derived directly from Earth Observation satellite imagery and elevation models, enabling safe, zero-risk simulation."
             ],
             border_color=ACCENT_BLUE)

    set_notes(s2, "TIME: 0:30 - 1:15 (45s)\nPRESENTER: Haider\nSCRIPT: In urban disaster zones, drones cannot rely on GPS because tall buildings cause multipath reflection and signal occlusion. Drones must navigate autonomously using onboard distance sensors. However, you cannot train an autonomous swarm in real life without crashing thousands of dollars of hardware. We need photorealistic, physics-grounded simulation. A 3D Geospatial Digital Twin is the bridge: it transforms overhead satellite data into a true-to-scale, collision-ready 3D world.")

    # =========================================================================
    # SLIDE 3: Point 2 — Problem Statement
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_background(s3)
    add_header(s3, "Problem Statement & The Simulation Dilemma", "Point 2: Problem Statement", "[1:15 - 2:15]")

    add_card(s3, Inches(0.8), Inches(1.8), Inches(5.6), Inches(2.5),
             title="The Existing Simulation Compromise",
             items=[
                 "Classical Robotics Simulators (Gazebo, Webots): Offer physics but rely on flat ground planes and primitive geometric shapes (boxes/cylinders)—zero real-world geography.",
                 "Synthetic Game Worlds: Visually appealing, but have zero metric correspondence or georeferencing to any real physical location on Earth."
             ])

    add_card(s3, Inches(6.8), Inches(1.8), Inches(5.7), Inches(2.5),
             title="Academic & Toolchain Fragmentation",
             items=[
                 "Remote Sensing researchers extract 2D building masks but do not generate watertight 3D simulation assets.",
                 "Photogrammetrists construct point clouds, but they are too heavy and unformatted for real-time physics engines.",
                 "Monocular satellite imagery lacks stereo pairs; past studies rely on unverified height guesses."
             ])

    add_card(s3, Inches(0.8), Inches(4.5), Inches(11.733), Inches(2.4),
             title="Formal Problem Statement",
             items=[
                 "There is currently no unified, open, and reproducible engineering pipeline that extracts high-resolution building footprints from optical satellite imagery, grounds building heights against independent LiDAR data, reconstructs a 3D digital twin, and deploys it for closed-loop multi-UAV swarm simulation on consumer-grade hardware.",
                 "Our Research Question: Can an automated pipeline translate 0.3m commercial satellite imagery into an interactive 3D digital twin and validate cooperative MAPPO swarm flight within an 8-month academic timeframe?"
             ],
             border_color=TEXT_GOLD)

    set_notes(s3, "TIME: 1:15 - 2:15 (60s)\nPRESENTER: Haider\nSCRIPT: Existing research is fragmented into silos. Remote sensing researchers extract 2D building outlines from satellite tiles, but stop there. Photogrammetry studies build point clouds, but they are too heavy for real-time game engines. Robotics researchers train swarms, but in toy rectangular boxes. Furthermore, standard satellite imagery is monocular—you cannot derive stereo heights directly. Our problem is to create a complete, defensible pipeline from satellite pixels to a real-time multi-UAV simulation testbed.")

    # =========================================================================
    # SLIDE 4: Point 3 — Literature Review (Part 1: Remote Sensing & Building Extraction)
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_background(s4)
    add_header(s4, "Literature Review: Building Extraction & Regularization", "Point 3: Literature Review", "[2:15 - 3:00]")

    add_card(s4, Inches(0.8), Inches(1.8), Inches(3.6), Inches(3.6),
             title="Convolutional Baselines",
             items=[
                 "U-Net (Ronneberger et al., 2015): Canonical encoder-decoder architecture for dense semantic feature extraction.",
                 "ResNet-34 Backbone (He et al., 2016): Skip connections retain spatial resolution across downsampling stages.",
                 "Computational Fit: Trains comfortably on 6 GB VRAM GPUs (GTX 1660 Super) with mixed precision."
             ])

    add_card(s4, Inches(4.8), Inches(1.8), Inches(3.6), Inches(3.6),
             title="Boundary Refinement (SAM 2)",
             items=[
                 "Limitation of CNNs: Output probability masks often have rounded corners and jagged pixel edges.",
                 "Segment Anything Model 2 (SAM 2; Meta AI, 2024): Foundation vision model providing zero-shot boundary snapping.",
                 "Bounding box prompts from U-Net guide SAM 2 to snap to exact, crisp visual rooflines."
             ])

    add_card(s4, Inches(8.8), Inches(1.8), Inches(3.733), Inches(3.6),
             title="Vector Regularization",
             items=[
                 "Douglas-Peucker Algorithm (1973): Simplifies boundary polylines while removing high-frequency noise vertices.",
                 "Orthogonal Angle Constraints: Forces nearly-perpendicular edges to strict 90° architectural corners.",
                 "GeoPandas & Shapely: Ensures topological validity and georeferencing (WGS84 EPSG:4326 to UTM Zone 11N)."
             ])

    add_card(s4, Inches(0.8), Inches(5.6), Inches(11.733), Inches(1.4),
             title="Stage-1 Model Milestone Achieved:",
             items=[
                 "Our fine-tuned U-Net ResNet-34 model on SpaceNet 2 Las Vegas achieves Test IoU: 0.8062 and F1-Score: 0.8927, outperforming zero-shot WHU baselines (0.0200 IoU) by 40x."
             ],
             border_color=ACCENT_GREEN)

    set_notes(s4, "TIME: 2:15 - 3:00 (45s)\nPRESENTER: Mashaf (Handover)\nSCRIPT: Thank you Haider. In the literature, U-Net with ResNet-34 remains the gold standard for satellite semantic segmentation due to its balance of multi-scale feature preservation and computational efficiency. However, CNNs inherently output rounded raster edges. To solve this without training billion-parameter models, recent literature pairs CNN detections with Meta's SAM 2 for zero-shot boundary snapping, followed by Douglas-Peucker orthogonal regularization.")

    # =========================================================================
    # SLIDE 5: Point 3 — Literature Review (Part 2: Elevation, Physics & Swarm RL)
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_background(s5)
    add_header(s5, "Literature Review: Elevation, Unreal Engine 5 & Swarm RL", "Point 3: Literature Review", "[3:00 - 3:45]")

    add_card(s5, Inches(0.8), Inches(1.8), Inches(3.6), Inches(4.9),
             title="Height Priors & LiDAR Ground Truth",
             items=[
                 "GlobalBuildingAtlas (GBA, 2024): Open global dataset of 2.75B LoD1 building heights.",
                 "Solar Shadow Trigonometry: Uses solar elevation angle θ_s from satellite metadata: h = L_shadow · tan(θ_s).",
                 "USGS 3DEP LiDAR (2016 QL1): Airborne point clouds (<10 cm vertical accuracy) provide independent empirical ground-truth validation.",
                 "Bare-Earth DTM: AWS Terrarium DEM tiles provide continuous terrain ground elevation."
             ])

    add_card(s5, Inches(4.8), Inches(1.8), Inches(3.6), Inches(4.9),
             title="Unreal Engine 5 Simulation",
             items=[
                 "Chaos Physics Engine: Deterministic rigid-body simulation supporting multi-agent collision hulls.",
                 "Nanite Virtualized Geometry: Renders dense city assets without manual Level of Detail (LOD) degradation.",
                 "64-bit Large World Coordinates (LWC): Eliminates floating-point coordinate jitter over multi-kilometer city environments.",
                 "Performance: Ensures smooth 60+ FPS flight simulation on consumer GPU hardware."
             ])

    add_card(s5, Inches(8.8), Inches(1.8), Inches(3.733), Inches(4.9),
             title="Multi-Agent PPO (MAPPO)",
             items=[
                 "Dec-POMDP Formulation: Multi-agent cooperative search in partially observable 3D space.",
                 "Centralized Training with Decentralized Execution (CTDE; Yu et al., 2022):",
                 "  • Centralized Critic: Observes global states offline to eliminate environmental non-stationarity.",
                 "  • Decentralized Actor: Runs onboard each drone using only local LiDAR distance readings.",
                 "Benchmarking: Quantitatively compared against traditional 3D A* pathfinding."
             ])

    set_notes(s5, "TIME: 3:00 - 3:45 (45s)\nPRESENTER: Mashaf\nSCRIPT: For elevation, because we do not have stereo satellite pairs, we utilize a multimodal approach: GlobalBuildingAtlas height priors combined with solar shadow trigonometry, and we validate our heights against actual USGS 3DEP airborne LiDAR point clouds. For the simulation, we adopt Unreal Engine 5's 64-bit coordinates and Chaos physics, paired with Multi-Agent PPO (MAPPO), which trains agents centrally while allowing decentralized real-time flight execution.")

    # =========================================================================
    # SLIDE 6: Point 4 — Research Gaps
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_background(s6)
    add_header(s6, "Identified Research Gaps & Proposed Solutions", "Point 4: Research Gaps", "[3:45 - 4:45]")

    # Create 4 horizontal comparison cards
    gaps_data = [
        ("Gap 1: Workflow Fragmentation",
         "Literature: Remote sensing outputs 2D raster masks; robotics uses toy boxes.",
         "Identified Gap: Lack of an automated end-to-end toolchain connecting 0.3m satellite imagery to simulation-ready 3D meshes.",
         "Our Solution: Open-source automated pipeline linking SpaceNet 2 → Blender Python (bpy) → Unreal Engine 5."),

        ("Gap 2: Unsubstantiated Height Modeling",
         "Literature: Monocular optical satellite imagery cannot produce stereo DSM heights.",
         "Identified Gap: Student & academic projects frequently rely on unvalidated height assumptions without empirical ground truth.",
         "Our Solution: Fusing GBA priors + shadow geometry, rigorously validated against USGS 3DEP LiDAR (<10 cm vertical accuracy)."),

        ("Gap 3: Micro-Obstacle Omission",
         "Literature: Simulators only model bare building boxes and ignore urban foliage and infrastructure.",
         "Identified Gap: Unrealistic flight corridors lead to false sim-to-real flight safety guarantees.",
         "Our Solution: Vegetation canopy extraction via Soil-Adjusted Vegetation Index (SAVI) + procedural communication towers."),

        ("Gap 4: Lack of Swarm Realism Benchmarks",
         "Literature: Multi-agent RL algorithms are benchmarked on abstract, non-georeferenced obstacle spaces.",
         "Identified Gap: Absence of multi-agent cooperative swarm benchmarks in true-to-scale geospatial digital twins.",
         "Our Solution: Quantitative benchmarking of MAPPO against 3D A* in a photogrammetrically validated Las Vegas city model.")
    ]

    for idx, (title, lit, gap, sol) in enumerate(gaps_data):
        top_pos = Inches(1.8 + idx * 1.3)
        add_card(s6, Inches(0.8), top_pos, Inches(11.733), Inches(1.2),
                 title=title,
                 items=[
                     f"{lit} | {gap}",
                     f"--> OUR SOLUTION: {sol}"
                 ],
                 border_color=ACCENT_BLUE if idx % 2 == 0 else CARD_BORDER)

    set_notes(s6, "TIME: 3:45 - 4:45 (60s)\nPRESENTER: Mashaf\nSCRIPT: We have identified four specific research gaps: First, the complete disconnect between 2D satellite feature extraction and 3D simulation assets. Second, the common trap of guessing building heights from single satellite photos without ground-truth verification—which we solve using USGS LiDAR. Third, existing simulators ignore trees and micro-obstacles that cause drone crashes. And fourth, the absence of multi-agent reinforcement learning benchmarks in georeferenced city digital twins.")

    # =========================================================================
    # SLIDE 7: Point 5 — Objectives of the Study
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_background(s7)
    add_header(s7, "Aims & Measurable Acceptance Criteria", "Point 5: Objectives of the Study", "[4:45 - 5:45]")

    objs = [
        ("O1: Footprint Extraction", "Extract building footprints from SpaceNet 2 (0.3m) using U-Net ResNet-34 + SAM 2.", "Target: Test IoU ≥ 0.80, F1 ≥ 0.88\n[Achieved: 0.8062 IoU | 0.8927 F1]"),
        ("O2: Height Fusion & LiDAR Validation", "Fuse GBA priors and solar shadow geometry; validate with USGS 3DEP LiDAR.", "Target: Height MAE ≤ 2.5 m\nRMSE ≤ 4.0 m vs. LiDAR"),
        ("O3: Automated 3D Blender Generation", "Automated Blender Python (bpy) extrusion to DEM terrain and obstacle placement.", "Target: ≥ 99.0% watertight closed manifold meshes; zero face self-intersections"),
        ("O4: Unreal Engine 5 Digital Twin", "Import 3D city and DEM terrain into UE5 with simplified convex collision hulls.", "Target: Real-time ≥ 60 FPS on GTX 1660 Super; zero collision fall-through"),
        ("O5: Swarm Kinematics & LiDAR Sensor", "Implement 3D quadrotor physics, energy discharge, and simulated raycast LiDAR.", "Target: Stable integration (Δt ≤ 20 ms)\nLiDAR sweep rate ≥ 10 Hz"),
        ("O6: MAPPO Swarm Policy & Benchmark", "Train cooperative multi-UAV swarm for search-and-rescue; benchmark vs. 3D A*.", "Target: Mission success ≥ 90%\nCollision rate < 5% across test sorties")
    ]

    for i, (head, desc, target) in enumerate(objs):
        row = i // 3
        col = i % 3
        left = Inches(0.8 + col * 4.0)
        top = Inches(1.8 + row * 2.5)

        card = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(3.733), Inches(2.3))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = ACCENT_BLUE if "Achieved" not in target else ACCENT_GREEN
        card.line.width = Pt(1.5)

        tb = s7.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), Inches(3.333), Inches(2.0))
        tf = tb.text_frame
        tf.word_wrap = True

        p1 = tf.paragraphs[0]
        p1.text = head
        p1.font.size = Pt(13)
        p1.font.bold = True
        p1.font.color.rgb = ACCENT_CYAN

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(11)
        p2.font.color.rgb = TEXT_WHITE
        p2.space_before = Pt(4)

        p3 = tf.add_paragraph()
        p3.text = target
        p3.font.size = Pt(10)
        p3.font.bold = True
        p3.font.color.rgb = ACCENT_GREEN if "Achieved" in target else TEXT_GOLD
        p3.space_before = Pt(6)

    set_notes(s7, "TIME: 4:45 - 5:45 (60s)\nPRESENTER: Haider (Handover)\nSCRIPT: Our project is organized around six concrete, measurable objectives with strict mathematical acceptance thresholds. Notice Objective 1: our trained U-Net baseline has already achieved a test IoU of 0.8062, exceeding our threshold. For height estimation in Objective 2, our target is a Mean Absolute Error of under 2.5 meters against LiDAR. In Objectives 3 and 4, we require 99% manifold watertight meshes maintaining 60 FPS in Unreal Engine 5. Finally, in Objective 6, our swarm must achieve at least 90% mission success.")

    # =========================================================================
    # SLIDE 8: Point 6 — Methodology (Pipeline Architecture: Stage 1 & 2)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_background(s8)
    add_header(s8, "Methodology: Feature Extraction & Elevation Fusion", "Point 6: Methodology", "[5:45 - 7:15]")

    add_card(s8, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.9),
             title="Stage 1: Satellite Extraction & Regularization",
             items=[
                 "Study AOI: Sector 7, Las Vegas, Nevada (~4.0 km² urban corridor, 1,000+ structures).",
                 "Imagery Ingestion: 0.3m WorldView-3 pansharpened RGB satellite tiles.",
                 "U-Net Architecture: ResNet-34 encoder with ImageNet transfer learning; optimized via compound BCE + Dice loss.",
                 "SAM 2 Edge Snapping: Uses U-Net bounding boxes as prompt anchors; refines rooflines at sub-pixel resolution.",
                 "Douglas-Peucker Vectorization: Converts binary raster masks into georeferenced polygons (EPSG:4326 to EPSG:32611 UTM) with 90° orthogonal constraints."
             ])

    add_card(s8, Inches(6.8), Inches(1.8), Inches(5.7), Inches(4.9),
             title="Stage 2: Elevation Modeling & LiDAR Validation",
             items=[
                 "Bare-Earth DEM Terrain: AWS Terrarium DEM sampled via continuous bilinear interpolation to determine building ground datum (z_ground).",
                 "GBA LoD1 Height Priors: Ingests GlobalBuildingAtlas Parquet tables (>1M records) to populate regional height distributions.",
                 "Solar Shadow Trigonometry: Validates heights from satellite sun elevation angle: h = L_shadow · tan(θ_s).",
                 "USGS 3DEP LiDAR Validation: Reads ASPRS Class 6 (Buildings) and Class 2 (Ground) points via Laspy/lazrs to compute true empirical height: H_true = Z_roof_95th - Z_ground.",
                 "Quantitative Metrics: Mean Absolute Error (MAE) and Root Mean Square Error (RMSE) benchmarking."
             ])

    set_notes(s8, "TIME: 5:45 - 7:15 (90s)\nPRESENTER: Haider\nSCRIPT: Let us examine the methodology. In Stage 1, we take 0.3m SpaceNet imagery of Las Vegas. The imagery passes through our U-Net, which outputs building probability maps. SAM 2 snaps boundaries to exact visual edges, and Douglas-Peucker simplifies them into clean GIS polygons. In Stage 2, we query AWS Terrarium DEM tiles for base ground elevation. Building heights are populated from GlobalBuildingAtlas priors and shadow trigonometry. Most importantly, we parse USGS 3DEP airborne LiDAR point clouds using Laspy to calculate true structural heights and benchmark our error.")

    # =========================================================================
    # SLIDE 9: Point 6 — Methodology (Simulation & Swarm Engine: Stage 3 & 4)
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_background(s9)
    add_header(s9, "Methodology: 3D Reconstruction & Swarm Simulation", "Point 6: Methodology", "[7:15 - 8:45]")

    add_card(s9, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.9),
             title="Stage 3: 3D Reconstruction & Unreal Engine 5",
             items=[
                 "Headless Blender Automation: Python scripts (bpy) extrude regularized 2D polygons to height H, triangulating planar roofs and exporting Wavefront OBJ/FBX.",
                 "Environmental Micro-Obstacles: Tree canopies isolated from 8-band multispectral data via Soil-Adjusted Vegetation Index (SAVI) to suppress bright desert soil albedo; placed as 3D bounding volumes.",
                 "Communication Towers: Vertical column obstacle placement in flight corridors.",
                 "UE5 Integration: Chaos Physics engine with automated convex collision hulls to guarantee high-frequency physics tick rates."
             ])

    add_card(s9, Inches(6.8), Inches(1.8), Inches(5.7), Inches(4.9),
             title="Stage 4: Multi-Agent UAV Swarm (MAPPO)",
             items=[
                 "3D Quadrotor Kinematics: Tracks position, velocity, Euler angles [x, y, z, vx, vy, vz, yaw] + battery discharge.",
                 "Virtual Raycast LiDAR: Emits multi-directional proximity rays detecting building and obstacle surfaces in real time.",
                 "MAPPO Algorithm: Centralized Critic trains global cooperative value function; Decentralized Actor computes thrust and yaw rate on local distance readings.",
                 "Comparative Benchmark: Evaluates mission completion time, flight path length, and collision safety against traditional 3D A* pathfinding."
             ])

    set_notes(s9, "TIME: 7:15 - 8:45 (90s)\nPRESENTER: Mashaf\nSCRIPT: In Stage 3, automated Blender scripts extrude the polygons into watertight 3D meshes and place trees detected via the Soil-Adjusted Vegetation Index (SAVI). These are imported into Unreal Engine 5 with Chaos physics collision hulls. In Stage 4, we instantiate a simulated swarm of quadrotor drones equipped with virtual LiDAR rangefinders. Using Multi-Agent PPO, the centralized critic trains drones to cooperatively search the city while the decentralized actor executes real-time collision-free flight. We benchmark MAPPO against standard 3D A* pathfinding to prove flight efficiency.")

    # =========================================================================
    # SLIDE 10: Point 7 — Project Timeline (8-Month Schedule)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_background(s10)
    add_header(s10, "Project Timeline & Work Breakdown Structure", "Point 7: Project Timeline", "[8:45 - 9:30]")

    schedule_data = [
        ("Month 1 (Sep 2026)", "Dataset preparation & SpaceNet U-Net baseline training", "COMPLETED [IoU: 0.8062]"),
        ("Month 2 (Oct 2026)", "SAM 2 boundary refinement & polygon regularization", "In Progress"),
        ("Month 3 (Nov 2026)", "AWS Terrarium DEM terrain, GBA priors, and USGS 3DEP LiDAR validation", "Pipeline Verified"),
        ("Month 4 (Dec 2026)", "Blender Python automation, 3D building extrusion, watertight manifold meshes", "Scheduled"),
        ("Month 5 (Jan 2027)", "SAVI tree canopy obstacles, communication towers, Unreal Engine 5 import", "Scheduled"),
        ("Month 6 (Feb 2027)", "UE5 Digital Twin finalized, 3D quadrotor kinematics, simulated LiDAR rangefinder", "Scheduled"),
        ("Month 7 (Mar 2027)", "MAPPO swarm policy training (CTDE) & collision avoidance", "Scheduled"),
        ("Month 8 (Apr 2027)", "Benchmark vs. 3D A*, WebGL dashboard, final thesis documentation & defense", "Scheduled")
    ]

    for idx, (m_col, d_col, s_col) in enumerate(schedule_data):
        top_pos = Inches(1.8 + idx * 0.62)
        card = s10.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), top_pos, Inches(11.733), Inches(0.55))
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = ACCENT_GREEN if "COMPLETED" in s_col else CARD_BORDER

        tb = s10.shapes.add_textbox(Inches(1.0), top_pos + Inches(0.08), Inches(11.3), Inches(0.4))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = f"{m_col:<22} | {d_col:<68} | {s_col}"
        p.font.size = Pt(11)
        p.font.color.rgb = ACCENT_GREEN if "COMPLETED" in s_col else TEXT_WHITE

    add_card(s10, Inches(0.8), Inches(6.8), Inches(11.733), Inches(0.5),
             items=["Scope Protection Fallback Rule: If UE5 physics encounters delays by Month 5, the swarm environment will fall back to an optimized grid-space simulator to guarantee on-time submission."])

    set_notes(s10, "TIME: 8:45 - 9:30 (45s)\nPRESENTER: Mashaf\nSCRIPT: Here is our 8-month timeline. We are on schedule: Month 1 is complete, with our SpaceNet dataset pipeline fully verified and our U-Net model already achieving an IoU of 0.8062. Months 2 and 3 focus on SAM 2 refinement and LiDAR height validation. Months 4 and 5 cover Blender mesh generation and Unreal Engine 5 import. Months 6 and 7 implement drone kinematics and MAPPO training. Month 8 is reserved for comparative benchmarking against 3D A* and final thesis compilation. We have also defined a formal scope protection rule to mitigate project risk.")

    # =========================================================================
    # SLIDE 11: Expected Deliverables & Academic Significance
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_slide_background(s11)
    add_header(s11, "Expected Deliverables & Academic Significance", "Deliverables", "[9:30 - 10:00]")

    add_card(s11, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.9),
             title="Tangible Engineering Deliverables",
             items=[
                 "Automated 3D Reconstruction Pipeline: Open, reproducible Python toolchain (src/data_prep, src/geometry, src/physics_sim, src/models).",
                 "Reconstructed 3D Geospatial Digital Twin: High-fidelity 4.0 km² Las Vegas study area with DEM terrain, buildings, and collision hulls in Unreal Engine 5.",
                 "Multi-UAV Swarm Simulation Engine: Physics-based platform with 3D quadrotor kinematics, simulated LiDAR rangefinding, and trained MAPPO policy.",
                 "Quantitative Benchmark Study: Comprehensive empirical comparison between MAPPO and 3D A* with an interactive 3D WebGL telemetry dashboard."
             ],
             border_color=ACCENT_BLUE)

    add_card(s11, Inches(6.8), Inches(1.8), Inches(5.7), Inches(4.9),
             title="Academic Significance for Space Science & IST",
             items=[
                 "Bridging Earth Observation & Robotics: Demonstrates an automated workflow converting satellite Earth observation data directly into operational assets for autonomous aerial systems.",
                 "Grounded Elevation Science: Solves the monocular building height problem cleanly via GBA priors validated against USGS 3DEP LiDAR.",
                 "Risk-Free UAV Development: Develops and validates multi-drone search-and-rescue swarms in high-fidelity simulation prior to dangerous physical flights.",
                 "Permanent IST Research Asset: Delivers an open, modular research testbed that future students and faculty at IST can extend."
             ],
             border_color=ACCENT_GREEN)

    set_notes(s11, "TIME: 9:30 - 10:00 (30s)\nPRESENTER: Haider\nSCRIPT: In summary, our deliverables include an open-source 3D reconstruction toolchain, an empirically validated digital twin of Las Vegas, and a complete multi-UAV swarm simulation engine. This project directly connects Space Science Earth Observation with the future of autonomous drone operations. Thank you for your time and attention. We now invite your questions and guidance.")

    # =========================================================================
    # SLIDE 12: Conclusion & Q&A
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    set_slide_background(s12)

    tb_end = s12.shapes.add_textbox(Inches(1.5), Inches(1.8), Inches(10.3), Inches(3.5))
    tf12 = tb_end.text_frame
    tf12.word_wrap = True

    pe0 = tf12.paragraphs[0]
    pe0.text = "TIMED TITLE DEFENSE CONCLUDED"
    pe0.alignment = PP_ALIGN.CENTER
    pe0.font.size = Pt(14)
    pe0.font.bold = True
    pe0.font.color.rgb = ACCENT_CYAN

    pe1 = tf12.add_paragraph()
    pe1.text = "Thank You for Your Time & Guidance"
    pe1.alignment = PP_ALIGN.CENTER
    pe1.font.size = Pt(36)
    pe1.font.bold = True
    pe1.font.color.rgb = TEXT_WHITE
    pe1.space_before = Pt(16)

    pe2 = tf12.add_paragraph()
    pe2.text = "Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery"
    pe2.alignment = PP_ALIGN.CENTER
    pe2.font.size = Pt(16)
    pe2.font.color.rgb = ACCENT_CYAN
    pe2.space_before = Pt(12)

    add_card(s12, Inches(2.5), Inches(4.8), Inches(8.333), Inches(1.8),
             title="Candidates & Supervisor Details:",
             items=[
                 "Students: Mashaf Majeed Janjua (230601017) & Haider Taqveen (230601020)",
                 "Supervisor: Dr. Munawar Ali Shah (Assistant Professor, Space Science)",
                 "Department of Space Science, Institute of Space Technology (IST), Islamabad"
             ],
             border_color=ACCENT_BLUE)

    set_notes(s12, "DEFENSE Q&A STRATEGY:\n\nQ1: Why not stereo satellite imagery for heights?\nA: SpaceNet 2 Las Vegas consists of monocular optical images, not stereo pairs. Deriving stereo elevation from monocular imagery is scientifically unsupportable. Instead, we use GlobalBuildingAtlas priors and solar shadow geometry, and validate our heights against actual USGS 3DEP airborne LiDAR data with sub-10 cm vertical accuracy.\n\nQ2: Can GTX 1660 Super handle both deep learning and Unreal Engine 5?\nA: Yes. Our segmentation architecture is specifically chosen as U-Net with ResNet-34, which trains within 6 GB VRAM using mixed precision. In Unreal Engine 5, we use simplified convex collision hulls rather than dense triangle meshes, ensuring physics tick rates exceed 60 FPS.\n\nQ3: Why MAPPO instead of standard single-agent PPO or Q-learning?\nA: Single-agent RL fails in swarm settings due to environmental non-stationarity—one drone's actions alter the environment for all other drones. MAPPO uses Centralized Training with Decentralized Execution (CTDE): the critic accesses global state data during offline training, while during live flight, each drone runs its own policy using only local LiDAR distance readings.")

    # Save Presentation
    output_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "FYP_Title_Defense_Presentation.pptx"))
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    prs.save(output_path)
    print(f"[OK] PowerPoint saved successfully to: {output_path}")

if __name__ == "__main__":
    create_presentation()
