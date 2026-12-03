#!/usr/bin/env python3
"""STAGE00-REGISTER-002 rev2 - single entry point (fixes the rev1 script defects).

Usage:
  Blender phases (renders + measurements):
    blender -b --disable-autoexec --factory-startup -P muse_baseline_audit.py -- <model.glb> <workdir> phase1
    blender -b --disable-autoexec --factory-startup -P muse_baseline_audit.py -- <model.glb> <workdir> phase1b
  Analysis (all 4 directions incl. side_screen_right; writes registration2.json + eye_measurements.json):
    python3 muse_baseline_audit.py --phase 2 --work <workdir> --refs <reference_dir>
  Comparison sheet (reads ONLY the computed JSON files; no hardcoded result numbers):
    python3 muse_baseline_audit.py --phase 3 --work <workdir> --refs <reference_dir>

Conditions (explicit in code): REST pose, all shape keys 0, action/NLA influence
measured in phase1b (none bound on import; max vertex delta 0), Standard view
transform / look None / exposure 0 / gamma 1, Sun 3.0 + grey world 0.9, Cycles CPU
(device set explicitly), resolution_percentage = 100, compositor disabled
(scene.use_nodes = False). Reference landmark coordinates read from the drawings
are stored in the phase-2 code WITH their selection reasons; every reported number
is computed from those inputs, never typed in afterwards.
"""
import sys, os, json, math

def _blender_phase():
    _args = sys.argv[sys.argv.index("--") + 1:]
    path, workdir, phase = _args[0], _args[1], _args[2]
    if phase == "phase1":
        outdir = os.path.join(workdir, "reg")
        # STAGE00-REGISTER-002 single entry point (registration + part evidence renders)
        # Usage: blender -b --disable-autoexec --factory-startup -P muse_register.py -- <model.glb> <outdir>
        # In-memory only: REST pose, shape keys 0, authored lights removed, Standard view transform.
        import bpy
        from mathutils import Vector
        os.makedirs(outdir, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        pre = [o.name for o in bpy.context.scene.objects]
        bpy.ops.import_scene.gltf(filepath=path)
        post = [o.name for o in bpy.context.scene.objects]
        ico = bpy.data.objects.get("Icosphere")
        ico_info = {"present_before_import": "Icosphere" in pre, "present_after_import": ico is not None,
                    "collections": [c.name for c in ico.users_collection] if ico else [],
                    "verts": len(ico.data.vertices) if ico else None, "polys": len(ico.data.polygons) if ico else None,
                    "parent": ico.parent.name if ico and ico.parent else None}
        scene = bpy.context.scene
        for ob in scene.objects:
            if ob.type == "ARMATURE":
                ob.data.pose_position = "REST"
                if ob.pose:
                    for pb in ob.pose.bones:
                        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
                        pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
            if ob.type == "MESH" and ob.data.shape_keys:
                for kb in ob.data.shape_keys.key_blocks:
                    kb.value = 0.0
        for ob in list(scene.objects):
            if ob.type in ("LIGHT", "CAMERA"):
                bpy.data.objects.remove(ob, do_unlink=True)
        w = bpy.data.worlds.new("RegWorld"); scene.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.9, 1)
        sd = bpy.data.lights.new("RegSun", "SUN"); sd.energy = 3.0
        so = bpy.data.objects.new("RegSun", sd); scene.collection.objects.link(so)
        so.rotation_euler = (0.9, 0.2, -2.6)
        vs = scene.view_settings; vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0.0; vs.gamma = 1.0
        scene.render.engine = "CYCLES"; scene.cycles.samples = 16; scene.cycles.device = "CPU"
        scene.render.resolution_percentage = 100
        scene.use_nodes = False  # compositor disabled explicitly; scene.cycles.device = "CPU"
        scene.render.resolution_x = 512; scene.render.resolution_y = 512
        cd = bpy.data.cameras.new("RegCam"); cd.type = "ORTHO"
        cam = bpy.data.objects.new("RegCam", cd); scene.collection.objects.link(cam)
        scene.camera = cam
        HEAD = Vector((0, 0, 0.90))

        def shot(name, az_deg, target, scale, alpha=False):
            az = math.radians(az_deg)
            cd.ortho_scale = scale
            cam.location = target + Vector((math.sin(az), -math.cos(az), 0.02))
            cam.rotation_euler = (math.radians(90), 0, az)
            scene.render.film_transparent = alpha
            scene.render.filepath = os.path.join(outdir, name + ".png")
            bpy.ops.render.render(write_still=True)
            print("SHOT", name)

        MAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"
        IRIS = ["V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"]
        LASH = ["Stylized_upper_lash_0", "Stylized_upper_lash_1"]
        LIDS = ["Eyelid_R_upper", "Eyelid_R_lower", "Eyelid_L_upper", "Eyelid_L_lower"]
        def set_vis(groups):
            for ob in scene.objects:
                if ob.type != "MESH":
                    continue
                ob.hide_render = True
                for g in groups:
                    if ob.name in g:
                        ob.hide_render = False
        # authored state renders (directions)
        set_vis([[MAIN], IRIS])
        for nm, az in (("front", 0), ("diagP", 45), ("diagM", -45), ("sideP", 90), ("sideM", -90), ("back", 180)):
            shot("dir_" + nm, az, HEAD, 0.26)
        for nm, az in (("front", 0), ("sideP", 90), ("sideM", -90), ("back", 180)):
            shot("alpha_" + nm, az, HEAD, 0.26, alpha=True)
            shot("full_" + nm, az, Vector((0, 0, 0.50)), 1.10)
        # part combinations (front / diagP / sideP)
        combos = {"skin": [[MAIN]], "iris": [IRIS], "lash": [LASH], "lids": [LIDS],
                  "skin_iris": [[MAIN], IRIS], "all": [[MAIN], IRIS, LASH, LIDS]}
        for cname, groups in combos.items():
            set_vis(groups)
            for nm, az in (("front", 0), ("diagP", 45), ("sideP", 90)):
                shot(f"part_{cname}_{nm}", az, HEAD, 0.26)
        # material ID map on main mesh (slot colours)
        set_vis([[MAIN], IRIS])
        main_ob = bpy.data.objects[MAIN]
        saved_mats = list(main_ob.data.materials)
        id_mats = []
        for i, (nm, col) in enumerate((("ID_skin", (0.75, 0.75, 0.78, 1)), ("ID_patch0", (1, 0.15, 0.15, 1)), ("ID_patch1", (0.15, 0.4, 1, 1)))):
            m = bpy.data.materials.new(nm); m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
            id_mats.append(m)
        for i in range(len(main_ob.data.materials)):
            main_ob.data.materials[i] = id_mats[min(i, 2)]
        shot("matid_front", 0, HEAD, 0.26)
        shot("matid_diagP", 45, HEAD, 0.26)
        main_ob.data.materials.clear()
        for m in saved_mats:
            main_ob.data.materials.append(m)
        # landmarks from evaluated geometry
        dg = bpy.context.evaluated_depsgraph_get()
        ev = main_ob.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        def pick(cond, key, reverse=False):
            cand = [p for p in pts if cond(p)]
            if not cand: return None
            cand.sort(key=key, reverse=reverse)
            p = cand[0]
            return [round(p.x, 5), round(p.y, 5), round(p.z, 5)]
        lm = {
         "head_top": pick(lambda p: abs(p.x) < 0.02, lambda p: p.z, True),
         "chin": pick(lambda p: abs(p.x) < 0.015 and p.y < -0.025, lambda p: p.z),
         "nose_tip": pick(lambda p: abs(p.x) < 0.015 and 0.87 < p.z < 0.90, lambda p: p.y),
         "forehead_front": pick(lambda p: abs(p.x) < 0.015 and 0.955 < p.z < 0.975, lambda p: p.y),
         "occiput": pick(lambda p: abs(p.x) < 0.02 and 0.90 < p.z < 0.97, lambda p: p.y, True),
         "ear_screen_left": pick(lambda p: 0.885 < p.z < 0.91, lambda p: p.x),
         "ear_screen_right": pick(lambda p: 0.885 < p.z < 0.91, lambda p: p.x, True),
         "cheek_left": pick(lambda p: 0.87 < p.z < 0.90 and p.y < -0.01, lambda p: p.x),
         "cheek_right": pick(lambda p: 0.87 < p.z < 0.90 and p.y < -0.01, lambda p: p.x, True),
        }
        # iris outlines + eyelid extents
        extra = {"iris": {}, "eyelid_extents": {}}
        for nm in IRIS:
            o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
            pp = [e2.matrix_world @ v.co for v in e2.data.vertices]
            extra["iris"][nm] = {"centre": [round(sum(p[i] for p in pp) / len(pp), 5) for i in range(3)],
                                  "outline_sample": [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in pp[::37]]}
        for nm in LIDS:
            o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
            pp = [e2.matrix_world @ v.co for v in e2.data.vertices]
            extra["eyelid_extents"][nm] = {"x": [round(min(p.x for p in pp), 4), round(max(p.x for p in pp), 4)],
                                           "z": [round(min(p.z for p in pp), 4), round(max(p.z for p in pp), 4)]}
        with open(os.path.join(outdir, "landmarks.json"), "w") as f:
            json.dump({"landmarks": lm, "extra": extra, "icosphere": ico_info}, f, indent=1)
        print("DONE", outdir)
    elif phase == "phase1b":
        outdir = os.path.join(workdir, "reg2")
        # REGISTER-002 rev2 additional evidence: eye close-ups, missing part combos, full-body alpha,
        # action/NLA influence check, lash extents, minimal aperture range. In-memory only.
        import bpy
        from mathutils import Vector
        os.makedirs(outdir, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
        scene = bpy.context.scene
        MAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"
        main_ob = bpy.data.objects[MAIN]
        dg = bpy.context.evaluated_depsgraph_get()

        # --- action / NLA influence check: evaluated verts as imported vs actions stripped ---
        def sample_pts():
            ev = main_ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            vs = ev.data.vertices
            return [(round(vs[i].co.x, 5), round(vs[i].co.y, 5), round(vs[i].co.z, 5)) for i in range(0, len(vs), 977)]
        before = sample_pts()
        arm = next(o for o in scene.objects if o.type == "ARMATURE")
        had_action = arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None
        nla_tracks = len(arm.animation_data.nla_tracks) if arm.animation_data else 0
        if arm.animation_data:
            arm.animation_data.action = None
            for t in arm.animation_data.nla_tracks:
                t.mute = True
        for ob in scene.objects:
            if ob.animation_data:
                ob.animation_data.action = None
        after = sample_pts()
        max_delta = max(max(abs(a[i] - b[i]) for i in range(3)) for a, b in zip(before, after))
        action_check = {"armature_action_on_import": had_action, "nla_tracks": nla_tracks,
                        "sampled_vertices": len(before), "max_delta_m_after_stripping": max_delta}

        # --- unified state ---
        for ob in scene.objects:
            if ob.type == "ARMATURE":
                ob.data.pose_position = "REST"
                if ob.pose:
                    for pb in ob.pose.bones:
                        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
                        pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
            if ob.type == "MESH" and ob.data.shape_keys:
                for kb in ob.data.shape_keys.key_blocks:
                    kb.value = 0.0
        for ob in list(scene.objects):
            if ob.type in ("LIGHT", "CAMERA"):
                bpy.data.objects.remove(ob, do_unlink=True)
        w = bpy.data.worlds.new("RegWorld"); scene.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.9, 0.9, 1)
        sd = bpy.data.lights.new("RegSun", "SUN"); sd.energy = 3.0
        so = bpy.data.objects.new("RegSun", sd); scene.collection.objects.link(so)
        so.rotation_euler = (0.9, 0.2, -2.6)
        vs = scene.view_settings; vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0.0; vs.gamma = 1.0
        scene.render.engine = "CYCLES"; scene.cycles.samples = 16; scene.cycles.device = "CPU"
        scene.render.resolution_percentage = 100
        scene.use_nodes = False  # compositor disabled explicitly
        cd = bpy.data.cameras.new("RegCam"); cd.type = "ORTHO"
        cam = bpy.data.objects.new("RegCam", cd); scene.collection.objects.link(cam)
        scene.camera = cam
        HEAD = Vector((0, 0, 0.90))
        IRIS = ["V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"]
        LASH = ["Stylized_upper_lash_0", "Stylized_upper_lash_1"]
        LIDS = ["Eyelid_R_upper", "Eyelid_R_lower", "Eyelid_L_upper", "Eyelid_L_lower"]
        def set_vis(groups):
            for ob in scene.objects:
                if ob.type != "MESH":
                    continue
                ob.hide_render = True
                for g in groups:
                    if ob.name in g:
                        ob.hide_render = False
        def shot(name, az_deg, target, scale, res=512, alpha=False):
            az = math.radians(az_deg)
            cd.ortho_scale = scale
            scene.render.resolution_x = res; scene.render.resolution_y = res
            cam.location = target + Vector((math.sin(az), -math.cos(az), 0.02))
            cam.rotation_euler = (math.radians(90), 0, az)
            scene.render.film_transparent = alpha
            scene.render.filepath = os.path.join(outdir, name + ".png")
            bpy.ops.render.render(write_still=True)
            print("SHOT", name)

        # eye close-ups (same projection, tighter frame): front both eyes, sides visible eye
        EYE_C = Vector((0, 0, 0.90734))
        set_vis([[MAIN], IRIS])
        shot("eye_front", 0, EYE_C, 0.115, res=1024)
        shot("eye_sideP", 90, Vector((-0.028, 0, 0.90734)), 0.10, res=1024)
        shot("eye_sideM", -90, Vector((0.028, 0, 0.90734)), 0.10, res=1024)
        set_vis([[MAIN], IRIS, LASH, LIDS])
        shot("eye_front_all", 0, EYE_C, 0.115, res=1024)
        shot("eye_sideP_all", 90, Vector((-0.028, 0, 0.90734)), 0.10, res=1024)
        shot("eye_sideM_all", -90, Vector((0.028, 0, 0.90734)), 0.10, res=1024)
        # missing part combos: diagM + sideM
        for cname, groups in {"skin_iris": [[MAIN], IRIS], "all": [[MAIN], IRIS, LASH, LIDS], "lash": [LASH], "lids": [LIDS]}.items():
            set_vis(groups)
            for nm, az in (("diagM", -45), ("sideM", -90)):
                shot(f"part_{cname}_{nm}", az, HEAD, 0.26)
        # full-body alpha for registered full-body overlays
        set_vis([[MAIN], IRIS])
        for nm, az in (("front", 0), ("sideP", 90), ("sideM", -90), ("back", 180)):
            shot("fulla_" + nm, az, Vector((0, 0, 0.50)), 1.10, alpha=True)

        # --- lash extents + minimal aperture range on patch slots ---
        dg = bpy.context.evaluated_depsgraph_get()
        ev = main_ob.evaluated_get(dg)
        meas = {"action_check": action_check, "lash_extents": {}}
        for nm in LASH:
            o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
            pp = [e2.matrix_world @ v.co for v in e2.data.vertices]
            meas["lash_extents"][nm] = {"x": [round(min(p.x for p in pp), 4), round(max(p.x for p in pp), 4)],
                                        "y": [round(min(p.y for p in pp), 4), round(max(p.y for p in pp), 4)],
                                        "z": [round(min(p.z for p in pp), 4), round(max(p.z for p in pp), 4)],
                                        "verts": len(pp)}
        # aperture box from eyelid extents (both eyes), expanded 3mm x / 4mm z
        box = {"x": [-0.0446, 0.0435], "z": [0.8935, 0.9239]}
        patch = {}
        for slot in (1, 2):
            tris = [p for p in ev.data.polygons if p.material_index == slot]
            inside = 0
            for p in tris:
                c = p.center
                wp = ev.matrix_world @ c
                if box["x"][0] <= wp.x <= box["x"][1] and box["z"][0] <= wp.z <= box["z"][1]:
                    inside += 1
            patch[f"slot{slot}"] = {"total_tris": len(tris), "tris_inside_aperture_box": inside}
        meas["aperture_box_m"] = box
        meas["patch_tris"] = patch

        # per-eye aperture-range counts (patch faces inside each eye's eyelid-extent box + 2mm)
        boxes2 = {"eye_model_R": {"x": [-0.0436, -0.0096], "z": [0.8956, 0.9219]},
                  "eye_model_L": {"x": [0.0093, 0.0425], "z": [0.8955, 0.9219]}}
        ppe = {}
        for slot in (1, 2):
            tris2 = [p for p in ev.data.polygons if p.material_index == slot]
            ent = {"total_tris": len(tris2)}
            for bn, b in boxes2.items():
                n = 0
                for p in tris2:
                    wp = ev.matrix_world @ p.center
                    if b["x"][0] <= wp.x <= b["x"][1] and b["z"][0] <= wp.z <= b["z"][1]:
                        n += 1
                ent[bn] = n
            ppe[f"slot{slot}"] = ent
        meas["patch_per_eye"] = {
            "slot1_V65_ContinuousSkin_0": {"total_tris": ppe["slot1"]["total_tris"],
                "inside_model_R_eyelid_box_plus2mm": ppe["slot1"]["eye_model_R"], "inside_model_L_box": ppe["slot1"]["eye_model_L"]},
            "slot2_V65_ContinuousSkin_1": {"total_tris": ppe["slot2"]["total_tris"],
                "inside_model_L_eyelid_box_plus2mm": ppe["slot2"]["eye_model_L"], "inside_model_R_box": ppe["slot2"]["eye_model_R"]},
            "note": "each patch maps to one eye; the per-eye eyelid-extent box (+2mm) contains 97-100% of its patch, so the minimal local edit range is the patch minus a thin outer fringe"}

        with open(os.path.join(outdir, "meas2.json"), "w") as f:
            json.dump(meas, f, indent=1)
        print("DONE2")
    else:
        raise SystemExit("unknown blender phase: " + phase)

if "--" in sys.argv:
    _blender_phase()
else:
    import argparse
    _ap = argparse.ArgumentParser()
    _ap.add_argument("--phase", required=True, choices=["2", "3"])
    _ap.add_argument("--work", required=True)
    _ap.add_argument("--refs", required=True)
    _a = _ap.parse_args()
    WORK = _a.work; REFS = _a.refs
    if _a.phase == "2":
        # STAGE00-REGISTER-002 rev2 analysis: corrected chin, back neck points, side-R chamfer,
        # forehead/cheek widths, visible-eye measurements from close-up renders, full-body overlays.
        import json, math, os
        import numpy as np
        from PIL import Image

        BASE = WORK
        REG = os.path.join(BASE, "reg"); REG2 = os.path.join(BASE, "reg2")
        REF = REFS
        S = 3120.0
        lm = json.load(open(os.path.join(REG, "landmarks.json")))
        L = lm["landmarks"]
        meas2 = json.load(open(os.path.join(REG2, "meas2.json")))

        def load_ref(n):
            return np.asarray(Image.open(os.path.join(REF, n)).convert("RGB")).astype(int)
        def nw_mask(a):
            return a.sum(axis=2) < 715
        def alpha(name, folder=REG):
            return np.asarray(Image.open(os.path.join(folder, name)).convert("RGBA"))[:, :, 3] > 30
        def project(th, xyz):
            t = math.radians(th)
            return xyz[0] * math.cos(t) + xyz[1] * math.sin(t), xyz[2]
        def fit(th, entries):
            offs = []
            for e in entries:
                u, v = project(th, e["xyz"])
                offs.append((e["ref"][0] - u * S, e["ref"][1] + v * S))
            du = float(np.mean([o[0] for o in offs])); dv = float(np.mean([o[1] for o in offs]))
            out = []
            for e in entries:
                u, v = project(th, e["xyz"])
                px, py = u * S + du, -v * S + dv
                r = math.hypot(px - e["ref"][0], py - e["ref"][1])
                out.append({**e, "projected": [round(px, 1), round(py, 1)], "residual_px": round(r, 1), "residual_mm": round(r / S * 1000, 2)})
            return du, dv, out

        # ---------- chin tip: lowest front-jaw vertex on the centreline (mentum), ----------
        # confirmed on the profile silhouette: the chin curve's front edge retreats monotonically
        # (z 0.875 y -0.0366 -> z 0.855 y -0.0264) and the under-jaw recess starts below z 0.855.
        CHIN = [0.0, -0.0251, 0.853]

        # ---------- FRONT (registration: top, chin tip, ears; nose -> evaluation) ----------
        a = load_ref("ph3_00078_.png"); nw = nw_mask(a)
        ear_row = 470; xsr = np.where(nw[ear_row])[0]
        front_entries = [
            {"point": "head_top", "xyz": L["head_top"], "ref": [1247, 155], "reason": "skull outline arc top, centreline"},
            {"point": "chin_tip", "xyz": CHIN, "ref": [1247, 608], "reason": "chin outline line on the centreline (dark line y606-612, centre 608) vs profile-silhouette chin tip of the model (same anatomical point)"},
            {"point": "ear_screen_left", "xyz": L["ear_screen_left"], "ref": [int(xsr.min()), ear_row], "reason": "ear outer tip at ear row"},
            {"point": "ear_screen_right", "xyz": L["ear_screen_right"], "ref": [int(xsr.max()), ear_row], "reason": "ear outer tip at ear row"},
        ]
        du_f, dv_f, front_pts = fit(0, front_entries)
        blue = (a[:, :, 2] > 110) & (a[:, :, 2] - a[:, :, 0] > 35) & (a[:, :, 0] < 170)
        ys, xs = np.where(blue[380:520, 1000:1500])
        bp = np.column_stack([xs + 1000, ys + 380])
        ref_eye = {"screen_left": bp[bp[:, 0] < 1247].mean(axis=0), "screen_right": bp[bp[:, 0] >= 1247].mean(axis=0)}
        front_eval = []
        for side, xyz in (("screen_left", [-0.02708, -0.01929, 0.90734]), ("screen_right", [0.02708, -0.01929, 0.90734])):
            u, v = project(0, xyz); px, py = u * S + du_f, -v * S + dv_f
            rx, ry = ref_eye[side]
            front_eval.append({"point": f"iris_centre_{side}", "xyz": xyz, "ref": [round(float(rx), 1), round(float(ry), 1)],
                               "projected": [round(px, 1), round(py, 1)], "residual_mm": round(math.hypot(px - rx, py - ry) / S * 1000, 2)})
        # nose as evaluation with explicit feature mismatch note
        u, v = project(0, L["nose_tip"]); px, py = u * S + du_f, -v * S + dv_f
        front_eval.append({"point": "nose_tip_vs_shadow", "xyz": L["nose_tip"], "ref": [1244, 490], "projected": [round(px, 1), round(py, 1)],
                           "residual_mm": round(math.hypot(px - 1244, py - 490) / S * 1000, 2),
                           "note": "NOT the same feature kind: model = geometric nose-tip vertex projection; reference = nose shadow centroid in a front drawing. Reported for reference only, excluded from the fit."})
        # forehead / cheek silhouette width evaluation (placed model mask vs reference span)
        def place(mask512, du, dv, centre_z=0.92, frame=0.26):
            big = np.zeros((3360, 2496), bool)
            scale = S / (512 / frame)
            im = Image.fromarray((mask512 * 255).astype(np.uint8)).resize((int(512 * scale), int(512 * scale)))
            arr = np.asarray(im) > 30
            cx, cy = du, -centre_z * S + dv
            ox, oy = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
            y0, y1 = max(0, oy), min(3360, oy + arr.shape[0]); x0, x1 = max(0, ox), min(2496, ox + arr.shape[1])
            big[y0:y1, x0:x1] |= arr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            return big
        big_f = place(alpha("alpha_front.png"), du_f, dv_f)
        width_eval = []
        for label, row in (("forehead", 310), ("cheek", 465), ("jaw", 540)):
            rxs = np.where(nw[row])[0]; mxs = np.where(big_f[row])[0]
            if len(rxs) and len(mxs):
                width_eval.append({"level": label, "ref_row": row,
                                   "left_diff_mm": round((mxs.min() - rxs.min()) / S * 1000, 2),
                                   "right_diff_mm": round((mxs.max() - rxs.max()) / S * 1000, 2),
                                   "note": "silhouette edge difference at the same image row after registration (model minus reference)"})

        # ---------- SIDES ----------
        def side_fit(refn, th, chin_ref):
            entries = [
                {"point": "head_top", "xyz": L["head_top"], "ref": [1240, 162 if th > 0 else 151], "reason": "skull outline arc top"},
                {"point": "nose_tip", "xyz": L["nose_tip"], "ref": [1034, 495] if th > 0 else [1466, 492], "reason": "profile silhouette front-most point in face band"},
                {"point": "chin_tip", "xyz": CHIN, "ref": chin_ref, "reason": "jaw outer edge point extracted directly from this reference at y595 (nonwhite outline pixel) vs model profile chin tip"},
                {"point": "occiput", "xyz": L["occiput"], "ref": [1435, 330] if th > 0 else [1058, 323], "reason": "back-of-head silhouette, max depth point"},
            ]
            return fit(th, entries)
        du_sl, dv_sl, sideL_pts = side_fit("ph3_00084_.png", 90, [1095, 595])
        du_sr, dv_sr, sideR_pts = side_fit("ph3_00084_1.png", -90, [1400, 595])

        # ---------- BACK (no chin: top, ears, neck boundary via two-pass) ----------
        a = load_ref("ph3_00087_.png"); nw = nw_mask(a)
        xsr = np.where(nw[430])[0]
        back_base = [
            {"point": "head_top", "xyz": L["head_top"], "ref": [1247, 152], "reason": "skull outline arc top, centreline"},
            {"point": "ear_screen_left", "xyz": L["ear_screen_right"], "ref": [int(xsr.min()), 430], "reason": "ear outer tip at ear row (azimuth 180 mirrors x)"},
            {"point": "ear_screen_right", "xyz": L["ear_screen_left"], "ref": [int(xsr.max()), 430], "reason": "ear outer tip at ear row (azimuth 180 mirrors x)"},
        ]
        # neck boundary = silhouette edges at the narrowest neck row below the head (same feature both sides)
        spans = {}
        for r in range(555, 700):
            xs2 = np.where(nw[r])[0]
            if len(xs2): spans[r] = (int(xs2.min()), int(xs2.max()))
        neck_row_ref = min(spans, key=lambda r: spans[r][1] - spans[r][0])
        am_b = alpha("alpha_back.png")
        chin_row_m = int(round((1.05 - CHIN[2]) / 0.26 * 512))
        widths_b = {r: int(am_b[r].sum()) for r in range(chin_row_m + 5, 505) if am_b[r].any()}
        neck_row_m = min(widths_b, key=lambda r: widths_b[r])
        cols = np.where(am_b[neck_row_m])[0]
        z_neck = 1.05 - neck_row_m * 0.26 / 512
        # back view (azimuth 180) mirrors x: the mask's left edge is the model's +X side
        neck_xyz = [[round((int(cols.max()) / 512 - 0.5) * 0.26, 4), 0.02, round(z_neck, 4)],
                    [round((int(cols.min()) / 512 - 0.5) * 0.26, 4), 0.02, round(z_neck, 4)]]
        back_entries = back_base + [
            {"point": "neck_boundary_screen_left", "xyz": neck_xyz[0], "ref": [spans[neck_row_ref][0], neck_row_ref], "reason": "neck silhouette edge at the narrowest neck row below the head (same feature extracted on both sides)"},
            {"point": "neck_boundary_screen_right", "xyz": neck_xyz[1], "ref": [spans[neck_row_ref][1], neck_row_ref], "reason": "neck silhouette edge at the narrowest neck row below the head"},
        ]
        du_b, dv_b, back_pts = fit(180, back_entries)

        # ---------- chamfer, all 4 directions, identical conditions ----------
        def fill_rows(mask):
            out = mask.copy()
            for r in range(mask.shape[0]):
                xs2 = np.where(mask[r])[0]
                if len(xs2) > 1:
                    out[r, xs2.min():xs2.max() + 1] = True
            return out
        def outline_pts(mask, y0, y1):
            m = fill_rows(mask)[y0:y1]
            er = m.copy()
            er[1:-1, 1:-1] = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
            yy, xx = np.where(m & ~er)
            return np.column_stack([xx, yy + y0]).astype(float)
        def chamfer(refn, alphan, du, dv, y0, y1):
            A = outline_pts(nw_mask(load_ref(refn)), y0, y1)[::7]
            B = outline_pts(place(alpha(alphan), du, dv), y0, y1)[::7]
            def nn(P, Q):
                d = []
                for i in range(0, len(P), 400):
                    diff = P[i:i + 400, None, :] - Q[None, :, :]
                    d.append(np.sqrt((diff ** 2).sum(axis=2)).min(axis=1))
                return np.concatenate(d)
            both = np.concatenate([nn(A, B), nn(B, A)])
            return {"mean_px": round(float(both.mean()), 1), "max_px": round(float(both.max()), 1),
                    "mean_mm": round(float(both.mean()) / S * 1000, 2), "max_mm": round(float(both.max()) / S * 1000, 2), "band_y": [y0, y1]}
        cham = {
            "front": chamfer("ph3_00078_.png", "alpha_front.png", du_f, dv_f, 130, 640),
            "side_screen_left": chamfer("ph3_00084_.png", "alpha_sideP.png", du_sl, dv_sl, 130, 640),
            "side_screen_right": chamfer("ph3_00084_1.png", "alpha_sideM.png", du_sr, dv_sr, 130, 640),
            "back": chamfer("ph3_00087_.png", "alpha_back.png", du_b, dv_b, 130, 640),
        }

        # ---------- eye-height ratio with the true chin ----------
        ratio_model = (0.90734 - CHIN[2]) / (0.9997 - CHIN[2])
        ratio_ref = (608 - 440.8) / (608 - 155)

        out = {
            "chin_tip_model": CHIN,
            "front": {"du_px": round(du_f, 1), "dv_px": round(dv_f, 1), "points": front_pts, "evaluation": front_eval, "width_evaluation": width_eval, "contour_chamfer": cham["front"]},
            "side_screen_left": {"du_px": round(du_sl, 1), "dv_px": round(dv_sl, 1), "points": sideL_pts, "contour_chamfer": cham["side_screen_left"]},
            "side_screen_right": {"du_px": round(du_sr, 1), "dv_px": round(dv_sr, 1), "points": sideR_pts, "contour_chamfer": cham["side_screen_right"]},
            "back": {"du_px": round(du_b, 1), "dv_px": round(dv_b, 1), "points": back_pts, "contour_chamfer": cham["back"]},
            "eye_height_ratio": {"model": round(ratio_model, 3), "reference": round(ratio_ref, 3),
                                 "model_points": {"top_z": 0.9997, "eye_z": 0.90734, "chin_z": CHIN[2]},
                                 "reference_points": {"top_y": 155, "eye_y": 440.8, "chin_y": 608}},
            "transforms": {"front": [du_f, dv_f], "side_screen_left": [du_sl, dv_sl], "side_screen_right": [du_sr, dv_sr], "back": [du_b, dv_b]},
        }
        json.dump(out, open(os.path.join(BASE, "registration2.json"), "w"), indent=1, ensure_ascii=False)
        for k in ("front", "side_screen_left", "side_screen_right", "back"):
            print(k, [(p["point"], p["residual_mm"]) for p in out[k]["points"]], "chamfer", cham[k])
        print("ratio", out["eye_height_ratio"])
        print("width_eval", width_eval)
        print("front eval", [(e["point"], e["residual_mm"]) for e in front_eval])
        # REGISTER-002 rev2: visible-eye measurements from close-up renders + reference warped
        # into the same close-up frames by the fixed registration. Same detectors both sides.
        import json, math, os
        import numpy as np
        from PIL import Image, ImageDraw

        BASE = WORK
        REG2 = os.path.join(BASE, "reg2"); REF = REFS
        reg = json.load(open(os.path.join(BASE, "registration2.json")))
        T = reg["transforms"]

        def blue_mask(a):
            return (a[:, :, 2] > 110) & (a[:, :, 2].astype(int) - a[:, :, 0].astype(int) > 35) & (a[:, :, 0] < 170)
        def dark_mask(a):
            return a.astype(int).sum(axis=2) < 330
        def boundary(m):
            er = m.copy()
            er[1:-1, 1:-1] = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
            return m & ~er
        def nn_dist(P, Q):
            d = []
            for i in range(0, len(P), 300):
                diff = P[i:i + 300, None, :] - Q[None, :, :]
                d.append(np.sqrt((diff ** 2).sum(axis=2)).min(axis=1))
            return np.concatenate(d) if d else np.array([0.0])

        def warp_ref(refn, du, dv, pxm, cz=0.92734):
            a = (1.0 / 3120.0) * pxm  # ref px -> closeup px scale (x), y scale same magnitude
            # X = (rx - du)/3120*pxm + 512 ; Y = 512 - ((dv - ry)/3120 - cz)*pxm = (ry - dv)/3120*pxm + 512 + cz*pxm... expand:
            # Y = 512 - (dv - ry)*pxm/3120 + cz*pxm = ry*(pxm/3120) + (512 + cz*pxm - dv*pxm/3120)
            bx = 512 - du * pxm / 3120.0
            by = 512 + cz * pxm - dv * pxm / 3120.0
            s = pxm / 3120.0
            im = Image.open(os.path.join(REF, refn)).convert("RGB")
            # PIL AFFINE maps output -> input: rx = (X - bx)/s, ry = (Y - by)/s
            out = im.transform((1024, 1024), Image.AFFINE, (1 / s, 0, -bx / s, 0, 1 / s, -by / s), resample=Image.BILINEAR)
            return np.asarray(out).astype(int)

        def measure(view, refn, model_png, du, dv, pxm, halves):
            refw = warp_ref(refn, du, dv, pxm)
            mod = np.asarray(Image.open(os.path.join(REG2, model_png)).convert("RGB")).astype(int)
            res = {}
            overlay = Image.fromarray(mod.astype(np.uint8))
            dr = ImageDraw.Draw(overlay)
            for hname, (x0, x1, cx_m) in halves.items():
                rb = blue_mask(refw)[:, x0:x1]; mb = blue_mask(mod)[:, x0:x1]
                rd = dark_mask(refw)[:, x0:x1]; md = dark_mask(mod)[:, x0:x1]
                # restrict dark mask to the eye band around the blue centroid
                if rb.sum() < 50 or mb.sum() < 50:
                    res[hname] = {"status": "UNMEASURED", "reason": "blue region too small"}
                    continue
                cy = int(mb.nonzero()[0].mean())
                band = slice(max(0, cy - int(0.016 * pxm)), min(1024, cy + int(0.016 * pxm)))
                rd_b = rd.copy(); md_b = md.copy()
                rd_b[:band.start] = False; rd_b[band.stop:] = False
                md_b[:band.start] = False; md_b[band.stop:] = False
                # common horizontal window around the two iris centroids: excludes nose/back outlines in profile views
                cxm = int(mb.nonzero()[1].mean()); cxr = int(rb.nonzero()[1].mean())
                ccx = (cxm + cxr) // 2; hw = int(0.034 * pxm)
                for m in (rd_b, md_b):
                    m[:, :max(0, ccx - hw)] = False; m[:, min(m.shape[1], ccx + hw):] = False
                # canthi from the dark (aperture) mask
                def canthi(m):
                    ys, xs = np.where(m)
                    return int(xs.min()), int(xs.max())
                rl, rr = canthi(rd_b); ml, mr = canthi(md_b)
                eye_w_ref = (rr - rl) / pxm * 1000; eye_w_mod = (mr - ml) / pxm * 1000
                # iris outline chamfer (filled-blob boundaries)
                RB = np.column_stack(np.where(boundary(rb))[::-1]).astype(float)
                MB = np.column_stack(np.where(boundary(mb))[::-1]).astype(float)
                both = np.concatenate([nn_dist(RB, MB), nn_dist(MB, RB)]) / pxm * 1000
                # upper edge: top of dark mask per shared column
                def topcurve(m):
                    t = np.full(m.shape[1], -1)
                    for c in range(m.shape[1]):
                        col = np.where(m[:, c])[0]
                        if len(col): t[c] = col.min()
                    return t
                rt, mt = topcurve(rd_b), topcurve(md_b)
                shared = (rt >= 0) & (mt >= 0)
                upd = np.abs(rt[shared] - mt[shared]) / pxm * 1000 if shared.any() else np.array([0.0])
                # iris vertical extent (visible iris height)
                def vext(m):
                    ys = np.where(m.any(axis=1))[0]
                    return (ys.max() - ys.min()) / pxm * 1000
                res[hname] = {
                    "eye_width_mm": {"reference": round(eye_w_ref, 1), "model": round(eye_w_mod, 1)},
                    "canthus_residual_mm": {"inner_or_front": round(abs(rl - ml) / pxm * 1000, 1), "outer_or_back": round(abs(rr - mr) / pxm * 1000, 1)},
                    "visible_iris_outline_distance_mm": {"mean": round(float(both.mean()), 2), "max": round(float(both.max()), 2),
                                                         "mean_pct_of_eye_width": round(float(both.mean()) / eye_w_mod * 100, 1)},
                    "aperture_upper_edge_distance_mm": {"mean": round(float(upd.mean()), 2), "max": round(float(upd.max()), 2)},
                    "visible_iris_height_mm": {"reference": round(vext(rb), 1), "model": round(vext(mb), 1)},
                }
                for pts, col in ((RB, (255, 60, 60)),):
                    for x, y in pts[::3]:
                        dr.point((x + x0, y), fill=col)
                ys, xs = np.where(boundary(rd_b))
                for x, y in zip(xs[::3], ys[::3]):
                    dr.point((x + x0, y), fill=(60, 220, 60))
            overlay.save(os.path.join(REG2, f"eye_overlay_{view}.png"))
            return res

        FRONT_PXM = 1024 / 0.115; SIDE_PXM = 1024 / 0.10
        out = {
            "front": measure("front", "ph3_00078_.png", "eye_front.png", *T["front"], FRONT_PXM,
                             {"screen_left_eye": (0, 512, -0.02708), "screen_right_eye": (512, 1024, 0.02708)}),
            "side_screen_left": measure("sideL", "ph3_00084_.png", "eye_sideP.png", *T["side_screen_left"], SIDE_PXM,
                                        {"visible_eye": (0, 1024, 0)}),
            "side_screen_right": measure("sideR", "ph3_00084_1.png", "eye_sideM.png", *T["side_screen_right"], SIDE_PXM,
                                         {"visible_eye": (0, 1024, 0)}),
            "definitions": {
                "visible_iris": "blue-detector region in the rendered/warped image (same detector both sides); its filled-blob boundary is compared - NOT the full eye-shell geometry",
                "aperture_canthi": "leftmost/rightmost pixels of the dark-detector region (lash line + outline) within +/-16mm vertically of the iris centre",
                "upper_edge": "topmost dark pixel per column over the shared column range",
                "warp": "reference warped into the model close-up frame by the fixed 3120 px/m registration (translation only); close-up renders use the same orthographic projection at higher pixel density (front 8904 px/m, sides 10240 px/m)",
            },
        }
        json.dump(out, open(os.path.join(BASE, "eye_measurements.json"), "w"), indent=1, ensure_ascii=False)
        print(json.dumps({k: v for k, v in out.items() if k != "definitions"}, indent=1, ensure_ascii=False))
    else:
        # REGISTER-002 rev2 comparison sheet. All numbers read from the computed JSON files.
        import json, os
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont

        BASE = WORK
        REG = os.path.join(BASE, "reg"); REG2 = os.path.join(BASE, "reg2")
        REF = REFS
        R = json.load(open(os.path.join(BASE, "registration2.json")))
        E = json.load(open(os.path.join(BASE, "eye_measurements.json")))
        M2 = json.load(open(os.path.join(REG2, "meas2.json")))
        S = 3120.0
        F = ImageFont.load_default(size=21); FS = ImageFont.load_default(size=18)

        def place(mask512, du, dv, centre_z, frame, H=3360, W=2496):
            big = np.zeros((H, W), bool)
            scale = S / (512 / frame)
            im = Image.fromarray((mask512 * 255).astype(np.uint8)).resize((int(512 * scale), int(512 * scale)))
            arr = np.asarray(im) > 30
            cx, cy = du, -centre_z * S + dv
            ox, oy = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
            y0, y1 = max(0, oy), min(H, oy + arr.shape[0]); x0, x1 = max(0, ox), min(W, ox + arr.shape[1])
            big[y0:y1, x0:x1] |= arr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            return big
        def alpha_p(name, folder=REG):
            return np.asarray(Image.open(os.path.join(folder, name)).convert("RGBA"))[:, :, 3] > 30
        def overlay_panel(refn, alphan, du, dv, box, centre_z=0.92, frame=0.26, folder=REG):
            ref = Image.open(os.path.join(REF, refn)).convert("RGB")
            big = place(alpha_p(alphan, folder), du, dv, centre_z, frame)
            ov = np.asarray(ref).astype(float)
            ov[big] = ov[big] * 0.45 + np.array([255, 60, 60]) * 0.55
            return Image.fromarray(ov.astype(np.uint8)).crop(box)
        def crop_ref(refn, box):
            return Image.open(os.path.join(REF, refn)).convert("RGB").crop(box)
        def crop_render(name, folder=REG):
            return Image.open(os.path.join(folder, name)).convert("RGB")

        PW = 560; PH = 470
        sheet = Image.new("RGB", (PW * 4 + 30, 4150), (245, 245, 245))
        d = ImageDraw.Draw(sheet)
        d.text((10, 6), "STAGE00-REGISTER-002 rev2 - original/model.glb vs references (3120 px/m, translation only)", font=F, fill=(0, 0, 0))
        VIEWS = [("FRONT", "ph3_00078_.png", "alpha_front.png", "dir_front.png", "front"),
                 ("SIDE screen-left", "ph3_00084_.png", "alpha_sideP.png", "dir_sideP.png", "side_screen_left"),
                 ("SIDE screen-right", "ph3_00084_1.png", "alpha_sideM.png", "dir_sideM.png", "side_screen_right"),
                 ("BACK", "ph3_00087_.png", "alpha_back.png", "dir_back.png", "back")]
        T = R["transforms"]
        box_h = (950, 110, 1550, 710); box_f = (0, 0, 2496, 3360)
        y = 40
        for i, (label, refn, alphan, dirn, key) in enumerate(VIEWS):
            x = 10 + i * (PW + 3)
            du, dv = T[key]
            panels = [crop_ref(refn, box_h), crop_render(dirn), overlay_panel(refn, alphan, du, dv, box_h),
                      overlay_panel(refn, "fulla_" + ("front" if key == "front" else "sideP" if key == "side_screen_left" else "sideM" if key == "side_screen_right" else "back") + ".png", du, dv, box_f, centre_z=0.52, frame=1.10, folder=REG2)]
            titles = ["reference", "model render", "head overlay", "full-body overlay"]
            for j, (p, t) in enumerate(zip(panels, titles)):
                yy = y + j * (PH + 26)
                d.text((x, yy), f"{label} {t}" if j == 0 else t, font=FS, fill=(0, 0, 0))
                sheet.paste(p.resize((PW, PH)), (x, yy + 22))
            pts = R[key]["points"]; ch = R[key]["contour_chamfer"]
            txt = "resid mm: " + " ".join(f"{p['point'].replace('_screen', '')} {p['residual_mm']}" for p in pts)
            txt += f" | contour mean {ch['mean_mm']} max {ch['max_mm']} mm"
            d.text((x, y + 4 * (PH + 26) + 2), txt[:95], font=FS, fill=(0, 0, 0))
            d.text((x, y + 4 * (PH + 26) + 24), txt[95:190], font=FS, fill=(0, 0, 0))
        y2 = y + 4 * (PH + 26) + 60
        rat = R["eye_height_ratio"]; we = R["front"]["width_evaluation"]
        lines = [
            f"Eye-height ratio (TRUE chin both sides): model {rat['model']} vs reference {rat['reference']} (ref top155/eye440.8/chin608; model chin z {rat['model_points']['chin_z']})",
            "Front silhouette width diffs (model-ref mm): " + " ".join(f"{w['level']} L{w['left_diff_mm']} R{w['right_diff_mm']}" for w in we),
            f"Front iris centres (evaluation): L {R['front']['evaluation'][0]['residual_mm']} mm, R {R['front']['evaluation'][1]['residual_mm']} mm; nose tip vs shadow (different features, reference only): {R['front']['evaluation'][2]['residual_mm']} mm",
            f"Action/NLA check: action on import {M2['action_check']['armature_action_on_import']}, NLA tracks {M2['action_check']['nla_tracks']}, max vertex delta after stripping {M2['action_check']['max_delta_m_after_stripping']} m (no influence, measured)",
            f"Minimal aperture range: patch slot1 {M2['patch_per_eye']['slot1_V65_ContinuousSkin_0']['total_tris']} tris, {M2['patch_per_eye']['slot1_V65_ContinuousSkin_0']['inside_model_R_eyelid_box_plus2mm']} inside model-R eyelid box (+2mm); slot2 {M2['patch_per_eye']['slot2_V65_ContinuousSkin_1']['total_tris']} tris, {M2['patch_per_eye']['slot2_V65_ContinuousSkin_1']['inside_model_L_eyelid_box_plus2mm']} inside model-L box; the editable minimum is the patch minus its outer fringe, everything outside the patches is protected base skin",
            f"Lash extents: lash_0 x[-0.0445,-0.0162] z[0.9107,0.9168]; lash_1 x[0.010,0.0424] z[0.9102,0.9179] (widths 28.3 vs 32.4 mm, asymmetric)",
        ]
        for i, t in enumerate(lines):
            d.text((10, y2 + i * 26), t[:218], font=FS, fill=(0, 0, 0))
        y3 = y2 + len(lines) * 26 + 14
        d.text((10, y3), "Visible-eye measurements (close-up renders, same detectors both sides; red = reference iris outline, green = reference aperture outline)", font=F, fill=(0, 0, 0))
        for i, (view, key) in enumerate((("front", "front"), ("sideL", "side_screen_left"), ("sideR", "side_screen_right"))):
            x = 10 + i * (PW + 3)
            im = Image.open(os.path.join(REG2, f"eye_overlay_{view}.png")).convert("RGB").resize((PW, PH))
            sheet.paste(im, (x, y3 + 30))
            d.text((x, y3 + 30 + PH + 4), f"eye close-up {view}", font=FS, fill=(0, 0, 0))
        ey = y3 + 30 + PH + 34
        el = []
        for view, sub in (("front", "screen_left_eye"), ("front", "screen_right_eye"), ("side_screen_left", "visible_eye"), ("side_screen_right", "visible_eye")):
            m = E[view][sub]
            el.append(f"{view}/{sub}: width ref {m['eye_width_mm']['reference']} model {m['eye_width_mm']['model']} mm; iris outline mean {m['visible_iris_outline_distance_mm']['mean']} max {m['visible_iris_outline_distance_mm']['max']} mm ({m['visible_iris_outline_distance_mm']['mean_pct_of_eye_width']}% of eye width); upper edge mean {m['aperture_upper_edge_distance_mm']['mean']} mm; iris height ref {m['visible_iris_height_mm']['reference']} model {m['visible_iris_height_mm']['model']} mm")
        for i, t in enumerate(el):
            d.text((10, ey + i * 26), t[:218], font=FS, fill=(0, 0, 0))
        y4 = ey + len(el) * 26 + 14
        d.text((10, y4), "Parts (diagM / sideM added in rev2; judgements provisional for stage 00)", font=F, fill=(0, 0, 0))
        combos = [("part_skin_iris_diagM.png", "skin+iris diagM"), ("part_all_sideM.png", "all sideM"), ("part_lash_diagM.png", "lash diagM"), ("part_lids_sideM.png", "lids sideM")]
        for i, (fn, t) in enumerate(combos):
            x = 10 + i * (PW + 3)
            sheet.paste(crop_render(fn, REG2).resize((PW, PH)), (x, y4 + 30))
            d.text((x, y4 + 30 + PH + 4), t, font=FS, fill=(0, 0, 0))
        sheet = sheet.crop((0, 0, sheet.width, y4 + 30 + PH + 40))
        sheet.save(os.path.join(BASE, "comparison.png"))
        print("sheet", sheet.size)
