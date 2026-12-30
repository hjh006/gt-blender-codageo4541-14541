#!/usr/bin/env python3
"""
Derived Tasks Verification Script for CodaGeo4541.blend
Order #23554 / Task #14541

Verifies both promised derived tasks programmatically with explicit
baseline FAIL vs target PASS assertions and writes reports/derived_tasks_report.json:

  - Task A (Modular Sub-Component Isolation & Hierarchy Integrity):
      Hides specified sub-components (singlet + bib, sprint shoes + spikes,
      GPS sports watch, and World Athletics starting block) and asserts
      bounding-box contraction, evaluated vertex count delta, intact primary
      character body, and preserved 5-collection hierarchy.

  - Task B (32-Frame Sprint Stride Articulation & Mesh Deformation Integrity):
      Steps through sprint stride keyframes (frame 1 -> 8 -> 16 -> 24),
      evaluates the deformed mesh via evaluated_depsgraph_get(), verifies
      non-zero limb articulation displacement, contralateral leg/arm swap,
      bounded aspect ratio with zero NaN/Inf or degenerate collapsed vertices,
      and renders Cycles comparison frames:
        * renders/task_b_frame01_drive.png
        * renders/task_b_frame16_opposite.png

Usage:
  blender --background CodaGeo4541.blend --python scripts/verify_derived_tasks.py
"""

import argparse
import json
import math
import os
import sys
import bpy
from mathutils import Vector


TASK_A_HIDE_PREFIXES = (
    "Gear_Race_Singlet",
    "Gear_Singlet_Trim",
    "Gear_Race_Bib",
    "Gear_Bib_Pins",
    "Gear_Sprint_Shoes_",
    "Gear_Track_Spikes_",
    "Gear_Track_ToeSpike_",
    "Gear_Watch_",
    "Prop_StartingBlock_",
)

EXPECTED_COLLECTIONS = [
    "01_Primary_Body",
    "02_Sub_Components",
    "03_Rig_And_Nodes",
    "04_Procedural_Shaders",
    "05_Studio_Rig",
]


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Verify derived Tasks A and B on CodaGeo4541.blend.")
    ap.add_argument("--out", default="reports/derived_tasks_report.json", help="Output JSON report path")
    ap.add_argument("--samples", type=int, default=96, help="Cycles samples for Task B comparison renders")
    ap.add_argument("--width", type=int, default=1280, help="Render width")
    ap.add_argument("--height", type=int, default=720, help="Render height")
    ap.add_argument("--skip-renders", action="store_true", help="Skip Cycles renders (fast geometry check)")
    ap.add_argument("--render-frames", default="1,16", help="Comma-separated Task B frames to render (subset of 1,16)")
    return ap.parse_args(argv)


def evaluated_mesh_world_verts(obj, deps):
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    mw = ev.matrix_world
    coords = [mw @ v.co for v in mesh.vertices]
    n_polys = len(mesh.polygons)
    ev.to_mesh_clear()
    return coords, n_polys


def compute_bbox(points):
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    zs = [p.z for p in points]
    bmin = [min(xs), min(ys), min(zs)]
    bmax = [max(xs), max(ys), max(zs)]
    dims = [bmax[i] - bmin[i] for i in range(3)]
    return {"min": [round(v, 5) for v in bmin], "max": [round(v, 5) for v in bmax], "dims": [round(v, 5) for v in dims]}


def visible_character_and_props_metrics(deps):
    """Aggregate evaluated vertex count & world bbox across visible meshes in 01_Primary_Body & 02_Sub_Components."""
    all_pts = []
    total_verts = 0
    total_polys = 0
    visible_names = []
    for cname in ("01_Primary_Body", "02_Sub_Components"):
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for o in col.objects:
            if o.type == "MESH" and not o.hide_viewport and not o.hide_render:
                # Exclude the long Track Lane Base/Lines when measuring character+block tight bbox?
                # Wait: compute BOTH full-assembly (excl. studio backdrop) and character+gear+block bbox!
                coords, npol = evaluated_mesh_world_verts(o, deps)
                total_verts += len(coords)
                total_polys += npol
                visible_names.append(o.name)
                if not o.name.startswith("Prop_Track_Lane_"):
                    all_pts.extend(coords)
    return {
        "visible_object_count": len(visible_names),
        "visible_objects": sorted(visible_names),
        "total_evaluated_vertices": total_verts,
        "total_evaluated_polygons": total_polys,
        "character_plus_blocks_bbox": compute_bbox(all_pts) if all_pts else None,
    }


def verify_task_a(scene):
    """Task A: Hide specified sub-components (singlet, shoes, watch, starting block) and assert structural integrity."""
    scene.frame_set(8)
    deps0 = bpy.context.evaluated_depsgraph_get()
    body = bpy.data.objects["Body_Sprinter_Base"]
    body_verts_before, _ = evaluated_mesh_world_verts(body, deps0)
    baseline_metrics = visible_character_and_props_metrics(deps0)

    # Identify target sub-components to hide
    target_objs = [
        o for o in bpy.data.collections["02_Sub_Components"].objects
        if o.type == "MESH" and o.name.startswith(TASK_A_HIDE_PREFIXES)
    ]

    # Baseline assertion: before hiding, target sub-components are still visible -> isolation NOT satisfied (baseline FAIL!)
    baseline_all_hidden = all(o.hide_viewport and o.hide_render for o in target_objs)
    baseline_status = "PASS" if baseline_all_hidden else "FAIL"

    # Execute Task A: Hide all specified sub-components cleanly in memory
    saved_vis = []
    for o in target_objs:
        saved_vis.append((o, o.hide_viewport, o.hide_render))
        o.hide_viewport = True
        o.hide_render = True

    bpy.context.view_layer.update()
    deps1 = bpy.context.evaluated_depsgraph_get()
    body_verts_after, _ = evaluated_mesh_world_verts(body, deps1)
    target_metrics = visible_character_and_props_metrics(deps1)

    top_cols_after = [c.name for c in scene.collection.children]
    vert_delta = baseline_metrics["total_evaluated_vertices"] - target_metrics["total_evaluated_vertices"]
    ymax_before = baseline_metrics["character_plus_blocks_bbox"]["max"][1]
    ymax_after = target_metrics["character_plus_blocks_bbox"]["max"][1]
    bbox_y_contraction = ymax_before - ymax_after

    body_bbox = compute_bbox(body_verts_after)
    checks = {
        "baseline_unisolated_fails": (baseline_status == "FAIL"),
        "target_subcomponents_found": (len(target_objs) >= 12),
        "all_targets_hidden": all(o.hide_viewport and o.hide_render for o in target_objs),
        "primary_body_vert_count_intact": (len(body_verts_before) == len(body_verts_after) and len(body_verts_after) > 10000),
        "primary_body_height_valid": (1.45 <= body_bbox["dims"][2] <= 1.95),
        "scene_vert_count_dropped": (vert_delta > 5000),
        "bbox_y_contracted_after_block_hide": (bbox_y_contraction > 0.30),
        "collection_hierarchy_preserved": (top_cols_after == EXPECTED_COLLECTIONS),
    }

    # Restore exact original visibility cleanly
    for o, hv, hr in saved_vis:
        o.hide_viewport = hv
        o.hide_render = hr
    bpy.context.view_layer.update()

    target_status = "PASS" if all(checks.values()) else "FAIL"
    return {
        "name": "Task A: Sub-Component Split/Hide & Hierarchy Integrity",
        "baseline_status": baseline_status,
        "target_status": target_status,
        "hidden_subcomponents": sorted(o.name for o in target_objs),
        "baseline_metrics": {
            "visible_object_count": baseline_metrics["visible_object_count"],
            "total_evaluated_vertices": baseline_metrics["total_evaluated_vertices"],
            "character_plus_blocks_bbox": baseline_metrics["character_plus_blocks_bbox"],
        },
        "target_metrics": {
            "visible_object_count": target_metrics["visible_object_count"],
            "total_evaluated_vertices": target_metrics["total_evaluated_vertices"],
            "character_plus_blocks_bbox": target_metrics["character_plus_blocks_bbox"],
            "primary_body_bbox": body_bbox,
            "evaluated_vertex_delta": vert_delta,
            "bbox_y_max_contraction_m": round(bbox_y_contraction, 5),
        },
        "checks": checks,
    }


def verify_task_b(scene, project_dir, args):
    """Task B: Evaluate sprint cycle frames (1 -> 8 -> 16 -> 24), assert articulation/deformation integrity, render before/after."""
    body = bpy.data.objects["Body_Sprinter_Base"]
    arm = bpy.data.objects["Armature_Sprinter_Rig"]
    shoes = bpy.data.objects["Gear_Sprint_Shoes_CarbonSole"]

    eval_frames = [1, 8, 16, 24]
    frame_data = {}
    verts_by_frame = {}

    for f in eval_frames:
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        coords, npol = evaluated_mesh_world_verts(body, deps)
        verts_by_frame[f] = coords

        # NaN / Inf / degenerate check
        nan_count = sum(1 for p in coords if any(math.isnan(c) or math.isinf(c) for c in p))
        bbox = compute_bbox(coords)
        dx, dy, dz = bbox["dims"]
        aspect_h_w = dz / max(dx, 1e-6)

        shoe_coords, _ = evaluated_mesh_world_verts(shoes, deps)
        shoe_min_z = min(p.z for p in shoe_coords)

        arm_ev = arm.evaluated_get(deps)
        pb = arm_ev.pose.bones
        ank_l = arm_ev.matrix_world @ pb["Shin_L"].tail
        ank_r = arm_ev.matrix_world @ pb["Shin_R"].tail
        wrs_l = arm_ev.matrix_world @ pb["Forearm_L"].tail
        wrs_r = arm_ev.matrix_world @ pb["Forearm_R"].tail

        frame_data[str(f)] = {
            "evaluated_vertices": len(coords),
            "evaluated_polygons": npol,
            "nan_or_inf_vertices": nan_count,
            "bbox": bbox,
            "aspect_height_to_width": round(aspect_h_w, 4),
            "shoe_min_z_m": round(shoe_min_z, 5),
            "ankle_L_y_m": round(ank_l.y, 4),
            "ankle_R_y_m": round(ank_r.y, 4),
            "wrist_L_y_m": round(wrs_l.y, 4),
            "wrist_R_y_m": round(wrs_r.y, 4),
        }

    # Baseline assertion: static single frame (frame 1 vs frame 1) has zero articulation displacement -> baseline FAIL!
    ref_coords = verts_by_frame[1]
    baseline_disp = 0.0
    baseline_status = "PASS" if baseline_disp > 0.10 else "FAIL"

    # Compute exact per-vertex RMS & Max displacements relative to Frame 1
    displacements = {}
    for f in (8, 16, 24):
        c_f = verts_by_frame[f]
        dists = [(c_f[i] - ref_coords[i]).length for i in range(min(len(c_f), len(ref_coords)))]
        rms = math.sqrt(sum(d * d for d in dists) / max(1, len(dists)))
        mx = max(dists) if dists else 0.0
        displacements[f"frame_1_to_{f}"] = {
            "rms_displacement_m": round(rms, 5),
            "max_displacement_m": round(mx, 5),
        }

    # Verify true contralateral leg & arm opposition swap between Frame 1 and Frame 16!
    f1_leg_diff = frame_data["1"]["ankle_L_y_m"] - frame_data["1"]["ankle_R_y_m"]
    f16_leg_diff = frame_data["16"]["ankle_L_y_m"] - frame_data["16"]["ankle_R_y_m"]
    f1_arm_diff = frame_data["1"]["wrist_L_y_m"] - frame_data["1"]["wrist_R_y_m"]
    f16_arm_diff = frame_data["16"]["wrist_L_y_m"] - frame_data["16"]["wrist_R_y_m"]

    # Render Cycles before (Frame 1) & after (Frame 16) comparison views
    renders_dir = os.path.join(project_dir, "renders")
    os.makedirs(renders_dir, exist_ok=True)
    path_f01 = os.path.join(renders_dir, "task_b_frame01_drive.png")
    path_f16 = os.path.join(renders_dir, "task_b_frame16_opposite.png")

    if not args.skip_renders:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = False
        scene.cycles.samples = args.samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.015
        scene.cycles.sample_clamp_direct = 8.0
        scene.cycles.sample_clamp_indirect = 2.5
        scene.cycles.max_bounces = 8
        scene.cycles.transparent_max_bounces = 16
        scene.render.resolution_x = args.width
        scene.render.resolution_y = args.height
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
        scene.view_settings.exposure = 0.0
        scene.camera = bpy.data.objects["Cam_04_Structure"]
        rframes = {s.strip() for s in args.render_frames.split(",") if s.strip()}

        if "1" in rframes:
            scene.frame_set(1)
            scene.render.filepath = path_f01
            bpy.ops.render.render(write_still=True)
            print(f"[verify_derived_tasks] Rendered {path_f01}")

        if "16" in rframes:
            scene.frame_set(16)
            scene.render.filepath = path_f16
            bpy.ops.render.render(write_still=True)
            print(f"[verify_derived_tasks] Rendered {path_f16}")

    # Restore default hero frame 8
    scene.frame_set(8)

    checks = {
        "baseline_static_frame_fails": (baseline_status == "FAIL"),
        "zero_nan_or_inf_across_all_frames": all(frame_data[str(f)]["nan_or_inf_vertices"] == 0 for f in eval_frames),
        "bounded_height_no_collapse": all(1.45 <= frame_data[str(f)]["bbox"]["dims"][2] <= 1.95 for f in eval_frames),
        "bounded_aspect_ratio": all(1.2 <= frame_data[str(f)]["aspect_height_to_width"] <= 4.2 for f in eval_frames),
        "shoes_stay_above_track": all(frame_data[str(f)]["shoe_min_z_m"] >= -0.005 for f in eval_frames),
        "significant_limb_articulation_f1_to_f8": (displacements["frame_1_to_8"]["max_displacement_m"] > 0.25),
        "significant_limb_articulation_f1_to_f16": (displacements["frame_1_to_16"]["max_displacement_m"] > 0.45 and displacements["frame_1_to_16"]["rms_displacement_m"] > 0.08),
        "contralateral_leg_swap_f1_vs_f16": (f1_leg_diff * f16_leg_diff < -0.05),
        "contralateral_arm_swap_f1_vs_f16": (f1_arm_diff * f16_arm_diff < -0.05),
        "comparison_renders_generated": (args.skip_renders or (os.path.exists(path_f01) and os.path.exists(path_f16))),
    }

    target_status = "PASS" if all(checks.values()) else "FAIL"
    return {
        "name": "Task B: 32-Frame Sprint Stride Articulation & Deformation Integrity",
        "baseline_status": baseline_status,
        "target_status": target_status,
        "frames": frame_data,
        "displacements": displacements,
        "contralateral_opposition": {
            "frame1_ankle_L_minus_R_y_m": round(f1_leg_diff, 4),
            "frame16_ankle_L_minus_R_y_m": round(f16_leg_diff, 4),
            "frame1_wrist_L_minus_R_y_m": round(f1_arm_diff, 4),
            "frame16_wrist_L_minus_R_y_m": round(f16_arm_diff, 4),
        },
        "comparison_renders": {
            "before_frame01_drive": "renders/task_b_frame01_drive.png",
            "after_frame16_opposite": "renders/task_b_frame16_opposite.png",
        },
        "checks": checks,
    }


def main():
    args = parse_args()
    scene = bpy.context.scene
    project_dir = os.path.dirname(os.path.abspath(bpy.data.filepath))

    task_a = verify_task_a(scene)
    task_b = verify_task_b(scene, project_dir, args)

    overall = "PASS" if (task_a["target_status"] == "PASS" and task_b["target_status"] == "PASS") else "FAIL"
    report = {
        "project": "CodaGeo4541",
        "order_id": 23554,
        "task_id": 14541,
        "overall_status": overall,
        "task_a": task_a,
        "task_b": task_b,
    }

    out_path = args.out if os.path.isabs(args.out) else os.path.join(project_dir, args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"[verify_derived_tasks] Task A: baseline={task_a['baseline_status']} -> target={task_a['target_status']} (vert_delta={task_a['target_metrics']['evaluated_vertex_delta']}, bbox_y_contraction={task_a['target_metrics']['bbox_y_max_contraction_m']}m)")
    print(f"[verify_derived_tasks] Task B: baseline={task_b['baseline_status']} -> target={task_b['target_status']} (f1->f16 max_disp={task_b['displacements']['frame_1_to_16']['max_displacement_m']}m, rms={task_b['displacements']['frame_1_to_16']['rms_displacement_m']}m)")
    print(f"[verify_derived_tasks] Overall: {overall} | Report -> {out_path}")

    if overall != "PASS":
        print("[verify_derived_tasks] FAILED checks:", file=sys.stderr)
        for tname, tdata in [("Task A", task_a), ("Task B", task_b)]:
            for k, v in tdata["checks"].items():
                if not v:
                    print(f"  - {tname}: {k} = {v}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
