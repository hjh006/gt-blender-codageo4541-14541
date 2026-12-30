#!/usr/bin/env python3
"""
Ground-Truth Inspection & Provenance Audit Script for CodaGeo4541.blend
Order #23554 / Task #14541

Usage:
  blender --background CodaGeo4541.blend --python scripts/inspect_gt.py -- \
      --out reports/gt_audit.json --check-provenance
"""

import argparse
import hashlib
import json
import os
import re
import sys
import bpy


EXPECTED_COLLECTIONS = [
    "01_Primary_Body",
    "02_Sub_Components",
    "03_Rig_And_Nodes",
    "04_Procedural_Shaders",
    "05_Studio_Rig",
]

EXPECTED_CAMERAS = [
    "Cam_01_Hero",
    "Cam_02_Closeup",
    "Cam_03_Topology",
    "Cam_04_Structure",
]

REQUIRED_BONES = [
    "Root", "Pelvis", "Spine", "Chest", "Neck", "Head",
    "Shoulder_L", "UpperArm_L", "Forearm_L", "Hand_L",
    "Shoulder_R", "UpperArm_R", "Forearm_R", "Hand_R",
    "Thigh_L", "Shin_L", "Foot_L", "Toe_L",
    "Thigh_R", "Shin_R", "Foot_R", "Toe_R",
    "IK_Foot_L", "IK_Foot_R", "IK_Hand_L", "IK_Hand_R",
    "Pole_Knee_L", "Pole_Knee_R",
]

PAID_ADDON_KEYWORDS = [
    "hardops", "boxcutter", "machin3", "kitops", "decalmachine",
    "meshmachine", "botaniq", "polygoniq", "scatter5", "geoscatter",
    "octanerender", "redshift", "vray", "auto_rig_pro", "rigify_pro",
    "humangen", "faceit", "character_creator",
]

PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b"),
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Inspect CodaGeo4541.blend GT quality and provenance.")
    ap.add_argument("--out", default="reports/gt_audit.json", help="Output audit JSON path")
    ap.add_argument("--check-provenance", action="store_true", help="Run strict provenance & PII checks")
    return ap.parse_args(argv)


def main():
    args = parse_args()
    scene = bpy.context.scene
    blend_path = bpy.data.filepath
    if not blend_path or not os.path.exists(blend_path):
        print("[inspect_gt] ERROR: No valid .blend file loaded.", file=sys.stderr)
        sys.exit(2)

    project_dir = os.path.dirname(os.path.abspath(blend_path))
    failures = []

    # 1. Exactly 5 semantic top-level collections
    top_cols = [c.name for c in scene.collection.children]
    if top_cols != EXPECTED_COLLECTIONS:
        failures.append(f"Expected top-level collections {EXPECTED_COLLECTIONS}, got {top_cols}")
    stray_root_objs = [o.name for o in scene.collection.objects]
    if stray_root_objs:
        failures.append(f"Stray objects directly in Scene Collection: {stray_root_objs}")

    # 2. Missing files / external dependency check
    missing_files = []
    external_paths = []
    for img in bpy.data.images:
        if img.source == "FILE" and img.packed_file is None:
            fp = bpy.path.abspath(img.filepath)
            external_paths.append(img.filepath)
            if not os.path.exists(fp):
                missing_files.append(img.filepath)
    for lib in bpy.data.libraries:
        external_paths.append(lib.filepath)
        if not os.path.exists(bpy.path.abspath(lib.filepath)):
            missing_files.append(lib.filepath)
    for snd in bpy.data.sounds:
        if snd.packed_file is None:
            external_paths.append(snd.filepath)
            if not os.path.exists(bpy.path.abspath(snd.filepath)):
                missing_files.append(snd.filepath)
    if len(missing_files) != 0:
        failures.append(f"Found {len(missing_files)} missing files: {missing_files}")

    # 3. Object & Live Unapplied Modifier counts
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    visible_mesh_objs = [o for o in mesh_objs if not o.hide_render]
    mod_breakdown = {}
    total_modifiers = 0
    gn_modifiers = []
    for o in bpy.data.objects:
        if len(o.modifiers) > 0:
            mod_breakdown[o.name] = [{"name": m.name, "type": m.type} for m in o.modifiers]
            total_modifiers += len(o.modifiers)
            for m in o.modifiers:
                if m.type == "NODES" and m.node_group is not None:
                    gn_modifiers.append({"object": o.name, "modifier": m.name, "node_group": m.node_group.name})

    if len(mesh_objs) < 18:
        failures.append(f"Expected >= 18 distinct mesh objects, got {len(mesh_objs)}")
    if total_modifiers < 24:
        failures.append(f"Expected >= 24 unapplied live modifiers, got {total_modifiers}")

    # 4. Core primary body object inspection
    core_obj = bpy.data.objects.get("Body_Sprinter_Base")
    core_mods = []
    core_eval_verts = 0
    core_eval_polys = 0
    if core_obj is None:
        failures.append("Core object Body_Sprinter_Base missing!")
    else:
        core_mods = [m.type for m in core_obj.modifiers]
        if len(core_obj.modifiers) < 3:
            failures.append(f"Core object Body_Sprinter_Base must have >= 3 live modifiers, got {core_mods}")
        for req_m in ("MIRROR", "ARMATURE", "SUBSURF"):
            if req_m not in core_mods:
                failures.append(f"Core object Body_Sprinter_Base missing live {req_m} modifier")
        deps = bpy.context.evaluated_depsgraph_get()
        ev = core_obj.evaluated_get(deps)
        em = ev.to_mesh()
        core_eval_verts = len(em.vertices)
        core_eval_polys = len(em.polygons)
        ev.to_mesh_clear()

    # 5. Armature & 32-Frame Sprint Action inspection
    arm_obj = bpy.data.objects.get("Armature_Sprinter_Rig")
    arm_info = {}
    if arm_obj is None or arm_obj.type != "ARMATURE":
        failures.append("Armature_Sprinter_Rig missing!")
    else:
        bone_names = [b.name for b in arm_obj.data.bones]
        missing_bones = [bn for bn in REQUIRED_BONES if bn not in bone_names]
        if len(bone_names) < 18:
            failures.append(f"Expected >= 18 armature bones, got {len(bone_names)}")
        if missing_bones:
            failures.append(f"Missing required bones: {missing_bones}")
        ik_constraints = []
        limit_rot_constraints = []
        for pb in arm_obj.pose.bones:
            for c in pb.constraints:
                if c.type == "IK":
                    ik_constraints.append(f"{pb.name}->{c.subtarget}")
                elif c.type == "LIMIT_ROTATION":
                    limit_rot_constraints.append(pb.name)
        if len(ik_constraints) < 4:
            failures.append(f"Expected >= 4 IK constraints, got {ik_constraints}")
        if len(limit_rot_constraints) < 4:
            failures.append(f"Expected >= 4 Limit Rotation constraints, got {limit_rot_constraints}")

        action = arm_obj.animation_data.action if arm_obj.animation_data else None
        action_info = {}
        if action is None or action.name != "Action_Sprint_Cycle":
            failures.append(f"Expected Action_Sprint_Cycle on Armature_Sprinter_Rig, got {action.name if action else None}")
        else:
            fmin, fmax = action.frame_range
            total_kps = sum(len(fc.keyframe_points) for fc in action.fcurves)
            action_info = {
                "name": action.name,
                "fcurve_count": len(action.fcurves),
                "total_keyframes": total_kps,
                "frame_range": [float(fmin), float(fmax)],
            }
            if len(action.fcurves) < 15 or total_kps < 100 or fmax < 32.0:
                failures.append(f"Action_Sprint_Cycle insufficient keyframes/range: {action_info}")

        arm_info = {
            "name": arm_obj.name,
            "bone_count": len(bone_names),
            "ik_constraints": ik_constraints,
            "limit_rotation_bones": limit_rot_constraints,
            "action": action_info,
        }

    # 6. GeometryNodes presence & evaluated output check
    gn_eval_verts = 0
    if len(gn_modifiers) == 0:
        failures.append("No live GeometryNodes modifier found in scene!")
    else:
        deps = bpy.context.evaluated_depsgraph_get()
        gn_obj = bpy.data.objects.get(gn_modifiers[0]["object"])
        if gn_obj:
            ev = gn_obj.evaluated_get(deps)
            em = ev.to_mesh()
            gn_eval_verts = len(em.vertices)
            ev.to_mesh_clear()
            if gn_eval_verts == 0:
                failures.append("GeometryNodes modifier evaluated to 0 vertices!")

    # 7. Cameras, Lights, Render Engine & Cycles Settings check
    cams_present = [c for c in EXPECTED_CAMERAS if bpy.data.objects.get(c) and bpy.data.objects[c].type == "CAMERA"]
    if cams_present != EXPECTED_CAMERAS:
        failures.append(f"Missing preset cameras: expected {EXPECTED_CAMERAS}, found {cams_present}")
    lights = [o.name for o in bpy.data.objects if o.type == "LIGHT"]
    if len(lights) < 3:
        failures.append(f"Expected >= 3 studio lights, got {lights}")

    render_cfg = {
        "engine": scene.render.engine,
        "cycles_device": scene.cycles.device,
        "use_denoising": bool(scene.cycles.use_denoising),
        "samples": int(scene.cycles.samples),
        "use_adaptive_sampling": bool(scene.cycles.use_adaptive_sampling),
        "adaptive_threshold": float(scene.cycles.adaptive_threshold),
        "max_bounces": int(scene.cycles.max_bounces),
        "resolution": [int(scene.render.resolution_x), int(scene.render.resolution_y)],
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "default_frame": int(scene.frame_current),
        "frame_range": [int(scene.frame_start), int(scene.frame_end)],
    }
    if scene.render.engine != "CYCLES":
        failures.append(f"Expected CYCLES engine, got {scene.render.engine}")
    if scene.cycles.use_denoising:
        failures.append("scene.cycles.use_denoising MUST be False (Blender 4.0.2 built without OIDN)!")

    # 8. Check zero .blend1 backups in delivery directory
    blend1_files = [
        fn for fn in os.listdir(project_dir)
        if fn.endswith(".blend1") or fn.endswith(".blend2")
    ]
    if blend1_files:
        failures.append(f"Found forbidden backup files in project directory: {blend1_files}")

    # 9. Provenance, Procedural Shaders, Paid Addons & PII checks
    provenance = {}
    if args.check_provenance:
        enabled_addons = [a.module for a in bpy.context.preferences.addons]
        paid_hits = [
            a for a in enabled_addons
            if any(kw in a.lower() for kw in PAID_ADDON_KEYWORDS)
        ]
        if paid_hits:
            failures.append(f"Detected potentially paid/third-party addons: {paid_hits}")

        # Verify 100% procedural materials (zero ShaderNodeTexImage nodes!)
        image_tex_nodes = []
        for mat in bpy.data.materials:
            if mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE":
                        image_tex_nodes.append(f"{mat.name}:{node.name}")
        if image_tex_nodes:
            failures.append(f"Expected 100% procedural shaders, found TEX_IMAGE nodes: {image_tex_nodes}")

        # PII scan across all datablock names & text blocks
        pii_hits = []
        scan_strings = (
            [o.name for o in bpy.data.objects]
            + [m.name for m in bpy.data.materials]
            + [c.name for c in bpy.data.collections]
            + [t.as_string() for t in bpy.data.texts]
        )
        for s in scan_strings:
            for pat in PII_PATTERNS:
                if pat.search(s):
                    pii_hits.append(s[:80])
        if pii_hits:
            failures.append(f"Detected potential PII strings: {pii_hits}")

        provenance = {
            "checked": True,
            "paid_addons_detected": paid_hits,
            "external_image_texture_nodes": image_tex_nodes,
            "external_file_links": external_paths,
            "pii_hits": pii_hits,
            "procedural_material_count": len([m for m in bpy.data.materials if m.use_nodes]),
            "blend_sha256": sha256_file(blend_path),
            "blend_size_bytes": os.path.getsize(blend_path),
        }

    status = "PASS" if len(failures) == 0 else "FAIL"
    report = {
        "project": "CodaGeo4541",
        "order_id": 23554,
        "task_id": 14541,
        "status": status,
        "blender_version": ".".join(str(v) for v in bpy.app.version),
        "blend_file": os.path.basename(blend_path),
        "collections": {
            "count": len(top_cols),
            "names": top_cols,
            "by_collection_counts": {
                c.name: len(c.objects) for c in scene.collection.children
            },
        },
        "missing_files": len(missing_files),
        "mesh_object_count": len(mesh_objs),
        "visible_mesh_object_count": len(visible_mesh_objs),
        "total_live_modifiers": total_modifiers,
        "core_body": {
            "name": "Body_Sprinter_Base",
            "modifiers": core_mods,
            "evaluated_vertices": core_eval_verts,
            "evaluated_polygons": core_eval_polys,
        },
        "armature": arm_info,
        "geometry_nodes": {
            "modifiers": gn_modifiers,
            "evaluated_vertices": gn_eval_verts,
        },
        "cameras": cams_present,
        "lights": lights,
        "render_config": render_cfg,
        "blend1_backups": blend1_files,
        "provenance": provenance,
        "failures": failures,
    }

    out_path = args.out
    if not os.path.isabs(out_path):
        out_path = os.path.join(project_dir, out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"[inspect_gt] Status: {status}")
    print(f"[inspect_gt] Collections: {len(top_cols)} | Meshes: {len(mesh_objs)} (visible: {len(visible_mesh_objs)}) | Live Modifiers: {total_modifiers}")
    print(f"[inspect_gt] Core Body: {core_mods} ({core_eval_verts} eval verts, {core_eval_polys} eval polys)")
    print(f"[inspect_gt] Armature: {arm_info.get('bone_count', 0)} bones, {len(arm_info.get('ik_constraints', []))} IK, Action fcurves={arm_info.get('action', {}).get('fcurve_count', 0)}")
    print(f"[inspect_gt] GeometryNodes eval verts: {gn_eval_verts} | Missing files: {len(missing_files)}")
    if provenance:
        print(f"[inspect_gt] Provenance SHA256: {provenance['blend_sha256']}")
    print(f"[inspect_gt] Wrote audit report -> {out_path}")

    if failures:
        print("[inspect_gt] FAILURES:", file=sys.stderr)
        for fl in failures:
            print(f"  - {fl}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
