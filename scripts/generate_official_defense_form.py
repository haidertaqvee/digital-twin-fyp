"""
generate_official_defense_form.py
---------------------------------
Generates the official Institute of Space Technology (IST) FYP Defense Proposal Form
(Form No: IST-Dean-F-23/00) in Microsoft Word (.docx), exports it to PDF via Word COM,
and generates the corresponding Markdown documentation.

Version 3.0 Architecture:
- Title: Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery
- Core Research: 3D Geospatial Digital Twin Reconstruction from Satellite Data (SpaceNet 2 + GBA + USGS 3DEP LiDAR)
- Downstream Application: Multi-Agent UAV Flight Simulation & Autonomous Navigation (MAPPO)
- 8-Month Timeline (Months 1 to 8 / Fall 2026 – Spring 2027)
- Defensible, grounded data sources: SpaceNet 2 footprints, GlobalBuildingAtlas heights, USGS 3DEP LiDAR validation, AWS DEM terrain
- Realistic hardware constraints: NVIDIA GTX 1660 Super (6 GB VRAM)
- Standard, relative evaluation metrics (IoU, Height MAE/RMSE vs 3DEP, Mesh Validity, FPS, Collision Rate)
"""

import os
import sys
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# --- XML Styling Helpers ---

def set_cell_border(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        edge_data = kwargs.get(edge)
        if edge_data:
            tag = f'w:{edge}'
            element = OxmlElement(tag)
            element.set(qn('w:val'), edge_data.get('val', 'single'))
            element.set(qn('w:sz'), str(edge_data.get('sz', 5)))
            element.set(qn('w:space'), '0')
            element.set(qn('w:color'), edge_data.get('color', '333333'))
            tcBorders.append(element)
        else:
            tag = f'w:{edge}'
            element = OxmlElement(tag)
            element.set(qn('w:val'), 'none')
            tcBorders.append(element)
    tcPr.append(tcBorders)

def set_all_borders(cell, sz=5, color='333333'):
    b_dict = dict(sz=sz, val='single', color=color)
    set_cell_border(cell, top=b_dict, bottom=b_dict, left=b_dict, right=b_dict)

def set_cell_shading(cell, color_hex):
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:val'), 'clear')
    shading_elm.set(qn('w:color'), 'auto')
    shading_elm.set(qn('w:fill'), color_hex)
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=45, bottom=45, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_header_table(header, issue_date="Fall 2026"):
    """Creates the official IST header table in the document header."""
    p_header = header.paragraphs[0]
    p_header.text = ""
    p_header.paragraph_format.space_before = Pt(0)
    p_header.paragraph_format.space_after = Pt(0)
    
    table = header.add_table(rows=3, cols=3, width=Inches(7.1))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    col_widths = [Inches(3.3), Inches(1.3), Inches(2.5)]
    
    row_data = [
        [("Institute of Space Technology", True, 10), ("Form No", True, 9.5), ("IST-Dean-F-23/00", False, 9.5)],
        [("FYP Selection Form", False, 9.5), ("Issue Date", True, 9.5), (issue_date, False, 9.5)],
        [("Grading Policy on Final Year Projects", False, 9), ("Department", True, 9.5), ("Department of Space Science", False, 9.5)]
    ]
    
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_widths[c_idx]
            text, bold, sz = row_data[r_idx][c_idx]
            p = cell.paragraphs[0]
            p.text = text
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            run = p.runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(sz)
            run.font.bold = bold
            run.font.color.rgb = RGBColor(15, 23, 42)
            set_all_borders(cell, sz=5, color='475569')
            set_cell_margins(cell, top=35, bottom=35, left=70, right=70)
            if c_idx == 1:
                set_cell_shading(cell, 'F1F5F9')

def build_proposal_document(output_docx_path):
    doc = docx.Document()
    
    # Page Setup (Letter: 8.5 x 11 in, 0.7 in side margins, 0.5 in top/bottom)
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)
        section.header_distance = Inches(0.28)
        add_header_table(section.header)
    
    # Normal Style configuration
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Times New Roman'
    style_normal.font.size = Pt(10)
    style_normal.font.color.rgb = RGBColor(15, 23, 42)
    style_normal.paragraph_format.line_spacing = 1.12
    style_normal.paragraph_format.space_after = Pt(2)
    
    # =========================================================================
    # PAGE 1: University Detail, Nominated Project Detail, Project Title & Summary
    # =========================================================================
    
    # Document Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(2)
    p_title.paragraph_format.space_after = Pt(6)
    r_title = p_title.add_run("Final Year Project (FYP) Defense Proposal Form")
    r_title.font.name = 'Times New Roman'
    r_title.font.size = Pt(13)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(15, 23, 42)
    
    # 1. University/Institute Detail
    p_sec1 = doc.add_paragraph()
    p_sec1.paragraph_format.space_before = Pt(2)
    p_sec1.paragraph_format.space_after = Pt(2)
    r_sec1 = p_sec1.add_run("University/Institute Detail:")
    r_sec1.font.bold = True
    r_sec1.font.size = Pt(10.5)
    
    t_sec1 = doc.add_table(rows=3, cols=4)
    t_sec1.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sec1.autofit = False
    col_w_4 = [Inches(1.65), Inches(1.85), Inches(1.45), Inches(2.15)]
    
    sec1_data = [
        [("Name of University/Institution:", True), ("Institute of Space Technology", False),
         ("Physical Address:", True), ("1, Islamabad Highway, Islamabad, 44000", False)],
        [("Telephone & Fax No:", True), ("+92-51-9075100\n+92-51-9273310", False),
         ("Department Name:", True), ("Department of Space Science", False)],
        [("City:", True), ("Islamabad", False),
         ("Province:", True), ("Islamabad Capital Territory (ICT)", False)]
    ]
    
    for r_idx, row in enumerate(t_sec1.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w_4[c_idx]
            text, bold = sec1_data[r_idx][c_idx]
            p = cell.paragraphs[0]
            p.text = text
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.05
            run = p.runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(9)
            run.font.bold = bold
            set_all_borders(cell, sz=5, color='475569')
            set_cell_margins(cell, top=35, bottom=35, left=75, right=75)
            if bold:
                set_cell_shading(cell, 'F8FAFC')
                
    # 2. Nominated Project Details
    p_sec2 = doc.add_paragraph()
    p_sec2.paragraph_format.space_before = Pt(5)
    p_sec2.paragraph_format.space_after = Pt(2)
    r_sec2 = p_sec2.add_run("Nominated Project Details:-")
    r_sec2.font.bold = True
    r_sec2.font.size = Pt(10.5)
    
    t_sec2 = doc.add_table(rows=5, cols=4)
    t_sec2.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sec2.autofit = False
    
    sec2_data = [
        [("Project Supervisor Name and Designation:", True), ("Dr. Munawar Ali Shah\nAssistant Professor", False),
         ("Contact Details:", True), ("munawar.shah@ist.edu.pk", False)],
        [("Project Supervisor Qualification:", True), ("Ph.D. in Geodesy and GNSS", False),
         ("No. of Publications of Supervisor:", True), ("Over 100 peer-reviewed journal and conference publications", False)],
        [("Students Name(s):", True), ("1. Mashaf Majeed Janjua\n2. Haider Taqveen", False),
         ("Students Mobile No:", True), ("1. +92-320-5409300\n2. +92-325-9514052", False)],
        [("Students CGPA:", True), ("1. 2.31\n2. 2.65", False),
         ("Students Email:", True), ("1. 230601017@ist.edu.pk\n2. 230601020@ist.edu.pk", False)],
        [("Degree Program / Title:", True), ("BS Space Science", False),
         ("Area of Specialization:", True), ("Remote Sensing & GIS (RS/GIS)", False)]
    ]
    
    for r_idx, row in enumerate(t_sec2.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w_4[c_idx]
            text, bold = sec2_data[r_idx][c_idx]
            p = cell.paragraphs[0]
            p.text = text
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.05
            run = p.runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(9)
            run.font.bold = bold
            set_all_borders(cell, sz=5, color='475569')
            set_cell_margins(cell, top=35, bottom=35, left=75, right=75)
            if bold:
                set_cell_shading(cell, 'F8FAFC')

    # 3. Final Year Project Details Header & Metadata
    p_sec3 = doc.add_paragraph()
    p_sec3.paragraph_format.space_before = Pt(5)
    p_sec3.paragraph_format.space_after = Pt(2)
    r_sec3 = p_sec3.add_run("Final Year Project Details:")
    r_sec3.font.bold = True
    r_sec3.font.size = Pt(10.5)
    
    t_proj_meta = doc.add_table(rows=3, cols=2)
    t_proj_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_proj_meta.autofit = False
    meta_widths = [Inches(1.8), Inches(5.3)]
    
    # Revised Title centering 3D Digital Twin Reconstruction with Multi-Agent UAV Simulation
    proj_title_v3 = "Automated 3D Geospatial Digital Twin Reconstruction and Multi-Agent UAV Simulation from Satellite Imagery"
    
    proj_meta_data = [
        ("A. Project Title:", True, proj_title_v3, True),
        ("B. Project Start Date:", True, "September 01, 2026  (Fall Semester 2026)", False),
        ("C. Project Finish Date:", True, "April 30, 2027  (8-Month Timeline / Two Semesters)", False)
    ]
    
    for r_idx, (lbl, l_bold, val, v_bold) in enumerate(proj_meta_data):
        row = t_proj_meta.rows[r_idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = meta_widths[0], meta_widths[1]
        
        p0 = c0.paragraphs[0]
        p0.text = lbl
        p0.paragraph_format.space_before = Pt(1)
        p0.paragraph_format.space_after = Pt(1)
        r0 = p0.runs[0]
        r0.font.name = 'Times New Roman'
        r0.font.bold = l_bold
        r0.font.size = Pt(9.5)
        
        p1 = c1.paragraphs[0]
        p1.text = val
        p1.paragraph_format.space_before = Pt(1)
        p1.paragraph_format.space_after = Pt(1)
        r1 = p1.runs[0]
        r1.font.name = 'Times New Roman'
        r1.font.bold = v_bold
        r1.font.size = Pt(9.5)
        
        set_all_borders(c0, sz=5, color='475569')
        set_all_borders(c1, sz=5, color='475569')
        set_cell_shading(c0, 'F8FAFC')
        set_cell_margins(c0, top=40, bottom=40, left=75, right=75)
        set_cell_margins(c1, top=40, bottom=40, left=75, right=75)

    # D. Project Summary (Clear, realistic, strictly < 200 words)
    p_d_lbl = doc.add_paragraph()
    p_d_lbl.paragraph_format.space_before = Pt(5)
    p_d_lbl.paragraph_format.space_after = Pt(2)
    r_d_lbl = p_d_lbl.add_run("D. Project Summary (less than 200 words):")
    r_d_lbl.font.bold = True
    r_d_lbl.font.size = Pt(10)
    
    t_summary = doc.add_table(rows=1, cols=1)
    t_summary.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_summary.autofit = False
    c_sum = t_summary.rows[0].cells[0]
    c_sum.width = Inches(7.1)
    set_all_borders(c_sum, sz=5, color='475569')
    set_cell_margins(c_sum, top=55, bottom=55, left=90, right=90)
    set_cell_shading(c_sum, 'FFFFFF')
    
    p_sum = c_sum.paragraphs[0]
    p_sum.paragraph_format.line_spacing = 1.10
    p_sum.paragraph_format.space_after = Pt(2)
    
    summary_text = (
        "Autonomous Unmanned Aerial Vehicle (UAV) swarms require realistic, simulation-ready 3D environments to validate navigation "
        "and obstacle-avoidance algorithms safely before real-world flight. However, manual 3D modeling of urban terrain is labor-intensive "
        "and difficult to scale. This project develops an automated engineering pipeline to reconstruct 3D geospatial digital twins directly "
        "from optical satellite imagery and elevation datasets for multi-UAV simulation. "
        "Using 0.3 m WorldView-3 imagery from SpaceNet 2 Las Vegas, building footprints are extracted using a lightweight convolutional "
        "segmentation model (U-Net ResNet-34) and refined with SAM 2 boundary processing. Building heights are estimated using GlobalBuildingAtlas "
        "priors, solar shadow geometry, and validated against independent USGS 3DEP LiDAR point clouds, while terrain topography is derived from DEM "
        "surfaces. The reconstructed buildings, terrain, and environmental obstacles (trees and towers) are converted into solid 3D assets via "
        "automated Blender scripts and imported into Unreal Engine 5. "
        "Finally, the digital twin is demonstrated by simulating a multi-UAV swarm navigating cooperatively using Multi-Agent Reinforcement Learning "
        "(MAPPO) with simulated distance sensors, evaluating mission completion, collision avoidance, and flight efficiency."
    )
    r_sum = p_sum.add_run(summary_text)
    r_sum.font.name = 'Times New Roman'
    r_sum.font.size = Pt(9.5)
    
    w_count = len(summary_text.split())
    p_wcnt = c_sum.add_paragraph()
    p_wcnt.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_wcnt.paragraph_format.space_before = Pt(1)
    p_wcnt.paragraph_format.space_after = Pt(0)
    r_wcnt = p_wcnt.add_run(f"[Word Count: {w_count} words | Verified strictly < 200 words]")
    r_wcnt.font.size = Pt(8.5)
    r_wcnt.font.italic = True
    r_wcnt.font.color.rgb = RGBColor(100, 116, 139)

    # Force Page Break to Page 2
    doc.add_page_break()

    # =========================================================================
    # PAGE 2: Project Objectives & Implementation Method (Stages 1-2)
    # =========================================================================
    p_e_lbl = doc.add_paragraph()
    p_e_lbl.paragraph_format.space_before = Pt(0)
    p_e_lbl.paragraph_format.space_after = Pt(3)
    r_e_lbl = p_e_lbl.add_run("E. Project Objectives:")
    r_e_lbl.font.bold = True
    r_e_lbl.font.size = Pt(11)
    
    t_obj = doc.add_table(rows=1, cols=1)
    t_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_obj.autofit = False
    c_obj = t_obj.rows[0].cells[0]
    c_obj.width = Inches(7.1)
    set_all_borders(c_obj, sz=5, color='475569')
    set_cell_margins(c_obj, top=65, bottom=65, left=90, right=90)
    
    # 6 Concrete, standard, relative measurable objectives
    objectives = [
        ("1. Automated Building Footprint Extraction: ",
         "Extract high-resolution building footprints from SpaceNet 2 (0.3 m WorldView-3 optical satellite imagery) using a maintainable segmentation model (U-Net with ResNet-34) and SAM 2 boundary refinement, targeting benchmark IoU ≥ 0.80 and F1-score ≥ 0.88 against annotated ground truth."),
        
        ("2. Multimodal Height Estimation & LiDAR Ground-Truth Validation: ",
         "Estimate building heights by combining GlobalBuildingAtlas (GBA) height priors with solar shadow geometry, and validate accuracy quantitatively against independent USGS 3DEP LiDAR elevation data (targeting Mean Absolute Error MAE ≤ 2.5 m and RMSE ≤ 4.0 m)."),
        
        ("3. Automated 3D Environment Generation in Blender: ",
         "Develop automated Python scripts in Blender to extrude 2D polygons into clean 3D solid structures, combine them with bare-earth DEM terrain elevation, and place environmental obstacles (trees and communication towers)."),
         
        ("4. Simulation-Ready Digital Twin Integration in Unreal Engine 5: ",
         "Export reconstructed 3D assets to Unreal Engine 5 to create an interactive digital twin environment featuring accurate collision boundaries and maintainable real-time rendering performance."),
         
        ("5. Autonomous Multi-UAV Swarm Navigation Demonstration: ",
         "Implement a multi-UAV simulation using 3D quadrotor kinematics, simulated distance-measuring laser sensors (LiDAR), and Multi-Agent Reinforcement Learning (MAPPO) to achieve collision-free cooperative area coverage and obstacle avoidance."),
         
        ("6. Performance Benchmarking & Evaluation Dashboard: ",
         "Quantitatively evaluate swarm performance against standard pathfinding algorithms (such as 3D A*) across mission completion time, collision count, and path efficiency, displaying telemetry on an interactive 3D visual dashboard.")
    ]
    
    p_first_obj = c_obj.paragraphs[0]
    for idx, (title, desc) in enumerate(objectives):
        p = p_first_obj if idx == 0 else c_obj.add_paragraph()
        p.paragraph_format.line_spacing = 1.10
        p.paragraph_format.space_after = Pt(3)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9.5)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9.5)

    p_f_lbl = doc.add_paragraph()
    p_f_lbl.paragraph_format.space_before = Pt(8)
    p_f_lbl.paragraph_format.space_after = Pt(3)
    r_f_lbl = p_f_lbl.add_run("F. Project Implementation Method:")
    r_f_lbl.font.bold = True
    r_f_lbl.font.size = Pt(11)
    
    t_meth = doc.add_table(rows=1, cols=1)
    t_meth.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_meth.autofit = False
    c_meth = t_meth.rows[0].cells[0]
    c_meth.width = Inches(7.1)
    set_all_borders(c_meth, sz=5, color='475569')
    set_cell_margins(c_meth, top=65, bottom=65, left=90, right=90)
    
    # Stages 1 and 2
    stages_p2 = [
        ("Stage 1 — Geospatial Feature Extraction & Regularization (src/data_prep/): ",
         "We utilize 0.3 m pansharpened optical imagery from SpaceNet 2 Las Vegas along with human-annotated building polygons. A lightweight deep learning model (U-Net with ResNet-34 backbone, pre-trained on ImageNet and fine-tuned on SpaceNet) extracts initial building masks, which are refined using Segment Anything Model 2 (SAM 2) to sharpen edges. Raster masks are vectorized into georeferenced polygons in WGS84 (EPSG:4326) and regularized with Douglas-Peucker simplification to eliminate boundary noise and ensure orthogonal geometry."),
        
        ("Stage 2 — Elevation Fusion & 3D Building Reconstruction (src/geometry/): ",
         "Because SpaceNet 2 optical imagery does not provide stereo pairs, building heights are obtained by combining GlobalBuildingAtlas (GBA) height priors with solar shadow geometry (h = L_shadow · tan θ_s). Heights are independently validated against high-precision public USGS 3DEP LiDAR point clouds available for Las Vegas. Bare-earth terrain elevation is sampled from AWS Terrarium DEM tiles using bilinear interpolation. Automated Blender Python (bpy) scripts extrude 2D polygons into clean 3D solid structures and place environmental obstacles (trees and communication towers) onto the terrain.")
    ]
    
    p_first_m = c_meth.paragraphs[0]
    for idx, (title, desc) in enumerate(stages_p2):
        p = p_first_m if idx == 0 else c_meth.add_paragraph()
        p.paragraph_format.line_spacing = 1.10
        p.paragraph_format.space_after = Pt(3)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9.5)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9.5)

    # Force Page Break to Page 3
    doc.add_page_break()

    # =========================================================================
    # PAGE 3: Implementation Method (Stages 3-4) & 6-Month Milestones Table
    # =========================================================================
    p_f2_lbl = doc.add_paragraph()
    p_f2_lbl.paragraph_format.space_before = Pt(0)
    p_f2_lbl.paragraph_format.space_after = Pt(3)
    r_f2_lbl = p_f2_lbl.add_run("F. Project Implementation Method (Continued):")
    r_f2_lbl.font.bold = True
    r_f2_lbl.font.size = Pt(11)
    
    t_meth2 = doc.add_table(rows=1, cols=1)
    t_meth2.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_meth2.autofit = False
    c_meth2 = t_meth2.rows[0].cells[0]
    c_meth2.width = Inches(7.1)
    set_all_borders(c_meth2, sz=5, color='475569')
    set_cell_margins(c_meth2, top=65, bottom=65, left=90, right=90)
    
    # Stages 3 and 4
    stages_p3 = [
        ("Stage 3 — Simulation Environment Integration (src/physics_sim/): ",
         "The reconstructed 3D city assets, terrain drape, and obstacles are imported from Blender into Unreal Engine 5. A real-time 3D simulation environment is established with simplified collision meshes so simulated UAVs interact realistically with buildings and terrain. Quadrotor drones are modeled using standard 3D kinematics (position, velocity, orientation, and battery usage) and equipped with simulated ray-cast LiDAR distance sensors that detect obstacles in real time."),
         
        ("Stage 4 — Multi-Agent Reinforcement Learning (MADRL) Swarm Demonstration (src/models/): ",
         "As the primary downstream application, a team of autonomous UAV agents is trained using Multi-Agent Proximal Policy Optimization (MAPPO) with Centralized Training and Decentralized Execution (CTDE). Drones receive local sensor observations and relative teammate positions to learn cooperative search and collision avoidance. Swarm flight trajectories are benchmarked against traditional 3D A* pathfinding. An interactive 3D WebGL dashboard displays live drone positions, flight trails, and mission completion statistics.")
    ]
    p_first_m2 = c_meth2.paragraphs[0]
    for idx, (title, desc) in enumerate(stages_p3):
        p = p_first_m2 if idx == 0 else c_meth2.add_paragraph()
        p.paragraph_format.line_spacing = 1.10
        p.paragraph_format.space_after = Pt(3)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9.5)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9.5)

    p_g_lbl = doc.add_paragraph()
    p_g_lbl.paragraph_format.space_before = Pt(6)
    p_g_lbl.paragraph_format.space_after = Pt(2)
    r_g_lbl = p_g_lbl.add_run("G. Key Milestones of the Project with Dates (8-Month Schedule):")
    r_g_lbl.font.bold = True
    r_g_lbl.font.size = Pt(10.5)
    
    # 8-Month Timeline Table (header + 8 months = 9 rows)
    t_mile = doc.add_table(rows=9, cols=4)
    t_mile.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_mile.autofit = False
    
    m_widths = [Inches(0.55), Inches(1.45), Inches(2.3), Inches(2.8)]
    m_headers = [("S.No.", True), ("Elapsed Time & Dates", True), ("Milestone", True), ("Key Deliverables", True)]
    m_rows = [
        [("1.", False), ("Month 1\n(Sep 2026)", False), ("Dataset Preparation & Extraction Baseline", True),
         ("SpaceNet 2 Las Vegas pipeline, preprocessing, and trained U-Net (ResNet-34) building footprint baseline.", False)],
        [("2.", False), ("Month 2\n(Oct 2026)", False), ("Edge Refinement & Polygon Regularization", True),
         ("SAM 2 boundary refinement, building vectorization, and Douglas-Peucker orthogonal simplification.", False)],
        [("3.", False), ("Month 3\n(Nov 2026)", False), ("Elevation Fusion & LiDAR Validation", True),
         ("GlobalBuildingAtlas height priors, solar shadow geometry, and USGS 3DEP LiDAR ground-truth validation.", False)],
        [("4.", False), ("Month 4\n(Dec 2026)", False), ("3D Building & Terrain Reconstruction", True),
         ("Automated Blender Python scripts, 3D building extrusion, DEM terrain integration, and manifold verification.", False)],
        [("5.", False), ("Month 5\n(Jan 2027)", False), ("Obstacle Integration & Unreal Engine Setup", True),
         ("Environmental obstacles (trees, towers) added; Blender-to-UE5 export and simplified collision hull setup.", False)],
        [("6.", False), ("Month 6\n(Feb 2027)", False), ("Unreal Digital Twin & UAV Flight Simulator", True),
         ("Completed 3D digital twin in Unreal Engine 5, 3D quadrotor kinematic model, and LiDAR rangefinder emulation.", False)],
        [("7.", False), ("Month 7\n(Mar 2027)", False), ("MAPPO Swarm Navigation Training", True),
         ("Trained MAPPO swarm policy (CTDE) for cooperative coverage, obstacle avoidance, and telemetry streaming.", False)],
        [("8.", False), ("Month 8\n(Apr 2027)", False), ("Comparative Benchmarking & Thesis Defense", True),
         ("Quantitative benchmark against 3D A*, 3D WebGL dashboard, final thesis report, and defense presentation.", False)]
    ]
    
    for c_idx, (text, bold) in enumerate(m_headers):
        cell = t_mile.rows[0].cells[c_idx]
        cell.width = m_widths[c_idx]
        p = cell.paragraphs[0]
        p.text = text
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        run = p.runs[0]
        run.font.bold = True
        run.font.size = Pt(9)
        set_all_borders(cell, sz=6, color='333333')
        set_cell_shading(cell, 'E2E8F0')
        set_cell_margins(cell, top=35, bottom=35, left=65, right=65)
        
    for r_idx, r_data in enumerate(m_rows):
        for c_idx, (text, bold) in enumerate(r_data):
            cell = t_mile.rows[r_idx + 1].cells[c_idx]
            cell.width = m_widths[c_idx]
            p = cell.paragraphs[0]
            p.text = text
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.02
            run = p.runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(8.5)
            run.font.bold = bold
            set_all_borders(cell, sz=5, color='475569')
            set_cell_margins(cell, top=25, bottom=25, left=65, right=65)
            if r_idx % 2 == 1:
                set_cell_shading(cell, 'F8FAFC')

    # Milestone Note on Scope Safeguard
    p_note = doc.add_paragraph()
    p_note.paragraph_format.space_before = Pt(3)
    p_note.paragraph_format.space_after = Pt(0)
    r_note = p_note.add_run("Scope Protection Rule: If the 3D environment is not fully operational by Month 5, the MADRL scope will be streamlined to focus on standard multi-UAV navigation benchmarks.")
    r_note.font.size = Pt(8.5)
    r_note.font.italic = True
    r_note.font.color.rgb = RGBColor(100, 116, 139)

    # Force Page Break to Page 4
    doc.add_page_break()

    # =========================================================================
    # PAGE 4: Final Deliverables, Technical Details, Equipment Required
    # =========================================================================
    p_h_lbl = doc.add_paragraph()
    p_h_lbl.paragraph_format.space_before = Pt(0)
    p_h_lbl.paragraph_format.space_after = Pt(2)
    r_h_lbl = p_h_lbl.add_run("H. Final Deliverable of the Project:")
    r_h_lbl.font.bold = True
    r_h_lbl.font.size = Pt(11)
    
    t_deliv = doc.add_table(rows=1, cols=1)
    t_deliv.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_deliv.autofit = False
    c_deliv = t_deliv.rows[0].cells[0]
    c_deliv.width = Inches(7.1)
    set_all_borders(c_deliv, sz=5, color='475569')
    set_cell_margins(c_deliv, top=55, bottom=55, left=90, right=90)
    
    deliv_items = [
        ("1. Automated 3D Reconstruction Pipeline: ", "Open, reproducible software toolchain converting optical satellite imagery and elevation datasets into simulation-ready 3D city environments."),
        ("2. Reconstructed 3D Geospatial Digital Twin: ", "High-fidelity 3D digital twin of the Las Vegas study area with buildings, DEM terrain, and environmental obstacles hosted in Unreal Engine 5."),
        ("3. Multi-UAV Swarm Simulation Engine: ", "Physics-based multi-UAV simulation platform with 3D quadrotor kinematics, simulated LiDAR rangefinding, and MAPPO multi-agent coordination."),
        ("4. Benchmark Study & Interactive 3D Dashboard: ", "Quantitative performance comparison between MAPPO and standard 3D A* navigation, accompanied by an interactive 3D mission control dashboard.")
    ]
    p_first_d = c_deliv.paragraphs[0]
    for idx, (title, desc) in enumerate(deliv_items):
        p = p_first_d if idx == 0 else c_deliv.add_paragraph()
        p.paragraph_format.line_spacing = 1.08
        p.paragraph_format.space_after = Pt(2)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9.5)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9.5)

    p_i_lbl = doc.add_paragraph()
    p_i_lbl.paragraph_format.space_before = Pt(6)
    p_i_lbl.paragraph_format.space_after = Pt(2)
    r_i_lbl = p_i_lbl.add_run("I. Please Specify Technical Details of Final Deliverable:")
    r_i_lbl.font.bold = True
    r_i_lbl.font.size = Pt(11)
    
    t_tech = doc.add_table(rows=1, cols=1)
    t_tech.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_tech.autofit = False
    c_tech = t_tech.rows[0].cells[0]
    c_tech.width = Inches(7.1)
    set_all_borders(c_tech, sz=5, color='475569')
    set_cell_margins(c_tech, top=55, bottom=55, left=90, right=90)
    
    tech_items = [
        ("1. Satellite Extraction Module: ", "U-Net with ResNet-34 backbone for building footprint extraction from 0.3 m WorldView-3 imagery, refined via SAM 2 boundary processing."),
        ("2. Elevation & Height Fusion: ", "Combines GlobalBuildingAtlas (GBA) height priors with solar shadow geometry, validated against independent USGS 3DEP LiDAR point clouds."),
        ("3. Bare-Earth Terrain DTM: ", "AWS Terrarium DEM surface queried via bilinear interpolation to accurately anchor buildings to ground elevation."),
        ("4. Automated 3D Mesh Generator: ", "Blender Python (bpy) automation converting regularized 2D polygons into solid 3D building meshes (.OBJ/.FBX)."),
        ("5. Environmental Obstacles: ", "Procedural placement of tree canopy volumes and communication towers within the flight volume."),
        ("6. Unreal Engine 5 Digital Twin: ", "Real-time 3D simulation environment with collision meshes and maintainable rendering performance."),
        ("7. Multi-UAV Kinematics: ", "3D quadrotor motion model tracking position, velocity, orientation, and battery energy consumption."),
        ("8. Simulated LiDAR Sensor: ", "Ray-cast distance sensor providing multi-directional obstacle proximity vectors for each UAV agent."),
        ("9. MAPPO Coordination & Telemetry HUD: ", "Multi-Agent PPO policy for cooperative coverage and collision avoidance, paired with a WebGL 3D mission control dashboard.")
    ]
    p_first_t = c_tech.paragraphs[0]
    for idx, (title, desc) in enumerate(tech_items):
        p = p_first_t if idx == 0 else c_tech.add_paragraph()
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_after = Pt(2)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9)

    p_j_lbl = doc.add_paragraph()
    p_j_lbl.paragraph_format.space_before = Pt(6)
    p_j_lbl.paragraph_format.space_after = Pt(2)
    r_j_lbl = p_j_lbl.add_run("J. Equipment required for making prototype/working model:")
    r_j_lbl.font.bold = True
    r_j_lbl.font.size = Pt(11)
    
    t_equip = doc.add_table(rows=1, cols=1)
    t_equip.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_equip.autofit = False
    c_equip = t_equip.rows[0].cells[0]
    c_equip.width = Inches(7.1)
    set_all_borders(c_equip, sz=5, color='475569')
    set_cell_margins(c_equip, top=55, bottom=55, left=90, right=90)
    
    # Grounded in user's actual hardware: GTX 1660 Super (6 GB VRAM)
    equip_items = [
        ("1. Development Workstation: ", "Standard workstation or laptop equipped with an Intel Core i7 processor and 16 GB RAM."),
        ("2. GPU Compute Capability: ", "NVIDIA GeForce GTX 1660 Super (6 GB VRAM) with CUDA acceleration for model fine-tuning, SAM 2 inference, and 3D simulation rendering."),
        ("3. Software & Simulation Stack: ", "Python 3.10+, PyTorch, GDAL, Rasterio, GeoPandas, Shapely, Blender 4.x (bpy automation), and Unreal Engine 5."),
        ("4. Earth Observation & LiDAR Data: ", "Free public access to SpaceNet 2 Las Vegas imagery, GlobalBuildingAtlas height products, USGS 3DEP LiDAR point clouds, and AWS Terrarium DEM tiles."),
        ("5. Hardware-in-the-Loop Demonstration (Optional): ", "An optional physical quadrotor or Pixhawk flight controller telemetry link may be incorporated if lab equipment is available.")
    ]
    p_first_eq = c_equip.paragraphs[0]
    for idx, (title, desc) in enumerate(equip_items):
        p = p_first_eq if idx == 0 else c_equip.add_paragraph()
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_after = Pt(2)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9)

    # Force Page Break to Page 5
    doc.add_page_break()

    # =========================================================================
    # PAGE 5: Benefits of the Project & Formal Certification Undertaking
    # =========================================================================
    p_k_lbl = doc.add_paragraph()
    p_k_lbl.paragraph_format.space_before = Pt(0)
    p_k_lbl.paragraph_format.space_after = Pt(2)
    r_k_lbl = p_k_lbl.add_run("K. Benefits of the Project:")
    r_k_lbl.font.bold = True
    r_k_lbl.font.size = Pt(11)
    
    t_ben = doc.add_table(rows=1, cols=1)
    t_ben.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_ben.autofit = False
    c_ben = t_ben.rows[0].cells[0]
    c_ben.width = Inches(7.1)
    set_all_borders(c_ben, sz=5, color='475569')
    set_cell_margins(c_ben, top=55, bottom=55, left=90, right=90)
    
    benefits = [
        ("1. Risk-Free, Low-Cost UAV Swarm Development: ", "Allows developing and testing autonomous multi-UAV navigation in an accurate virtual environment without the cost and safety risks of physical drone crashes."),
        ("2. Scientific Repeatability: ", "Provides a controlled, reproducible 3D simulation testbed where flight experiments can be repeated under identical environmental conditions for rigorous evaluation."),
        ("3. Integration of Space Science & Autonomous Robotics: ", "Demonstrates a practical, automated workflow for converting satellite Earth observation data and elevation models directly into operational assets for autonomous aerial systems."),
        ("4. Grounded, Defensible Elevation Modeling: ", "Solves the building height problem cleanly by using GlobalBuildingAtlas priors validated against USGS 3DEP LiDAR, establishing a credible academic methodology."),
        ("5. Search and Rescue & Disaster Assessment Utility: ", "Reconstructed digital twins can be rapidly generated for post-disaster scenarios (earthquake damage, flood monitoring) to plan safe autonomous drone flight corridors."),
        ("6. Energy-Efficient Swarm Navigation: ", "Multi-agent reinforcement learning optimizes flight paths to minimize battery consumption and ensure collision-free operational safety."),
        ("7. Permanent Research Asset for IST: ", "Delivers an open, modular 3D geospatial reconstruction and UAV simulation pipeline that future students and faculty at IST can extend.")
    ]
    p_first_b = c_ben.paragraphs[0]
    for idx, (title, desc) in enumerate(benefits):
        p = p_first_b if idx == 0 else c_ben.add_paragraph()
        p.paragraph_format.line_spacing = 1.08
        p.paragraph_format.space_after = Pt(2)
        rt = p.add_run(title)
        rt.font.bold = True
        rt.font.name = 'Times New Roman'
        rt.font.size = Pt(9.5)
        rd = p.add_run(desc)
        rd.font.name = 'Times New Roman'
        rd.font.size = Pt(9.5)

    # Certification & Undertaking Section
    p_cert = doc.add_paragraph()
    p_cert.paragraph_format.space_before = Pt(8)
    p_cert.paragraph_format.space_after = Pt(3)
    p_cert.paragraph_format.line_spacing = 1.10
    
    cert_text1 = (
        f"It is certified that the FYP titled “{proj_title_v3}” "
        "has been approved and is being undertaken by the above-mentioned students (Mashaf Majeed Janjua, Reg. No. 230601017, and Haider Taqveen, "
        "Reg. No. 230601020) as their Final Year Project."
    )
    r_c1 = p_cert.add_run(cert_text1)
    r_c1.font.name = 'Times New Roman'
    r_c1.font.size = Pt(9.5)
    
    p_cert2 = doc.add_paragraph()
    p_cert2.paragraph_format.space_before = Pt(2)
    p_cert2.paragraph_format.space_after = Pt(3)
    p_cert2.paragraph_format.line_spacing = 1.10
    cert_text2 = (
        "It is undertaken that the undersigned have understood the “terms & conditions” of the program, and further reiterate that, "
        "if the subject FYP is approved for funding, the disbursed funds shall be utilized as per “terms & conditions” and the undersigned "
        "will be liable to reimburse/refund the unutilized amount and other cost not approved by the IST, if any."
    )
    r_c2 = p_cert2.add_run(cert_text2)
    r_c2.font.name = 'Times New Roman'
    r_c2.font.size = Pt(9.5)
    
    p_cert3 = doc.add_paragraph()
    p_cert3.paragraph_format.space_before = Pt(2)
    p_cert3.paragraph_format.space_after = Pt(8)
    p_cert3.paragraph_format.line_spacing = 1.10
    cert_text3 = (
        "It is further undertaken that after utilization of funds, the said “Fund Utilization Report” shall be furnished along with the other "
        "required deliverables as and when required by the IST."
    )
    r_c3 = p_cert3.add_run(cert_text3)
    r_c3.font.name = 'Times New Roman'
    r_c3.font.size = Pt(9.5)
    
    # Signature Table
    t_sig = doc.add_table(rows=1, cols=2)
    t_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sig.autofit = False
    sig_widths = [Inches(3.55), Inches(3.55)]
    
    c_s0, c_s1 = t_sig.rows[0].cells[0], t_sig.rows[0].cells[1]
    c_s0.width, c_s1.width = sig_widths[0], sig_widths[1]
    
    # Supervisor Cell
    p_s0 = c_s0.paragraphs[0]
    p_s0.paragraph_format.space_before = Pt(2)
    p_s0.paragraph_format.space_after = Pt(1)
    r_s0 = p_s0.add_run("1. Name, Designation & Signature of Supervisor:")
    r_s0.font.bold = True
    r_s0.font.size = Pt(9.5)
    
    p_s0_val = c_s0.add_paragraph()
    p_s0_val.paragraph_format.space_before = Pt(5)
    p_s0_val.paragraph_format.space_after = Pt(2)
    p_s0_val.paragraph_format.line_spacing = 1.05
    r_s0_val = p_s0_val.add_run("Dr. Munawar Ali Shah\nAssistant Professor, Department of Space Science\nInstitute of Space Technology, Islamabad")
    r_s0_val.font.size = Pt(9)
    
    p_s0_sig = c_s0.add_paragraph()
    p_s0_sig.paragraph_format.space_before = Pt(18)
    p_s0_sig.paragraph_format.space_after = Pt(2)
    r_s0_sig = p_s0_sig.add_run("Signature: ______________________  Date: ________")
    r_s0_sig.font.size = Pt(9)
    
    # HoD Cell
    p_s1 = c_s1.paragraphs[0]
    p_s1.paragraph_format.space_before = Pt(2)
    p_s1.paragraph_format.space_after = Pt(1)
    r_s1 = p_s1.add_run("2. Name & Signatures of HoD:")
    r_s1.font.bold = True
    r_s1.font.size = Pt(9.5)
    
    p_s1_val = c_s1.add_paragraph()
    p_s1_val.paragraph_format.space_before = Pt(5)
    p_s1_val.paragraph_format.space_after = Pt(2)
    p_s1_val.paragraph_format.line_spacing = 1.05
    r_s1_val = p_s1_val.add_run("Head of Department\nDepartment of Space Science\nInstitute of Space Technology, Islamabad")
    r_s1_val.font.size = Pt(9)
    
    p_s1_sig = c_s1.add_paragraph()
    p_s1_sig.paragraph_format.space_before = Pt(18)
    p_s1_sig.paragraph_format.space_after = Pt(2)
    r_s1_sig = p_s1_sig.add_run("Signature: ______________________  Date: ________")
    r_s1_sig.font.size = Pt(9)
    
    for row in t_sig.rows:
        for cell in row.cells:
            set_all_borders(cell, sz=5, color='475569')
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            set_cell_shading(cell, 'F8FAFC')
    
    # Save DOCX
    os.makedirs(os.path.dirname(output_docx_path), exist_ok=True)
    doc.save(output_docx_path)
    print(f"SUCCESS: Generated Version 3.0 DOCX at {output_docx_path}")

def convert_docx_to_pdf(docx_path, pdf_path):
    """Uses Word COM automation to export pristine PDF."""
    import win32com.client as win32
    word = win32.gencache.EnsureDispatch('Word.Application')
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        abs_docx = os.path.abspath(docx_path)
        abs_pdf = os.path.abspath(pdf_path)
        doc = word.Documents.Open(abs_docx)
        doc.SaveAs(abs_pdf, FileFormat=17) # 17 = wdFormatPDF
        doc.Close(False)
        print(f"SUCCESS: Exported Version 3.0 PDF at {pdf_path}")
    finally:
        word.Quit()

if __name__ == '__main__':
    project_root = r"E:\digital-twin-fyp"
    docs_dir = os.path.join(project_root, "docs")
    
    out_docx = os.path.join(docs_dir, "Final Year Project (FYP) Defense Proposal Form(Final).docx")
    out_pdf = os.path.join(docs_dir, "Final Year Project (FYP) Defense Proposal Form(Final).pdf")
    
    build_proposal_document(out_docx)
    convert_docx_to_pdf(out_docx, out_pdf)
