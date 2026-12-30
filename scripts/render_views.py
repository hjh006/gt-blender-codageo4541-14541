#!/usr/bin/env python3
"""
Production 4-View Cycles Renderer for CodaGeo4541.blend
Order #23554 / Task #14541

Renders 4 high-resolution 1280x720 Cycles (CPU, use_denoising=False, AgX, 96 samples) views:
  - renders/01_hero_main.png          (Cam_01_Hero, Frame 8 dynamic airborne stride)
  - renders/02_detail_closeup.png     (Cam_02_Closeup, Frame 8 head/face/jersey/#4541 bib/GPS watch)
  - renders/03_wireframe_topology.png (Cam_03_Topology, Frame 8 real quad wireframe overlay on studio clay)
  - renders/04_structure_profile.png  (Cam_04_Structure, Frame 8 side biomechanical profile + IK/stride overlays)

All wireframe and biomechanical overlay helpers are strictly in-memory and NEVER modify CodaGeo4541.blend.

Usage:
  blender --background CodaGeo4541.blend --python scripts/render_views.py
"""

import argparse
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Render 4 studio Cycles views of CodaGeo4541.blend.")
    ap.add_argument("--out-dir", default="renders", help="Output renders directory")
    ap.add_argument("--samples", type=int, default=96, help="Cycles sample count (default: 96)")
    ap.add_argument("--width", type=int, default=1280, help="Render width (default: 1280)")
    ap.add_argument("--height", type=int, default=720, help="Render height (default: 720)")
    ap.add_argument("--frame", type=int, default=8, help="Hero pose frame (default: 8)")
    ap.add_argument("--views", default="1,2,3,4", help="Comma-separated view numbers to render (default: 1,2,3,4)")
    return ap.parse_args(argv)


def configure_cycles(scene, width, height, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False  # Blender 4.0.2 compiled without OpenImageDenoiser!
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.sample_clamp_direct = 8.0
    scene.cycles.sample_clamp_indirect = 2.5
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 16
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def make_clay_and_wire_materials():
    mat_clay = bpy.data.materials.new("_Tmp_Mat_Topo_Clay")
    mat_clay.use_nodes = True
    nt = mat_clay.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.80, 0.86, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.25

    mat_wire = bpy.data.materials.new("_Tmp_Mat_Topo_Wire")
    mat_wire.use_nodes = True
    nt2 = mat_wire.node_tree
    bsdf2 = nt2.nodes.get("Principled BSDF")
    bsdf2.inputs["Base Color"].default_value = (0.015, 0.055, 0.18, 1.0)
    bsdf2.inputs["Roughness"].default_value = 0.35
    bsdf2.inputs["Emission Color"].default_value = (0.02, 0.14, 0.38, 1.0)
    bsdf2.inputs["Emission Strength"].default_value = 0.35
    return mat_clay, mat_wire


def make_emissive_mat(name, rgba, strength=2.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Emission Color"].default_value = rgba
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.25
    return m


def render_wireframe_topology(scene, out_path):
    """Apply real in-memory quad wireframe overlay on studio clay, render, then restore scene cleanly."""
    mat_clay, mat_wire = make_clay_and_wire_materials()
    saved_state = []

    target_cols = {"01_Primary_Body", "02_Sub_Components"}
    target_objs = []
    for cname in target_cols:
        col = bpy.data.collections.get(cname)
        if col:
            for o in col.objects:
                if o.type == "MESH" and not o.hide_render:
                    target_objs.append(o)

    for o in target_objs:
        orig_mats = list(o.data.materials)
        sub_levels = []
        disabled_outlines = []
        for m in o.modifiers:
            if m.type == "SUBSURF":
                sub_levels.append((m.name, m.levels, m.render_levels))
                # Preview 1 subdivision level on body so clean quad topology edge flow is ultra-legible!
                m.render_levels = 1 if o.name == "Body_Sprinter_Base" else 0
                m.levels = m.render_levels
            elif m.type == "SOLIDIFY" and m.name.startswith("Outline_"):
                disabled_outlines.append((m.name, m.show_render, m.show_viewport))
                m.show_render = False
                m.show_viewport = False

        o.data.materials.clear()
        o.data.materials.append(mat_clay)
        o.data.materials.append(mat_wire)

        wf = o.modifiers.new("_Tmp_QuadWireframe", "WIREFRAME")
        wf.use_replace = False
        wf.thickness = 0.0014 if o.name.startswith("Body_") or o.name.startswith("Gear_") else 0.0022
        wf.use_even_offset = False
        wf.use_relative_offset = False
        wf.material_offset = 1
        saved_state.append((o, orig_mats, sub_levels, disabled_outlines, wf.name))

    scene.camera = bpy.data.objects["Cam_03_Topology"]
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    # Restore exact original materials & modifiers cleanly
    for o, orig_mats, sub_levels, disabled_outlines, wf_name in saved_state:
        wf = o.modifiers.get(wf_name)
        if wf:
            o.modifiers.remove(wf)
        for mname, lv, rlv in sub_levels:
            m = o.modifiers.get(mname)
            if m:
                m.levels = lv
                m.render_levels = rlv
        for mname, sr, sv in disabled_outlines:
            m = o.modifiers.get(mname)
            if m:
                m.show_render = sr
                m.show_viewport = sv
        o.data.materials.clear()
        for om in orig_mats:
            o.data.materials.append(om)

    bpy.data.materials.remove(mat_clay)
    bpy.data.materials.remove(mat_wire)


def render_structure_profile(scene, out_path, hero_frame):
    """Render solid side biomechanical profile + subtle in-memory IK controller rings & 32-frame stride arcs."""
    tmp_objs = []
    mat_cyan = make_emissive_mat("_Tmp_Mat_IK_Cyan", (0.05, 0.82, 1.00, 1.0), strength=2.6)
    mat_volt = make_emissive_mat("_Tmp_Mat_IK_Volt", (0.68, 1.00, 0.05, 1.0), strength=2.2)

    arm = bpy.data.objects.get("Armature_Sprinter_Rig")
    studio_col = bpy.data.collections.get("05_Studio_Rig") or scene.collection

    # 1. Sample 32-frame evaluated ankle trajectories for Left (cyan) & Right (volt) feet!
    if arm:
        traj_l, traj_r = [], []
        for f in range(1, 33):
            scene.frame_set(f)
            deps = bpy.context.evaluated_depsgraph_get()
            ev = arm.evaluated_get(deps)
            traj_l.append((ev.matrix_world @ ev.pose.bones["Shin_L"].tail).copy())
            traj_r.append((ev.matrix_world @ ev.pose.bones["Shin_R"].tail).copy())

        scene.frame_set(hero_frame)
        deps = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(deps)

        # Build thin smooth closed curve tubes for both foot trajectories
        for name, pts, mat in [
            ("_Tmp_StrideArc_L", traj_l, mat_cyan),
            ("_Tmp_StrideArc_R", traj_r, mat_volt),
        ]:
            cd = bpy.data.curves.new(name + "_Data", type="CURVE")
            cd.dimensions = "3D"
            cd.bevel_depth = 0.0028
            cd.bevel_resolution = 3
            sp = cd.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for idx, p in enumerate(pts):
                sp.points[idx].co = (p.x, p.y, p.z, 1.0)
            sp.use_cyclic_u = True
            co = bpy.data.objects.new(name, cd)
            co.data.materials.append(mat)
            studio_col.objects.link(co)
            tmp_objs.append(co)

        # Clean 32-frame cyclic ankle stride trajectories only (no floating pole/IK dots against studio backdrop!)

    scene.camera = bpy.data.objects["Cam_04_Structure"]
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)

    # Cleanup all temporary overlay datablocks
    for o in tmp_objs:
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
    bpy.data.materials.remove(mat_cyan)
    bpy.data.materials.remove(mat_volt)


def main():
    args = parse_args()
    scene = bpy.context.scene
    project_dir = os.path.dirname(os.path.abspath(bpy.data.filepath))
    out_dir = args.out_dir if os.path.isabs(args.out_dir) else os.path.join(project_dir, args.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    configure_cycles(scene, args.width, args.height, args.samples)
    scene.frame_set(args.frame)

    selected = {s.strip() for s in args.views.split(",") if s.strip()}

    # 1. Hero Main Shot (Cam_01_Hero)
    if "1" in selected:
        p1 = os.path.join(out_dir, "01_hero_main.png")
        scene.camera = bpy.data.objects["Cam_01_Hero"]
        scene.render.filepath = p1
        bpy.ops.render.render(write_still=True)
        print(f"[render_views] Rendered {p1}")

    # 2. Detail Close-Up Shot (Cam_02_Closeup)
    if "2" in selected:
        p2 = os.path.join(out_dir, "02_detail_closeup.png")
        scene.camera = bpy.data.objects["Cam_02_Closeup"]
        scene.render.filepath = p2
        bpy.ops.render.render(write_still=True)
        print(f"[render_views] Rendered {p2}")

    # 3. Wireframe Topology Shot (Cam_03_Topology)
    if "3" in selected:
        p3 = os.path.join(out_dir, "03_wireframe_topology.png")
        render_wireframe_topology(scene, p3)
        print(f"[render_views] Rendered {p3}")

    # 4. Biomechanical Side Structure Profile Shot (Cam_04_Structure)
    if "4" in selected:
        p4 = os.path.join(out_dir, "04_structure_profile.png")
        render_structure_profile(scene, p4, args.frame)
        print(f"[render_views] Rendered {p4}")

    print("[render_views] Requested production Cycles views completed cleanly!")


if __name__ == "__main__":
    main()
