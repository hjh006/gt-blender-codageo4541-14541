#!/usr/bin/env python3
"""
Deterministic Blender 4.0.2 Ground-Truth Asset Builder
Project: CodaGeo4541 — Japanese Anime 100m Track Sprinter (1/7 PVC Figure Quality)
Order #23554 / Task #14541

Builds CodaGeo4541.blend from scratch with:
  - Exactly 5 semantic Collections:
      01_Primary_Body
      02_Sub_Components
      03_Rig_And_Nodes
      04_Procedural_Shaders
      05_Studio_Rig
  - Continuous all-quad mirrored lean anime athlete body (~1.80m, ~7.4-head athletic build)
    with sleek anime V-jawline, delicate triangular nose, sculpted clavicles, lean V-taper
    muscle planes, curled athletic sprint fists, and live Mirror + Armature (DQ) + Subsurf
    + Cycles Backface-Culled Anime Ink Outline Solidify modifiers
  - Razor-sharp layered 3D anime eyes (contoured sclera with upper-lid cast shadow,
    multi-tone procedural sapphire-blue / electric-cyan iris with deep limbal ring,
    unmirrored directional twin pure-white catchlights, sculpted 3D sweeping upper/lower
    eyelash arches, double-eyelid crease, sharp angled dark-navy eyebrows, and crisp
    determined anime mouth expression line)
  - Iconic 56-lock individually sculpted tapered diamond-section windswept midnight-navy
    anime hair (asymmetric forehead bangs, sideburn locks, windswept crown + signature
    ahoge tufts, layered side/back/nape spikes) with horizontal anime angel-ring sheen
  - Crisp anime sportswear matching reference sheet: royal-blue/volt-lime singlet with
    clean U-scoop binding & pinned white race bib #4541, matte charcoal compression
    half-tights with volt side stripe, royal-blue right wristband, dark left GPS watch,
    electric volt-lime/royal-blue carbon-plate track spikes with 7 metallic spikes,
    World Athletics aluminum starting blocks, and terracotta Mondo/Tartan track lane
  - Full hierarchical 30-bone FK/IK Armature (Armature_Sprinter_Rig) with 4 IK + 10 Limit
    Rotation constraints and seamless 32-frame explosive sprint cycle (Action_Sprint_Cycle)
  - Live unapplied GeometryNodes procedural track markings/cleats/granules
  - 100% procedural Cycles shaders (zero external images, zero paid addons)
  - Bright anime figure studio cyclorama, soft key/sky-fill/rim/halo lighting, 4 cameras
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0 if x < edge0 else 1.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss(x, mu, sigma):
    d = (x - mu) / sigma
    return math.exp(-0.5 * d * d)


def set_smooth_shading(mesh):
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n)
    mesh.update()


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def ensure_all_deform_vgroups(obj, bone_names):
    for name in bone_names:
        if name not in obj.vertex_groups:
            obj.vertex_groups.new(name=name)


def assign_weights_dict(obj, vert_idx, weights_dict):
    total = sum(v for v in weights_dict.values() if v > 1e-6)
    if total <= 1e-6:
        obj.vertex_groups["Pelvis"].add([vert_idx], 1.0, "REPLACE")
        return
    for bname, w in weights_dict.items():
        if w > 1e-6:
            obj.vertex_groups[bname].add([vert_idx], w / total, "REPLACE")


def add_anime_ink_outline(obj, mat_ink, thickness=0.0015, vgroup=None):
    """Add live Cycles backface-culled inverted-hull Solidify outline modifier cleanly."""
    if mat_ink not in list(obj.data.materials):
        obj.data.materials.append(mat_ink)
    ink_slot = len(obj.data.materials) - 1
    sol = obj.modifiers.new("Outline_Ink", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.use_rim = False
    sol.use_even_offset = False
    sol.material_offset = ink_slot
    if vgroup is not None:
        sol.vertex_group = vgroup
        sol.thickness_clamp = 0.0
    return sol


# ---------------------------------------------------------------------------
# Heroic Anime Track Sprinter Reference Parameters (~1.80m, ~7.4 Heads Tall)
# ---------------------------------------------------------------------------

Z_SHOESOLE = 0.000
Z_FOOT_SOLE = 0.022
Z_BALL = 0.032
Z_ANKLE = 0.084
Z_KNEE = 0.495
Z_CROTCH = 0.885
Z_HIP = 0.965
Z_WAIST = 1.090
Z_CHEST = 1.335
Z_SHOULDER = 1.442
Z_NECK_BASE = 1.478
Z_NECK_TOP = 1.538
Z_CHIN = 1.552
Z_EYES = 1.656
Z_CROWN = 1.796  # Heroic ~7.0-7.2-head anime sprinter proportions (0.244m head + 53% long athletic legs!)

HIP_X = 0.090
KNEE_X = 0.088
ANKLE_X = 0.088

# A-Pose Left Arm Joints (+X — fuller athletic arms & proportional sprint fists!)
P_CLAV_L = Vector((0.032, -0.012, 1.460))
P_SHLD_L = Vector((0.180,  0.006, 1.442))
P_ELBW_L = Vector((0.394,  0.034, 1.224))
P_WRST_L = Vector((0.568, -0.022, 1.036))
P_HAND_L = Vector((0.680, -0.066, 0.896))

# Left Leg Joints (+X — 53% heroic anime sprinter leg ratio!)
P_HIP_L = Vector((HIP_X, 0.000, Z_HIP))
P_KNEE_L = Vector((KNEE_X, -0.014, Z_KNEE))
P_ANKLE_L = Vector((ANKLE_X, 0.010, Z_ANKLE))
P_BALL_L = Vector((ANKLE_X, -0.112, Z_BALL))
P_TOE_L = Vector((ANKLE_X, -0.194, 0.036))

DEFORM_BONES = [
    "Pelvis", "Spine", "Chest", "Neck", "Head",
    "Shoulder_L", "UpperArm_L", "Forearm_L", "Hand_L",
    "Shoulder_R", "UpperArm_R", "Forearm_R", "Hand_R",
    "Thigh_L", "Shin_L", "Foot_L", "Toe_L",
    "Thigh_R", "Shin_R", "Foot_R", "Toe_R",
]


# ---------------------------------------------------------------------------
# Torso / Neck / Anime Head Analytical Surface Evaluator
# ---------------------------------------------------------------------------

def torso_column_point(z, theta):
    """
    Evaluate a sculpted 1/7 Japanese anime athlete point (x >= 0, y, z) on the
    Pelvis -> Lean V-Taper Torso -> Muscular Athletic Neck -> Proportional 0.244m Anime Head.
    """
    ct = math.cos(theta)
    st = math.sin(theta)
    front = max(0.0, -st)
    back = max(0.0, st)

    knots = [
        # (z,     rx,     ry_f,   ry_b,   yc)
        (0.885, 0.149, 0.090, 0.120,  0.006),
        (0.922, 0.154, 0.096, 0.130,  0.006),
        (0.965, 0.151, 0.096, 0.122,  0.003),
        (1.020, 0.140, 0.092, 0.104, -0.002),
        (1.090, 0.132, 0.091, 0.094, -0.007),
        (1.158, 0.144, 0.099, 0.103, -0.005),
        (1.230, 0.159, 0.110, 0.114, -0.001),
        (1.298, 0.175, 0.123, 0.120,  0.002),
        (1.352, 0.185, 0.127, 0.119,  0.004),
        (1.404, 0.190, 0.117, 0.113,  0.004),
        (1.452, 0.177, 0.096, 0.102,  0.003),
        (1.478, 0.116, 0.072, 0.082,  0.001),  # Athletic sloped trapezius into strong neck!
        (1.500, 0.059, 0.054, 0.063, -0.001),  # Strong athletic lower neck
        (1.520, 0.054, 0.051, 0.061, -0.003),  # Sculpted mid-neck with SCM V-tendons
        (1.538, 0.052, 0.050, 0.063, -0.005),  # Upper neck tucked cleanly behind crisp V-chin!
        # --- Heroic 0.244m Japanese Anime Head (7.0-7.2 heads tall, fuller cranium + sleek V-jawline!) ---
        (1.544, 0.048, 0.054, 0.068, -0.006),  # Tight recessed submental throat plane carving sharp chin shadow!
        (1.552, 0.034, 0.094, 0.078, -0.008),  # Sharp delicate pointed anime V-chin tip (40mm overhang over throat!)
        (1.568, 0.054, 0.098, 0.088, -0.008),  # Sleek straight tapering anime V-jawline!
        (1.588, 0.069, 0.102, 0.098, -0.007),  # Anime mouth height & crisp athletic gonial jaw corner
        (1.606, 0.078, 0.103, 0.106, -0.005),  # Natural tapering anime lower cheek
        (1.622, 0.084, 0.104, 0.112, -0.004),  # Crisp sculpted triangular anime nose tip height!
        (1.638, 0.088, 0.104, 0.116, -0.003),  # Cheekbone / lower eye edge
        (1.656, 0.091, 0.104, 0.120, -0.002),  # True anime mid-face large sapphire eye midline!
        (1.674, 0.092, 0.105, 0.123, -0.002),  # Upper eyelid arch / temple
        (1.692, 0.093, 0.107, 0.125, -0.001),  # Fierce angled anime eyebrows
        (1.714, 0.093, 0.107, 0.126,  0.000),  # Smooth anime forehead / parietal
        (1.738, 0.090, 0.103, 0.123,  0.001),  # Upper forehead
        (1.760, 0.081, 0.094, 0.112,  0.002),  # Rounded upper cranium
        (1.778, 0.065, 0.076, 0.091,  0.002),  # Upper cranial dome
        (1.790, 0.041, 0.049, 0.059,  0.002),  # Near crown
        (1.796, 0.011, 0.013, 0.015,  0.002),  # Crown apex (head height = 0.244m -> 7.1 heads!)
    ]

    if z <= knots[0][0]:
        _, rx, ry_f, ry_b, yc = knots[0]
    elif z >= knots[-1][0]:
        _, rx, ry_f, ry_b, yc = knots[-1]
    else:
        for i in range(len(knots) - 1):
            z0, rx0, yf0, yb0, yc0 = knots[i]
            z1, rx1, yf1, yb1, yc1 = knots[i + 1]
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                ts = t * t * (3.0 - 2.0 * t)
                u = 0.55 * t + 0.45 * ts
                rx = rx0 + (rx1 - rx0) * u
                ry_f = yf0 + (yf1 - yf0) * u
                ry_b = yb0 + (yb1 - yb0) * u
                yc = yc0 + (yc1 - yc0) * u
                break

    torso_mask = smoothstep(0.88, 0.95, z) * (1.0 - smoothstep(1.44, 1.50, z))
    sq_p = 2.0 + 0.36 * torso_mask
    ct_mag = abs(ct)
    st_mag = abs(st)
    norm_factor = (ct_mag ** sq_p + st_mag ** sq_p) ** (-1.0 / sq_p) if (ct_mag + st_mag) > 1e-6 else 1.0
    nf = 1.0 + 0.38 * (norm_factor - 1.0)

    ry = ry_f if st < 0.0 else ry_b
    x = rx * ct * nf
    y = yc + ry * st * nf

    # --- Sculpted 1/7 Anime Athlete Muscle Relief (Clavicles, Pec Cleavage, SCM V-Tendons, Traps!) ---

    # Defined Pectoralis Major & crisp central sternum groove visible inside singlet neckline!
    pec_z = gauss(z, 1.352, 0.052) * smoothstep(1.260, 1.302, z) * (1.0 - smoothstep(1.420, 1.456, z))
    pec_ang = gauss(theta, -0.94, 0.44)
    y -= 0.025 * pec_z * pec_ang
    sternum = gauss(theta, -math.pi / 2.0, 0.15) * gauss(z, 1.358, 0.068)
    y += 0.013 * sternum

    abs_zone = smoothstep(1.01, 1.06, z) * (1.0 - smoothstep(1.25, 1.29, z))
    ab_pair = gauss(theta, -1.24, 0.24)
    ab_bumps = (
        0.55 * gauss(z, 1.215, 0.022)
        + 0.65 * gauss(z, 1.155, 0.022)
        + 0.55 * gauss(z, 1.098, 0.024)
    )
    y -= 0.008 * abs_zone * ab_pair * ab_bumps
    linea_alba = gauss(theta, -math.pi / 2.0, 0.11) * abs_zone
    y += 0.005 * linea_alba

    # Prominent Horizontal Anime Collarbones (Clavicles) + Subclavicular Hollow + Deep Suprasternal Pit!
    clav = gauss(z, 1.458, 0.0082) * gauss(theta, -0.88, 0.42)
    y -= 0.023 * clav
    sub_clav = gauss(z, 1.440, 0.011) * gauss(theta, -0.92, 0.36)
    y += 0.012 * sub_clav
    sternal_pit = gauss(z, 1.469, 0.012) * gauss(theta, -math.pi / 2.0, 0.20)
    y += 0.019 * sternal_pit

    # Sloped athletic trapezius bridging neck into shoulder straps!
    trap_z = gauss(z, 1.484, 0.024)
    trap_ang = gauss(theta, 0.22, 0.56)
    x += 0.010 * trap_z * trap_ang * ct
    y += 0.009 * trap_z * trap_ang * (0.4 + 0.6 * back)

    spine_furrow = gauss(theta, math.pi / 2.0, 0.15) * smoothstep(0.93, 1.01, z) * (1.0 - smoothstep(1.44, 1.49, z))
    y -= 0.013 * spine_furrow
    scapula = gauss(z, 1.358, 0.058) * gauss(theta, 0.95, 0.36)
    y += 0.014 * scapula

    glute_cleft = gauss(theta, math.pi / 2.0, 0.16) * gauss(z, 0.930, 0.046)
    y -= 0.017 * glute_cleft
    glute_cheek = gauss(theta, 1.02, 0.38) * gauss(z, 0.930, 0.044)
    y += 0.014 * glute_cheek

    # Bold Sculpted Sternocleidomastoid (SCM) V-Tendons & Throat Hollow on Athletic Neck!
    scm_t = smoothstep(1.466, 1.538, z)
    scm_angle = -1.36 + 1.14 * scm_t
    scm = gauss(theta, scm_angle, 0.15) * smoothstep(1.464, 1.480, z) * (1.0 - smoothstep(1.526, 1.542, z))
    x += 0.0068 * scm * (0.35 + 0.65 * ct)
    y -= 0.0088 * scm * front
    neck_v = gauss(theta, -math.pi / 2.0, 0.15) * gauss(z, 1.490, 0.021)
    y += 0.0075 * neck_v

    # 8. TRUE SCULPTED 0.244m JAPANESE ANIME FACE & RAZOR-CLEAN V-JAWLINE (Z = 1.540 .. 1.765)
    if 1.540 <= z <= 1.765:
        # 8a. Sleek straight athletic anime V-jawline tapering crisply into refined pointed chin!
        jaw_t = (1.0 - smoothstep(1.552, 1.634, z)) * smoothstep(1.542, 1.552, z)
        front_jaw_w = smoothstep(-0.18, 0.78, front)
        x *= (1.0 - 0.40 * jaw_t * front_jaw_w)
        # Crisp athletic shonen gonial jaw corner at Z=1.598
        gonial_anime = gauss(z, 1.598, 0.013) * gauss(theta, -0.16, 0.20)
        x += 0.0044 * gonial_anime

        # 8b. Delicate Pointed Anime Chin Tip (Z=1.555)
        chin_pt = gauss(z, 1.555, 0.0085) * gauss(theta, -math.pi / 2.0, 0.20)
        y -= 0.0068 * chin_pt

        # 8c. Clean Smooth Anime Mouth Plane (Z=1.594)
        mouth_crease = gauss(z, 1.594, 0.0028) * gauss(theta, -math.pi / 2.0, 0.24)
        lower_lip_hint = gauss(z, 1.584, 0.0044) * gauss(theta, -math.pi / 2.0, 0.19)
        upper_lip_hint = gauss(z, 1.602, 0.0044) * gauss(theta, -math.pi / 2.0, 0.19)
        mento_hint = gauss(z, 1.574, 0.0046) * gauss(theta, -math.pi / 2.0, 0.21)
        y -= 0.0034 * upper_lip_hint
        y -= 0.0030 * lower_lip_hint
        y += 0.0028 * mouth_crease
        y += 0.0028 * mento_hint

        # 8d. Crisp, Small, Razor-Clean Triangular Anime Nose (sharp sculpted bridge + tip at Z=1.622!)
        nose_narrow = gauss(theta, -math.pi / 2.0, 0.086)
        nose_tri = (
            0.0285 * gauss(z, 1.622, 0.0056)   # crisp pointed anime nose tip!
            + 0.0175 * gauss(z, 1.637, 0.0086) # clean straight sloping bridge
            + 0.0072 * gauss(z, 1.654, 0.0096) # subtle nasion between large sapphire eyes
        )
        nose_cut = smoothstep(1.610, 1.618, z)
        y -= nose_tri * nose_narrow * nose_cut
        subnas = gauss(z, 1.611, 0.0042) * gauss(theta, -math.pi / 2.0, 0.14)
        y += 0.0042 * subnas

        # 8e. Smooth Gentle Anime Eye Plane (Z=1.656)
        eye_plane = gauss(z, 1.656, 0.019) * gauss(theta, -1.16, 0.28)
        y += 0.0058 * eye_plane

        # 8f. Subtle Smooth Anime Brow Arch & Natural Youthful Cheekbone Curve
        brow_arch = gauss(z, 1.692, 0.014) * gauss(theta, -1.20, 0.42)
        y -= 0.0058 * brow_arch
        cheek_soft = gauss(z, 1.626, 0.020) * gauss(theta, -0.74, 0.28)
        x += 0.0042 * cheek_soft
        y -= 0.0032 * cheek_soft

    if abs(theta + math.pi / 2.0) < 1e-6 or abs(theta - math.pi / 2.0) < 1e-6:
        x = 0.0
    else:
        x = max(0.0, x)

    return Vector((x, y, z))


def head_front_point(x_abs, z, surf_offset=0.0):
    """
    Binary-search the exact front-face point on torso_column_point(z, theta) matching x_abs >= 0,
    and return (point_offset_along_normal, outward_normal).
    """
    x_clamped = max(0.0, x_abs)
    lo, hi = -math.pi / 2.0, 0.05
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        if torso_column_point(z, mid).x < x_clamped:
            lo = mid
        else:
            hi = mid
    th = 0.5 * (lo + hi)
    p = torso_column_point(z, th)
    p_r = torso_column_point(z, min(0.10, th + 0.025))
    p_l = torso_column_point(z, max(-math.pi / 2.0, th - 0.025))
    p_u = torso_column_point(min(Z_CROWN - 0.004, z + 0.004), th)
    p_d = torso_column_point(max(Z_CHIN - 0.010, z - 0.004), th)
    t_x = (p_r - p_l)
    t_z = (p_u - p_d)
    nrm = t_x.cross(t_z)
    if nrm.length < 1e-7:
        nrm = Vector((math.cos(th), math.sin(th), 0.0))
    if nrm.y > 0.0:
        nrm = -nrm
    nrm.normalize()
    return p + nrm * surf_offset, nrm


# ---------------------------------------------------------------------------
# Analytical Skinning Weights Function (Shared by Body AND Conformed Clothing!)
# ---------------------------------------------------------------------------

def _pelvis_thigh_blend(x, z):
    """Single C1-smooth hip/groin weight blend shared by BOTH torso & leg rings (ZERO discontinuity or quad flip!)."""
    if x < 0.002:
        return {"Pelvis": 1.0}
    t_z = 1.0 - smoothstep(0.790, 0.965, z)
    mid_keep = (1.0 - smoothstep(0.005, 0.072, x)) * smoothstep(0.800, 0.910, z)
    t_thigh = clamp(t_z * (1.0 - 0.88 * mid_keep), 0.0, 1.0)
    return {"Pelvis": 1.0 - t_thigh, "Thigh_L": t_thigh}


def compute_torso_weights(pos):
    """Smooth spinal + pelvis/hip + shoulder-root skinning weights (identical for body & gear!)."""
    x, y, z = pos.x, pos.y, pos.z
    w = {}
    if z < 0.965:
        w.update(_pelvis_thigh_blend(x, z))
    elif z < 1.015:
        t = smoothstep(0.965, 1.055, z)
        w["Pelvis"] = 1.0 - t
        w["Spine"] = t
    elif z < 1.19:
        t0 = 1.0 - smoothstep(0.965, 1.06, z)
        t2 = smoothstep(1.14, 1.25, z)
        w["Pelvis"] = t0
        w["Spine"] = max(0.0, 1.0 - t0 - t2)
        w["Chest"] = t2
    elif z < 1.46:
        t1 = 1.0 - smoothstep(1.14, 1.25, z)
        t3 = smoothstep(1.452, 1.495, z)
        w["Spine"] = t1
        w["Chest"] = max(0.0, 1.0 - t1 - t3)
        w["Neck"] = t3
    elif z < 1.548:
        t2 = 1.0 - smoothstep(1.452, 1.495, z)
        t4 = smoothstep(1.518, 1.546, z)
        w["Chest"] = t2
        w["Neck"] = max(0.0, 1.0 - t2 - t4)
        w["Head"] = t4
    else:
        w["Head"] = 1.0

    # Gentle clavicle / shoulder blend on upper outer chest
    if 1.30 < z < 1.480 and x > 0.095:
        sh_influence = (
            smoothstep(0.105, 0.175, x)
            * smoothstep(1.30, 1.355, z)
            * (1.0 - smoothstep(1.450, 1.485, z))
            * 0.55
        )
        if sh_influence > 1e-4:
            for k in list(w.keys()):
                w[k] *= (1.0 - sh_influence)
            w["Shoulder_L"] = w.get("Shoulder_L", 0.0) + sh_influence

    return w


def compute_leg_weights(pos):
    """Smooth Pelvis -> Thigh_L -> Shin_L -> Foot_L -> Toe_L skinning weights."""
    x, y, z = pos.x, pos.y, pos.z
    w = {}
    if z > 0.790:
        w.update(_pelvis_thigh_blend(x, z))
    elif z > 0.41:
        t_shin = 1.0 - smoothstep(Z_KNEE - 0.044, Z_KNEE + 0.044, z)
        w["Thigh_L"] = 1.0 - t_shin
        w["Shin_L"] = t_shin
    elif z > 0.115:
        w["Shin_L"] = 1.0
    elif z > 0.068 and y > -0.050:
        t_foot = 1.0 - smoothstep(Z_ANKLE - 0.022, Z_ANKLE + 0.028, z)
        w["Shin_L"] = 1.0 - t_foot
        w["Foot_L"] = t_foot
    else:
        t_shin = smoothstep(Z_ANKLE - 0.015, Z_ANKLE + 0.028, z) * smoothstep(-0.055, 0.010, y)
        t_toe = 1.0 - smoothstep(-0.132, -0.092, y)
        foot_rem = max(0.0, 1.0 - t_shin)
        w["Shin_L"] = t_shin
        w["Foot_L"] = foot_rem * (1.0 - t_toe)
        w["Toe_L"] = foot_rem * t_toe
    return w


def compute_arm_weights(s_arm):
    """Smooth skinning weights along arm parameter s_arm in [0, 1]."""
    w = {}
    if s_arm < 0.16:
        t_ua = smoothstep(0.01, 0.14, s_arm)
        t_ch = (1.0 - t_ua) * 0.35 * (1.0 - smoothstep(0.00, 0.06, s_arm))
        w["Chest"] = t_ch
        w["Shoulder_L"] = max(0.0, 1.0 - t_ua - t_ch)
        w["UpperArm_L"] = t_ua
    elif s_arm < 0.65:
        t_fa = smoothstep(0.41, 0.53, s_arm)
        w["UpperArm_L"] = 1.0 - t_fa
        w["Forearm_L"] = t_fa
    else:
        t_ha = smoothstep(0.77, 0.84, s_arm)
        w["Forearm_L"] = 1.0 - t_ha
        w["Hand_L"] = t_ha
    return w


# ---------------------------------------------------------------------------
# Build Continuous All-Quad Anime Athlete Body + Razor-Sharp Layered 3D Anime Eyes
# ---------------------------------------------------------------------------

def build_sprinter_body(col_body, arm_obj, mats):
    bm = bmesh.new()
    vert_weights = {}
    outline_weights = {}

    def add_v(co, wdict, ow=1.0):
        v = bm.verts.new(co)
        vert_weights[v] = wdict
        outline_weights[v] = ow
        return v

    # 1. Main Column (Pelvis -> Lean V-Taper Torso -> Muscular Neck -> Proportional 0.244m Anime Head)
    N_HALF = 12
    z_rings = [
        0.885, 0.922, 0.965, 1.020, 1.090, 1.158, 1.230, 1.280,
        1.322, 1.362, 1.404, 1.452,  # indices 8,9,10,11 -> shoulder socket (3 intervals!)
        1.478, 1.500, 1.520, 1.538,  # athletic sloped trapezius & strong sculpted neck
        # High-resolution heroic 0.244m anime facial rings (submental, V-chin, jaw, mouth, nose, eyes, brow, crown!)
        1.544, 1.552, 1.568, 1.588, 1.606, 1.622, 1.638, 1.656,
        1.674, 1.692, 1.714, 1.738,  # ear socket at z=1.606..1.656 (nose-to-eye height!)
        1.760, 1.778, 1.790,
    ]
    rings = []
    for z in z_rings:
        ring = []
        for j in range(N_HALF + 1):
            u_j = j / N_HALF
            u_warp = 0.65 * u_j + 0.35 * (u_j * u_j)
            theta = -math.pi / 2.0 + math.pi * u_warp
            co = torso_column_point(z, theta)
            ow = 1.0
            if 1.544 <= z <= 1.615 and theta < 0.05:
                ow = 0.95  # Crisp unbroken anime V-jawline & pointed chin ink contour!
            elif z > 1.538:
                ow = 0.62 if theta < -0.50 else 0.78
            ring.append(add_v(co, compute_torso_weights(co), ow))
        rings.append(ring)

    SH_R0, SH_R1 = 8, 11
    SH_J0, SH_J1 = 5, 8
    EAR_R0 = z_rings.index(1.606)
    EAR_R1 = EAR_R0 + 3
    EAR_J = 7

    for r in range(len(rings) - 1):
        for j in range(N_HALF):
            if SH_R0 <= r < SH_R1 and SH_J0 <= j < SH_J1:
                continue
            if EAR_R0 <= r < EAR_R1 and j == EAR_J:
                continue
            bm.faces.new((rings[r][j], rings[r][j + 1], rings[r + 1][j + 1], rings[r + 1][j]))

    # 1b. Clean Stylized Anime Outer Ear (proportionally scaled for 0.244m head behind sideburns!)
    ear_loop = [
        rings[EAR_R0][EAR_J],     rings[EAR_R0][EAR_J + 1],
        rings[EAR_R0 + 1][EAR_J + 1], rings[EAR_R0 + 2][EAR_J + 1],
        rings[EAR_R1][EAR_J + 1], rings[EAR_R1][EAR_J],
        rings[EAR_R0 + 2][EAR_J], rings[EAR_R0 + 1][EAR_J],
    ]
    ear_center = sum((v.co for v in ear_loop), Vector()) / 8.0
    w_head = {"Head": 1.0}
    ear_r1_offs = [
        (0.0025, 0.0025, -0.005), (0.006, 0.006, -0.006),
        (0.0085, 0.0085, -0.001), (0.0095, 0.0095,  0.001),
        (0.007, 0.007,  0.0025), (0.0035, 0.0025,  0.001),
        (0.0025, 0.000, -0.001), (0.0025, 0.000, -0.0035),
    ]
    ear_r2_offs = [
        (0.005, 0.0035, -0.007), (0.0095, 0.0095, -0.007),
        (0.013, 0.014, -0.001), (0.014, 0.015,  0.0035),
        (0.0105, 0.0115,  0.0045), (0.005, 0.0035,  0.0025),
        (0.0025, 0.000, -0.001), (0.0035, -0.001, -0.005),
    ]
    ear_ring1 = [add_v(ear_loop[k].co + Vector(ear_r1_offs[k]), w_head, 0.45) for k in range(8)]
    ear_ring2 = [add_v(ear_loop[k].co + Vector(ear_r2_offs[k]), w_head, 0.45) for k in range(8)]
    ear_c2 = sum((v.co for v in ear_ring2), Vector()) / 8.0
    ear_ring3 = [
        add_v(ear_ring2[k].co.lerp(ear_c2, 0.30) + Vector((-0.0035, -0.001, 0.0)), w_head, 0.35)
        for k in range(8)
    ]
    ear_in = [
        add_v(ear_ring2[k].co.lerp(ear_center, 0.56) + Vector((-0.0072, -0.002, 0.0)), w_head, 0.30)
        for k in range(8)
    ]
    for rA, rB in ((ear_loop, ear_ring1), (ear_ring1, ear_ring2), (ear_ring2, ear_ring3), (ear_ring3, ear_in)):
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new((rA[k], rA[kn], rB[kn], rB[k]))
    bm.faces.new((ear_in[0], ear_in[1], ear_in[2], ear_in[7]))
    bm.faces.new((ear_in[7], ear_in[2], ear_in[3], ear_in[6]))
    bm.faces.new((ear_in[6], ear_in[3], ear_in[4], ear_in[5]))

    # 2. All-Quad 3x6 Crown Cap on top ring rings[-1]
    top_r = rings[-1]
    cap_g = [[None] * 7 for _ in range(4)]
    for rr in range(4):
        cap_g[rr][0] = top_r[rr]
        cap_g[rr][6] = top_r[12 - rr]
    for cc in range(7):
        cap_g[3][cc] = top_r[3 + cc]
    y_front = top_r[0].co.y
    y_back = top_r[12].co.y
    for cc in range(1, 6):
        u = cc / 6.0
        for rr in range(0, 3):
            v_frac = rr / 3.0
            p_edge = cap_g[3][cc].co
            p_cent_y = y_front + (y_back - y_front) * u
            dome_z = Z_CROWN - 0.0062 * (v_frac ** 2) - 0.0035 * ((2.0 * u - 1.0) ** 2)
            x_val = 0.0 if rr == 0 else p_edge.x * v_frac
            y_val = p_cent_y * (1.0 - v_frac) + p_edge.y * v_frac
            cap_g[rr][cc] = add_v(Vector((x_val, y_val, dome_z)), {"Head": 1.0}, 0.50)

    for rr in range(3):
        for cc in range(6):
            bm.faces.new((cap_g[rr][cc], cap_g[rr + 1][cc], cap_g[rr + 1][cc + 1], cap_g[rr][cc + 1]))

    # 3. Seamless 12-Edge Sculpted Athletic Anime Arm + 15% Fuller Proportional Sprint Fist Branch
    sh_loop = [
        rings[8][5], rings[8][6], rings[8][7],
        rings[8][8], rings[9][8], rings[10][8],
        rings[11][8], rings[11][7], rings[11][6],
        rings[11][5], rings[10][5], rings[9][5],
    ]
    sh_center = sum((v.co for v in sh_loop), Vector()) / 12.0

    def arm_spine_pt(s):
        if s <= 0.46:
            t = s / 0.46
            p = P_SHLD_L.lerp(P_ELBW_L, t)
            p.z += 0.012 * math.sin(math.pi * clamp(t * 2.0, 0.0, 1.0)) * (1.0 - t)
            T = (P_ELBW_L - P_SHLD_L).normalized()
        elif s <= 0.79:
            t = (s - 0.46) / (0.79 - 0.46)
            p = P_ELBW_L.lerp(P_WRST_L, t)
            T = (P_WRST_L - P_ELBW_L).normalized()
        else:
            t = (s - 0.79) / (1.0 - 0.79)
            p = P_WRST_L.lerp(P_HAND_L, t)
            T = (P_HAND_L - P_WRST_L).normalized()
        if 0.38 < s < 0.54:
            b = smoothstep(0.38, 0.54, s)
            T = ((P_ELBW_L - P_SHLD_L).normalized().lerp((P_WRST_L - P_ELBW_L).normalized(), b)).normalized()
        elif 0.73 < s < 0.85:
            b = smoothstep(0.73, 0.85, s)
            T = ((P_WRST_L - P_ELBW_L).normalized().lerp((P_HAND_L - P_WRST_L).normalized(), b)).normalized()
        ref_front = Vector((0.0, -1.0, 0.0))
        U_up = T.cross(ref_front).normalized()
        V_front = U_up.cross(T).normalized()
        return p, T, U_up, V_front

    _, _, U0, V0 = arm_spine_pt(0.0)
    arm_ring_angles = [math.atan2((v.co - sh_center).dot(U0), (v.co - sh_center).dot(V0)) for v in sh_loop]

    # Sculpted 1/7 PVC figure athletic arms: sleek rounded deltoid cap, crisp anatomical deltoid-bicep groove,
    # lean athletic biceps/triceps peak, prominent brachioradialis forearm flare tapering cleanly to crisp wrists!
    arm_stations = [
        (0.04, 0.056, 0.057, "deltoid_root"),
        (0.11, 0.056, 0.056, "deltoid_cap"),
        (0.19, 0.049, 0.048, "deltoid_insert"),  # Clean subtle anatomical deltoid insertion groove!
        (0.29, 0.051, 0.048, "bicep_peak"),      # Sleek sculpted biceps brachii + lateral tricep!
        (0.39, 0.043, 0.041, "lower_upperarm"),
        (0.43, 0.038, 0.037, "elbow_prox"),
        (0.46, 0.037, 0.036, "elbow_mid"),
        (0.50, 0.043, 0.040, "elbow_dist"),
        (0.56, 0.046, 0.042, "forearm_peak"),    # Athletic brachioradialis + flexor forearm ridge!
        (0.65, 0.038, 0.034, "forearm_mid"),
        (0.73, 0.030, 0.026, "forearm_dist"),
        (0.79, 0.026, 0.022, "wrist"),
        (0.84, 0.037, 0.020, "palm_base"),
    ]

    prev_ring = sh_loop
    for s, rv, ru, tag in arm_stations:
        p, T, U, V = arm_spine_pt(s)
        cur_ring = []
        wdict = compute_arm_weights(s)
        ow_arm = 0.90 if s < 0.76 else 0.55
        for k in range(12):
            ang = arm_ring_angles[k]
            ca, sa = math.cos(ang), math.sin(ang)
            local_rv, local_ru = rv, ru
            if tag == "deltoid_cap":
                if sa < 0:
                    local_ru *= (1.0 + 0.11 * (-sa))   # Sleek rounded athletic lateral deltoid cap (no lump!)
                local_rv *= (1.0 + 0.08 * abs(ca))     # Smooth anterior & posterior deltoid flow
            elif tag == "deltoid_insert":
                # Subtle crisp anatomical deltoid-bicep separation seam!
                if sa < -0.15:
                    local_ru *= 0.93
                if abs(ca) < 0.55 and sa < 0.2:
                    local_rv *= 0.94
            elif tag == "bicep_peak":
                if ca > 0:
                    local_rv *= (1.0 + 0.16 * ca)      # Defined biceps brachii front peak!
                else:
                    local_rv *= (1.0 + 0.15 * (-ca))   # Sculpted triceps lateral/long head!
                if abs(sa) > 0.75:
                    local_ru *= 0.95                   # Subtle lateral bicep/tricep intermuscular furrow!
            elif tag == "elbow_mid":
                if ca < -0.5:
                    local_rv *= 1.11                   # Clean bony olecranon elbow contour!
                elif ca > 0.5:
                    local_rv *= 0.93                   # Clean cubital fossa elbow crease!
            elif tag == "forearm_peak":
                if ca > 0:
                    local_rv *= (1.0 + 0.17 * ca)      # Prominent brachioradialis ridge!
                if sa < 0:
                    local_ru *= (1.0 + 0.08 * (-sa))   # Smooth outer extensor belly!
            co = p + V * (local_rv * ca) + U * (local_ru * sa)
            if tag == "deltoid_root":
                co = sh_loop[k].co.lerp(co, 0.62)
            cur_ring.append(add_v(co, wdict, ow_arm))
        for k in range(12):
            kn = (k + 1) % 12
            bm.faces.new((prev_ring[k], prev_ring[kn], cur_ring[kn], cur_ring[k]))
        prev_ring = cur_ring

    # 15% Fuller Proportional Curled Athletic Anime Sprint Fist (matching face height!)
    p_mid, T_h, U_h, V_h = arm_spine_pt(0.895)
    p_knk, _, _, _ = arm_spine_pt(0.945)
    w_hand = {"Hand_L": 1.0}

    def palm_point(center, ang, rv, ru):
        ca, sa = math.cos(ang), math.sin(ang)
        cup = 0.0048 * (1.0 - ca * ca) if sa > 0 else -0.0020 * (1.0 - ca * ca)
        return center + V_h * (rv * ca) + U_h * (ru * sa + cup)

    mid_ring_16 = []
    old_to_new_idx = {}
    split_ks = {1, 7}
    for k in range(12):
        old_to_new_idx[k] = len(mid_ring_16)
        ang = arm_ring_angles[k]
        mid_ring_16.append(add_v(palm_point(p_mid, ang, 0.042, 0.0175), w_hand, 0.45))
        if k in split_ks:
            ang_next = arm_ring_angles[(k + 1) % 12]
            da = (ang_next - ang + math.pi) % (2.0 * math.pi) - math.pi
            for frac in (1.0 / 3.0, 2.0 / 3.0):
                mid_ring_16.append(add_v(palm_point(p_mid, ang + da * frac, 0.042, 0.0175), w_hand, 0.45))

    for k in range(12):
        kn = (k + 1) % 12
        a, b = prev_ring[k], prev_ring[kn]
        ni = old_to_new_idx[k]
        if k not in split_ks:
            bm.faces.new((a, b, mid_ring_16[(ni + 1) % 16], mid_ring_16[ni]))
        else:
            a2, m1, m2, b2 = mid_ring_16[ni], mid_ring_16[(ni + 1) % 16], mid_ring_16[(ni + 2) % 16], mid_ring_16[(ni + 3) % 16]
            c1 = add_v(a.co.lerp(m1.co, 0.52).lerp(b.co, 0.16), w_hand, 0.45)
            c2 = add_v(b.co.lerp(m2.co, 0.52).lerp(a.co, 0.16), w_hand, 0.45)
            bm.faces.new((a, b, c2, c1))
            bm.faces.new((a, c1, m1, a2))
            bm.faces.new((c1, c2, m2, m1))
            bm.faces.new((c2, b, b2, m2))

    palmar_idx = [15, 0, 1, 2, 3, 4, 5, 6]
    dorsal_idx = [14, 13, 12, 11, 10, 9, 8, 7]
    knuckle_ring_16 = [None] * 16
    u_cols = [0.037, 0.025, 0.015, 0.005, -0.005, -0.015, -0.025, -0.036]
    for ci in range(8):
        arch = 0.0052 * math.sin(math.pi * (ci / 7.0))
        thick = 0.0132 * (0.86 + 0.24 * math.sin(math.pi * (ci / 7.0)))
        base_pt = p_knk + T_h * arch + V_h * u_cols[ci]
        knuckle_ring_16[dorsal_idx[ci]] = add_v(base_pt - U_h * thick, w_hand, 0.40)
        knuckle_ring_16[palmar_idx[ci]] = add_v(base_pt + U_h * thick, w_hand, 0.40)

    for i in range(16):
        inext = (i + 1) % 16
        bm.faces.new((mid_ring_16[i], mid_ring_16[inext], knuckle_ring_16[inext], knuckle_ring_16[i]))

    # Tightly curled athletic sprint fist fingers (+14% fuller proportional knuckles & fingers!)
    finger_specs = [
        (0, 1, 0.068, 1.56, 0.96),  # Index
        (2, 3, 0.074, 1.70, 1.00),  # Middle
        (4, 5, 0.068, 1.80, 0.94),  # Ring
        (6, 7, 0.056, 1.90, 0.84),  # Pinky
    ]
    for web_c in (1, 3, 5):
        bm.faces.new((
            knuckle_ring_16[dorsal_idx[web_c]],
            knuckle_ring_16[palmar_idx[web_c]],
            knuckle_ring_16[palmar_idx[web_c + 1]],
            knuckle_ring_16[dorsal_idx[web_c + 1]],
        ))

    for c0, c1, flen, curl, rscale in finger_specs:
        loop = [
            knuckle_ring_16[palmar_idx[c0]],
            knuckle_ring_16[palmar_idx[c1]],
            knuckle_ring_16[dorsal_idx[c1]],
            knuckle_ring_16[dorsal_idx[c0]],
        ]
        f_center = sum((v.co for v in loop), Vector()) / 4.0
        f_side = V_h.copy()
        segs = [(0.36, 0.92), (0.70, 0.83), (1.00, 0.65)]
        cur_p = f_center.copy()
        prev_frac = 0.0
        for frac, taper in segs:
            dl = (frac - prev_frac) * flen
            prev_frac = frac
            ang_c = curl * (frac ** 1.10)
            step_dir = (T_h * math.cos(ang_c) + U_h * math.sin(ang_c)).normalized()
            step_palm = (U_h * math.cos(ang_c) - T_h * math.sin(ang_c)).normalized()
            cur_p = cur_p + step_dir * dl
            hw = 0.0070 * rscale * taper
            ht = 0.0070 * rscale * taper
            nxt = [
                add_v(cur_p + f_side * hw + step_palm * ht, w_hand, 0.35),
                add_v(cur_p - f_side * hw + step_palm * ht, w_hand, 0.35),
                add_v(cur_p - f_side * hw - step_palm * ht, w_hand, 0.35),
                add_v(cur_p + f_side * hw - step_palm * ht, w_hand, 0.35),
            ]
            for i in range(4):
                inext = (i + 1) % 4
                bm.faces.new((loop[i], loop[inext], nxt[inext], nxt[i]))
            loop = nxt
        bm.faces.new((loop[0], loop[1], loop[2], loop[3]))

    # Fuller proportional thumb tucked crisply alongside the curled index knuckle!
    thumb_target_sets = [
        {prev_ring[10], prev_ring[11], mid_ring_16[15], mid_ring_16[14]},
        {prev_ring[11], prev_ring[0], mid_ring_16[0], mid_ring_16[15]},
    ]
    for f in list(bm.faces):
        if set(f.verts) in thumb_target_sets:
            bm.faces.remove(f)

    thumb_loop = [prev_ring[10], prev_ring[11], prev_ring[0], mid_ring_16[0], mid_ring_16[15], mid_ring_16[14]]
    th_center = sum((v.co for v in thumb_loop), Vector()) / 6.0
    th_dir = (V_h * 0.36 + T_h * 0.85 + U_h * 0.38).normalized()
    th_bend = (U_h * 0.55 - V_h * 0.83).normalized()
    th_bend = (th_bend - th_dir * th_bend.dot(th_dir)).normalized()
    th_side = th_dir.cross(th_bend).normalized()
    th_angs = [math.atan2((v.co - th_center).dot(th_bend), (v.co - th_center).dot(th_side)) for v in thumb_loop]
    cur_tp = th_center.copy()
    for step_l, rx_t, ry_t, curl_t in [
        (0.023, 0.0128, 0.0114, 0.14),
        (0.023, 0.0110, 0.0098, 0.38),
        (0.020, 0.0090, 0.0078, 0.65),
    ]:
        sdir = (th_dir * math.cos(curl_t) + th_bend * math.sin(curl_t)).normalized()
        sbend = (th_bend * math.cos(curl_t) - th_dir * math.sin(curl_t)).normalized()
        cur_tp = cur_tp + sdir * step_l
        nxt_th = [
            add_v(cur_tp + th_side * (rx_t * math.cos(a)) + sbend * (ry_t * math.sin(a)), w_hand, 0.35)
            for a in th_angs
        ]
        for i in range(6):
            inext = (i + 1) % 6
            bm.faces.new((thumb_loop[i], thumb_loop[inext], nxt_th[inext], nxt_th[i]))
        thumb_loop = nxt_th
    bm.faces.new((thumb_loop[0], thumb_loop[1], thumb_loop[2], thumb_loop[3]))
    bm.faces.new((thumb_loop[3], thumb_loop[4], thumb_loop[5], thumb_loop[0]))

    # 4. Seamless 16-Edge Heroic Long 53% Sculpted Anime Sprinter Leg & Foot Branch
    p_front0 = rings[0][0].co
    p_back0 = rings[0][12].co
    c_verts = []
    for frac in (0.75, 0.50, 0.25):
        yc = p_front0.y + (p_back0.y - p_front0.y) * frac
        zc = Z_CROTCH - 0.020 * math.sin(math.pi * frac)
        co = Vector((0.0, yc, zc))
        # Midline crotch (x=0) MUST be 100% Pelvis so Left/Right leg flexion stays 100% symmetric!
        c_verts.append(add_v(co, {"Pelvis": 1.0}, 0.70))

    hip_loop = list(rings[0]) + c_verts
    hip_c_xy = Vector((HIP_X, 0.004))
    leg_angles = [math.atan2(v.co.y - hip_c_xy.y, v.co.x - hip_c_xy.x) for v in hip_loop]

    # Sculpted 1/7 PVC figure athletic legs: bold vastus lateralis + rectus femoris + VMO teardrop quads,
    # sculpted patella kneecap + crisp knee dimples, tibialis anterior shin ridge, dramatic twin gastrocnemius
    # calf flare tapering cleanly into lean sculpted Achilles tendon & trim ankles!
    leg_stations = [
        (0.848, 0.090,  0.004, 0.081, 0.079, 0.089, 0.097, "hip_trans"),
        (0.798, 0.091,  0.000, 0.080, 0.076, 0.088, 0.091, "upper_thigh"),
        (0.732, 0.091, -0.005, 0.077, 0.073, 0.086, 0.083, "mid_thigh"),
        (0.658, 0.090, -0.009, 0.069, 0.066, 0.078, 0.073, "lower_thigh"),
        (0.585, 0.089, -0.012, 0.060, 0.059, 0.067, 0.062, "teardrop_quad"),
        (0.528, 0.088, -0.014, 0.052, 0.051, 0.056, 0.052, "knee_upper"),
        (0.495, 0.088, -0.014, 0.049, 0.050, 0.057, 0.050, "knee_patella"),
        (0.456, 0.088, -0.011, 0.047, 0.047, 0.050, 0.050, "knee_lower"),
        (0.400, 0.088, -0.004, 0.054, 0.053, 0.053, 0.064, "calf_upper"),
        (0.342, 0.088,  0.002, 0.058, 0.056, 0.052, 0.073, "calf_peak"),
        (0.270, 0.088,  0.006, 0.048, 0.047, 0.046, 0.059, "soleus"),
        (0.195, 0.088,  0.009, 0.036, 0.035, 0.039, 0.045, "achilles_upper"),
        (0.128, 0.088,  0.010, 0.031, 0.031, 0.036, 0.042, "achilles_lower"),
        (0.084, 0.088,  0.010, 0.034, 0.035, 0.040, 0.040, "ankle"),
    ]

    prev_leg = hip_loop
    for z, cx, cy, rxl, rxm, ryf, ryb, tag in leg_stations:
        cur_leg = []
        for i in range(16):
            ang = leg_angles[i]
            ca, sa = math.cos(ang), math.sin(ang)
            rx = rxl if ca >= 0 else rxm
            ry = ryf if sa <= 0 else ryb
            if tag == "mid_thigh":
                if ca > 0.20:
                    rx *= (1.0 + 0.18 * ca)            # Sweeping vastus lateralis outer quad contour!
                if sa < -0.45:
                    ry *= (1.0 + 0.15 * (-sa))         # Bold central rectus femoris ridge!
                if sa > 0.55:
                    ry *= (1.0 + 0.09 * sa)            # Athletic hamstring curve!
            elif tag == "teardrop_quad":
                if ca < -0.10 and sa < 0.10:
                    rx *= 1.17                         # Prominent VMO teardrop above inner knee!
                    ry *= 1.15
                elif ca > 0.30 and sa < 0.05:
                    rx *= 1.11                         # Distal vastus lateralis sweep!
                elif sa < -0.60:
                    ry *= 1.09                         # Rectus femoris tendon taper into knee!
            elif tag == "knee_upper":
                # Subtle suprapatellar side indentations framing top of kneecap!
                if abs(ca) > 0.40 and abs(ca) < 0.85 and sa < -0.20:
                    ry *= 0.92
            elif tag == "knee_patella":
                if sa < -0.60 and abs(ca) < 0.50:
                    ry *= 1.18                         # Crisp sculpted anime patella (kneecap) facet!
                elif sa < -0.20 and abs(ca) > 0.50:
                    rx *= 0.92                         # Crisp lateral/medial knee dimples!
                elif sa > 0.55:
                    ry *= 0.85                         # Popliteal hollow behind knee!
            elif tag == "knee_lower":
                if sa < -0.55:
                    ry *= 0.96                         # Crisp infrapatellar notch right under kneecap!
            elif tag == "calf_upper":
                if sa < -0.65:
                    ry *= 1.12                         # Crisp tibialis anterior shin bone ridge!
                if sa > 0.25:
                    ry *= 1.12
            elif tag == "calf_peak":
                if sa > 0.25:
                    # Dramatic twin-headed gastrocnemius calf flare + subtle central inter-head cleft!
                    ry *= 1.0 + 0.22 * (1.0 - 0.42 * gauss(ca, 0.0, 0.34))
                if abs(ca) > 0.40 and sa > 0.10:
                    rx *= 1.13                         # Crisp outer/inner gastroc silhouette flare!
                if sa < -0.65:
                    ry *= 1.12                         # Crisp anterior shin ridge!
            elif tag == "soleus":
                if sa > 0.55:
                    ry *= 1.10
                if abs(ca) > 0.55 and sa > 0.20:
                    rx *= 0.94                         # Sleek gastroc-to-Achilles taper hollow!
            elif tag == "achilles_lower":
                if sa > 0.60:
                    ry *= 1.18                         # Prominent lean Achilles tendon cord!
                    rx *= 0.80                         # Deep crisp lateral Achilles grooves!
            elif tag == "ankle":
                if abs(ca) > 0.72:
                    rx *= 1.12                         # Crisp sculpted ankle malleoli!
            x_val = max(0.006, cx + rx * ca)
            y_val = cy + ry * sa
            co = Vector((x_val, y_val, z))
            if tag == "hip_trans":
                co = hip_loop[i].co.lerp(co, 0.72)
                if i in (0, 12, 13, 14, 15):
                    co.x = max(0.008, co.x)
                # Subtle anatomical groin-crease inset strictly inside compression-shorts coverage (prevents 95-deg hip-flexion clip!)
                if sa < -0.15 and ca < 0.25:
                    co.y += 0.0065 * (-sa)
                    co.z += 0.0045 * (-sa)
            cur_leg.append(add_v(co, compute_leg_weights(co), 0.95))
        for i in range(16):
            inext = (i + 1) % 16
            bm.faces.new((prev_leg[i], cur_leg[i], cur_leg[inext], prev_leg[inext]))
        prev_leg = cur_leg

    # 5. Seamless Foot Extrusion into Track Spike
    foot_frames = [
        ( 0.005, 0.056, 0.45, 0.034, 0.034, 0.042, 0.032),
        (-0.032, 0.044, 1.15, 0.035, 0.034, 0.032, 0.021),
        (-0.082, 0.039, 1.48, 0.040, 0.038, 0.023, 0.016),
        (-0.132, 0.037, 1.56, 0.041, 0.039, 0.018, 0.014),
        (-0.174, 0.040, 1.58, 0.034, 0.033, 0.013, 0.010),
        (-0.194, 0.043, 1.58, 0.021, 0.021, 0.008, 0.006),
    ]
    for cy_f, cz_f, pitch, hwl, hwm, rtop, rbot in foot_frames:
        cur_f = []
        cp, sp = math.cos(pitch), math.sin(pitch)
        for i in range(16):
            ang = leg_angles[i]
            ca, sa = math.cos(ang), math.sin(ang)
            rx = hwl if ca >= 0 else hwm
            r_vert = rtop if sa <= 0 else rbot
            sa_shaped = sa * (0.85 if sa > 0 else 1.0)
            co = Vector((
                ANKLE_X + rx * ca,
                cy_f + r_vert * sa_shaped * cp,
                max(Z_FOOT_SOLE, cz_f - r_vert * sa_shaped * sp),
            ))
            cur_f.append(add_v(co, compute_leg_weights(co), 0.30))
        for i in range(16):
            inext = (i + 1) % 16
            bm.faces.new((prev_leg[i], cur_f[i], cur_f[inext], prev_leg[inext]))
        prev_leg = cur_f

    # All-Quad 4x4 Toe Cap
    toe_g = [[None] * 5 for _ in range(5)]
    for k in range(5):
        toe_g[0][k] = prev_leg[k]
        toe_g[k][4] = prev_leg[4 + k]
        toe_g[4][4 - k] = prev_leg[8 + k]
        toe_g[4 - k][0] = prev_leg[(12 + k) % 16]
    for r in range(1, 4):
        for c in range(1, 4):
            u, v = c / 4.0, r / 4.0
            p_bilin = (
                toe_g[0][c].co * (1.0 - v) + toe_g[4][c].co * v
                + toe_g[r][0].co * (1.0 - u) + toe_g[r][4].co * u
                - (
                    toe_g[0][0].co * (1.0 - u) * (1.0 - v)
                    + toe_g[0][4].co * u * (1.0 - v)
                    + toe_g[4][0].co * (1.0 - u) * v
                    + toe_g[4][4].co * u * v
                )
            )
            p_bilin.y -= 0.007 * math.sin(math.pi * u) * math.sin(math.pi * v)
            toe_g[r][c] = add_v(p_bilin, {"Toe_L": 1.0}, 0.30)
    for r in range(4):
        for c in range(4):
            bm.faces.new((toe_g[r][c], toe_g[r + 1][c], toe_g[r + 1][c + 1], toe_g[r][c + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Clean C1-smooth symmetric rest-pose facial UVMap for delicate anime cheek blush, nose, chin & collarbone shading
    uv_body = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            u_f = abs(co.x) / 0.095 + 2.0 * smoothstep(-0.025, 0.015, co.y)
            v_f = (co.z - Z_CHIN) / 0.244
            lp[uv_body].uv = (u_f, v_f)

    non_quads = [f for f in bm.faces if len(f.verts) != 4]
    if non_quads:
        raise RuntimeError(f"Body_Sprinter_Base has {len(non_quads)} non-quad faces!")

    bm.verts.ensure_lookup_table()
    weights_by_idx = [vert_weights[v] for v in bm.verts]
    ow_by_idx = [outline_weights[v] for v in bm.verts]

    mesh = bpy.data.meshes.new("Body_Sprinter_Base_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh)

    body_obj = bpy.data.objects.new("Body_Sprinter_Base", mesh)
    link_to_collection(body_obj, col_body)
    body_obj.data.materials.append(mats["skin"])

    ensure_all_deform_vgroups(body_obj, DEFORM_BONES)
    vg_out = body_obj.vertex_groups.new(name="Outline_Weight")
    for idx, wdict in enumerate(weights_by_idx):
        assign_weights_dict(body_obj, idx, wdict)
        vg_out.add([idx], ow_by_idx[idx], "REPLACE")

    # Live unapplied modifier stack: Mirror -> Armature (DQ) -> Subsurf(2) -> Solidify(Outline_Ink)
    m_mir = body_obj.modifiers.new("Mirror", "MIRROR")
    m_mir.use_axis = (True, False, False)
    m_mir.use_clip = True
    m_mir.use_mirror_merge = True
    m_mir.merge_threshold = 0.002
    m_mir.use_mirror_vertex_groups = True

    m_arm = body_obj.modifiers.new("Armature", "ARMATURE")
    m_arm.object = arm_obj
    m_arm.use_vertex_groups = True
    m_arm.use_deform_preserve_volume = True

    m_sub = body_obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 2
    m_sub.render_levels = 2

    add_anime_ink_outline(body_obj, mats["ink_outline"], thickness=0.0016, vgroup="Outline_Weight")

    # =========================================================================
    # LARGE, RAZOR-SHARP LAYERED 3D ANIME EYES, LASHES, EYEBROWS & SPRINT MOUTH
    # =========================================================================
    # Matches anime_sprinter_ref_4541_1798586938778.jpg on the proportional 0.244m anime head:
    #   - True anime mid-face eye placement (Z ~ 1.656, 43% up from chin!)
    #   - Large expressive eye span: x in [0.0155, 0.0585] (width = 43mm, +19% larger!)
    #   - Fierce athletic shonen slant & bold arched upper lash sweeping to crisp outer wing!
    #   - Large vertical-oval sapphire/cyan anime iris tucked cleanly under upper lash arch!

    def eye_upper_z(u):
        """Bold fierce shonen upper eyelid arch z(u) for u in [0=inner .. 1=outer]."""
        arch = 0.0168 * math.sin(math.pi * (u ** 0.78))
        slant = 0.0092 * u
        return 1.6485 + slant + arch

    def eye_lower_z(u):
        """Sleek lower eyelid curve z(u) for u in [0=inner .. 1=outer]."""
        dip = -0.0062 * math.sin(math.pi * u)
        slant = 0.0046 * u
        return 1.6465 + slant + dip

    X_EYE_IN = 0.0155
    X_EYE_OUT = 0.0585  # 43mm wide expressive Japanese sports anime eyes!

    # --- A. Body_Eyes (Contoured Curved Sclera + Multi-Tone Sapphire/Cyan Anime Iris) ---
    bm_eye = bmesh.new()
    uv_eye = bm_eye.loops.layers.uv.new("UVMap")

    # Layer 1: Curved Sclera Backing (slot 0 -> mats["eye_sclera"])
    NU_SC, NV_SC = 14, 8
    sc_grid = []
    for iv in range(NV_SC + 1):
        vf = iv / NV_SC
        row = []
        for iu in range(NU_SC + 1):
            uf = iu / NU_SC
            x_e = X_EYE_IN + (X_EYE_OUT - X_EYE_IN) * uf
            z_lo = eye_lower_z(uf)
            z_hi = eye_upper_z(uf)
            z_e = z_lo + (z_hi - z_lo) * vf
            bulge = 0.0014 * math.sin(math.pi * uf) * math.sin(math.pi * vf)
            co, _ = head_front_point(x_e, z_e, surf_offset=0.0013 + bulge)
            row.append((bm_eye.verts.new(co), uf, vf))
        sc_grid.append(row)
    for iv in range(NV_SC):
        for iu in range(NU_SC):
            v00, u00, w00 = sc_grid[iv][iu]
            v10, u10, w10 = sc_grid[iv][iu + 1]
            v11, u11, w11 = sc_grid[iv + 1][iu + 1]
            v01, u01, w01 = sc_grid[iv + 1][iu]
            f = bm_eye.faces.new((v00, v10, v11, v01))
            f.material_index = 0
            for lp, uv_c in zip(f.loops, [(u00, w00), (u10, w10), (u11, w11), (u01, w01)]):
                lp[uv_eye].uv = uv_c

    # Layer 2: Large Curved Multi-Tone Sapphire-Cyan Anime Iris Disc (slot 1 -> mats["eye_iris"])
    IRIS_CX = 0.0365
    IRIS_CZ = 1.6590
    IRIS_RX = 0.0118  # 23.6mm bold anime iris width
    IRIS_RZ = 0.0134  # 26.8mm expressive vertical-oval sapphire anime iris!
    N_IR_ANG = 24
    N_IR_RAD = 5
    ir_rings = []
    for ir in range(1, N_IR_RAD + 1):
        rf = ir / N_IR_RAD
        ring = []
        for ia in range(N_IR_ANG):
            ang = 2.0 * math.pi * (ia / N_IR_ANG)
            ca, sa = math.cos(ang), math.sin(ang)
            x_i = IRIS_CX + IRIS_RX * rf * ca
            z_i = IRIS_CZ + IRIS_RZ * rf * sa
            u_eye = clamp((x_i - X_EYE_IN) / (X_EYE_OUT - X_EYE_IN), 0.02, 0.98)
            z_max_lid = eye_upper_z(u_eye) + 0.0005
            z_min_lid = eye_lower_z(u_eye) + 0.0004
            z_clipped = clamp(z_i, z_min_lid, z_max_lid)
            u_ir = 0.5 + 0.5 * rf * ca
            v_ir = 0.5 + 0.5 * ((z_clipped - IRIS_CZ) / IRIS_RZ)
            dome = 0.0016 * (1.0 - 0.65 * rf * rf)
            co, _ = head_front_point(x_i, z_clipped, surf_offset=0.0025 + dome)
            ring.append((bm_eye.verts.new(co), u_ir, v_ir))
        ir_rings.append(ring)

    for ir in range(N_IR_RAD - 1):
        for ia in range(N_IR_ANG):
            ian = (ia + 1) % N_IR_ANG
            v00, u00, w00 = ir_rings[ir][ia]
            v01, u01, w01 = ir_rings[ir][ian]
            v11, u11, w11 = ir_rings[ir + 1][ian]
            v10, u10, w10 = ir_rings[ir + 1][ia]
            f = bm_eye.faces.new((v00, v01, v11, v10))
            f.material_index = 1
            for lp, uv_c in zip(f.loops, [(u00, w00), (u01, w01), (u11, w11), (u10, w10)]):
                lp[uv_eye].uv = uv_c
    co_ic, _ = head_front_point(IRIS_CX, IRIS_CZ, surf_offset=0.0042)
    v_ic = bm_eye.verts.new(co_ic)
    for ia in range(N_IR_ANG):
        ian = (ia + 1) % N_IR_ANG
        v0, u0, w0 = ir_rings[0][ia]
        v1, u1, w1 = ir_rings[0][ian]
        f = bm_eye.faces.new((v_ic, v0, v1))
        f.material_index = 1
        for lp, uv_c in zip(f.loops, [(0.5, 0.5), (u0, w0), (u1, w1)]):
            lp[uv_eye].uv = uv_c

    bmesh.ops.recalc_face_normals(bm_eye, faces=bm_eye.faces)
    eye_mesh = bpy.data.meshes.new("Body_Eyes_Mesh")
    bm_eye.to_mesh(eye_mesh)
    bm_eye.free()
    set_smooth_shading(eye_mesh)

    eye_obj = bpy.data.objects.new("Body_Eyes", eye_mesh)
    link_to_collection(eye_obj, col_body)
    eye_obj.data.materials.append(mats["eye_sclera"])
    eye_obj.data.materials.append(mats["eye_iris"])
    ensure_all_deform_vgroups(eye_obj, DEFORM_BONES)
    eye_obj.vertex_groups["Head"].add(list(range(len(eye_mesh.vertices))), 1.0, "REPLACE")

    em_mir = eye_obj.modifiers.new("Mirror", "MIRROR")
    em_mir.use_axis = (True, False, False)
    em_mir.use_mirror_vertex_groups = True
    em_arm = eye_obj.modifiers.new("Armature", "ARMATURE")
    em_arm.object = arm_obj
    em_arm.use_deform_preserve_volume = True
    em_sub = eye_obj.modifiers.new("Subsurf", "SUBSURF")
    em_sub.levels = 1
    em_sub.render_levels = 2

    # --- B. Body_Anime_EyeHighlights (UNMIRRORED Twin Pure-White Specular Catchlights on BOTH Eyes!) ---
    bm_hl = bmesh.new()

    def add_catchlight_oval(sign_eye, dx_from_iris, dz_from_iris, rx_hl, rz_hl, tilt_rad=0.35):
        cx = sign_eye * IRIS_CX + dx_from_iris
        cz = IRIS_CZ + dz_from_iris
        ct_t, st_t = math.cos(tilt_rad), math.sin(tilt_rad)
        N_HL = 12
        ring_v = []
        for k in range(N_HL):
            a = 2.0 * math.pi * (k / N_HL)
            lx = rx_hl * math.cos(a)
            lz = rz_hl * math.sin(a)
            px = cx + lx * ct_t - lz * st_t
            pz = cz + lx * st_t + lz * ct_t
            co_pos, _ = head_front_point(abs(px), pz, surf_offset=0.0047)
            if px < 0:
                co_pos.x = -co_pos.x
            ring_v.append(bm_hl.verts.new(co_pos))
        co_c, _ = head_front_point(abs(cx), cz, surf_offset=0.0051)
        if cx < 0:
            co_c.x = -co_c.x
        vc = bm_hl.verts.new(co_c)
        for k in range(N_HL):
            kn = (k + 1) % N_HL
            bm_hl.faces.new((vc, ring_v[k], ring_v[kn]))

    for sign_eye in (1.0, -1.0):
        # Primary bright upper-left (-X) oval catchlight gleaming right across upper sapphire iris!
        add_catchlight_oval(sign_eye, -0.0050, +0.0030, 0.0032, 0.0024, tilt_rad=0.30)
        # Secondary tiny crisp lower-right (+X) specular pin-dot!
        add_catchlight_oval(sign_eye, +0.0046, -0.0050, 0.0014, 0.0014, tilt_rad=0.0)

    bmesh.ops.recalc_face_normals(bm_hl, faces=bm_hl.faces)
    hl_mesh = bpy.data.meshes.new("Body_Anime_EyeHighlights_Mesh")
    bm_hl.to_mesh(hl_mesh)
    bm_hl.free()
    set_smooth_shading(hl_mesh)

    hl_obj = bpy.data.objects.new("Body_Anime_EyeHighlights", hl_mesh)
    link_to_collection(hl_obj, col_body)
    hl_obj.data.materials.append(mats["eye_highlight"])
    ensure_all_deform_vgroups(hl_obj, DEFORM_BONES)
    hl_obj.vertex_groups["Head"].add(list(range(len(hl_mesh.vertices))), 1.0, "REPLACE")
    hl_arm = hl_obj.modifiers.new("Armature", "ARMATURE")
    hl_arm.object = arm_obj
    hl_arm.use_deform_preserve_volume = True
    hl_sub = hl_obj.modifiers.new("Subsurf", "SUBSURF")
    hl_sub.levels = 1
    hl_sub.render_levels = 1

    # --- C. Body_Anime_Lashes_Brows (Bold Sweeping Upper Lashes, Lower Lash, Double-Lid Crease,
    #        Fierce Determined Eyebrows & Wide Centered Determined Anime Sprint Mouth!) ---
    bm_lb = bmesh.new()
    uv_lb = bm_lb.loops.layers.uv.new("UVMap")

    def add_face_ribbon(pts_xz_hw_off, mat_idx=0, depth=0.0016, clip_x0=False):
        rings_r = []
        n_p = len(pts_xz_hw_off)
        for idx, (xa, zc, hh, soff) in enumerate(pts_xz_hw_off):
            p_mid, nrm = head_front_point(xa, zc, surf_offset=soff)
            p_top, _ = head_front_point(xa, zc + hh, surf_offset=soff)
            p_bot, _ = head_front_point(xa, zc - hh, surf_offset=soff)
            if clip_x0 and idx == 0:
                p_mid.x = 0.0
                p_top.x = 0.0
                p_bot.x = 0.0
            v0 = bm_lb.verts.new(p_bot - nrm * (depth * 0.25))
            v1 = bm_lb.verts.new(p_mid + nrm * depth)
            v2 = bm_lb.verts.new(p_top - nrm * (depth * 0.25))
            v3 = bm_lb.verts.new(p_mid - nrm * (depth * 0.55))
            rings_r.append((v0, v1, v2, v3))
        for r in range(n_p - 1):
            for k in range(4):
                kn = (k + 1) % 4
                f = bm_lb.faces.new((rings_r[r][k], rings_r[r][kn], rings_r[r + 1][kn], rings_r[r + 1][k]))
                f.material_index = mat_idx
        if not clip_x0:
            f0 = bm_lb.faces.new(tuple(rings_r[0]))
            f0.material_index = mat_idx
        f1 = bm_lb.faces.new(tuple(reversed(rings_r[-1])))
        f1.material_index = mat_idx

    # 1. BOLD THICK Sweeping 3D Upper Eyelash Arch with Sharp Masculine Shonen Outer Wing (slot 0)
    upper_lash_pts = []
    for k in range(13):
        u = k / 12.0
        if u <= 0.86:
            uf = u / 0.86
            x_l = X_EYE_IN - 0.0018 + (X_EYE_OUT - X_EYE_IN + 0.0018) * uf
            z_l = eye_upper_z(uf) + 0.0009
        else:
            wt = (u - 0.86) / 0.14
            x_l = X_EYE_OUT + 0.0062 * wt
            z_l = eye_upper_z(1.0) + 0.0009 - 0.0026 * wt
        # Bold ~5.6mm graphic upper lash arch tapering cleanly to razor inner & outer tips!
        hh = 0.0006 + 0.00290 * (math.sin(math.pi * clamp(u, 0.0, 1.0)) ** 0.65)
        if u > 0.86:
            hh = max(0.00035, 0.0022 * (1.0 - (u - 0.86) / 0.14))
        upper_lash_pts.append((x_l, z_l, hh, 0.0046))
    add_face_ribbon(upper_lash_pts, mat_idx=0, depth=0.0028)

    # 2. Crisp Sleek Lower Eyelash Line along outer 75% of lower eye rim (slot 0)
    lower_lash_pts = []
    for k in range(9):
        uf = 0.20 + 0.80 * (k / 8.0)
        x_l = X_EYE_IN + (X_EYE_OUT - X_EYE_IN) * uf
        z_l = eye_lower_z(uf) - 0.0004
        hh = 0.00035 + 0.00075 * math.sin(math.pi * (k / 8.0))
        lower_lash_pts.append((x_l, z_l, hh, 0.0033))
    add_face_ribbon(lower_lash_pts, mat_idx=0, depth=0.0014)

    # 3. Delicate Upper Double-Eyelid Fold Crease (Futae — slot 1)
    crease_pts = []
    for k in range(9):
        uf = 0.14 + 0.76 * (k / 8.0)
        x_c = X_EYE_IN + (X_EYE_OUT - X_EYE_IN) * uf
        z_c = eye_upper_z(uf) + 0.0056 + 0.0010 * math.sin(math.pi * (k / 8.0))
        hh = 0.00032 + 0.00038 * math.sin(math.pi * (k / 8.0))
        crease_pts.append((x_c, z_c, hh, 0.0020))
    add_face_ribbon(crease_pts, mat_idx=1, depth=0.0010)

    # 4. Bold Fierce Angled Dark-Navy Shonen Eyebrows (slot 0 — intense focused athletic gaze!)
    brow_pts = [
        (0.0120, 1.6710, 0.0017, 0.0033),  # Sharp fierce inner brow angled decisively down!
        (0.0220, 1.6770, 0.0032, 0.0035),
        (0.0350, 1.6830, 0.0033, 0.0036),
        (0.0490, 1.6866, 0.0027, 0.0035),  # Confident athletic brow ridge peak!
        (0.0605, 1.6848, 0.0016, 0.0031),
        (0.0685, 1.6805, 0.0006, 0.0027),  # Sharp tapering outer tail!
    ]
    add_face_ribbon(brow_pts, mat_idx=0, depth=0.0027)

    # 5. Crisp Determined Shonen Anime Mouth Crease + Lower-Lip Shadow Line (Z=1.594, ~35mm wide!)
    #    Clean 1/7 Good Smile PVC anime figure mouth line (ZERO awkward tiny white pill from 3/4 view!)
    mouth_line_pts = []
    N_MU = 8
    for iu in range(N_MU + 1):
        uf = iu / N_MU
        xm = 0.0176 * uf
        # Confident intense athletic slight downward set with crisp sharp outer mouth corners!
        zc_m = 1.5944 + 0.0012 * math.sin(math.pi * uf) - 0.0018 * (uf ** 1.7)
        hh_m = 0.00185 * (1.0 - 0.40 * (uf ** 1.4))
        mouth_line_pts.append((xm, zc_m, hh_m, 0.0028))
    add_face_ribbon(mouth_line_pts, mat_idx=1, depth=0.0022, clip_x0=True)

    # Crisp subtle lower-lip shadow dash right beneath center of lower lip (classic anime sculpting touch!)
    llip_sh_pts = [
        (0.0000, 1.5856, 0.00085, 0.0020),
        (0.0046, 1.5859, 0.00066, 0.0018),
        (0.0088, 1.5865, 0.00028, 0.0015),
    ]
    add_face_ribbon(llip_sh_pts, mat_idx=1, depth=0.0013, clip_x0=True)

    bmesh.ops.recalc_face_normals(bm_lb, faces=bm_lb.faces)
    lb_mesh = bpy.data.meshes.new("Body_Anime_Lashes_Brows_Mesh")
    bm_lb.to_mesh(lb_mesh)
    bm_lb.free()
    set_smooth_shading(lb_mesh)

    lb_obj = bpy.data.objects.new("Body_Anime_Lashes_Brows", lb_mesh)
    link_to_collection(lb_obj, col_body)
    lb_obj.data.materials.append(mats["anime_lash"])
    lb_obj.data.materials.append(mats["anime_line_warm"])
    lb_obj.data.materials.append(mats["eye_sclera"])
    ensure_all_deform_vgroups(lb_obj, DEFORM_BONES)
    lb_obj.vertex_groups["Head"].add(list(range(len(lb_mesh.vertices))), 1.0, "REPLACE")

    lbm_mir = lb_obj.modifiers.new("Mirror", "MIRROR")
    lbm_mir.use_axis = (True, False, False)
    lbm_mir.use_clip = True
    lbm_mir.use_mirror_merge = True
    lbm_mir.use_mirror_vertex_groups = True
    lbm_arm = lb_obj.modifiers.new("Armature", "ARMATURE")
    lbm_arm.object = arm_obj
    lbm_arm.use_deform_preserve_volume = True
    lbm_sub = lb_obj.modifiers.new("Subsurf", "SUBSURF")
    lbm_sub.levels = 1
    lbm_sub.render_levels = 1

    return body_obj, eye_obj, lb_obj, hl_obj


# ---------------------------------------------------------------------------
# Iconic Layered Sculpted Spiky Windswept Anime Hair (68 Individual 3D Locks!)
# ---------------------------------------------------------------------------

def build_anime_spiky_hair(col_sub, arm_obj, mat_hair, mat_ink):
    """
    Build lush, cohesive, iconic Japanese anime windswept spiky dark-navy hair matching
    anime_sprinter_ref_4541_1798586938778.jpg (ZERO temple bald gaps, ZERO detached cones!):
      1. Gear_Hair_BaseVolume: Full plush dark-navy under-volume skullcap sealing crown, temples,
         pre-ear sideburns, over-ear border, and nape seamlessly.
      2. Gear_Hair_Spikes_Hero: 68 individually sculpted wide-to-razor-tip curved lenticular
         anime hair clumps tightly overlapping the skull and sweeping dynamically backward!
    """
    # --- 1. Full Plush Dark-Navy Inner Hair Volume (Gear_Hair_BaseVolume) ---
    bm_cap = bmesh.new()
    uv_cap = bm_cap.loops.layers.uv.new("UVMap")
    N_HR = 18
    hr_fracs = [0.00, 0.18, 0.38, 0.58, 0.76, 0.90, 1.00]
    hr_rings = []
    for iz, vf in enumerate(hr_fracs):
        row = []
        for j in range(N_HR + 1):
            theta = -math.pi / 2.0 + math.pi * (j / N_HR)
            # Continuous lush hairline sealing forehead (1.704), pre-ear temple (1.628 — ZERO bald strip!), & nape (1.584)!
            nape_drop = 0.120 * smoothstep(-0.55, math.pi / 2.0 - 0.15, theta)
            sideburn_dip = 0.058 * gauss(theta, -0.32, 0.34)
            ear_tuck = 0.006 * gauss(theta, 0.18, 0.15)
            z_base_h = 1.704 - nape_drop - sideburn_dip + ear_tuck
            z_top_h = 1.794
            z_eval = clamp(z_base_h + (z_top_h - z_base_h) * vf, 1.580, 1.794)
            p = torso_column_point(z_eval, theta)
            # Plush cohesive anime hair mass hugging the 0.244m cranium & full rear occiput!
            back_boost = 0.016 * smoothstep(-0.35, 1.15, theta)
            thick = 0.0085 + (0.0140 + back_boost) * (vf ** 0.62)
            dir_out = Vector((p.x, p.y, (z_eval - 1.676) * 1.25))
            nrm = dir_out.normalized() if dir_out.length > 1e-6 else Vector((0.0, 0.0, 1.0))
            co = p + nrm * thick
            if j == 0 or j == N_HR:
                co.x = 0.0
            row.append((bm_cap.verts.new(co), j / N_HR, vf * 0.55))
        hr_rings.append(row)

    for r in range(len(hr_rings) - 1):
        for j in range(N_HR):
            v00, u00, w00 = hr_rings[r][j]
            v01, u01, w01 = hr_rings[r][j + 1]
            v11, u11, w11 = hr_rings[r + 1][j + 1]
            v10, u10, w10 = hr_rings[r + 1][j]
            f = bm_cap.faces.new((v00, v01, v11, v10))
            for lp, uv_c in zip(f.loops, [(u00, w00), (u01, w01), (u11, w11), (u10, w10)]):
                lp[uv_cap].uv = uv_c

    # All-quad 3x12 crown cap on hr_rings[-1] (19 verts: 0..18)
    top_h = [p[0] for p in hr_rings[-1]]
    hg = [[None] * 13 for _ in range(4)]
    for rr in range(4):
        hg[rr][0] = top_h[rr]
        hg[rr][12] = top_h[18 - rr]
    for cc in range(13):
        hg[3][cc] = top_h[3 + cc]
    yf_h, yb_h = top_h[0].co.y, top_h[18].co.y
    for cc in range(1, 12):
        u = cc / 12.0
        for rr in range(0, 3):
            vf = rr / 3.0
            pe = hg[3][cc].co
            yc = yf_h + (yb_h - yf_h) * u
            zc = 1.816 - 0.006 * (vf ** 2) - 0.005 * ((2.0 * u - 1.0) ** 2)
            hg[rr][cc] = bm_cap.verts.new(Vector((0.0 if rr == 0 else pe.x * vf, yc * (1.0 - vf) + pe.y * vf, zc)))
    for rr in range(3):
        for cc in range(12):
            f = bm_cap.faces.new((hg[rr][cc], hg[rr + 1][cc], hg[rr + 1][cc + 1], hg[rr][cc + 1]))
            for lp in f.loops:
                lp[uv_cap].uv = (0.5, 0.25)

    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    cap_mesh = bpy.data.meshes.new("Gear_Hair_BaseVolume_Mesh")
    bm_cap.to_mesh(cap_mesh)
    bm_cap.free()
    set_smooth_shading(cap_mesh)

    obj_cap = bpy.data.objects.new("Gear_Hair_BaseVolume", cap_mesh)
    link_to_collection(obj_cap, col_sub)
    obj_cap.data.materials.append(mat_hair)
    ensure_all_deform_vgroups(obj_cap, DEFORM_BONES)
    obj_cap.vertex_groups["Head"].add(list(range(len(cap_mesh.vertices))), 1.0, "REPLACE")
    cm_mir = obj_cap.modifiers.new("Mirror", "MIRROR")
    cm_mir.use_axis = (True, False, False)
    cm_mir.use_clip = True
    cm_mir.use_mirror_merge = True
    cm_mir.use_mirror_vertex_groups = True
    cm_arm = obj_cap.modifiers.new("Armature", "ARMATURE")
    cm_arm.object = arm_obj
    cm_arm.use_deform_preserve_volume = True
    cm_sub = obj_cap.modifiers.new("Subsurf", "SUBSURF")
    cm_sub.levels = 1
    cm_sub.render_levels = 2
    add_anime_ink_outline(obj_cap, mat_ink, thickness=0.0012)

    # --- 2. 68 Flowing Cohesive Layered Sculpted Anime Hair Locks (Gear_Hair_Spikes_Hero) ---
    bm_sp = bmesh.new()
    uv_sp = bm_sp.loops.layers.uv.new("UVMap")
    ow_sp = {}
    HEAD_CENTER = Vector((0.0, 0.008, 1.682))

    def eval_bezier3(p0, p1, p2, p3, t):
        mt = 1.0 - t
        return (mt ** 3) * p0 + 3.0 * (mt ** 2) * t * p1 + 3.0 * mt * (t ** 2) * p2 + (t ** 3) * p3

    def eval_bezier3_tan(p0, p1, p2, p3, t):
        mt = 1.0 - t
        return 3.0 * (mt ** 2) * (p1 - p0) + 6.0 * mt * t * (p2 - p1) + 3.0 * (t ** 2) * (p3 - p2)

    def add_anime_hair_lock(p0, p1, p2, p3, half_w, thick_out, thick_in=None, roll_rad=0.0, ow_scale=1.0):
        """Sculpt a sleek flowing tapered Japanese anime hair ribbon (6-vert lenticular cross-section)
        with dense near-tip ring packing so every lock keeps a razor-sharp flowing tip after Subsurf(1)!"""
        if thick_in is None:
            thick_in = thick_out * 0.42
        rings_lk = []
        cs_pts = [
            ( 1.00,  0.00),
            ( 0.50,  0.64),
            ( 0.00,  1.04),
            (-0.50,  0.64),
            (-1.00,  0.00),
            ( 0.00, -0.44),
        ]
        cs_u = [0.00, 0.25, 0.50, 0.75, 1.00, 0.50]

        t_vals = [0.00, 0.14, 0.28, 0.44, 0.60, 0.74, 0.85, 0.93, 0.975]
        for t in t_vals:
            pt = eval_bezier3(p0, p1, p2, p3, t)
            tang = eval_bezier3_tan(p0, p1, p2, p3, t)
            if tang.length < 1e-6:
                tang = (p3 - p0)
            tang.normalize()

            rad = (pt - HEAD_CENTER)
            n_out = rad - tang * rad.dot(tang)
            if n_out.length < 1e-5:
                n_out = Vector((0.0, 0.0, 1.0)) - tang * tang.z
            n_out.normalize()
            side = tang.cross(n_out).normalized()
            if abs(roll_rad) > 1e-4:
                cr, sr = math.cos(roll_rad), math.sin(roll_rad)
                n_out, side = n_out * cr + side * sr, side * cr - n_out * sr

            if t < 0.26:
                w_env = 0.84 + 0.16 * math.sin((t / 0.26) * math.pi * 0.5)
            else:
                u_tp = (t - 0.26) / 0.74
                w_env = (1.0 - u_tp) ** 1.32
            th_env = (1.0 - t) ** 1.18

            hw = half_w * max(0.018, w_env)
            ho = thick_out * max(0.020, th_env)
            hi = thick_in * max(0.020, th_env)
            ow_val = clamp((1.0 - 0.88 * (t ** 1.65)) * ow_scale, 0.0, 0.85)

            ring = []
            for k, (sx, sy) in enumerate(cs_pts):
                h_use = ho if sy >= 0 else hi
                co = pt + side * (hw * sx) + n_out * (h_use * sy)
                v = bm_sp.verts.new(co)
                ow_sp[v] = ow_val
                ring.append((v, cs_u[k], t))
            rings_lk.append(ring)

        for r in range(len(rings_lk) - 1):
            for k in range(6):
                kn = (k + 1) % 6
                v00, u00, t00 = rings_lk[r][k]
                v01, u01, t01 = rings_lk[r][kn]
                v11, u11, t11 = rings_lk[r + 1][kn]
                v10, u10, t10 = rings_lk[r + 1][k]
                f = bm_sp.faces.new((v00, v01, v11, v10))
                for lp, uv_c in zip(f.loops, [(u00, t00), (u01, t01), (u11, t11), (u10, t10)]):
                    lp[uv_sp].uv = uv_c

        r0 = rings_lk[0]
        for tri in ((r0[0][0], r0[5][0], r0[1][0]), (r0[1][0], r0[5][0], r0[2][0]),
                    (r0[2][0], r0[5][0], r0[3][0]), (r0[3][0], r0[5][0], r0[4][0])):
            f = bm_sp.faces.new(tri)
            for lp in f.loops:
                lp[uv_sp].uv = (0.5, 0.0)

        v_tip = bm_sp.verts.new(p3)
        ow_sp[v_tip] = 0.0
        rlast = rings_lk[-1]
        for k in range(6):
            kn = (k + 1) % 6
            f = bm_sp.faces.new((rlast[k][0], rlast[kn][0], v_tip))
            for lp, uv_c in zip(f.loops, [(rlast[k][1], rlast[k][2]), (rlast[kn][1], rlast[kn][2]), (0.5, 1.0)]):
                lp[uv_sp].uv = uv_c

    def skull_pt(x_sgn, theta_abs, z_val, offset=0.0):
        p = torso_column_point(z_val, theta_abs)
        pt = Vector((p.x * x_sgn, p.y, p.z))
        nrm = (pt - HEAD_CENTER)
        nrm = nrm.normalized() if nrm.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        return pt + nrm * offset, nrm

    lock_count = 0

    # -------------------------------------------------------------------------
    # ZONE A: 16 Asymmetrical Longer Flowing Layered Forehead Bangs & Front-Crown Sheets
    #         (Feathery low-outline tips framing sapphire eyes & cheekbones cleanly!)
    # -------------------------------------------------------------------------
    bang_specs = [
        # (root, mid1, mid2, tip, half_w, thick_out, roll)
        (Vector(( 0.012, -0.044, 1.806)), Vector(( 0.008, -0.118, 1.774)), Vector((-0.004, -0.128, 1.706)), Vector((-0.008, -0.116, 1.644)), 0.0190, 0.0096,  0.06),
        (Vector((-0.006, -0.048, 1.804)), Vector((-0.018, -0.118, 1.770)), Vector((-0.022, -0.125, 1.714)), Vector((-0.016, -0.116, 1.668)), 0.0125, 0.0072,  0.10),
        (Vector((-0.008, -0.040, 1.808)), Vector(( 0.024, -0.116, 1.778)), Vector(( 0.056, -0.112, 1.720)), Vector(( 0.062, -0.098, 1.664)), 0.0235, 0.0102, -0.18),
        (Vector(( 0.014, -0.040, 1.808)), Vector((-0.022, -0.116, 1.774)), Vector((-0.056, -0.110, 1.714)), Vector((-0.062, -0.096, 1.656)), 0.0230, 0.0102,  0.18),
        (Vector(( 0.032, -0.036, 1.798)), Vector(( 0.068, -0.098, 1.758)), Vector(( 0.092, -0.082, 1.686)), Vector(( 0.082, -0.066, 1.612)), 0.0235, 0.0100, -0.22),
        (Vector((-0.032, -0.036, 1.798)), Vector((-0.068, -0.098, 1.758)), Vector((-0.092, -0.082, 1.688)), Vector((-0.082, -0.066, 1.616)), 0.0235, 0.0100,  0.22),
        (Vector(( 0.018, -0.048, 1.802)), Vector(( 0.034, -0.118, 1.772)), Vector(( 0.044, -0.118, 1.728)), Vector(( 0.038, -0.110, 1.690)), 0.0120, 0.0068, -0.10),
        (Vector((-0.020, -0.048, 1.802)), Vector((-0.044, -0.114, 1.770)), Vector((-0.056, -0.106, 1.720)), Vector((-0.048, -0.098, 1.680)), 0.0125, 0.0068,  0.14),
        (Vector(( 0.022, -0.030, 1.810)), Vector(( 0.070, -0.082, 1.782)), Vector(( 0.108, -0.058, 1.730)), Vector(( 0.120, -0.022, 1.688)), 0.0215, 0.0094, -0.14),
        (Vector((-0.022, -0.030, 1.810)), Vector((-0.070, -0.082, 1.782)), Vector((-0.108, -0.058, 1.730)), Vector((-0.120, -0.022, 1.688)), 0.0215, 0.0094,  0.14),
        (Vector((-0.014, -0.022, 1.814)), Vector(( 0.018, -0.098, 1.798)), Vector(( 0.066, -0.102, 1.756)), Vector(( 0.098, -0.072, 1.714)), 0.0195, 0.0090, -0.14),
        (Vector(( 0.008, -0.022, 1.814)), Vector((-0.034, -0.096, 1.796)), Vector((-0.078, -0.096, 1.754)), Vector((-0.104, -0.064, 1.714)), 0.0185, 0.0086,  0.14),
        (Vector(( 0.000, -0.002, 1.816)), Vector(( 0.024, -0.076, 1.806)), Vector(( 0.042, -0.112, 1.762)), Vector(( 0.034, -0.120, 1.706)), 0.0260, 0.0108, -0.10),
        (Vector(( 0.000, -0.002, 1.816)), Vector((-0.026, -0.076, 1.806)), Vector((-0.046, -0.112, 1.760)), Vector((-0.038, -0.118, 1.704)), 0.0260, 0.0108,  0.10),
        (Vector(( 0.022, -0.002, 1.812)), Vector(( 0.064, -0.062, 1.794)), Vector(( 0.094, -0.080, 1.742)), Vector(( 0.094, -0.066, 1.682)), 0.0260, 0.0106, -0.18),
        (Vector((-0.022, -0.002, 1.812)), Vector((-0.064, -0.062, 1.794)), Vector((-0.094, -0.080, 1.742)), Vector((-0.094, -0.066, 1.682)), 0.0260, 0.0106,  0.18),
    ]
    for p0, p1, p2, p3, hw, th_o, rl in bang_specs:
        add_anime_hair_lock(p0, p1, p2, p3, hw, th_o, roll_rad=rl, ow_scale=0.35)
        lock_count += 1

    # -------------------------------------------------------------------------
    # ZONE B: 14 Lush Overlapping Sideburn, Pre-Ear & Over-Ear Framing Locks (7 per side — ZERO temple gap!)
    # -------------------------------------------------------------------------
    for sgn in (1.0, -1.0):
        side_specs = [
            # 1. Sleek cheek-framing sideburn curving gracefully in front of ear down to gonial jaw!
            (Vector((sgn * 0.062, -0.034, 1.766)), Vector((sgn * 0.098, -0.046, 1.710)), Vector((sgn * 0.098, -0.038, 1.646)), Vector((sgn * 0.082, -0.026, 1.592)), 0.0220, 0.0094),
            # 2. WIDE pre-ear temple-seal lock directly bridging sideburn to ear front (100% seals peach temple gap!)
            (Vector((sgn * 0.064, -0.022, 1.768)), Vector((sgn * 0.100, -0.024, 1.712)), Vector((sgn * 0.100, -0.014, 1.656)), Vector((sgn * 0.088, -0.006, 1.608)), 0.0265, 0.0105),
            # 3. Broad flowing temple-to-ear sheet sealing side of head right over top of ear & sweeping back!
            (Vector((sgn * 0.066, -0.008, 1.778)), Vector((sgn * 0.108, -0.008, 1.724)), Vector((sgn * 0.110,  0.020, 1.676)), Vector((sgn * 0.102,  0.062, 1.644)), 0.0300, 0.0114),
            # 4. Mid-ear tuck lock bridging pre-ear hair right over upper ear helix into back hair!
            (Vector((sgn * 0.070,  0.002, 1.756)), Vector((sgn * 0.106,  0.016, 1.706)), Vector((sgn * 0.108,  0.050, 1.662)), Vector((sgn * 0.100,  0.096, 1.636)), 0.0280, 0.0108),
            # 5. Flowing over-ear layered lock sweeping cleanly over ear top and streaming back!
            (Vector((sgn * 0.072,  0.016, 1.772)), Vector((sgn * 0.110,  0.036, 1.724)), Vector((sgn * 0.114,  0.080, 1.684)), Vector((sgn * 0.106,  0.128, 1.660)), 0.0275, 0.0106),
            # 6. Sleek wind-blown mid-side ribbon streaming back past temple!
            (Vector((sgn * 0.068, -0.012, 1.784)), Vector((sgn * 0.108,  0.008, 1.754)), Vector((sgn * 0.122,  0.054, 1.730)), Vector((sgn * 0.120,  0.108, 1.722)), 0.0235, 0.0098),
            # 7. Behind-ear lower lock hugging neck cleanly behind ear lobe!
            (Vector((sgn * 0.074,  0.032, 1.728)), Vector((sgn * 0.098,  0.056, 1.680)), Vector((sgn * 0.096,  0.088, 1.634)), Vector((sgn * 0.084,  0.118, 1.600)), 0.0255, 0.0102),
        ]
        for p0, p1, p2, p3, hw, th_o in side_specs:
            add_anime_hair_lock(p0, p1, p2, p3, hw, th_o, roll_rad=-sgn * 0.08, ow_scale=0.65)
            lock_count += 1

    # -------------------------------------------------------------------------
    # ZONE C: 14 Flowing Crown Canopy & Signature Windswept Protagonist Ahoge Crest Tufts!
    # -------------------------------------------------------------------------
    crown_specs = [
        (Vector(( 0.004, -0.022, 1.806)), Vector(( 0.008, -0.004, 1.848)), Vector(( 0.016,  0.052, 1.858)), Vector(( 0.024,  0.118, 1.846)), 0.0225, 0.0102),
        (Vector((-0.016, -0.026, 1.806)), Vector((-0.032, -0.006, 1.844)), Vector((-0.044,  0.050, 1.852)), Vector((-0.054,  0.114, 1.838)), 0.0220, 0.0100),
        (Vector(( 0.008, -0.016, 1.808)), Vector((-0.008, -0.044, 1.848)), Vector((-0.034, -0.068, 1.854)), Vector((-0.060, -0.072, 1.838)), 0.0135, 0.0074),
        (Vector(( 0.024, -0.018, 1.804)), Vector(( 0.054,  0.014, 1.832)), Vector(( 0.072,  0.074, 1.832)), Vector(( 0.080,  0.142, 1.812)), 0.0275, 0.0110),
        (Vector((-0.026, -0.018, 1.804)), Vector((-0.056,  0.014, 1.832)), Vector((-0.074,  0.074, 1.830)), Vector((-0.082,  0.142, 1.810)), 0.0275, 0.0110),
        (Vector(( 0.048, -0.006, 1.792)), Vector(( 0.086,  0.026, 1.812)), Vector(( 0.104,  0.082, 1.804)), Vector(( 0.110,  0.148, 1.782)), 0.0270, 0.0108),
        (Vector((-0.050, -0.006, 1.792)), Vector((-0.088,  0.026, 1.812)), Vector((-0.106,  0.082, 1.804)), Vector((-0.112,  0.148, 1.782)), 0.0270, 0.0108),
        (Vector(( 0.000,  0.024, 1.806)), Vector(( 0.004,  0.084, 1.822)), Vector(( 0.008,  0.144, 1.818)), Vector(( 0.012,  0.194, 1.804)), 0.0265, 0.0108),
        (Vector(( 0.034,  0.024, 1.802)), Vector(( 0.054,  0.082, 1.814)), Vector(( 0.068,  0.138, 1.806)), Vector(( 0.074,  0.186, 1.790)), 0.0260, 0.0106),
        (Vector((-0.034,  0.024, 1.802)), Vector((-0.054,  0.082, 1.814)), Vector((-0.070,  0.138, 1.806)), Vector((-0.076,  0.186, 1.788)), 0.0260, 0.0106),
        (Vector(( 0.064,  0.020, 1.788)), Vector(( 0.092,  0.074, 1.792)), Vector(( 0.106,  0.128, 1.780)), Vector(( 0.110,  0.172, 1.762)), 0.0255, 0.0104),
        (Vector((-0.064,  0.020, 1.788)), Vector((-0.092,  0.074, 1.792)), Vector((-0.108,  0.128, 1.780)), Vector((-0.112,  0.170, 1.760)), 0.0255, 0.0104),
        (Vector(( 0.018,  0.004, 1.808)), Vector(( 0.032,  0.058, 1.836)), Vector(( 0.040,  0.114, 1.838)), Vector(( 0.046,  0.166, 1.824)), 0.0235, 0.0100),
        (Vector((-0.020,  0.004, 1.808)), Vector((-0.034,  0.058, 1.834)), Vector((-0.044,  0.114, 1.836)), Vector((-0.050,  0.164, 1.822)), 0.0235, 0.0100),
    ]
    for p0, p1, p2, p3, hw, th_o in crown_specs:
        add_anime_hair_lock(p0, p1, p2, p3, hw, th_o)
        lock_count += 1

    # -------------------------------------------------------------------------
    # ZONE D: 14 Wide Cohesive Flowing Wind-Swept Occipital Ribbons (dense overlapping mass -> feathered tips!)
    # -------------------------------------------------------------------------
    for tier_idx, (z_root, n_tier, len_back, z_kick, flare_out, hw_t, th_t) in enumerate([
        (1.744, 8, 0.092, +0.018, 0.003, 0.0290, 0.0110),  # Wide overlapping upper-occipital flowing ribbons!
        (1.686, 6, 0.080, +0.006, 0.003, 0.0285, 0.0108),  # Wide layered mid-occipital swept strands (zero root gaps!)
    ]):
        for k in range(n_tier):
            u_t = (k + 0.5) / n_tier
            phi = -0.06 + (math.pi + 0.12) * u_t
            x_sgn = 1.0 if math.cos(phi) >= 0 else -1.0
            theta_abs = math.atan2(math.sin(phi), abs(math.cos(phi)))
            p_base, n_rad = skull_pt(x_sgn, theta_abs, z_root, offset=0.014)
            jitter = 0.005 * math.sin(tier_idx * 3.1 + k * 2.3)
            tang_back = Vector((math.cos(phi) * 0.12, 0.99 + 0.02 * math.sin(phi), 0.08 + jitter)).normalized()
            tip_flow = Vector((math.cos(phi) * 0.16, 0.96, (z_kick / max(0.05, len_back)) + 0.10 + jitter)).normalized()
            p0 = p_base - n_rad * 0.008
            p1 = p_base + tang_back * (len_back * 0.34) + n_rad * 0.004
            p2 = p_base + tang_back * (len_back * 0.68) + Vector((0.0, 0.0, z_kick * 0.45)) + n_rad * (0.004 + flare_out * 0.5)
            p3 = p_base + tip_flow * len_back + n_rad * flare_out + Vector((0.0, 0.008, z_kick + jitter))
            add_anime_hair_lock(p0, p1, p2, p3, hw_t, th_t)
            lock_count += 1

    # -------------------------------------------------------------------------
    # ZONE E: 10 Wide Cohesive Tapered Lower-Occiput & Nape Locks hugging back of neck cleanly!
    # -------------------------------------------------------------------------
    for tier_idx, (z_root, n_nape, drop_z, kick_y, hw_n) in enumerate([
        (1.632, 5, 0.032, 0.052, 0.0265),
        (1.596, 5, 0.028, 0.036, 0.0235),
    ]):
        for k in range(n_nape):
            u_n = (k + 0.5) / n_nape
            phi = 0.28 + (math.pi - 0.56) * u_n
            x_sgn = 1.0 if math.cos(phi) >= 0 else -1.0
            theta_abs = math.atan2(math.sin(phi), abs(math.cos(phi)))
            p_base, n_rad = skull_pt(x_sgn, theta_abs, z_root, offset=0.011)
            jit = 0.004 * math.cos(tier_idx * 4.1 + k * 2.7)
            out_xy = Vector((math.cos(phi) * 0.26, max(0.68, math.sin(phi)), 0.0)).normalized()
            p0 = p_base - n_rad * 0.005
            p1 = p_base + out_xy * (kick_y * 0.38) + Vector((0.0, 0.0, -drop_z * 0.28))
            p2 = p_base + out_xy * (kick_y * 0.76) + Vector((0.0, 0.0, -drop_z * 0.62 + jit))
            p3 = p_base + out_xy * (kick_y * 1.08) + Vector((0.0, 0.006, -drop_z + jit))
            add_anime_hair_lock(p0, p1, p2, p3, hw_n, 0.0096)
            lock_count += 1

    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    bm_sp.verts.ensure_lookup_table()
    ow_sp_list = [ow_sp.get(v, 0.5) for v in bm_sp.verts]

    sp_mesh = bpy.data.meshes.new("Gear_Hair_Spikes_Hero_Mesh")
    bm_sp.to_mesh(sp_mesh)
    bm_sp.free()
    set_smooth_shading(sp_mesh)

    obj_sp = bpy.data.objects.new("Gear_Hair_Spikes_Hero", sp_mesh)
    link_to_collection(obj_sp, col_sub)
    obj_sp.data.materials.append(mat_hair)
    ensure_all_deform_vgroups(obj_sp, DEFORM_BONES)
    obj_sp.vertex_groups["Head"].add(list(range(len(sp_mesh.vertices))), 1.0, "REPLACE")
    vg_h_out = obj_sp.vertex_groups.new(name="Outline_Weight")
    for idx_v, ow_v in enumerate(ow_sp_list):
        vg_h_out.add([idx_v], ow_v, "REPLACE")

    hsm_arm = obj_sp.modifiers.new("Armature", "ARMATURE")
    hsm_arm.object = arm_obj
    hsm_arm.use_deform_preserve_volume = True
    hsm_sub = obj_sp.modifiers.new("Subsurf", "SUBSURF")
    hsm_sub.levels = 1
    hsm_sub.render_levels = 1
    add_anime_ink_outline(obj_sp, mat_ink, thickness=0.0012, vgroup="Outline_Weight")

    print(f"[build_gt] Built lush cohesive anime spiky hair with {lock_count} sculpted tapered 3D locks!")
    return obj_cap, obj_sp


# ---------------------------------------------------------------------------
# Build Layered Modular Anime Sportswear & Accessories (02_Sub_Components)
# ---------------------------------------------------------------------------

def build_conformed_singlet(col_sub, arm_obj, mat_jersey, mat_trim, mat_ink, tex_wrinkle):
    """Crisp royal-blue & electric volt-lime anime track singlet with smooth U-scoop neckline,
    flush contoured shoulder straps, clean dark binding trim, dynamic waist folds & ink outline."""
    bm = bmesh.new()
    vert_weights = {}
    wrinkle_weights = {}

    N_HALF = 28
    N_ROWS = 18
    z_hem = 1.018

    def z_top_curve(theta):
        # Smooth athletic U-scoop neckline & sleek straps rising cleanly over sculpted collarbone/trapezius!
        base = 1.298 + 0.068 * (math.sin(theta) ** 2) + 0.020 * smoothstep(-math.pi / 2.0, math.pi / 2.0, theta)
        front_strap = 0.158 * gauss(theta, -0.84, 0.27)
        back_strap = 0.154 * gauss(theta, 0.84, 0.27)
        return clamp(base + front_strap + back_strap, 1.297, 1.484)

    grid = []
    for ir in range(N_ROWS + 1):
        vf = ir / N_ROWS
        row = []
        for j in range(N_HALF + 1):
            theta = -math.pi / 2.0 + math.pi * (j / N_HALF)
            zt = z_top_curve(theta)
            z = z_hem + (zt - z_hem) * vf
            strap_clear = 0.0085 * smoothstep(1.36, 1.45, z)
            hem_flare = 0.0048 + strap_clear + 0.0064 * (1.0 - smoothstep(1.018, 1.28, z))
            fold_env = smoothstep(1.024, 1.08, z) * (1.0 - smoothstep(1.18, 1.28, z)) * math.sin(math.pi * (j / N_HALF))
            tension_fold = 0.0028 * math.sin(26.0 * z + 4.5 * theta) * fold_env
            p = torso_column_point(z, theta)
            p_t = torso_column_point(z, min(math.pi / 2.0, theta + 0.03))
            p_m = torso_column_point(z, max(-math.pi / 2.0, theta - 0.03))
            p_u = torso_column_point(min(1.488, z + 0.015), theta)
            p_d = torso_column_point(max(0.95, z - 0.015), theta)
            nrm = (p_t - p_m).normalized().cross((p_u - p_d).normalized())
            if nrm.length > 1e-6:
                nrm.normalize()
                if nrm.dot(Vector((p.x, p.y, 0.0))) < 0:
                    nrm = -nrm
            else:
                nrm = Vector((math.cos(theta), math.sin(theta), 0.0))

            co = p + nrm * (hem_flare + tension_fold)
            if j == 0 or j == N_HALF:
                co.x = 0.0
            v = bm.verts.new(co)
            vert_weights[v] = compute_torso_weights(p)
            ww = smoothstep(1.026, 1.075, z) * (1.0 - smoothstep(1.22, 1.32, z)) * math.sin(math.pi * (j / N_HALF))
            wrinkle_weights[v] = ww
            row.append((v, theta, nrm))
        grid.append(row)

    for ir in range(N_ROWS):
        for j in range(N_HALF):
            bm.faces.new((grid[ir][j][0], grid[ir][j + 1][0], grid[ir + 1][j + 1][0], grid[ir + 1][j][0]))

    # Smoothly bridge front shoulder strap cleanly OVER the curved trapezius/shoulder ridge (ZERO skin poke-through!)
    top_row = grid[-1]
    front_s = [j for j in range(N_HALF + 1) if -1.08 <= top_row[j][1] <= -0.60]
    back_s = [j for j in range(N_HALF + 1) if 0.60 <= top_row[j][1] <= 1.08]
    n_bridge = min(len(front_s), len(back_s))
    if n_bridge >= 2:
        f_verts = [top_row[front_s[i]][0] for i in range(n_bridge)]
        b_verts = [top_row[back_s[n_bridge - 1 - i]][0] for i in range(n_bridge)]
        mid_a, mid_b = [], []
        for i in range(n_bridge):
            u_str = i / max(1, n_bridge - 1)  # 0=inner neck side, 1=outer shoulder edge
            # Natural downward athletic shoulder slope clearing muscular trapezius & deltoid cleanly!
            z_arch = 1.504 - 0.024 * u_str
            for frac, lst in ((0.35, mid_a), (0.65, mid_b)):
                co = f_verts[i].co.lerp(b_verts[i].co, frac)
                co.z = max(co.z + 0.010, z_arch)
                co.x = clamp(co.x, 0.084, 0.148)
                vm = bm.verts.new(co)
                vert_weights[vm] = compute_torso_weights(co)
                wrinkle_weights[vm] = 0.0
                lst.append(vm)
        for i in range(n_bridge - 1):
            bm.faces.new((f_verts[i], f_verts[i + 1], mid_a[i + 1], mid_a[i]))
            bm.faces.new((mid_a[i], mid_a[i + 1], mid_b[i + 1], mid_b[i]))
            bm.faces.new((mid_b[i], mid_b[i + 1], b_verts[i + 1], b_verts[i]))

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for loop in f.loops:
            pco = loop.vert.co
            u_val = clamp(abs(pco.x) / 0.184, 0.0, 1.0)
            v_val = clamp((pco.z - 1.018) / 0.486, 0.0, 1.0)
            loop[uv_layer].uv = (u_val, v_val)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    w_list = [vert_weights[v] for v in bm.verts]
    wr_list = [wrinkle_weights[v] for v in bm.verts]

    # --- Sleek Clean Collar, Armhole & Hem Piping (Gear_Singlet_Trim) ---
    bm_tr = bmesh.new()
    tr_weights = {}

    def add_trim_band(row_a, row_b, j_indices, rad_out=0.0018, shrink_frac=0.52):
        va_list, vb_list = [], []
        for j in j_indices:
            p_top = row_b[j][0].co + row_b[j][2] * rad_out
            p_bot = row_b[j][0].co.lerp(row_a[j][0].co, shrink_frac) + row_a[j][2] * rad_out
            if j == 0 or j == N_HALF:
                p_top.x = 0.0
                p_bot.x = 0.0
            va = bm_tr.verts.new(p_bot)
            vb = bm_tr.verts.new(p_top)
            tr_weights[va] = compute_torso_weights(p_bot)
            tr_weights[vb] = compute_torso_weights(p_top)
            va_list.append(va)
            vb_list.append(vb)
        for k in range(len(va_list) - 1):
            bm_tr.faces.new((va_list[k], va_list[k + 1], vb_list[k + 1], vb_list[k]))

    # Slim crisp waist hem binding
    add_trim_band(grid[1], grid[0], list(range(N_HALF + 1)), rad_out=0.0016, shrink_frac=0.45)
    # Slim crisp smooth U-scoop neckline & armhole dark piping terminating flush into straps!
    collar_js = [j for j in range(N_HALF + 1) if top_row[j][1] <= -1.10 or abs(top_row[j][1]) <= 0.56 or top_row[j][1] >= 1.10]
    runs, cur_run = [], []
    for j in collar_js:
        if not cur_run or j == cur_run[-1] + 1:
            cur_run.append(j)
        else:
            runs.append(cur_run)
            cur_run = [j]
    if cur_run:
        runs.append(cur_run)
    for run in runs:
        if len(run) >= 2:
            add_trim_band(grid[-2], grid[-1], run, rad_out=0.0020, shrink_frac=0.38)

    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    bm_tr.verts.ensure_lookup_table()
    tr_wl = [tr_weights[v] for v in bm_tr.verts]
    tr_mesh = bpy.data.meshes.new("Gear_Singlet_Trim_Mesh")
    bm_tr.to_mesh(tr_mesh)
    bm_tr.free()
    set_smooth_shading(tr_mesh)

    trim_obj = bpy.data.objects.new("Gear_Singlet_Trim", tr_mesh)
    link_to_collection(trim_obj, col_sub)
    trim_obj.data.materials.append(mat_trim)
    ensure_all_deform_vgroups(trim_obj, DEFORM_BONES)
    for idx, wd in enumerate(tr_wl):
        assign_weights_dict(trim_obj, idx, wd)
    tm_mir = trim_obj.modifiers.new("Mirror", "MIRROR")
    tm_mir.use_axis = (True, False, False)
    tm_mir.use_clip = True
    tm_mir.use_mirror_merge = True
    tm_mir.use_mirror_vertex_groups = True
    tm_sol = trim_obj.modifiers.new("Solidify", "SOLIDIFY")
    tm_sol.thickness = 0.0028
    tm_sol.offset = 1.0
    tm_bev = trim_obj.modifiers.new("Bevel", "BEVEL")
    tm_bev.width = 0.0010
    tm_bev.segments = 2
    tm_arm = trim_obj.modifiers.new("Armature", "ARMATURE")
    tm_arm.object = arm_obj
    tm_arm.use_deform_preserve_volume = True

    mesh = bpy.data.meshes.new("Gear_Race_Singlet_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh)

    obj = bpy.data.objects.new("Gear_Race_Singlet", mesh)
    link_to_collection(obj, col_sub)
    obj.data.materials.append(mat_jersey)

    ensure_all_deform_vgroups(obj, DEFORM_BONES)
    vg_wr = obj.vertex_groups.new(name="Cloth_Wrinkle_Mask")
    for idx, wd in enumerate(w_list):
        assign_weights_dict(obj, idx, wd)
        if wr_list[idx] > 1e-4:
            vg_wr.add([idx], wr_list[idx], "REPLACE")

    m_mir = obj.modifiers.new("Mirror", "MIRROR")
    m_mir.use_axis = (True, False, False)
    m_mir.use_clip = True
    m_mir.use_mirror_merge = True
    m_mir.use_mirror_vertex_groups = True

    m_disp = obj.modifiers.new("Displace_Wrinkles", "DISPLACE")
    m_disp.texture = tex_wrinkle
    m_disp.texture_coords = "OBJECT"
    m_disp.vertex_group = "Cloth_Wrinkle_Mask"
    m_disp.strength = 0.0034
    m_disp.mid_level = 0.15

    m_sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.0026
    m_sol.offset = 1.0

    m_arm = obj.modifiers.new("Armature", "ARMATURE")
    m_arm.object = arm_obj
    m_arm.use_deform_preserve_volume = True

    m_sub = obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 2

    add_anime_ink_outline(obj, mat_ink, thickness=0.0014)
    return obj, trim_obj


def build_race_bib_and_pins(col_sub, arm_obj, mat_bib, mat_metal):
    """Crisp white pinned chest racing bib #4541 with 4 silver safety pins matching reference sheet."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    vert_weights = {}

    nx, nz = 12, 8
    z_min, z_max = 1.136, 1.282
    th_span = 0.58
    grid = []
    for iz in range(nz + 1):
        vf = iz / nz
        z = z_min + (z_max - z_min) * vf
        row = []
        for ix in range(nx + 1):
            uf = ix / nx
            s_x = 2.0 * uf - 1.0
            th_abs = -math.pi / 2.0 + abs(s_x) * th_span
            p = torso_column_point(z, th_abs)
            px = p.x if s_x >= 0 else -p.x
            co = Vector((px * 1.032, p.y - 0.0148, z))
            v = bm.verts.new(co)
            vert_weights[v] = compute_torso_weights(Vector((0.0, p.y, z)))
            row.append((v, uf, vf))
        grid.append(row)

    for iz in range(nz):
        for ix in range(nx):
            v00, u00, w00 = grid[iz][ix]
            v10, u10, w10 = grid[iz][ix + 1]
            v11, u11, w11 = grid[iz + 1][ix + 1]
            v01, u01, w01 = grid[iz + 1][ix]
            f = bm.faces.new((v00, v10, v11, v01))
            for loop, uv in zip(f.loops, [(u00, w00), (u10, w10), (u11, w11), (u01, w01)]):
                loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    w_list = [vert_weights[v] for v in bm.verts]

    mesh = bpy.data.meshes.new("Gear_Race_Bib_4541_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh)

    bib_obj = bpy.data.objects.new("Gear_Race_Bib_4541", mesh)
    link_to_collection(bib_obj, col_sub)
    bib_obj.data.materials.append(mat_bib)
    ensure_all_deform_vgroups(bib_obj, DEFORM_BONES)
    for idx, wd in enumerate(w_list):
        assign_weights_dict(bib_obj, idx, wd)

    m_sol = bib_obj.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.0014
    m_sol.offset = 1.0
    m_arm = bib_obj.modifiers.new("Armature", "ARMATURE")
    m_arm.object = arm_obj
    m_arm.use_deform_preserve_volume = True
    m_sub = bib_obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 2

    # 4 Silver Metallic Corner Safety-Pin Clips (Gear_Bib_Pins)
    bm_pin = bmesh.new()
    pin_weights = {}
    for z_pin in (z_min + 0.012, z_max - 0.012):
        p = torso_column_point(z_pin, -math.pi / 2.0 + 0.87 * th_span)
        co_pin = Vector((p.x * 1.032, p.y - 0.0170, z_pin))
        res = bmesh.ops.create_cube(
            bm_pin, size=1.0,
            matrix=Matrix.Translation(co_pin) @ Matrix.Diagonal((0.0095, 0.0030, 0.0030, 1.0))
        )
        wp = compute_torso_weights(Vector((0.0, p.y, z_pin)))
        for v in res["verts"]:
            pin_weights[v] = wp

    bm_pin.verts.ensure_lookup_table()
    pw_list = [pin_weights[v] for v in bm_pin.verts]
    pin_mesh = bpy.data.meshes.new("Gear_Bib_Pins_Mesh")
    bm_pin.to_mesh(pin_mesh)
    bm_pin.free()
    set_smooth_shading(pin_mesh)

    pin_obj = bpy.data.objects.new("Gear_Bib_Pins", pin_mesh)
    link_to_collection(pin_obj, col_sub)
    pin_obj.data.materials.append(mat_metal)
    ensure_all_deform_vgroups(pin_obj, DEFORM_BONES)
    for idx, wd in enumerate(pw_list):
        assign_weights_dict(pin_obj, idx, wd)

    pm_mir = pin_obj.modifiers.new("Mirror", "MIRROR")
    pm_mir.use_axis = (True, False, False)
    pm_mir.use_mirror_vertex_groups = True
    pm_arm = pin_obj.modifiers.new("Armature", "ARMATURE")
    pm_arm.object = arm_obj
    pm_arm.use_deform_preserve_volume = True
    pm_bev = pin_obj.modifiers.new("Bevel", "BEVEL")
    pm_bev.width = 0.0008
    pm_bev.segments = 2

    return bib_obj, pin_obj


def build_compression_shorts(col_sub, arm_obj, mat_spandex, mat_waistband, mat_ink, tex_wrinkle, body_obj=None):
    """Matte charcoal-slate compression half-tights with bold electric volt-lime side stripe,
    matched body weights & generous front-groin/thigh clearance (ZERO Frame 16 clipping!)."""
    bm = bmesh.new()
    vert_weights = {}
    wrinkle_weights = {}

    N_HALF = 12
    z_pelv = [0.885, 0.922, 0.965, 1.012, 1.050]
    pelv_rings = []
    body_hip0_coords = []
    for r_i, z in enumerate(z_pelv):
        ring = []
        pelv_off = 0.0115 if r_i <= 1 else (0.0095 if r_i == 2 else 0.0085)
        for j in range(N_HALF + 1):
            u_j = j / N_HALF
            u_warp = 0.65 * u_j + 0.35 * (u_j * u_j)
            theta = -math.pi / 2.0 + math.pi * u_warp
            p = torso_column_point(z, theta)
            if r_i == 0:
                body_hip0_coords.append(p.copy())
            radial = Vector((p.x, p.y - 0.004, 0.0))
            nrm = radial.normalized() if radial.length > 1e-6 else Vector((math.cos(theta), math.sin(theta), 0.0))
            co = p + nrm * pelv_off
            # Extra front-groin forward drape at hip-flexion fold (z=0.885..0.922) -> zero Frame 16 skin poke!
            if r_i <= 1:
                front_w = max(0.0, -math.sin(theta))
                co.y -= (0.0065 if r_i == 0 else 0.0035) * (front_w ** 1.4)
            if j == 0 or j == N_HALF:
                co.x = 0.0
            v = bm.verts.new(co)
            vert_weights[v] = compute_torso_weights(p)
            wrinkle_weights[v] = smoothstep(0.89, 0.95, z) * (1.0 - smoothstep(0.99, 1.04, z)) * 0.40
            ring.append(v)
        pelv_rings.append(ring)

    for r in range(len(pelv_rings) - 1):
        for j in range(N_HALF):
            bm.faces.new((pelv_rings[r][j], pelv_rings[r][j + 1], pelv_rings[r + 1][j + 1], pelv_rings[r + 1][j]))

    # Crotch seam drops 12mm below body crotch (0.032 vs 0.020) and shares exact body crotch weights!
    p_front0 = pelv_rings[0][0].co
    p_back0 = pelv_rings[0][12].co
    pb_front0 = body_hip0_coords[0]
    pb_back0 = body_hip0_coords[12]
    c_verts = []
    body_crotch_coords = []
    for frac in (0.75, 0.50, 0.25):
        yc = p_front0.y + (p_back0.y - p_front0.y) * frac
        zc = Z_CROTCH - 0.032 * math.sin(math.pi * frac)
        co = Vector((0.0, yc, zc))
        yb = pb_front0.y + (pb_back0.y - pb_front0.y) * frac
        zb = Z_CROTCH - 0.020 * math.sin(math.pi * frac)
        p_body_c = Vector((0.0, yb, zb))
        body_crotch_coords.append(p_body_c)
        v = bm.verts.new(co)
        # Midline crotch (x=0) MUST be 100% Pelvis matching Body_Sprinter_Base for symmetric L/R hip flexion!
        vert_weights[v] = {"Pelvis": 1.0}
        wrinkle_weights[v] = 0.0
        c_verts.append(v)

    hip_loop = list(pelv_rings[0]) + c_verts
    body_hip_loop_coords = body_hip0_coords + body_crotch_coords
    hip_c_xy = Vector((HIP_X, 0.004))
    # Use the EXACT SAME angular sampling as Body_Sprinter_Base leg_angles so rings stay 100% locked!
    leg_angles = [math.atan2(p.y - hip_c_xy.y, p.x - hip_c_xy.x) for p in body_hip_loop_coords]

    # Exact body thigh dimensions paired with generous +7.5..10.5mm radial clearance (+ matching quad contour multipliers!)
    thigh_stations = [
        # (z,     cx,    cy,    b_rxl, b_rxm, b_ryf, b_ryb, clear, tag)
        (0.848, 0.090,  0.004, 0.081, 0.079, 0.089, 0.097, 0.0105, "hip_trans"),
        (0.798, 0.091,  0.000, 0.080, 0.076, 0.088, 0.091, 0.0085, "upper_thigh"),
        (0.732, 0.091, -0.005, 0.077, 0.073, 0.086, 0.083, 0.0072, "mid_thigh"),
        (0.680, 0.090, -0.008, 0.072, 0.068, 0.080, 0.076, 0.0070, "lower_mid"),
        (0.638, 0.090, -0.010, 0.067, 0.064, 0.075, 0.070, 0.0070, "hem"),
    ]
    prev_l = hip_loop
    for idx_s, (z, cx, cy, b_rxl, b_rxm, b_ryf, b_ryb, clr, tag) in enumerate(thigh_stations):
        cur_l = []
        for i in range(16):
            ang = leg_angles[i]
            ca, sa = math.cos(ang), math.sin(ang)
            b_rx = b_rxl if ca >= 0 else b_rxm
            b_ry = b_ryf if sa <= 0 else b_ryb
            s_rx = b_rx + clr
            s_ry = b_ry + clr
            if tag == "mid_thigh":
                if ca > 0.20:
                    mult = 1.0 + 0.18 * ca
                    b_rx *= mult
                    s_rx *= mult
                if sa < -0.45:
                    mult = 1.0 + 0.15 * (-sa)
                    b_ry *= mult
                    s_ry *= mult
                if sa > 0.55:
                    mult = 1.0 + 0.09 * sa
                    b_ry *= mult
                    s_ry *= mult
            p_body_ref = Vector((max(0.006, cx + b_rx * ca), cy + b_ry * sa, z))
            co = Vector((max(0.0022, cx + s_rx * ca), cy + s_ry * sa, z))
            if tag == "hip_trans":
                p_body_ref = body_hip_loop_coords[i].lerp(p_body_ref, 0.72)
                co = hip_loop[i].co.lerp(co, 0.72)
                if i in (0, 12, 13, 14, 15):
                    p_body_ref.x = max(0.008, p_body_ref.x)
                    co.x = max(0.0022, co.x)
                # Extra front-groin drape clearance matching the hip-flexion fold!
                if sa < -0.15 and ca < 0.25:
                    co.y -= 0.0045 * (-sa)
            v = bm.verts.new(co)
            # Lock vertex skinning weights 100% to the underlying body surface coordinate!
            vert_weights[v] = compute_leg_weights(p_body_ref)
            wrinkle_weights[v] = 0.35 if idx_s in (0, 1) else 0.10
            cur_l.append(v)
        for i in range(16):
            inext = (i + 1) % 16
            bm.faces.new((prev_l[i], cur_l[i], cur_l[inext], prev_l[inext]))
        prev_l = cur_l

    uv_sh = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for loop in f.loops:
            pco = loop.vert.co
            u_val = clamp(abs(pco.x) / 0.175, 0.0, 1.0)
            v_val = clamp((pco.y + 0.11) / 0.22, 0.0, 1.0)
            loop[uv_sh].uv = (u_val, v_val)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    w_list = [vert_weights[v] for v in bm.verts]
    wr_list = [wrinkle_weights[v] for v in bm.verts]

    mesh = bpy.data.meshes.new("Gear_Compression_Shorts_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh)

    shorts_obj = bpy.data.objects.new("Gear_Compression_Shorts", mesh)
    link_to_collection(shorts_obj, col_sub)
    shorts_obj.data.materials.append(mat_spandex)
    ensure_all_deform_vgroups(shorts_obj, DEFORM_BONES)
    vg_wr = shorts_obj.vertex_groups.new(name="Shorts_Wrinkle_Mask")
    for idx, wd in enumerate(w_list):
        assign_weights_dict(shorts_obj, idx, wd)
        if wr_list[idx] > 1e-4:
            vg_wr.add([idx], wr_list[idx], "REPLACE")

    sm_mir = shorts_obj.modifiers.new("Mirror", "MIRROR")
    sm_mir.use_axis = (True, False, False)
    sm_mir.use_clip = True
    sm_mir.use_mirror_merge = True
    sm_mir.merge_threshold = 0.001
    sm_mir.use_mirror_vertex_groups = True

    # Outward-only subtle flex displacement (mid_level=0.0 -> NEVER displaces cloth inward into skin!)
    sm_disp = shorts_obj.modifiers.new("Displace_Flex", "DISPLACE")
    sm_disp.texture = tex_wrinkle
    sm_disp.texture_coords = "OBJECT"
    sm_disp.vertex_group = "Shorts_Wrinkle_Mask"
    sm_disp.strength = 0.0024
    sm_disp.mid_level = 0.0

    sm_sol = shorts_obj.modifiers.new("Solidify", "SOLIDIFY")
    sm_sol.thickness = 0.0028
    sm_sol.offset = 1.0

    sm_arm = shorts_obj.modifiers.new("Armature", "ARMATURE")
    sm_arm.object = arm_obj
    sm_arm.use_deform_preserve_volume = True

    sm_sub = shorts_obj.modifiers.new("Subsurf", "SUBSURF")
    sm_sub.levels = 1
    sm_sub.render_levels = 2

    add_anime_ink_outline(shorts_obj, mat_ink, thickness=0.0014)

    # Matching Matte Charcoal Mid-Thigh Hem Cuffs (Gear_Shorts_HemCuffs)
    bm_hc = bmesh.new()
    hc_rings = []
    for z_c, rx_l, rx_m, ry_f, ry_b in [
        (0.632, 0.075, 0.072, 0.083, 0.078),
        (0.644, 0.076, 0.073, 0.084, 0.079),
        (0.656, 0.077, 0.074, 0.086, 0.081),
    ]:
        ring = []
        for i in range(16):
            ang = leg_angles[i]
            ca, sa = math.cos(ang), math.sin(ang)
            rx = rx_l if ca >= 0 else rx_m
            ry = ry_f if sa <= 0 else ry_b
            ring.append(bm_hc.verts.new(Vector((max(0.003, 0.090 + rx * ca), -0.010 + ry * sa, z_c))))
        hc_rings.append(ring)
    for r in range(2):
        for i in range(16):
            inext = (i + 1) % 16
            bm_hc.faces.new((hc_rings[r][i], hc_rings[r][inext], hc_rings[r + 1][inext], hc_rings[r + 1][i]))
    bmesh.ops.recalc_face_normals(bm_hc, faces=bm_hc.faces)
    hc_mesh = bpy.data.meshes.new("Gear_Shorts_HemCuffs_Mesh")
    bm_hc.to_mesh(hc_mesh)
    bm_hc.free()
    set_smooth_shading(hc_mesh)

    hc_obj = bpy.data.objects.new("Gear_Shorts_HemCuffs", hc_mesh)
    link_to_collection(hc_obj, col_sub)
    hc_obj.data.materials.append(mat_waistband)
    ensure_all_deform_vgroups(hc_obj, DEFORM_BONES)
    hc_obj.vertex_groups["Thigh_L"].add(list(range(len(hc_mesh.vertices))), 1.0, "REPLACE")
    hcm_mir = hc_obj.modifiers.new("Mirror", "MIRROR")
    hcm_mir.use_axis = (True, False, False)
    hcm_mir.use_mirror_vertex_groups = True
    hcm_sol = hc_obj.modifiers.new("Solidify", "SOLIDIFY")
    hcm_sol.thickness = 0.0030
    hcm_sol.offset = 1.0
    hcm_bev = hc_obj.modifiers.new("Bevel", "BEVEL")
    hcm_bev.width = 0.0010
    hcm_bev.segments = 2
    hcm_arm = hc_obj.modifiers.new("Armature", "ARMATURE")
    hcm_arm.object = arm_obj
    hcm_arm.use_deform_preserve_volume = True

    # Matte Charcoal Elastic Waistband (Gear_Shorts_Waistband)
    bm_wb = bmesh.new()
    wb_weights = {}
    wb_rings = []
    for z in (1.030, 1.048, 1.066):
        row = []
        for j in range(17):
            theta = -math.pi / 2.0 + math.pi * (j / 16.0)
            p = torso_column_point(z, theta)
            rad = Vector((p.x, p.y, 0.0)).normalized()
            co = p + rad * 0.0080
            if j == 0 or j == 16:
                co.x = 0.0
            v = bm_wb.verts.new(co)
            wb_weights[v] = compute_torso_weights(p)
            row.append(v)
        wb_rings.append(row)
    for r in range(2):
        for j in range(16):
            bm_wb.faces.new((wb_rings[r][j], wb_rings[r][j + 1], wb_rings[r + 1][j + 1], wb_rings[r + 1][j]))
    bmesh.ops.recalc_face_normals(bm_wb, faces=bm_wb.faces)
    bm_wb.verts.ensure_lookup_table()
    wb_wl = [wb_weights[v] for v in bm_wb.verts]

    wb_mesh = bpy.data.meshes.new("Gear_Shorts_Waistband_Mesh")
    bm_wb.to_mesh(wb_mesh)
    bm_wb.free()
    set_smooth_shading(wb_mesh)

    wb_obj = bpy.data.objects.new("Gear_Shorts_Waistband", wb_mesh)
    link_to_collection(wb_obj, col_sub)
    wb_obj.data.materials.append(mat_waistband)
    ensure_all_deform_vgroups(wb_obj, DEFORM_BONES)
    for idx, wd in enumerate(wb_wl):
        assign_weights_dict(wb_obj, idx, wd)

    wbm_mir = wb_obj.modifiers.new("Mirror", "MIRROR")
    wbm_mir.use_axis = (True, False, False)
    wbm_mir.use_clip = True
    wbm_mir.use_mirror_merge = True
    wbm_mir.use_mirror_vertex_groups = True
    wbm_sol = wb_obj.modifiers.new("Solidify", "SOLIDIFY")
    wbm_sol.thickness = 0.0028
    wbm_sol.offset = 1.0
    wbm_arm = wb_obj.modifiers.new("Armature", "ARMATURE")
    wbm_arm.object = arm_obj
    wbm_arm.use_deform_preserve_volume = True
    wbm_bev = wb_obj.modifiers.new("Bevel", "BEVEL")
    wbm_bev.width = 0.0010
    wbm_bev.segments = 2

    return shorts_obj, wb_obj, hc_obj


def build_sprint_shoes(col_sub, arm_obj, mat_upper, mat_carbon, mat_heel, mat_laces, mat_stripes, mat_metal, mat_ink):
    """
    Vibrant Electric Volt-Lime Track Spikes with Royal-Blue Dynamic Side Swoosh & Heel Accent,
    Off-White Criss-Cross Laces, Matte Dark Carbon Plate & 7 Metallic Spikes per Shoe!
    Matches anime_sprinter_ref_4541_1798586938778.jpg!
    """
    def shoe_weights(co):
        t_toe = 1.0 - smoothstep(-0.132, -0.092, co.y)
        return {"Foot_L": 1.0 - t_toe, "Toe_L": t_toe}

    # --- 1. Vibrant Volt-Lime Sculpted Sprint Upper ---
    bm_u = bmesh.new()
    u_weights = {}
    sections = [
        ( 0.068, 0.022, 0.088, 0.031, 0.030, 0.0),
        ( 0.042, 0.018, 0.090, 0.039, 0.038, 0.55),
        ( 0.006, 0.017, 0.072, 0.040, 0.039, 0.85),
        (-0.035, 0.016, 0.084, 0.038, 0.036, 0.45),
        (-0.082, 0.015, 0.076, 0.043, 0.041, 0.0),
        (-0.130, 0.016, 0.064, 0.045, 0.043, 0.0),
        (-0.174, 0.022, 0.055, 0.038, 0.037, 0.0),
        (-0.204, 0.030, 0.047, 0.024, 0.024, 0.0),
    ]
    N_SH = 16
    u_rings = []
    for y_s, zb, zt, hwl, hwm, col_open in sections:
        ring = []
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        for i in range(N_SH):
            ang = -math.pi / 2.0 + 2.0 * math.pi * (i / N_SH)
            ca, sa = math.cos(ang), math.sin(ang)
            hw = hwl if ca >= 0 else hwm
            if sa < 0:
                z_v = zc + hz * sa * 0.92
                x_v = ANKLE_X + hw * ca * (0.94 + 0.06 * (1.0 + sa))
            else:
                z_v = zc + hz * (sa ** 0.88)
                x_v = ANKLE_X + hw * ca * (1.0 - 0.14 * sa)
            co = Vector((x_v, y_s, z_v))
            v = bm_u.verts.new(co)
            u_weights[v] = shoe_weights(co)
            ring.append((v, ang))
        u_rings.append((ring, col_open))

    for r in range(len(u_rings) - 1):
        r0, open0 = u_rings[r]
        r1, open1 = u_rings[r + 1]
        open_max = max(open0, open1)
        for i in range(N_SH):
            inext = (i + 1) % N_SH
            ang_mid = -math.pi / 2.0 + 2.0 * math.pi * ((i + 0.5) / N_SH)
            if open_max > 0.1 and abs(ang_mid - math.pi / 2.0) < open_max:
                continue
            bm_u.faces.new((r0[i][0], r1[i][0], r1[inext][0], r0[inext][0]))

    for is_toe, ring_pair in [(False, u_rings[0][0]), (True, u_rings[-1][0])]:
        verts_r = [p[0] for p in ring_pair]
        tg = [[None] * 5 for _ in range(5)]
        for k in range(5):
            tg[0][k] = verts_r[k]
            tg[k][4] = verts_r[4 + k]
            tg[4][4 - k] = verts_r[8 + k]
            tg[4 - k][0] = verts_r[(12 + k) % 16]
        for rr in range(1, 4):
            for cc in range(1, 4):
                u, v_f = cc / 4.0, rr / 4.0
                pb = (
                    tg[0][cc].co * (1 - v_f) + tg[4][cc].co * v_f
                    + tg[rr][0].co * (1 - u) + tg[rr][4].co * u
                    - (tg[0][0].co * (1 - u) * (1 - v_f) + tg[0][4].co * u * (1 - v_f)
                       + tg[4][0].co * (1 - u) * v_f + tg[4][4].co * u * v_f)
                )
                dome = math.sin(math.pi * u) * math.sin(math.pi * v_f)
                pb.y += (-0.012 if is_toe else 0.010) * dome
                if is_toe:
                    pb.z += 0.004 * dome
                nv = bm_u.verts.new(pb)
                u_weights[nv] = shoe_weights(pb)
                tg[rr][cc] = nv
        for rr in range(4):
            for cc in range(4):
                bm_u.faces.new((tg[rr][cc], tg[rr + 1][cc], tg[rr + 1][cc + 1], tg[rr][cc + 1]))

    bmesh.ops.recalc_face_normals(bm_u, faces=bm_u.faces)
    bm_u.verts.ensure_lookup_table()
    uw_list = [u_weights[v] for v in bm_u.verts]
    mesh_u = bpy.data.meshes.new("Gear_Sprint_Shoes_Upper_Mesh")
    bm_u.to_mesh(mesh_u)
    bm_u.free()
    set_smooth_shading(mesh_u)

    obj_u = bpy.data.objects.new("Gear_Sprint_Shoes_Upper", mesh_u)
    link_to_collection(obj_u, col_sub)
    obj_u.data.materials.append(mat_upper)
    ensure_all_deform_vgroups(obj_u, DEFORM_BONES)
    for idx, wd in enumerate(uw_list):
        assign_weights_dict(obj_u, idx, wd)
    for m_type, m_name in [("MIRROR", "Mirror"), ("SOLIDIFY", "Solidify"), ("ARMATURE", "Armature"), ("SUBSURF", "Subsurf")]:
        mod = obj_u.modifiers.new(m_name, m_type)
        if m_type == "MIRROR":
            mod.use_axis = (True, False, False)
            mod.use_mirror_vertex_groups = True
        elif m_type == "SOLIDIFY":
            mod.thickness = 0.0026
            mod.offset = 1.0
        elif m_type == "ARMATURE":
            mod.object = arm_obj
            mod.use_deform_preserve_volume = True
        elif m_type == "SUBSURF":
            mod.levels = 1
            mod.render_levels = 2
    add_anime_ink_outline(obj_u, mat_ink, thickness=0.0014)

    # --- 2. Dark Carbon-Fiber Outsole Spike Plate (Gear_Sprint_Shoes_CarbonSole) ---
    bm_s = bmesh.new()
    s_weights = {}
    sole_prof = [
        ( 0.070, 0.025, 0.015, 0.032, 0.031),
        ( 0.025, 0.020, 0.011, 0.034, 0.032),
        (-0.035, 0.019, 0.010, 0.029, 0.027),
        (-0.088, 0.018, 0.006, 0.043, 0.041),
        (-0.135, 0.019, 0.005, 0.047, 0.045),
        (-0.178, 0.025, 0.011, 0.040, 0.038),
        (-0.214, 0.037, 0.028, 0.023, 0.022),
    ]
    s_rings = []
    for y_p, zt, zb, hwl, hwm in sole_prof:
        pts = [
            Vector((ANKLE_X - hwm * 0.85, y_p, zb)),
            Vector((ANKLE_X + hwl * 0.85, y_p, zb)),
            Vector((ANKLE_X + hwl,        y_p, 0.5 * (zb + zt))),
            Vector((ANKLE_X + hwl * 0.94, y_p, zt)),
            Vector((ANKLE_X - hwm * 0.94, y_p, zt)),
            Vector((ANKLE_X - hwm,        y_p, 0.5 * (zb + zt))),
        ]
        ring = []
        for co in pts:
            v = bm_s.verts.new(co)
            s_weights[v] = shoe_weights(co)
            ring.append(v)
        s_rings.append(ring)

    for r in range(len(s_rings) - 1):
        for i in range(6):
            inext = (i + 1) % 6
            bm_s.faces.new((s_rings[r][i], s_rings[r + 1][i], s_rings[r + 1][inext], s_rings[r][inext]))
    for r_end in (s_rings[0], s_rings[-1]):
        bm_s.faces.new((r_end[0], r_end[1], r_end[2], r_end[5]))
        bm_s.faces.new((r_end[5], r_end[2], r_end[3], r_end[4]))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    bm_s.verts.ensure_lookup_table()
    sw_list = [s_weights[v] for v in bm_s.verts]

    mesh_s = bpy.data.meshes.new("Gear_Sprint_Shoes_CarbonSole_Mesh")
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    set_smooth_shading(mesh_s)

    obj_s = bpy.data.objects.new("Gear_Sprint_Shoes_CarbonSole", mesh_s)
    link_to_collection(obj_s, col_sub)
    obj_s.data.materials.append(mat_carbon)
    ensure_all_deform_vgroups(obj_s, DEFORM_BONES)
    for idx, wd in enumerate(sw_list):
        assign_weights_dict(obj_s, idx, wd)
    ms_mir = obj_s.modifiers.new("Mirror", "MIRROR")
    ms_mir.use_axis = (True, False, False)
    ms_mir.use_mirror_vertex_groups = True
    ms_arm = obj_s.modifiers.new("Armature", "ARMATURE")
    ms_arm.object = arm_obj
    ms_arm.use_deform_preserve_volume = True
    ms_bev = obj_s.modifiers.new("Bevel", "BEVEL")
    ms_bev.width = 0.0016
    ms_bev.segments = 2
    ms_sub = obj_s.modifiers.new("Subsurf", "SUBSURF")
    ms_sub.levels = 1
    ms_sub.render_levels = 2

    # --- 3. Sleek Royal-Blue Heel Collar Accent (Gear_Sprint_Shoes_HeelCounter) ---
    bm_h = bmesh.new()
    h_rings = []
    for iz, (z_h, rad_s, y_back) in enumerate([(0.022, 1.01, 0.072), (0.044, 1.03, 0.074), (0.068, 1.00, 0.070)]):
        row = []
        for j in range(9):
            ang = 0.15 + (math.pi - 0.30) * (j / 8.0)
            ca, sa = math.cos(ang), math.sin(ang)
            z_mod = z_h - (0.018 * (1.0 - max(0.0, sa)) if iz >= 1 else 0.0)
            row.append(bm_h.verts.new((ANKLE_X + 0.041 * rad_s * ca, 0.032 + (y_back - 0.032) * sa, max(0.020, z_mod))))
        h_rings.append(row)
    for r in range(2):
        for j in range(8):
            bm_h.faces.new((h_rings[r][j], h_rings[r][j + 1], h_rings[r + 1][j + 1], h_rings[r + 1][j]))
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    mesh_h = bpy.data.meshes.new("Gear_Sprint_Shoes_HeelCounter_Mesh")
    bm_h.to_mesh(mesh_h)
    bm_h.free()
    set_smooth_shading(mesh_h)

    obj_h = bpy.data.objects.new("Gear_Sprint_Shoes_HeelCounter", mesh_h)
    link_to_collection(obj_h, col_sub)
    obj_h.data.materials.append(mat_heel)
    ensure_all_deform_vgroups(obj_h, DEFORM_BONES)
    obj_h.vertex_groups["Foot_L"].add(list(range(len(mesh_h.vertices))), 1.0, "REPLACE")
    mh_mir = obj_h.modifiers.new("Mirror", "MIRROR")
    mh_mir.use_axis = (True, False, False)
    mh_mir.use_mirror_vertex_groups = True
    mh_sol = obj_h.modifiers.new("Solidify", "SOLIDIFY")
    mh_sol.thickness = 0.0024
    mh_sol.offset = 1.0
    mh_arm = obj_h.modifiers.new("Armature", "ARMATURE")
    mh_arm.object = arm_obj
    mh_arm.use_deform_preserve_volume = True
    mh_bev = obj_h.modifiers.new("Bevel", "BEVEL")
    mh_bev.width = 0.0009
    mh_bev.segments = 2

    # --- 4. Crisp White Criss-Cross Sprint Laces (Gear_Sprint_Shoes_Laces) ---
    bm_l = bmesh.new()
    l_weights = {}
    for i_lace in range(5):
        y0 = -0.044 - i_lace * 0.017
        y1 = y0 - 0.014
        z0 = 0.084 - i_lace * 0.0042
        z1 = z0 - 0.0036
        for sign in (-1.0, 1.0):
            pts = [
                Vector((ANKLE_X + sign * 0.017, y0, z0 - 0.004)),
                Vector((ANKLE_X, 0.5 * (y0 + y1), 0.5 * (z0 + z1) + 0.0035)),
                Vector((ANKLE_X - sign * 0.017, y1, z1 - 0.004)),
            ]
            rings_lc = []
            for pt in pts:
                ring = []
                for k in range(4):
                    ang = 2.0 * math.pi * (k / 4.0) + math.pi / 4.0
                    co = pt + Vector((0.0, 0.0024 * math.cos(ang), 0.0015 * math.sin(ang)))
                    v = bm_l.verts.new(co)
                    l_weights[v] = shoe_weights(co)
                    ring.append(v)
                rings_lc.append(ring)
            for rr in range(2):
                for k in range(4):
                    kn = (k + 1) % 4
                    bm_l.faces.new((rings_lc[rr][k], rings_lc[rr][kn], rings_lc[rr + 1][kn], rings_lc[rr + 1][k]))
            bm_l.faces.new(tuple(rings_lc[0]))
            bm_l.faces.new(tuple(reversed(rings_lc[2])))
    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
    bm_l.verts.ensure_lookup_table()
    lw_list = [l_weights[v] for v in bm_l.verts]
    mesh_l = bpy.data.meshes.new("Gear_Sprint_Shoes_Laces_Mesh")
    bm_l.to_mesh(mesh_l)
    bm_l.free()
    set_smooth_shading(mesh_l)

    obj_l = bpy.data.objects.new("Gear_Sprint_Shoes_Laces", mesh_l)
    link_to_collection(obj_l, col_sub)
    obj_l.data.materials.append(mat_laces)
    ensure_all_deform_vgroups(obj_l, DEFORM_BONES)
    for idx, wd in enumerate(lw_list):
        assign_weights_dict(obj_l, idx, wd)
    ml_mir = obj_l.modifiers.new("Mirror", "MIRROR")
    ml_mir.use_axis = (True, False, False)
    ml_mir.use_mirror_vertex_groups = True
    ml_arm = obj_l.modifiers.new("Armature", "ARMATURE")
    ml_arm.object = arm_obj
    ml_arm.use_deform_preserve_volume = True
    ml_sub = obj_l.modifiers.new("Subsurf", "SUBSURF")
    ml_sub.levels = 1
    ml_sub.render_levels = 2

    # --- 5. Sleek Royal-Blue Curved Side Speed Swoosh (Gear_Sprint_Shoes_Stripes — matching ref sheet!) ---
    bm_st = bmesh.new()
    st_weights = {}
    for side in (-1.0, 1.0):
        # Curved dynamic racing swoosh sweeping from heel collar down through midfoot toward forefoot!
        swoosh_pts = [
            ( 0.048, 0.058, 0.042, 0.0055),
            ( 0.014, 0.048, 0.044, 0.0075),
            (-0.028, 0.036, 0.044, 0.0092),
            (-0.074, 0.030, 0.046, 0.0080),
            (-0.122, 0.029, 0.047, 0.0052),
            (-0.162, 0.032, 0.041, 0.0024),
        ]
        sw_rings = []
        for y_sw, z_sw, x_rad, h_sw in swoosh_pts:
            x_in = ANKLE_X + side * (x_rad - 0.0025)
            x_out = ANKLE_X + side * (x_rad + 0.0032)
            ring = [
                bm_st.verts.new(Vector((x_in,  y_sw, z_sw - h_sw))),
                bm_st.verts.new(Vector((x_out, y_sw, z_sw - h_sw * 0.72))),
                bm_st.verts.new(Vector((x_out, y_sw, z_sw + h_sw * 0.72))),
                bm_st.verts.new(Vector((x_in,  y_sw, z_sw + h_sw))),
            ]
            for v in ring:
                st_weights[v] = shoe_weights(v.co)
            sw_rings.append(ring)
        for rr in range(len(sw_rings) - 1):
            for k in range(4):
                kn = (k + 1) % 4
                bm_st.faces.new((sw_rings[rr][k], sw_rings[rr][kn], sw_rings[rr + 1][kn], sw_rings[rr + 1][k]))
        bm_st.faces.new(tuple(sw_rings[0]))
        bm_st.faces.new(tuple(reversed(sw_rings[-1])))

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    bm_st.verts.ensure_lookup_table()
    stw_list = [st_weights[v] for v in bm_st.verts]
    mesh_st = bpy.data.meshes.new("Gear_Sprint_Shoes_Stripes_Mesh")
    bm_st.to_mesh(mesh_st)
    bm_st.free()
    set_smooth_shading(mesh_st)

    obj_st = bpy.data.objects.new("Gear_Sprint_Shoes_Stripes", mesh_st)
    link_to_collection(obj_st, col_sub)
    obj_st.data.materials.append(mat_stripes)
    ensure_all_deform_vgroups(obj_st, DEFORM_BONES)
    for idx, wd in enumerate(stw_list):
        assign_weights_dict(obj_st, idx, wd)
    mst_mir = obj_st.modifiers.new("Mirror", "MIRROR")
    mst_mir.use_axis = (True, False, False)
    mst_mir.use_mirror_vertex_groups = True
    mst_arm = obj_st.modifiers.new("Armature", "ARMATURE")
    mst_arm.object = arm_obj
    mst_arm.use_deform_preserve_volume = True
    mst_sub = obj_st.modifiers.new("Subsurf", "SUBSURF")
    mst_sub.levels = 1
    mst_sub.render_levels = 2

    # --- 6. 7 Metallic Silver Conical Track Spikes per Shoe ---
    def create_pyramid_spike_mesh(name, base_co):
        bm_sp = bmesh.new()
        r_col, r_base, r_tip = 0.0044, 0.0032, 0.0007
        z0, z1, z2 = base_co.z + 0.002, base_co.z - 0.0015, base_co.z - 0.0080
        rings_sp = []
        for z_l, rad in [(z0, r_col), (z1, r_base), (z2, r_tip)]:
            rings_sp.append([
                bm_sp.verts.new((base_co.x + rad * math.cos(2.0 * math.pi * k / 6.0),
                                 base_co.y + rad * math.sin(2.0 * math.pi * k / 6.0),
                                 z_l))
                for k in range(6)
            ])
        for rr in range(2):
            for k in range(6):
                kn = (k + 1) % 6
                bm_sp.faces.new((rings_sp[rr][k], rings_sp[rr + 1][k], rings_sp[rr + 1][kn], rings_sp[rr][kn]))
        bm_sp.faces.new((rings_sp[0][0], rings_sp[0][1], rings_sp[0][2], rings_sp[0][3]))
        bm_sp.faces.new((rings_sp[0][3], rings_sp[0][4], rings_sp[0][5], rings_sp[0][0]))
        bm_sp.faces.new((rings_sp[2][3], rings_sp[2][2], rings_sp[2][1], rings_sp[2][0]))
        bm_sp.faces.new((rings_sp[2][0], rings_sp[2][5], rings_sp[2][4], rings_sp[2][3]))
        bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
        m = bpy.data.meshes.new(name)
        bm_sp.to_mesh(m)
        bm_sp.free()
        set_smooth_shading(m)
        return m

    spike_objs = []
    for side_tag, sign, toe_bone in [("L", 1.0, "Toe_L"), ("R", -1.0, "Toe_R")]:
        base_pos = Vector((sign * (ANKLE_X - 0.024), -0.095, 0.007))
        m_sp = create_pyramid_spike_mesh(f"Gear_Track_Spikes_{side_tag}_Mesh", base_pos)
        o_sp = bpy.data.objects.new(f"Gear_Track_Spikes_{side_tag}", m_sp)
        link_to_collection(o_sp, col_sub)
        o_sp.data.materials.append(mat_metal)
        ensure_all_deform_vgroups(o_sp, DEFORM_BONES)
        o_sp.vertex_groups[toe_bone].add(list(range(len(m_sp.vertices))), 1.0, "REPLACE")
        a1 = o_sp.modifiers.new("Array_Width", "ARRAY")
        a1.count = 2
        a1.use_relative_offset = False
        a1.use_constant_offset = True
        a1.constant_offset_displace = (sign * 0.048, 0.0, 0.0)
        a2 = o_sp.modifiers.new("Array_Rows", "ARRAY")
        a2.count = 3
        a2.use_relative_offset = False
        a2.use_constant_offset = True
        a2.constant_offset_displace = (0.0, -0.036, 0.0018)
        b_sp = o_sp.modifiers.new("Bevel", "BEVEL")
        b_sp.width = 0.0004
        b_sp.segments = 2
        ar_sp = o_sp.modifiers.new("Armature", "ARMATURE")
        ar_sp.object = arm_obj
        ar_sp.use_deform_preserve_volume = True
        spike_objs.append(o_sp)

    m_tsp = create_pyramid_spike_mesh("Gear_Track_ToeSpike_LR_Mesh", Vector((ANKLE_X, -0.190, 0.017)))
    o_tsp = bpy.data.objects.new("Gear_Track_ToeSpike_LR", m_tsp)
    link_to_collection(o_tsp, col_sub)
    o_tsp.data.materials.append(mat_metal)
    ensure_all_deform_vgroups(o_tsp, DEFORM_BONES)
    o_tsp.vertex_groups["Toe_L"].add(list(range(len(m_tsp.vertices))), 1.0, "REPLACE")
    tm_mir = o_tsp.modifiers.new("Mirror", "MIRROR")
    tm_mir.use_axis = (True, False, False)
    tm_mir.use_mirror_vertex_groups = True
    tm_bev = o_tsp.modifiers.new("Bevel", "BEVEL")
    tm_bev.width = 0.0004
    tm_bev.segments = 2
    tm_arm = o_tsp.modifiers.new("Armature", "ARMATURE")
    tm_arm.object = arm_obj
    tm_arm.use_deform_preserve_volume = True

    return obj_u, obj_s, obj_h, obj_l, obj_st, spike_objs[0], spike_objs[1], o_tsp


def build_wrist_accessories(col_sub, arm_obj, mat_watch_case, mat_screen, mat_strap, mat_terry, mat_ink):
    """
    Build ONLY the exact wrist accessories from anime_sprinter_ref_4541_1798586938778.jpg
    (NO sunglasses! NO headband!):
      - Left-wrist sleek dark GPS Sports Watch (Gear_Watch_Case + Gear_Watch_Strap)
      - Right-wrist vibrant Royal-Blue terrycloth wristband (Gear_Sweatband_R)
    """
    T_fa = (P_WRST_L - P_ELBW_L).normalized()
    ref_front = Vector((0.0, -1.0, 0.0))
    U_w = T_fa.cross(ref_front).normalized()
    V_w = U_w.cross(T_fa).normalized()
    P_WATCH_CENTER = P_ELBW_L.lerp(P_WRST_L, 0.89)
    rot_w = Matrix((T_fa, V_w, U_w)).transposed().to_4x4()

    # 1. Sleek Dark Charcoal GPS Watch Case (Gear_Watch_Case)
    bm_wc = bmesh.new()
    case_offset = P_WATCH_CENTER + U_w * 0.0275
    xf_case = Matrix.Translation(case_offset) @ rot_w
    bmesh.ops.create_cone(
        bm_wc, cap_ends=True, cap_tris=False, segments=24,
        radius1=0.0215, radius2=0.0200, depth=0.0110, matrix=xf_case
    )
    for dy_btn in (-0.007, 0.007):
        xf_btn = Matrix.Translation(case_offset + T_fa * 0.021 + V_w * dy_btn) @ rot_w @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
        bmesh.ops.create_cone(bm_wc, cap_ends=True, cap_tris=False, segments=12, radius1=0.0024, radius2=0.0022, depth=0.0044, matrix=xf_btn)
    for f in bm_wc.faces:
        if f.normal.dot(U_w) > 0.90 and (f.calc_center_median() - case_offset).dot(U_w) > 0.0038:
            f.material_index = 1
        else:
            f.material_index = 0

    mesh_wc = bpy.data.meshes.new("Gear_Watch_Case_Mesh")
    bm_wc.to_mesh(mesh_wc)
    bm_wc.free()
    set_smooth_shading(mesh_wc)

    obj_wc = bpy.data.objects.new("Gear_Watch_Case", mesh_wc)
    link_to_collection(obj_wc, col_sub)
    obj_wc.data.materials.append(mat_watch_case)
    obj_wc.data.materials.append(mat_screen)
    ensure_all_deform_vgroups(obj_wc, DEFORM_BONES)
    obj_wc.vertex_groups["Forearm_L"].add(list(range(len(mesh_wc.vertices))), 1.0, "REPLACE")
    wcm_arm = obj_wc.modifiers.new("Armature", "ARMATURE")
    wcm_arm.object = arm_obj
    wcm_arm.use_deform_preserve_volume = True
    wcm_bev = obj_wc.modifiers.new("Bevel", "BEVEL")
    wcm_bev.width = 0.0012
    wcm_bev.segments = 2
    wcm_sub = obj_wc.modifiers.new("Subsurf", "SUBSURF")
    wcm_sub.levels = 1
    wcm_sub.render_levels = 2

    # 2. Sleek Dark Silicone GPS Watch Strap (Gear_Watch_Strap)
    bm_ws = bmesh.new()
    ws_rings = []
    N_WS = 28
    for dx_s in (-0.010, -0.0035, 0.0035, 0.010):
        ring = []
        for k in range(N_WS):
            ang = 2.0 * math.pi * (k / N_WS)
            co = P_WATCH_CENTER + T_fa * dx_s + V_w * (0.0325 * math.cos(ang)) + U_w * (0.0268 * math.sin(ang))
            ring.append(bm_ws.verts.new(co))
        ws_rings.append(ring)
    for r in range(3):
        for k in range(N_WS):
            kn = (k + 1) % N_WS
            if r == 1 and (k % 2 == 0) and not (5 <= k <= 9):
                continue
            bm_ws.faces.new((ws_rings[r][k], ws_rings[r][kn], ws_rings[r + 1][kn], ws_rings[r + 1][k]))
    bmesh.ops.recalc_face_normals(bm_ws, faces=bm_ws.faces)
    mesh_ws = bpy.data.meshes.new("Gear_Watch_Strap_Mesh")
    bm_ws.to_mesh(mesh_ws)
    bm_ws.free()
    set_smooth_shading(mesh_ws)

    obj_ws = bpy.data.objects.new("Gear_Watch_Strap", mesh_ws)
    link_to_collection(obj_ws, col_sub)
    obj_ws.data.materials.append(mat_strap)
    ensure_all_deform_vgroups(obj_ws, DEFORM_BONES)
    obj_ws.vertex_groups["Forearm_L"].add(list(range(len(mesh_ws.vertices))), 1.0, "REPLACE")
    wsm_sol = obj_ws.modifiers.new("Solidify", "SOLIDIFY")
    wsm_sol.thickness = 0.0028
    wsm_sol.offset = 1.0
    wsm_arm = obj_ws.modifiers.new("Armature", "ARMATURE")
    wsm_arm.object = arm_obj
    wsm_arm.use_deform_preserve_volume = True
    wsm_bev = obj_ws.modifiers.new("Bevel", "BEVEL")
    wsm_bev.width = 0.0007
    wsm_bev.segments = 2

    # 3. Right-Wrist Vibrant Royal-Blue Terrycloth Wristband (Gear_Sweatband_R)
    P_ELBW_R = Vector((-P_ELBW_L.x, P_ELBW_L.y, P_ELBW_L.z))
    P_WRST_R = Vector((-P_WRST_L.x, P_WRST_L.y, P_WRST_L.z))
    T_r = (P_WRST_R - P_ELBW_R).normalized()
    U_r = ref_front.cross(T_r).normalized()
    V_r = T_r.cross(U_r).normalized()
    P_SWB_R = P_ELBW_R.lerp(P_WRST_R, 0.85)

    bm_sw = bmesh.new()
    sw_rings = []
    for dx_s, bulge in [(-0.032, 0.98), (-0.016, 1.05), (0.000, 1.07), (0.016, 1.04), (0.030, 0.97)]:
        ring = []
        for k in range(20):
            ang = 2.0 * math.pi * (k / 20.0)
            co = P_SWB_R + T_r * dx_s + V_r * (0.0332 * bulge * math.cos(ang)) + U_r * (0.0280 * bulge * math.sin(ang))
            ring.append(bm_sw.verts.new(co))
        sw_rings.append(ring)
    for r in range(4):
        for k in range(20):
            kn = (k + 1) % 20
            bm_sw.faces.new((sw_rings[r][k], sw_rings[r][kn], sw_rings[r + 1][kn], sw_rings[r + 1][k]))
    bmesh.ops.recalc_face_normals(bm_sw, faces=bm_sw.faces)
    mesh_sw = bpy.data.meshes.new("Gear_Sweatband_R_Mesh")
    bm_sw.to_mesh(mesh_sw)
    bm_sw.free()
    set_smooth_shading(mesh_sw)

    obj_sw = bpy.data.objects.new("Gear_Sweatband_R", mesh_sw)
    link_to_collection(obj_sw, col_sub)
    obj_sw.data.materials.append(mat_terry)
    ensure_all_deform_vgroups(obj_sw, DEFORM_BONES)
    obj_sw.vertex_groups["Forearm_R"].add(list(range(len(mesh_sw.vertices))), 1.0, "REPLACE")
    swm_sol = obj_sw.modifiers.new("Solidify", "SOLIDIFY")
    swm_sol.thickness = 0.0046
    swm_sol.offset = 1.0
    swm_arm = obj_sw.modifiers.new("Armature", "ARMATURE")
    swm_arm.object = arm_obj
    swm_arm.use_deform_preserve_volume = True
    swm_sub = obj_sw.modifiers.new("Subsurf", "SUBSURF")
    swm_sub.levels = 1
    swm_sub.render_levels = 2
    add_anime_ink_outline(obj_sw, mat_ink, thickness=0.0012)

    return obj_wc, obj_ws, obj_sw


# ---------------------------------------------------------------------------
# World Athletics Competition Starting Block & Tartan Track Lane Strip
# ---------------------------------------------------------------------------

def build_track_and_starting_block(col_sub, mat_tartan, mat_paint, mat_alu, mat_rubber):
    """World Athletics terracotta Mondo/Tartan lane strip + brushed aluminum starting blocks."""
    bm_t = bmesh.new()
    bmesh.ops.create_cube(
        bm_t, size=1.0,
        matrix=Matrix.Translation((0.0, 0.25, -0.030)) @ Matrix.Diagonal((1.48, 4.50, 0.060, 1.0))
    )
    mesh_t = bpy.data.meshes.new("Prop_Track_Lane_Base_Mesh")
    bm_t.to_mesh(mesh_t)
    bm_t.free()
    obj_t = bpy.data.objects.new("Prop_Track_Lane_Base", mesh_t)
    link_to_collection(obj_t, col_sub)
    obj_t.data.materials.append(mat_tartan)
    mt_bev = obj_t.modifiers.new("Bevel", "BEVEL")
    mt_bev.width = 0.008
    mt_bev.segments = 3

    bm_ln = bmesh.new()
    bmesh.ops.create_grid(
        bm_ln, x_segments=1, y_segments=12, size=0.5,
        matrix=Matrix.Translation((0.635, 0.25, 0.0006)) @ Matrix.Diagonal((0.050, 4.46, 1.0, 1.0))
    )
    bmesh.ops.create_grid(
        bm_ln, x_segments=4, y_segments=1, size=0.5,
        matrix=Matrix.Translation((0.305, 0.560, 0.0007)) @ Matrix.Diagonal((0.610, 0.050, 1.0, 1.0))
    )
    mesh_ln = bpy.data.meshes.new("Prop_Track_Lane_Lines_Mesh")
    bm_ln.to_mesh(mesh_ln)
    bm_ln.free()
    obj_ln = bpy.data.objects.new("Prop_Track_Lane_Lines", mesh_ln)
    link_to_collection(obj_ln, col_sub)
    obj_ln.data.materials.append(mat_paint)
    ln_mir = obj_ln.modifiers.new("Mirror", "MIRROR")
    ln_mir.use_axis = (True, False, False)
    ln_mir.use_clip = True
    ln_sol = obj_ln.modifiers.new("Solidify", "SOLIDIFY")
    ln_sol.thickness = 0.0014
    ln_sol.offset = 1.0
    ln_bev = obj_ln.modifiers.new("Bevel", "BEVEL")
    ln_bev.width = 0.0005
    ln_bev.segments = 2

    Y_RAIL_MID = 1.035
    bm_r = bmesh.new()
    bmesh.ops.create_cube(
        bm_r, size=1.0,
        matrix=Matrix.Translation((0.0175, Y_RAIL_MID, 0.006)) @ Matrix.Diagonal((0.035, 0.750, 0.012, 1.0))
    )
    bmesh.ops.create_cube(
        bm_r, size=1.0,
        matrix=Matrix.Translation((0.031, Y_RAIL_MID, 0.018)) @ Matrix.Diagonal((0.008, 0.750, 0.022, 1.0))
    )
    for y_end in (0.680, 1.390):
        bmesh.ops.create_cube(
            bm_r, size=1.0,
            matrix=Matrix.Translation((0.060, y_end, 0.008)) @ Matrix.Diagonal((0.120, 0.042, 0.014, 1.0))
        )
    mesh_r = bpy.data.meshes.new("Prop_StartingBlock_BasePlate_Mesh")
    bm_r.to_mesh(mesh_r)
    bm_r.free()
    obj_r = bpy.data.objects.new("Prop_StartingBlock_BasePlate", mesh_r)
    link_to_collection(obj_r, col_sub)
    obj_r.data.materials.append(mat_alu)
    mr_mir = obj_r.modifiers.new("Mirror", "MIRROR")
    mr_mir.use_axis = (True, False, False)
    mr_mir.use_clip = True
    mr_bev = obj_r.modifiers.new("Bevel", "BEVEL")
    mr_bev.width = 0.0022
    mr_bev.segments = 2

    bm_sl = bmesh.new()
    bmesh.ops.create_cube(
        bm_sl, size=1.0,
        matrix=Matrix.Translation((0.0, 0.720, 0.018)) @ Matrix.Diagonal((0.052, 0.012, 0.010, 1.0))
    )
    mesh_sl = bpy.data.meshes.new("Prop_StartingBlock_GripSlots_Mesh")
    bm_sl.to_mesh(mesh_sl)
    bm_sl.free()
    obj_sl = bpy.data.objects.new("Prop_StartingBlock_GripSlots", mesh_sl)
    link_to_collection(obj_sl, col_sub)
    obj_sl.data.materials.append(mat_alu)
    msl_arr = obj_sl.modifiers.new("Array_Notches", "ARRAY")
    msl_arr.count = 14
    msl_arr.use_relative_offset = False
    msl_arr.use_constant_offset = True
    msl_arr.constant_offset_displace = (0.0, 0.046, 0.0)
    msl_bev = obj_sl.modifiers.new("Bevel", "BEVEL")
    msl_bev.width = 0.0012
    msl_bev.segments = 2

    def build_block_pedal(name_frame, name_tread, x_side, y_pos, angle_deg):
        ang = math.radians(angle_deg)
        tilt = -(math.pi / 2.0 - ang)
        rot_p = Matrix.Rotation(tilt, 4, "X")
        h_plate, w_plate = 0.175, 0.128
        c_face = Vector((x_side, y_pos + 0.5 * h_plate * math.cos(ang), 0.010 + 0.5 * h_plate * math.sin(ang)))

        bm_pf = bmesh.new()
        bmesh.ops.create_cube(
            bm_pf, size=1.0,
            matrix=Matrix.Translation(c_face) @ rot_p @ Matrix.Diagonal((w_plate, 0.014, h_plate, 1.0))
        )
        for dx_g in (-0.042, 0.042):
            p_top = c_face + Vector((dx_g, 0.015, 0.025))
            p_bot = Vector((x_side + dx_g, y_pos + 0.145, 0.012))
            v_str = p_top - p_bot
            mid_s = 0.5 * (p_top + p_bot)
            pitch_s = math.atan2(v_str.y, v_str.z)
            bmesh.ops.create_cube(
                bm_pf, size=1.0,
                matrix=Matrix.Translation(mid_s) @ Matrix.Rotation(-pitch_s, 4, "X") @ Matrix.Diagonal((0.012, 0.018, v_str.length, 1.0))
            )
        bmesh.ops.create_cube(
            bm_pf, size=1.0,
            matrix=Matrix.Translation((x_side * 0.55, y_pos + 0.085, 0.012)) @ Matrix.Diagonal((abs(x_side) + 0.06, 0.165, 0.014, 1.0))
        )
        mesh_pf = bpy.data.meshes.new(f"{name_frame}_Mesh")
        bm_pf.to_mesh(mesh_pf)
        bm_pf.free()
        obj_pf = bpy.data.objects.new(name_frame, mesh_pf)
        link_to_collection(obj_pf, col_sub)
        obj_pf.data.materials.append(mat_alu)
        pf_bev = obj_pf.modifiers.new("Bevel", "BEVEL")
        pf_bev.width = 0.0020
        pf_bev.segments = 2

        bm_pr = bmesh.new()
        n_ribs = 9
        rib_step = (h_plate - 0.022) / n_ribs
        f_nrm = (rot_p @ Vector((0.0, -1.0, 0.0))).normalized()
        f_up = (rot_p @ Vector((0.0, 0.0, 1.0))).normalized()
        p_rib0 = c_face + f_nrm * 0.0095 - f_up * (0.5 * h_plate - 0.018)
        bmesh.ops.create_cube(
            bm_pr, size=1.0,
            matrix=Matrix.Translation(p_rib0) @ rot_p @ Matrix.Diagonal((w_plate - 0.010, 0.0075, 0.011, 1.0))
        )
        mesh_pr = bpy.data.meshes.new(f"{name_tread}_Mesh")
        bm_pr.to_mesh(mesh_pr)
        bm_pr.free()
        obj_pr = bpy.data.objects.new(name_tread, mesh_pr)
        link_to_collection(obj_pr, col_sub)
        obj_pr.data.materials.append(mat_rubber)
        pr_arr = obj_pr.modifiers.new("Array_RubberRibs", "ARRAY")
        pr_arr.count = n_ribs
        pr_arr.use_relative_offset = False
        pr_arr.use_constant_offset = True
        pr_arr.constant_offset_displace = tuple(f_up * rib_step)
        pr_bev = obj_pr.modifiers.new("Bevel", "BEVEL")
        pr_bev.width = 0.0014
        pr_bev.segments = 2
        return obj_pf, obj_pr

    pf_front, pr_front = build_block_pedal(
        "Prop_StartingBlock_Pedal_Front45", "Prop_StartingBlock_RubberPad_Front",
        x_side=+0.112, y_pos=0.80, angle_deg=45.0
    )
    pf_rear, pr_rear = build_block_pedal(
        "Prop_StartingBlock_Pedal_Rear65", "Prop_StartingBlock_RubberPad_Rear",
        x_side=-0.112, y_pos=1.08, angle_deg=65.0
    )
    return obj_t, obj_ln, obj_r, obj_sl, pf_front, pr_front, pf_rear, pr_rear


# ---------------------------------------------------------------------------
# GeometryNodes Procedural Track Markings, Studs & Anchor Cleats (03_Rig_And_Nodes)
# ---------------------------------------------------------------------------

def build_gn_track_markings(col_rig, mat_paint, mat_metal, mat_tartan):
    mesh = bpy.data.meshes.new("GN_Track_Studs_And_Markings_Mesh")
    mesh.from_pydata([(0.0, 0.0, 0.0)], [], [])
    obj = bpy.data.objects.new("GN_Track_Studs_And_Markings", mesh)
    link_to_collection(obj, col_rig)

    ng = bpy.data.node_groups.new("GN_TrackLane_Procedural", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links
    nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    n_join = nodes.new("GeometryNodeJoinGeometry")
    n_real = nodes.new("GeometryNodeRealizeInstances")

    tick_cube = nodes.new("GeometryNodeMeshCube")
    tick_cube.inputs["Size"].default_value = (0.045, 0.014, 0.0018)
    for sx in (-0.575, 0.575):
        ml = nodes.new("GeometryNodeMeshLine")
        ml.inputs["Count"].default_value = 18
        ml.inputs["Start Location"].default_value = (sx, -1.75, 0.0010)
        ml.inputs["Offset"].default_value = (0.0, 0.23, 0.0)
        inst = nodes.new("GeometryNodeInstanceOnPoints")
        smat = nodes.new("GeometryNodeSetMaterial")
        smat.inputs["Material"].default_value = mat_paint
        links.new(ml.outputs["Mesh"], inst.inputs["Points"])
        links.new(tick_cube.outputs["Mesh"], inst.inputs["Instance"])
        links.new(inst.outputs["Instances"], smat.inputs["Geometry"])
        links.new(smat.outputs["Geometry"], n_join.inputs["Geometry"])

    bolt_cyl = nodes.new("GeometryNodeMeshCylinder")
    bolt_cyl.inputs["Vertices"].default_value = 12
    bolt_cyl.inputs["Radius"].default_value = 0.0055
    bolt_cyl.inputs["Depth"].default_value = 0.016
    for y_bar in (0.680, 1.390):
        ml_b = nodes.new("GeometryNodeMeshLine")
        ml_b.inputs["Count"].default_value = 4
        ml_b.inputs["Start Location"].default_value = (-0.095, y_bar, 0.014)
        ml_b.inputs["Offset"].default_value = (0.0633, 0.0, 0.0)
        inst_b = nodes.new("GeometryNodeInstanceOnPoints")
        smat_b = nodes.new("GeometryNodeSetMaterial")
        smat_b.inputs["Material"].default_value = mat_metal
        links.new(ml_b.outputs["Mesh"], inst_b.inputs["Points"])
        links.new(bolt_cyl.outputs["Mesh"], inst_b.inputs["Instance"])
        links.new(inst_b.outputs["Instances"], smat_b.inputs["Geometry"])
        links.new(smat_b.outputs["Geometry"], n_join.inputs["Geometry"])

    grid_t = nodes.new("GeometryNodeMeshGrid")
    grid_t.inputs["Size X"].default_value = 1.18
    grid_t.inputs["Size Y"].default_value = 4.20
    grid_t.inputs["Vertices X"].default_value = 16
    grid_t.inputs["Vertices Y"].default_value = 32
    xf_g = nodes.new("GeometryNodeTransform")
    xf_g.inputs["Translation"].default_value = (0.0, 0.25, 0.0002)
    dist = nodes.new("GeometryNodeDistributePointsOnFaces")
    dist.inputs["Density"].default_value = 45.0
    dist.inputs["Seed"].default_value = 4541
    stud_cyl = nodes.new("GeometryNodeMeshCylinder")
    stud_cyl.inputs["Vertices"].default_value = 6
    stud_cyl.inputs["Radius"].default_value = 0.0022
    stud_cyl.inputs["Depth"].default_value = 0.0014
    inst_s = nodes.new("GeometryNodeInstanceOnPoints")
    smat_s = nodes.new("GeometryNodeSetMaterial")
    smat_s.inputs["Material"].default_value = mat_tartan
    links.new(grid_t.outputs["Mesh"], xf_g.inputs["Geometry"])
    links.new(xf_g.outputs["Geometry"], dist.inputs["Mesh"])
    links.new(dist.outputs["Points"], inst_s.inputs["Points"])
    links.new(stud_cyl.outputs["Mesh"], inst_s.inputs["Instance"])
    links.new(inst_s.outputs["Instances"], smat_s.inputs["Geometry"])
    links.new(smat_s.outputs["Geometry"], n_join.inputs["Geometry"])

    links.new(n_join.outputs["Geometry"], n_real.inputs["Geometry"])
    links.new(n_real.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = obj.modifiers.new("GN_TrackLane_Procedural", "NODES")
    mod.node_group = ng
    return obj


# ---------------------------------------------------------------------------
# Full 30-Bone Hierarchical FK/IK Armature + Explosive 32-Frame Anime Sprint Cycle
# ---------------------------------------------------------------------------

def build_sprinter_armature(col_rig):
    arm_data = bpy.data.armatures.new("Armature_Sprinter_Rig_Data")
    arm_data.display_type = "OCTAHEDRAL"
    arm_obj = bpy.data.objects.new("Armature_Sprinter_Rig", arm_data)
    link_to_collection(arm_obj, col_rig)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def make_bone(name, head, tail, parent=None, connected=False, deform=True, roll_axis=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent is not None:
            b.parent = eb[parent]
            b.use_connect = connected
        if roll_axis is not None:
            b.align_roll(Vector(roll_axis))
        return b

    make_bone("Root",   (0, 0, 0),            (0, -0.26, 0),       None,     False, False, (0, 0, 1))
    make_bone("Pelvis", (0, 0, Z_HIP),        (0, 0, 1.050),       "Root",   False, True,  (0, -1, 0))
    make_bone("Spine",  (0, 0, 1.050),        (0, 0, 1.220),       "Pelvis", True,  True,  (0, -1, 0))
    make_bone("Chest",  (0, 0, 1.220),        (0, 0, 1.478),       "Spine",  True,  True,  (0, -1, 0))
    make_bone("Neck",   (0, -0.003, 1.478),   (0, -0.009, 1.538),  "Chest",  True,  True,  (0, -1, 0))
    make_bone("Head",   (0, -0.009, 1.538),   (0, -0.009, Z_CROWN),"Neck",   True,  True,  (0, -1, 0))

    for side, sgn in [("L", 1.0), ("R", -1.0)]:
        def mir(v):
            return Vector((sgn * v.x, v.y, v.z))

        p_cl, p_sh, p_el, p_wr, p_ha = mir(P_CLAV_L), mir(P_SHLD_L), mir(P_ELBW_L), mir(P_WRST_L), mir(P_HAND_L)
        make_bone(f"Shoulder_{side}", p_cl, p_sh, "Chest", False, True, (0, 0, 1))
        make_bone(f"UpperArm_{side}", p_sh, p_el, f"Shoulder_{side}", True, True, (0, 1, 0))
        make_bone(f"Forearm_{side}",  p_el, p_wr, f"UpperArm_{side}", True, True, (0, 1, 0))
        make_bone(f"Hand_{side}",     p_wr, p_ha, f"Forearm_{side}",  True, True, (0, 0, 1))

        p_hp, p_kn, p_an, p_bl, p_to = mir(P_HIP_L), mir(P_KNEE_L), mir(P_ANKLE_L), mir(P_BALL_L), mir(P_TOE_L)
        make_bone(f"Thigh_{side}", p_hp, p_kn, "Pelvis",         False, True, (0, -1, 0))
        make_bone(f"Shin_{side}",  p_kn, p_an, f"Thigh_{side}",  True,  True, (0, -1, 0))
        make_bone(f"Foot_{side}",  p_an, p_bl, f"Shin_{side}",   True,  True, (0, 0, 1))
        make_bone(f"Toe_{side}",   p_bl, p_to, f"Foot_{side}",   True,  True, (0, 0, 1))

        make_bone(f"IK_Foot_{side}",    p_an, p_an + Vector((0, -0.12, 0)), "Root", False, False, (0, 0, 1))
        make_bone(f"Pole_Knee_{side}",  p_kn + Vector((0, -0.58, 0)), p_kn + Vector((0, -0.68, 0)), "Root", False, False, (0, 0, 1))
        make_bone(f"IK_Hand_{side}",    p_wr, p_wr + Vector((0, -0.10, 0)), "Root", False, False, (0, 0, 1))
        make_bone(f"Pole_Elbow_{side}", Vector((sgn * 0.42, 0.56, 1.16)), Vector((sgn * 0.42, 0.66, 1.16)), "Root", False, False, (0, 0, 1))

    bpy.ops.object.mode_set(mode="POSE")
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"

    def setup_ik_with_auto_pole(chain_tip_name, parent_bone_name, target_name, pole_name):
        c = pb[chain_tip_name].constraints.new("IK")
        c.target = arm_obj
        c.subtarget = target_name
        c.pole_target = arm_obj
        c.pole_subtarget = pole_name
        c.chain_count = 2
        c.use_tail = True

        rest_mat = arm_data.bones[parent_bone_name].matrix_local.to_3x3()
        rest_x = rest_mat.col[0].normalized()
        rest_z = rest_mat.col[2].normalized()

        best_ang, best_score = 0.0, -1e9
        for deg in range(-180, 180, 15):
            rad = math.radians(deg)
            c.pole_angle = rad
            bpy.context.view_layer.update()
            ev_mat = pb[parent_bone_name].matrix.to_3x3()
            score = ev_mat.col[0].normalized().dot(rest_x) + ev_mat.col[2].normalized().dot(rest_z)
            if score > best_score:
                best_score, best_ang = score, rad
        base_deg = math.degrees(best_ang)
        for d in range(-15, 16):
            rad = math.radians(base_deg + d)
            c.pole_angle = rad
            bpy.context.view_layer.update()
            ev_mat = pb[parent_bone_name].matrix.to_3x3()
            score = ev_mat.col[0].normalized().dot(rest_x) + ev_mat.col[2].normalized().dot(rest_z)
            if score > best_score:
                best_score, best_ang = score, rad
        c.pole_angle = best_ang
        return c

    for side in ("L", "R"):
        setup_ik_with_auto_pole(f"Shin_{side}", f"Thigh_{side}", f"IK_Foot_{side}", f"Pole_Knee_{side}")
        setup_ik_with_auto_pole(f"Forearm_{side}", f"UpperArm_{side}", f"IK_Hand_{side}", f"Pole_Elbow_{side}")
        for bname, lim_x, lim_y, lim_z in [
            (f"Foot_{side}", (-math.radians(55), math.radians(60)), (-0.35, 0.35), (-0.35, 0.35)),
            (f"Toe_{side}",  (-math.radians(50), math.radians(45)), (-0.20, 0.20), (-0.20, 0.20)),
            (f"Hand_{side}", (-0.85, 0.85), (-0.85, 0.85), (-0.85, 0.85)),
        ]:
            lr = pb[bname].constraints.new("LIMIT_ROTATION")
            lr.owner_space = "LOCAL"
            lr.use_limit_x, lr.min_x, lr.max_x = True, lim_x[0], lim_x[1]
            lr.use_limit_y, lr.min_y, lr.max_y = True, lim_y[0], lim_y[1]
            lr.use_limit_z, lr.min_z, lr.max_z = True, lim_z[0], lim_z[1]

    for bname, lx, ly, lz in [
        ("Spine", (-0.55, 0.55), (-0.40, 0.40), (-0.40, 0.40)),
        ("Chest", (-0.55, 0.55), (-0.45, 0.45), (-0.40, 0.40)),
        ("Neck",  (-0.55, 0.55), (-0.45, 0.45), (-0.35, 0.35)),
        ("Head",  (-0.55, 0.55), (-0.55, 0.55), (-0.35, 0.35)),
    ]:
        lr = pb[bname].constraints.new("LIMIT_ROTATION")
        lr.owner_space = "LOCAL"
        lr.use_limit_x, lr.min_x, lr.max_x = True, lx[0], lx[1]
        lr.use_limit_y, lr.min_y, lr.max_y = True, ly[0], ly[1]
        lr.use_limit_z, lr.min_z, lr.max_z = True, lz[0], lz[1]

    # ------------------------------------------------------------------
    # Seamless 32-Frame Explosive Anime 100m Sprint Cycle (Action_Sprint_Cycle)
    # Matching the dynamic right-side action pose of anime_sprinter_ref_4541 at Frame 8:
    #   - Left leg (+X) driving HIGH & FORWARD with crisp ~95 deg bent knee!
    #   - Right leg (-X) extending powerfully BACKWARD in explosive triple-extension!
    #   - Right arm (-X, royal-blue wristband) driving HIGH & FORWARD (~75 deg athletic punch)!
    #   - Left arm (+X, dark GPS watch) driving naturally BACK & slightly DOWN behind ribcage
    #     (~18-22 deg shoulder abduction, ~108 deg elbow bend — ZERO chicken-wing!)
    #   - ~24 deg dynamic athletic forward lean + crisp head focus down the track!
    # ------------------------------------------------------------------
    action = bpy.data.actions.new("Action_Sprint_Cycle")
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

    def set_ik_world_pos(bone_name, world_target, frame):
        pbone = pb[bone_name]
        rest_head = arm_data.bones[bone_name].head_local
        rest_rot_inv = arm_data.bones[bone_name].matrix_local.to_3x3().inverted()
        pbone.location = rest_rot_inv @ (Vector(world_target) - rest_head)
        pbone.keyframe_insert(data_path="location", frame=frame)

    def set_bone_rot(bone_name, euler_xyz, frame):
        pbone = pb[bone_name]
        pbone.rotation_euler = Euler(euler_xyz, "XYZ")
        pbone.keyframe_insert(data_path="rotation_euler", frame=frame)

    def eval_leg_foot_world(phase, sgn):
        """
        Phase convention:
          phase = 0.0 (cos=+1): Rear explosive triple-extension push-off (y ≈ +0.52, z ≈ 0.21)
          phase = 0.5 (cos=-1): Peak explosive anime high-knee drive (ankle tucked cleanly high at y ≈ -0.18, z ≈ 0.45!)
        """
        th = 2.0 * math.pi * (phase % 1.0)
        y = 0.37 * math.cos(th) + 0.055 * math.sin(2.0 * th) + 0.14
        drive_peak = max(0.0, -math.cos(th - 0.16))
        recover_peak = max(0.0, math.sin(th))
        # Keep stance/push-off ankle safely >= 0.200m so toe/sole stays >= +0.010m above track at ALL frames!
        z = 0.200 + 0.255 * (drive_peak ** 1.10) + 0.115 * (recover_peak ** 1.25)
        z = max(0.198, z)
        x = sgn * (0.092 + 0.010 * math.sin(th))

        # Dorsiflexed lead foot during knee drive, athletic rear toe-off!
        foot_pitch = 0.34 * math.cos(th + 0.08) - 0.08
        toe_pitch = -0.26 * max(0.0, math.cos(th + 0.22))

        pole_y = -1.04 - 0.38 * drive_peak
        pole_z = 0.94 + 0.72 * drive_peak
        pole = Vector((sgn * (0.115 + 0.018 * drive_peak), pole_y, pole_z))
        return Vector((x, y, z)), foot_pitch, toe_pitch, pole

    def eval_arm_hand_world(phase, sgn):
        """
        Natural biomechanically clean Olympic 100m sprint arm drive (matching anime_sprinter_ref_4541 right pose!):
          phase = 0.0 (c=+1): Front arm driving HIGH & FORWARD (~74 deg athletic elbow bend, fist near shoulder!)
          phase = 0.5 (c=-1): Rear arm sweeping BACKWARD & DOWNWARD (~25 deg down-slope upper arm, ~128 deg forearm drive!)
        """
        th = 2.0 * math.pi * (phase % 1.0)
        c = math.cos(th)
        y = -0.485 * c - 0.145 - 0.025 * (c * c)
        z = 1.258 + 0.132 * c - 0.042 * (1.0 - c * c)
        x = sgn * (0.232 - 0.026 * c)

        pole_x = sgn * (0.285 - 0.025 * c)
        pole_y = 0.34 - 0.08 * c
        pole_z = 1.00 - 0.16 * c
        return Vector((x, y, z)), Vector((pole_x, pole_y, pole_z))

    key_frames = sorted(set(list(range(1, 34, 2)) + [8, 16, 24]))

    for f in key_frames:
        t = ((f - 1) % 32) / 32.0
        phase_l = (t - 4.0 / 32.0 + 0.5) % 1.0
        phase_r = (phase_l + 0.5) % 1.0
        th = 2.0 * math.pi * phase_l
        th_flight = 2.0 * math.pi * (t - 7.0 / 32.0)

        pelvis_dz = +0.020 + 0.044 * math.cos(2.0 * th_flight)
        pelvis_dy = -0.020 * math.cos(2.0 * th_flight)
        pelvis_dx = 0.010 * math.sin(th)
        rest_rot_inv_p = arm_data.bones["Pelvis"].matrix_local.to_3x3().inverted()
        pb["Pelvis"].location = rest_rot_inv_p @ Vector((pelvis_dx, pelvis_dy, pelvis_dz))
        pb["Pelvis"].keyframe_insert(data_path="location", frame=f)

        # Explosive ~24-deg anime sprint drive forward lean + heroic counter-rotation matching ref sheet!
        yaw_drive = math.cos(th)
        set_bone_rot("Pelvis", (math.radians(13.5),  0.14 * yaw_drive,  0.03 * math.sin(th)), f)
        set_bone_rot("Spine",  (math.radians(6.0),  -0.12 * yaw_drive, -0.02 * math.sin(th)), f)
        set_bone_rot("Chest",  (math.radians(4.5),  -0.18 * yaw_drive, -0.02 * math.sin(th)), f)
        # Head counter-tilted cleanly up & angled fiercely down the lane with intense anime eyes toward viewer!
        set_bone_rot("Neck",   (-math.radians(11.5), 0.10 * yaw_drive,  0.0), f)
        set_bone_rot("Head",   (-math.radians(11.5), 0.18 * yaw_drive,  0.0), f)

        set_bone_rot("Shoulder_L", (0.0,  0.07 * yaw_drive, -0.05 * yaw_drive), f)
        set_bone_rot("Shoulder_R", (0.0, -0.07 * yaw_drive,  0.05 * yaw_drive), f)

        for side, sgn, l_phase in [("L", 1.0, phase_l), ("R", -1.0, phase_r)]:
            ank_w, fpitch, tpitch, kpole = eval_leg_foot_world(l_phase, sgn)
            set_ik_world_pos(f"IK_Foot_{side}", ank_w, f)
            set_ik_world_pos(f"Pole_Knee_{side}", kpole, f)
            set_bone_rot(f"Foot_{side}", (fpitch, 0.0, 0.0), f)
            set_bone_rot(f"Toe_{side}",  (tpitch, 0.0, 0.0), f)

            hnd_w, epole = eval_arm_hand_world(l_phase, sgn)
            set_ik_world_pos(f"IK_Hand_{side}", hnd_w, f)
            set_ik_world_pos(f"Pole_Elbow_{side}", epole, f)
            set_bone_rot(f"Hand_{side}", (0.05 * math.cos(2.0 * math.pi * l_phase), sgn * 1.10, sgn * 0.14), f)

    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        cyc = fc.modifiers.new("CYCLES")
        cyc.mode_before = "REPEAT"
        cyc.mode_after = "REPEAT"

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, action


# ---------------------------------------------------------------------------
# 100% Procedural Japanese Anime PVC Figure Shader Library (04_Procedural_Shaders)
# ---------------------------------------------------------------------------

def build_procedural_shaders(col_shaders):
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (650, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (280, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf, out

    def make_math(nt, op, a, b=None, clamp_out=False):
        nd = nt.nodes.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = clamp_out
        if isinstance(a, (int, float)):
            nd.inputs[0].default_value = float(a)
        else:
            nt.links.new(a, nd.inputs[0])
        if b is not None:
            if isinstance(b, (int, float)):
                nd.inputs[1].default_value = float(b)
            else:
                nt.links.new(b, nd.inputs[1])
        return nd.outputs["Value"]

    def make_mix_rgba(nt, col_a, col_b, fac, blend="MIX"):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = blend
        mx.clamp_factor = True
        if isinstance(fac, (int, float)):
            mx.inputs["Factor"].default_value = float(fac)
        else:
            nt.links.new(fac, mx.inputs["Factor"])
        if isinstance(col_a, tuple):
            mx.inputs["A"].default_value = col_a
        else:
            nt.links.new(col_a, mx.inputs["A"])
        if isinstance(col_b, tuple):
            mx.inputs["B"].default_value = col_b
        else:
            nt.links.new(col_b, mx.inputs["B"])
        return mx.outputs["Result"]

    # -------------------------------------------------------------------------
    # 0. Cycles Backface-Culled Anime Ink Outline (Mat_Anime_InkOutline)
    #    Draws razor-clean deep charcoal-indigo (#171B2B) ONLY on camera rays hitting
    #    the inverted-hull outer silhouette rim (Backfacing == 0), 100% transparent on
    #    front faces & ALL shadow/diffuse/glossy rays (ZERO black shadow acne!)
    # -------------------------------------------------------------------------
    m_ink = bpy.data.materials.new("Mat_Anime_InkOutline")
    m_ink.use_nodes = True
    nt = m_ink.node_tree
    nt.nodes.clear()
    out_i = nt.nodes.new("ShaderNodeOutputMaterial")
    geom_i = nt.nodes.new("ShaderNodeNewGeometry")
    lp_i = nt.nodes.new("ShaderNodeLightPath")
    tr_i = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_i.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    # Crisp consistent charcoal-indigo anime ink (low-intensity diffuse + subtle ink base)
    ink_df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    ink_df.inputs["Color"].default_value = (0.012, 0.015, 0.028, 1.0)
    ink_df.inputs["Roughness"].default_value = 1.0
    inv_bf = make_math(nt, "SUBTRACT", 1.0, geom_i.outputs["Backfacing"], clamp_out=True)
    ink_fac = make_math(nt, "MULTIPLY", inv_bf, lp_i.outputs["Is Camera Ray"], clamp_out=True)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ink_fac, mix_sh.inputs["Fac"])
    nt.links.new(tr_i.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(ink_df.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_i.inputs["Surface"])
    mats["ink_outline"] = m_ink

    # -------------------------------------------------------------------------
    # 1. Clean 1/7 Scale Japanese Anime PVC Figure Skin (Mat_Skin_AnimePVC)
    #    Bright luminous porcelain-peach + tight local AO (0.065m) & Geometry.Pointiness
    #    warm peach-terracotta (#C9876B) muscle-contour shading on collarbones, deltoids,
    #    biceps, quads, kneecaps & calves + crisp anime under-chin shadow & cheek blush!
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Skin_AnimePVC")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom_s = nt.nodes.new("ShaderNodeNewGeometry")

    # Broad soft AO (0.17m) for hair/singlet/under-chin shadows
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.17

    # Tight local AO (0.085m) strictly carving anatomical muscle grooves & joint creases!
    ao_tight = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_tight.samples = 16
    ao_tight.only_local = True
    ao_tight.inputs["Distance"].default_value = 0.085

    cr_ao = nt.nodes.new("ShaderNodeValToRGB")
    cr_ao.color_ramp.elements[0].position = 0.26
    cr_ao.color_ramp.elements[0].color = (0.48, 0.20, 0.13, 1.0)   # rich warm terracotta-peach (#C9876B) shadow!
    cr_ao.color_ramp.elements[1].position = 0.90
    cr_ao.color_ramp.elements[1].color = (0.89, 0.60, 0.43, 1.0)   # luminous anime porcelain-peach skin!
    nt.links.new(ao.outputs["AO"], cr_ao.inputs["Fac"])

    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    U_f = sep_uv.outputs["X"]
    V_f = sep_uv.outputs["Y"]

    def ellip_m(u0, v0, su, sv, pwr=1.8):
        du = make_math(nt, "DIVIDE", make_math(nt, "SUBTRACT", U_f, u0), su)
        dv = make_math(nt, "DIVIDE", make_math(nt, "SUBTRACT", V_f, v0), sv)
        r2 = make_math(nt, "ADD", make_math(nt, "MULTIPLY", du, du), make_math(nt, "MULTIPLY", dv, dv))
        return make_math(nt, "POWER", make_math(nt, "SUBTRACT", 1.0, r2, clamp_out=True), pwr, clamp_out=True)

    # Mask: strong anatomical muscle-contour shading on neck/body/limbs (V_f < -0.02), gentle on smooth anime face!
    mr_body_mask = nt.nodes.new("ShaderNodeMapRange")
    mr_body_mask.clamp = True
    mr_body_mask.inputs["From Min"].default_value = -0.04
    mr_body_mask.inputs["From Max"].default_value = 0.02
    mr_body_mask.inputs["To Min"].default_value = 1.0
    mr_body_mask.inputs["To Max"].default_value = 0.18
    nt.links.new(V_f, mr_body_mask.inputs["Value"])
    body_muscle_mask = mr_body_mask.outputs["Result"]

    # Tight AO crevice factor (darkens clavicles, deltoid-bicep seam, elbow crease, knee dimples, calf/Achilles grooves!)
    mr_ao_crev = nt.nodes.new("ShaderNodeMapRange")
    mr_ao_crev.clamp = True
    mr_ao_crev.inputs["From Min"].default_value = 0.58
    mr_ao_crev.inputs["From Max"].default_value = 0.98
    mr_ao_crev.inputs["To Min"].default_value = 1.0
    mr_ao_crev.inputs["To Max"].default_value = 0.0
    nt.links.new(ao_tight.outputs["AO"], mr_ao_crev.inputs["Value"])

    # Geometry.Pointiness calibrated to actual Catmull-Clark Subsurf(2) curvature (0.493..0.4994 concave grooves -> crisp 1/7 figure muscle seams!)
    mr_conc = nt.nodes.new("ShaderNodeMapRange")
    mr_conc.clamp = True
    mr_conc.inputs["From Min"].default_value = 0.4930
    mr_conc.inputs["From Max"].default_value = 0.4994
    mr_conc.inputs["To Min"].default_value = 1.0
    mr_conc.inputs["To Max"].default_value = 0.0
    nt.links.new(geom_s.outputs["Pointiness"], mr_conc.inputs["Value"])

    mr_conv = nt.nodes.new("ShaderNodeMapRange")
    mr_conv.clamp = True
    mr_conv.inputs["From Min"].default_value = 0.5012
    mr_conv.inputs["From Max"].default_value = 0.5095
    mr_conv.inputs["To Min"].default_value = 0.0
    mr_conv.inputs["To Max"].default_value = 1.0
    nt.links.new(geom_s.outputs["Pointiness"], mr_conv.inputs["Value"])

    crev_comb = make_math(
        nt, "MAXIMUM",
        make_math(nt, "MULTIPLY", mr_ao_crev.outputs["Result"], 0.72),
        make_math(nt, "MULTIPLY", mr_conc.outputs["Result"], 0.78),
        clamp_out=True,
    )
    crev_fac = make_math(nt, "MULTIPLY", crev_comb, body_muscle_mask, clamp_out=True)
    conv_fac = make_math(nt, "MULTIPLY", make_math(nt, "MULTIPLY", mr_conv.outputs["Result"], 0.25), body_muscle_mask, clamp_out=True)

    # Blend warm Japanese PVC figure peach-terracotta (#C9876B -> linear 0.44, 0.17, 0.11) into sculpted muscle grooves!
    col_m1 = make_mix_rgba(nt, cr_ao.outputs["Color"], (0.44, 0.17, 0.11, 1.0), crev_fac)
    col_m2 = make_mix_rgba(nt, col_m1, (0.96, 0.71, 0.53, 1.0), conv_fac)

    # Recalibrated facial & collarbone UV accents for 0.244m head (Z_CHIN=1.552 -> V=0, Nose=1.622 -> V=0.287, Clavicle=1.448 -> V=-0.426!)
    m_cheek = ellip_m(0.44, 0.335, 0.22, 0.078, pwr=2.0)
    m_nose_sh = ellip_m(0.022, 0.266, 0.068, 0.024, pwr=1.3)
    m_nose_side = ellip_m(0.048, 0.312, 0.044, 0.065, pwr=1.6)
    m_clav_sh = ellip_m(0.92, -0.425, 0.44, 0.042, pwr=1.4)
    mr_below_chin = nt.nodes.new("ShaderNodeMapRange")
    mr_below_chin.clamp = True
    mr_below_chin.inputs["From Min"].default_value = -0.045
    mr_below_chin.inputs["From Max"].default_value = -0.005
    mr_below_chin.inputs["To Min"].default_value = 1.0
    mr_below_chin.inputs["To Max"].default_value = 0.0
    nt.links.new(V_f, mr_below_chin.inputs["Value"])
    m_chin_neck = make_math(nt, "MULTIPLY", ellip_m(0.000, -0.105, 0.50, 0.125, pwr=1.2), mr_below_chin.outputs["Result"], clamp_out=True)

    col_s1 = make_mix_rgba(nt, col_m2, (0.86, 0.42, 0.32, 1.0), make_math(nt, "MULTIPLY", m_cheek, 0.16))
    col_s2 = make_mix_rgba(nt, col_s1, (0.42, 0.16, 0.10, 1.0), make_math(nt, "MAXIMUM", make_math(nt, "MULTIPLY", m_nose_sh, 0.72), make_math(nt, "MULTIPLY", m_nose_side, 0.44)))
    col_s3 = make_mix_rgba(nt, col_s2, (0.38, 0.15, 0.095, 1.0), make_math(nt, "MAXIMUM", make_math(nt, "MULTIPLY", m_chin_neck, 0.75), make_math(nt, "MULTIPLY", m_clav_sh, 0.62)))
    nt.links.new(col_s3, bsdf.inputs["Base Color"])

    bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.42, 0.28)
    bsdf.inputs["Subsurface Scale"].default_value = 0.005
    bsdf.inputs["Subsurface IOR"].default_value = 1.40
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    bsdf.inputs["Coat Weight"].default_value = 0.00
    mats["skin"] = m

    # -------------------------------------------------------------------------
    # 2. Layered 3D Anime Eye Shaders (Sclera + Deep Sapphire/Cyan Iris + Catchlights + Bold Lashes/Brows!)
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Anime_EyeSclera")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    cr_sc = nt.nodes.new("ShaderNodeValToRGB")
    cr_sc.color_ramp.elements[0].position = 0.55
    cr_sc.color_ramp.elements[0].color = (0.95, 0.96, 0.99, 1.0)
    cr_sc.color_ramp.elements[1].position = 0.95
    cr_sc.color_ramp.elements[1].color = (0.44, 0.50, 0.68, 1.0)  # crisp cool upper-lid shadow band!
    nt.links.new(sep.outputs["Y"], cr_sc.inputs["Fac"])
    nt.links.new(cr_sc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr_sc.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.16
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    mats["eye_sclera"] = m

    # 2b. Deep Piercing Multi-Tone Sapphire-Cobalt / Electric-Cyan Anime Iris (Mat_Anime_Iris_Sapphire)
    m, nt, bsdf, _ = new_mat("Mat_Anime_Iris_Sapphire")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    U_i = sep.outputs["X"]
    V_i = sep.outputs["Y"]
    du = make_math(nt, "SUBTRACT", U_i, 0.5)
    dv = make_math(nt, "SUBTRACT", V_i, 0.5)
    r2 = make_math(nt, "ADD", make_math(nt, "MULTIPLY", du, du), make_math(nt, "MULTIPLY", dv, dv))
    rad = make_math(nt, "SQRT", r2)

    # Rich deep shonen sapphire upper half -> vibrant royal cobalt mid -> luminous electric cyan lower crescent!
    cr_vert = nt.nodes.new("ShaderNodeValToRGB")
    cr_vert.color_ramp.elements[0].position = 0.14
    cr_vert.color_ramp.elements[0].color = (0.06, 0.52, 0.98, 1.0)  # crisp electric-cyan lower glow!
    ev_mid = cr_vert.color_ramp.elements.new(0.46)
    ev_mid.color = (0.016, 0.115, 0.56, 1.0)                        # deeper intense shonen sapphire mid iris!
    cr_vert.color_ramp.elements[1].position = 0.64
    cr_vert.color_ramp.elements[1].color = (0.006, 0.018, 0.11, 1.0)  # piercing midnight-indigo upper half!
    nt.links.new(V_i, cr_vert.inputs["Fac"])

    dv_glow = make_math(nt, "SUBTRACT", V_i, 0.28)
    r_glow = make_math(nt, "SQRT", make_math(nt, "ADD", make_math(nt, "MULTIPLY", du, du), make_math(nt, "MULTIPLY", dv_glow, dv_glow)))
    m_cres = make_math(nt, "SUBTRACT", 1.0, make_math(nt, "DIVIDE", r_glow, 0.22), clamp_out=True)
    m_cres = make_math(nt, "POWER", m_cres, 1.6, clamp_out=True)
    col_i1 = make_mix_rgba(nt, cr_vert.outputs["Color"], (0.18, 0.78, 1.00, 1.0), make_math(nt, "MULTIPLY", m_cres, 0.55))

    # Bold dark midnight-navy outer limbal ring (r > 0.36)
    mr_limb = nt.nodes.new("ShaderNodeMapRange")
    mr_limb.clamp = True
    mr_limb.inputs["From Min"].default_value = 0.355
    mr_limb.inputs["From Max"].default_value = 0.440
    nt.links.new(rad, mr_limb.inputs["Value"])
    col_i2 = make_mix_rgba(nt, col_i1, (0.005, 0.009, 0.036, 1.0), mr_limb.outputs["Result"])

    # Larger crisp piercing dark-navy center pupil (r < 0.215)
    mr_pup = nt.nodes.new("ShaderNodeMapRange")
    mr_pup.clamp = True
    mr_pup.inputs["From Min"].default_value = 0.185
    mr_pup.inputs["From Max"].default_value = 0.230
    mr_pup.inputs["To Min"].default_value = 1.0
    mr_pup.inputs["To Max"].default_value = 0.0
    nt.links.new(rad, mr_pup.inputs["Value"])
    col_i3 = make_mix_rgba(nt, col_i2, (0.004, 0.007, 0.022, 1.0), mr_pup.outputs["Result"])

    nt.links.new(col_i3, bsdf.inputs["Base Color"])
    nt.links.new(col_i3, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.32
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    mats["eye_iris"] = m

    # 2c. Pure-White Glossy/Emissive Specular Catchlights
    m, nt, bsdf, _ = new_mat("Mat_Anime_EyeHighlight")
    bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.50
    bsdf.inputs["Roughness"].default_value = 0.05
    mats["eye_highlight"] = m

    # 2d. Bold Deep Midnight-Ink Anime Eyelashes & Eyebrows
    m, nt, bsdf, _ = new_mat("Mat_Anime_LashBrow")
    bsdf.inputs["Base Color"].default_value = (0.007, 0.010, 0.024, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    mats["anime_lash"] = m

    # 2e. Crisp Warm Dark-Umber Anime Mouth & Double-Eyelid Crease Line
    m, nt, bsdf, _ = new_mat("Mat_Anime_FaceLine")
    bsdf.inputs["Base Color"].default_value = (0.014, 0.006, 0.008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    mats["anime_line_warm"] = m

    # -------------------------------------------------------------------------
    # 3. Deep Midnight-Navy Sculpted Spiky Anime Hair with Horizontal Angel-Ring Halo (Mat_Hair_AnimeNavy)
    #    Rich graphic dark-navy (#1B2438) matching reference sheet (NEVER dusty pale grey!)
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Hair_AnimeNavy")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    sep_obj = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

    w_str = nt.nodes.new("ShaderNodeTexWave")
    w_str.wave_type = "BANDS"
    w_str.bands_direction = "X"
    w_str.inputs["Scale"].default_value = 8.0
    w_str.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["UV"], w_str.inputs["Vector"])

    # Deep rich midnight-navy roots (#121828) -> crisp dark steel-navy tips (#202D4C)!
    cr_tip = nt.nodes.new("ShaderNodeValToRGB")
    cr_tip.color_ramp.elements[0].position = 0.08
    cr_tip.color_ramp.elements[0].color = (0.005, 0.009, 0.024, 1.0)
    cr_tip.color_ramp.elements[1].position = 0.94
    cr_tip.color_ramp.elements[1].color = (0.015, 0.026, 0.062, 1.0)
    nt.links.new(sep_uv.outputs["Y"], cr_tip.inputs["Fac"])

    col_h1 = make_mix_rgba(nt, cr_tip.outputs["Color"], (0.011, 0.019, 0.046, 1.0), make_math(nt, "MULTIPLY", w_str.outputs["Fac"], 0.25))

    # Crisp Horizontal Anime Angel-Ring Highlight Band around upper crown (Z ~ 1.748 for 1.796m head)!
    w_halo = nt.nodes.new("ShaderNodeMath"); w_halo.operation = "SINE"
    nt.links.new(make_math(nt, "MULTIPLY", sep_obj.outputs["X"], 46.0), w_halo.inputs[0])
    z_halo_center = make_math(nt, "ADD", 1.748, make_math(nt, "MULTIPLY", w_halo.outputs["Value"], 0.009))
    dz_h = make_math(nt, "ABSOLUTE", make_math(nt, "SUBTRACT", sep_obj.outputs["Z"], z_halo_center))
    halo_band = make_math(nt, "SUBTRACT", 1.0, make_math(nt, "DIVIDE", dz_h, 0.019), clamp_out=True)
    halo_band = make_math(nt, "POWER", halo_band, 2.5, clamp_out=True)
    halo_sharp = make_math(nt, "MULTIPLY", halo_band, make_math(nt, "ADD", 0.45, make_math(nt, "MULTIPLY", w_str.outputs["Fac"], 0.55)), clamp_out=True)

    col_h_final = make_mix_rgba(nt, col_h1, (0.055, 0.095, 0.210, 1.0), make_math(nt, "MULTIPLY", halo_sharp, 0.72))
    nt.links.new(col_h_final, bsdf.inputs["Base Color"])

    rgh_h = make_math(nt, "SUBTRACT", 0.62, make_math(nt, "MULTIPLY", halo_sharp, 0.24), clamp_out=True)
    nt.links.new(rgh_h, bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Anisotropic"].default_value = 0.30
    bsdf.inputs["Sheen Weight"].default_value = 0.04
    mats["hair"] = m

    # -------------------------------------------------------------------------
    # 4. Crisp Royal-Blue & Electric Volt-Lime Anime Singlet (Mat_Jersey_CobaltVolt)
    #    EXACT match to reference sheet: smooth sweeping Volt-Lime side panels + sleek
    #    diagonal Volt-Lime shoulder yoke accent stripe (ZERO boxy rectangular corners!)
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Jersey_CobaltVolt")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    U_j = sep.outputs["X"]  # 0 at front/back center -> 1 at flanks
    V_j = sep.outputs["Y"]  # 0 at waist hem -> 1 at shoulder top

    # 1. Smooth curving lateral Volt-Lime speed panels tapering gracefully from waist up into armhole!
    side_edge = make_math(nt, "ADD", 0.69, make_math(nt, "MULTIPLY", make_math(nt, "SUBTRACT", V_j, 0.15), 0.15))
    gt_side = make_math(nt, "GREATER_THAN", U_j, side_edge)
    lt_arm = make_math(nt, "LESS_THAN", V_j, 0.72)
    side_volt = make_math(nt, "MULTIPLY", gt_side, lt_arm)

    # 2. Sleek tapered Volt-Lime accent stripe running cleanly along the front/back shoulder strap!
    v_str_t = make_math(nt, "SUBTRACT", V_j, 0.74, clamp_out=True)
    strap_half_w = make_math(nt, "MULTIPLY", v_str_t, 0.42)
    strap_center = make_math(nt, "ADD", 0.66, make_math(nt, "MULTIPLY", make_math(nt, "SUBTRACT", V_j, 0.85), 0.25))
    dist_strap = make_math(nt, "ABSOLUTE", make_math(nt, "SUBTRACT", U_j, strap_center))
    strap_volt = make_math(nt, "LESS_THAN", dist_strap, strap_half_w)

    volt_mask = make_math(nt, "MAXIMUM", side_volt, strap_volt, clamp_out=True)

    ao_j = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_j.inputs["Distance"].default_value = 0.10
    col_j_base = make_mix_rgba(nt, (0.018, 0.088, 0.46, 1.0), (0.52, 0.84, 0.028, 1.0), volt_mask)
    col_j_shaded = make_mix_rgba(nt, col_j_base, (0.68, 0.72, 0.82, 1.0), make_math(nt, "MULTIPLY", make_math(nt, "SUBTRACT", 1.0, ao_j.outputs["AO"]), 0.42), "MULTIPLY")
    nt.links.new(col_j_shaded, bsdf.inputs["Base Color"])

    v_mesh = nt.nodes.new("ShaderNodeTexVoronoi")
    v_mesh.inputs["Scale"].default_value = 220.0
    nt.links.new(tc.outputs["UV"], v_mesh.inputs["Vector"])
    bmp_j = nt.nodes.new("ShaderNodeBump")
    bmp_j.inputs["Strength"].default_value = 0.07
    bmp_j.inputs["Distance"].default_value = 0.0004
    nt.links.new(v_mesh.outputs["Distance"], bmp_j.inputs["Height"])
    nt.links.new(bmp_j.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Roughness"].default_value = 0.66
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    bsdf.inputs["Sheen Weight"].default_value = 0.25
    mats["jersey"] = m

    # -------------------------------------------------------------------------
    # 5. Crisp White Anime Race Bib #4541 (Mat_Bib_4541_Procedural — ZERO external images!)
    #    Clean crisp white bib with thin dark outline border & bold sleek "4541"!
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Bib_4541_Procedural")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    U_b = sep.outputs["X"]
    V_b = sep.outputs["Y"]

    def uv_box(u0, u1, v0, v1):
        m_u = make_math(nt, "MULTIPLY", make_math(nt, "GREATER_THAN", U_b, u0), make_math(nt, "LESS_THAN", U_b, u1))
        m_v = make_math(nt, "MULTIPLY", make_math(nt, "GREATER_THAN", V_b, v0), make_math(nt, "LESS_THAN", V_b, v1))
        return make_math(nt, "MULTIPLY", m_u, m_v)

    def uv_diag_bar(u0, v0, u1, v1, half_w):
        """Diagonal crisp bar for genuine angled '4' stroke!"""
        du_l = u1 - u0
        dv_l = v1 - v0
        len2 = du_l * du_l + dv_l * dv_l
        # t = clamp(((U-u0)*du + (V-v0)*dv)/len2, 0, 1)
        dot = make_math(nt, "ADD",
                        make_math(nt, "MULTIPLY", make_math(nt, "SUBTRACT", U_b, u0), du_l),
                        make_math(nt, "MULTIPLY", make_math(nt, "SUBTRACT", V_b, v0), dv_l))
        t_p = make_math(nt, "DIVIDE", dot, len2, clamp_out=True)
        pu = make_math(nt, "ADD", u0, make_math(nt, "MULTIPLY", t_p, du_l))
        pv = make_math(nt, "ADD", v0, make_math(nt, "MULTIPLY", t_p, dv_l))
        eu = make_math(nt, "SUBTRACT", U_b, pu)
        ev = make_math(nt, "SUBTRACT", V_b, pv)
        dist = make_math(nt, "SQRT", make_math(nt, "ADD", make_math(nt, "MULTIPLY", eu, eu), make_math(nt, "MULTIPLY", ev, ev)))
        return make_math(nt, "LESS_THAN", dist, half_w)

    def union_masks(socks):
        acc = socks[0]
        for s in socks[1:]:
            acc = make_math(nt, "MAXIMUM", acc, s)
        return acc

    boxes = []
    # Digit '4' (u in [0.10, 0.27], v in [0.22, 0.78]) — real diagonal slash '4' matching reference sheet!
    boxes += [
        uv_diag_bar(0.115, 0.43, 0.225, 0.755, 0.024),
        uv_box(0.095, 0.275, 0.39, 0.475),
        uv_box(0.205, 0.252, 0.21, 0.78),
    ]
    # Digit '5' (u in [0.32, 0.49], v in [0.21, 0.78])
    boxes += [
        uv_box(0.325, 0.485, 0.695, 0.780),
        uv_box(0.325, 0.372, 0.485, 0.780),
        uv_box(0.325, 0.475, 0.475, 0.555),
        uv_box(0.440, 0.488, 0.215, 0.545),
        uv_box(0.322, 0.478, 0.210, 0.295),
    ]
    # Digit '4' (u in [0.53, 0.70], v in [0.21, 0.78])
    boxes += [
        uv_diag_bar(0.545, 0.43, 0.655, 0.755, 0.024),
        uv_box(0.525, 0.705, 0.39, 0.475),
        uv_box(0.635, 0.682, 0.21, 0.78),
    ]
    # Digit '1' (u in [0.76, 0.89], v in [0.21, 0.78])
    boxes += [
        uv_box(0.812, 0.860, 0.21, 0.78),
        uv_diag_bar(0.768, 0.675, 0.835, 0.755, 0.022),
    ]
    digit_mask = union_masks(boxes)

    # Crisp thin dark charcoal outline border right around the edge of the white bib!
    border_mask = union_masks([
        uv_box(0.0, 1.0, 0.0, 0.032),
        uv_box(0.0, 1.0, 0.968, 1.0),
        uv_box(0.0, 0.026, 0.0, 1.0),
        uv_box(0.974, 1.0, 0.0, 1.0),
    ])
    ink_all = make_math(nt, "MAXIMUM", digit_mask, border_mask, clamp_out=True)

    col_bib = make_mix_rgba(nt, (0.93, 0.94, 0.96, 1.0), (0.015, 0.018, 0.026, 1.0), ink_all)
    nt.links.new(col_bib, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.60
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    mats["bib"] = m

    # -------------------------------------------------------------------------
    # 6. Matte Charcoal-Slate Compression Half-Tights + Volt Side Stripe (Mat_Compression_Spandex)
    # -------------------------------------------------------------------------
    m, nt, bsdf, _ = new_mat("Mat_Compression_Spandex")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    abs_y = make_math(nt, "ABSOLUTE", make_math(nt, "SUBTRACT", sep.outputs["Y"], 0.50))
    stripe_m = make_math(nt, "MULTIPLY", make_math(nt, "GREATER_THAN", sep.outputs["X"], 0.74), make_math(nt, "LESS_THAN", abs_y, 0.125))
    col_sp = make_mix_rgba(nt, (0.026, 0.031, 0.044, 1.0), (0.58, 0.86, 0.045, 1.0), stripe_m)
    nt.links.new(col_sp, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    bsdf.inputs["Sheen Weight"].default_value = 0.25
    mats["spandex"] = m

    # 7. Matte Charcoal Waistband, Hem Cuffs & Singlet Binding Trim (Mat_Shorts_Waistband)
    m, nt, bsdf, _ = new_mat("Mat_Shorts_Waistband")
    bsdf.inputs["Base Color"].default_value = (0.022, 0.028, 0.044, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.70
    bsdf.inputs["Specular IOR Level"].default_value = 0.14
    bsdf.inputs["Sheen Weight"].default_value = 0.22
    mats["waistband"] = m

    # 8. Vibrant Electric Volt-Lime Track Spike Upper (Mat_Shoe_VoltMesh — exact match to ref sheet!)
    m, nt, bsdf, _ = new_mat("Mat_Shoe_VoltMesh")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v_sh = nt.nodes.new("ShaderNodeTexVoronoi")
    v_sh.inputs["Scale"].default_value = 150.0
    bmp_sh = nt.nodes.new("ShaderNodeBump")
    bmp_sh.inputs["Strength"].default_value = 0.12
    bmp_sh.inputs["Distance"].default_value = 0.0005
    nt.links.new(tc.outputs["Generated"], v_sh.inputs["Vector"])
    nt.links.new(v_sh.outputs["Distance"], bmp_sh.inputs["Height"])
    nt.links.new(bmp_sh.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.58, 0.88, 0.040, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    bsdf.inputs["Specular IOR Level"].default_value = 0.22
    mats["shoe_upper"] = m

    # 9. Matte Dark Carbon-Fiber Outsole Plate (Mat_Shoe_CarbonPlate)
    m, nt, bsdf, _ = new_mat("Mat_Shoe_CarbonPlate")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    chk_c = nt.nodes.new("ShaderNodeTexChecker")
    chk_c.inputs["Scale"].default_value = 260.0
    chk_c.inputs["Color1"].default_value = (0.018, 0.022, 0.030, 1.0)
    chk_c.inputs["Color2"].default_value = (0.045, 0.052, 0.064, 1.0)
    nt.links.new(tc.outputs["Object"], chk_c.inputs["Vector"])
    nt.links.new(chk_c.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Coat Weight"].default_value = 0.35
    mats["carbon"] = m

    # 10. Vibrant Royal-Blue Shoe Side Swoosh & Heel Accent (Mat_Shoe_RoyalAccent)
    m, nt, bsdf, _ = new_mat("Mat_Shoe_RoyalAccent")
    bsdf.inputs["Base Color"].default_value = (0.032, 0.145, 0.62, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.26
    mats["shoe_royal"] = m

    # 10b. Crisp Off-White Shoe Laces (Mat_Shoe_Laces_White)
    m, nt, bsdf, _ = new_mat("Mat_Shoe_Laces_White")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.78, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    mats["shoe_laces"] = m

    # 11. Brushed Aerospace Aluminum & Stainless Steel (Starting Blocks, Track Spikes, Bib Pins)
    m, nt, bsdf, _ = new_mat("Mat_Metal_BrushedAluminum")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 95.0, 4.0)
    n_al = nt.nodes.new("ShaderNodeTexNoise")
    n_al.inputs["Scale"].default_value = 18.0
    n_al.inputs["Detail"].default_value = 6.0
    mr_al = nt.nodes.new("ShaderNodeMapRange")
    mr_al.inputs["To Min"].default_value = 0.20
    mr_al.inputs["To Max"].default_value = 0.34
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_al.inputs["Vector"])
    nt.links.new(n_al.outputs["Fac"], mr_al.inputs["Value"])
    nt.links.new(mr_al.outputs["Result"], bsdf.inputs["Roughness"])
    bmp_al = nt.nodes.new("ShaderNodeBump")
    bmp_al.inputs["Strength"].default_value = 0.06
    bmp_al.inputs["Distance"].default_value = 0.0003
    nt.links.new(n_al.outputs["Fac"], bmp_al.inputs["Height"])
    nt.links.new(bmp_al.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.76, 0.79, 0.83, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    bsdf.inputs["Anisotropic"].default_value = 0.40
    mats["metal"] = m

    # 12. Sleek Dark-Charcoal GPS Watch Case, Dial & Silicone Strap (matching ref sheet!)
    m, nt, bsdf, _ = new_mat("Mat_Watch_DarkBezel")
    bsdf.inputs["Base Color"].default_value = (0.032, 0.038, 0.048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["watch_case"] = m

    m, nt, bsdf, _ = new_mat("Mat_Watch_SapphireOLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w_ring = nt.nodes.new("ShaderNodeTexWave")
    w_ring.wave_type = "RINGS"
    w_ring.inputs["Scale"].default_value = 24.0
    nt.links.new(tc.outputs["Generated"], w_ring.inputs["Vector"])
    cr_w = nt.nodes.new("ShaderNodeValToRGB")
    cr_w.color_ramp.elements[0].position = 0.65
    cr_w.color_ramp.elements[0].color = (0.015, 0.025, 0.032, 1.0)
    cr_w.color_ramp.elements[1].position = 0.88
    cr_w.color_ramp.elements[1].color = (0.14, 0.48, 0.44, 1.0)  # subtle slate-teal sport display
    nt.links.new(w_ring.outputs["Fac"], cr_w.inputs["Fac"])
    nt.links.new(cr_w.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(cr_w.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Coat Weight"].default_value = 0.85
    mats["watch_screen"] = m

    m, nt, bsdf, _ = new_mat("Mat_Watch_Silicone")
    bsdf.inputs["Base Color"].default_value = (0.024, 0.028, 0.036, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.60
    mats["watch_strap"] = m

    # 13. Vibrant Royal-Blue Right Wristband (Mat_Terry_RoyalBlue)
    m, nt, bsdf, _ = new_mat("Mat_Terry_RoyalBlue")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_ter = nt.nodes.new("ShaderNodeTexNoise")
    n_ter.inputs["Scale"].default_value = 240.0
    n_ter.inputs["Detail"].default_value = 8.0
    bmp_t = nt.nodes.new("ShaderNodeBump")
    bmp_t.inputs["Strength"].default_value = 0.22
    bmp_t.inputs["Distance"].default_value = 0.0010
    nt.links.new(tc.outputs["Object"], n_ter.inputs["Vector"])
    nt.links.new(n_ter.outputs["Fac"], bmp_t.inputs["Height"])
    nt.links.new(bmp_t.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.036, 0.155, 0.64, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Sheen Weight"].default_value = 0.50
    mats["terry"] = m

    # 14. Terracotta-Red Mondo/Tartan Running Track (Mat_Tartan_Track)
    m, nt, bsdf, _ = new_mat("Mat_Tartan_Track")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v_gr = nt.nodes.new("ShaderNodeTexVoronoi")
    v_gr.inputs["Scale"].default_value = 340.0
    v_gr.inputs["Randomness"].default_value = 0.95
    n_tr = nt.nodes.new("ShaderNodeTexNoise")
    n_tr.inputs["Scale"].default_value = 28.0
    n_tr.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], v_gr.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], n_tr.inputs["Vector"])
    cr_tr = nt.nodes.new("ShaderNodeValToRGB")
    cr_tr.color_ramp.elements[0].position = 0.18
    cr_tr.color_ramp.elements[0].color = (0.20, 0.036, 0.022, 1.0)
    e_mid = cr_tr.color_ramp.elements.new(0.55)
    e_mid.color = (0.42, 0.072, 0.042, 1.0)
    cr_tr.color_ramp.elements[1].position = 0.88
    cr_tr.color_ramp.elements[1].color = (0.54, 0.110, 0.062, 1.0)
    nt.links.new(v_gr.outputs["Distance"], cr_tr.inputs["Fac"])
    nt.links.new(cr_tr.outputs["Color"], bsdf.inputs["Base Color"])
    mr_tr = nt.nodes.new("ShaderNodeMapRange")
    mr_tr.inputs["To Min"].default_value = 0.72
    mr_tr.inputs["To Max"].default_value = 0.88
    nt.links.new(n_tr.outputs["Fac"], mr_tr.inputs["Value"])
    nt.links.new(mr_tr.outputs["Result"], bsdf.inputs["Roughness"])
    bmp_tr = nt.nodes.new("ShaderNodeBump")
    bmp_tr.inputs["Strength"].default_value = 0.36
    bmp_tr.inputs["Distance"].default_value = 0.0020
    nt.links.new(v_gr.outputs["Distance"], bmp_tr.inputs["Height"])
    nt.links.new(bmp_tr.outputs["Normal"], bsdf.inputs["Normal"])
    mats["tartan"] = m

    # 15. Crisp Painted White Track Lines
    m, nt, bsdf, _ = new_mat("Mat_Track_Paint_White")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    v_pw = nt.nodes.new("ShaderNodeTexVoronoi")
    v_pw.inputs["Scale"].default_value = 340.0
    bmp_pw = nt.nodes.new("ShaderNodeBump")
    bmp_pw.inputs["Strength"].default_value = 0.18
    bmp_pw.inputs["Distance"].default_value = 0.0010
    nt.links.new(tc.outputs["Object"], v_pw.inputs["Vector"])
    nt.links.new(v_pw.outputs["Distance"], bmp_pw.inputs["Height"])
    nt.links.new(bmp_pw.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.90, 0.90, 0.89, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62
    mats["paint"] = m

    # 16. Ribbed Black Starting-Block Rubber Pad
    m, nt, bsdf, _ = new_mat("Mat_Block_RubberPad")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_rb = nt.nodes.new("ShaderNodeTexNoise")
    n_rb.inputs["Scale"].default_value = 180.0
    bmp_rb = nt.nodes.new("ShaderNodeBump")
    bmp_rb.inputs["Strength"].default_value = 0.22
    bmp_rb.inputs["Distance"].default_value = 0.0010
    nt.links.new(tc.outputs["Object"], n_rb.inputs["Vector"])
    nt.links.new(n_rb.outputs["Fac"], bmp_rb.inputs["Height"])
    nt.links.new(bmp_rb.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.032, 0.036, 0.044, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["rubber"] = m

    # 17. Bright Clean Anime Figure Studio Cyclorama (Crisp Light Cool-Grey Floor to Luminous Off-White Wall!)
    m, nt, bsdf, _ = new_mat("Mat_Studio_Cyclorama")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_cy = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep_cy.inputs["Vector"])
    mr_cy = nt.nodes.new("ShaderNodeMapRange")
    mr_cy.clamp = True
    mr_cy.inputs["From Min"].default_value = -0.08
    mr_cy.inputs["From Max"].default_value = 2.60
    nt.links.new(sep_cy.outputs["Z"], mr_cy.inputs["Value"])
    cr_cy = nt.nodes.new("ShaderNodeValToRGB")
    cr_cy.color_ramp.elements[0].position = 0.0
    cr_cy.color_ramp.elements[0].color = (0.74, 0.77, 0.82, 1.0)  # clean light studio floor catching soft shadows
    cr_cy.color_ramp.elements[1].position = 1.0
    cr_cy.color_ramp.elements[1].color = (0.88, 0.90, 0.94, 1.0)  # crisp bright anime studio horizon (#F0F2F6 sRGB!)
    nt.links.new(mr_cy.outputs["Result"], cr_cy.inputs["Fac"])
    nt.links.new(cr_cy.outputs["Color"], bsdf.inputs["Base Color"])
    # Subtle soft emission on vertical rear studio wall (Z > 0.3m) eliminates dark grey backdrop noise cleanly!
    mr_em = nt.nodes.new("ShaderNodeMapRange")
    mr_em.clamp = True
    mr_em.inputs["From Min"].default_value = 0.25
    mr_em.inputs["From Max"].default_value = 1.80
    mr_em.inputs["To Min"].default_value = 0.04
    mr_em.inputs["To Max"].default_value = 0.30
    nt.links.new(sep_cy.outputs["Z"], mr_em.inputs["Value"])
    nt.links.new(cr_cy.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(mr_em.outputs["Result"], bsdf.inputs["Emission Strength"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    mats["cyclorama"] = m

    # Populate 04_Procedural_Shaders with hidden-from-render swatch spheres (ZERO stray dots in any render!)
    swatch_specs = [
        ("ShaderSwatch_AnimeSkin",   mats["skin"]),
        ("ShaderSwatch_AnimeIris",   mats["eye_iris"]),
        ("ShaderSwatch_AnimeHair",   mats["hair"]),
        ("ShaderSwatch_InkOutline",  mats["ink_outline"]),
        ("ShaderSwatch_Jersey",      mats["jersey"]),
        ("ShaderSwatch_Bib4541",     mats["bib"]),
        ("ShaderSwatch_Spandex",     mats["spandex"]),
        ("ShaderSwatch_Tartan",      mats["tartan"]),
    ]
    for idx_sw, (sw_name, sw_mat) in enumerate(swatch_specs):
        bm_sw = bmesh.new()
        bmesh.ops.create_uvsphere(bm_sw, u_segments=16, v_segments=10, radius=0.14)
        m_sw = bpy.data.meshes.new(f"{sw_name}_Mesh")
        bm_sw.to_mesh(m_sw)
        bm_sw.free()
        set_smooth_shading(m_sw)
        o_sw = bpy.data.objects.new(sw_name, m_sw)
        o_sw.location = (-1.4 + idx_sw * 0.40, 8.5, 0.40)
        o_sw.hide_render = True
        o_sw.hide_viewport = True
        o_sw.visible_camera = False
        o_sw.visible_diffuse = False
        o_sw.visible_glossy = False
        o_sw.visible_shadow = False
        link_to_collection(o_sw, col_shaders)
        o_sw.data.materials.append(sw_mat)
        sub_sw = o_sw.modifiers.new("Subsurf", "SUBSURF")
        sub_sw.levels = 1
        sub_sw.render_levels = 1

    return mats


# ---------------------------------------------------------------------------
# Bright Anime Figure Studio Cyclorama, Lighting Rig & 4 Preset Cameras
# ---------------------------------------------------------------------------

def build_studio_rig(col_studio, mat_cyclo):
    # 1. Wide Seamless Wrap-Around Bright Studio Cyclorama (covers Hero, Closeup, Topology & Side Profile!)
    bm = bmesh.new()
    N_ANG = 40
    prof_r_z = [
        ( 0.00, -0.062),
        ( 3.20, -0.062),
        ( 5.80, -0.062),
        ( 7.20,  0.120),
        ( 8.20,  0.650),
        ( 8.80,  1.600),
        ( 9.00,  3.200),
        ( 9.00,  8.500),
    ]
    c_v0 = bm.verts.new((0.0, 0.0, -0.062))
    cy_rings = []
    for rad, z_p in prof_r_z[1:]:
        ring = [
            bm.verts.new((rad * math.cos(2.0 * math.pi * k / N_ANG),
                          rad * math.sin(2.0 * math.pi * k / N_ANG),
                          z_p))
            for k in range(N_ANG)
        ]
        cy_rings.append(ring)
    for k in range(N_ANG):
        kn = (k + 1) % N_ANG
        bm.faces.new((c_v0, cy_rings[0][k], cy_rings[0][kn]))
    for r in range(len(cy_rings) - 1):
        for k in range(N_ANG):
            kn = (k + 1) % N_ANG
            bm.faces.new((cy_rings[r][k], cy_rings[r + 1][k], cy_rings[r + 1][kn], cy_rings[r][kn]))

    for f in bm.faces:
        c_f = f.calc_center_median()
        if f.normal.dot(Vector((0.0, 0.0, 1.5)) - c_f) < 0:
            f.normal_flip()

    mesh_c = bpy.data.meshes.new("Studio_Cyclorama_Backdrop_Mesh")
    bm.to_mesh(mesh_c)
    bm.free()
    set_smooth_shading(mesh_c)
    obj_c = bpy.data.objects.new("Studio_Cyclorama_Backdrop", mesh_c)
    link_to_collection(obj_c, col_studio)
    obj_c.data.materials.append(mat_cyclo)
    sub_c = obj_c.modifiers.new("Subsurf", "SUBSURF")
    sub_c.levels = 1
    sub_c.render_levels = 2

    # 2. Bright Crisp 1/7 Anime PVC Figure Studio Lighting Rig!
    def add_area_light(name, loc, target, energy, color, size_x, size_y=None):
        ld = bpy.data.lights.new(name=f"{name}_Data", type="AREA")
        ld.energy = energy
        ld.color = color
        if size_y is None:
            ld.shape = "SQUARE"
            ld.size = size_x
        else:
            ld.shape = "RECTANGLE"
            ld.size = size_x
            ld.size_y = size_y
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        link_to_collection(lo, col_studio)
        return lo

    # Dramatic 4:1 directional warm-white key light from front-right-upper (tight 0.75m softbox carves crisp sculptural shadows under jaw, clavicles, deltoids, quads & calves!)
    add_area_light("Light_Key_AnimeStudio", (-3.2, -2.4, 3.2), (0.0, -0.05, 1.15), 640.0, (1.00, 0.97, 0.93), 0.75, 0.75)
    # Soft cool-sky fill from front-left preserving 4:1 directional modeling contrast so muscle contours pop cleanly!
    add_area_light("Light_Fill_SkySoft",    ( 3.6, -2.4, 2.0), (0.0, -0.05, 1.05),  80.0, (0.85, 0.93, 1.00), 3.2, 2.4)
    # Crisp high-energy rim backlights carving razor-sharp specular edges along dark-navy hair spikes, deltoids & calves!
    add_area_light("Light_Rim_BackRight",   (-2.0,  2.5, 2.4), (0.0,  0.00, 1.10), 590.0, (0.86, 0.94, 1.00), 1.1, 2.1)
    add_area_light("Light_Rim_BackLeft",    ( 2.1,  2.3, 2.1), (0.0,  0.00, 1.15), 400.0, (0.92, 0.97, 1.00), 1.1, 1.8)
    # Soft overhead accent catching the horizontal anime angel-ring sheen on upper hair crown
    add_area_light("Light_Top_HairHalo",    ( 0.0, -0.4, 3.9), (0.0,  0.00, 1.60), 110.0, (0.95, 0.97, 1.00), 2.2, 1.8)

    world = bpy.data.worlds.new("World_AnimeStudio")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.78, 0.82, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.28

    # 3. Four Named Preset Cameras (generous clean framing — zero cropped hair spikes or bib edges!)
    def add_camera(name, loc, target, lens_mm):
        cd = bpy.data.cameras.new(f"{name}_Data")
        cd.lens = lens_mm
        cd.clip_start = 0.05
        cd.clip_end = 100.0
        co = bpy.data.objects.new(name, cd)
        co.location = Vector(loc)
        co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        link_to_collection(co, col_studio)
        return co

    # Cam_01_Hero: Dynamic front-left 3/4 explosive sprint action pose matching reference sheet right view!
    cam_hero = add_camera("Cam_01_Hero",      ( 2.88, -3.28, 1.20), (0.00,  0.14, 1.02), 44.0)
    # Cam_02_Closeup: Magazine-cover 3/4 bust portrait framing FULL 0.244m head + flowing hair crown, sapphire eyes, clavicles, fist & FULL #4541 bib!
    cam_close = add_camera("Cam_02_Closeup",  ( 0.76, -2.14, 1.54), (-0.02, -0.14, 1.46), 44.0)
    # Cam_03_Topology: Opposite 3/4 full-figure quad wireframe topology camera
    cam_topo = add_camera("Cam_03_Topology",  (-2.82, -3.24, 1.20), (0.00,  0.12, 1.02), 44.0)
    # Cam_04_Structure: Pure right-to-left side biomechanical profile showing full sprint stride, hair & starting blocks!
    cam_prof = add_camera("Cam_04_Structure", ( 5.38,  0.22, 1.02), (0.00,  0.22, 1.00), 50.0)

    return cam_hero, cam_close, cam_topo, cam_prof


# ---------------------------------------------------------------------------
# Main Build Orchestrator
# ---------------------------------------------------------------------------

def build_scene(out_blend_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "CodaGeo4541_Sprinter_GT"

    col_names = [
        "01_Primary_Body",
        "02_Sub_Components",
        "03_Rig_And_Nodes",
        "04_Procedural_Shaders",
        "05_Studio_Rig",
    ]
    cols = {}
    for cn in col_names:
        c = bpy.data.collections.new(cn)
        scene.collection.children.link(c)
        cols[cn] = c

    tex_wrinkle = bpy.data.textures.new("Tex_Cloth_DynamicWrinkles", type="CLOUDS")
    tex_wrinkle.noise_scale = 0.095
    tex_wrinkle.noise_depth = 3

    mats = build_procedural_shaders(cols["04_Procedural_Shaders"])
    arm_obj, sprint_action = build_sprinter_armature(cols["03_Rig_And_Nodes"])
    body_obj, _, _, _ = build_sprinter_body(cols["01_Primary_Body"], arm_obj, mats)

    # Iconic 68-Lock Layered Sculpted Spiky Windswept Anime Hair (NO sunglasses, NO headband!)
    build_anime_spiky_hair(cols["02_Sub_Components"], arm_obj, mats["hair"], mats["ink_outline"])

    # Layered Modular Anime Sportswear & Accessories (all skinned to Armature_Sprinter_Rig!)
    build_conformed_singlet(cols["02_Sub_Components"], arm_obj, mats["jersey"], mats["waistband"], mats["ink_outline"], tex_wrinkle)
    build_race_bib_and_pins(cols["02_Sub_Components"], arm_obj, mats["bib"], mats["metal"])
    build_compression_shorts(cols["02_Sub_Components"], arm_obj, mats["spandex"], mats["waistband"], mats["ink_outline"], tex_wrinkle, body_obj=body_obj)
    build_sprint_shoes(
        cols["02_Sub_Components"], arm_obj,
        mats["shoe_upper"], mats["carbon"], mats["shoe_royal"],
        mats["shoe_laces"], mats["shoe_royal"], mats["metal"], mats["ink_outline"]
    )
    build_wrist_accessories(
        cols["02_Sub_Components"], arm_obj,
        mats["watch_case"], mats["watch_screen"], mats["watch_strap"],
        mats["terry"], mats["ink_outline"]
    )

    build_track_and_starting_block(
        cols["02_Sub_Components"], mats["tartan"], mats["paint"], mats["metal"], mats["rubber"]
    )
    build_gn_track_markings(cols["03_Rig_And_Nodes"], mats["paint"], mats["metal"], mats["tartan"])

    cam_hero, cam_close, cam_topo, cam_prof = build_studio_rig(cols["05_Studio_Rig"], mats["cyclorama"])
    scene.camera = cam_hero

    scene.frame_start = 1
    scene.frame_end = 32
    scene.render.fps = 24
    scene.frame_set(8)

    # Configure Blender 4.0.2 Cycles CPU + AgX + Transparent Bounces=16 (use_denoising=False — no OIDN!)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.sample_clamp_direct = 8.0
    scene.cycles.sample_clamp_indirect = 2.5
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 16

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    bpy.ops.file.pack_all()
    bpy.context.preferences.filepaths.save_version = 0
    out_abs = os.path.abspath(out_blend_path)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_abs)

    b1 = out_abs + "1"
    if os.path.exists(b1):
        os.remove(b1)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_mods = sum(len(o.modifiers) for o in bpy.data.objects)
    print(f"[build_gt] Saved {out_abs}")
    print(f"[build_gt] Collections ({len(scene.collection.children)}): {[c.name for c in scene.collection.children]}")
    print(f"[build_gt] Mesh objects: {len(mesh_objs)} | Live unapplied modifiers: {total_mods}")
    print(f"[build_gt] Armature bones: {len(arm_obj.data.bones)} | Action fcurves: {len(sprint_action.fcurves)}")


if __name__ == "__main__":
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
    else:
        args = []
    out_path = args[0] if args else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CodaGeo4541.blend")
    build_scene(out_path)
