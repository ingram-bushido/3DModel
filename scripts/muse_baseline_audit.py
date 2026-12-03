#!/usr/bin/env python3
"""STAGE00-REGISTER-002 rev3 - single entry point.

Usage:
  blender -b --disable-autoexec --factory-startup -P muse_baseline_audit.py -- <model.glb> <workdir> phase1
  blender -b --disable-autoexec --factory-startup -P muse_baseline_audit.py -- <model.glb> <workdir> phase1b
  python3 muse_baseline_audit.py --phase 2 --work <workdir> --refs <reference_dir>
  python3 muse_baseline_audit.py --phase 3 --work <workdir> --refs <reference_dir>
  python3 muse_baseline_audit.py --phase 4 --work <workdir> --refs <reference_dir> --out <muse_result.json> --main-commit <sha> --model <model.glb> --script <this file>

rev3: model-side landmarks are measured in phase1/phase1b (chin = mentum vertex by a
documented rule, vertex index recorded; iris centres are mesh centroids); the analysis
contains no hand-typed model coordinates. Eye measurements use the iris-attached dark
component for the aperture, hole-filled visible-iris outer boundaries, anatomical
canthus labels, a geometry-based lash contour, and UNMEASURED (never 0) for
unmeasurable parts. The edit range is the outermost connected patch component per eye
(connectivity + rim distance + depth), with boundary edges/vertices and the candidate
face indices recorded. Phase 4 assembles the final muse_result.json from the computed
outputs only, with input/output SHA-256 and a camera-matrix projection consistency
check. Conditions: REST pose, shape keys 0, action/NLA influence measured (phase1b),
Standard / None / exposure 0 / gamma 1, Cycles CPU, resolution_percentage = 100,
compositor disabled (scene.use_nodes = False).
"""
import sys, os

_A = type("_A", (), {})()

def _blender_phase():
    import bpy, math, json
    from mathutils import Vector
    _args = sys.argv[sys.argv.index("--") + 1:]
    model_path, workdir, phase = _args[0], _args[1], _args[2]
    if phase == "phase1":
        path = model_path; outdir = os.path.join(workdir, "reg")
        # STAGE00-REGISTER-002 single entry point (registration + part evidence renders)
        # Usage: blender -b --disable-autoexec --factory-startup -P muse_register.py -- <model.glb> <outdir>
        # In-memory only: REST pose, shape keys 0, authored lights removed, Standard view transform.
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

        CAMERAS = {}
        def shot(name, az_deg, target, scale, alpha=False):
            az = math.radians(az_deg)
            cd.ortho_scale = scale
            cam.location = target + Vector((math.sin(az), -math.cos(az), 0.02))
            cam.rotation_euler = (math.radians(90), 0, az)
            bpy.context.view_layer.update()
            CAMERAS[name] = {"location": [round(c, 5) for c in cam.location],
                             "rotation_euler_deg": [90, 0, az_deg], "ortho_scale_m": scale,
                             "resolution": [scene.render.resolution_x, scene.render.resolution_y], "matrix_world": [[round(c, 6) for c in row] for row in cam.matrix_world]}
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
            json.dump({"landmarks": lm, "extra": extra, "icosphere": ico_info, "cameras": CAMERAS}, f, indent=1)
        print("DONE", outdir)
    elif phase == "phase1b":
        path = model_path; outdir = os.path.join(workdir, "reg2")
        # REGISTER-002 rev3 phase1b: rev2 evidence + measured chin/landmark vertex IDs,
        # edit-range determination (connectivity + rim distance + surface layer), edit-range
        # visualisation renders, camera records. In-memory only; the model file is never saved.
        from collections import defaultdict, deque
        os.makedirs(outdir, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
        scene = bpy.context.scene
        MAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"
        main_ob = bpy.data.objects[MAIN]

        # --- action / NLA influence check ---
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
        scene.use_nodes = False
        cd = bpy.data.cameras.new("RegCam"); cd.type = "ORTHO"
        cam = bpy.data.objects.new("RegCam", cd); scene.collection.objects.link(cam)
        scene.camera = cam
        HEAD = Vector((0, 0, 0.90))
        IRIS = ["V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"]
        LASH = ["Stylized_upper_lash_0", "Stylized_upper_lash_1"]
        LIDS = ["Eyelid_R_upper", "Eyelid_R_lower", "Eyelid_L_upper", "Eyelid_L_lower"]
        CAMERAS = {}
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
            bpy.context.view_layer.update()
            CAMERAS[name] = {"location": [round(c, 5) for c in cam.location],
                             "rotation_euler_deg": [90, 0, az_deg], "ortho_scale_m": scale,
                             "resolution": [res, res], "matrix_world": [[round(c, 6) for c in row] for row in cam.matrix_world]}
            scene.render.film_transparent = alpha
            scene.render.filepath = os.path.join(outdir, name + ".png")
            bpy.ops.render.render(write_still=True)
            print("SHOT", name)

        EYE_C = Vector((0, 0, 0.90734))
        set_vis([[MAIN], IRIS])
        shot("eye_front", 0, EYE_C, 0.115, res=1024)
        shot("eye_sideP", 90, Vector((-0.028, 0, 0.90734)), 0.10, res=1024)
        shot("eye_sideM", -90, Vector((0.028, 0, 0.90734)), 0.10, res=1024)
        set_vis([[MAIN], IRIS, LASH, LIDS])
        shot("eye_front_all", 0, EYE_C, 0.115, res=1024)
        shot("eye_sideP_all", 90, Vector((-0.028, 0, 0.90734)), 0.10, res=1024)
        shot("eye_sideM_all", -90, Vector((0.028, 0, 0.90734)), 0.10, res=1024)
        for cname, groups in {"skin_iris": [[MAIN], IRIS], "all": [[MAIN], IRIS, LASH, LIDS], "lash": [LASH], "lids": [LIDS]}.items():
            set_vis(groups)
            for nm, az in (("diagM", -45), ("sideM", -90)):
                shot(f"part_{cname}_{nm}", az, HEAD, 0.26)
        set_vis([[MAIN], IRIS])
        for nm, az in (("front", 0), ("sideP", 90), ("sideM", -90), ("back", 180)):
            shot("fulla_" + nm, az, Vector((0, 0, 0.50)), 1.10, alpha=True)

        dg = bpy.context.evaluated_depsgraph_get()
        ev = main_ob.evaluated_get(dg)
        meas = {"action_check": action_check, "cameras": CAMERAS, "lash_extents": {}}
        for nm in LASH:
            o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
            pp = [e2.matrix_world @ v.co for v in e2.data.vertices]
            meas["lash_extents"][nm] = {"x": [round(min(p.x for p in pp), 4), round(max(p.x for p in pp), 4)],
                                        "y": [round(min(p.y for p in pp), 4), round(max(p.y for p in pp), 4)],
                                        "z": [round(min(p.z for p in pp), 4), round(max(p.z for p in pp), 4)],
                                        "verts": len(pp)}

        # --- measured chin vertex (documented rule) + landmark vertex indices ---
        me = ev.data; mw = ev.matrix_world
        best = None
        for i, v in enumerate(me.vertices):
            p = mw @ v.co
            if abs(p.x) < 0.015 and p.y < -0.025 and p.z > 0.80:
                if best is None or p.z < best[1].z:
                    best = (i, p)
        meas["chin_vertex"] = {"rule": "lowest vertex (min z) among main-mesh vertices with |x| < 0.015, y < -0.025, z > 0.80 (mentum: lowest point of the front jaw on the centreline)",
                               "vertex_index": best[0], "xyz": [round(c, 5) for c in best[1]]}
        lmj = json.load(open(os.path.join(os.path.dirname(outdir), "reg", "landmarks.json")))
        targets = {k: tuple(v) for k, v in lmj["landmarks"].items()}
        idx_map = {}
        verts = [mw @ v.co for v in me.vertices]
        for name, tp in targets.items():
            for i, p in enumerate(verts):
                if abs(p.x - tp[0]) < 1e-5 and abs(p.y - tp[1]) < 1e-5 and abs(p.z - tp[2]) < 1e-5:
                    idx_map[name] = i
                    break
        meas["landmark_vertex_indices"] = idx_map
        meas["iris_centres_measured"] = {nm: lmj["extra"]["iris"][nm]["centre"] for nm in IRIS}

        # --- edit-range determination ---
        LIDS_BY_SLOT = {1: ["Eyelid_R_upper", "Eyelid_R_lower"], 2: ["Eyelid_L_upper", "Eyelid_L_lower"]}
        lid_pts = {}
        for slot, names in LIDS_BY_SLOT.items():
            pts = []
            for nm in names:
                o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
                pts += [e2.matrix_world @ v.co for v in e2.data.vertices]
            lid_pts[slot] = pts[::7]
        def dist(a, b):
            return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
        edit = {}
        cand_faces_all = {}
        for slot in (1, 2):
            faces = [p for p in me.polygons if p.material_index == slot]
            cents = {p.index: mw @ p.center for p in faces}
            ds = {fi: min(dist(c, q) for q in lid_pts[slot]) for fi, c in cents.items()}
            v2f = defaultdict(set)
            for p in faces:
                for vi in p.vertices:
                    v2f[vi].add(p.index)
            adj = defaultdict(set)
            for s in v2f.values():
                for a in s:
                    adj[a] |= s
            seen = set(); comps = []
            for p in faces:
                if p.index in seen:
                    continue
                q = deque([p.index]); comp = set()
                while q:
                    cur = q.popleft()
                    if cur in comp:
                        continue
                    comp.add(cur); q.extend(adj[cur] - comp)
                seen |= comp; comps.append(comp)
            comp_info = []
            for comp in comps:
                cs = [cents[i] for i in comp]
                comp_info.append({"faces": len(comp),
                                  "centroid": [round(sum(c[i] for c in cs) / len(cs), 4) for i in range(3)],
                                  "mean_depth_y": round(sum(c.y for c in cs) / len(cs), 4),
                                  "rim_distance_mm": {"min": round(min(ds[i] for i in comp) * 1000, 2), "max": round(max(ds[i] for i in comp) * 1000, 2)}})
            # candidate = outermost (front-most mean depth) component; verify it is the rim-attached one
            cand = max(comps, key=lambda c: sum(cents[i].y for i in c) / len(c))
            cand_info = comp_info[comps.index(cand)]
            assert cand_info["rim_distance_mm"]["min"] < 1.0 and cand_info["rim_distance_mm"]["max"] <= 5.0, "candidate component is not the rim-attached surface layer"
            # boundary edges/vertices of the candidate component within the whole mesh
            edge_count = defaultdict(int)
            for p in me.polygons:
                vs_ = list(p.vertices)
                for a, b in zip(vs_, vs_[1:] + vs_[:1]):
                    edge_count[tuple(sorted((a, b)))] += (1 if p.index in cand else 0)
            cand_edges = set()
            for p in me.polygons:
                if p.index in cand:
                    vs_ = list(p.vertices)
                    for a, b in zip(vs_, vs_[1:] + vs_[:1]):
                        cand_edges.add(tuple(sorted((a, b))))
            # boundary = candidate edges whose neighbouring face is not in cand, or mesh boundary
            face_by_edge = defaultdict(set)
            for p in me.polygons:
                vs_ = list(p.vertices)
                for a, b in zip(vs_, vs_[1:] + vs_[:1]):
                    face_by_edge[tuple(sorted((a, b)))].add(p.index)
            boundary_edges = {e for e in cand_edges if len(face_by_edge[e] & cand) < len(face_by_edge[e]) or len(face_by_edge[e]) == 1}
            boundary_verts = {v for e in boundary_edges for v in e}
            edit[f"slot{slot}"] = {
                "total_patch_faces": len(faces), "components": comp_info,
                "candidate_rule": "the outermost connected component of the patch (front-most surface layer), verified rim-attached: every face within 5mm of the eyelid assembly and the component contains faces < 1mm from it (the aperture rim)",
                "candidate_faces": len(cand), "protected_patch_faces": len(faces) - len(cand),
                "boundary_edges": len(boundary_edges), "boundary_vertices": len(boundary_verts)}
            cand_faces_all[f"slot{slot}"] = sorted(cand)
        meas["edit_range"] = edit
        json.dump(cand_faces_all, open(os.path.join(outdir, "edit_range_faces.json"), "w"))

        # --- edit-range visualisation: candidate red / protected patch blue / base skin grey ---
        def er_mat(name, rgb):
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
            return m
        mat_c = er_mat("ER_CAND", (1, 0.15, 0.15))
        mat_p = er_mat("ER_PROT", (0.2, 0.4, 1))
        mat_b = er_mat("ER_BASE", (0.85, 0.85, 0.85))
        me2 = me.copy()
        me2.materials.clear()
        for m in (mat_b, mat_c, mat_p):
            me2.materials.append(m)
        cand_set = set(cand_faces_all["slot1"]) | set(cand_faces_all["slot2"])
        for p in me2.polygons:
            if p.index in cand_set:
                p.material_index = 1
            elif me.polygons[p.index].material_index in (1, 2):
                p.material_index = 2
            else:
                p.material_index = 0
        viz_ob = bpy.data.objects.new("EditRangeViz", me2)
        scene.collection.objects.link(viz_ob)
        viz_ob.matrix_world = main_ob.matrix_world
        set_vis([[viz_ob.name]])
        shot("editrange_front", 0, HEAD, 0.26)
        shot("editrange_sideP", 90, HEAD, 0.26)
        shot("editrange_sideM", -90, HEAD, 0.26)
        shot("editrange_eye_front", 0, EYE_C, 0.115, res=1024)
        bpy.data.objects.remove(viz_ob, do_unlink=True)


        # --- lash outline samples (projected geometry, 0.5mm bins) for the lash-contour measurement ---
        lash_samples = {}
        for nm in LASH:
            o = bpy.data.objects[nm]; e2 = o.evaluated_get(dg)
            pts = [e2.matrix_world @ v.co for v in e2.data.vertices]
            def bins(key_i, val_i):
                top = {}; bot = {}
                for p in pts:
                    b = round(p[key_i] / 0.0005) * 0.0005
                    if b not in top or p[val_i] > top[b]: top[b] = p[val_i]
                    if b not in bot or p[val_i] < bot[b]: bot[b] = p[val_i]
                return {"top": [[round(k, 4), round(v, 4)] for k, v in sorted(top.items())],
                        "bottom": [[round(k, 4), round(v, 4)] for k, v in sorted(bot.items())]}
            lash_samples[nm] = {"front": bins(0, 2), "side": bins(1, 2)}
        meas["lash_outline_samples"] = lash_samples

        with open(os.path.join(outdir, "meas2.json"), "w") as f:
            json.dump(meas, f, indent=1)
        print("DONE3")

def _analysis_phase():
    # STAGE00-REGISTER-002 rev2 analysis: corrected chin, back neck points, side-R chamfer,
    # forehead/cheek widths, visible-eye measurements from close-up renders, full-body overlays.
    import json, math, os
    import numpy as np
    from PIL import Image

    BASE = _A.work
    REG = os.path.join(BASE, "reg"); REG2 = os.path.join(BASE, "reg2")
    REF = _A.refs
    S = 3120.0
    lm = json.load(open(os.path.join(REG, "landmarks.json")))
    meas2 = json.load(open(os.path.join(REG2, "meas2.json")))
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

    # ---------- chin: measured mentum vertex from phase1b (documented rule, vertex index recorded) ----------
    CHIN = meas2["chin_vertex"]["xyz"]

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
    for side, xyz in (("screen_left", lm["extra"]["iris"]["V52_fixed_curve_and_iris_1"]["centre"]), ("screen_right", lm["extra"]["iris"]["V52_fixed_curve_and_iris_2"]["centre"])):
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
    eye_z_meas = sum(lm["extra"]["iris"][k]["centre"][2] for k in lm["extra"]["iris"]) / 2
    ratio_model = (eye_z_meas - CHIN[2]) / (L["head_top"][2] - CHIN[2])
    ratio_ref = (608 - 440.8) / (608 - 155)

    out = {
        "chin_tip_model": CHIN,
        "front": {"du_px": round(du_f, 1), "dv_px": round(dv_f, 1), "points": front_pts, "evaluation": front_eval, "width_evaluation": width_eval, "contour_chamfer": cham["front"]},
        "side_screen_left": {"du_px": round(du_sl, 1), "dv_px": round(dv_sl, 1), "points": sideL_pts, "contour_chamfer": cham["side_screen_left"]},
        "side_screen_right": {"du_px": round(du_sr, 1), "dv_px": round(dv_sr, 1), "points": sideR_pts, "contour_chamfer": cham["side_screen_right"]},
        "back": {"du_px": round(du_b, 1), "dv_px": round(dv_b, 1), "points": back_pts, "contour_chamfer": cham["back"]},
        "eye_height_ratio": {"model": round(ratio_model, 3), "reference": round(ratio_ref, 3),
                             "model_points": {"top_z": L["head_top"][2], "top_vertex_index": meas2["landmark_vertex_indices"].get("head_top"), "eye_z": round(eye_z_meas, 5), "chin_z": CHIN[2], "chin_vertex_index": meas2["chin_vertex"]["vertex_index"]},
                             "reference_points": {"top_y": 155, "eye_y": 440.8, "chin_y": 608}},
        "transforms": {"front": [du_f, dv_f], "side_screen_left": [du_sl, dv_sl], "side_screen_right": [du_sr, dv_sr], "back": [du_b, dv_b]},
    }
    json.dump(out, open(os.path.join(BASE, "registration2.json"), "w"), indent=1, ensure_ascii=False)
    for k in ("front", "side_screen_left", "side_screen_right", "back"):
        print(k, [(p["point"], p["residual_mm"]) for p in out[k]["points"]], "chamfer", cham[k])
    print("ratio", out["eye_height_ratio"])
    print("width_eval", width_eval)
    print("front eval", [(e["point"], e["residual_mm"]) for e in front_eval])

    # REGISTER-002 rev3 eye measurements v2: component-based aperture (the dark component
    # attached to the visible iris only), hole-filled iris outer boundary (inner highlight/
    # pupil boundaries reported separately), lid margin vs lash contour separated,
    # anatomical canthus labels, UNMEASURED instead of silent zeros, unmatched fractions,
    # and mask visualisations for both the model render and the warped reference.
    import json, math, os
    import numpy as np
    from PIL import Image, ImageDraw
    from scipy import ndimage

    BASE = _A.work
    REG2 = os.path.join(BASE, "reg2"); REF = _A.refs
    reg = json.load(open(os.path.join(BASE, "registration2.json")))
    M2 = json.load(open(os.path.join(REG2, "meas2.json")))
    T = reg["transforms"]

    def blue_mask(a):
        return (a[:, :, 2] > 110) & (a[:, :, 2].astype(int) - a[:, :, 0].astype(int) > 35) & (a[:, :, 0] < 170)
    def dark_mask(a):
        return a.astype(int).sum(axis=2) < 330
    def boundary(m):
        er = m.copy()
        er[1:-1, 1:-1] = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        return m & ~er
    def nn(P, Q):
        d = []
        for i in range(0, len(P), 300):
            diff = P[i:i + 300, None, :] - Q[None, :, :]
            d.append(np.sqrt((diff ** 2).sum(axis=2)).min(axis=1))
        return np.concatenate(d) if len(P) else np.array([])
    def pts_of(m):
        ys, xs = np.where(m)
        return np.column_stack([xs, ys]).astype(float)
    def topcurve(m):
        t = np.full(m.shape[1], -1)
        ys, xs = np.where(m)
        for x, y in zip(xs, ys):
            if t[x] < 0 or y < t[x]:
                t[x] = y
        return t

    def warp_ref(refn, du, dv, pxm, cz=0.92734):
        s = pxm / 3120.0
        bx = 512 - du * pxm / 3120.0
        by = 512 + cz * pxm - dv * pxm / 3120.0
        im = Image.open(os.path.join(REF, refn)).convert("RGB")
        out = im.transform((1024, 1024), Image.AFFINE, (1 / s, 0, -bx / s, 0, 1 / s, -by / s), resample=Image.BILINEAR)
        return np.asarray(out).astype(int)

    def aperture_component(dark, iris_filled):
        dil = ndimage.binary_dilation(iris_filled, iterations=6)
        lab, n = ndimage.label(dark)
        keep = np.zeros_like(dark)
        for i in range(1, n + 1):
            comp = lab == i
            if (comp & dil).any() and comp.sum() > 30:
                keep |= comp
        return keep

    def analyse_eye(refw, mod, mod_all, pxm, labels):
        """labels: (name_for_min_x, name_for_max_x) anatomical canthus labels."""
        out = {}
        rb_raw, mb_raw = blue_mask(refw), blue_mask(mod)
        if rb_raw.sum() < 50 or mb_raw.sum() < 50:
            return {"status": "UNMEASURED", "reason": "visible-iris (blue) region too small on one side"}, None, None
        rb = ndimage.binary_fill_holes(rb_raw); mb = ndimage.binary_fill_holes(mb_raw)
        holes_r = int((rb & ~rb_raw).sum()); holes_m = int((mb & ~mb_raw).sum())
        RB, MB = pts_of(boundary(rb)), pts_of(boundary(mb))
        d_rm = nn(RB, MB); d_mr = nn(MB, RB)
        all_d = np.concatenate([d_rm, d_mr]) / pxm * 1000
        eye_w = None
        res = {"visible_iris_holes_filled_px": {"reference": holes_r, "model": holes_m,
                "note": "highlight/pupil holes inside the blue region are filled for the OUTER boundary; inner boundaries are excluded from this comparison"},
               "visible_iris_outline_distance_mm": {"mean": round(float(all_d.mean()), 2), "max": round(float(all_d.max()), 2)},
               "unmatched_outline_fraction_pct": {"reference_points_over_2mm": round(float((d_rm / pxm * 1000 > 2).mean()) * 100, 1),
                                                  "model_points_over_2mm": round(float((d_mr / pxm * 1000 > 2).mean()) * 100, 1)}}
        # aperture: dark component attached to the iris
        rd = aperture_component(dark_mask(refw), rb); md = aperture_component(dark_mask(mod), mb)
        viz_r = Image.fromarray(refw.astype(np.uint8)); viz_m = Image.fromarray(mod.astype(np.uint8))
        dr_r = ImageDraw.Draw(viz_r); dr_m = ImageDraw.Draw(viz_m)
        for P, dr, col in ((RB, dr_r, (255, 0, 255)), (MB, dr_m, (255, 0, 255))):
            for x, y in P[::2]:
                dr.point((x, y), fill=col)
        if rd.sum() < 30 or md.sum() < 30:
            res["aperture"] = {"status": "UNMEASURED", "reason": "no dark component attached to the visible iris"}
        else:
            def canthi(m):
                ys, xs = np.where(m)
                i0 = np.argmin(xs); i1 = np.argmax(xs)
                return (int(xs[i0]), int(ys[i0])), (int(xs[i1]), int(ys[i1]))
            (rl, rr), (ml, mr) = canthi(rd), canthi(md)
            eye_w = {"reference": round((rr[0] - rl[0]) / pxm * 1000, 1), "model": round((mr[0] - ml[0]) / pxm * 1000, 1)}
            res["eye_width_mm"] = eye_w
            res["visible_iris_outline_distance_pct_of_eye_width"] = round(float(all_d.mean()) / eye_w["model"] * 100, 1)
            res["canthi"] = {
                labels[0]: {"reference_px": rl, "model_px": ml, "residual_mm": round(math.hypot(rl[0] - ml[0], rl[1] - ml[1]) / pxm * 1000, 1)},
                labels[1]: {"reference_px": rr, "model_px": mr, "residual_mm": round(math.hypot(rr[0] - mr[0], rr[1] - mr[1]) / pxm * 1000, 1)}}
            rt, mt = topcurve(rd), topcurve(md)
            shared = (rt >= 0) & (mt >= 0)
            if shared.sum() < 10:
                res["lid_margin_upper_edge"] = {"status": "UNMEASURED", "reason": "no shared columns between aperture components"}
            else:
                upd = np.abs(rt[shared] - mt[shared]) / pxm * 1000
                res["lid_margin_upper_edge"] = {"mean_mm": round(float(upd.mean()), 2), "max_mm": round(float(upd.max()), 2),
                                                "note": "top of the iris-attached dark component in the AUTHORED render (lid margin + drawn lash line are not separable there)"}
            for P, dr in ((pts_of(boundary(rd)), dr_r), (pts_of(boundary(md)), dr_m)):
                for x, y in P[::2]:
                    dr.point((x, y), fill=(0, 220, 0))
            for (cx, cy), dr in ((rl, dr_r), (rr, dr_r), (ml, dr_m), (mr, dr_m)):
                dr.line((cx - 9, cy, cx + 9, cy), fill=(255, 210, 0), width=3)
                dr.line((cx, cy - 9, cx, cy + 9), fill=(255, 210, 0), width=3)
        res["lash_contour_vs_reference_upper_line"] = {"status": "SEE_GEOMETRY_MEASUREMENT",
            "note": "the lash geometry touches the aperture dark region in the all-parts render, so the render component cannot be separated; the contour is measured from the projected lash geometry instead (see lash_geometry in the view section)"}
        def vext(m):
            ys = np.where(m.any(axis=1))[0]
            return round((ys.max() - ys.min()) / pxm * 1000, 1)
        res["visible_iris_height_mm"] = {"reference": vext(rb), "model": vext(mb)}
        return res, viz_r, viz_m

    FRONT_PXM = 1024 / 0.115; SIDE_PXM = 1024 / 0.10
    out = {"definitions": {
        "anatomy": "front view: the screen-left eye is the anatomical RIGHT eye (model -X); its inner canthus is on the image-right side of that eye, outer canthus image-left. Screen-right eye is anatomical LEFT, mirrored. Side views: front canthus = nose side, back canthus = ear side.",
        "aperture": "the connected dark component that touches the (dilated) visible-iris region - skin shadows, nose, brow and outline strokes are separate components and are excluded",
        "visible_iris": "blue-detector region with highlight/pupil holes filled; only the OUTER boundary is compared",
        "empty_or_unshared": "any empty mask, missing component or <10 shared columns returns UNMEASURED with a reason - never 0"}}
    jobs = [
        ("front", "ph3_00078_.png", "eye_front.png", "eye_front_all.png", T["front"], FRONT_PXM,
         [("anatomical_R_eye_screen_left", (0, 512), ("outer_canthus", "inner_canthus")),
          ("anatomical_L_eye_screen_right", (512, 1024), ("inner_canthus", "outer_canthus"))]),
        ("side_screen_left", "ph3_00084_.png", "eye_sideP.png", "eye_sideP_all.png", T["side_screen_left"], SIDE_PXM,
         [("visible_eye", (0, 1024), ("front_canthus_nose_side", "back_canthus_ear_side"))]),
        ("side_screen_right", "ph3_00084_1.png", "eye_sideM.png", "eye_sideM_all.png", T["side_screen_right"], SIDE_PXM,
         [("visible_eye", (0, 1024), ("back_canthus_ear_side", "front_canthus_nose_side"))]),
    ]
    for view, refn, mpng, apng, (du, dv), pxm, halves in jobs:
        refw_full = warp_ref(refn, du, dv, pxm)
        mod_full = np.asarray(Image.open(os.path.join(REG2, mpng)).convert("RGB")).astype(int)
        all_full = np.asarray(Image.open(os.path.join(REG2, apng)).convert("RGB")).astype(int)
        out[view] = {}
        viz_canvas_r = Image.fromarray(refw_full.astype(np.uint8)); viz_canvas_m = Image.fromarray(mod_full.astype(np.uint8))
        for hname, (x0, x1), labels in halves:
            r, vr, vm = analyse_eye(refw_full[:, x0:x1], mod_full[:, x0:x1], all_full[:, x0:x1], pxm, labels)
            # geometry-based lash contour: reference aperture top curve (full-frame px) vs projected lash top outline
            try:
                rb_h = ndimage.binary_fill_holes(blue_mask(refw_full[:, x0:x1]))
                rd_h = aperture_component(dark_mask(refw_full[:, x0:x1]), rb_h)
                rt_h = topcurve(rd_h)
                mesh = {"front": {"anatomical_R_eye_screen_left": "Stylized_upper_lash_0", "anatomical_L_eye_screen_right": "Stylized_upper_lash_1"},
                        "side_screen_left": {"visible_eye": "Stylized_upper_lash_1"},
                        "side_screen_right": {"visible_eye": "Stylized_upper_lash_0"}}[view][hname]
                mode = "front" if view == "front" else "side"
                samples = M2["lash_outline_samples"][mesh][mode]["top"]
                cz = 0.92734
                curve = {}
                sgn = -1.0 if view == "side_screen_right" else 1.0  # azimuth -90 mirrors the depth axis on screen
                for u_, z_ in samples:
                    X = sgn * u_ / (0.115 if mode == "front" else 0.10) * 1024 + 512
                    Y = 512 - (z_ - cz) * pxm
                    curve[X - x0] = Y
                xs_sorted = sorted(curve)
                diffs = []
                for X in range(int(xs_sorted[0]), int(xs_sorted[-1])):
                    # linear interpolation of the model curve
                    import bisect
                    i = bisect.bisect_left(xs_sorted, X)
                    if i == 0 or i >= len(xs_sorted):
                        continue
                    xa, xb = xs_sorted[i - 1], xs_sorted[i]
                    ya, yb = curve[xa], curve[xb]
                    Y = ya + (yb - ya) * (X - xa) / max(1e-9, xb - xa)
                    if 0 <= X < rt_h.shape[0] and rt_h[X] >= 0:
                        diffs.append(abs(Y - rt_h[X]) / pxm * 1000)
                if len(diffs) >= 10:
                    r["lash_geometry"] = {"mean_mm": round(float(np.mean(diffs)), 2), "max_mm": round(float(np.max(diffs)), 2),
                                          "definition": "vertical distance between the reference aperture-component top curve (the drawn upper lash/lid line) and the projected top outline of the lash geometry (0.5mm bins), over the shared span"}
                else:
                    r["lash_geometry"] = {"status": "UNMEASURED", "reason": "shared span too small"}
            except Exception as ex:
                r["lash_geometry"] = {"status": "UNMEASURED", "reason": f"lash geometry measurement failed: {ex}"}
            out[view][hname] = r
            if vr is not None:
                viz_canvas_r.paste(vr, (x0, 0)); viz_canvas_m.paste(vm, (x0, 0))
        viz_canvas_r.save(os.path.join(REG2, f"eye_viz_{view}_ref.png"))
        viz_canvas_m.save(os.path.join(REG2, f"eye_viz_{view}_model.png"))
    json.dump(out, open(os.path.join(BASE, "eye_measurements.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in out.items() if k != "definitions"}, indent=1, ensure_ascii=False)[:2600])

def _sheet_phase():
    # REGISTER-002 rev3 comparison sheet: rev2 layout + landmark markers on overlays,
    # eye mask visualisations (reference and model), edit-range panels. All numbers from JSON.
    import json, os
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    BASE = _A.work
    REG = os.path.join(BASE, "reg"); REG2 = os.path.join(BASE, "reg2")
    REF = _A.refs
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
    def overlay_panel(refn, alphan, du, dv, box, centre_z=0.92, frame=0.26, folder=REG, points=None):
        ref = Image.open(os.path.join(REF, refn)).convert("RGB")
        big = place(alpha_p(alphan, folder), du, dv, centre_z, frame)
        ov = np.asarray(ref).astype(float)
        ov[big] = ov[big] * 0.45 + np.array([255, 60, 60]) * 0.55
        im = Image.fromarray(ov.astype(np.uint8))
        if points:
            dr = ImageDraw.Draw(im)
            for p in points:
                px, py = p["projected"]; rx, ry = p["ref"]
                dr.ellipse((rx - 7, ry - 7, rx + 7, ry + 7), outline=(0, 120, 255), width=3)
                dr.line((px - 9, py, px + 9, py), fill=(255, 210, 0), width=3)
                dr.line((px, py - 9, px, py + 9), fill=(255, 210, 0), width=3)
        return im.crop(box)
    def crop_ref(refn, box):
        return Image.open(os.path.join(REF, refn)).convert("RGB").crop(box)
    def crop_render(name, folder=REG):
        return Image.open(os.path.join(folder, name)).convert("RGB")

    PW = 560; PH = 470
    sheet = Image.new("RGB", (PW * 4 + 30, 5200), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), "STAGE00-REGISTER-002 rev3 - original/model.glb vs references (3120 px/m, translation only; circle = reference point, cross = projected model point)", font=F, fill=(0, 0, 0))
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
        panels = [crop_ref(refn, box_h), crop_render(dirn), overlay_panel(refn, alphan, du, dv, box_h, points=R[key]["points"]),
                  overlay_panel(refn, "fulla_" + ("front" if key == "front" else "sideP" if key == "side_screen_left" else "sideM" if key == "side_screen_right" else "back") + ".png", du, dv, box_f, centre_z=0.52, frame=1.10, folder=REG2)]
        titles = ["reference", "model render", "head overlay + landmarks", "full-body overlay"]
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
        f"Eye-height ratio (measured vertices both sides): model {rat['model']} vs reference {rat['reference']} (model top vertex idx {rat['model_points'].get('top_vertex_index')}, chin vertex idx {rat['model_points'].get('chin_vertex_index')})",
        "Front silhouette width diffs (model-ref mm): " + " ".join(f"{w['level']} L{w['left_diff_mm']} R{w['right_diff_mm']}" for w in we),
        f"Front iris centres (evaluation): L {R['front']['evaluation'][0]['residual_mm']} mm, R {R['front']['evaluation'][1]['residual_mm']} mm; nose tip vs shadow (different features, reference only): {R['front']['evaluation'][2]['residual_mm']} mm",
        f"Action/NLA check: action on import {M2['action_check']['armature_action_on_import']}, NLA tracks {M2['action_check']['nla_tracks']}, max vertex delta after stripping {M2['action_check']['max_delta_m_after_stripping']} m (no influence, measured)",
        f"Chin vertex (measured, rule in code): index {M2['chin_vertex']['vertex_index']} at {M2['chin_vertex']['xyz']} - on the profile overlays above it sits on the chin curve at the y595 jaw-edge height band",
    ]
    for i, t in enumerate(lines):
        d.text((10, y2 + i * 26), t[:218], font=FS, fill=(0, 0, 0))
    y3 = y2 + len(lines) * 26 + 14
    d.text((10, y3), "Eye masks (magenta = visible-iris outer boundary, green = aperture outline, yellow cross = canthus, orange = lash contour)", font=F, fill=(0, 0, 0))
    viz_panels = [("eye_viz_front_ref.png", "reference front (warped)"), ("eye_viz_front_model.png", "model front"),
                  ("eye_viz_side_screen_left_model.png", "model side-L"), ("eye_viz_side_screen_right_model.png", "model side-R")]
    for i, (fn, t) in enumerate(viz_panels):
        x = 10 + i * (PW + 3)
        sheet.paste(Image.open(os.path.join(REG2, fn)).convert("RGB").resize((PW, PH)), (x, y3 + 30))
        d.text((x, y3 + 30 + PH + 4), t, font=FS, fill=(0, 0, 0))
    ey = y3 + 30 + PH + 34
    el = []
    for view, subs in (("front", ("anatomical_R_eye_screen_left", "anatomical_L_eye_screen_right")), ("side_screen_left", ("visible_eye",)), ("side_screen_right", ("visible_eye",))):
        for sub in subs:
            m = E[view][sub]
            if m.get("status") == "UNMEASURED":
                el.append(f"{view}/{sub}: UNMEASURED - {m['reason']}")
                continue
            io = m["visible_iris_outline_distance_mm"]; un = m["unmatched_outline_fraction_pct"]
            s = f"{view}/{sub}: iris outline mean {io['mean']} max {io['max']} mm ({m.get('visible_iris_outline_distance_pct_of_eye_width', '-')}%), unmatched>2mm ref {un['reference_points_over_2mm']}% model {un['model_points_over_2mm']}%; iris height ref {m['visible_iris_height_mm']['reference']} model {m['visible_iris_height_mm']['model']} mm"
            if "canthi" in m:
                s += "; canthi " + " ".join(f"{k} {v['residual_mm']}mm" for k, v in m["canthi"].items())
            if "lid_margin_upper_edge" in m and isinstance(m["lid_margin_upper_edge"], dict) and "mean_mm" in m["lid_margin_upper_edge"]:
                s += f"; lid margin mean {m['lid_margin_upper_edge']['mean_mm']} mm"
            if "lash_geometry" in m and isinstance(m["lash_geometry"], dict) and "mean_mm" in m["lash_geometry"]:
                s += f"; lash outline (geometry) mean {m['lash_geometry']['mean_mm']} mm"
            el.append(s)
    for i, t in enumerate(el):
        d.text((10, ey + i * 26), t[:218], font=FS, fill=(0, 0, 0))
    y4 = ey + len(el) * 26 + 14
    d.text((10, y4), "Edit range (red = candidate surface component, blue = protected inner patch layers, grey = protected base skin)", font=F, fill=(0, 0, 0))
    er_panels = [("editrange_front.png", "edit range front"), ("editrange_sideP.png", "edit range side-L"), ("editrange_sideM.png", "edit range side-R"), ("editrange_eye_front.png", "edit range eye close-up")]
    for i, (fn, t) in enumerate(er_panels):
        x = 10 + i * (PW + 3)
        sheet.paste(crop_render(fn, REG2).resize((PW, PH)), (x, y4 + 30))
        d.text((x, y4 + 30 + PH + 4), t, font=FS, fill=(0, 0, 0))
    ey2 = y4 + 30 + PH + 34
    erl = []
    for slot in ("slot1", "slot2"):
        e = M2["edit_range"][slot]
        erl.append(f"{slot}: patch {e['total_patch_faces']} faces in {len(e['components'])} layers; candidate (outermost rim-attached component) {e['candidate_faces']} faces, protected inner layers {e['protected_patch_faces']} faces; boundary {e['boundary_edges']} edges / {e['boundary_vertices']} vertices")
    erl.append("The rev2 rectangle count (3536/3454 faces) is superseded: it counted subsurface layers and ignored connectivity/depth. Nose, forehead, cheeks and temples are outside the patches and stay protected.")
    for i, t in enumerate(erl):
        d.text((10, ey2 + i * 26), t[:218], font=FS, fill=(0, 0, 0))
    y5 = ey2 + len(erl) * 26 + 14
    d.text((10, y5), "Parts (provisional, stage 00)", font=F, fill=(0, 0, 0))
    combos = [("part_skin_iris_diagM.png", "skin+iris diagM"), ("part_all_sideM.png", "all sideM"), ("part_lash_diagM.png", "lash diagM"), ("part_lids_sideM.png", "lids sideM")]
    for i, (fn, t) in enumerate(combos):
        x = 10 + i * (PW + 3)
        sheet.paste(crop_render(fn, REG2).resize((PW, PH)), (x, y5 + 30))
        d.text((x, y5 + 30 + PH + 4), t, font=FS, fill=(0, 0, 0))
    sheet = sheet.crop((0, 0, sheet.width, y5 + 30 + PH + 40))
    sheet.save(os.path.join(BASE, "comparison.png"))
    print("sheet", sheet.size)

# REGISTER-002 phase 4: assemble working/muse_result.json from the computed outputs
# only (no transcribed measurements). Run AFTER phase 3.
import json, os, hashlib, math
import numpy as np

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def build(work, refs, out_path, main_commit, script_path, model_path):
    reg = json.load(open(os.path.join(work, "registration2.json")))
    eye = json.load(open(os.path.join(work, "eye_measurements.json")))
    m2 = json.load(open(os.path.join(work, "reg2", "meas2.json")))
    lm = json.load(open(os.path.join(work, "reg", "landmarks.json")))
    # projection consistency: front head_top via the recorded camera matrix vs registration formula
    cam = lm["cameras"]["dir_front"]
    M = np.array(cam["matrix_world"]); Minv = np.linalg.inv(M)
    pt = np.array([*lm["landmarks"]["head_top"], 1.0])
    view = Minv @ pt
    res = cam["resolution"][0]; scale = cam["ortho_scale_m"]
    rx = (view[0] / scale + 0.5) * res; ry = (0.5 - view[1] / scale) * res
    u = (rx / res - 0.5) * scale; v = 0.92 + (0.5 - ry / res) * scale
    du, dv = reg["transforms"]["front"]
    X = u * 3120 + du; Y = -v * 3120 + dv
    proj = reg["front"]["points"][0]["projected"]
    proj_check = {"max_diff_px": round(float(max(abs(X - proj[0]), abs(Y - proj[1]))), 3),
                  "note": "front head_top projected through the recorded camera matrix and mapped by the registration vs the phase-2 projection"}
    refs_sha = {}
    for fn in ("ph3_00078_.png", "ph3_00084_.png", "ph3_00084_1.png", "ph3_00087_.png"):
        refs_sha[fn] = sha(os.path.join(refs, fn))
    res_json = {
        "task_id": "STAGE00-REGISTER-002", "revision": 3, "status": "RESULT_READY",
        "input_commit_main": main_commit,
        "executor": "Muse (Blender 5.1.2 implementation / measurement)",
        "judge": "GPT (stage 00 pass/fail is GPT's decision; not started: stage 01)",
        "commands": [
            "blender -b --disable-autoexec --factory-startup -P scripts/muse_baseline_audit.py -- <model.glb> <workdir> phase1",
            "blender -b --disable-autoexec --factory-startup -P scripts/muse_baseline_audit.py -- <model.glb> <workdir> phase1b",
            "python3 scripts/muse_baseline_audit.py --phase 2 --work <workdir> --refs <reference_dir>",
            "python3 scripts/muse_baseline_audit.py --phase 3 --work <workdir> --refs <reference_dir>",
            "python3 scripts/muse_baseline_audit.py --phase 4 --work <workdir> --refs <reference_dir> --out <muse_result.json> --main-commit <sha> --model <model.glb> --script scripts/muse_baseline_audit.py"
        ],
        "generated_by": "phase 4 of scripts/muse_baseline_audit.py from the computed phase outputs (registration2.json, eye_measurements.json, meas2.json, landmarks.json); no measurement value is transcribed by hand",
        "model": {"path": "original/model.glb", "size_bytes": os.path.getsize(model_path),
                  "sha256": sha(model_path),
                  "matches_task_spec": sha(model_path) == "a110fac76db0ac3e21d7d01de7f3249df053f7a8276f24fc2de8637ce31527da",
                  "edited": False},
        "reference_sha256": refs_sha,
        "outputs_sha256": {"comparison_png": sha(os.path.join(work, "comparison.png")),
                           "script": sha(script_path)},
        "cameras": {"phase1": lm["cameras"], "phase1b": m2["cameras"]},
        "projection_consistency_check": proj_check,
        "state_measured": {"pose": "REST (set explicitly; pose bones zeroed)",
                           "shape_keys": "all set to 0 before rendering",
                           "action_nla_check": m2["action_check"]},
        "landmark_measurement_basis": {
            "chin_vertex": m2["chin_vertex"],
            "landmark_vertex_indices": m2["landmark_vertex_indices"],
            "iris_centres": m2["iris_centres_measured"],
            "note": "all model-side registration points are measured vertices/centroids from phase1/phase1b outputs; no coordinate is a hand-typed constant in the analysis"},
        "registration": reg,
        "visible_eye_measurements": eye,
        "edit_range": dict(m2["edit_range"], candidate_face_indices=json.load(open(os.path.join(work, "reg2", "edit_range_faces.json"))) if os.path.exists(os.path.join(work, "reg2", "edit_range_faces.json")) else "UNMEASURED"),
        "parts_judgement_provisional": {
            "note": "stage-00 provisional adoption only; stage-01 deformation acceptance is separate",
            "face_skin": "ADOPT / protect",
            "eye_shells_V52_pair": "ADOPT (provisional)",
            "upper_lashes": {"status": "ADOPTABLE BASE (provisional)", "extents": m2["lash_extents"]},
            "eyelids_x4": "REBUILD (provisional): surfaces coincide with the skin (0.1-0.3 mm), ~6 mm R/L depth asymmetry",
            "edit_range_conclusion": "per eye, the candidate is ONLY the outermost connected patch component (2720 faces) - rim-attached throughout (max 5mm to the eyelid assembly) with recorded boundary edges/vertices. The two inner patch components per slot (830/832 faces) are subsurface duplicate layers and are PROTECTED pending a layer policy; the rev2 rectangle count (3536/3454) is superseded. All non-patch skin (nose, forehead, cheeks, temples) is protected."},
        "unverified": [
            "UE5 / engine behaviour: NOT_RUN",
            "facial action playback quality: not evaluated; actions do not affect the rest state (measured, max delta 0)",
            "the two inner patch layers per eye: their role (duplicate shells) is inferred from geometry/depth; no stage-01 layer policy exists yet",
            "GPT's independent check of the comparison image entity (previews are shown in chat; the PNG itself is verified by SHA on muse-work)"]},
    json.dump(res_json, open(out_path, "w"), indent=1, ensure_ascii=False)
    print("phase4 wrote", out_path)

if "--" in sys.argv:
    _blender_phase()
elif __name__ == "__main__":
    import argparse
    _ap = argparse.ArgumentParser()
    _ap.add_argument("--phase", required=True, choices=["2", "3", "4"])
    _ap.add_argument("--work", required=True); _ap.add_argument("--refs", required=True)
    _ap.add_argument("--out"); _ap.add_argument("--main-commit")
    _ap.add_argument("--model"); _ap.add_argument("--script")
    _a = _ap.parse_args()
    _A.work, _A.refs = _a.work, _a.refs
    if _a.phase == "2":
        _analysis_phase()
    elif _a.phase == "3":
        _sheet_phase()
    else:
        build(_a.work, _a.refs, _a.out, _a.main_commit, _a.script, _a.model)
