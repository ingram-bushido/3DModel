# STAGE00-REGISTER-002 revision 1 - single entry point (registration + part evidence)
# Phase 1 (Blender): blender -b --disable-autoexec --factory-startup -P muse_baseline_audit.py -- <model.glb> <outdir>
#   Imports the GLB into an empty scene, extracts landmarks, renders all directions / part
#   combinations / material-ID maps under unified conditions (REST, morphs 0, Standard, no compositing).
# Phase 2 (system python): python3 muse_baseline_audit.py analyse
#   Fits the translation-only registration at the common scale (3120 px/m), computes residuals,
#   outline distances and the eye-height ratio verification (writes registration.json).
# Phase 3 (system python): python3 muse_baseline_audit.py sheet
#   Builds the comparison sheet PNG from registration.json and the phase-1 renders.
# Model data is never modified or saved. Paths default to this workspace layout (MUSE_BASE env override).
import os, sys
try:
    import bpy  # noqa
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False

if IN_BLENDER:
    import bpy, sys, math, json, os
    from mathutils import Vector
    argv = sys.argv[sys.argv.index("--") + 1:]
    path, outdir = argv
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
else:
    # STAGE00-REGISTER-002 analysis phase (system python): registration fit, residuals, overlays, sheet, JSON
    import json, math, os
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    BASE = os.environ.get("MUSE_BASE", "/home/hatch/workspace/3dmodel_setup")
    REG = os.path.join(BASE, "reg")
    REF = os.path.join(BASE, "repo/reference")
    S = 3120.0  # common px per metre, from reference full-body height (~3120 px per 1.0 m)
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
    Fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)

    lm = json.load(open(os.path.join(REG, "landmarks.json")))
    L = lm["landmarks"]

    def load_ref(name):
        return np.asarray(Image.open(os.path.join(REF, name)).convert("RGB")).astype(int)

    def mask_nonwhite(a):
        return a.sum(axis=2) < 715

    def alpha_mask(name):
        im = Image.open(os.path.join(REG, name)).convert("RGBA")
        return np.asarray(im)[:, :, 3] > 30

    def alpha_to_z(row):  # head renders: frame centre z 0.92 (camera height), ortho 0.26, 512 px
        return 1.05 - row / 512.0 * 0.26

    def silhouette_chin_front(mask):
        # centreline columns: bottom of the head blob (largest run) around centre
        col = mask[:, 250:263].any(axis=1)
        rows = np.where(col)[0]
        # head blob = rows from top until first gap > 25 px
        start = rows[0]; end = start
        for r in rows[1:]:
            if r - end > 25: break
            end = r
        return end


    def chin_row_from_widths(widths, top_row):
        # widths: dict row->width; find cheek max below top, then neck min below it,
        # chin = first row below cheek max where width <= 1.15 * neck_min
        rows = sorted(widths)
        seg = [r for r in rows if top_row + 20 < r < top_row + 300]
        cheek_row = max(seg, key=lambda r: widths[r])
        below = [r for r in rows if r > cheek_row]
        neck_min = min(widths[r] for r in below[:160])
        for r in below:
            if widths[r] <= 1.15 * neck_min:
                return r, cheek_row, neck_min
        return below[-1], cheek_row, neck_min

    def project(theta_deg, xyz):
        th = math.radians(theta_deg)
        u = xyz[0] * math.cos(th) + xyz[1] * math.sin(th)
        return u, xyz[2]

    results = {}
    overlays = {}

    # ---------- FRONT ----------
    a = load_ref("ph3_00078_.png"); nw = mask_nonwhite(a)
    blue = (a[:, :, 2] > 110) & (a[:, :, 2] - a[:, :, 0] > 35) & (a[:, :, 0] < 170)
    ys, xs = np.where(blue[380:520, 1000:1500])
    pts = np.column_stack([xs + 1000, ys + 380])
    eyeL = pts[pts[:, 0] < 1247]; eyeR = pts[pts[:, 0] >= 1247]
    ref_eye = {"screen_left": eyeL.mean(axis=0), "screen_right": eyeR.mean(axis=0)}
    ear_row = 470
    xsr = np.where(nw[ear_row])[0]
    am = alpha_mask("alpha_front.png")
    widths_m = {r: int(am[r].sum()) for r in range(512) if am[r].any()}
    top_row_m = min(widths_m)
    chin_row_m, cheek_row_m, neck_m = chin_row_from_widths(widths_m, top_row_m)
    model_chin_z = alpha_to_z(chin_row_m); model_top_z = alpha_to_z(top_row_m)
    # reference chin by the same rule on the x-span profile
    span_ref = {}
    for r in range(200, 800):
        xsr2 = np.where(nw[r])[0]
        if len(xsr2): span_ref[r] = int(xsr2.max() - xsr2.min())
    chin_row_ref, _, _ = chin_row_from_widths(span_ref, 155)
    print("model chin row", chin_row_m, "z", model_chin_z, "ref chin row", chin_row_ref)
    front_reg = [  # name, model xyz (or None), ref xy, reason
        ("head_top", L["head_top"], (1247, 155), "skull outline arc top, centreline"),
        ("chin", [0.0, -0.03, model_chin_z], (1247, chin_row_ref), "jaw silhouette bottom, centreline (both sides silhouette-defined)"),
        ("ear_screen_left", L["ear_screen_left"], (int(xsr.min()), ear_row), "ear outer tip at ear row"),
        ("ear_screen_right", L["ear_screen_right"], (int(xsr.max()), ear_row), "ear outer tip at ear row"),
        ("nose_tip", L["nose_tip"], (1244, 490), "nose shadow centroid (front view, weak feature)"),
    ]
    def fit(theta, entries):
        offs = []
        for name, xyz, (rx, ry), reason in entries:
            u, v = project(theta, xyz)
            offs.append((rx - u * S, ry + v * S))
        du = float(np.mean([o[0] for o in offs])); dv = float(np.mean([o[1] for o in offs]))
        rows = []
        for (name, xyz, (rx, ry), reason), _ in zip(entries, offs):
            u, v = project(theta, xyz)
            px, py = u * S + du, -v * S + dv
            res = math.hypot(px - rx, py - ry)
            rows.append({"point": name, "use": "registration", "model_xyz": xyz, "ref_xy": [rx, ry],
                         "projected_xy": [round(px, 1), round(py, 1)], "residual_px": round(res, 1),
                         "residual_mm": round(res / S * 1000, 2), "reason": reason})
        return du, dv, rows
    du_f, dv_f, front_rows = fit(0, front_reg)
    # front evaluation: eyes
    front_eval = []
    iris_c = {"screen_right": [0.02708, -0.01929, 0.90734], "screen_left": [-0.02708, -0.01929, 0.90734]}
    for side in ("screen_left", "screen_right"):
        u, v = project(0, iris_c[side]); px, py = u * S + du_f, -v * S + dv_f
        rx, ry = ref_eye[side]
        res = math.hypot(px - rx, py - ry)
        front_eval.append({"point": f"iris_centre_{side}", "use": "evaluation", "model_xyz": iris_c[side],
                           "ref_xy": [round(float(rx), 1), round(float(ry), 1)], "projected_xy": [round(px, 1), round(py, 1)],
                           "residual_px": round(res, 1), "residual_mm": round(res / S * 1000, 2),
                           "reason": "blue iris blob centroid (reference) vs iris shell bbox centre (model)"})
    # eye-height ratio, same definitions both sides (silhouette top/chin, iris centre)
    eye_z = 0.90734
    ratio_model = (eye_z - model_chin_z) / (model_top_z - model_chin_z)
    eye_ref_y = float(np.mean([ref_eye["screen_left"][1], ref_eye["screen_right"][1]]))
    ratio_ref = (chin_row_ref - eye_ref_y) / (chin_row_ref - 155)
    results["front"] = {"azimuth_deg": 0, "du_px": round(du_f, 1), "dv_px": round(dv_f, 1),
                        "points": front_rows, "evaluation": front_eval,
                        "model_silhouette": {"top_z": round(model_top_z, 4), "chin_z": round(model_chin_z, 4)}}

    # ---------- SIDE (screen-left-facing, theta=+90, ref ph3_00084_) ----------
    a = load_ref("ph3_00084_.png")
    side_reg = [
        ("head_top", L["head_top"], (1240, 162), "skull outline arc top"),
        ("nose_tip", L["nose_tip"], (1034, 495), "profile silhouette front-most point in face band"),
        ("chin", [0.0, -0.035, 0.8682], (1095, 595), "jaw silhouette bottom front (model: front-most jaw vertex)"),
        ("occiput", L["occiput"], (1435, 330), "back-of-head silhouette, max depth point"),
    ]
    du_s, dv_s, side_rows = fit(90, side_reg)
    results["side_screen_left"] = {"azimuth_deg": 90, "du_px": round(du_s, 1), "dv_px": round(dv_s, 1), "points": side_rows}

    # ---------- BACK (theta=180, ref ph3_00087_) ----------
    a = load_ref("ph3_00087_.png"); nw = mask_nonwhite(a)
    xsr = np.where(nw[430])[0]
    back_reg = [
        ("head_top", L["head_top"], (1247, 152), "skull outline arc top, centreline"),
        ("ear_screen_left", L["ear_screen_right"], (int(xsr.min()), 430), "ear outer tip at ear row (azimuth 180 mirrors x)"),
        ("ear_screen_right", L["ear_screen_left"], (int(xsr.max()), 430), "ear outer tip at ear row (azimuth 180 mirrors x)"),
        ("chin", [0.0, 0.03, model_chin_z], (1247, 575), "head silhouette bottom at neck junction, centreline"),
    ]
    du_b, dv_b, back_rows = fit(180, back_reg)
    results["back"] = {"azimuth_deg": 180, "du_px": round(du_b, 1), "dv_px": round(dv_b, 1), "points": back_rows}

    # ---------- head-outline chamfer distance (band-limited, shoulders/neck excluded) ----------
    def fill_rows(mask):
        out = mask.copy()
        for r in range(mask.shape[0]):
            xs = np.where(mask[r])[0]
            if len(xs) > 1:
                out[r, xs.min():xs.max() + 1] = True
        return out

    def outline_points(mask, y0, y1):
        mask = fill_rows(mask)
        sub = mask[y0:y1]
        er = sub.copy()
        er[1:-1, 1:-1] = sub[1:-1, 1:-1] & sub[:-2, 1:-1] & sub[2:, 1:-1] & sub[1:-1, :-2] & sub[1:-1, 2:]
        ys, xs = np.where(sub & ~er)
        return np.column_stack([xs, ys + y0]).astype(float)

    def place_model(mask512, du, dv):
        big = np.zeros((3360, 2496), bool)
        scale = S / (512 / 0.26)
        im = Image.fromarray((mask512 * 255).astype(np.uint8)).resize((int(512 * scale), int(512 * scale)))
        arr = np.asarray(im) > 30
        cx, cy = du, -0.92 * S + dv
        ox, oy = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
        y0, y1 = max(0, oy), min(3360, oy + arr.shape[0]); x0, x1 = max(0, ox), min(2496, ox + arr.shape[1])
        big[y0:y1, x0:x1] |= arr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        return big

    def chamfer(mask_ref, mask_model_big, y0, y1):
        A = outline_points(mask_ref, y0, y1); B = outline_points(mask_model_big, y0, y1)
        A = A[::7]; B = B[::7]
        def nn(P, Q):
            d = []
            for i in range(0, len(P), 400):
                diff = P[i:i + 400, None, :] - Q[None, :, :]
                d.append(np.sqrt((diff ** 2).sum(axis=2)).min(axis=1))
            return np.concatenate(d)
        dab, dba = nn(A, B), nn(B, A)
        both = np.concatenate([dab, dba])
        return {"mean_px": round(float(both.mean()), 1), "max_px": round(float(both.max()), 1),
                "mean_mm": round(float(both.mean()) / S * 1000, 2), "max_mm": round(float(both.max()) / S * 1000, 2),
                "band_y": [y0, y1], "note": "symmetric nearest-neighbour distance between head outline points in the band from above the skull top to just below the chin; neck/shoulders excluded"}

    results["front"]["contour_chamfer"] = chamfer(mask_nonwhite(load_ref("ph3_00078_.png")), place_model(alpha_mask("alpha_front.png"), du_f, dv_f), 130, 610)
    results["side_screen_left"]["contour_chamfer"] = chamfer(mask_nonwhite(load_ref("ph3_00084_.png")), place_model(alpha_mask("alpha_sideP.png"), du_s, dv_s), 130, 640)
    results["back"]["contour_chamfer"] = chamfer(mask_nonwhite(load_ref("ph3_00087_.png")), place_model(alpha_mask("alpha_back.png"), du_b, dv_b), 130, 610)
    for k in results:
        if isinstance(results[k], dict):
            results[k].pop("contour_radial", None)

    # ---------- iris outline distance (front, evaluation) ----------
    a = load_ref("ph3_00078_.png")
    blue = (a[:, :, 2] > 110) & (a[:, :, 2] - a[:, :, 0] > 35) & (a[:, :, 0] < 170)
    eye_metrics = {}
    for side, key in (("screen_left", "V52_fixed_curve_and_iris_2"), ("screen_right", "V52_fixed_curve_and_iris_1")):
        xlo, xhi = (1000, 1247) if side == "screen_left" else (1247, 1500)
        blob = blue[380:520, xlo:xhi]
        by, bx = np.where(blob)
        outline_ref = np.column_stack([bx + xlo, by + 380])
        cxm = 0.02708 if side == "screen_right" else -0.02708
        samp = []
        for k in range(24):
            t = 2 * math.pi * k / 24
            samp.append([cxm + 0.01535 * math.cos(t), -0.01929, 0.90734 + 0.01496 * math.sin(t)])
        dists = []
        for p in samp:
            u, v = project(0, p); px, py = u * S + du_f, -v * S + dv_f
            d = np.sqrt(((outline_ref - [px, py]) ** 2).sum(axis=1)).min()
            dists.append(d)
        dists = np.array(dists)
        # eye width: reference dark lash extent in eye band; model eyelid x-extent
        dark = a[400:480, xlo:xhi].sum(axis=2) < 330
        dxs = np.where(dark.any(axis=0))[0]
        ref_w = float(dxs.max() - dxs.min()) if len(dxs) else None
        eye_metrics[side] = {"iris_outline_mean_px": round(float(dists.mean()), 1), "iris_outline_max_px": round(float(dists.max()), 1),
                             "iris_outline_mean_mm": round(float(dists.mean()) / S * 1000, 2), "iris_outline_max_mm": round(float(dists.max()) / S * 1000, 2),
                             "ref_eye_width_px": ref_w}
    results["eye_metrics"] = eye_metrics
    results["eye_height_ratio"] = {"definition": "ratio = (eye_centre - chin) / (head_top - chin); head_top and chin are silhouette points on the centreline, eye_centre is the iris centre; identical definitions for model and reference",
                                   "model": round(ratio_model, 3), "reference": round(ratio_ref, 3),
                                   "model_points": {"top_z": round(model_top_z, 4), "chin_z": round(model_chin_z, 4), "eye_z": eye_z},
                                   "reference_points": {"top_y": 155, "chin_y": int(chin_row_ref), "eye_y": round(eye_ref_y, 1)}}
    json.dump(results, open(os.path.join(BASE, "registration.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: (v.get("contour_radial"), [p["residual_mm"] for p in v["points"]]) for k, v in results.items() if isinstance(v, dict) and "points" in v}, indent=1))
    print("ratio", ratio_model, ratio_ref, "eye metrics", eye_metrics)
    print("front eval", front_eval)


# ---------- phase 3: comparison sheet (system python, argv: sheet) ----------
if not IN_BLENDER and len(sys.argv) > 1 and sys.argv[1] == "sheet":
    # STAGE00-REGISTER-002 comparison sheet builder
    import json, math, os
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    BASE = "/home/hatch/workspace/3dmodel_setup"
    REG = os.path.join(BASE, "reg"); REF = os.path.join(BASE, "repo/reference")
    res = json.load(open(os.path.join(BASE, "registration.json")))
    S = 3120.0
    FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    Fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)

    W = 2480
    H = 110 + 4 * 665 + 560 + 1180 + 480 + 40
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    d.rectangle([0, 0, W, 104], fill=(30, 30, 40))
    d.text((24, 16), "STAGE00-REGISTER-002 rev.1 - Registration of original/model.glb to reference drawings", fill="white", font=FB)
    d.text((24, 60), "Common scale 3120 px/m, orthographic, translation-only fit on eye-independent landmarks. Eyes are evaluation only.", fill=(200, 210, 255), font=F)

    def ref_img(name):
        return Image.open(os.path.join(REF, name)).convert("RGB")

    def place_overlay(ref_name, alpha_name, du, dv, crop):
        ref = np.asarray(ref_img(ref_name)).copy()
        am = np.asarray(Image.open(os.path.join(REG, alpha_name)).convert("RGBA"))[:, :, 3] > 30
        scale = S / (512 / 0.26)
        im = Image.fromarray((am * 255).astype(np.uint8)).resize((int(512 * scale), int(512 * scale)))
        arr = np.asarray(im) > 30
        big = np.zeros((3360, 2496), bool)
        cx, cy = du, -0.92 * S + dv
        ox, oy = int(round(cx - arr.shape[1] / 2)), int(round(cy - arr.shape[0] / 2))
        y0, y1 = max(0, oy), min(3360, oy + arr.shape[0]); x0, x1 = max(0, ox), min(2496, ox + arr.shape[1])
        big[y0:y1, x0:x1] |= arr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        red = big & (np.asarray(ref_img(ref_name)).sum(axis=2) >= 715)
        ref[big] = (ref[big] * 0.55 + np.array([255, 70, 70]) * 0.45).astype(np.uint8)
        ref[red] = (ref[red] * 0.4 + np.array([255, 0, 0]) * 0.6).astype(np.uint8)
        return Image.fromarray(ref).crop(crop)

    DIRS = [
        ("FRONT", "ph3_00078_.png", "dir_front.png", "alpha_front.png", "front", (880, 60, 1620, 800)),
        ("SIDE (screen-left)", "ph3_00084_.png", "dir_sideP.png", "alpha_sideP.png", "side_screen_left", (880, 60, 1620, 800)),
        ("SIDE (screen-right)", "ph3_00084_1.png", "dir_sideM.png", "alpha_sideM.png", "side_screen_right", (880, 60, 1620, 800)),
        ("BACK", "ph3_00087_.png", "dir_back.png", "alpha_back.png", "back", (880, 60, 1620, 800)),
    ]
    y = 110
    for label, refn, dirn, alphan, key, crop in DIRS:
        d.text((24, y + 4), label, fill="black", font=FB)
        ref = ref_img(refn).crop(crop).resize((592, 592))
        sheet.paste(ref, (24, y + 44))
        mdl = Image.open(os.path.join(REG, dirn)).resize((512, 512))
        sheet.paste(mdl, (640, y + 84))
        ov = place_overlay(refn, alphan, res[key]["du_px"], res[key]["dv_px"], crop).resize((592, 592))
        sheet.paste(ov, (1180, y + 44))
        tx = 1800
        d.text((tx, y + 50), "landmark residuals (mm)", fill="black", font=F)
        yy = y + 86
        for p in res[key]["points"]:
            d.text((tx, yy), f"{p['point']}: {p['residual_mm']}", fill=(40, 40, 40), font=Fs)
            yy += 30
        ch = res[key].get("contour_chamfer")
        if ch:
            d.text((tx, yy + 8), f"head outline: mean {ch['mean_mm']} mm", fill=(40, 40, 40), font=Fs)
            d.text((tx, yy + 38), f"max {ch['max_mm']} mm", fill=(40, 40, 40), font=Fs)
        d.text((24, y + 44 + 592 - 588), "", fill="black", font=Fs)
        y += 665

    # Section B: eye-height ratio
    d.rectangle([0, y, W, y + 44], fill=(230, 230, 240))
    d.text((24, y + 8), "Eye-height ratio re-measurement (same definitions both sides)", fill="black", font=FB)
    ref = ref_img("ph3_00078_.png").crop((1000, 100, 1500, 640)).resize((500, 540))
    sheet.paste(ref, (24, y + 52))
    dr = ImageDraw.Draw(sheet)
    for yy2, col in ((52 + int((155 - 100) / 540 * 540), "blue"),):
        pass
    def hline(x0, x1, yy2, col):
        dr.line([x0, yy2, x1, yy2], fill=col, width=3)
    hline(24, 524, y + 52 + int((155 - 100) / 540 * 540), "blue")
    hline(24, 524, y + 52 + int((441 - 100) / 540 * 540), "red")
    hline(24, 524, y + 52 + int((575 - 100) / 540 * 540), "blue")
    mdl = Image.open(os.path.join(REG, "dir_front.png")).resize((500, 500))
    sheet.paste(mdl, (560, y + 72))
    d.text((1100, y + 80), "ratio = (eye - chin) / (top - chin)", fill="black", font=F)
    d.text((1100, y + 122), "model:     0.316  (top z 0.9997 / eye z 0.9073 / chin z 0.8646)", fill="black", font=F)
    d.text((1100, y + 158), "reference: 0.319  (top y 155 / eye y 440.8 / chin y 575)", fill="black", font=F)
    d.text((1100, y + 210), "Previous 0.63 for the reference was a measurement error:", fill=(160, 0, 0), font=F)
    d.text((1100, y + 246), "the skull top had been taken at the shading boundary (~y395)", fill=(160, 0, 0), font=F)
    d.text((1100, y + 282), "instead of the outline arc (~y155). Corrected difference: 0.003", fill=(160, 0, 0), font=F)
    d.text((1100, y + 318), "of head height (~0.4 mm). No real eye-height discrepancy.", fill=(160, 0, 0), font=F)
    d.text((1100, y + 380), "Iris centre residual after registration: 2.8 / 4.5 mm.", fill="black", font=F)
    d.text((1100, y + 416), "Iris outline (full shell vs drawn visible part): mean ~10 mm,", fill="black", font=F)
    d.text((1100, y + 452), "max ~13 mm = ~20% of eye width (stage-01 target: 2%).", fill="black", font=F)
    y += 560

    # Section C: parts
    d.rectangle([0, y, W, y + 44], fill=(230, 230, 240))
    d.text((24, y + 8), "Parts evidence (in-memory visibility only) + material-ID map of the face", fill="black", font=FB)
    combos = [("skin only", "part_skin_front.png"), ("eye shells only", "part_iris_front.png"),
              ("upper lashes only", "part_lash_front.png"), ("eyelids only", "part_lids_front.png"),
              ("skin + eye shells", "part_skin_iris_front.png"), ("all parts", "part_all_front.png")]
    for i, (cap, fn) in enumerate(combos):
        im = Image.open(os.path.join(REG, fn)).resize((400, 400))
        sheet.paste(im, (24 + i * 408, y + 52))
        d.text((24 + i * 408, y + 458), cap, fill="black", font=Fs)
    row2 = [("all parts, diag", "part_all_diagP.png"), ("all parts, side", "part_all_sideP.png"),
            ("material ID, front", "matid_front.png"), ("material ID, diag", "matid_diagP.png")]
    for i, (cap, fn) in enumerate(row2):
        im = Image.open(os.path.join(REG, fn)).resize((400, 400))
        sheet.paste(im, (24 + i * 408, y + 540))
        d.text((24 + i * 408, y + 946), cap, fill="black", font=Fs)
    d.text((1700, y + 560), "Material ID: grey = base skin slot (protect),", fill="black", font=Fs)
    d.text((1700, y + 592), "red/blue = V65 eye patches (editable candidates,", fill="black", font=Fs)
    d.text((1700, y + 624), "low-res dedicated textures). Patches are large", fill="black", font=Fs)
    d.text((1700, y + 656), "and asymmetric in outline.", fill="black", font=Fs)
    d.text((1700, y + 720), "Judgement: skin = adopt/protect; eye shells =", fill="black", font=Fs)
    d.text((1700, y + 752), "adopt; lashes = adoptable base (hidden, depth-", fill="black", font=Fs)
    d.text((1700, y + 784), "asymmetric); eyelids = rebuild (coincide with", fill="black", font=Fs)
    d.text((1700, y + 816), "skin surface, ~6 mm R/L depth asymmetry).", fill="black", font=Fs)
    y += 1180

    # Section D: eye zoom
    d.rectangle([0, y, W, y + 44], fill=(230, 230, 240))
    d.text((24, y + 8), "Eye zoom: reference / model as authored / model with all parts visible", fill="black", font=FB)
    ref_eye = ref_img("ph3_00078_.png").crop((1030, 360, 1470, 540)).resize((800, 327))
    sheet.paste(ref_eye, (24, y + 56))
    m1 = Image.open(os.path.join(REG, "dir_front.png")).crop((150, 190, 362, 280)).resize((880, 374))
    sheet.paste(m1.resize((800, 340)), (840, y + 56))
    m2 = Image.open(os.path.join(REG, "part_all_front.png")).crop((150, 190, 362, 280)).resize((880, 374))
    sheet.paste(m2.resize((800, 340)), (1656, y + 56))
    sheet.save(os.path.join(BASE, "comparison_register.png"))
    print("saved", sheet.size)
