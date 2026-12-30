# CodaGeo4541 — Anime-Inspired Olympic 100m Track Sprinter GT Deliverable

- **Order ID**: `#23554` (Task `#14541` — `[客户代发] GT 人物/人形角色·运动员角色·专家·#14541`)
- **Project Name**: `CodaGeo4541`
- **Master Scene**: `CodaGeo4541.blend` (Blender `4.0.2`, all data self-contained/packed, zero external images, zero paid addons, zero `.blend1` backups)
- **Complexity Tier**: Expert — 100% Original 1/7 Scale Japanese Anime-Inspired Sports Figure Character (Continuous All-Quad Athletic Body with 7.1-Head & 53% Leg Proportions + Sculpted Muscle Relief & AO/Pointiness Contour Shading + Layered 3D Anime Eyes/Lashes/Brows/Determined Mouth + 68-Lock Sculpted Spiky Windswept Hair + Cycles Backface-Culled Anime Ink Outlines + Full 30-Bone FK/IK Armature + 32-Frame Biomechanical 100m Sprint Cycle + Procedural Geometry Nodes + Layered Modular Competition Gear)
- **Original IP Notice**: 100% original anime-inspired sports character design authored procedurally from scratch in Blender Python with zero third-party copyrighted IP (see `LICENSES.md`).

---

## 1. Design Identity & High-Craft Anime Character Architecture

`CodaGeo4541` models a dynamic **7.1-head heroic anime Olympic 100m Track Sprinter** (`0.244m` head on `1.796m` standing height, `53%` athletic leg ratio) in an explosive 3/4 forward sprint drive off World Athletics starting blocks on a synthetic terracotta-red Mondo/Tartan running lane, styled with the clean proportions, sculpted muscle definition, and crisp surface craft of a collectible 1/7 Japanese PVC sports figure:

- **Continuous All-Quad Anime Athlete Body & Layered 3D Facial Assembly (`01_Primary_Body`, 4 objects)**:
  - **`Body_Sprinter_Base`**: Single watertight manifold all-quad half-mesh (`Mirror` + `Armature` Dual-Quaternion Preserve Volume + `Subsurf(levels=2)` + `Solidify` live `Outline_Ink` preserved unapplied; `64,032` evaluated vertices / `64,000` evaluated quad polygons including backface-culled ink hull). Sculpted heroic anime sprinter anatomy with prominent muscle relief: fuller cranium tapering into a crisp pointed V-jawline & chin over a muscular neck with sculpted sternocleidomastoid (SCM) V-tendons, deep suprasternal throat pit, prominent horizontal clavicles & subclavicular hollows, sculpted pectorals, sleek rounded deltoid caps with anatomical deltoid-bicep insertion groove, defined biceps/triceps, brachioradialis forearm flare, proportional curled 5-fingered sprint fists, long 53% legs with bold rectus femoris / vastus lateralis / VMO teardrop quads, sculpted patella kneecaps with lateral knee dimples, anterior shin ridge, dramatic twin gastrocnemius calves, lean Achilles tendon cord, and trim ankle malleoli.
  - **`Body_Eyes`**: Large mid-face contoured curved sclera backing (`Mat_Anime_EyeSclera` with cool upper-lid shadow band) + expressive curved multi-tone sapphire-cobalt / electric-cyan anime iris (`Mat_Anime_Iris_Sapphire` with deep midnight limbal ring, dark pupil, and luminous cyan lower crescent glow).
  - **`Body_Anime_EyeHighlights`**: Unmirrored directional twin pure-white specular catchlights (primary upper-left oval + secondary lower-right pin-dot gleaming cleanly on both eyes).
  - **`Body_Anime_Lashes_Brows`**: Bold sweeping 3D upper eyelash arches with sharp masculine shonen outer wings, sleek lower lash lines, delicate double-eyelid creases (*futae*), fiercely angled dark-navy eyebrows, and a razor-clean determined shonen anime mouth crease + lower-lip shadow dash.
- **Iconic 68-Lock Layered Sculpted Spiky Windswept Anime Hair & Modular Gear (`02_Sub_Components`, 28 selectable objects)**:
  - **68-Lock Sculpted Anime Hair (`Gear_Hair_BaseVolume`, `Gear_Hair_Spikes_Hero`)**: Full plush midnight-navy inner volume cap sealing crown, pre-ear temples, over-ear hairline, and nape seamlessly, layered with **68 individually sculpted Bezier tapered lenticular-section 3D hair locks** (16 asymmetrical varied-length sweeping forehead bangs & crown-bridging sheets, 14 lush pre-ear/sideburn/over-ear framing locks sealing the temples cleanly, 14 crown canopy & signature top *ahoge* tufts, 14 wide cohesive swept-back occipital ribbons, and 10 tapered nape locks) with dense near-tip ring packing (`t = 0.85, 0.93, 0.975`) so every lock keeps a razor-sharp anime blade tip after `Subsurf(1)`. No sunglasses and no headband — his expressive anime face and windswept silhouette are the focal centerpiece.
  - **Olympic Royal-Blue & Electric Volt-Lime Singlet (`Gear_Race_Singlet`, `Gear_Singlet_Trim`)**: Procedural royal-blue jersey with smooth sweeping electric volt-lime side speed panels and diagonal shoulder strap accents, live `Displace_Wrinkles`, `Solidify`, `Armature`, `Subsurf`, and `Outline_Ink`, paired with sleek 3D bound collar, armhole, and waist-hem piping.
  - **Procedural Racing Bib (`Gear_Race_Bib_4541`, `Gear_Bib_Pins`)**: 100% procedural node-math `#4541` white racing bib with dark ink border and 4 metallic corner safety pins (zero external image files).
  - **Compression Half-Tights (`Gear_Compression_Shorts`, `Gear_Shorts_Waistband`, `Gear_Shorts_HemCuffs`)**: Matte charcoal spandex half-tights with bold electric volt-lime lateral speed stripe, outward-only hip-flex wrinkles, elastic waistband, mid-thigh hem cuffs, conformal body-matched `u_warp` ring parameterization, and unified C1-continuous `_pelvis_thigh_blend()` skinning weights eliminating skin clipping across all 32 sprint frames.
  - **Electric Volt-Lime & Royal-Blue Carbon-Plate Track Spikes (`Gear_Sprint_Shoes_*`, `Gear_Track_Spikes_L/R`, `Gear_Track_ToeSpike_LR`)**: Sleek neon volt-lime uppers with royal-blue curved lateral swoosh & heel counter, white criss-cross laces, woven carbon Flyplate sole, and **7 stainless pyramidal track spikes per shoe** driven by live `Array` modifiers.
  - **Athletic Wrist Accessories (`Gear_Sweatband_R`, `Gear_Watch_Case`, `Gear_Watch_Strap`)**: Royal-blue terry wristband on the right wrist (`Forearm_R`) and sleek dark circular GPS sports watch with OLED face & perforated strap on the left wrist (`Forearm_L`).
  - **World Athletics Starting Block & Mondo/Tartan Track (`Prop_StartingBlock_*`, `Prop_Track_Lane_*`)**: Brushed-aluminum slotted rail (`Array` adjustment notches), twin angled aluminum pedals (`45°` front / `65°` rear) with ribbed vulcanized rubber pads, pinned onto a granular terracotta-red synthetic track lane with crisp white painted lines.

---

## 2. Scene Architecture (5 Semantic Collections)

| Collection | Objects | Contents & Live Modifiers |
|---|---:|---|
| `01_Primary_Body` | 4 | `Body_Sprinter_Base` (`MIRROR`, `ARMATURE`, `SUBSURF`, `SOLIDIFY`), `Body_Eyes` (`MIRROR`, `ARMATURE`, `SUBSURF`), `Body_Anime_EyeHighlights` (`ARMATURE`, `SUBSURF`), `Body_Anime_Lashes_Brows` (`MIRROR`, `ARMATURE`, `SUBSURF`) |
| `02_Sub_Components` | 28 | `Gear_Hair_BaseVolume` + `Gear_Hair_Spikes_Hero` (68 locks), royal-blue/volt singlet + trim, `#4541` bib + pins, charcoal/volt compression shorts + waistband/cuffs, volt/blue track spikes + `ARRAY` metal pins, right blue wristband, left GPS watch, 45°/65° starting blocks, Tartan track lane |
| `03_Rig_And_Nodes` | 2 | `Armature_Sprinter_Rig` (30 bones, 4 IK + 10 Limit Rotation constraints, 32-frame `Action_Sprint_Cycle`) + `GN_Track_Studs_And_Markings` (`GN_TrackLane_Procedural` live `NODES` modifier, `3,336` eval verts) |
| `04_Procedural_Shaders` | 8 | 25 100% procedural shaders (including Cycles backface-culled `Mat_Anime_InkOutline`) + 8 hidden-from-render (`hide_render=True`, all ray visibilities `False`) shader swatch preview spheres |
| `05_Studio_Rig` | 10 | Bright wrap-around 1/7 figure studio cyclorama (`#D8DDE6` to `#EEF1F5`), 5 studio Area lights calibrated to a dramatic 4:1 directional sculpting key-to-fill ratio with twin high-energy rim backlights & overhead hair halo, and 4 named preset cameras (`Cam_01_Hero`, `Cam_02_Closeup`, `Cam_03_Topology`, `Cam_04_Structure`) |

---

## 3. Rigging, Biomechanics & Procedural Shaders

- **30-Bone FK/IK Armature (`Armature_Sprinter_Rig`)**:
  - Core deform hierarchy: `Pelvis` → `Spine` → `Chest` → `Neck` → `Head`; mirrored `Shoulder_L/R` → `UpperArm_L/R` → `Forearm_L/R` → `Hand_L/R`; mirrored `Thigh_L/R` → `Shin_L/R` → `Foot_L/R` → `Toe_L/R`.
  - IK & Pole controllers parented to `Root`: `IK_Foot_L/R`, `Pole_Knee_L/R`, `IK_Hand_L/R`, `Pole_Elbow_L/R` with rest-calibrated pole angles (zero rest twist) and `LIMIT_ROTATION` constraints on 10 bones.
  - **Unified C1-Continuous Hip Skinning (`_pelvis_thigh_blend`)**: Single analytical pelvis-to-thigh blend shared by torso, leg, and compression-shorts meshes with exact `100% Pelvis` symmetry on `x = 0`, preventing groin quad inversion and eliminating skin clipping across extreme 95° hip flexion.
  - **32-Frame Cyclic Sprint Action (`Action_Sprint_Cycle`, frames 1–32, 66 F-curves, 1,320 keyframes)**: ~24° dynamic anime sprint drive lean, high forward knee drive, explosive rear triple-extension push-off, front arm driving forward (~74° elbow punch), trailing arm sweeping naturally backward & downward (~128° follow-through tucked cleanly in the sagittal sprint plane — zero lateral winging), and counter-tilted head locked forward. Default presentation frame is **Frame 8** (hero airborne mid-flight stride).
- **25 100% Procedural Shaders (Zero Image Textures)**:
  - `Mat_Anime_InkOutline`: Cycles backface-culled inverted-hull outline (`(1 - Geometry.Backfacing) * LightPath.Is_Camera_Ray` mixing `Transparent BSDF` and deep charcoal-indigo `#171B2B` `Diffuse BSDF`) driven by live unapplied `Solidify` modifiers (`Outline_Ink`, `transparent_max_bounces=16`), producing crisp manga/figure contours with zero shadow acne or GI darkening.
  - `Mat_Skin_AnimePVC`: Luminous warm porcelain-peach 1/7 PVC figure skin (`Roughness=0.58`, `Specular IOR Level=0.22`, subtle `Subsurface Weight=0.08`), pairing dual-scale `AmbientOcclusion` (`0.17m` soft + `0.085m` tight local) with calibrated `Geometry.Pointiness` (`0.493..0.4994` concave / `0.5012..0.5095` convex) to blend warm terracotta-peach (`#C9876B`) into sculpted muscle crevices (collarbones, SCM tendons, deltoid-bicep seam, elbow creases, kneecap dimples, calf/Achilles grooves), plus UV cheek blush, nose-bridge/tip shadow, clavicle accent, and crisp under-chin neck shadow.
  - `Mat_Hair_AnimeNavy`: Deep midnight-navy gradient roots-to-tips with procedural strand wave variation and crisp horizontal anime angel-ring specular highlight band (`Z ≈ 1.748m`).
  - `Mat_Anime_EyeSclera`, `Mat_Anime_Iris_Sapphire`, `Mat_Anime_EyeHighlight`, `Mat_Anime_LashBrow`, `Mat_Anime_FaceLine`, `Mat_Jersey_CobaltVolt`, `Mat_Bib_4541_Procedural`, `Mat_Compression_Spandex`, `Mat_Shoe_VoltMesh`, `Mat_Shoe_RoyalAccent`, `Mat_Shoe_CarbonPlate`, `Mat_Tartan_Track`, `Mat_Metal_BrushedAluminum`, `Mat_Studio_Cyclorama`, etc.

---

## 4. Audit & Verification Summary

Verified programmatically with Blender `4.0.2` (Cycles `CPU`, `use_denoising=False` — system Blender compiled without OIDN, `AgX - Punchy`, `samples=96`, `adaptive_threshold=0.015`, `sample_clamp_direct=8.0`, `sample_clamp_indirect=2.5`, `max_bounces=8`, `transparent_max_bounces=16`, `1280x720`):

| Metric | Value | Status |
|---|---:|---|
| Top-Level Collections | `5` (exact canonical names) | PASS |
| Missing External Files | `0` (`0` Image Texture nodes, `0` paid addons, `0` PII) | PASS |
| Distinct Mesh Objects | `42` (`34` visible in render, req `>= 18`) | PASS |
| Unapplied Live Modifiers | `113` (req `>= 24`) | PASS |
| Core Body (`Body_Sprinter_Base`) | `MIRROR`, `ARMATURE`, `SUBSURF`, `SOLIDIFY` (`64,032` verts / `64,000` quads) | PASS |
| Armature (`Armature_Sprinter_Rig`) | `30` bones, `4` IK, `10` Limit Rotation, `1,320` keyframes | PASS |
| Geometry Nodes (`GN_TrackLane_Procedural`) | Active unapplied `NODES` modifier (`3,336` eval verts) | PASS |
| Task A (Sub-Component Hide & Integrity) | `baseline=FAIL` → `target=PASS` (`-33,224` eval verts, `-0.90302m` Y bbox contraction) | PASS |
| Task B (32-Frame Sprint Stride Verification) | `baseline=FAIL` → `target=PASS` (`0` NaN/Inf, `f1→f16 max_disp=0.92456m`, `rms=0.41335m`, `shoe_min_z >= 0.0046m`, exact contralateral swap, zero shorts clipping) | PASS |

---

## 5. Reproduction & Verification Commands

```bash
# 1. Deterministically rebuild CodaGeo4541.blend from scratch
blender --background --python scripts/build_gt.py -- CodaGeo4541.blend

# 2. Run structural & provenance GT audit (writes reports/gt_audit.json)
blender --background CodaGeo4541.blend --python scripts/inspect_gt.py -- --out reports/gt_audit.json --check-provenance

# 3. Verify Derived Tasks A & B and render Task B comparison frames (writes reports/derived_tasks_report.json)
blender --background CodaGeo4541.blend --python scripts/verify_derived_tasks.py -- --out reports/derived_tasks_report.json

# 4. Render all 4 studio Cycles views (1280x720, 96 samples, CPU, use_denoising=False)
blender --background CodaGeo4541.blend --python scripts/render_views.py

# 5. Verify cryptographic file integrity
sha256sum -c SHA256SUMS
```

---

## 6. Rendered Visual Documentation (`renders/`)

- `renders/01_hero_main.png` — `Cam_01_Hero` (Frame 8 dynamic 3/4 airborne anime sprint action shot with 7.1-head proportions, sculpted musculature, fluid arm sweep, starting blocks & Mondo/Tartan track on bright studio cyclorama)
- `renders/02_detail_closeup.png` — `Cam_02_Closeup` (Frame 8 anime character portrait: 68-lock flowing dark-navy hair with sealed temples & asymmetrical swept bangs, piercing sapphire-cyan eyes with twin catchlights, fierce angled brows, determined anime mouth crease, sculpted clavicles/deltoids, royal-blue/volt singlet, `#4541` bib, wristband & GPS watch)
- `renders/03_wireframe_topology.png` — `Cam_03_Topology` (Frame 8 real in-memory all-quad wireframe overlay on studio clay with outline hull cleanly hidden)
- `renders/04_structure_profile.png` — `Cam_04_Structure` (Frame 8 pure side biomechanical profile with in-memory 32-frame ankle stride trajectory arcs & IK pole gizmos)
- `renders/task_b_frame01_drive.png` — Task B Frame 1 drive phase (left high-knee lead, right rear push-off, right arm forward)
- `renders/task_b_frame16_opposite.png` — Task B Frame 16 opposite drive phase (right high-knee lead, left rear push-off, left arm forward, verified zero inner-thigh/groin clipping)
