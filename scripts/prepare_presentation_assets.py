"""
Generate professional figures and the IST official logo for the FYP defense PowerPoint.
"""

import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "assets"))
os.makedirs(ASSETS_DIR, exist_ok=True)

# -------------------------------------------------------------------------
# 1. Generate High-Res Official IST Logo
# -------------------------------------------------------------------------
def create_ist_logo():
    fig, ax = plt.subplots(figsize=(4.0, 2.0), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    ax.axis('off')

    # Draw the iconic IST blue orbital swirl / swoosh
    # Center circle / globe
    circle = patches.Circle((0.28, 0.52), 0.32, color='#0284c7', ec='#0369a1', lw=1.5, zorder=2)
    ax.add_patch(circle)

    # Curved orbital white bands slicing the globe
    theta = np.linspace(-np.pi * 0.7, np.pi * 0.2, 100)
    for offset, lw in [(0.0, 4.0), (0.09, 3.0), (0.18, 2.0)]:
        r = 0.32 - offset
        x = 0.28 + r * np.cos(theta) - 0.05
        y = 0.52 + r * np.sin(theta) + 0.04
        ax.plot(x, y, color='white', lw=lw, zorder=3)

    # Draw "ist" text in navy/blue
    ax.text(0.60, 0.36, "ist", fontsize=48, fontweight='bold', color='#0f172a',
            va='center', ha='left', family='sans-serif', zorder=4)

    # Subtitle dot on the 'i' in light blue
    ax.plot([0.62], [0.65], marker='o', markersize=6, color='#0284c7')

    ax.set_xlim(-0.1, 1.1)
    ax.set_ylim(0.0, 1.0)
    
    out_path = os.path.join(ASSETS_DIR, "ist_logo.png")
    plt.savefig(out_path, bbox_inches='tight', transparent=False, pad_inches=0.05, dpi=300)
    plt.close()
    print(f"[OK] IST Logo saved to: {out_path}")

# -------------------------------------------------------------------------
# 2. Extract Stage-1 Real SpaceNet 2 Segmentation Sample
# -------------------------------------------------------------------------
def prepare_segmentation_sample():
    src_img = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "results", "comparison_samples", "mask_AOI_2_Vegas_img1225.png"))
    if not os.path.exists(src_img):
        print(f"[WARN] Sample image not found at {src_img}")
        return
    
    img = Image.open(src_img)
    # The image is 2520 x 630 (4 panels of 630x630: Input Tile, Ground Truth, Predicted Mask, Overlay)
    w, h = img.size
    panel_w = w // 4

    # Let's create an annotated 3-panel display: Satellite Input | Ground Truth Mask | U-Net Prediction (IoU: 0.8062)
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.0), dpi=300)
    fig.patch.set_facecolor('white')

    titles = ["(a) SpaceNet 2 WorldView-3 (0.3m)", "(b) Ground-Truth Building Footprints", "(c) U-Net ResNet-34 Prediction (IoU 0.806)"]
    for i in range(3):
        box = (i * panel_w, 0, (i + 1) * panel_w, h)
        cropped = img.crop(box)
        axes[i].imshow(cropped)
        axes[i].set_title(titles[i], fontsize=10, fontweight='bold', pad=8, color='#0f172a')
        axes[i].axis('off')

    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "fig_segmentation_sample.png")
    plt.savefig(out_path, bbox_inches='tight', dpi=300, facecolor='white')
    plt.close()
    print(f"[OK] Segmentation sample saved to: {out_path}")

# -------------------------------------------------------------------------
# 3. Generate Complete 4-Stage Methodology Pipeline Diagram
# -------------------------------------------------------------------------
def create_pipeline_diagram():
    fig, ax = plt.subplots(figsize=(12, 5.0), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    ax.axis('off')

    stages = [
        ("STAGE 1\nFeature Extraction",
         ["• SpaceNet 2 WorldView-3 (0.3m)", "• U-Net (ResNet-34 Backbone)", "• SAM 2 Boundary Refinement", "• Douglas-Peucker Snapping"],
         "#eff6ff", "#1d4ed8"),
        ("STAGE 2\nElevation & Height Fusion",
         ["• AWS Terrarium DEM (Terrain)", "• GlobalBuildingAtlas (LoD1)", "• Solar Shadow Trigonometry", "• USGS 3DEP LiDAR Validation"],
         "#f0fdf4", "#15803d"),
        ("STAGE 3\n3D Digital Twin Mesh",
         ["• Blender Python (bpy) Extrusion", "• SAVI Vegetation (Trees)", "• Watertight Manifold Check", "• Unreal Engine 5 Import"],
         "#fefce8", "#a16207"),
        ("STAGE 4\nMulti-UAV Swarm (MAPPO)",
         ["• 3D Quadrotor Kinematics", "• Ray-Cast LiDAR Rangefinding", "• MAPPO Swarm Policy (CTDE)", "• Benchmark vs. 3D A* Search"],
         "#faf5ff", "#7e22ce")
    ]

    for idx, (title, points, fill_color, border_color) in enumerate(stages):
        x = 0.04 + idx * 0.245
        y = 0.15
        w = 0.22
        h = 0.70

        # Draw card box
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
                                      facecolor=fill_color, edgecolor=border_color, linewidth=2, zorder=2)
        ax.add_patch(rect)

        # Header banner inside card
        header_rect = patches.FancyBboxPatch((x, y + h - 0.18), w, 0.18, boxstyle="round,pad=0.02,rounding_size=0.03",
                                            facecolor=border_color, edgecolor=border_color, linewidth=1, zorder=3)
        ax.add_patch(header_rect)

        # Title text
        ax.text(x + w / 2, y + h - 0.09, title, fontsize=10.5, fontweight='bold', color='white',
                ha='center', va='center', zorder=4)

        # Body bullets
        bullet_y = y + h - 0.26
        for pt in points:
            ax.text(x + 0.015, bullet_y, pt, fontsize=8.5, color='#1e293b', va='center', zorder=4)
            bullet_y -= 0.11

        # Arrow between stages
        if idx < 3:
            ax.annotate('', xy=(x + w + 0.022, y + h / 2), xytext=(x + w + 0.003, y + h / 2),
                        arrowprops=dict(arrowstyle="->", color='#64748b', lw=2.5, mutation_scale=15), zorder=5)

    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.0)

    out_path = os.path.join(ASSETS_DIR, "fig_pipeline_architecture.png")
    plt.savefig(out_path, bbox_inches='tight', dpi=300, facecolor='white')
    plt.close()
    print(f"[OK] Pipeline diagram saved to: {out_path}")

# -------------------------------------------------------------------------
# 4. Generate Solar Shadow & LiDAR Elevation Schematic
# -------------------------------------------------------------------------
def create_shadow_lidar_diagram():
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    ax.axis('off')

    # Ground level
    ax.plot([-0.2, 2.2], [0.2, 0.2], color='#334155', lw=3)
    ax.text(0.1, 0.12, "Bare-Earth DEM Terrain Surface (z_ground)", fontsize=9, color='#64748b', style='italic')

    # Building block
    b_rect = patches.Rectangle((0.5, 0.2), 0.6, 0.6, facecolor='#cbd5e1', edgecolor='#1e293b', lw=2, zorder=3)
    ax.add_patch(b_rect)
    ax.text(0.8, 0.5, "Reconstructed\nBuilding", fontsize=11, fontweight='bold', color='#0f172a', ha='center', va='center', zorder=4)

    # Shadow on ground
    shadow = patches.Rectangle((1.1, 0.2), 0.7, 0.04, facecolor='#475569', edgecolor='none', zorder=2)
    ax.add_patch(shadow)
    ax.text(1.45, 0.12, "Shadow Length (L_shadow)", fontsize=9, color='#0f172a', ha='center', fontweight='bold')

    # Sun ray angle
    ax.plot([0.3, 1.1], [1.0, 0.8], color='#f59e0b', lw=2.5, ls='--', zorder=5)
    ax.plot([1.1, 1.8], [0.8, 0.2], color='#f59e0b', lw=2.5, ls='--', zorder=5)
    ax.text(0.2, 1.05, "Sun Elevation (θ_s)", fontsize=10, color='#d97706', fontweight='bold')

    # Trigonometry formula badge
    trig_box = patches.FancyBboxPatch((1.2, 0.65), 0.85, 0.28, boxstyle="round,pad=0.03",
                                      facecolor='#eff6ff', edgecolor='#2563eb', lw=1.5, zorder=5)
    ax.add_patch(trig_box)
    ax.text(1.625, 0.79, "Shadow Formula:\nh = L_shadow · tan(θ_s)", fontsize=9.5, fontweight='bold', color='#1d4ed8', ha='center', va='center', zorder=6)

    # LiDAR Point Cloud Returns on Roof & Ground
    np.random.seed(42)
    # Roof points (ASPRS Class 6)
    rx = np.random.uniform(0.52, 1.08, 30)
    ry = np.random.uniform(0.79, 0.83, 30)
    ax.scatter(rx, ry, color='#ef4444', s=20, zorder=6, label='LiDAR Roof Returns (Class 6)')

    # Ground points (ASPRS Class 2)
    gx = np.random.uniform(-0.1, 0.45, 20)
    gy = np.random.uniform(0.19, 0.22, 20)
    ax.scatter(gx, gy, color='#10b981', s=20, zorder=6, label='LiDAR Ground Returns (Class 2)')

    # Height dimension arrow
    ax.annotate('', xy=(0.42, 0.8), xytext=(0.42, 0.2),
                arrowprops=dict(arrowstyle="<->", color='#2563eb', lw=2.5), zorder=5)
    ax.text(0.36, 0.5, "Height (H)", fontsize=11, fontweight='bold', color='#2563eb', rotation=90, va='center', ha='center')

    # Legend
    ax.legend(loc='upper right', frameon=True, facecolor='#ffffff', edgecolor='#cbd5e1', fontsize=8.5)

    ax.set_xlim(-0.25, 2.2)
    ax.set_ylim(0.0, 1.15)

    out_path = os.path.join(ASSETS_DIR, "fig_elevation_shadow_lidar.png")
    plt.savefig(out_path, bbox_inches='tight', dpi=300, facecolor='white')
    plt.close()
    print(f"[OK] Elevation shadow LiDAR schematic saved to: {out_path}")

# -------------------------------------------------------------------------
# 5. Generate Professional 8-Month GANTT Chart
# -------------------------------------------------------------------------
def create_gantt_chart():
    fig, ax = plt.subplots(figsize=(11, 4.8), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    tasks = [
        "M1: Dataset Prep & U-Net Baseline",
        "M2: SAM 2 Boundary Refinement",
        "M3: DEM Terrain & LiDAR Height Validation",
        "M4: Blender 3D Building Extrusion",
        "M5: Obstacles (SAVI Trees) & UE5 Setup",
        "M6: UE5 Digital Twin & Drone Kinematics",
        "M7: MAPPO Swarm Training & Avoidance",
        "M8: Benchmark vs. 3D A* & Thesis Defense"
    ]

    starts = [0, 1, 2, 3, 4, 5, 6, 7]
    durations = [1, 1, 1, 1, 1, 1, 1, 1]
    colors = ['#10b981', '#3b82f6', '#3b82f6', '#3b82f6', '#3b82f6', '#3b82f6', '#3b82f6', '#8b5cf6']

    y_pos = np.arange(len(tasks))
    ax.barh(y_pos, durations, left=starts, height=0.55, align='center', color=colors, edgecolor='#1e293b', lw=1.2, zorder=3)

    # Highlight Completed Month 1
    ax.text(0.5, 0, "COMPLETED (IoU 0.8062)", color='white', fontweight='bold', fontsize=8, ha='center', va='center', zorder=4)

    months = ["Month 1\n(Sep '26)", "Month 2\n(Oct '26)", "Month 3\n(Nov '26)", "Month 4\n(Dec '26)",
              "Month 5\n(Jan '27)", "Month 6\n(Feb '27)", "Month 7\n(Mar '27)", "Month 8\n(Apr '27)"]

    ax.set_yticks(y_pos)
    ax.set_yticklabels(tasks, fontsize=9.5, fontweight='bold', color='#1e293b')
    ax.invert_yaxis()

    ax.set_xticks(range(9))
    ax.set_xticklabels(months + ["Finish"], fontsize=8.5, color='#475569')

    ax.grid(axis='x', linestyle='--', alpha=0.5, color='#cbd5e1', zorder=1)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#94a3b8')
    ax.spines['bottom'].set_color('#94a3b8')

    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "fig_gantt_chart.png")
    plt.savefig(out_path, bbox_inches='tight', dpi=300, facecolor='white')
    plt.close()
    print(f"[OK] GANTT chart saved to: {out_path}")

# -------------------------------------------------------------------------
# 6. Generate Multi-UAV Swarm Navigation Graphic
# -------------------------------------------------------------------------
def create_swarm_graphic():
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    ax.axis('off')

    # Draw 3D-like perspective buildings
    buildings = [
        (0.1, 0.1, 0.22, 0.65, "#94a3b8"),
        (0.38, 0.1, 0.24, 0.78, "#64748b"),
        (0.68, 0.1, 0.22, 0.55, "#94a3b8")
    ]
    for bx, by, bw, bh, col in buildings:
        # Main building face
        b_face = patches.Rectangle((bx, by), bw, bh, facecolor=col, edgecolor='#1e293b', lw=1.5, zorder=2)
        ax.add_patch(b_face)
        # Windows
        for wx in np.linspace(bx + 0.04, bx + bw - 0.05, 3):
            for wy in np.linspace(by + 0.05, by + bh - 0.08, 6):
                w_rect = patches.Rectangle((wx, wy), 0.03, 0.05, facecolor='#f8fafc', edgecolor='#94a3b8', lw=0.5, zorder=3)
                ax.add_patch(w_rect)

    # Street ground
    ground = patches.Rectangle((0.0, 0.0), 1.0, 0.1, facecolor='#334155', edgecolor='none', zorder=1)
    ax.add_patch(ground)
    ax.text(0.5, 0.03, "Urban Street Corridor (Flight Space)", color='white', fontsize=9, ha='center', fontweight='bold', zorder=2)

    # Drone 1
    d1 = (0.28, 0.88)
    ax.plot([d1[0]], [d1[1]], marker='o', markersize=14, color='#2563eb', zorder=6)
    ax.plot([d1[0]-0.04, d1[0]+0.04], [d1[1], d1[1]], color='#1e293b', lw=3, zorder=5)
    ax.text(d1[0], d1[1] + 0.04, "UAV Agent 1", fontsize=8.5, fontweight='bold', color='#1d4ed8', ha='center')

    # Drone 2
    d2 = (0.58, 0.92)
    ax.plot([d2[0]], [d2[1]], marker='o', markersize=14, color='#10b981', zorder=6)
    ax.plot([d2[0]-0.04, d2[0]+0.04], [d2[1], d2[1]], color='#1e293b', lw=3, zorder=5)
    ax.text(d2[0], d2[1] + 0.04, "UAV Agent 2", fontsize=8.5, fontweight='bold', color='#047857', ha='center')

    # Drone 3
    d3 = (0.85, 0.78)
    ax.plot([d3[0]], [d3[1]], marker='o', markersize=14, color='#8b5cf6', zorder=6)
    ax.plot([d3[0]-0.04, d3[0]+0.04], [d3[1], d3[1]], color='#1e293b', lw=3, zorder=5)
    ax.text(d3[0], d3[1] + 0.04, "UAV Agent 3", fontsize=8.5, fontweight='bold', color='#6d28d9', ha='center')

    # Virtual LiDAR Ray-Casts (dashed lines from drones to building walls)
    ax.plot([d1[0], 0.32], [d1[1], 0.75], color='#ef4444', lw=1.2, ls=':', zorder=4)
    ax.plot([d1[0], 0.38], [d1[1], 0.82], color='#ef4444', lw=1.2, ls=':', zorder=4)
    ax.plot([d2[0], 0.62], [d2[1], 0.88], color='#ef4444', lw=1.2, ls=':', zorder=4)
    ax.plot([d2[0], 0.68], [d2[1], 0.65], color='#ef4444', lw=1.2, ls=':', zorder=4)
    ax.text(0.48, 0.82, "Simulated LiDAR Proximity Rays", fontsize=8, color='#dc2626', fontweight='bold', zorder=7)

    # Inter-drone communication mesh links
    ax.plot([d1[0], d2[0]], [d1[1], d2[1]], color='#0284c7', lw=2, ls='--', zorder=4)
    ax.plot([d2[0], d3[0]], [d2[1], d3[1]], color='#0284c7', lw=2, ls='--', zorder=4)
    ax.text(0.43, 0.94, "MAPPO Cooperative State Sharing", fontsize=8, color='#0369a1', fontweight='bold', ha='center')

    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(0.0, 1.05)

    out_path = os.path.join(ASSETS_DIR, "fig_uav_swarm_concept.png")
    plt.savefig(out_path, bbox_inches='tight', dpi=300, facecolor='white')
    plt.close()
    print(f"[OK] Swarm graphic saved to: {out_path}")

if __name__ == "__main__":
    create_ist_logo()
    prepare_segmentation_sample()
    create_pipeline_diagram()
    create_shadow_lidar_diagram()
    create_gantt_chart()
    create_swarm_graphic()
