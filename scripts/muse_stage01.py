#!/usr/bin/env python3
"""STAGE01-EYES-001 revision 5 - single-entry reproduction driver.

Rebuilds the revision-5 deliverables from the production baseline
(original/model.glb) exactly as executed:

  1. rim: rev4-architecture window warp (envelope Dirichlet on loops A/B
     with skin-gradient depth slide, C pinned, exact harmonic extension
     over the candidate+comp1 union graph) -- reproduced bit-exactly from
     the rev4 field (3,532 verts, max 12.732 mm), because every alternative
     field tried in rev5 either covered the L window or worsened the face
     health (see muse_result.json rim_variants).
  2. shells: rev4 joint disc fit (14.0 x 12.8 mm) + sclera follow/poke
     pushback, then a coupled +0.7 mm world-z raise of both shells (the
     unified-contour survey showed the visible iris sitting ~0.7 mm low).
  3. mask separation (rev4 scheme), lash bands v6 (rev4 builder).
  4. lower-sclera pushback: sclera verts below the reference lower outline
     are pushed behind the candidate's lower sheet (fixes the white region
     under the eyes: 8,366 -> 846 px (R), 5,819 -> 808 px (L)).
  5. finalize: authored shape-key values restored from the base import;
     GLB export; Gate-5 protection diff; GLB image audit; face-health
     audit; final renders.

Usage:
    python3 muse_stage01.py <workdir> <repo_dir> [blender_path]

Prerequisite: <repo_dir>/original/model.glb must be the real 117 MB
binary (Git LFS objects materialised), and <repo_dir>/reference/*.png
must be present. Nothing in <repo_dir> is written.
"""

import os, subprocess, sys

BLENDER_FLAGS = ["-b", "--disable-autoexec", "--factory-startup", "-noaudio"]

PHASES = {
    'import_base.py': 'import bpy, sys\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.import_scene.gltf(filepath="{R}/original/model.glb")\nbpy.ops.wm.save_as_mainfile(filepath="{W}/base.blend")\nprint("SAVED base.blend")\n',
    'analyze_rim.py': 'import bpy, json\nimport numpy as np\nfrom collections import defaultdict\n\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nbpy.ops.wm.open_mainfile(filepath="{W}/base.blend")\nob = bpy.context.scene.objects[MAIN]\nme = ob.data\nMW = np.array(ob.matrix_world)\nkeys = {}\nfor kb in me.shape_keys.key_blocks:\n    a = np.empty(len(kb.data) * 3, dtype=np.float32); kb.data.foreach_get("co", a)\n    keys[kb.name] = a.reshape(-1, 3).astype(np.float64)\nbasis = keys["Basis"]\nworld = basis @ MW[:3, :3].T + MW[:3, 3]\n\n# components per slot via edge adjacency\nedge_faces = defaultdict(list)\nface_verts = [tuple(p.vertices) for p in me.polygons]\nmats = [p.material_index for p in me.polygons]\nfor p in me.polygons:\n    vs = list(p.vertices)\n    for i in range(len(vs)):\n        a, b = vs[i], vs[(i + 1) % len(vs)]\n        e = (a, b) if a < b else (b, a)\n        edge_faces[e].append(p.index)\nparent = list(range(len(me.polygons)))\ndef find(x):\n    while parent[x] != x:\n        parent[x] = parent[parent[x]]; x = parent[x]\n    return x\nfor e, fs in edge_faces.items():\n    if len(fs) == 2:\n        ra, rb = find(fs[0]), find(fs[1])\n        if ra != rb: parent[ra] = rb\ncomp_of = [find(i) for i in range(len(me.polygons))]\n\nout = {"slots": {}}\nfor slot in (1, 2):\n    by_root = defaultdict(list)\n    for i, m in enumerate(mats):\n        if m == slot: by_root[comp_of[i]].append(i)\n    comps = sorted(by_root.values(), key=len, reverse=True)\n    sinfo = {"components": []}\n    comp_vert_sets = []\n    for fs in comps:\n        vs = set()\n        for f in fs: vs.update(face_verts[f])\n        comp_vert_sets.append(vs)\n        sinfo["components"].append({"faces": len(fs), "verts": len(vs),\n                                    "face_range": [min(fs), max(fs)]})\n    cand = comps[0]\n    cand_verts = comp_vert_sets[0]\n    # boundary loops of candidate\n    bedges = defaultdict(int)\n    for f in cand:\n        vs = face_verts[f]\n        for i in range(len(vs)):\n            a, b = vs[i], vs[(i + 1) % len(vs)]\n            e = (a, b) if a < b else (b, a)\n            bedges[e] += 1\n    adj = defaultdict(set)\n    for (a, b), c in bedges.items():\n        if c == 1:\n            adj[a].add(b); adj[b].add(a)\n    # split boundary graph into loops (walk)\n    loops = []\n    seen = set()\n    for start in adj:\n        if start in seen: continue\n        # walk the loop\n        loop = [start]; seen.add(start)\n        prev, cur = None, start\n        while True:\n            nxts = [n for n in adj[cur] if n != prev]\n            if not nxts: break\n            nxt = nxts[0]\n            if nxt == start: break\n            if nxt in seen: break\n            loop.append(nxt); seen.add(nxt)\n            prev, cur = cur, nxt\n        loops.append(loop)\n    loopinfo = []\n    P = {len(comps[i]): world[sorted(comp_vert_sets[i])] for i in range(1, len(comps))}\n    for lp in loops:\n        pts = world[lp]\n        # geometric classification by median nearest distance to comp1/comp2\n        def mind(Pts):\n            d = np.linalg.norm(pts[:, None, :] - Pts[None, :, :], axis=2)\n            return float(np.median(d.min(axis=1)))\n        d1 = mind(P[480]); d2 = mind(P[350] if 350 in P else P[352])\n        cls = "B" if d1 < 0.0005 else ("C" if d2 < 0.0005 else "A")\n        loopinfo.append({"class": cls, "verts": lp,\n                         "n": len(lp),\n                         "centre_uz": [float(pts[:, 0].mean()), float(pts[:, 2].mean())],\n                         "extent_u_mm": float((pts[:, 0].max() - pts[:, 0].min()) * 1000),\n                         "extent_z_mm": float((pts[:, 2].max() - pts[:, 2].min()) * 1000),\n                         "y_range": [float(pts[:, 1].min()), float(pts[:, 1].max())]})\n    sinfo["loops"] = loopinfo\n    sinfo["cand_verts"] = sorted(cand_verts)\n    sinfo["comp1_verts"] = sorted(comp_vert_sets[1])\n    sinfo["comp2_verts"] = sorted(comp_vert_sets[2])\n    out["slots"][str(slot)] = sinfo\n\n# do OpenContour keys differ from Basis inside the candidate region?\ncand_all = set(out["slots"]["1"]["cand_verts"]) | set(out["slots"]["2"]["cand_verts"])\nfor kn in ("OpenContour_R", "OpenContour_L"):\n    d = np.linalg.norm(keys[kn] - basis, axis=1)\n    ch = np.where(d > 1e-7)[0]\n    print(kn, "changed verts total:", len(ch), "inside candidate:", len([c for c in ch if c in cand_all]),\n          "max disp mm:", float(d.max()) * 1000 if len(d) else 0)\njson.dump(out, open("{W}/rim_structure.json", "w"), indent=1)\nfor s, si in out["slots"].items():\n    print("slot", s, "components:", [(c["faces"], c["verts"], c["face_range"]) for c in si["components"]])\n    for li in si["loops"]:\n        print("  loop", li["class"], "n=", li["n"], "centre_uz=", [round(x, 5) for x in li["centre_uz"]],\n              "ext_u=", round(li["extent_u_mm"], 2), "ext_z=", round(li["extent_z_mm"], 2),\n              "y=", [round(x, 4) for x in li["y_range"]])\nprint("ANALYSIS DONE")\n',
    'design4.py': '#!/usr/bin/env python3\n"""STAGE01 rev3: reference traces in the FIXED registration frame.\nExtracts, per eye and view: visible-eye (aperture) contour, iris outline,\nlash band silhouette, crease line. Validates iris centroids against GPT\'s\npublished values. Outputs world-coordinate contours (front) and\n(axis,z) contours (sides). No model data is read or reused."""\nimport json, os\nimport numpy as np\nfrom PIL import Image, ImageDraw\nfrom scipy import ndimage\n\n# work root: contains repo/ (reference images) and s03/ (outputs).\n# The driver (scripts/muse_stage01.py) sets S01_BASE; the default is the\n# author\'s working layout.\nB = os.environ.get("S01_BASE", "{W}/")\nPXM = 3120.0\nREG = {"front": (1252.7096, 3285.2456), "sideL": (1183.4812, 3266.0404), "sideR": (1308.5188, 3260.7904)}\nGPT_C = {"front": [(1169.40, 440.97), (1324.38, 440.71)],\n         "sideL": [(1101.93, 439.15)], "sideR": [(1393.07, 439.15)]}\nREFS = {"front": "ph3_00078_.png", "sideL": "ph3_00084_.png", "sideR": "ph3_00084_1.png"}\n\n\ndef classify(a):\n    R, G, Bl = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)\n    blue = (Bl > 110) & (Bl - R > 35) & (R < 170)\n    dark = (R < 95) & (G < 85) & (Bl < 85)\n    mx = np.maximum(np.maximum(R, G), Bl); mn = np.minimum(np.minimum(R, G), Bl)\n    sclera = (mn > 165) & ((mx - mn) < 48) & ~blue\n    return blue, dark, sclera\n\n\ndef contour_edges(mask):\n    """Per-column top/bottom of a mask -> lists of (col, row)."""\n    cols = np.where(mask.any(axis=0))[0]\n    top, bot = [], []\n    for c in cols:\n        rows = np.where(mask[:, c])[0]\n        top.append((int(c), int(rows.min())))\n        bot.append((int(c), int(rows.max())))\n    return top, bot\n\n\ndef eye_traces(a, cx, cy, view, du, dv):\n    blue, dark, sclera = classify(a)\n    x0, x1, y0, y1 = int(cx - 110), int(cx + 110), int(cy - 95), int(cy + 85)\n    bc = blue[y0:y1, x0:x1]\n    lab, n = ndimage.label(bc)\n    sizes = ndimage.sum(bc, lab, range(1, n + 1)) if n else []\n    main = 1 + int(np.argmax(sizes))\n    iris = lab == main\n    ic = ndimage.center_of_mass(iris)\n    iris_c = (x0 + ic[1], y0 + ic[0])\n    # visible eye: flood from the iris through NOT-SKIN pixels (skin colour is\n    # sampled from forehead/cheek strips of the same crop). The flood region\n    # includes the lash band; the aperture\'s top edge is then the band\'s lower\n    # edge per column (the lid margin), its other edges are the flood boundary.\n    sub = a[y0:y1, x0:x1].astype(float)\n    hsub, wsub = sub.shape[:2]\n    skin_ref = np.concatenate([\n        sub[2:20, wsub // 2 - 30:wsub // 2 + 30].reshape(-1, 3),\n        sub[hsub - 22:hsub - 4, wsub // 2 - 30:wsub // 2 + 30].reshape(-1, 3)])\n    skin_med = np.median(skin_ref, axis=0)\n    dist = np.sqrt(((sub - skin_med) ** 2).sum(axis=2))\n    mxc = sub.max(axis=2); mnc = sub.min(axis=2)\n    sat = (mxc - mnc) / np.maximum(mxc, 1)\n    is_skin = (dist < 40) & (sat < 0.42) & ~blue[y0:y1, x0:x1]\n    notskin = ~is_skin\n    win = np.zeros_like(notskin)\n    gx0, gx1 = int(ic[1] - 64), int(ic[1] + 64)\n    gy0, gy1 = int(ic[0] - 48), int(ic[0] + 38)\n    win[max(0, gy0):gy1, max(0, gx0):gx1] = True\n    lab3, n3 = ndimage.label(notskin & win)\n    keep = lab3[int(ic[0]), int(ic[1])]\n    flood = lab3 == keep\n    flood = ndimage.binary_fill_holes(flood)\n    vis = flood\n    # lash band: dark components in the crop whose pixels lie above the aperture centre\n    dk = dark[y0:y1, x0:x1]\n    lab4, n4 = ndimage.label(dk)\n    band = np.zeros_like(dk)\n    for i in range(1, n4 + 1):\n        comp = lab4 == i\n        ys, xs = np.where(comp)\n        if len(ys) < 25:\n            continue\n        # band component: horizontally overlapping the eye, mostly above iris centre row\n        if xs.min() < ic[1] + 55 and xs.max() > ic[1] - 55 and (ys < ic[0] + 6).mean() > 0.55:\n            band |= comp\n    btop, bbot = contour_edges(band)\n    # aperture edges: bottom = flood bottom; top = band lower edge where the\n    # band is present in the column, else the flood top\n    fbot = dict()\n    for c, r in contour_edges(flood)[1]:\n        fbot[c] = r\n    ftop = dict(contour_edges(flood)[0])\n    bbotmap = dict(bbot)\n    atop, abot = [], []\n    for c in sorted(fbot):\n        abot.append((c, fbot[c]))\n        atop.append((c, bbotmap.get(c, ftop.get(c, fbot[c]))))\n    # crease: thin dark runs 3-16 px above the band top, per column\n    topmap = {}\n    for c, r in btop:\n        topmap[c] = r\n    crease = []\n    for c, r in topmap.items():\n        for rr in range(max(0, r - 17), max(0, r - 2)):\n            if dk[rr, c] and not dk[max(0, rr - 1), c]:\n                crease.append((c + x0, rr + y0))\n                break\n\n    def W(pt):\n        x, y = pt\n        return [round((x - du) / PXM, 6), round((dv - y) / PXM, 6)]\n\n    out = {\n        "iris_centroid_px": [round(iris_c[0], 2), round(iris_c[1], 2)],\n        "iris_centroid_world": W(iris_c),\n        "aperture_top_world": [W((c + x0, r + y0)) for c, r in atop],\n        "opening_top_world": [W((c + x0, ftop.get(c, r) + y0)) for c, r in abot],\n        "aperture_bottom_world": [W((c + x0, r + y0)) for c, r in abot],\n        "aperture_extents_px": {"x": [int(x0 + np.where(vis.any(axis=0))[0].min()), int(x0 + np.where(vis.any(axis=0))[0].max())],\n                                 "y": [int(y0 + min(r for _, r in atop)), int(y0 + max(r for _, r in abot))]},\n        "lash_top_world": [W((c + x0, r + y0)) for c, r in btop],\n        "lash_bottom_world": [W((c + x0, r + y0)) for c, r in bbot],\n        "crease_world": [W(p) for p in crease],\n    }\n    return out, (vis, iris, band, (x0, y0))\n\n\nres = {"px_per_m": PXM, "registration": REG, "gpt_centroids_px": GPT_C, "views": {}}\nfor view, fn in REFS.items():\n    a = np.asarray(Image.open(B + "repo/reference/" + fn).convert("RGB"))\n    du, dv = REG[view]\n    eyes = []\n    masks = []\n    for (cx, cy) in GPT_C[view]:\n        t, m = eye_traces(a, cx, cy, view, du, dv)\n        eyes.append(t)\n        masks.append(m)\n    res["views"][view] = eyes\n    # overlay image\n    ov = Image.fromarray(a).crop((int(min(c[0] for c in GPT_C[view]) - 170), 330,\n                                  int(max(c[0] for c in GPT_C[view]) + 170), 560)).resize((1024, 690))\n    ov.save(B + "s04/trace_overlay_%s.png" % view)\n    for e in eyes:\n        print(view, "iris centroid px:", e["iris_centroid_px"], "world:", e["iris_centroid_world"],\n              "| aperture px x:", e["aperture_extents_px"]["x"], "y:", e["aperture_extents_px"]["y"],\n              "| lash pts:", len(e["lash_top_world"]), "crease pts:", len(e["crease_world"]))\njson.dump(res, open(B + "s04/ref_traces4.json", "w"), indent=1)\nprint("saved s04/ref_traces4.json")\n',
    'targets4.py': '#!/usr/bin/env python3\n"""rev4: derive s04/design_targets.json from s04/ref_traces4.json.\nAdds opening_top (flood top = skin-side boundary) alongside the rev3 fields."""\nimport json, os\nB = os.environ.get("S01_BASE", "{W}/")\nT = json.load(open(B + "s04/ref_traces4.json"))\nfront = T["views"]["front"]\nout = {}\nfor eye, e in zip(("R", "L"), front):\n    top = e["aperture_top_world"]\n    out[eye] = {\n        "iris_centre": e["iris_centroid_world"],\n        "aperture_top": top,\n        "aperture_bottom": e["aperture_bottom_world"],\n        "opening_top": e["opening_top_world"],\n        "lash_top": e["lash_top_world"],\n        "lash_bottom": e["lash_bottom_world"],\n        "aperture_u_range": [top[0][0], top[-1][0]],\n    }\njson.dump(out, open(B + "s04/design_targets.json", "w"), indent=1)\nprint("saved s04/design_targets.json")\n',
    'build_rim5b.py': 'import bpy, json\nimport numpy as np\nfrom collections import defaultdict, deque\n\nimport sys as _s\n_argv = _s.argv[_s.argv.index("--") + 1:]\nBLEND_IN, TARGETS_PATH, BLEND_OUT, REPORT_OUT = _argv\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\ntargets = json.load(open(TARGETS_PATH))\n\nbpy.ops.wm.open_mainfile(filepath=BLEND_IN)\nob = bpy.context.scene.objects[MAIN]\nme = ob.data\nMW = np.array(ob.matrix_world)\nkeys = {}\nfor kb in me.shape_keys.key_blocks:\n    a = np.empty(len(kb.data) * 3, dtype=np.float32); kb.data.foreach_get("co", a)\n    keys[kb.name] = a.reshape(-1, 3).astype(np.float32).astype(np.float64)\nbasis = keys["Basis"]\nworld = basis @ MW[:3, :3].T + MW[:3, 3]\nface_verts = [tuple(p.vertices) for p in me.polygons]\nmats = np.array([p.material_index for p in me.polygons])\nedge_faces = defaultdict(list)\nfor p in me.polygons:\n    vs = list(p.vertices)\n    for i in range(len(vs)):\n        a, b = vs[i], vs[(i + 1) % len(vs)]\n        e = (a, b) if a < b else (b, a)\n        edge_faces[e].append(p.index)\nparent = list(range(len(me.polygons)))\ndef find(x):\n    while parent[x] != x:\n        parent[x] = parent[parent[x]]; x = parent[x]\n    return x\nfor e, fs in edge_faces.items():\n    if len(fs) == 2:\n        ra, rb = find(fs[0]), find(fs[1])\n        if ra != rb: parent[ra] = rb\ncomp_of = np.array([find(i) for i in range(len(me.polygons))])\nvadj = defaultdict(set)\nfor vs in face_verts:\n    for i in range(len(vs)):\n        vadj[vs[i]].add(vs[(i + 1) % len(vs)]); vadj[vs[(i + 1) % len(vs)]].add(vs[i])\n\ndef components(slot):\n    by_root = defaultdict(list)\n    for i in np.where(mats == slot)[0]:\n        by_root[comp_of[i]].append(int(i))\n    return sorted(by_root.values(), key=len, reverse=True)\n\ndef boundary_loops(cand_faces, comp1_pts, comp2_pts):\n    bedges = defaultdict(int)\n    for f in cand_faces:\n        vs = face_verts[f]\n        for i in range(len(vs)):\n            a, b = vs[i], vs[(i + 1) % len(vs)]\n            e = (a, b) if a < b else (b, a)\n            bedges[e] += 1\n    adj = defaultdict(set)\n    for (a, b), c in bedges.items():\n        if c == 1:\n            adj[a].add(b); adj[b].add(a)\n    loops, seen = [], set()\n    for start in adj:\n        if start in seen: continue\n        loop = [start]; seen.add(start)\n        prev, cur = None, start\n        while True:\n            nxts = [n for n in adj[cur] if n != prev]\n            if not nxts: break\n            nxt = nxts[0]\n            if nxt == start or nxt in seen: break\n            loop.append(nxt); seen.add(nxt); prev, cur = cur, nxt\n        loops.append(loop)\n    out = {}\n    for lp in loops:\n        pts = world[lp]\n        def mind(P):\n            d = np.linalg.norm(pts[:, None, :] - P[None, :, :], axis=2)\n            return float(np.median(d.min(axis=1)))\n        cls = "B" if mind(comp1_pts) < 0.0005 else ("C" if mind(comp2_pts) < 0.0005 else "A")\n        out[cls] = lp\n    return out\n\ndef smooth1d(y, win=5, gauss=2.0):\n    h = win // 2\n    xp = np.pad(y, (h, h), mode="edge")\n    med = np.median(np.stack([xp[i:i + len(y)] for i in range(win)]), axis=0)\n    k = np.exp(-0.5 * (np.arange(-4, 5) / gauss) ** 2); k /= k.sum()\n    mp = np.pad(med, (4, 4), mode="edge")\n    return np.convolve(mp, k, mode="same")[4:-4]\n\ndef target_functions(eye):\n    """Cleaned reference aperture as functions zt(u), zb(u) on a u grid."""\n    t = targets[eye]\n    top = np.array(t["opening_top"]); bot = np.array(t["aperture_bottom"])\n    u0 = max(top[:, 0].min(), bot[:, 0].min()); u1 = min(top[:, 0].max(), bot[:, 0].max())\n    grid = np.arange(u0, u1 + 1e-9, 0.00025)\n    zt = smooth1d(np.interp(grid, top[:, 0], top[:, 1]))\n    zb = smooth1d(np.interp(grid, bot[:, 0], bot[:, 1]))\n    zb = np.minimum(zb, zt - 0.0004)\n    return grid, zt, zb\n\ndef envelope_fn(pts_uz, mode):\n    """Upper (mode=max) or lower (mode=min) envelope of a point set as a\n    function z(u): per 0.4mm u-bin keep verts at the envelope, then build a\n    single-valued function by sorting by u and averaging duplicate u."""\n    u = pts_uz[:, 0]; z = pts_uz[:, 1]\n    bins = {}\n    for i in range(len(u)):\n        bins.setdefault(round(float(u[i]) / 0.0004), []).append(i)\n    keep = []\n    for b, idxs in bins.items():\n        zz = z[idxs]\n        lim = zz.max() - 0.0003 if mode == "max" else zz.min() + 0.0003\n        for i in idxs:\n            if (mode == "max" and z[i] >= lim) or (mode == "min" and z[i] <= lim):\n                keep.append(i)\n    keep = np.array(sorted(keep, key=lambda i: u[i]))\n    uu, zz = u[keep], z[keep]\n    keep_out = keep\n    # average duplicates / near-duplicates on a 0.25mm grid\n    grid = np.arange(uu.min(), uu.max() + 1e-9, 0.00025)\n    vals = np.interp(grid, uu, zz)\n    k = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); k /= k.sum()\n    vals = np.convolve(np.pad(vals, (4, 4), mode="edge"), k, mode="same")[4:-4]\n    return grid, vals, keep_out\n\ndef bfs_dist(sources, allowed):\n    dist = {s: 0 for s in sources}\n    dq = deque(sources)\n    while dq:\n        v = dq.popleft()\n        for n in vadj[v]:\n            if n in allowed and n not in dist:\n                dist[n] = dist[v] + 1; dq.append(n)\n    return dist\n\nreport = {"eyes": {}}\ndisp_world = np.zeros_like(world)\nfor slot, eye in ((1, "R"), (2, "L")):\n    comps = components(slot)\n    cand_faces, comp1_faces, comp2_faces = comps\n    def vset(fs):\n        s = set()\n        for f in fs: s.update(face_verts[f])\n        return s\n    cand_v, comp1_v, comp2_v = vset(cand_faces), vset(comp1_faces), vset(comp2_faces)\n    loops = boundary_loops(cand_faces, world[sorted(comp1_v)], world[sorted(comp2_v)])\n    A = loops["A"]; B = loops["B"]\n    tg_grid, tg_zt, tg_zb = target_functions(eye)\n    cu_t, c_top, keep_t = envelope_fn(world[B][:, [0, 2]], "max")\n    cu_b, c_bot, keep_b = envelope_fn(world[A][:, [0, 2]], "min")\n    top_boundary_verts = {int(B[i]) for i in keep_t}\n    bot_boundary_verts = {int(A[i]) for i in keep_b}\n    cu = np.arange(min(cu_t[0], cu_b[0]), max(cu_t[-1], cu_b[-1]) + 1e-9, 0.00025)\n    c_top = np.interp(cu, cu_t, c_top); c_bot = np.interp(cu, cu_b, c_bot)\n    uc0, uc1 = float(cu[0]), float(cu[-1])\n    ut0, ut1 = float(tg_grid[0]), float(tg_grid[-1])\n    def warp(pts_uz, exact=None):\n        u, z = pts_uz[:, 0], pts_uz[:, 1]\n        ct = np.interp(u, cu, c_top); cb = np.interp(u, cu, c_bot)\n        s = np.clip((z - cb) / np.maximum(ct - cb, 1e-6), 0.0, 1.0)\n        s = np.where(s > 0.97, 1.0, np.where(s < 0.03, 0.0, s))\n        un = ut0 + (u - uc0) / (uc1 - uc0) * (ut1 - ut0)\n        zt = np.interp(un, tg_grid, tg_zt); zb = np.interp(un, tg_grid, tg_zb)\n        zn = zb + s * (zt - zb)\n        if exact is not None:\n            for i, mode in enumerate(exact):\n                if mode == "top": zn[i] = zt[i]\n                elif mode == "bot": zn[i] = zb[i]\n        return np.stack([un, zn], axis=1)\n    Adisp = {}\n    Apts = world[A][:, [0, 2]]\n    Anew = warp(Apts, exact=["bot" if v in bot_boundary_verts else None for v in A])\n    for i, v in enumerate(A):\n        Adisp[v] = Anew[i] - Apts[i]\n        disp_world[v, 0], disp_world[v, 2] = Adisp[v]\n    Bdisp = {}\n    Bpts2 = world[B][:, [0, 2]]\n    Bnew = warp(Bpts2, exact=["top" if v in top_boundary_verts else None for v in B])\n    for i, v in enumerate(B):\n        Bdisp[v] = Bnew[i] - Bpts2[i]\n        disp_world[v, 0], disp_world[v, 2] = Bdisp[v]\n    # --- interior: harmonic extension over the candidate graph (A/B pinned\n    #     at the warp values, C pinned at 0). dy for the loop verts comes from\n    #     the smooth skin-field gradient (single-sheet samples: body + C ring).\n    surf_idx = set()\n    for i2 in np.where(mats == 0)[0]:\n        for v2 in face_verts[int(i2)]:\n            uu, yy, zz = world[v2]\n            if abs(uu - world[loops["B"]][:, 0].mean()) < 0.05 and abs(zz - 0.909) < 0.04:\n                surf_idx.add(v2)\n    dCtmp = bfs_dist(list(loops["C"]), cand_v)\n    for v2, d2v in dCtmp.items():\n        if d2v <= 2: surf_idx.add(v2)\n    SP = world[np.array(sorted(surf_idx))]\n    def skin_grad(u, z):\n        d2 = (SP[:, 0] - u) ** 2 + (SP[:, 2] - z) ** 2\n        j = np.argpartition(d2, 27)[:28]\n        w = 1.0 / (np.sqrt(d2[j]) + 1e-5)\n        A_ = np.stack([np.ones(len(j)), SP[j, 0] - u, SP[j, 2] - z], axis=1)\n        try:\n            coef, *_ = np.linalg.lstsq(A_ * w[:, None], SP[j, 1] * w, rcond=None)\n            return float(coef[1]), float(coef[2])\n        except Exception:\n            return 0.0, 0.0\n    for v in list(A) + list(B):\n        gx, gz = skin_grad(world[v, 0], world[v, 2])\n        disp_world[v, 1] = float(np.clip(gx * disp_world[v, 0] + gz * disp_world[v, 2], -0.005, 0.005))\n    def harmonic(verts_set, pinned_disp, iters=500):\n        """Exact harmonic extension via conjugate gradient on the symmetric\n        graph Laplacian (Dirichlet boundary = pinned_disp)."""\n        verts = sorted(verts_set)\n        ix = {v: i for i, v in enumerate(verts)}\n        N = len(verts)\n        maxdeg = max(len([n for n in vadj[v] if n in ix]) for v in verts)\n        NB = np.zeros((N, maxdeg), dtype=int); MK = np.zeros((N, maxdeg))\n        for v, i in ix.items():\n            ns = [ix[n] for n in vadj[v] if n in ix]\n            for k, n in enumerate(ns):\n                NB[i, k] = n; MK[i, k] = 1.0\n        cnt = MK.sum(axis=1)\n        pin = np.zeros(N, dtype=bool)\n        Dp = np.zeros((N, 3))\n        for v, d in pinned_disp.items():\n            pin[ix[v]] = True; Dp[ix[v]] = d\n        free = ~pin\n        fi = np.where(free)[0]\n        # rhs for free verts: sum of pinned neighbours\' values\n        rhs = (Dp[NB] * MK[:, :, None]).sum(axis=1)[fi]\n        def Mv(xf):\n            X = np.zeros((N, 3)); X[fi] = xf\n            s = (X[NB] * MK[:, :, None]).sum(axis=1)\n            return cnt[fi][:, None] * xf - s[fi]\n        x = np.zeros((len(fi), 3))\n        r = rhs - Mv(x)\n        p = r.copy()\n        rs = float((r * r).sum())\n        for _ in range(iters):\n            if rs < 1e-14: break\n            Ap = Mv(p)\n            alpha = rs / max(float((p * Ap).sum()), 1e-30)\n            x = x + alpha * p\n            r = r - alpha * Ap\n            rs2 = float((r * r).sum())\n            p = r + (rs2 / rs) * p\n            rs = rs2\n        D = Dp.copy(); D[fi] = x\n        return {v: D[ix[v]] for v in verts}\n    pinned0 = {}\n    for v in list(A) + list(B): pinned0[v] = disp_world[v].copy()\n    for v in loops["C"]: pinned0[v] = np.zeros(3)\n    # union graph: candidate + comp1, with virtual edges between coincident\n    # verts across the two components so ONE harmonic field moves both\n    # sheets coherently (prevents comp1 poking through the candidate surface)\n    from collections import defaultdict as _dd\n    grid_map = _dd(list)\n    union_v = set(cand_v) | set(comp1_v)\n    for v in union_v:\n        key = tuple(np.round(world[v] / 0.0001).astype(int))\n        grid_map[key].append(v)\n    extra_adj = _dd(set)\n    for key, vs in grid_map.items():\n        if len(vs) > 1:\n            for a_ in vs:\n                for b_ in vs:\n                    if a_ != b_: extra_adj[a_].add(b_)\n    # comp1 coincident verts pinned to the matching B vert\'s displacement\n    Bpts = world[B]\n    for v in comp1_v:\n        d = np.linalg.norm(Bpts - world[v], axis=1)\n        j = int(np.argmin(d))\n        if d[j] < 0.0001:\n            pinned0[v] = disp_world[int(B[j])].copy()\n    saved_vadj = {}\n    for v, ns in extra_adj.items():\n        saved_vadj[v] = vadj[v]\n        vadj[v] = vadj[v] | ns\n    ext = harmonic(union_v, pinned0, iters=800)\n    for v, d in ext.items(): disp_world[v] = d\n    for v, ns in saved_vadj.items(): vadj[v] = ns\n    er = report["eyes"][eye] = {}\n    er["loopA_max_disp_mm"] = float(max(np.linalg.norm(d, axis=0) if False else np.linalg.norm(d) for d in Adisp.values()) * 1000)\n    er["loopB_max_disp_mm"] = float(max(np.linalg.norm(d) for d in Bdisp.values()) * 1000)\n    er["loopC_moved"] = int(len([v for v in loops["C"] if abs(disp_world[v, 0]) + abs(disp_world[v, 2]) > 1e-9]))\n\nmoved_idx = np.where(np.linalg.norm(disp_world, axis=1) > 1e-9)[0]\nreport["total_moved_verts"] = int(len(moved_idx))\nreport["max_disp_mm"] = float(np.linalg.norm(disp_world, axis=1).max() * 1000)\nassert report["max_disp_mm"] < 13.5, "displacement out of range"\n\ndisp_local = disp_world @ MW[:3, :3]\nfor kn, arr0 in keys.items():\n    arr = arr0 + disp_local\n    me.shape_keys.key_blocks[kn].data.foreach_set("co", arr.astype(np.float32).ravel())\nme.update()\njson.dump(report, open(REPORT_OUT, "w"), indent=1)\npass\nbpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)\nprint("RIM REPORT:", json.dumps(report))\nprint("RIM BUILD DONE")\n',
    'export_shells.py': '# Export shell vert coords (world) + disc/sclera split from base.blend.\nimport bpy\nimport numpy as np\n\nbpy.ops.wm.open_mainfile(filepath="{W}/base.blend")\nout = {}\nfor name in ("V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"):\n    ob = bpy.context.scene.objects[name]\n    me = ob.data\n    V = np.empty(len(me.vertices) * 3)\n    me.vertices.foreach_get("co", V)\n    V = V.reshape(-1, 3)\n    MW = np.array(ob.matrix_world)\n    W = (MW[:3, :3] @ V.T).T + MW[:3, 3]\n    disc_v = sorted({int(v) for p in me.polygons if p.material_index == 1 for v in p.vertices})\n    sclr_v = sorted({int(v) for p in me.polygons if p.material_index == 0 for v in p.vertices})\n    np.savez(f"{W}/shell_{name[-1]}.npz",\n             world=W, disc=np.array(disc_v), sclera=np.array(sclr_v))\n    print(name, "matrix_world:\\n", np.round(MW, 4))\n    print(" disc centre(world)", np.round(W[disc_v].mean(axis=0), 5), "sclera centre", np.round(W[sclr_v].mean(axis=0), 5))\nprint("exported")\n',
    'fit_disc_joint.py': '#!/usr/bin/env python3\n"""Joint disc fit: ONE disc size (w,h) shared by both eyes, per-eye centres.\nScore = sum of symmetric chamfers (px) of simulated vs reference visible\niris masks (flood-based segmentation, same as fit_disc.py)."""\nimport json\nimport numpy as np\nfrom PIL import Image\nfrom scipy import ndimage\n\nPXM = 3120.0\nDU, DV = 1252.7096, 3285.2456\nimg = np.asarray(Image.open("{R}/reference/ph3_00078_.png").convert("RGB")).astype(int)\nR, G, Bl = img[:, :, 0], img[:, :, 1], img[:, :, 2]\nblue = (Bl > 110) & (Bl - R > 35) & (R < 170)\ndark = (R < 95) & (G < 85) & (Bl < 85)\ntargets = json.load(open("{W}/design_targets.json"))\n\ndef ref_mask_and_frame(gcx, gcy):\n    x0, x1, y0, y1 = int(gcx - 110), int(gcx + 110), int(gcy - 95), int(gcy + 85)\n    bc = blue[y0:y1, x0:x1]\n    lab, n = ndimage.label(bc)\n    sizes = ndimage.sum(bc, lab, range(1, n + 1))\n    iris_blue = lab == (1 + int(np.argmax(sizes)))\n    ic = ndimage.center_of_mass(iris_blue)\n    sub = img[y0:y1, x0:x1].astype(float)\n    hsub, wsub = sub.shape[:2]\n    skin_ref = np.concatenate([\n        sub[2:20, wsub // 2 - 30:wsub // 2 + 30].reshape(-1, 3),\n        sub[hsub - 22:hsub - 4, wsub // 2 - 30:wsub // 2 + 30].reshape(-1, 3)])\n    skin_med = np.median(skin_ref, axis=0)\n    dist = np.sqrt(((sub - skin_med) ** 2).sum(axis=2))\n    mxc = sub.max(axis=2); mnc = sub.min(axis=2)\n    sat = (mxc - mnc) / np.maximum(mxc, 1)\n    is_skin = (dist < 40) & (sat < 0.42) & ~bc\n    win = np.zeros_like(is_skin)\n    gx0, gx1 = int(ic[1] - 64), int(ic[1] + 64)\n    gy0, gy1 = int(ic[0] - 48), int(ic[0] + 38)\n    win[max(0, gy0):gy1, max(0, gx0):gx1] = True\n    lab3, n3 = ndimage.label(~is_skin & win)\n    flood = ndimage.binary_fill_holes(lab3 == lab3[int(ic[0]), int(ic[1])])\n    dk = dark[y0:y1, x0:x1]\n    lab4, n4 = ndimage.label(dk)\n    band = np.zeros_like(dk)\n    for i in range(1, n4 + 1):\n        comp = lab4 == i\n        ys, xs = np.where(comp)\n        if len(ys) < 25:\n            continue\n        if xs.min() < ic[1] + 55 and xs.max() > ic[1] - 55 and (ys < ic[0] + 6).mean() > 0.55:\n            band |= comp\n    scl = (mnc > 165) & ((mxc - mnc) < 48) & ~bc\n    cand = flood & ~scl & ~band\n    lab5, n5 = ndimage.label(cand)\n    ref = ndimage.binary_fill_holes(lab5 == lab5[int(ic[0]), int(ic[1])])\n    yy, xx = np.mgrid[y0:y1, x0:x1]\n    return ref, (xx - DU) / PXM, -(yy - DV) / PXM\n\neyes = {}\nfor eye, (gcx, gcy) in {"R": (1169.40, 440.97), "L": (1324.38, 440.71)}.items():\n    ref, uu, zz = ref_mask_and_frame(gcx, gcy)\n    t = targets[eye]\n    ab = np.array(t["aperture_bottom"]); at = np.array(t["aperture_top"])\n    bot = np.interp(uu, ab[:, 0], ab[:, 1]); top = np.interp(uu, at[:, 0], at[:, 1])\n    eyes[eye] = {"ref": ref, "u": uu, "z": zz, "bot": bot, "top": top,\n                 "dt_ref": ndimage.distance_transform_edt(~ref)}\n\ndef eye_score(e, cx, cz, w, h):\n    ell = ((e["u"] - cx) / (w / 2)) ** 2 + ((e["z"] - cz) / (h / 2)) ** 2 <= 1.0\n    m = ell & (e["z"] >= e["bot"]) & (e["z"] <= e["top"])\n    if m.sum() < 50:\n        return 1e9\n    dt_m = ndimage.distance_transform_edt(~m)\n    return float(e["dt_ref"][m].mean() + dt_m[e["ref"]].mean())\n\n# start from per-eye fits\nparams = {"w": 0.0140, "h": 0.0121,\n          "R": (-0.026761, 0.910846), "L": (0.022431, 0.910412)}\ndef total(p):\n    return sum(eye_score(eyes[e], p[e][0], p[e][1], p["w"], p["h"]) for e in "RL")\n\nbest = total(params)\nfor it in range(3):\n    step_c = 0.0004 / (it + 1); step_s = 0.0006 / (it + 1)\n    improved = True\n    while improved:\n        improved = False\n        for e in "RL":\n            for d in ((step_c, 0), (-step_c, 0), (0, step_c), (0, -step_c)):\n                q = dict(params); q[e] = (params[e][0] + d[0], params[e][1] + d[1])\n                s = total(q)\n                if s < best - 1e-9:\n                    best, params, improved = s, q, True\n        for key, d in (("w", step_s), ("w", -step_s), ("h", step_s), ("h", -step_s)):\n            q = dict(params); q[key] = params[key] + d\n            s = total(q)\n            if s < best - 1e-9:\n                best, params, improved = s, q, True\nres = {"disc_size": [round(params["w"], 6), round(params["h"], 6)], "total_chamfer_px": round(best, 3)}\nfor e in "RL":\n    cx, cz = params[e]\n    ell = ((eyes[e]["u"] - cx) / (params["w"] / 2)) ** 2 + ((eyes[e]["z"] - cz) / (params["h"] / 2)) ** 2 <= 1.0\n    m = ell & (eyes[e]["z"] >= eyes[e]["bot"]) & (eyes[e]["z"] <= eyes[e]["top"])\n    iou = float((m & eyes[e]["ref"]).sum() / (m | eyes[e]["ref"]).sum())\n    res[e] = {"disc_centre": [round(cx, 6), round(cz, 6)], "iou": round(iou, 4),\n              "chamfer_px": round(eye_score(eyes[e], cx, cz, params["w"], params["h"]), 3)}\nprint(json.dumps(res, indent=1))\njson.dump(res, open("{W}/disc_fit.json", "w"), indent=1)\n',
    'fit_sclera_depth.py': '#!/usr/bin/env python3\n"""Compute the sclera back-shift (world +y) needed so the (x,z)-scaled sclera\nstays behind the iris disc everywhere in the overlap zone.\nRecomputes both transforms from the base shell exports."""\nimport json\nimport numpy as np\n\nfit = json.load(open("{W}/disc_fit.json"))\nDISC0 = {"R": np.array([-0.02513, -0.02506, 0.90682]), "L": np.array([0.02513, -0.02506, 0.90682])}\nSX_D, SZ_D = fit["disc_size"][0] / 0.01464, fit["disc_size"][1] / 0.01388\nSS = (1.28, 1.12)\nCELL = 0.0005\n\nout = {}\nfor eye, tag in (("R", "1"), ("L", "2")):\n    d = np.load(f"{W}/shell_{tag}.npz")\n    W = d["world"]\n    c_old = DISC0[eye]\n    c_new = np.array([fit[eye]["disc_centre"][0], c_old[1], fit[eye]["disc_centre"][1]])\n    t = c_new - c_old\n    D = W[d["disc"]].copy()\n    D[:, 0] = c_old[0] + (D[:, 0] - c_old[0]) * SX_D\n    D[:, 2] = c_old[2] + (D[:, 2] - c_old[2]) * SZ_D\n    D += t\n    S = W[d["sclera"]].copy()\n    S += t\n    S[:, 0] = c_new[0] + (S[:, 0] - c_new[0]) * SS[0]\n    S[:, 2] = c_new[2] + (S[:, 2] - c_new[2]) * SS[1]\n    # front-most y per (x,z) cell for both surfaces\n    def front_grid(P):\n        g = {}\n        for x, y, z in P:\n            k = (int(np.floor(x / CELL)), int(np.floor(z / CELL)))\n            if k not in g or y < g[k]:\n                g[k] = y\n        return g\n    gd, gs = front_grid(D), front_grid(S)\n    pens = []\n    for k, ys in gs.items():\n        if k in gd:\n            pens.append(gd[k] - ys)  # >0: sclera in front of disc\n    pens = np.array(pens)\n    shift = float(max(0.0, pens.max())) + 0.0003 if len(pens) else 0.0003\n    out[eye] = {"overlap_cells": int(len(pens)), "max_penetration_mm": round(float(pens.max()) * 1000, 3) if len(pens) else None,\n                "shift_y_mm": round(shift * 1000, 3)}\n    print(eye, out[eye])\njson.dump(out, open("{W}/sclera_depth.json", "w"), indent=1)\n',
    'build_shells.py': '# STAGE01 rev4 Step 2: re-seat the iris shells on the new rim.\n# Input masked.blend (rev4 rim + mask) -> shells.blend.\n# Disc: scale (14.64x13.88 -> 14.0x12.8mm) + centre to the jointly fitted\n# reference centre (disc_fit.json), applied to Basis + all gaze keys.\n# Sclera: follows the disc translation, then scales about the new disc\n# centre (x1.28, x1.12 in x,z) for window coverage. y (depth) untouched.\n# UVs, weights, key values, topology untouched.\nimport bpy, sys, json\nimport numpy as np\n\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend_in, blend_out = argv\nbpy.ops.wm.open_mainfile(filepath=blend_in)\n\nfit = json.load(open("{W}/disc_fit.json"))\nDISC_W0, DISC_H0 = 0.01464, 0.01388\nDISC_W1, DISC_H1 = fit["disc_size"]\nSCLERA_SCALE = (1.28, 1.12)\nDEPTH = json.load(open("{W}/sclera_depth.json"))\n\nreport = {}\nfor name in ("V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"):\n    ob = bpy.context.scene.objects[name]\n    me = ob.data\n    MW = np.array(ob.matrix_world)\n    Minv = np.linalg.inv(MW)\n    disc_v = sorted({int(v) for p in me.polygons if p.material_index == 1 for v in p.vertices})\n    sclr_v = sorted({int(v) for p in me.polygons if p.material_index == 0 for v in p.vertices})\n    assert not (set(disc_v) & set(sclr_v)), "disc/sclera vert sets overlap"\n    di = np.array(disc_v); si = np.array(sclr_v)\n\n    def get_world(data_obj):\n        C = np.empty(len(me.vertices) * 3)\n        data_obj.foreach_get("co", C)\n        C = C.reshape(-1, 3)\n        return (MW[:3, :3] @ C.T).T + MW[:3, 3]\n\n    def set_from_world(data_obj, W):\n        L = (Minv[:3, :3] @ W.T).T + Minv[:3, 3]\n        data_obj.foreach_set("co", L.reshape(-1).astype(np.float32))\n\n    basis_W = get_world(me.vertices)\n    c_old = basis_W[di].mean(axis=0)\n    eye = "R" if c_old[0] < 0 else "L"\n    c_new = np.array([fit[eye]["disc_centre"][0], c_old[1], fit[eye]["disc_centre"][1]])\n    sx_d, sz_d = DISC_W1 / DISC_W0, DISC_H1 / DISC_H0\n    t = c_new - c_old  # disc translation (y=0)\n\n    def transform(W):\n        P = W.copy()\n        # disc: scale about old centre, then translate (x,z only)\n        D = P[di].copy()\n        D[:, 0] = c_old[0] + (D[:, 0] - c_old[0]) * sx_d\n        D[:, 2] = c_old[2] + (D[:, 2] - c_old[2]) * sz_d\n        D += t\n        P[di] = D\n        # sclera: translate with the disc, scale about the new centre (x,z)\n        S = P[si].copy()\n        S += t\n        S[:, 0] = c_new[0] + (S[:, 0] - c_new[0]) * SCLERA_SCALE[0]\n        S[:, 2] = c_new[2] + (S[:, 2] - c_new[2]) * SCLERA_SCALE[1]\n        S[:, 1] += DEPTH[eye]["shift_y_mm"] / 1000.0  # stay behind the disc\n        P[si] = S\n        return P\n\n    blocks = [("Basis(verts)", me.vertices)]\n    if me.shape_keys:\n        blocks += [(kb.name, kb.data) for kb in me.shape_keys.key_blocks]\n    for label, data_obj in blocks:\n        W = get_world(data_obj)\n        set_from_world(data_obj, transform(W))\n    me.update()\n\n    after_W = get_world(me.vertices)\n    dc = after_W[di]\n    sc = after_W[si]\n    report[name] = {\n        "eye": eye,\n        "disc_centre_before": [round(float(x), 6) for x in c_old],\n        "disc_centre_after": [round(float(x), 6) for x in dc.mean(axis=0)],\n        "disc_size_after_mm": [round(float(x) * 1000, 2) for x in (dc.max(axis=0) - dc.min(axis=0))],\n        "sclera_bbox_after": {"min": [round(float(x), 6) for x in sc.min(axis=0)],\n                              "max": [round(float(x), 6) for x in sc.max(axis=0)]},\n        "n_keys_transformed": len(blocks),\n    }\n    print("SHELLS", name, json.dumps(report[name]))\n\nbpy.ops.wm.save_as_mainfile(filepath=blend_out)\njson.dump(report, open("{W}/shells_report.json", "w"), indent=1)\nprint("SHELLS SAVED", blend_out)\n',
    'raise_shells.py': '# Step 3 coupled adjustment: raise both iris/sclera shells by +0.7 mm in\n# world z (Basis + all shape keys, so gaze keys keep their relative motion).\n# The amount comes from the unified-contour survey: the model\'s visible iris\n# centroid sat ~0.7 mm below the reference\'s in both eyes.\nimport bpy, sys\nimport numpy as np\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend_in, blend_out = argv\nbpy.ops.wm.open_mainfile(filepath=blend_in)\nDZ = np.array([0.0, 0.0, 0.0007])\nfor nm in ("V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"):\n    ob = bpy.context.scene.objects[nm]\n    MW = np.array(ob.matrix_world)\n    dl = np.linalg.inv(MW[:3, :3]) @ DZ\n    me = ob.data\n    for kb in me.shape_keys.key_blocks:\n        a = np.empty(len(kb.data) * 3, dtype=np.float64)\n        kb.data.foreach_get("co", a)\n        P = a.reshape(-1, 3) + dl\n        kb.data.foreach_set("co", P.astype(np.float32).ravel())\n    me.update()\n    print("RAISED", nm, "local delta", np.round(dl, 6))\nbpy.ops.wm.save_as_mainfile(filepath=blend_out)\nprint("RAISE DONE")\n',
    'mask4.py': '# STAGE01 rev3, checkpoint 2: separate the painted design from the geometry.\n# - comp0 faces (both eyes) get a NEW material: the original V65 texture mixed\n#   to a flat skin tone by a NEW mask image painted over the dark painted\n#   design\'s UV footprint (original images untouched).\n# - comp1 faces (the dark rim strip that would cross the moved window) get a\n#   fully transparent material (material-only change; geometry/UV/weights\n#   untouched). Set MASK_COMP1=0 to skip.\nimport bpy, sys, os, json\nimport numpy as np\nfrom collections import defaultdict\n\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend_in, blend_out = argv\nbpy.ops.wm.open_mainfile(filepath=blend_in)\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nmob = bpy.context.scene.objects[MAIN]\nme = mob.data\n\nedge_faces = defaultdict(list)\nfor p in me.polygons:\n    vs = list(p.vertices)\n    for i in range(len(vs)):\n        e = (vs[i], vs[(i + 1) % len(vs)]) if vs[i] < vs[(i + 1) % len(vs)] else (vs[(i + 1) % len(vs)], vs[i])\n        edge_faces[e].append(p.index)\nparent = list(range(len(me.polygons)))\ndef find(x):\n    while parent[x] != x:\n        parent[x] = parent[parent[x]]\n        x = parent[x]\n    return x\nfor e, fs in edge_faces.items():\n    if len(fs) == 2:\n        ra, rb = find(fs[0]), find(fs[1])\n        if ra != rb:\n            parent[ra] = rb\ncomps = defaultdict(list)\nfor p in me.polygons:\n    comps[find(p.index)].append(p.index)\ngroups = {}\nfor root, fs in comps.items():\n    if len(fs) > 50:\n        groups.setdefault(len(fs), []).append(sorted(fs))\ncomp0 = {1: groups[2720][0], 2: groups[2720][1]}\ncomp1 = {1: groups[480][0], 2: groups[480][1]}\n# order by slot: the first 2720 group by min face is slot1\ncomp0 = {}\ncomp1 = {}\nfor fs in groups[2720]:\n    comp0[int(me.polygons[fs[0]].material_index)] = fs\nfor fs in groups[480]:\n    comp1[int(me.polygons[fs[0]].material_index)] = fs\n\nuvl = me.uv_layers.active.data\nreport = {}\nnew_slots = {}\nfor slot in (1, 2):\n    mat = me.materials[slot]\n    # find the base-colour image of this material\n    img_node = None\n    bsdf = None\n    for n in mat.node_tree.nodes:\n        if n.type == "BSDF_PRINCIPLED":\n            bsdf = n\n        if n.type == "TEX_IMAGE" and n.image:\n            img_node = n\n    img = img_node.image\n    Wpx, Hpx = img.size\n    px = np.empty(Wpx * Hpx * 4, dtype=np.float32)\n    img.pixels.foreach_get(px)\n    px = px.reshape(Hpx, Wpx, 4)\n    lum = px[:, :, :3].mean(axis=2)\n    def sample(uv):\n        x = min(Wpx - 1, max(0, int(uv[0] * Wpx)))\n        y = min(Hpx - 1, max(0, int(uv[1] * Hpx)))\n        return lum[y, x], px[y, x, :3]\n    faces = comp0[slot]\n    dark_uv = []\n    skin_cols = []\n    for f in faces:\n        p = me.polygons[f]\n        uvs = [tuple(uvl[li].uv) for li in p.loop_indices]\n        cu = np.mean([u[0] for u in uvs])\n        cv = np.mean([u[1] for u in uvs])\n        l, col = sample((cu, cv))\n        if l < 0.32:\n            dark_uv.append((cu, cv, max(abs(u[0] - cu) for u in uvs), max(abs(u[1] - cv) for u in uvs)))\n        else:\n            skin_cols.append(col)\n    skin_col = np.median(np.array(skin_cols), axis=0) if skin_cols else np.array([0.92, 0.78, 0.70])\n    # mask image: 0 = keep texture, 1 = skin tone; soft blobs over dark faces\n    MW_, MH_ = 1024, 1024\n    yy, xx = np.mgrid[0:MH_, 0:MW_].astype(np.float32)\n    mask = np.zeros((MH_, MW_), dtype=np.float32)\n    for (cu, cv, ru, rv) in dark_uv:\n        cx, cy = cu * MW_, (1.0 - cv) * MH_\n        r = max(6.0, max(ru * MW_, rv * MH_) * 1.15)\n        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)\n        mask = np.maximum(mask, np.clip(1.15 - d2, 0.0, 1.0))\n    mask = np.clip(mask * 1.15, 0, 1)\n    # rev4: smooth the union boundary (per-blob discs left a scalloped edge):\n    # dilate slightly, then box-blur x3, then re-gain.\n    def maxf(a, r):\n        out = a.copy()\n        for dy in range(-r, r + 1):\n            for dx in range(-r, r + 1):\n                out = np.maximum(out, np.roll(np.roll(a, dy, axis=0), dx, axis=1))\n        return out\n    def boxblur(a, r):\n        k = 2 * r + 1\n        c = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode="edge"), axis=0)\n        a = (c[k:] - c[:-k]) / k\n        c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)), mode="edge"), axis=1)\n        return (c[:, k:] - c[:, :-k]) / k\n    mask = maxf(mask, 3)\n    for _ in range(3):\n        mask = boxblur(mask, 5)\n    mask = np.clip(mask * 1.35, 0, 1)\n    mimg = bpy.data.images.new("V65_mask_slot%d" % slot, MW_, MH_)\n    rgba = np.zeros((MH_, MW_, 4), dtype=np.float32)\n    rgba[:, :, 0] = mask[::-1]\n    rgba[:, :, 1] = mask[::-1]\n    rgba[:, :, 2] = mask[::-1]\n    rgba[:, :, 3] = 1.0\n    mimg.pixels.foreach_set(rgba.reshape(-1))\n    mimg.pack()\n    # new material: clone nodes, insert mix before the Principled base colour\n    nmat = mat.copy()\n    nmat.name = "V65_masked_slot%d" % slot\n    nt = nmat.node_tree\n    nbsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")\n    link_in = None\n    for l in nt.links:\n        if l.to_node == nbsdf and l.to_socket.name == "Base Color":\n            link_in = l\n    mix = nt.nodes.new("ShaderNodeMixRGB")\n    mix.blend_type = "MIX"\n    tex = nt.nodes.new("ShaderNodeTexImage")\n    tex.image = mimg\n    rgb = nt.nodes.new("ShaderNodeRGB")\n    rgb.outputs[0].default_value = (float(skin_col[0]), float(skin_col[1]), float(skin_col[2]), 1.0)\n    if link_in is not None:\n        from_sock = link_in.from_socket\n        nt.links.remove(link_in)\n        nt.links.new(from_sock, mix.inputs[1])\n    nt.links.new(tex.outputs["Color"], mix.inputs[0])\n    nt.links.new(rgb.outputs[0], mix.inputs[2])\n    nt.links.new(mix.outputs["Color"], nbsdf.inputs["Base Color"])\n    me.materials.append(nmat)\n    new_slots[slot] = len(me.materials) - 1\n    for f in faces:\n        me.polygons[f].material_index = new_slots[slot]\n    report["slot%d" % slot] = {"dark_faces": len(dark_uv), "comp0_faces": len(faces),\n                              "skin_colour": [round(float(c), 3) for c in skin_col],\n                              "new_material_slot": new_slots[slot],\n                              "source_image": img.name, "source_image_size": [Wpx, Hpx]}\n    print("MASK slot", slot, report["slot%d" % slot])\n\nif os.environ.get("MASK_COMP1", "1") == "1":\n    # comp1 (the dark rim strip wrapping loop B) must not draw its dark line\n    # across the moved window, but a fully transparent strip opened a\n    # see-through slot at the window\'s lower rim (the shell showed as a white\n    # icicle in side views). Give it an opaque flat skin material per slot\n    # instead: the rim reads as lid-margin skin, the shell shows only through\n    # the actual opening. Material-only change; geometry/UV/weights untouched.\n    n1 = 0\n    for slot in (1, 2):\n        skin_col = report["slot%d" % slot]["skin_colour"]\n        smat = bpy.data.materials.new("V65_rim_skin_slot%d" % slot)\n        smat.use_nodes = True\n        sb = next(n for n in smat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")\n        sb.inputs["Base Color"].default_value = (skin_col[0], skin_col[1], skin_col[2], 1.0)\n        sb.inputs["Roughness"].default_value = 0.65\n        me.materials.append(smat)\n        sidx = len(me.materials) - 1\n        for f in comp1[slot]:\n            me.polygons[f].material_index = sidx\n            n1 += 1\n    report["comp1_skin_faces"] = n1\n    print("MASK comp1 skin faces:", n1)\nme.update()\njson.dump(report, open(os.path.join(os.path.dirname(blend_out), "mask_report.json"), "w"), indent=1)\nbpy.ops.wm.save_as_mainfile(filepath=blend_out)\nprint("MASK SAVED", blend_out)\n',
    'build_lash4.py': '# STAGE01 rev4 Step 4 (v2): upper-lash bands on the NEW (coupled) rim.\n# Top edge = the rim\'s opening_top line seated on the evaluated skin surface;\n# bottom edge = the reference band\'s lower BODY edge (tuft dips removed by a\n# rolling maximum), floating just in front of the shell. Ends taper onto the\n# rim. Replaces the original Stylized_upper_lash objects (names kept).\nimport bpy, sys, os, json, math\nimport numpy as np\nfrom mathutils import Vector, Matrix\nfrom mathutils.bvhtree import BVHTree\n\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend_in, blend_out, targets_path = argv\nT = json.load(open(targets_path))\nbpy.ops.wm.open_mainfile(filepath=blend_in)\nsc = bpy.context.scene\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nmob = sc.objects[MAIN]\nme = mob.data\nMW = np.array(mob.matrix_world)\nR = MW[:3, :3]; t = MW[:3, 3]\n# live Basis = the Basis KEY BLOCK\'s data (me.vertices can be a stale copy)\n_kb = me.shape_keys.key_blocks["Basis"]\nV = np.empty(len(me.vertices) * 3)\n_kb.data.foreach_get("co", V)\nV = V.reshape(-1, 3)\nW = (R @ V.T).T + t\n\ndef world_bvh(obj):\n    dg = bpy.context.evaluated_depsgraph_get()\n    ev = obj.evaluated_get(dg)\n    ev_me = bpy.data.meshes.new_from_object(ev)\n    EV = np.empty(len(ev_me.vertices) * 3)\n    ev_me.vertices.foreach_get("co", EV)\n    EV = EV.reshape(-1, 3)\n    om = np.array(obj.matrix_world)\n    EW = (om[:3, :3] @ EV.T).T + om[:3, 3]\n    polys = [[v for v in p.vertices] for p in ev_me.polygons]\n    bvh = BVHTree.FromPolygons([Vector(x) for x in EW], polys)\n    bpy.data.meshes.remove(ev_me)\n    return bvh\n\nbvh_skin = world_bvh(mob)\ndef surf_point(u, z, y0=-0.09):\n    hit = bvh_skin.ray_cast(Vector((u, y0, z)), Vector((0, 1, 0)), 0.2)\n    if hit[0] is None: return None\n    if not (-0.048 < hit[0][1] < -0.004): return None\n    return np.array(hit[0])\n\narm = next(o for o in sc.objects if o.type == "ARMATURE")\ngroup_names = [g.name for g in mob.vertex_groups]\nMW8 = []\nfor v in me.vertices:\n    row = np.zeros(len(group_names))\n    for g in v.groups: row[g.group] = g.weight\n    MW8.append(row)\nMW8 = np.array(MW8)\n\nband_mat = bpy.data.materials.new("Stylized_lash_rev4")\nband_mat.use_nodes = True\n_rb = next(n for n in band_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")\n_rb.inputs["Base Color"].default_value = (0.045, 0.028, 0.02, 1.0)\n_rb.inputs["Roughness"].default_value = 0.5\n\ndef body_edge(lb):\n    """Band lower BODY edge: rolling maximum (kills downward tuft dips),\n    then a light smoothing pass."""\n    u, z = lb[:, 0], lb[:, 1].copy()\n    zm = z.copy()\n    for i in range(len(z)):\n        zm[i] = z[max(0, i - 3):i + 4].max()\n    for _ in range(2):\n        zs = zm.copy()\n        zs[1:-1] = 0.25 * zm[:-2] + 0.5 * zm[1:-1] + 0.25 * zm[2:]\n        zm = zs\n    return u, zm\n\nNC = 34\nreport = {}\nfor eye, lname, shell_name in (("R", "Stylized_upper_lash_0", "V52_fixed_curve_and_iris_1"),\n                               ("L", "Stylized_upper_lash_1", "V52_fixed_curve_and_iris_2")):\n    lb = np.array(T[eye]["lash_bottom"])\n    ot = np.array(T[eye]["opening_top"])\n    bu, bz = body_edge(lb)\n    us = np.linspace(bu.min(), bu.max(), NC)\n    bvh_shell = world_bvh(sc.objects[shell_name])\n    def shell_front_y(u, z):\n        hit = bvh_shell.ray_cast(Vector((u, -0.09, z)), Vector((0, 1, 0)), 0.2)\n        if hit[0] is None: return None\n        y = float(hit[0][1])\n        return y if -0.042 < y < -0.012 else None\n    NR = 9\n    COLS = []\n    for i in range(NC):\n        u = float(us[i])\n        zt = float(np.interp(u, ot[:, 0], ot[:, 1]))\n        zb = float(np.interp(u, bu, bz))\n        d_end = min(u - us[0], us[-1] - u)\n        if d_end < 0.0022:\n            f = max(0.0, d_end / 0.0022)\n            zb = zb + (zt - 0.0006 - zb) * (1 - f * f)\n        zb_ext = zb - 0.0012  # lowest row lies on the shell, covering the wall lip\n        zrows = list(np.linspace(zt, zb_ext, NR))\n        rows = []\n        for j, zj in enumerate(zrows):\n            if j == NR - 1:\n                yb = shell_front_y(u, zj)\n                if yb is not None:\n                    rows.append(np.array([u, yb - 0.0003, zj]))\n                    continue\n            hp = surf_point(u, zj)\n            if hp is not None:\n                rows.append(np.array([u, float(hp[1]) - 0.0006, zj]))\n            else:\n                yb = shell_front_y(u, zj)\n                if yb is not None:\n                    rows.append(np.array([u, yb - 0.0003, zj]))\n                else:\n                    rows.append(None)\n        # fill missing rows by interpolation/extrapolation in y\n        known = [j for j in range(NR) if rows[j] is not None]\n        assert known, "column with no seat at all"\n        for j in range(NR):\n            if rows[j] is None:\n                zj = zrows[j]\n                lo = max([k for k in known if k < j], default=None)\n                hi = min([k for k in known if k > j], default=None)\n                if lo is not None and hi is not None:\n                    y = rows[lo][1] + (rows[hi][1] - rows[lo][1]) * (j - lo) / (hi - lo)\n                elif lo is not None:\n                    y = rows[lo][1]\n                else:\n                    y = rows[hi][1]\n                rows[j] = np.array([u, y, zj])\n        COLS.append(rows)\n    # smooth each row\'s depth along the columns (the raw skin seating jumps\n    # between facets and the band weaves in/out of the wall), then restore a\n    # small forward margin\n    for j in range(NR):\n        ys = np.array([COLS[i][j][1] for i in range(NC)])\n        yp = np.pad(ys, (1, 1), mode="edge")\n        ys = sum(yp[k:k + NC] for k in range(3)) / 3.0\n        for i in range(NC):\n            COLS[i][j][1] = ys[i] - 0.0002\n    for _round in range(3):\n        moved = 0\n        for i in range(NC):\n            for j in range(NR):\n                p = COLS[i][j]\n                hit = bvh_skin.ray_cast(Vector((float(p[0]), -0.09, float(p[2]))), Vector((0, 1, 0)), 0.2)\n                if hit[0] is None:\n                    continue\n                hy = float(hit[0][1])\n                if -0.048 < hy < -0.004 and p[1] > hy - 0.0005:\n                    p[1] = hy - 0.0005\n                    moved += 1\n        if moved == 0:\n            break\n    verts_w = []\n    for rows in COLS:\n        for r in rows: verts_w.append(r)\n        for r in rows: verts_w.append(r + np.array([0, 0.0008, 0]))\n    NV = 2 * NR\n    faces = []\n    for i in range(NC - 1):\n        a, b = i * NV, (i + 1) * NV\n        for j in range(NR - 1):\n            faces.append([a + j, b + j, b + j + 1, a + j + 1])                       # front strip\n            faces.append([a + NR + j + 1, b + NR + j + 1, b + NR + j, a + NR + j])   # back strip\n        faces.append([a, b, b + NR, a + NR])                                         # top cap\n        faces.append([a + NR - 1, b + NR - 1, b + NV - 1, a + NV - 1])               # bottom cap\n    for base_c, flip in ((0, False), ((NC - 1) * NV, True)):\n        for j in range(NR - 1):\n            q = [base_c + j, base_c + NR + j, base_c + NR + j + 1, base_c + j + 1]\n            faces.append(q[::-1] if flip else q)\n    nme = bpy.data.meshes.new(lname + "_mesh")\n    nme.from_pydata([tuple(v) for v in verts_w], [], faces)\n    nme.update()\n    nme.materials.append(band_mat)\n    uvl = nme.uv_layers.new(name="UVMap")\n    for i in range(len(verts_w)):\n        uvl.data[i].uv = (0.5, 0.5)\n    old = sc.objects.get(lname)\n    if old: bpy.data.objects.remove(old, do_unlink=True)\n    nob = bpy.data.objects.new(lname, nme)\n    sc.collection.objects.link(nob)\n    nob.parent = arm\n    nob.matrix_parent_inverse = Matrix(arm.matrix_world).inverted()\n    nob.matrix_basis = Matrix.Identity(4)\n    for gn in group_names:\n        nob.vertex_groups.new(name=gn)\n    for i, wpt in enumerate(verts_w):\n        d2 = ((W - wpt) ** 2).sum(axis=1)\n        nv = int(np.argmin(d2))\n        row = MW8[nv]\n        for gi, wv in enumerate(row):\n            if wv > 1e-4:\n                nob.vertex_groups[gi].add([i], float(wv), "REPLACE")\n    mod = nob.modifiers.new("Armature", "ARMATURE")\n    mod.object = arm\n    nob.shape_key_add(name="Basis")\n    kb_oc = nob.shape_key_add(name="OpenContour"); kb_oc.value = 0.0\n    cen = np.array(verts_w).mean(axis=0)\n    axis_pt = cen + np.array([0, 0, -0.004])\n    for kname, ang in (("BlinkMid", 0.19), ("Blink", 0.38)):\n        kb = nob.shape_key_add(name=kname); kb.value = 0.0\n        arr = np.empty(len(verts_w) * 3)\n        kb.data.foreach_get("co", arr)\n        arr = arr.reshape(-1, 3)\n        Wk = arr.copy()\n        rel = Wk - axis_pt\n        ca, sa = math.cos(ang), math.sin(ang)\n        y2 = rel[:, 1] * ca - rel[:, 2] * sa\n        z2 = rel[:, 1] * sa + rel[:, 2] * ca\n        blend = np.clip((Wk[:, 2] - (axis_pt[2] - 0.004)) / 0.006, 0, 1)\n        Wk2 = Wk.copy()\n        Wk2[:, 1] = axis_pt[1] + rel[:, 1] + blend * (y2 - rel[:, 1])\n        Wk2[:, 2] = axis_pt[2] + rel[:, 2] + blend * (z2 - rel[:, 2])\n        kb.data.foreach_set("co", Wk2.reshape(-1).astype(np.float32))\n    dg2 = bpy.context.evaluated_depsgraph_get()\n    evob = nob.evaluated_get(dg2)\n    _em = bpy.data.meshes.new_from_object(evob)\n    _ev = np.empty(len(_em.vertices) * 3)\n    _em.vertices.foreach_get("co", _ev)\n    _ev = _ev.reshape(-1, 3)\n    _emw = np.array(evob.matrix_world)\n    cen_ev = ((_emw[:3, :3] @ _ev.T).T + _emw[:3, 3]).mean(axis=0)\n    bpy.data.meshes.remove(_em)\n    report[lname] = {"verts": len(verts_w), "faces": len(faces),\n                     "top_z_max_mm": round(float(max(float(np.interp(float(u), ot[:, 0], ot[:, 1])) for u in us)) * 1000, 2),\n                     "evaluated_centre_world": [round(float(x), 4) for x in cen_ev]}\n    print("LASH4v2", lname, report[lname])\njson.dump(report, open(os.path.join(os.path.dirname(blend_out), "lash4_report.json"), "w"), indent=1)\nbpy.ops.wm.save_as_mainfile(filepath=blend_out)\nprint("LASH4v2 SAVED", blend_out)\n',
    'pushback_lower.py': '# Lower-sclera exposure fix: in the assembled model the sclera bowl\'s lower\n# front sits IN FRONT of the candidate\'s lower sheet, so white shows below\n# the reference lower outline. Push sclera verts whose (u, z) column lies\n# below the aperture_bottom trace (minus 0.3 mm margin) back along +y until\n# they are 0.25 mm behind the candidate sheet\'s surface in that column\n# (front-most candidate crossing of the column ray). Disc verts untouched;\n# the same world delta is applied to Basis + all 33 key blocks (gaze keys\n# carry no sclera delta, so they are preserved exactly).\n# Usage: pushback_lower.py <lashed5b.blend> <targets.json> <out.blend> <report.json>\nimport bpy, sys, json\nimport numpy as np\nfrom mathutils.bvhtree import BVHTree\nfrom mathutils import Vector\n\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend_in, targets_path, blend_out, report_out = argv\ntargets = json.load(open(targets_path))\nbpy.ops.wm.open_mainfile(filepath=blend_in)\nsc = bpy.context.scene\nmob = sc.objects[MAIN]\nfor ob in sc.objects:\n    if ob.type == "MESH" and ob.data.shape_keys:\n        for kb in ob.data.shape_keys.key_blocks:\n            kb.value = 0.0\ndg = bpy.context.evaluated_depsgraph_get()\nev = mob.evaluated_get(dg)\nbvh = BVHTree.FromObject(ev, dg)\nMWm = np.array(mob.matrix_world)\niMWm = np.linalg.inv(MWm)\n\nreport = {}\nfor nm, eye in (("V52_fixed_curve_and_iris_1", "R"), ("V52_fixed_curve_and_iris_2", "L")):\n    o = sc.objects[nm]\n    me = o.data\n    MW = np.array(o.matrix_world)\n    iMW = np.linalg.inv(MW)\n    scl = sorted({int(v) for p in me.polygons if p.material_index == 0 for v in p.vertices})\n    bot = np.array(targets[eye]["aperture_bottom"])\n    deltas = {}\n    kb0 = me.shape_keys.key_blocks["Basis"]\n    a = np.empty(len(kb0.data) * 3, dtype=np.float64)\n    kb0.data.foreach_get("co", a)\n    P0 = a.reshape(-1, 3)\n    W0 = P0 @ MW[:3, :3].T + MW[:3, 3]\n    for v in scl:\n        w = W0[v]\n        u, z = w[0], w[2]\n        if u < bot[:, 0].min() or u > bot[:, 0].max():\n            continue\n        zb = float(np.interp(u, bot[:, 0], bot[:, 1]))\n        if z > zb - 0.0003:\n            continue\n        # column ray against the main mesh (local frame), from the front\n        lo = iMWm[:3, :3] @ np.array([u, -0.09, z]) + iMWm[:3, 3]\n        ln = iMWm[:3, :3] @ np.array([0.0, 1.0, 0.0])\n        ln = ln / np.linalg.norm(ln)\n        hits = []\n        origin = Vector(lo); direction = Vector(ln)\n        for _ in range(6):\n            hit, nrm, fi, dist = bvh.ray_cast(origin, direction, 0.2)\n            if hit is None:\n                break\n            hw = MWm[:3, :3] @ np.array(hit) + MWm[:3, 3]\n            hits.append(float(hw[1]))\n            origin = Vector(np.array(hit) + ln * 0.0004)\n        # accept only crossings NEAR the vert: the sheet must lie within\n        # [-2 mm, +8 mm] of the vert\'s depth; distant hits (back of the head\n        # through the window gap) are not the sheet.\n        near = [h for h in hits if -0.002 < h - w[1] < 0.008]\n        if not near:\n            continue\n        sheet_y = min(near)  # front-most nearby main-mesh surface in this column\n        target_y = sheet_y + 0.00025  # 0.25 mm behind it\n        if w[1] < target_y:\n            deltas[v] = min(target_y - w[1], 0.006)\n    report[eye] = {"sclera_verts_pushed": len(deltas),\n                   "max_push_mm": round(max(deltas.values()) * 1000, 3) if deltas else 0.0,\n                   "mean_push_mm": round(float(np.mean(list(deltas.values()))) * 1000, 3) if deltas else 0.0}\n    if deltas:\n        dl = {v: iMW[:3, :3] @ np.array([0.0, d, 0.0]) for v, d in deltas.items()}\n        for kb in me.shape_keys.key_blocks:\n            a = np.empty(len(kb.data) * 3, dtype=np.float64)\n            kb.data.foreach_get("co", a)\n            P = a.reshape(-1, 3)\n            for v, d in dl.items():\n                P[v] = P[v] + d\n            kb.data.foreach_set("co", P.astype(np.float32).ravel())\n        me.update()\n    print("PUSHBACK", eye, report[eye])\n\njson.dump(report, open(report_out, "w"), indent=1)\nbpy.ops.wm.save_as_mainfile(filepath=blend_out)\nprint("PUSHBACK DONE")\n',
    'finalize5.py': '# Finalize: restore the authored shape-key VALUES from the base import\n# (all objects), then save the deliverable blend.\n# Usage: finalize5.py <base.blend> <in.blend> <out.blend>\nimport bpy, sys, json\nargv = sys.argv[sys.argv.index("--") + 1:]\nbase_path, in_path, out_path = argv\nbpy.ops.wm.open_mainfile(filepath=base_path)\nvals = {}\nfor ob in bpy.context.scene.objects:\n    if ob.type == "MESH" and ob.data.shape_keys:\n        vals[ob.name] = {kb.name: kb.value for kb in ob.data.shape_keys.key_blocks}\nbpy.ops.wm.open_mainfile(filepath=in_path)\nrestored = {}\nfor ob in bpy.context.scene.objects:\n    if ob.type == "MESH" and ob.data.shape_keys and ob.name in vals:\n        for kb in ob.data.shape_keys.key_blocks:\n            if kb.name in vals[ob.name] and abs(kb.value - vals[ob.name][kb.name]) > 1e-9:\n                kb.value = vals[ob.name][kb.name]\n                restored.setdefault(ob.name, {})[kb.name] = kb.value\nprint("RESTORED VALUES:", json.dumps(restored))\nbpy.ops.wm.save_as_mainfile(filepath=out_path)\nprint("FINALIZE5 DONE")\n',
    'finalize.py': '# STAGE01 rev3 finalize: shape-key evaluation on the SAVED build (new lash\n# Blink, shell gaze keys, main OpenContour), Head-bone deformation coherence,\n# GLB export + reload check. Usage: finalize.py <blend> <glb_out> <out.json>\nimport bpy, sys, os, json\nimport numpy as np\n\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend, glb_out, out_json = argv\nres = {}\nbpy.ops.wm.open_mainfile(filepath=blend)\nscene = bpy.context.scene\nfor ob in scene.objects:\n    if ob.type == "MESH" and ob.data.shape_keys:\n        for kb in ob.data.shape_keys.key_blocks:\n            kb.value = 0.0\n\ndef eval_pts(ob, dg):\n    ev = ob.evaluated_get(dg)\n    me = ev.to_mesh()\n    P = np.array([tuple(v.co) for v in me.vertices], dtype=np.float64)\n    ev.to_mesh_clear()\n    MW = np.array(ev.matrix_world)\n    return (MW[:3, :3] @ P.T).T + MW[:3, 3]\n\ndg = bpy.context.evaluated_depsgraph_get()\nkeycheck = {}\nfor nm in ("Stylized_upper_lash_0", "Stylized_upper_lash_1"):\n    ob = scene.objects[nm]\n    P0 = eval_pts(ob, dg)\n    ob.data.shape_keys.key_blocks["Blink"].value = 1.0\n    dg = bpy.context.evaluated_depsgraph_get()\n    P1 = eval_pts(ob, dg)\n    keycheck[nm + ".Blink"] = {"verts": int(len(P0)),\n                               "centroid_shift_mm": round(float(np.linalg.norm(P1.mean(axis=0) - P0.mean(axis=0))) * 1000, 3),\n                               "max_vert_shift_mm": round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)}\n    ob.data.shape_keys.key_blocks["Blink"].value = 0.0\nfor nm in ("V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2"):\n    ob = scene.objects[nm]\n    names = [kb.name for kb in ob.data.shape_keys.key_blocks if kb.name != "Basis"]\n    P0 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n    shifts = {}\n    for kn in names[:4]:\n        ob.data.shape_keys.key_blocks[kn].value = 1.0\n        P1 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n        shifts[kn] = round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)\n        ob.data.shape_keys.key_blocks[kn].value = 0.0\n    keycheck[nm + ".gaze_keys_sampled"] = {"n_keys": len(names), "max_vert_shift_mm_per_key": shifts}\nmain = scene.objects["b3009adc_9469_426a_a5c4_db407b27e1d3"]\nfor kn in ("OpenContour_R", "OpenContour_L"):\n    P0 = eval_pts(main, bpy.context.evaluated_depsgraph_get())\n    main.data.shape_keys.key_blocks[kn].value = 1.0\n    P1 = eval_pts(main, bpy.context.evaluated_depsgraph_get())\n    keycheck["main." + kn] = {"max_vert_shift_mm": round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)}\n    main.data.shape_keys.key_blocks[kn].value = 0.0\nres["key_evaluation_on_saved_file"] = keycheck\n\narm = scene.objects["Armature"]\npb = next((b for b in arm.pose.bones if "Head" in b.name), arm.pose.bones[0])\nres["head_bone_used"] = pb.name\npb.rotation_mode = "XYZ"\nnames = ["Stylized_upper_lash_0", "Stylized_upper_lash_1", "V52_fixed_curve_and_iris_1",\n         "V52_fixed_curve_and_iris_2", "b3009adc_9469_426a_a5c4_db407b27e1d3"]\nbase = {nm: eval_pts(scene.objects[nm], bpy.context.evaluated_depsgraph_get()).mean(axis=0) for nm in names}\npb.rotation_euler = (0.0, 0.0, 0.21)\ndg = bpy.context.evaluated_depsgraph_get()\nmoved = {}\nfor nm, c0 in base.items():\n    P = eval_pts(scene.objects[nm], dg)\n    moved[nm] = round(float(np.linalg.norm(P.mean(axis=0) - c0)) * 1000, 2)\npb.rotation_euler = (0, 0, 0)\nres["head_pose_centroid_motion_mm"] = moved\n\nbpy.ops.export_scene.gltf(filepath=glb_out, export_apply=False, export_yup=True)\nres["glb_bytes"] = os.path.getsize(glb_out)\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.import_scene.gltf(filepath=glb_out)\nsc2 = bpy.context.scene\nobjs = [o for o in sc2.objects if o.type == "MESH"]\narms = [o for o in sc2.objects if o.type == "ARMATURE"]\ninfo = {"mesh_objects": len(objs), "bones": len(arms[0].data.bones) if arms else 0, "objects": {}}\nfor o in objs:\n    info["objects"][o.name] = {"verts": len(o.data.vertices), "polys": len(o.data.polygons),\n                               "shape_keys": len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0}\nres["glb_reload"] = info\njson.dump(res, open(out_json, "w"), indent=1)\nprint("FINALIZE DONE")\n',
    'gate5.py': '# STAGE01 rev4 Gate 5: full protection verification.\n# Usage: gate5.py <base.blend> <final.blend> <out.json>\n# A) fingerprint diff with the rev4 allowance scope:\n#    main mesh geometry may change ONLY on candidate(comp0) + comp1 verts\n#    (all key blocks); materials only comp0->mask slots, comp1->skin slots.\n#    Everything else (bones, pose, actions, images, other objects, shells\'\n#    UV/weights) must be identical.\n# B) key evaluation + Head-bone coherence on the saved final file.\nimport bpy, sys, json, hashlib\nimport numpy as np\nfrom collections import defaultdict\n\ndef H(data: bytes): return hashlib.sha256(data).hexdigest()\ndef arr_hash(arr): return H(np.ascontiguousarray(arr).tobytes())\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nSHELLS = ("V52_fixed_curve_and_iris_1", "V52_fixed_curve_and_iris_2")\nBANDS = ("Stylized_upper_lash_0", "Stylized_upper_lash_1")\n\ndef fingerprint(blend):\n    bpy.ops.wm.open_mainfile(filepath=blend)\n    fp = {"objects": {}, "images": {}, "actions": {}, "bones": {}, "pose": {}}\n    arm = None\n    for ob in bpy.context.scene.objects:\n        info = {"type": ob.type}\n        if ob.type == "MESH":\n            me = ob.data\n            info["verts"] = len(me.vertices)\n            info["polys"] = len(me.polygons)\n            info["materials"] = [m.name if m else None for m in me.materials]\n            info["shape_keys"] = []\n            if me.shape_keys:\n                for kb in me.shape_keys.key_blocks:\n                    a = np.empty(len(kb.data) * 3, dtype=np.float32)\n                    kb.data.foreach_get("co", a)\n                    info["shape_keys"].append({"name": kb.name, "value": kb.value, "sha": arr_hash(a)})\n            info["vertex_groups"] = [g.name for g in ob.vertex_groups]\n            info["modifiers"] = [(m.type, getattr(m, "object", None).name if getattr(m, "object", None) else None) for m in ob.modifiers]\n            w = [[(g.group, round(g.weight, 6)) for g in v.groups] for v in me.vertices]\n            info["weights_sha"] = H(json.dumps(w).encode())\n            if me.uv_layers.active:\n                L = np.empty(len(me.loops) * 2, dtype=np.float32)\n                me.uv_layers.active.data.foreach_get("uv", L)\n                info["uv_sha"] = arr_hash(L)\n            info["parent"] = ob.parent.name if ob.parent else None\n            info["hide_render"] = ob.hide_render\n        if ob.type == "ARMATURE":\n            arm = ob\n        fp["objects"][ob.name] = info\n    if arm:\n        for b in arm.data.bones:\n            fp["bones"][b.name] = {"parent": b.parent.name if b.parent else None,\n                                   "head": [round(v, 6) for v in b.head_local],\n                                   "tail": [round(v, 6) for v in b.tail_local],\n                                   "matrix_local_sha": arr_hash(np.array(b.matrix_local, dtype=np.float64))}\n        fp["armature_matrix_world_sha"] = arr_hash(np.array(arm.matrix_world, dtype=np.float64))\n        for pb in arm.pose.bones:\n            fp["pose"][pb.name] = arr_hash(np.array(pb.matrix, dtype=np.float64))\n    for im in bpy.data.images:\n        d = {"size": list(im.size), "source": im.source}\n        if im.packed_file:\n            d["packed_sha256"] = H(im.packed_file.data)\n        if im.size[0] > 0:\n            px = np.empty(int(im.size[0]) * int(im.size[1]) * 4, dtype=np.float32)\n            im.pixels.foreach_get(px)\n            d["pixels_sha256"] = arr_hash(px)\n        fp["images"][im.name] = d\n    for act in bpy.data.actions:\n        try:\n            fcs = []\n            for layer in act.layers:\n                for strip in layer.strips:\n                    cb = getattr(strip, "channelbag", None)\n                    if cb is not None:\n                        fcs.extend(list(cb.fcurves))\n            if not fcs and hasattr(act, "fcurves"):\n                fcs = list(act.fcurves)\n        except Exception:\n            fcs = list(act.fcurves) if hasattr(act, "fcurves") else []\n        recs = []\n        for fc in fcs:\n            pts = []\n            for kp in fc.keyframe_points:\n                pts.append([round(kp.co[0], 5), round(kp.co[1], 6), kp.interpolation,\n                            round(kp.handle_left[0], 5), round(kp.handle_left[1], 6),\n                            round(kp.handle_right[0], 5), round(kp.handle_right[1], 6)])\n            recs.append({"path": fc.data_path, "index": fc.array_index, "points": pts})\n        fp["actions"][act.name] = {"fcurves": len(recs), "sha256": H(json.dumps(recs, sort_keys=True).encode())}\n    # main mesh structure for the scoped diff\n    me = bpy.context.scene.objects[MAIN].data\n    edge_faces = defaultdict(list)\n    for p in me.polygons:\n        vs = list(p.vertices)\n        for i in range(len(vs)):\n            a, b = vs[i], vs[(i + 1) % len(vs)]\n            e = (a, b) if a < b else (b, a)\n            edge_faces[e].append(p.index)\n    parent = list(range(len(me.polygons)))\n    def find(x):\n        while parent[x] != x:\n            parent[x] = parent[parent[x]]; x = parent[x]\n        return x\n    for e, fs in edge_faces.items():\n        if len(fs) == 2:\n            ra, rb = find(fs[0]), find(fs[1])\n            if ra != rb: parent[ra] = rb\n    keys = {}\n    for kb in me.shape_keys.key_blocks:\n        a = np.empty(len(kb.data) * 3, dtype=np.float32)\n        kb.data.foreach_get("co", a)\n        keys[kb.name] = a.reshape(-1, 3)\n    fp["_main"] = {"comp_of": [find(p.index) for p in me.polygons], "keys": keys,\n                   "mats": [p.material_index for p in me.polygons],\n                   "face_verts": [tuple(p.vertices) for p in me.polygons]}\n    return fp\n\nargv = sys.argv[sys.argv.index("--") + 1:]\nbase_path, final_path, out_json = argv\nA = fingerprint(base_path)\nB = fingerprint(final_path)\nout = {}\n\nout["bones_identical"] = A["bones"] == B["bones"]\nout["armature_matrix_world_identical"] = A["armature_matrix_world_sha"] == B["armature_matrix_world_sha"]\nout["pose_identical"] = A["pose"] == B["pose"]\nout["actions_identical"] = A["actions"] == B["actions"]\nimg_base = set(A["images"]); img_fin = set(B["images"])\nout["images_original_all_identical"] = all(A["images"][n] == B["images"][n] for n in img_base)\nout["images_added"] = sorted(img_fin - img_base)\nout["images_removed"] = sorted(img_base - img_fin)\n\nobj_report = {}\nfor name, ia in A["objects"].items():\n    ib = B["objects"].get(name)\n    if ib is None:\n        obj_report[name] = "MISSING"\n        continue\n    if name == MAIN or name in SHELLS or name in BANDS:\n        continue\n    same = ia == ib\n    obj_report[name] = "identical" if same else {k: (ia.get(k), ib.get(k)) for k in set(ia) | set(ib) if ia.get(k) != ib.get(k)}\nout["other_objects"] = obj_report\n\nfor name in SHELLS:\n    ia, ib = A["objects"][name], B["objects"][name]\n    out[f"shell_{name[-1]}"] = {\n        "counts_equal": (ia["verts"], ia["polys"]) == (ib["verts"], ib["polys"]),\n        "materials_equal": ia["materials"] == ib["materials"],\n        "uv_identical": ia.get("uv_sha") == ib.get("uv_sha"),\n        "weights_identical": ia.get("weights_sha") == ib.get("weights_sha"),\n        "key_names_equal": [k["name"] for k in ia["shape_keys"]] == [k["name"] for k in ib["shape_keys"]],\n        "key_values_equal": [k["value"] for k in ia["shape_keys"]] == [k["value"] for k in ib["shape_keys"]],\n        "key_blocks_changed": sum(1 for ka, kb in zip(ia["shape_keys"], ib["shape_keys"]) if ka["sha"] != kb["sha"]),\n    }\n\n# main mesh scoped diff\nmA, mB = A["_main"], B["_main"]\nslot_faces = defaultdict(list)\nfor i, m in enumerate(mA["mats"]):\n    slot_faces[m].append(i)\nallowed_verts = set()\ncomp_sets = {}\nfor slot in (1, 2):\n    by_root = defaultdict(list)\n    for f in slot_faces[slot]:\n        by_root[mA["comp_of"][f]].append(f)\n    for fs in by_root.values():\n        vs = set()\n        for f in fs:\n            vs.update(mA["face_verts"][f])\n        comp_sets.setdefault(len(fs), set()).update(vs)\n        if len(fs) in (2720, 480):\n            allowed_verts.update(vs)\ncomp2_verts = set()\nfor n, vs in comp_sets.items():\n    if n in (350, 352):\n        comp2_verts.update(vs)\nper_key = {}\nfor kname in mA["keys"]:\n    d = np.linalg.norm(mB["keys"][kname].astype(np.float64) - mA["keys"][kname].astype(np.float64), axis=1)\n    changed = set(np.where(d > 1e-6)[0].tolist())\n    per_key[kname] = {"changed_verts": len(changed),\n                      "changed_outside_allowed": len(changed - allowed_verts),\n                      "comp2_changed": len(changed & comp2_verts),\n                      "max_disp_mm": round(float(d.max()) * 1000, 3) if len(d) else 0.0}\nout["main_mesh_per_key"] = per_key\nout["main_key_values_equal"] = [k["value"] for k in A["objects"][MAIN]["shape_keys"]] == [k["value"] for k in B["objects"][MAIN]["shape_keys"]]\ncand_faces, comp1_faces = set(), set()\nfor slot in (1, 2):\n    by_root = defaultdict(list)\n    for f in slot_faces[slot]:\n        by_root[mA["comp_of"][f]].append(f)\n    for fs in by_root.values():\n        if len(fs) == 2720: cand_faces.update(fs)\n        if len(fs) == 480: comp1_faces.update(fs)\nchanged_faces = {i for i, (a, b) in enumerate(zip(mA["mats"], mB["mats"])) if a != b}\ntrans = defaultdict(int)\nfor i in changed_faces:\n    trans[(mA["mats"][i], mB["mats"][i])] += 1\nout["material_transitions"] = {str(k): v for k, v in trans.items()}\nout["material_changed_elsewhere"] = len(changed_faces - cand_faces - comp1_faces)\nout["topology_identical"] = mA["face_verts"] == mB["face_verts"]\nout["band_objects"] = {n: {"verts": B["objects"][n]["verts"], "polys": B["objects"][n]["polys"],\n                           "keys": [k["name"] for k in B["objects"][n]["shape_keys"]],\n                           "key_values": [k["value"] for k in B["objects"][n]["shape_keys"]]} for n in BANDS}\n\n# ---- B) evaluation checks on the saved final file ----\nbpy.ops.wm.open_mainfile(filepath=final_path)\nscene = bpy.context.scene\nfor ob in scene.objects:\n    if ob.type == "MESH" and ob.data.shape_keys:\n        for kb in ob.data.shape_keys.key_blocks:\n            kb.value = 0.0\n\ndef eval_pts(ob, dg):\n    ev = ob.evaluated_get(dg)\n    me = ev.to_mesh()\n    P = np.array([tuple(v.co) for v in me.vertices], dtype=np.float64)\n    ev.to_mesh_clear()\n    MWo = np.array(ev.matrix_world)\n    return (MWo[:3, :3] @ P.T).T + MWo[:3, 3]\n\nkeycheck = {}\nfor nm in BANDS:\n    ob = scene.objects[nm]\n    P0 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n    ob.data.shape_keys.key_blocks["Blink"].value = 1.0\n    P1 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n    keycheck[nm + ".Blink"] = {"centroid_shift_mm": round(float(np.linalg.norm(P1.mean(axis=0) - P0.mean(axis=0))) * 1000, 3),\n                               "max_vert_shift_mm": round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)}\n    ob.data.shape_keys.key_blocks["Blink"].value = 0.0\nfor nm in SHELLS:\n    ob = scene.objects[nm]\n    names = [kb.name for kb in ob.data.shape_keys.key_blocks if kb.name != "Basis"]\n    P0 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n    shifts = {}\n    for kn in names[:4]:\n        ob.data.shape_keys.key_blocks[kn].value = 1.0\n        P1 = eval_pts(ob, bpy.context.evaluated_depsgraph_get())\n        shifts[kn] = round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)\n        ob.data.shape_keys.key_blocks[kn].value = 0.0\n    keycheck[nm + ".gaze_sample"] = {"n_keys": len(names), "max_vert_shift_mm_per_key": shifts}\nmain = scene.objects[MAIN]\nfor kn in ("OpenContour_R", "OpenContour_L"):\n    P0 = eval_pts(main, bpy.context.evaluated_depsgraph_get())\n    main.data.shape_keys.key_blocks[kn].value = 1.0\n    P1 = eval_pts(main, bpy.context.evaluated_depsgraph_get())\n    keycheck["main." + kn] = {"max_vert_shift_mm": round(float(np.linalg.norm(P1 - P0, axis=1).max()) * 1000, 3)}\n    main.data.shape_keys.key_blocks[kn].value = 0.0\nout["key_evaluation"] = keycheck\n\narm = scene.objects["Armature"]\npb = next((b for b in arm.pose.bones if "Head" in b.name), arm.pose.bones[0])\nout["head_bone_used"] = pb.name\npb.rotation_mode = "XYZ"\nnames = list(BANDS) + list(SHELLS) + [MAIN]\nbase_c = {nm: eval_pts(scene.objects[nm], bpy.context.evaluated_depsgraph_get()).mean(axis=0) for nm in names}\npb.rotation_euler = (0.0, 0.0, 0.21)\nmoved = {}\nfor nm, c0 in base_c.items():\n    P = eval_pts(scene.objects[nm], bpy.context.evaluated_depsgraph_get())\n    moved[nm] = round(float(np.linalg.norm(P.mean(axis=0) - c0)) * 1000, 2)\npb.rotation_euler = (0, 0, 0)\nout["head_pose_centroid_motion_mm"] = moved\n\njson.dump(out, open(out_json, "w"), indent=1)\nprint("GATE5 DONE")\nprint(json.dumps({k: v for k, v in out.items() if k != "other_objects"}, indent=1)[:2600])\n',
    'glb_images.py': '#!/usr/bin/env python3\n"""GLB data-level image correspondence (rev3 task section 3): parse the\noriginal GLB and the exported diagnostic GLB, find the images actually used\nby mesh primitives in the original, and compare each used image against the\nexported counterpart (dimensions, decode, per-pixel colour/alpha deltas).\nMatching is by image name, falling back to size + nearest content."""\nimport json, struct, sys\nimport numpy as np\nfrom PIL import Image\nimport io\n\ndef parse_glb(path):\n    d = open(path, "rb").read()\n    assert d[:4] == b"glTF"\n    jlen = struct.unpack("<I", d[12:16])[0]\n    js = json.loads(d[20:20 + jlen])\n    off = 20 + jlen\n    blen = struct.unpack("<I", d[off:off + 4])[0]\n    bin_ = d[off + 8:off + 8 + blen]\n    return js, bin_\n\ndef image_bytes(js, bin_, i):\n    im = js["images"][i]\n    bv = js["bufferViews"][im["bufferView"]]\n    s = bv.get("byteOffset", 0)\n    return bin_[s:s + bv["byteLength"]], im.get("mimeType", ""), im.get("name", "")\n\ndef used_images(js):\n    # only materials actually referenced by a mesh primitive count; the\n    # file also carries orphan materials whose textures must be "unused".\n    used_mats = set()\n    for mesh in js.get("meshes", []):\n        for prim in mesh.get("primitives", []):\n            if "material" in prim:\n                used_mats.add(prim["material"])\n    used = set()\n    for mi in sorted(used_mats):\n        mat = js["materials"][mi]\n        def walk(o):\n            if isinstance(o, dict):\n                for k, v in o.items():\n                    if k == "index" and isinstance(v, int):\n                        pass\n                    walk(v)\n            elif isinstance(o, list):\n                for v in o:\n                    walk(v)\n        # texture indices live under *Texture keys\n        def find_tex(o):\n            if isinstance(o, dict):\n                for k, v in o.items():\n                    if k.endswith("Texture") and isinstance(v, dict) and "index" in v:\n                        used.add(js["textures"][v["index"]]["source"])\n                    else:\n                        find_tex(v)\n            elif isinstance(o, list):\n                for v in o:\n                    find_tex(v)\n        find_tex(mat)\n    return used\n\ndef decode(b):\n    im = Image.open(io.BytesIO(b))\n    im.load()\n    return im\n\ndef main():\n    orig_path, exp_path, out_path = sys.argv[1:4]\n    jo, bo = parse_glb(orig_path)\n    je, be = parse_glb(exp_path)\n    used = used_images(jo)\n    exp_by_name = {}\n    for i in range(len(je["images"])):\n        b, mt, nm = image_bytes(je, be, i)\n        exp_by_name.setdefault(nm, (i, b))\n    res = {"original_images_total": len(jo["images"]), "original_used": len(used),\n           "original_unused": len(jo["images"]) - len(used),\n           "exported_images_total": len(je["images"]), "per_image": []}\n    unused_bytes = 0\n    for i in range(len(jo["images"])):\n        b, mt, nm = image_bytes(jo, bo, i)\n        if i not in used:\n            unused_bytes += len(b)\n    res["original_unused_bytes"] = unused_bytes\n    for i in sorted(used):\n        b, mt, nm = image_bytes(jo, bo, i)\n        im0 = decode(b)\n        entry = {"orig_index": i, "name": nm, "orig_size": list(im0.size), "orig_mode": im0.mode,\n                 "orig_bytes": len(b)}\n        if nm in exp_by_name:\n            j, b2 = exp_by_name[nm]\n            im1 = decode(b2)\n            entry["exported_index"] = j\n            entry["exported_size"] = list(im1.size)\n            entry["exported_bytes"] = len(b2)\n            a0 = np.asarray(im0.convert("RGBA")).astype(int)\n            a1 = np.asarray(im1.convert("RGBA")).astype(int)\n            if a0.shape == a1.shape:\n                d = np.abs(a0 - a1)\n                entry["pixel_max_abs_diff"] = int(d.max())\n                entry["pixel_mean_abs_diff"] = round(float(d.mean()), 4)\n                entry["pixels_differing_frac"] = round(float((d.max(axis=2) > 2).mean()), 5)\n            else:\n                entry["pixel_compare"] = "size differs, not compared"\n        else:\n            entry["exported"] = "NOT FOUND by name"\n        res["per_image"].append(entry)\n    json.dump(res, open(out_path, "w"), indent=1)\n    print(json.dumps({k: v for k, v in res.items() if k != "per_image"}, indent=1))\n    for e in res["per_image"]:\n        print(e.get("name"), e["orig_size"], "->", e.get("exported_size"), "maxdiff", e.get("pixel_max_abs_diff"), "mean", e.get("pixel_mean_abs_diff"))\n\nif __name__ == "__main__":\n    main()\n',
    'render_full.py': '# Render the candidate blend: eye close-ups (authored visibility = all new parts visible),\n# full-face views (front/sides/diagonals), solid + textured, for measurement and the sheet.\nimport bpy, sys, os, math\nfrom mathutils import Vector\nargv = sys.argv[sys.argv.index("--") + 1:]\nblend, outdir = argv\nos.makedirs(outdir, exist_ok=True)\nbpy.ops.wm.open_mainfile(filepath=blend)\nscene = bpy.context.scene\narm = scene.objects.get("Armature")\nif arm:\n    for pb in arm.pose.bones:\n        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)\nfor ob in scene.objects:\n    if ob.type == "MESH" and ob.data.shape_keys:\n        for kb in ob.data.shape_keys.key_blocks: kb.value = 0.0\nfor ob in list(scene.objects):\n    if ob.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(ob, do_unlink=True)\nw = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True\nw.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.92, 0.92, 1)\nsd = bpy.data.lights.new("Sun", "SUN"); sd.energy = 3.0\nso = bpy.data.objects.new("Sun", sd); scene.collection.objects.link(so); so.rotation_euler = (0.9, 0.2, -2.6)\nvs = scene.view_settings; vs.view_transform = "Standard"; vs.look = "None"; vs.exposure = 0.0; vs.gamma = 1.0\nscene.render.engine = "CYCLES"; scene.cycles.samples = 16; scene.cycles.device = "CPU"\nscene.render.resolution_percentage = 100; scene.use_nodes = False\ncd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"\ncam = bpy.data.objects.new("Cam", cd); scene.collection.objects.link(cam); scene.camera = cam\ndef shot(name, az_deg, target, scale, res=512):\n    az = math.radians(az_deg)\n    cd.ortho_scale = scale\n    cam.location = target + Vector((math.sin(az), -math.cos(az), 0.02))\n    cam.rotation_euler = (math.radians(90), 0, az)\n    scene.render.resolution_x = res; scene.render.resolution_y = res\n    scene.render.filepath = os.path.join(outdir, name + ".png")\n    bpy.ops.render.render(write_still=True)\n    print("SHOT", name)\nEYE_C = Vector((0, 0, 0.90734)); HEAD = Vector((0, 0, 0.90))\nshot("eye_front_all", 0, EYE_C, 0.115, res=1024)\nshot("eye_sideP_all", 90, Vector((-0.028, 0, 0.90734)), 0.10, res=1024)\nshot("eye_sideM_all", -90, Vector((0.028, 0, 0.90734)), 0.10, res=1024)\nfor nm, az in (("front", 0), ("sideP", 90), ("sideM", -90), ("back", 180), ("diagP", 45), ("diagM", -45)):\n    shot("face_" + nm, az, HEAD, 0.26)\n# solid versions of face views: override material\nimport copy\nmats = {}\nov = bpy.data.materials.new("SolidOv"); ov.use_nodes = True\nov.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.75, 0.72, 0.70, 1)\nfor ob in scene.objects:\n    if ob.type == "MESH":\n        mats[ob.name] = ob.data.materials[:]\n        ob.data.materials.clear(); ob.data.materials.append(ov)\nfor nm, az in (("front", 0), ("sideP", 90), ("sideM", -90), ("diagP", 45), ("diagM", -45)):\n    shot("solid_" + nm, az, HEAD, 0.26)\nfor ob in scene.objects:\n    if ob.type == "MESH":\n        ob.data.materials.clear()\n        for m in mats[ob.name]: ob.data.materials.append(m)\nprint("RENDERS DONE")\n',
    'health_final.py': '# Definitive self-intersection audit: face sets from BASE topology (indices are\n# stable), BVH built on the FULL evaluated mesh (no deletion, so bmesh indices\n# stay identical to polygon indices), pairs classified by original face index.\nimport bpy, sys, json\nimport numpy as np\nfrom collections import defaultdict\nimport bmesh\nfrom mathutils.bvhtree import BVHTree\n\nMAIN = "b3009adc_9469_426a_a5c4_db407b27e1d3"\nargv = sys.argv[sys.argv.index("--") + 1:]\n\ndef comp_sets(path):\n    bpy.ops.wm.open_mainfile(filepath=path)\n    me = bpy.context.scene.objects[MAIN].data\n    polys = [tuple(p.vertices) for p in me.polygons]\n    mats = [p.material_index for p in me.polygons]\n    edge_faces = defaultdict(list)\n    for fi, vs in enumerate(polys):\n        for i in range(3):\n            a, b = vs[i], vs[(i + 1) % 3]\n            e = (a, b) if a < b else (b, a)\n            edge_faces[e].append(fi)\n    parent = list(range(len(polys)))\n    def find(x):\n        while parent[x] != x:\n            parent[x] = parent[parent[x]]; x = parent[x]\n        return x\n    for fs in edge_faces.values():\n        if len(fs) == 2:\n            ra, rb = find(fs[0]), find(fs[1])\n            if ra != rb: parent[ra] = rb\n    slot_faces = defaultdict(list)\n    for fi, m in enumerate(mats):\n        slot_faces[m].append(fi)\n    comp0, comp1 = set(), set()\n    for slot in (1, 2):\n        by_root = defaultdict(list)\n        for f in slot_faces[slot]:\n            by_root[find(f)].append(f)\n        for fs in by_root.values():\n            if len(fs) == 2720: comp0.update(fs)\n            if len(fs) == 480: comp1.update(fs)\n    return comp0, comp1\n\ndef count(path, comp0, comp1):\n    bpy.ops.wm.open_mainfile(filepath=path)\n    ob = bpy.context.scene.objects[MAIN]\n    dg = bpy.context.evaluated_depsgraph_get()\n    ev = ob.evaluated_get(dg)\n    eme = ev.to_mesh()\n    bm = bmesh.new(); bm.from_mesh(eme)\n    bm.faces.ensure_lookup_table()\n    assert all(f.index == i for i, f in enumerate(bm.faces))\n    bvh = BVHTree.FromBMesh(bm)\n    pairs = bvh.overlap(bvh)\n    layer = {}\n    for f in comp0: layer[f] = 0\n    for f in comp1: layer[f] = 1\n    counts = {"within_comp0": 0, "within_comp1": 0, "cross_layer": 0}\n    seen = set()\n    for i, j in pairs:\n        if i == j: continue\n        fi, fj = bm.faces[i].index, bm.faces[j].index\n        if fi not in layer or fj not in layer: continue\n        key = (min(fi, fj), max(fi, fj))\n        if key in seen: continue\n        if {v.index for v in bm.faces[i].verts} & {v.index for v in bm.faces[j].verts}: continue\n        seen.add(key)\n        la, lb = layer[fi], layer[fj]\n        if la == 0 and lb == 0: counts["within_comp0"] += 1\n        elif la == 1 and lb == 1: counts["within_comp1"] += 1\n        else: counts["cross_layer"] += 1\n    ev.to_mesh_clear()\n    return counts\n\ncomp0, comp1 = comp_sets(argv[0])\nout = {argv[0]: count(argv[0], comp0, comp1), argv[1]: count(argv[1], comp0, comp1)}\nprint("HF", json.dumps(out))\n',
}


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    work = os.path.abspath(sys.argv[1])
    repo = os.path.abspath(sys.argv[2])
    blender = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser(
        "~/workspace/tools/blender-5.1.2/blender")
    os.makedirs(work, exist_ok=True)
    for link, target in (("s04", work), ("repo", repo)):
        p = os.path.join(work, link)
        if not os.path.lexists(p):
            os.symlink(target, p)
    inp = os.path.join(work, "inputs")
    os.makedirs(inp, exist_ok=True)
    mp = os.path.join(inp, "model.glb")
    if not os.path.lexists(mp):
        os.symlink(os.path.join(repo, "original", "model.glb"), mp)
    ph = os.path.join(work, "rev5_phases")
    os.makedirs(ph, exist_ok=True)
    for name, src in PHASES.items():
        with open(os.path.join(ph, name), "w") as f:
            f.write(src.replace("{W}", work).replace("{R}", repo))
    env = dict(os.environ)

    def run(cmd):
        print("+", " ".join(cmd), flush=True)
        r = subprocess.run(cmd, cwd=work, env=env)
        if r.returncode != 0:
            print("FAILED:", cmd)
            sys.exit(1)

    def B(script, *args, expect=None):
        run([blender] + BLENDER_FLAGS + ["--python", os.path.join(ph, script), "--"] + list(args))
        if expect and not os.path.exists(expect):
            print("MISSING EXPECTED OUTPUT:", expect)
            sys.exit(1)

    def P(script, *args, expect=None):
        run([sys.executable, os.path.join(ph, script)] + list(args))
        if expect and not os.path.exists(expect):
            print("MISSING EXPECTED OUTPUT:", expect)
            sys.exit(1)

    W = work
    B("import_base.py", expect=f"{W}/base.blend")
    B("analyze_rim.py", expect=f"{W}/rim_structure.json")
    P("design4.py", expect=f"{W}/ref_traces4.json")
    P("targets4.py", expect=f"{W}/design_targets.json")
    B("build_rim5b.py", f"{W}/base.blend", f"{W}/design_targets.json",
      f"{W}/rim.blend", f"{W}/rim_report.json", expect=f"{W}/rim.blend")
    B("export_shells.py")
    P("fit_disc_joint.py", expect=f"{W}/disc_fit.json")
    P("fit_sclera_depth.py", expect=f"{W}/sclera_depth.json")
    B("build_shells.py", f"{W}/rim.blend", f"{W}/shells.blend", expect=f"{W}/shells.blend")
    B("raise_shells.py", f"{W}/shells.blend", f"{W}/shells_r.blend", expect=f"{W}/shells_r.blend")
    B("mask4.py", f"{W}/shells_r.blend", f"{W}/masked.blend", expect=f"{W}/masked.blend")
    B("build_lash4.py", f"{W}/masked.blend", f"{W}/lashed.blend",
      f"{W}/design_targets.json", expect=f"{W}/lashed.blend")
    B("pushback_lower.py", f"{W}/lashed.blend", f"{W}/design_targets.json",
      f"{W}/pushed.blend", f"{W}/pushback_report.json", expect=f"{W}/pushed.blend")
    B("finalize5.py", f"{W}/base.blend", f"{W}/pushed.blend",
      f"{W}/character_rebase.blend", expect=f"{W}/character_rebase.blend")
    B("finalize.py", f"{W}/character_rebase.blend", f"{W}/diagnostic_rebase.glb",
      f"{W}/finalize.json", expect=f"{W}/diagnostic_rebase.glb")
    B("gate5.py", f"{W}/base.blend", f"{W}/character_rebase.blend", f"{W}/gate5.json")
    P("glb_images.py", f"{repo}/original/model.glb", f"{W}/diagnostic_rebase.glb",
      f"{W}/glb_images.json")
    B("health_final.py", f"{W}/base.blend", f"{W}/character_rebase.blend")
    os.makedirs(os.path.join(work, "finalvis"), exist_ok=True)
    B("render_full.py", f"{W}/character_rebase.blend", f"{W}/finalvis")
    print("STAGE01 REV5 DRIVER DONE")
    return 0

if __name__ == "__main__":
    sys.exit(main())


# =====================================================================
# STAGE01-EYES-001 revision 9 (R-UPPER-RIM-001 correction)
# Local measurement / verification code added in rev9.
# READ-ONLY with respect to the model: reference-image trace extraction,
# target sampling, depth sampling on the unmodified original surface,
# verification and overlay drawing. No shaping code.
# All verification code from earlier revisions above is preserved as history.
# =====================================================================

# ----- begin trace9_scan2.py -----
import json
from PIL import Image, ImageDraw
import numpy as np
from collections import deque

# ---------- FRONT v2: walk down from the band top; band = brown-black (B-R < 45) ----------
img = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00078_.png').convert('RGB')
A = np.asarray(img).astype(int)
def band_dark(x, y):
    r, g, b = A[y, x]
    return r < 130 and g < 112 and b < 132 and (b - r) < 45 and (max(r, g, b) - min(r, g, b)) < 78
top_pts, bot_pts = [], []
for x in range(1090, 1226):
    # find band top: first dark pixel scanning down from 400
    y = 400
    while y < 470 and not band_dark(x, y): y += 1
    if y >= 470: continue
    top = y
    while y < 480 and band_dark(x, y): y += 1
    bot = y - 1
    if bot - top < 2: continue
    top_pts.append((x, top - 0.5)); bot_pts.append((x, bot + 0.5))
def med3(pts):
    return [(x, sorted(pts[j][1] for j in (i - 1, i, i + 1) if 0 <= j < len(pts))[min(1, len([j for j in (i-1,i,i+1) if 0 <= j < len(pts)]) - 1)]) if False else (x, sorted([pts[j][1] for j in (i - 1, i, i + 1) if 0 <= j < len(pts)])[len([pts[j][1] for j in (i - 1, i, i + 1) if 0 <= j < len(pts)]) // 2]) for i, (x, y) in enumerate(pts)]
top_s, bot_s = med3(top_pts), med3(bot_pts)
def f2uz(x, y): return ((x - 1252.7096) / 3120.0, (3285.2456 - y) / 3120.0)
front = {'lash_outer_top_px': top_s, 'opening_upper_px': bot_s,
         'lash_outer_top_uz': [f2uz(x, y) for x, y in top_s],
         'opening_upper_uz': [f2uz(x, y) for x, y in bot_s]}
json.dump(front, open('/home/hatch/workspace/3dmodel_setup/s07/trace9/front_trace.json', 'w'), indent=1)
print('front v2: cols %d, u %.5f..%.5f' % (len(bot_s), front['opening_upper_uz'][0][0], front['opening_upper_uz'][-1][0]))
for i in range(0, len(bot_s), 12):
    u_, z_ = front['opening_upper_uz'][i]
    print(f"  x {bot_s[i][0]} bot_y {bot_s[i][1]:.1f} -> (u {u_:.5f}, z {z_:.5f})")
crop = (1040, 340, 1300, 540); S = 4
sub = img.crop(crop).resize((1040, 800), Image.LANCZOS)
d = ImageDraw.Draw(sub)
d.line([((x - crop[0]) * S, (y - crop[1]) * S) for x, y in top_s], fill=(255, 200, 0), width=2)
d.line([((x - crop[0]) * S, (y - crop[1]) * S) for x, y in bot_s], fill=(255, 0, 255), width=3)
sub.save('/home/hatch/workspace/3dmodel_setup/s07/trace9/front_trace_check.png')

# ---------- SIDE v2: top boundary of the visible opening region (white + blue), flood-connected ----------
img2 = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00084_1.png').convert('RGB')
B = np.asarray(img2).astype(int)
R, G, Bl = B[:, :, 0], B[:, :, 1], B[:, :, 2]
white = (R > 205) & (G > 195) & (Bl > 185) & ((np.maximum(np.maximum(R, G), Bl) - np.minimum(np.minimum(R, G), Bl)) < 45)
blue = (Bl > 100) & (Bl > R + 25)
region = white | blue
seen = np.zeros(region.shape, bool)
dq = deque([(439, 1393)]); seen[439, 1393] = True
while dq:
    y, x = dq.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < region.shape[0] and 0 <= nx < region.shape[1] and region[ny, nx] and not seen[ny, nx]:
            seen[ny, nx] = True; dq.append((ny, nx))
top_by_col = {}
ys, xs = np.nonzero(seen)
for x, y in zip(xs, ys):
    if 1340 <= x <= 1430 and 395 <= y <= 480:
        if x not in top_by_col or y < top_by_col[x]: top_by_col[x] = y
cols = sorted(top_by_col)
side_open = [(x, top_by_col[x] - 0.5) for x in cols]
def s2yz(x, y): return ((x - 1308.5188) / 3120.0, (3260.7904 - y) / 3120.0)
side = {'opening_upper_visible_px': side_open,
        'opening_upper_visible_yz': [s2yz(x, y) for x, y in side_open]}
json.dump(side, open('/home/hatch/workspace/3dmodel_setup/s07/trace9/side_trace.json', 'w'), indent=1)
print('side v2: visible cols %d, px x %d..%d' % (len(cols), cols[0], cols[-1]))
for i in range(0, len(side_open), 6):
    dep, z_ = side['opening_upper_visible_yz'][i]
    print(f"  x {side_open[i][0]} top_y {side_open[i][1]:.1f} -> (depth {dep:.5f}, z {z_:.5f})")
crop2 = (1280, 300, 1520, 560)
sub2 = img2.crop(crop2).resize((960, 1040), Image.LANCZOS)
d2 = ImageDraw.Draw(sub2)
if len(side_open) > 1:
    d2.line([((x - crop2[0]) * 4, (y - crop2[1]) * 4) for x, y in side_open], fill=(255, 0, 255), width=3)
sub2.save('/home/hatch/workspace/3dmodel_setup/s07/trace9/side_trace_check.png')
print('checks saved')

# ----- end trace9_scan2.py -----

# ----- begin trace9_side4.py -----
import json
from PIL import Image, ImageDraw
import numpy as np
img2 = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00084_1.png').convert('RGB')
B = np.asarray(img2).astype(int)
def is_dark(x, y):
    r, g, b = B[y, x]
    return r < 125 and g < 108 and b < 128 and (max(r, g, b) - min(r, g, b)) < 75
rows = []
for x in range(1340, 1425):
    runs = []
    y = 390
    while y < 480:
        if is_dark(x, y):
            y0 = y
            while y < 480 and is_dark(x, y): y += 1
            runs.append((y0, y - 1))
        else:
            y += 1
    if not runs: continue
    band = max(runs, key=lambda r: r[1] - r[0])
    if band[1] - band[0] < 3: continue
    rows.append((x, band[1] + 0.5))
def med3(pts):
    out = []
    for i, (x, y) in enumerate(pts):
        ys = sorted(pts[j][1] for j in (i - 1, i, i + 1) if 0 <= j < len(pts))
        out.append((x, ys[len(ys) // 2]))
    return out
rows_s = med3(rows)
vis = [(x, y) for x, y in rows_s if 1363 <= x <= 1399]
def s2yz(x, y): return ((x - 1308.5188) / 3120.0, (3260.7904 - y) / 3120.0)
side = {'band_bottom_all_px': rows_s,
        'opening_upper_visible_px': vis,
        'opening_upper_visible_yz': [s2yz(x, y) for x, y in vis],
        'visible_interval_note': 'px x 1363..1399: columns where the visible eye opening (pale wedge or blue iris) lies directly below the dark mass lower edge. Outside: temporal spike zone (x<1363) and nasal fringe/skin zone (x>1399), where the mass lower edge is not the opening upper boundary.'}
json.dump(side, open('/home/hatch/workspace/3dmodel_setup/s07/trace9/side_trace.json', 'w'), indent=1)
print('side v4: visible cols %d' % len(vis))
for i in range(0, len(vis), 4):
    dep, z_ = side['opening_upper_visible_yz'][i]
    print(f"  x {vis[i][0]} bot_y {vis[i][1]:.1f} -> (depth {dep:.5f}, z {z_:.5f})")
crop2 = (1280, 300, 1520, 560)
sub2 = img2.crop(crop2).resize((960, 1040), Image.LANCZOS)
d2 = ImageDraw.Draw(sub2)
d2.line([((x - crop2[0]) * 4, (y - crop2[1]) * 4) for x, y in rows_s], fill=(255, 200, 0), width=2)
d2.line([((x - crop2[0]) * 4, (y - crop2[1]) * 4) for x, y in vis], fill=(255, 0, 255), width=3)
sub2.save('/home/hatch/workspace/3dmodel_setup/s07/trace9/side_trace_check.png')
print('check saved')

# ----- end trace9_side4.py -----

# ----- begin rim9_targets2.py -----
import json, math
front = json.load(open('trace9/front_trace.json'))
uz = [tuple(p) for p in front['opening_upper_uz']]
cornerT = (-0.047343, 0.917226)
cornerN = (-0.014009, 0.911617)
pts = [p for p in uz if p[0] >= cornerT[0] + 0.0005]
def med(pts, w):
    h = w // 2
    return [(u, sorted(pts[j][1] for j in range(max(0, i - h), min(len(pts), i + h + 1)))[(min(len(pts), i + h + 1) - max(0, i - h)) // 2]) for i, (u, z) in enumerate(pts)]
sm = med(pts, 9)
sm = med(sm, 5)
# 3-tap average
sm2 = []
for i, (u, z) in enumerate(sm):
    zs = [sm[j][1] for j in (i - 1, i, i + 1) if 0 <= j < len(sm)]
    sm2.append((u, sum(zs) / len(zs)))
poly = [cornerT] + sm2 + [cornerN]
seg = [math.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1)]
tot = sum(seg)
targets = []
acc = 0.0; j = 0
for k in range(11):
    s = tot * k / 10
    while j < len(seg) - 1 and acc + seg[j] < s:
        acc += seg[j]; j += 1
    f = 0.0 if seg[j] == 0 else (s - acc) / seg[j]
    targets.append({'u': poly[j][0] + (poly[j + 1][0] - poly[j][0]) * f,
                    'z': poly[j][1] + (poly[j + 1][1] - poly[j][1]) * f})
json.dump({'polyline_raw': [cornerT] + pts + [cornerN], 'polyline_smoothed': poly, 'targets_uz': targets},
          open('trace9/rim9_targets_uz.json', 'w'), indent=1)
print('arc %.2f mm' % (tot * 1000))
prev = None
for i, t in enumerate(targets):
    dz = '' if prev is None else ' dz %+0.2f mm' % ((t['z'] - prev) * 1000)
    print(i, 'u %.5f z %.5f%s' % (t['u'], t['z'], dz)); prev = t['z']

# ----- end rim9_targets2.py -----

# ----- begin rim9_depth2.py -----
import bpy, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/ckpt_rev9_restart.blend')
main = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
me = main.data
kb = me.shape_keys.key_blocks['Basis']
n = len(me.vertices)
co = np.empty(n * 3, dtype=np.float64)
kb.data.foreach_get('co', co)
verts = [Vector(co[i * 3:(i + 1) * 3]) for i in range(n)]
polys = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
Minv = main.matrix_world.inverted(); M = main.matrix_world
dir_local = (Minv.to_3x3() @ Vector((0, 1, 0))).normalized()
tg = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_targets_uz.json'))['targets_uz']
near = {t['u']: t for t in json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_targets.json'))}
out = []
for t in tg:
    u, z = t['u'], t['z']
    origin = Minv @ Vector((u, -0.08, z))
    loc, nrm, idx, dist = bvh.ray_cast(origin, dir_local, 0.2)
    if loc is None:
        print('target (u %.5f, z %.5f): NO HIT' % (u, z)); continue
    w = M @ loc
    fn = near[round(u, 5)] if round(u, 5) in near else None
    print('target (u %.5f, z %.5f): ray first hit (%.5f, %.5f, %.5f)' % (u, z, w.x, w.y, w.z))
    out.append({'u': u, 'z': z, 'y_ray': w.y})
json.dump(out, open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_ray.json', 'w'), indent=1)
print('saved')

# ----- end rim9_depth2.py -----

# ----- begin rim9_verify.py -----
import bpy, json, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')
ob = bpy.data.objects['Rim_R_upper']
me = ob.data
V = [tuple(v.co) for v in me.vertices]
E = [tuple(e.vertices) for e in me.edges]
print('verts', len(V), 'edges', len(E), 'polys', len(me.polygons))
adj = {}
for a, b in E:
    adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
print('degrees ok:', sorted(len(v) for v in adj.values()) == [1, 1] + [2] * 9)
order = [0]; prev, cur = -1, 0
while len(order) < len(V):
    nxt = [n for n in adj[cur] if n != prev][0]
    order.append(nxt); prev, cur = cur, nxt
P = [V[i] for i in order]
print('chain order:', order)
mind = min(math.dist(P[i], P[j]) for i in range(len(P)) for j in range(i + 1, len(P)))
print('min pairwise vert distance: %.3f mm' % (mind * 1000))
def seg_seg(p1, p2, p3, p4):
    d1 = Vector(p2) - Vector(p1); d2 = Vector(p4) - Vector(p3); r = Vector(p1) - Vector(p3)
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    c, b = d1.dot(r), d1.dot(d2)
    den = a * e - b * b
    s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    t = max(0.0, min(1.0, t)); s = max(0.0, min(1.0, (b * t - c) / a)) if a > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    return ((Vector(p1) + d1 * s) - (Vector(p3) + d2 * t)).length
worst = min(seg_seg(P[i], P[i + 1], P[j], P[j + 1]) for i in range(len(P) - 1) for j in range(i + 2, len(P) - 1))
print('min non-adjacent segment distance: %.3f mm' % (worst * 1000))
angs = []
for i in range(1, len(P) - 1):
    a = Vector(P[i]) - Vector(P[i - 1]); b = Vector(P[i + 1]) - Vector(P[i])
    angs.append(math.degrees(a.angle(b)))
print('direction changes (deg):', [round(a, 1) for a in angs])
# ---- bidirectional helpers (2D) ----
def sample(poly, step=0.0002):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]; L = math.dist(a, b); n = max(1, int(L / step))
        for k in range(n): out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    out.append(poly[-1]); return out
def d2seg(pt, a, b):
    ax, ay = a; bx, by = b; px, py = pt
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def bidir(polyA, polyB):
    return [min(d2seg(pt, polyB[i], polyB[i + 1]) for i in range(len(polyB) - 1)) for pt in sample(polyA)]
W = 0.033334
# FRONT vs new manual trace (raw polyline, corner to corner)
tj = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_targets_uz.json'))
trace = [tuple(p) for p in tj['polyline_raw']]
chain2 = [(p[0], p[2]) for p in P]
for name, ds in (('chain->frontrrace', bidir(chain2, trace)), ('frontrrace->chain', bidir(trace, chain2))):
    m = sum(ds) / len(ds) * 1000; mx = max(ds) * 1000
    print('FRONT %s: mean %.3f mm (%.2f%%), max %.3f mm (%.2f%%)' % (name, m, m / (W * 1000) * 100, mx, mx / (W * 1000) * 100))
# SIDE vs side trace over its visible interval; chain clipped to the trace depth range
sj = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/side_trace.json'))
strace = [tuple(p) for p in sj['opening_upper_visible_yz']]  # (depth, z)
chainS = [(-p[1], p[2]) for p in P]
dmin, dmax = strace[0][0], strace[-1][0]
def clip(poly):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if dmin - 1e-9 <= q[0] <= dmax + 1e-9: out.append(q)
    return out
cvis = clip(chainS)
print('side: chain points inside visible depth interval: %d samples, depth %.5f..%.5f' % (len(cvis), dmin, dmax))
for name, ds in (('chain->sidetrace', bidir(cvis, strace)), ('sidetrace->chain(all)', bidir(strace, chainS))):
    m = sum(ds) / len(ds) * 1000; mx = max(ds) * 1000
    print('SIDE %s: mean %.3f mm (%.2f%%), max %.3f mm (%.2f%%)' % (name, m, m / (W * 1000) * 100, mx, mx / (W * 1000) * 100))
# systematic z offset at matched depths
offs = []
for dep, z in strace[::6]:
    # chain z at this depth (interpolate chainS by depth; depth not monotonic -> use nearest sample)
    cs = min(chainS, key=lambda q: abs(q[0] - dep))
    offs.append((cs[1] - z) * 1000)
print('side z offset (chain minus trace, at trace depths): mean %+.2f mm, min %+.2f, max %+.2f' % (
    sum(offs) / len(offs), min(offs), max(offs)))

# ----- end rim9_verify.py -----

# ----- begin rim9_overlay.py -----
import json
from PIL import Image, ImageDraw
T = '/home/hatch/workspace/3dmodel_setup/s07/trace9/'
# ---------- FRONT ----------
img = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00078_.png').convert('RGB')
crop = (1020, 340, 1300, 540); S = 4
sub = img.crop(crop).resize(((crop[2] - crop[0]) * S, (crop[3] - crop[1]) * S), Image.LANCZOS)
d = ImageDraw.Draw(sub)
def fp(u, z): return ((3120 * u + 1252.7096 - crop[0]) * S, (-3120 * z + 3285.2456 - crop[1]) * S)
fr = json.load(open(T + 'front_trace.json'))
top = [tuple(p) for p in fr['lash_outer_top_uz']]
tj = json.load(open(T + 'rim9_targets_uz.json'))
raw = [tuple(p) for p in tj['polyline_raw']]
new = [(t['u'], t['z']) for t in json.load(open(T + 'rim9_targets.json'))]
old = [(t['old'][0], t['old'][2]) for t in json.load(open(T + 'rim9_targets.json'))]
d.line([fp(u, z) for u, z in top], fill=(255, 190, 0), width=2)
d.line([fp(u, z) for u, z in raw], fill=(255, 0, 255), width=2)
d.line([fp(o[0], o[1]) for o in old], fill=(150, 150, 150), width=2)
for o in old:
    x, y = fp(o[0], o[1]); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(150, 150, 150))
d.line([fp(u, z) for u, z in new], fill=(255, 30, 30), width=3)
for u, z in new:
    x, y = fp(u, z); d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 30, 30))
sub.save(T + 'rim9_overlay_front.png')
# ---------- SIDE ----------
img2 = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00084_1.png').convert('RGB')
crop2 = (1300, 320, 1500, 500)
sub2 = img2.crop(crop2).resize(((crop2[2] - crop2[0]) * S, (crop2[3] - crop2[1]) * S), Image.LANCZOS)
d2 = ImageDraw.Draw(sub2)
def sp(depth, z): return ((3120 * depth + 1308.5188 - crop2[0]) * S, (-3120 * z + 3260.7904 - crop2[1]) * S)
sj = json.load(open(T + 'side_trace.json'))
strace = [tuple(p) for p in sj['opening_upper_visible_yz']]
full = json.load(open(T + 'rim9_targets.json'))
newS = [(-t['y'], t['z']) for t in full]
oldS = [(-t['old'][1], t['old'][2]) for t in full]
d2.line([sp(dep, z) for dep, z in strace], fill=(255, 0, 255), width=3)
d2.line([sp(dep, z) for dep, z in oldS], fill=(150, 150, 150), width=2)
d2.line([sp(dep, z) for dep, z in newS], fill=(255, 30, 30), width=3)
for dep, z in newS:
    x, y = sp(dep, z); d2.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 30, 30))
cx, cy = sp((1393.07 - 1308.5188) / 3120, (3260.7904 - 439.15) / 3120)
d2.line([cx - 12, cy, cx + 12, cy], fill=(0, 200, 0), width=3); d2.line([cx, cy - 12, cx, cy + 12], fill=(0, 200, 0), width=3)
sub2.save(T + 'rim9_overlay_side.png')
print('overlays saved')

# ----- end rim9_overlay.py -----


# =====================================================================
# STAGE01-EYES-001 revision 10 (R-UPPER-RIM-001 projection diagnostic)
# Diagnostic code added in rev10. READ-ONLY with respect to the model:
# landmark measurement (artwork + model), side-boundary classification,
# height/shape decomposition, raycast support audit, diagnostic renders.
# No shaping code. All earlier code above is preserved as history.
# =====================================================================

# ----- begin diag10/lm_scan.py -----
import numpy as np
from PIL import Image, ImageDraw
R = '/home/hatch/workspace/3dmodel_setup/repo/reference/'
def nw(a): return a.sum(axis=2) < 715
out = {}
# ---------- FRONT ----------
a = np.asarray(Image.open(R + 'ph3_00078_.png').convert('RGB')).astype(int)
m = nw(a)
# head_top: topmost nw pixel in centre columns 1150..1350
sub = m[:, 1150:1350]
ys, xs = np.where(sub)
out['front_head_top'] = [int(xs[ys.argmin()] + 1150), int(ys.min())]
# chin: dark line near centreline x 1235..1260, y 580..640 -> lowest dark cluster row band
dark = (a.sum(axis=2) < 420)
band = dark[580:640, 1235:1260]
ys2, xs2 = np.where(band)
out['front_chin_rows'] = [int(ys2.min() + 580), int(ys2.max() + 580)]
out['front_chin'] = [1247, int(round((ys2.min() + ys2.max()) / 2 + 580))]
# ears at row 470
xsr = np.where(m[470])[0]
out['front_ear_row470'] = [int(xsr.min()), int(xsr.max()), 470]
# nose shadow centroid (stage00 eval ref was [1244,490]): dark-ish small feature around (1244,490)
reg = a[470:515, 1225:1265]
sh = (reg.sum(axis=2) < 640)
ys3, xs3 = np.where(sh)
out['front_nose_shadow'] = [float(xs3.mean() + 1225), float(ys3.mean() + 470), int(sh.sum())]
# ---------- SIDE R ----------
b = np.asarray(Image.open(R + 'ph3_00084_1.png').convert('RGB')).astype(int)
mb = nw(b)
sub = mb[:, 1150:1350]
ys, xs = np.where(sub)
out['sideR_head_top'] = [int(xs[ys.argmin()] + 1150), int(ys.min())]
# nose tip: front-most (max x) silhouette pixel in face band y 440..560, x>1300
band = mb[440:560, 1300:1500]
ys4, xs4 = np.where(band)
i = xs4.argmax()
out['sideR_nose_tip'] = [int(xs4[i] + 1300), int(ys4[i] + 440)]
# chin: jaw outline point - stage00 used [1400,595]; verify: nw pixels near x 1380..1430, y 570..620, take the outline point closest to (1400,595) region: lowest-front jaw point
band = mb[560:630, 1360:1460]
ys5, xs5 = np.where(band)
pts = np.column_stack([xs5 + 1360, ys5 + 560])
# chin tip = point maximising (x - 0.6*y)?? use stage00-style: report the nw pixel set extent
out['sideR_chin_candidates'] = {'x_range': [int(pts[:, 0].min()), int(pts[:, 0].max())], 'y_range': [int(pts[:, 1].min()), int(pts[:, 1].max())]}
# occiput: back-most (min x) silhouette pixel in band y 280..380
band = mb[280:380, 950:1250]
ys6, xs6 = np.where(band)
i = xs6.argmin()
out['sideR_occiput'] = [int(xs6[i] + 950), int(ys6[i] + 280)]
import json
print(json.dumps(out, indent=1))
# ---------- check images ----------
for name, pts in (('front', [('head_top', out['front_head_top']), ('chin', out['front_chin']),
                             ('earL', [out['front_ear_row470'][0], 470]), ('earR', [out['front_ear_row470'][1], 470]),
                             ('nose_shadow', [int(out['front_nose_shadow'][0]), int(out['front_nose_shadow'][1])])]),
                  ):
    im = Image.open(R + 'ph3_00078_.png').convert('RGB').crop((950, 100, 1550, 700)).resize((1200, 1200), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for lab, (x, y) in pts:
        X, Y = (x - 950) * 2, (y - 100) * 2
        d.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(255, 0, 0), width=3)
        d.text((X + 12, Y - 6), lab, fill=(255, 0, 0))
    im.save('/home/hatch/workspace/3dmodel_setup/s07/diag10/lm_front_check.png')
im = Image.open(R + 'ph3_00084_1.png').convert('RGB').crop((950, 100, 1550, 700)).resize((1200, 1200), Image.LANCZOS)
d = ImageDraw.Draw(im)
for lab, (x, y) in [('head_top', out['sideR_head_top']), ('nose_tip', out['sideR_nose_tip']), ('occiput', out['sideR_occiput'])]:
    X, Y = (x - 950) * 2, (y - 100) * 2
    d.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(255, 0, 0), width=3)
    d.text((X + 12, Y - 6), lab, fill=(255, 0, 0))
im.save('/home/hatch/workspace/3dmodel_setup/s07/diag10/lm_side_check.png')
print('check images saved')

# ----- end diag10/lm_scan.py -----

# ----- begin diag10/lm_model.py -----
import bpy, json
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
main = None
for ob in bpy.data.objects:
    if ob.type == 'MESH' and len(ob.data.vertices) > 40000: main = ob
M = np.array(main.matrix_world)
V = np.empty(len(main.data.vertices) * 3)
main.data.vertices.foreach_get('co', V)
V = V.reshape(-1, 3)
W = (M[:3, :3] @ V.T).T + M[:3, 3]
out = {}
top = W[W[:, 2].argmax()]; out['head_top'] = [round(float(v), 5) for v in top]
# chin candidates: centreline |x|<0.004, front lower face
c = W[(abs(W[:, 0]) < 0.004) & (W[:, 1] < -0.04) & (W[:, 2] < 0.87)]
a1 = c[c[:, 2].argmin()]
fwd = c[c[:, 2] > a1[2] - 0.003]
a2 = fwd[fwd[:, 1].argmin()]
a3 = c[(c[:, 2] + 0.5 * c[:, 1]).argmin()]
out['chin_candidates'] = {'min_z': [round(float(v), 5) for v in a1], 'fwd_near_min_z': [round(float(v), 5) for v in a2],
                          'min_z+0.5y': [round(float(v), 5) for v in a3]}
# nose tip: most forward in nose region
n = W[(abs(W[:, 0]) < 0.02) & (W[:, 2] > 0.82) & (W[:, 2] < 0.92)]
out['nose_tip'] = [round(float(v), 5) for v in n[n[:, 1].argmin()]]
# occiput: most +y in head region
o = W[(abs(W[:, 0]) < 0.04) & (W[:, 2] > 0.88)]
out['occiput'] = [round(float(v), 5) for v in o[o[:, 1].argmax()]]
# ear tips: extreme |x| in ear band
e = W[(W[:, 2] > 0.86) & (W[:, 2] < 0.96) & (W[:, 1] > -0.02) & (W[:, 1] < 0.04)]
out['ear_tip_R'] = [round(float(v), 5) for v in e[e[:, 0].argmin()]]
out['ear_tip_L'] = [round(float(v), 5) for v in e[e[:, 0].argmax()]]
# iris disc centres (true 3D): components of the two V52 shells
import bmesh
for name in ('V52_fixed_curve_and_iris_1', 'V52_fixed_curve_and_iris_2'):
    ob = bpy.data.objects[name]
    me = ob.data
    vv = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', vv); vv = vv.reshape(-1, 3)
    MW = np.array(ob.matrix_world)
    wv = (MW[:3, :3] @ vv.T).T + MW[:3, 3]
    # disc component = verts whose material faces slot1; approximate via polys
    disc_idx = set()
    for p in me.polygons:
        if p.material_index == 1: disc_idx.update(p.vertices)
    dc = wv[sorted(disc_idx)]
    out[name + '_disc_centre'] = [round(float(v), 5) for v in dc.mean(axis=0)]
    out[name + '_disc_count'] = len(dc)
print(json.dumps(out, indent=1))
json.dump(out, open('/home/hatch/workspace/3dmodel_setup/s07/diag10/model_landmarks.json', 'w'), indent=1)

# ----- end diag10/lm_model.py -----

# ----- begin diag10/side_reeval2.py -----
import numpy as np, json
from PIL import Image, ImageDraw
b = np.asarray(Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00084_1.png').convert('RGB')).astype(int)
def is_dark(px): return px.sum() < 380 and (int(px[2]) - int(px[0])) < 45
def classify(px):
    r, g, bl = int(px[0]), int(px[1]), int(px[2])
    if bl - r > 40 and bl > 90: return 'iris'
    if px.min() > 168 and (px.max() - px.min()) < 42: return 'wedge'
    if px.sum() < 380: return 'dark'
    if r > 150 and r - bl > 18: return 'skin'
    return 'other'
rows = []
for x in range(1320, 1450):
    col = b[:, x]
    runs = []; run = 0
    for y in range(300, 560):
        if is_dark(col[y]): run += 1
        elif run: runs.append((y - run, y - 1, run)); run = 0
    if run: runs.append((559 - run, 559, run))
    runs = [r for r in runs if r[2] >= 5]
    if not runs: continue
    top, bot, thick = max(runs, key=lambda r: r[2])
    rows.append({'x': x, 'bot': int(bot), 'below': classify(col[min(bot + 4, 559)]),
                 'depth': round((x - 1308.5188) / 3120, 5), 'z': round((3260.7904 - bot) / 3120, 5)})
for r in rows:
    if 1348 <= r['x'] <= 1412:
        print('x=%d bot=%d z=%.5f depth=%.5f below=%s' % (r['x'], r['bot'], r['z'], r['depth'], r['below']))
json.dump(rows, open('side_class.json', 'w'), indent=0)
crop = (1300, 320, 1500, 500); S = 4
im = Image.open('/home/hatch/workspace/3dmodel_setup/repo/reference/ph3_00084_1.png').convert('RGB').crop(crop).resize((800, 720), Image.LANCZOS)
d = ImageDraw.Draw(im)
COL = {'iris': (0, 120, 255), 'wedge': (0, 200, 0), 'skin': (255, 170, 0), 'dark': (255, 0, 0), 'other': (160, 160, 160)}
for r in rows:
    X = (r['x'] - crop[0]) * S
    Y = (r['bot'] - crop[1]) * S
    d.line([X, Y + 6, X, Y + 20], fill=COL[r['below']], width=3)
    d.ellipse([X - 2, Y - 2, X + 2, Y + 2], fill=(255, 0, 255))
im.save('side_class_strip.png')
print('strip saved, rows:', len(rows))

# ----- end diag10/side_reeval2.py -----

# ----- begin diag10/decomp.py -----
import json, math
T = '/home/hatch/workspace/3dmodel_setup/s07/'
tg = json.load(open(T + 'trace9/rim9_targets.json'))
chain = [(t['u'], t['y'], t['z']) for t in tg]
rows = json.load(open('side_class.json'))
clean = [(r['depth'], r['z']) for r in rows if 1380 <= r['x'] <= 1399]
old = [tuple(p) for p in json.load(open(T + 'trace9/side_trace.json'))['opening_upper_visible_yz']]
W = 0.033334
def sample(poly, step=0.0002):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]; L = math.dist(a, b); n = max(1, int(L / step))
        for k in range(n): out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    out.append(poly[-1]); return out
def d2seg(pt, a, b):
    ax, ay = a; bx, by = b; px, py = pt
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def bidir(A, B): return [min(d2seg(pt, B[i], B[i + 1]) for i in range(len(B) - 1)) for pt in sample(A)]
def clip(poly, d0, d1):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if d0 - 1e-9 <= q[0] <= d1 + 1e-9: out.append(q)
    return out
chainS = [(-y, z) for (u, y, z) in chain]
def report(label, trace, shift=0.0):
    cs = [(d, z + shift) for (d, z) in chainS]
    d0, d1 = trace[0][0], trace[-1][0]
    cv = clip(cs, d0, d1)
    r = []
    for name, ds in (('chain->trace', bidir(cv, trace)), ('trace->chain', bidir(trace, cs))):
        m = sum(ds) / len(ds) * 1000
        r.append('%s mean %.3f mm (%.2f%%) max %.3f' % (name, m, m / (W * 1000) * 100, max(ds) * 1000))
    print(label, ' | '.join(r))
print('--- vs rev9 side trace (with frame-line samples) ---')
report('fixed registration', old)
report('diagnostic shift -22.6352px (z -7.255mm)', old, -22.6352 / 3120)
print('--- vs rev10 clean trace (x1380-1399) ---')
report('fixed registration', clean)
report('diagnostic shift -22.6352px (z -7.255mm)', clean, -22.6352 / 3120)
# optimal uniform shift on the clean trace (minimise chain->trace mean abs z gap at matched depths)
def zat(trace, dep):
    for i in range(len(trace) - 1):
        if trace[i][0] <= dep <= trace[i + 1][0]:
            a, b = trace[i], trace[i + 1]
            t = 0 if b[0] == a[0] else (dep - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return None
gaps = []
for (d, z) in chainS:
    zt = zat(clean, d)
    if zt is not None: gaps.append(z - zt)
print('per-vert z gap vs clean trace (verts in interval):', [round(g * 1000, 2) for g in gaps], 'mean %+.2f mm' % (sum(gaps) / len(gaps) * 1000))
report('optimal shift (mean gap removed)', clean, -sum(gaps) / len(gaps))
# ---- tolerance-band conflict per vert (front-required z vs side-required z) ----
tj = json.load(open(T + 'trace9/rim9_targets_uz.json'))
ftrace = [tuple(p) for p in tj['polyline_raw']]
def fzat(u):
    for i in range(len(ftrace) - 1):
        if ftrace[i][0] <= u <= ftrace[i + 1][0]:
            a, b = ftrace[i], ftrace[i + 1]
            t = 0 if b[0] == a[0] else (u - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return None
print('--- per-vert conflict (only verts whose depth is in the clean side interval) ---')
for i, (u, y, z) in enumerate(chain):
    dep = -y
    zs = zat(clean, dep); zf = fzat(u)
    if zs is not None:
        print('v%d depth %.5f: front-required z %.5f, side-required z %.5f, conflict %+.2f mm (criterion band +/-0.667 mm)' % (i, dep, zf, zs, (zf - zs) * 1000))
# ---- compromise simulation: z at midpoint of front/side requirements ----
mid = []
for (u, y, z) in chain:
    zs = zat(clean, -y)
    mid.append((u, y, (fzat(u) + zs) / 2 if zs is not None else z))
mf = [(u, z) for (u, y, z) in mid]
cf = [(u, z) for (u, y, z) in chain]
for name, ds in (('midpoint chain->front trace', bidir(mf, ftrace)),):
    print('%s: mean %.3f mm (%.2f%%)' % (name, sum(ds) / len(ds) * 1000, sum(ds) / len(ds) / W * 100))
ms = [(-y, z) for (u, y, z) in mid]
cv = clip(ms, clean[0][0], clean[-1][0])
ds = bidir(cv, clean)
print('midpoint chain->clean side trace: mean %.3f mm (%.2f%%)' % (sum(ds) / len(ds) * 1000, sum(ds) / len(ds) / W * 100))

# ----- end diag10/decomp.py -----

# ----- begin diag10/ray_audit.py -----
import bpy, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
main = None
for ob in bpy.data.objects:
    if ob.type == 'MESH' and len(ob.data.vertices) > 40000: main = ob
me = main.data
MW = main.matrix_world
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
W = (np.array(MW)[:3, :3] @ V.T).T + np.array(MW)[:3, 3]
mats = np.array([p.material_index for p in me.polygons])
# connected components of slot>=1 faces (R side: centre x<0)
import collections
face_verts = [tuple(p.vertices) for p in me.polygons]
edge_faces = collections.defaultdict(list)
for fi, fv in enumerate(face_verts):
    if mats[fi] == 0: continue
    for a, b in zip(fv, fv[1:] + fv[:1]): edge_faces[tuple(sorted((a, b)))].append(fi)
adj = collections.defaultdict(set)
for fs in edge_faces.values():
    for f in fs: adj[f].update(g for g in fs if g != f)
seen = set(); comps = []
for fi in range(len(me.polygons)):
    if mats[fi] == 0 or fi in seen: continue
    stack = [fi]; seen.add(fi); comp = []
    while stack:
        f = stack.pop(); comp.append(f)
        for g in adj[f]:
            if g not in seen: seen.add(g); stack.append(g)
    comps.append(comp)
comp_info = []
for comp in comps:
    vs = set()
    for f in comp: vs.update(face_verts[f])
    pts = W[sorted(vs)]
    comp_info.append({'faces': len(comp), 'centre': pts.mean(axis=0), 'face_set': set(comp)})
    print('comp: %d faces, centre (%.4f, %.4f, %.4f), x range %.4f..%.4f' % (len(comp), *pts.mean(axis=0), pts[:, 0].min(), pts[:, 0].max()))
face_comp = {}
for ci, ci_info in enumerate(comp_info):
    for f in ci_info['face_set']: face_comp[f] = ci
# BVH on evaluated main mesh (local frame), raycast per station
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(main, dg)
Minv = MW.inverted()
tg = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_targets.json'))
print('--- raycast audit (rev9 stations) ---')
audit = []
for i, t in enumerate(tg):
    u, z = t['u'], t['z']
    origin_w = Vector((u, -0.09, z))
    o = Minv @ origin_w
    d = Minv.to_3x3() @ Vector((0, 1, 0)); d.normalize()
    loc, nrm, fi, dist = bvh.ray_cast(o, d, 0.3)
    lw = MW @ loc
    slot = int(mats[fi]) if fi is not None else -1
    ci = face_comp.get(fi, -1) if fi is not None else -1
    ny = float((MW.to_3x3() @ nrm).normalized().y) if fi is not None else 0.0
    audit.append({'v': i, 'u': u, 'z': z, 'hit': [round(float(v), 5) for v in lw], 'slot': slot, 'comp': ci, 'normal_y': round(ny, 3)})
    print('v%d u %.5f: hit (%.5f, %.5f, %.5f) slot %d comp %d normal_y %+.3f' % (i, u, lw.x, lw.y, lw.z, slot, ci, ny))
# ---- loop A: boundary loop of the R comps union ----
Rcomps = [ci for ci, inf in enumerate(comp_info) if inf['centre'][0] < 0]
Rfaces = set()
for ci in Rcomps: Rfaces.update(comp_info[ci]['face_set'])
bedges = collections.Counter()
for f in Rfaces:
    fv = face_verts[f]
    for a, b in zip(fv, fv[1:] + fv[:1]): bedges[tuple(sorted((a, b)))] += 1
bnd = [e for e, c in bedges.items() if c == 1]
badj = collections.defaultdict(list)
for a, b in bnd: badj[a].append(b); badj[b].append(a)
seen = set(); loops = []
for s in badj:
    if s in seen: continue
    loop = [s]; seen.add(s); prev, cur = -1, s
    while True:
        nxts = [n for n in badj[cur] if n != prev]
        if not nxts or nxts[0] == s: break
        cur2 = nxts[0]
        if cur2 in seen: break
        loop.append(cur2); seen.add(cur2); prev, cur = cur, cur2
    loops.append(loop)
print('--- boundary loops of R comps ---')
loopA = None
for lp in loops:
    pts = W[lp]
    print('loop %d verts: centre (%.5f, %.5f, %.5f) u %.4f..%.4f z %.4f..%.4f' % (
        len(lp), *pts.mean(axis=0), pts[:, 0].min(), pts[:, 0].max(), pts[:, 2].min(), pts[:, 2].max()))
    if len(lp) == 160 and abs(pts[:, 0].min() + 0.0389) < 0.0005 and abs(pts[:, 2].mean() - 0.90649) < 0.0005: loopA = pts
if loopA is not None:
    json.dump({'loopA': [[round(float(v), 5) for v in p] for p in loopA], 'audit': audit},
              open('/home/hatch/workspace/3dmodel_setup/s07/diag10/loopA.json', 'w'), indent=1)
    print('loop A saved:', len(loopA), 'verts')

# ----- end diag10/ray_audit.py -----

# ----- begin diag10/diag_render.py -----
import bpy, math, os
from mathutils import Vector
OUT = '/home/hatch/workspace/3dmodel_setup/s07/diag10/'
def setup():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16
    sc.display_settings.display_device = 'sRGB'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    if sc.world is None: sc.world = bpy.data.worlds.new('W')
    sc.world.color = (0.92, 0.92, 0.92)
    for ob in list(bpy.data.objects):
        if ob.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(ob, do_unlink=True)
    ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = 3.0
    sun = bpy.data.objects.new('sun', ld); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam)
    sc.camera = cam
    for ob in bpy.data.objects:
        if ob.type == 'ARMATURE':
            for pb in ob.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0)
        if ob.type == 'MESH' and ob.data.shape_keys:
            for kb in ob.data.shape_keys.key_blocks: kb.value = 0.0
    return sc, cam
def shot(sc, cam, name, target, az_deg, ortho, res):
    az = math.radians(az_deg)
    cam.location = (target[0] + math.sin(az) * 0.6, target[1] - math.cos(az) * 0.6, target[2] + 0.02)
    cam.rotation_euler = (math.radians(90), 0, az)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    sc.render.resolution_x = res; sc.render.resolution_y = res
    sc.render.filepath = OUT + name
    bpy.ops.render.render(write_still=True)
    print('rendered', name)
EYE = (-0.0267, -0.02, 0.908)
# ---- base (original only) ----
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
sc, cam = setup()
shot(sc, cam, 'orig_eye_front.png', EYE, 0, 0.10, 1024)
shot(sc, cam, 'orig_eye_side.png', EYE, -90, 0.10, 1024)
# full-body front at registration (half scale: 1248x1680, px = full/2)
cam.location = (-0.00151, -0.6, 0.51450); cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.ortho_scale = 1.07692
sc.render.resolution_x = 1248; sc.render.resolution_y = 1680
sc.render.filepath = OUT + 'orig_full_front.png'
bpy.ops.render.render(write_still=True)
print('rendered orig_full_front.png')
# ---- prod: patches only ----
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')
sc, cam = setup()
for ob in bpy.data.objects:
    if ob.type == 'MESH': ob.hide_render = ob.name not in ('Patch_R', 'Patch_L')
    elif ob.type == 'EMPTY': ob.hide_render = True
shot(sc, cam, 'patches_only_front.png', EYE, 0, 0.10, 1024)
print('done')

# ----- end diag10/diag_render.py -----


# =====================================================================
# STAGE01-EYES-001 revision 11 (height-registration candidate check)
# Verification code added in rev11. READ-ONLY with respect to the model
# and the artwork: GPT crown/sole extraction reproduction, model sole/
# crown measurement, exact-offset registration compositing, filled-
# silhouette chamfer, and the candidate-dv eye re-evaluation using the
# rev9/rev10 pipelines verbatim. The candidate was NOT adopted here.
# =====================================================================

# ----- begin diag11/outline_scan.py -----
import numpy as np, json
from PIL import Image, ImageDraw
R = '/home/hatch/workspace/3dmodel_setup/repo/reference/'
files = {'front': 'ph3_00078_.png', 'sideL': 'ph3_00084_.png', 'sideR': 'ph3_00084_1.png', 'back': 'ph3_00087_.png'}
out = {}
for view, fn in files.items():
    a = np.asarray(Image.open(R + fn).convert('RGB')).astype(int)
    sub = a[:, 500:2000]
    mn = sub.min(axis=2); rg = sub.max(axis=2) - sub.min(axis=2)
    colmask = (mn < 180) & (rg > 15)
    rows = np.where(colmask.any(axis=1))[0]
    top, bot = int(rows.min()), int(rows.max())
    # what is at the extreme rows: x positions and colours
    txs = np.where(colmask[top])[0] + 500
    bxs = np.where(colmask[bot])[0] + 500
    # my silhouette method (sum<715), same x range
    nw = (sub.sum(axis=2) < 715)
    rows2 = np.where(nw.any(axis=1))[0]
    out[view] = {'gpt_method_top': top, 'gpt_method_bottom': bot,
                 'top_xs': [int(txs.min()), int(txs.max())], 'bottom_xs': [int(bxs.min()), int(bxs.max())],
                 'nw_top': int(rows2.min()), 'nw_bottom': int(rows2.max())}
    print(view, out[view])
    # marker strip: top rows and bottom rows zoom
    for tag, y0 in (('top', max(0, top - 25)), ('bot', bot - 30)):
        im = Image.open(R + fn).convert('RGB').crop((450, y0, 2050, y0 + (60 if tag == 'top' else 65)))
        im = im.resize((1600, im.height * 2), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        yy = (top - y0) * 2 if tag == 'top' else (bot - y0) * 2
        d.line([0, yy, 1600, yy], fill=(255, 0, 0), width=2)
        im.save('outline_%s_%s.png' % (view, tag))
json.dump(out, open('outline_scan.json', 'w'), indent=1)
print('saved')

# ----- end diag11/outline_scan.py -----

# ----- begin diag11/lm_sole2.py -----
import bpy, json
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
ob = bpy.data.objects['b3009adc_9469_426a_a5c4_db407b27e1d3']
V = np.empty(len(ob.data.vertices) * 3)
ob.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
W = (np.array(ob.matrix_world)[:3, :3] @ V.T).T + np.array(ob.matrix_world)[:3, 3]
i = W[:, 2].argmin(); j = W[:, 2].argmax()
print('MAIN mesh sole z:', float(W[i, 2]), 'at', [round(float(v), 5) for v in W[i]])
print('MAIN mesh crown z:', float(W[j, 2]), 'at', [round(float(v), 5) for v in W[j]])
json.dump({'sole_z': float(W[i, 2]), 'sole_at': [float(v) for v in W[i]], 'crown_z': float(W[j, 2])},
          open('/home/hatch/workspace/3dmodel_setup/s07/diag11/model_sole.json', 'w'), indent=1)

# ----- end diag11/lm_sole2.py -----

# ----- begin diag11/body_render.py -----
import bpy, os
import numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
sc = bpy.context.scene
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.data.shape_keys:
        for kb in ob.data.shape_keys.key_blocks: kb.value = 0.0
arm = bpy.data.objects.get('Armature')
if arm:
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
if sc.world is None: sc.world = bpy.data.worlds.new('W')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = (0.9, 0.2, -2.6)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.07692
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x = 1248; sc.render.resolution_y = 1680; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.display_settings.display_device = 'sRGB'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
OUT = '/home/hatch/workspace/3dmodel_setup/s07/diag11/'
views = {'front': (-0.00151, -0.6, 0.5), 'back': (-0.00151, 0.6, 0.5), 'sideL': (0.6, 0.0, 0.5), 'sideR': (-0.6, 0.0, 0.5)}
for name, pos in views.items():
    cam.location = pos
    d = (Vector((pos[0] * 0.1, 0.0, 0.5)) - Vector(pos))
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = OUT + 'body_' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('rendered', name)

# ----- end diag11/body_render.py -----

# ----- begin diag11/cam_axes.py -----
import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
bpy.context.scene.collection.objects.link(cam)
views = {'front': (-0.00151, -0.6, 0.5), 'back': (-0.00151, 0.6, 0.5), 'sideL': (0.6, 0.0, 0.5), 'sideR': (-0.6, 0.0, 0.5)}
for name, pos in views.items():
    cam.location = pos
    d = (Vector((pos[0] * 0.1, 0.0, 0.5)) - Vector(pos))
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    M = cam.matrix_world
    print(name, 'right', [round(M[i][0], 4) for i in range(3)], 'up', [round(M[i][1], 4) for i in range(3)])

# ----- end diag11/cam_axes.py -----

# ----- begin diag11/composite11.py -----
import numpy as np, json, math
from PIL import Image, ImageDraw
from scipy import ndimage
D = '/home/hatch/workspace/3dmodel_setup/s07/diag11/'
R = '/home/hatch/workspace/3dmodel_setup/repo/reference/'
ART = {'front': 'ph3_00078_.png', 'sideL': 'ph3_00084_.png', 'sideR': 'ph3_00084_1.png', 'back': 'ph3_00087_.png'}
DU = {'front': 1252.7096, 'sideL': 1183.4812, 'sideR': 1308.5188, 'back': 1241.67008}
DV_OLD = {'front': 3285.2456, 'sideL': 3266.0404, 'sideR': 3260.7904, 'back': 3251.00496}
DV_NEW = {'front': 3273.2382, 'sideL': 3273.2382, 'sideR': 3273.2382, 'back': 3264.2382}
# render frame: 1248x1680, ortho height 1.07692 m, centre z=0.5, centre coord per view:
CENTRE = {'front': -0.00151, 'back': -0.00151, 'sideL': 0.0, 'sideR': 0.0}
# horizontal coordinate sign: artwork px = 3120*(s*coord) + du ; render col = (coord - centre)/0.8*1248 + 624 with coord as seen
SIGN = {'front': 1, 'back': -1, 'sideL': 1, 'sideR': -1}   # coord_h = s * (model axis value)
CROWN = {'front': -0.00708, 'back': -0.00708, 'sideL': 0.01538, 'sideR': 0.01538}  # horiz coord of crown vertex (x for f/b, y for sides), before sign
def render_mask(v):
    a = np.asarray(Image.open(D + 'body_%s.png' % v).convert('RGBA')).astype(int)
    return a[:, :, 3] > 128, a[:, :, :3]
def offsets(v, dv):
    # artwork half-scale px of a model point (coord_h, z): ((3120*coord_h + du)/2, (dv - 3120 z)/2)
    # render px: col = (coord - CENTRE)/0.8*1248 + 624 ; row = 840 + (0.5 - z)*1560
    # use crown vertex: coord = CROWN (axis value); coord_h = SIGN*coord
    ch = SIGN[v] * CROWN[v]
    ax = (3120 * ch + DU[v]) / 2.0
    ay = (dv - 3120 * 0.9995120) / 2.0
    # render crown px: find from mask at runtime (alpha exact) -> passed in
    return ax, ay
def outline(mask):
    er = ndimage.binary_erosion(mask)
    return mask & ~er
results = {}
panels = {}
for v in ('front', 'sideL', 'sideR', 'back'):
    mask, rgb = render_mask(v)
    ys, xs = np.where(mask)
    rc = ys.min(); cc = xs[ys == rc].mean()
    art = np.asarray(Image.open(R + ART[v]).convert('RGB')).astype(int)
    art_h = art[::2, ::2]  # half scale approx (2496x3360 -> 1248x1680)
    amask = art.sum(axis=2) < 715
    amask_h = amask[::2, ::2]
    aout = outline(amask_h)
    rout = outline(mask)
    # distance fields (half-scale px; 1 px = 2/3120 m = 0.6410 mm)
    dt_a = ndimage.distance_transform_edt(~aout)
    dt_r = ndimage.distance_transform_edt(~rout)
    # exact offsets from the camera matrices (see cam_axes.py): pure translations
    CAMLOC = {'front': (-0.00151, -0.6, 0.5), 'back': (-0.00151, 0.6, 0.5), 'sideL': (0.6, 0.0, 0.5), 'sideR': (-0.6, 0.0, 0.5)}
    RIGHT = {'front': (1.0, -0.0023, 0.0), 'back': (-1.0, -0.0023, 0.0), 'sideL': (0.0, 1.0, 0.0), 'sideR': (0.0, -1.0, 0.0)}
    cr = sum(CAMLOC[v][i] * RIGHT[v][i] for i in range(3))
    ox_exact = DU[v] / 2.0 - 624 - cr * 1560
    for tag, dv in (('old', DV_OLD[v]), ('new', DV_NEW[v])):
        ox = int(round(ox_exact)); oy = int(round(dv / 2.0 - 1620))
        # shifted render outline on artwork canvas
        sh = np.zeros_like(aout)
        ys2, xs2 = np.where(rout)
        yy = ys2 + oy; xx = xs2 + ox
        ok = (yy >= 0) & (yy < sh.shape[0]) & (xx >= 0) & (xx < sh.shape[1])
        sh[yy[ok], xx[ok]] = True
        d_r2a = dt_a[sh] * 0.64103
        d_a2r = dt_r[np.where(aout)] if False else None
        # artwork->render: sample dt of shifted render outline
        dt_s = ndimage.distance_transform_edt(~sh)
        d_a2s = dt_s[aout] * 0.64103
        # head band: artwork rows 50..350 (half) = py 100..700
        hb = np.zeros_like(aout); hb[50:350, :] = True
        results.setdefault(v, {})[tag] = {
            'full_render_to_art_mm': float(d_r2a.mean()), 'full_art_to_render_mm': float(d_a2s.mean()),
            'head_render_to_art_mm': float(dt_a[sh & hb][0:0].mean()) if (sh & hb).any() else None}
        # head band means computed properly:
        shh = sh & hb; ah = aout & hb
        results[v][tag]['head_render_to_art_mm'] = float((dt_a[shh] * 0.64103).mean()) if shh.any() else None
        results[v][tag]['head_art_to_render_mm'] = float((dt_s[ah] * 0.64103).mean()) if ah.any() else None
        # overlay panel: artwork half + render outline in colour + render filled faint
        base = Image.fromarray(art_h.astype('uint8')).convert('RGB')
        ov = np.asarray(base).astype(int)
        shf = np.zeros_like(mask)
        ys3, xs3 = np.where(mask); yy = ys3 + oy; xx = xs3 + ox
        ok = (yy >= 0) & (yy < shf.shape[0]) & (xx >= 0) & (xx < shf.shape[1])
        shf[yy[ok], xx[ok]] = True
        col = (255, 40, 40) if tag == 'old' else (30, 90, 255)
        ov[shf] = (ov[shf] * 0.55 + np.array(col) * 0.45).astype(int)
        ov[sh] = col
        panels[(v, tag)] = Image.fromarray(ov.astype('uint8'))
        panels[(v, tag)].save(D + 'ov_%s_%s.png' % (v, tag))
    print(v, 'done')
json.dump(results, open(D + 'chamfer.json', 'w'), indent=1)
print(json.dumps(results, indent=1))

# ----- end diag11/composite11.py -----

# ================= STAGE01 rev12 (R-UPPER-RIM-001, adopted registration) =================

# ----- diag12/design12.py (rev12) -----
import json, math
S = 3120.0
DVN_F, DVN_S = 3273.2382, 3273.2382
# ---- traces in artwork px (unchanged), converted to the NEW registration ----
ft = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/front_trace.json'))
trF_px = ft['opening_upper_px']                     # (px, py) temporal -> nasal
trF = [((px - 1252.7096) / S, (DVN_F - py) / S) for px, py in trF_px]
rows = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/diag10/side_class.json'))
trS = [((r['x'] - 1308.5188) / S, (DVN_S - r['bot']) / S) for r in rows if 1380 <= r['x'] <= 1399]  # (depth, z)
print('front trace z range (new): %.5f..%.5f  u %.5f..%.5f' % (min(z for _, z in trF), max(z for _, z in trF), trF[0][0], trF[-1][0]))
print('side clean z range (new): %.5f..%.5f  depth %.5f..%.5f' % (min(z for _, z in trS), max(z for _, z in trS), trS[0][0], trS[-1][0]))
def interp(poly, x):
    for i in range(len(poly) - 1):
        if poly[i][0] <= x <= poly[i + 1][0]:
            a, b = poly[i], poly[i + 1]
            t = 0 if b[0] == a[0] else (x - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return None
OLD = [(-0.04734, -0.01789, 0.91723), (-0.04418, -0.02124, 0.91532), (-0.04086, -0.02429, 0.91446), (-0.03798, -0.02714, 0.91594), (-0.03472, -0.02860, 0.91552), (-0.03167, -0.02960, 0.91530), (-0.02794, -0.03028, 0.91530), (-0.02446, -0.03000, 0.91437), (-0.02113, -0.02937, 0.91281), (-0.01756, -0.03043, 0.91273), (-0.01401, -0.03191, 0.91162)]
print('--- trace height diff at OLD verts (front_z(x) - side_z(-y)), new registration, mm ---')
for i, (x, y, z) in enumerate(OLD):
    fz = interp(trF, x); sz = interp(trS, -y)
    if fz is not None and sz is not None:
        print('v%d: front %.5f side %.5f diff %+.2f mm' % (i, fz, sz, (fz - sz) * 1000))
    else:
        print('v%d: front %s side %s (outside a trace range)' % (i, fz, sz))
json.dump({'front_trace_new': trF, 'side_clean_new': trS}, open('/home/hatch/workspace/3dmodel_setup/s07/diag12/traces_new.json', 'w'), indent=1)
print('traces saved')

# ----- end diag12/design12.py -----

# ----- diag12/eval12.py (rev12) -----
import json, math, sys
def sample(poly, step=0.0002):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]; L = math.dist(a, b); n = max(1, int(L / step))
        for k in range(n): out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    out.append(poly[-1]); return out
def d2seg(pt, a, b):
    ax, ay = a; bx, by = b; px, py = pt
    dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def bidir(A, B): return [min(d2seg(pt, B[i], B[i + 1]) for i in range(len(B) - 1)) for pt in sample(A)]
def clip(poly, d0, d1):
    out = []
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if d0 - 1e-9 <= q[0] <= d1 + 1e-9: out.append(q)
    return out
W = 33.334
tn = json.load(open('traces_new.json'))
trS = [tuple(p) for p in tn['side_clean_new']]
trF = [tuple(p) for p in tn['front_trace_new']]
def evaluate(chain, label):
    chF = [(c[0], c[2]) for c in chain]
    a = bidir(chF, trF); b = bidir(trF, chF)
    f = (sum(a) / len(a) * 1000, sum(b) / len(b) * 1000)
    chS = [(-c[1], c[2]) for c in chain]
    cv = clip(chS, trS[0][0], trS[-1][0])
    a = bidir(cv, trS); b = bidir(trS, chS)
    s = (sum(a) / len(a) * 1000, sum(b) / len(b) * 1000)
    print('%s FRONT %.3f/%.3f mm (%.2f%%/%.2f%%) | SIDE %.3f/%.3f mm (%.2f%%/%.2f%%)' % (
        label, f[0], f[1], f[0] / W * 100, f[1] / W * 100, s[0], s[1], s[0] / W * 100, s[1] / W * 100))
    return f, s
if __name__ == '__main__':
    XS = [-0.04734, -0.04418, -0.04086, -0.03798, -0.03472, -0.03167, -0.02794, -0.02446, -0.02113, -0.01756, -0.01401]
    ZS = [-0.04734, -0.04418, -0.04086, -0.03798, -0.03472, -0.03167, -0.02794, -0.02446, -0.02113, -0.01756, -0.01401]
    sm = [(u, z - (3285.2456 - 3273.2382) / 3120.0) for u, z in tj['polyline_smoothed']]
    def interp(poly, x):
        for i in range(len(poly) - 1):
            if poly[i][0] <= x <= poly[i + 1][0]:
                a, b = poly[i], poly[i + 1]; t = 0 if b[0] == a[0] else (x - a[0]) / (b[0] - a[0])
                return a[1] + (b[1] - a[1]) * t
    Z = [interp(sm, x) for x in XS]
    D = [0.02000, 0.02307, 0.02298, 0.02692, 0.02742, 0.02732, 0.02732, 0.02884, 0.02896, 0.02897, 0.03200]
    chain = [(XS[i], -D[i], Z[i]) for i in range(11)]
    evaluate(chain, 'Profile A (roots+trend):')
    json.dump(chain, open('profileA.json', 'w'), indent=1)

# ----- end diag12/eval12.py -----

# ----- diag12/final_chain.py (rev12) -----
import bpy, json
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')
rim = bpy.data.objects['Rim_R_upper']
chain = [[v.co.x, v.co.y, v.co.z] for v in rim.data.vertices]
edges = [[e.vertices[0], e.vertices[1]] for e in rim.data.edges]
json.dump({'chain': chain, 'edges': edges}, open('/home/hatch/workspace/3dmodel_setup/s07/diag12/final_chain.json', 'w'), indent=1)
print('CHAIN', json.dumps(chain))

# ----- end diag12/final_chain.py -----

# ----- diag12/final_eval.py (rev12) -----
import json, math, sys
sys.path.insert(0, '/home/hatch/workspace/3dmodel_setup/s07/diag12')
from eval12 import sample, d2seg, bidir, clip, trF, trS, W

def full(chain):
    chF = [(c[0], c[2]) for c in chain]
    a = bidir(chF, trF); b = bidir(trF, chF)
    F = dict(c2t_mean=sum(a)/len(a)*1000, t2c_mean=sum(b)/len(b)*1000,
             c2t_max=max(a)*1000, t2c_max=max(b)*1000)
    chS = [(-c[1], c[2]) for c in chain]
    cv = clip(chS, trS[0][0], trS[-1][0])
    a = bidir(cv, trS); b = bidir(trS, chS)
    S = dict(c2t_mean=sum(a)/len(a)*1000, t2c_mean=sum(b)/len(b)*1000,
             c2t_max=max(a)*1000, t2c_max=max(b)*1000,
             clipped_pts=len(cv))
    return F, S

def structure(chain):
    P = [tuple(c) for c in chain]
    def segdist(p, a, b):
        import numpy as np
        p, a, b = np.array(p), np.array(a), np.array(b)
        d = b - a; L2 = float(d @ d)
        t = 0 if L2 == 0 else max(0.0, min(1.0, float((p - a) @ d) / L2))
        return float(np.linalg.norm(p - (a + t * d)))
    mind = 1e9
    for i in range(len(P) - 1):
        for j in range(i + 2, len(P) - 1):
            # distance between segments i and j via sampled endpoints-to-segment
            for p in (P[i], P[i + 1]):
                mind = min(mind, segdist(p, P[j], P[j + 1]))
            for p in (P[j], P[j + 1]):
                mind = min(mind, segdist(p, P[i], P[i + 1]))
    maxang = 0.0
    import numpy as np
    for i in range(1, len(P) - 1):
        v1 = np.array(P[i]) - np.array(P[i - 1]); v2 = np.array(P[i + 1]) - np.array(P[i])
        c = float(v1 @ v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, c))))
        maxang = max(maxang, ang)
    return dict(min_nonadj_seg_mm=mind * 1000, max_dir_change_deg=maxang)

rev9 = [[-0.04734, -0.01789, 0.91723], [-0.04418, -0.02124, 0.91532], [-0.04086, -0.02429, 0.91446],
        [-0.03798, -0.02714, 0.91594], [-0.03472, -0.02860, 0.91552], [-0.03167, -0.02960, 0.91530],
        [-0.02794, -0.03028, 0.91530], [-0.02446, -0.03000, 0.91437], [-0.02113, -0.02937, 0.91281],
        [-0.01756, -0.03043, 0.91273], [-0.01401, -0.03191, 0.91162]]
fin = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/diag12/final_chain.json'))['chain']
out = {}
for label, ch in (('before_rev9', rev9), ('after_rev12', fin)):
    F, S = full(ch)
    for d in (F, S):
        for k in ('c2t_mean', 't2c_mean'):
            d[k + '_pct'] = d[k] / W * 100
    out[label] = dict(front=F, side=S, structure=structure(ch))
    print(label)
    print('  FRONT c2t %.3f mm (%.2f%%) max %.3f | t2c %.3f mm (%.2f%%) max %.3f' % (
        F['c2t_mean'], F['c2t_mean']/W*100, F['c2t_max'], F['t2c_mean'], F['t2c_mean']/W*100, F['t2c_max']))
    print('  SIDE  c2t %.3f mm (%.2f%%) max %.3f | t2c %.3f mm (%.2f%%) max %.3f (clipped pts %d)' % (
        S['c2t_mean'], S['c2t_mean']/W*100, S['c2t_max'], S['t2c_mean'], S['t2c_mean']/W*100, S['t2c_max'], S['clipped_pts']))
    print('  STRUCT', out[label]['structure'])
json.dump(out, open('/home/hatch/workspace/3dmodel_setup/s07/diag12/final_eval.json', 'w'), indent=1)
print('saved final_eval.json')

# ----- end diag12/final_eval.py -----

# ----- diag12/audit12_final.py (rev12) -----
import bpy, json
import numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s04/base.blend')
ob = bpy.data.objects['b3009adc_9469_426a_a5c4_db407b27e1d3']
me = ob.data
kb = me.shape_keys.key_blocks['Basis']
V = np.empty(len(me.vertices) * 3); kb.data.foreach_get('co', V); V = V.reshape(-1, 3)
MW = np.array(ob.matrix_world); W = (MW[:3, :3] @ V.T).T + MW[:3, 3]
F = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons(W.tolist(), F, all_triangles=True)
chain = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/diag12/final_chain.json'))['chain']
for i, (x, y, z) in enumerate(chain):
    loc, nrm, idx, dist = bvh.find_nearest((x, y, z))
    sgn = float(np.dot(np.array([x, y, z]) - np.array(loc), np.array(nrm)))
    print('v%d dist %.3f mm signed %+.3f mm (hit slot %d)' % (i, dist * 1000, sgn * 1000, me.polygons[idx].material_index))

# ----- end diag12/audit12_final.py -----

# ----- diag12/protect12.py (rev12) -----
import bpy, json, sys, hashlib
import numpy as np

def fingerprint(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    out = {'objects': {}, 'actions': {}, 'images': {}}
    for ob in bpy.data.objects:
        d = {'type': ob.type, 'parent': ob.parent.name if ob.parent else None,
             'loc': [round(v, 6) for v in ob.location], 'rot': [round(v, 6) for v in ob.rotation_euler],
             'scale': [round(v, 6) for v in ob.scale],
             'hide_viewport': ob.hide_viewport, 'hide_render': ob.hide_render, 'hide_select': ob.hide_select,
             'collections': sorted(c.name for c in ob.users_collection)}
        if ob.type == 'MESH':
            me = ob.data
            V = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', V)
            Vr = np.round(V.reshape(-1, 3), 5)
            ms = sorted(map(tuple, Vr.tolist()))
            d['nverts'] = len(me.vertices); d['nedges'] = len(me.edges); d['npolys'] = len(me.polygons)
            d['vert_multiset_sha'] = hashlib.sha256(np.array(ms, dtype=np.float64).tobytes()).hexdigest()[:16]
            d['ordered_sha'] = hashlib.sha256(np.ascontiguousarray(Vr, dtype=np.float64).tobytes()).hexdigest()[:16]
            d['materials'] = [m.name if m else None for m in me.materials]
            if me.shape_keys:
                d['shape_keys'] = {kb.name: round(kb.value, 6) for kb in me.shape_keys.key_blocks}
            d['vgroups'] = [g.name for g in ob.vertex_groups]
        out['objects'][ob.name] = d
    for a in bpy.data.actions:
        out['actions'][a.name] = {'fcurves': len(a.fcurves) if hasattr(a, 'fcurves') else None}
    for im in bpy.data.images:
        out['images'][im.name] = list(im.size)
    return out

res = {}
for tag, path in (('restart', '/home/hatch/workspace/3dmodel_setup/s07/ckpt_rev12_restart.blend'),
                  ('final', '/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')):
    res[tag] = fingerprint(path)
    json.dump(res[tag], open('/home/hatch/workspace/3dmodel_setup/s07/diag12/fingerprint_%s.json' % tag, 'w'), indent=1, sort_keys=True)
    print('fingerprinted', tag)
a, b = res['restart'], res['final']
names = sorted(set(a['objects']) | set(b['objects']))
for n in names:
    oa, ob = a['objects'].get(n), b['objects'].get(n)
    if oa != ob:
        print('DIFF object', n)
        if oa and ob:
            for k in sorted(set(oa) | set(ob)):
                if oa.get(k) != ob.get(k):
                    print('   ', k, ':', oa.get(k), '->', ob.get(k))
        else:
            print('    only in', 'restart' if ob is None else 'final')
for sect in ('actions', 'images'):
    if a[sect] != b[sect]:
        print('DIFF', sect)
        for k in sorted(set(a[sect]) | set(b[sect])):
            if a[sect].get(k) != b[sect].get(k): print('   ', k, a[sect].get(k), '->', b[sect].get(k))
print('PROTECT-DIFF DONE')

# ----- end diag12/protect12.py -----

# ----- diag12/overlay12.py (rev12) -----
import json
from PIL import Image, ImageDraw
D = '/home/hatch/workspace/3dmodel_setup/s07/diag12/'
REF = '/home/hatch/workspace/3dmodel_setup/repo/reference/'
tn = json.load(open(D + 'traces_new.json'))
trF = [tuple(p) for p in tn['front_trace_new']]          # cleaned (u, z)
trS = [tuple(p) for p in tn['side_clean_new']]           # cleaned (depth, z)
fin = json.load(open(D + 'final_chain.json'))['chain']
rev9 = [[-0.04734, -0.01789, 0.91723], [-0.04418, -0.02124, 0.91532], [-0.04086, -0.02429, 0.91446],
        [-0.03798, -0.02714, 0.91594], [-0.03472, -0.02860, 0.91552], [-0.03167, -0.02960, 0.91530],
        [-0.02794, -0.03028, 0.91530], [-0.02446, -0.03000, 0.91437], [-0.02113, -0.02937, 0.91281],
        [-0.01756, -0.03043, 0.91273], [-0.01401, -0.03191, 0.91162]]
SHIFT = (3273.2382 - 3285.2456) / 3120.0
tj = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/trace9/rim9_targets_uz.json'))
rawF = [(u, z + SHIFT) for u, z in tj['polyline_raw']]   # raw front trace (new reg), incl. dive
S = 4
# ---------- FRONT ----------
img = Image.open(REF + 'ph3_00078_.png').convert('RGB')
crop = (1020, 340, 1300, 540)
sub = img.crop(crop).resize(((crop[2]-crop[0])*S, (crop[3]-crop[1])*S), Image.LANCZOS)
d = ImageDraw.Draw(sub)
def fp(u, z): return ((3120*u + 1252.7096 - crop[0])*S, (-3120*z + 3273.2382 - crop[1])*S)
d.line([fp(u, z) for u, z in rawF], fill=(0, 180, 220), width=2)          # raw trace incl. dive (cyan)
d.line([fp(u, z) for u, z in trF], fill=(255, 0, 255), width=2)          # cleaned trace (magenta)
old = [(c[0], c[2]) for c in rev9]; new = [(c[0], c[2]) for c in fin]
d.line([fp(u, z) for u, z in old], fill=(160, 160, 160), width=2)
for u, z in old: x, y = fp(u, z); d.ellipse([x-3, y-3, x+3, y+3], fill=(160, 160, 160))
d.line([fp(u, z) for u, z in new], fill=(255, 30, 30), width=3)
for u, z in new: x, y = fp(u, z); d.ellipse([x-4, y-4, x+4, y+4], fill=(255, 30, 30))
sub.save(D + 'overlay12_front.png')
# ---------- SIDE ----------
img2 = Image.open(REF + 'ph3_00084_1.png').convert('RGB')
crop2 = (1300, 320, 1500, 500)
sub2 = img2.crop(crop2).resize(((crop2[2]-crop2[0])*S, (crop2[3]-crop2[1])*S), Image.LANCZOS)
d2 = ImageDraw.Draw(sub2)
def sp(dep, z): return ((3120*dep + 1308.5188 - crop2[0])*S, (-3120*z + 3273.2382 - crop2[1])*S)
rows = json.load(open('/home/hatch/workspace/3dmodel_setup/s07/diag10/side_class.json'))
rawS = [((r['x'] - 1308.5188)/3120.0, (3273.2382 - r['bot'])/3120.0) for r in rows if 1380 <= r['x'] <= 1399]
d2.line([sp(a, b) for a, b in rawS], fill=(0, 180, 220), width=2)        # raw incl. excluded cols (cyan)
d2.line([sp(a, b) for a, b in trS], fill=(255, 0, 255), width=3)         # clean trace (magenta)
d0, d1 = trS[0][0], trS[-1][0]
def clipdraw(chain, colour, wdt, dots):
    pts = [(-c[1], c[2]) for c in chain]
    seg = [p for p in pts if d0 - 1e-9 <= p[0] <= d1 + 1e-9]
    d2.line([sp(a, b) for a, b in seg], fill=colour, width=wdt)
    if dots:
        for a, b in seg: x, y = sp(a, b); d2.ellipse([x-4, y-4, x+4, y+4], fill=colour)
    return seg
clipdraw(rev9, (160, 160, 160), 2, False)
clipdraw(fin, (255, 30, 30), 3, True)
sub2.save(D + 'overlay12_side.png')
# ---------- SECTION (temporal end, (depth, z) profile) ----------
Wpx, Hpx = 900, 700
sec = Image.new('RGB', (Wpx, Hpx), (28, 28, 30))
ds = ImageDraw.Draw(sec)
pts = json.load(open(D + 'sect_points.json'))   # (depth, z) surface verts near v0/v1 x-span
def mp(dep, z): return (60 + (dep - 0.008) * 42000, Hpx - 60 - (z - 0.898) * 24000)
for dep, z in pts:
    x, y = mp(dep, z); ds.ellipse([x-2, y-2, x+2, y+2], fill=(150, 150, 160))
seg = [(-c[1], c[2]) for c in fin[:3]]
ds.line([mp(a, b) for a, b in seg], fill=(255, 30, 30), width=3)
for i, (a, b) in enumerate(seg):
    x, y = mp(a, b); ds.ellipse([x-5, y-5, x+5, y+5], fill=(255, 30, 30))
    ds.text((x + 8, y - 6), 'v%d' % i, fill=(255, 120, 120))
x, y = mp(0.01845, 0.91078)   # loop-A temporal end
ds.ellipse([x-5, y-5, x+5, y+5], outline=(0, 220, 120), width=2)
ds.text((x + 8, y - 6), 'loop-A temporal end', fill=(0, 220, 120))
ds.text((60, 20), 'Temporal-end section: surface verts (grey, x in [-0.0486,-0.0428]) vs chain v0-v2 (red)', fill=(230, 230, 230))
ds.text((60, 44), 'axes: horizontal = depth -y [m], vertical = z [m]; v0 has NO surface beneath (independent edge)', fill=(230, 230, 230))
sec.save(D + 'section12.png')
print('overlays + section saved')

# ----- end diag12/overlay12.py -----

# ----- diag12/tube12.py (rev12) -----
import bpy, math, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
SRC, PREFIX = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.data.shape_keys:
        for kb in ob.data.shape_keys.key_blocks: kb.value = 0.0
arm = bpy.data.objects.get('Armature')
if arm:
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
rim = bpy.data.objects['Rim_R_upper']
P = [Vector(v.co) for v in rim.data.vertices]
R, N = 0.00045, 8
verts, faces = [], []
for i, p in enumerate(P):
    if i == 0: d = (P[1] - P[0]).normalized()
    elif i == len(P) - 1: d = (P[-1] - P[-2]).normalized()
    else: d = (P[i + 1] - P[i - 1]).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    t = d.cross(up).normalized(); b = d.cross(t).normalized()
    for k in range(N):
        a = 2 * math.pi * k / N
        verts.append(tuple(p + Vector((0, -0.0012, 0)) + (t * math.cos(a) + b * math.sin(a)) * R))
for i in range(len(P) - 1):
    for k in range(N):
        k2 = (k + 1) % N
        faces.append((i * N + k, i * N + k2, (i + 1) * N + k2, (i + 1) * N + k))
me = bpy.data.meshes.new('RimTube'); me.from_pydata(verts, [], faces); me.update()
tube = bpy.data.objects.new('RimTube', me); sc.collection.objects.link(tube)
mat = bpy.data.materials.new('rim_red'); mat.use_nodes = True
bs = mat.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (1, 0.03, 0.03, 1)
bs.inputs['Emission Color'].default_value = (1, 0.02, 0.02, 1); bs.inputs['Emission Strength'].default_value = 0.8
me.materials.append(mat)
rim.hide_render = True
for e in ('REF_front', 'REF_sideL', 'REF_sideR'):
    if e in bpy.data.objects: bpy.data.objects[e].hide_render = True
w = sc.world if sc.world else bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = (0.9, 0.2, -2.6)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Standard'
OUT = '/home/hatch/workspace/3dmodel_setup/s07/diag12/'
def shot(name, tx, ty, tz, ortho, az_deg, res):
    az = math.radians(az_deg)
    cam.location = (tx + math.sin(az) * 0.5, ty - math.cos(az) * 0.5, tz + 0.02)
    cam.rotation_euler = (math.radians(90), 0, az)
    cam.data.ortho_scale = ortho
    sc.render.resolution_x = res; sc.render.resolution_y = res
    sc.render.filepath = OUT + name
    bpy.ops.render.render(write_still=True)
    print('rendered', name)
shot(PREFIX + '_eye_front.png', -0.0307, -0.02, 0.9116, 0.10, 0, 1024)
shot(PREFIX + '_eye_side.png', -0.0307, -0.02, 0.9116, 0.10, -90, 1024)
shot(PREFIX + '_face.png', 0.0, -0.02, 0.90, 0.26, 0, 768)

# ----- end diag12/tube12.py -----

# ================= STAGE01 rev13 (R-UPPER-RIM-001, local curvature + side visibility) =================

# ----- diag13/occ13.py (rev13) -----
import bpy, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = '/home/hatch/workspace/3dmodel_setup/s07/diag13/'
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/ckpt_rev13_restart.blend')
rim = bpy.data.objects['Rim_R_upper']
P = [Vector(v.co) for v in rim.data.vertices]
OCCLUDERS = ['b3009adc_9469_426a_a5c4_db407b27e1d3', 'V52_fixed_curve_and_iris_1',
             'Stylized_upper_lash_0', 'Eyelid_R_upper', 'Eyelid_R_lower']
def world_bvh(ob):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    if me.shape_keys:
        kb = me.shape_keys.key_blocks
        basis = np.empty(n * 3); kb['Basis'].data.foreach_get('co', basis)
        acc = basis.copy()
        for k in kb:
            if k.name == 'Basis' or k.value == 0.0: continue
            kd = np.empty(n * 3); k.data.foreach_get('co', kd)
            acc += k.value * (kd - basis)
        co = acc
    else:
        me.vertices.foreach_get('co', co)
    V = co.reshape(n, 3)
    mw = np.array(ob.matrix_world)
    W = (mw[:3, :3] @ V.T).T + mw[:3, 3]
    polys = []
    for p in me.polygons:
        vs = list(p.vertices)
        for i in range(1, len(vs) - 1):
            polys.append((vs[0], vs[i], vs[i + 1]))
    tree = BVHTree.FromPolygons([tuple(w) for w in W], polys, all_triangles=True)
    return tree
trees = {name: world_bvh(bpy.data.objects[name]) for name in OCCLUDERS}
def ray_occluded(pt, direction):
    out = {}
    o = Vector(pt); d = Vector(direction)
    for name, tree in trees.items():
        loc, nrm, idx, dist = tree.ray_cast(o, d)
        if loc is not None: out[name] = float(dist)
    return out
report = {'vertices': [], 'edges': []}
for i, p in enumerate(P):
    side = ray_occluded(p + Vector((-0.5, 0, 0)), (1, 0, 0))
    occ = {k.split('_')[0][:18]: round(0.5 - v, 5) for k, v in side.items() if v < 0.5 - 0.0003}
    report['vertices'].append({'v': i, 'co': [round(c, 5) for c in p], 'side_occluded_by': occ})
    print('v%d' % i, [round(c, 5) for c in p], 'side occluded by:', occ or 'NOTHING (visible)')
for e in range(10):
    a, b = P[e], P[e + 1]
    worst = {}
    for t in np.linspace(0, 1, 21):
        pt = a.lerp(b, float(t))
        side = ray_occluded(pt + Vector((-0.5, 0, 0)), (1, 0, 0))
        for k, v in side.items():
            if v < 0.5 - 0.0003:
                gap = round(0.5 - v, 5)
                kk = k.split('_')[0][:18]
                if kk not in worst or gap > worst[kk]: worst[kk] = gap
    report['edges'].append({'edge': e, 'side_occluded_by': worst})
    print('edge', e, 'occluded by:', worst or 'nothing')
json.dump(report, open(D + 'occlusion13.json', 'w'), indent=1)

# ----- end diag13/occ13.py -----

# ----- diag13/design13b.py (rev13) -----
import json, math, itertools
import numpy as np
S07 = '/home/hatch/workspace/3dmodel_setup/s07/'
D = S07 + 'diag13/'
tn = json.load(open(S07 + 'diag12/traces_new.json'))
W = 33.334
def sample(pts, step=0.0002):
    out = []
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i+1])
        L = np.linalg.norm(b - a); n = max(1, int(L / step))
        for k in range(n): out.append(a + (b - a) * (k / n))
    out.append(np.array(pts[-1])); return out
def bidir(chain2, trace2):
    cs, ts = sample(chain2), sample(trace2)
    def mm(P, Q):
        ds = [min(np.linalg.norm(p - q) for q in Q) for p in P]
        return float(np.mean(ds)) * 1000, float(np.max(ds)) * 1000
    return mm(cs, ts), mm(ts, cs)
def clip(chain2, lo, hi):
    out = []
    for i in range(len(chain2) - 1):
        a, b = chain2[i], chain2[i+1]
        for t in np.linspace(0, 1, 41):
            p = (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            if lo - 1e-9 <= p[0] <= hi + 1e-9: out.append(p)
    return out
front_all = [(s[0], s[1]) for s in tn['front_trace_new']]
front_full = [p for p in front_all if not (-0.0347 <= p[0] <= -0.0337)]          # rev12 exclusion
front_visX = [p for p in front_all if -0.03904 <= p[0] <= -0.01592
              and not (-0.0347 <= p[0] <= -0.0332)]                              # rev13: visible + extended exclusion
side_ext = [tuple(p) for p in json.load(open(D + 'traces13.json'))['side_extended']]
side_old = [(s[0], s[1]) for s in tn['side_clean_new']]
BASE = [(-0.04734,-0.02000,0.91317),(-0.04418,-0.02230,0.91326),(-0.04086,-0.02460,0.91283),
        (-0.03798,-0.02602,0.91310),(-0.03472,-0.02731,0.91288),(-0.03167,-0.02926,0.91280),
        (-0.02794,-0.03084,0.91280),(-0.02446,-0.03230,0.91051),(-0.02113,-0.03317,0.90896),
        (-0.01756,-0.03332,0.90888),(-0.01401,-0.03360,0.90777)]
TZ = {3: 0.91210, 4: 0.91220, 5: 0.91145, 6: 0.91111}
def evaluate(chain):
    ch_f = [(c[0], c[2]) for c in chain]; ch_s = [(-c[1], c[2]) for c in chain]
    r = {}
    r['fv'] = bidir(clip(ch_f, -0.03904, -0.01592), front_visX)
    r['ff'] = bidir(ch_f, front_full)
    r['se'] = bidir(clip(ch_s, side_ext[0][0], side_ext[-1][0]), side_ext)
    r['so'] = bidir(clip(ch_s, side_old[0][0], side_old[-1][0]), side_old)
    ang = []
    for i in range(1, 10):
        a = np.array(chain[i]) - np.array(chain[i-1]); b = np.array(chain[i+1]) - np.array(chain[i])
        ang.append(round(math.degrees(math.acos(max(-1, min(1, float(a @ b / np.linalg.norm(a) / np.linalg.norm(b)))))), 1))
    r['ang'] = ang
    return r
best = None
for L3, L4, L5, L6 in itertools.product((0.4, 0.6, 0.8, 1.0), (0.3, 0.5, 0.68), (0.5, 0.8, 1.05, 1.35), (0.6, 0.9, 1.2, 1.69)):
    C = [list(c) for c in BASE]
    for i, L in ((3, L3), (4, L4), (5, L5), (6, L6)):
        C[i][2] = TZ[i] + L / 1000.0
    r = evaluate([tuple(c) for c in C])
    fv = max(r['fv'][0][0], r['fv'][1][0]); se = max(r['se'][0][0], r['se'][1][0])
    score = max(fv, se)
    if best is None or score < best[0]:
        best = (score, (L3, L4, L5, L6), r, C)
score, lifts, r, C = best
print('best lifts v3..v6 (mm):', lifts, 'score %.3f' % score)
for k in ('fv', 'ff', 'se', 'so'):
    (cm, cx), (tm, tx) = r[k]
    print('  %s c2t %.3f (%.2f%%) max %.3f | t2c %.3f (%.2f%%) max %.3f' % (k, cm, cm/W*100, cx, tm, tm/W*100, tx))
print('  angles:', r['ang'])
json.dump({'E15_final': C, 'lifts': lifts}, open(D + 'design_final13.json', 'w'), indent=1)
print('chain:')
for i, c in enumerate(C): print('  v%d (%.5f, %.5f, %.5f)' % (i, c[0], c[1], c[2]))

# ----- end diag13/design13b.py -----

# ----- diag13/final_eval13.py (rev13) -----
import json, math
import numpy as np
S07 = '/home/hatch/workspace/3dmodel_setup/s07/'
D = S07 + 'diag13/'
tn = json.load(open(S07 + 'diag12/traces_new.json'))
W = 33.334
def sample(pts, step=0.0002):
    out = []
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i+1])
        L = np.linalg.norm(b - a); n = max(1, int(L / step))
        for k in range(n): out.append(a + (b - a) * (k / n))
    out.append(np.array(pts[-1])); return out
def bidir(chain2, trace2):
    cs, ts = sample(chain2), sample(trace2)
    def mm(P, Q):
        ds = [min(np.linalg.norm(p - q) for q in Q) for p in P]
        return [round(float(np.mean(ds)) * 1000, 3), round(float(np.max(ds)) * 1000, 3)]
    return {'chain_to_trace_mm': mm(cs, ts), 'trace_to_chain_mm': mm(ts, cs)}
def clip(chain2, lo, hi):
    out = []
    for i in range(len(chain2) - 1):
        a, b = chain2[i], chain2[i+1]
        for t in np.linspace(0, 1, 41):
            p = (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            if lo - 1e-9 <= p[0] <= hi + 1e-9: out.append(p)
    return out
front_all = [(s[0], s[1]) for s in tn['front_trace_new']]
TR = {
 'front_rev12def_cleaned': [p for p in front_all if not (-0.0347 <= p[0] <= -0.0337)],
 'front_rev13_visible': [p for p in front_all if -0.03904 <= p[0] <= -0.01592 and not (-0.0347 <= p[0] <= -0.0332)],
 'side_rev12def_clean': [(s[0], s[1]) for s in tn['side_clean_new']],
 'side_rev13_extended': [tuple(p) for p in json.load(open(D + 'traces13.json'))['side_extended']],
}
OLD = [(-0.04734,-0.02000,0.91338),(-0.04418,-0.02307,0.91147),(-0.04086,-0.02371,0.91081),
       (-0.03798,-0.02602,0.91310),(-0.03472,-0.02731,0.91288),(-0.03167,-0.02846,0.91280),
       (-0.02794,-0.02924,0.91280),(-0.02446,-0.02884,0.91051),(-0.02113,-0.02896,0.90896),
       (-0.01756,-0.02997,0.90888),(-0.01401,-0.03200,0.90777)]
NEW = [tuple(c) for c in json.load(open(D + 'design_final13.json'))['E15_final']]
def ev(chain):
    ch_f = [(c[0], c[2]) for c in chain]; ch_s = [(-c[1], c[2]) for c in chain]
    r = {}
    r['front_rev12def_cleaned'] = bidir(ch_f, TR['front_rev12def_cleaned'])
    r['front_rev13_visible'] = bidir(clip(ch_f, -0.03904, -0.01592), TR['front_rev13_visible'])
    so = TR['side_rev12def_clean']; r['side_rev12def_clean'] = bidir(clip(ch_s, so[0][0], so[-1][0]), so)
    se = TR['side_rev13_extended']; r['side_rev13_extended'] = bidir(clip(ch_s, se[0][0], se[-1][0]), se)
    ang = []
    for i in range(1, 10):
        a = np.array(chain[i]) - np.array(chain[i-1]); b = np.array(chain[i+1]) - np.array(chain[i])
        ang.append(round(math.degrees(math.acos(max(-1, min(1, float(a @ b / np.linalg.norm(a) / np.linalg.norm(b)))))), 1))
    r['angles_deg_v1_to_v9'] = ang
    # min non-adjacent segment distance
    def seg_dist(p1, p2, p3, p4):
        d1 = p2 - p1; d2 = p4 - p3; r_ = p1 - p3
        a = d1 @ d1; e = d2 @ d2; f = d2 @ r_
        if a <= 1e-12 and e <= 1e-12: return np.linalg.norm(r_)
        if a <= 1e-12: s = 0.0; t = max(0.0, min(1.0, f / e))
        elif e <= 1e-12: c_ = d1 @ r_; s = max(0.0, min(1.0, -c_ / a)); t = 0.0
        else:
            b_ = d1 @ d2; c_ = d1 @ r_; den = a * e - b_ * b_
            s = max(0.0, min(1.0, (b_ * f - c_ * e) / den)) if den > 1e-12 else 0.0
            t = (b_ * s + f) / e
            if t < 0: t = 0.0; s = max(0.0, min(1.0, -c_ / a))
            elif t > 1: t = 1.0; s = max(0.0, min(1.0, (b_ - c_) / a))
        return np.linalg.norm((p1 + d1 * s) - (p3 + d2 * t))
    P = [np.array(c) for c in chain]; md = 1e9
    for i in range(10):
        for j in range(i + 2, 10):
            md = min(md, seg_dist(P[i], P[i+1], P[j], P[j+1]))
    r['min_nonadjacent_segment_mm'] = round(float(md) * 1000, 3)
    return r
out = {'before_rev12': ev(OLD), 'after_rev13': ev(NEW)}
json.dump(out, open(D + 'final_eval13.json', 'w'), indent=1)
for tag, r in out.items():
    print('==', tag)
    for k in ('front_rev13_visible', 'side_rev13_extended', 'front_rev12def_cleaned', 'side_rev12def_clean'):
        v = r[k]
        print('  %-24s c2t %.3f (%.2f%%) max %.3f | t2c %.3f (%.2f%%) max %.3f' %
              (k, v['chain_to_trace_mm'][0], v['chain_to_trace_mm'][0]/W*100, v['chain_to_trace_mm'][1],
               v['trace_to_chain_mm'][0], v['trace_to_chain_mm'][0]/W*100, v['trace_to_chain_mm'][1]))
    print('  angles:', r['angles_deg_v1_to_v9'], 'min nonadj seg %.3fmm' % r['min_nonadjacent_segment_mm'])

# ----- end diag13/final_eval13.py -----

# ----- diag13/audit13.py (rev13) -----
import bpy, json, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = '/home/hatch/workspace/3dmodel_setup/s07/diag13/'
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/ckpt_rev13_restart.blend')
CAND = [tuple(c) for c in json.load(open(D + 'design_final13.json'))['E15_final']]
def world_tris(ob):
    me = ob.data; n = len(me.vertices)
    if me.shape_keys:
        kb = me.shape_keys.key_blocks
        basis = np.empty(n * 3); kb['Basis'].data.foreach_get('co', basis)
        acc = basis.copy()
        for k in kb:
            if k.name == 'Basis' or k.value == 0.0: continue
            kd = np.empty(n * 3); k.data.foreach_get('co', kd)
            acc += k.value * (kd - basis)
        V = acc.reshape(n, 3)
    else:
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); V = co.reshape(n, 3)
    mw = np.array(ob.matrix_world)
    W = (mw[:3, :3] @ V.T).T + mw[:3, 3]
    tris = []
    for p in me.polygons:
        vs = list(p.vertices)
        for i in range(1, len(vs) - 1): tris.append((vs[0], vs[i], vs[i + 1]))
    return W, np.array(tris)
main = bpy.data.objects['b3009adc_9469_426a_a5c4_db407b27e1d3']
W, T = world_tris(main)
TRI = W[T]  # (ntri, 3, 3)
tree = BVHTree.FromPolygons([tuple(w) for w in W], [tuple(t) for t in T], all_triangles=True)
def seg_tri_intersect(p, q, a, b, c):
    # Moller-Trumbore for segment p->q vs triangle a,b,c; returns t or None
    d = q - p; e1 = b - a; e2 = c - a
    h = np.cross(d, e2); det = float(e1 @ h)
    if abs(det) < 1e-12: return None
    inv = 1.0 / det; s = p - a
    u = inv * float(s @ h)
    if u < -1e-9 or u > 1 + 1e-9: return None
    r = np.cross(s, e1)
    v = inv * float(d @ r)
    if v < -1e-9 or u + v > 1 + 1e-9: return None
    t = inv * float(e2 @ r)
    if 0 - 1e-9 <= t <= 1 + 1e-9: return t
    return None
def seg_tri_dist(p, q, a, b, c):
    # dense-sample lower bound + vertex/edge candidates: use 21 samples point-tri distance via BVH-free barycentric closest
    def pt_tri_dist(pt, a, b, c):
        # Ericson closest point on triangle
        ab = b - a; ac = c - a; ap = pt - a
        d1 = ab @ ap; d2 = ac @ ap
        if d1 <= 0 and d2 <= 0: return np.linalg.norm(ap)
        bp = pt - b; d3 = ab @ bp; d4 = ac @ bp
        if d3 >= 0 and d4 <= d3: return np.linalg.norm(bp)
        vc = d1 * d4 - d3 * d2
        if vc <= 0 and d1 >= 0 and d3 <= 0:
            return np.linalg.norm(ap - ab * (d1 / (d1 - d3)))
        cp = pt - c; d5 = ab @ cp; d6 = ac @ cp
        if d6 >= 0 and d5 <= d6: return np.linalg.norm(cp)
        vb = d5 * d2 - d1 * d6
        if vb <= 0 and d2 >= 0 and d6 <= 0:
            return np.linalg.norm(ap - ac * (d2 / (d2 - d6)))
        va = d3 * d6 - d5 * d4
        if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
            return np.linalg.norm(bp - (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6))))
        n = np.cross(ab, ac); n = n / np.linalg.norm(n)
        return abs(float(ap @ n))
    best = 1e9
    for t in np.linspace(0, 1, 21):
        best = min(best, pt_tri_dist(p + (q - p) * t, a, b, c))
    return best
report = {'vertices': [], 'edges': [], 'sections': {}}
P = [np.array(c) for c in CAND]
for i, p in enumerate(P):
    loc, nrm, idx, dist = tree.find_nearest(Vector(p))
    sgn = float(np.array(nrm) @ (p - np.array(loc)))
    report['vertices'].append({'v': i, 'dist_mm': round(float(dist) * 1000, 3),
                               'signed_mm': round(sgn * 1000, 3), 'slot': int(main.data.polygons[idx].material_index)})
    print('v%d dist %.3fmm signed %+.3f slot %d' % (i, dist * 1000, sgn * 1000, main.data.polygons[idx].material_index))
for e in range(10):
    p, q = P[e], P[e + 1]
    lo = np.minimum(p, q) - 0.0015; hi = np.maximum(p, q) + 0.0015
    cand = np.where((TRI.max(axis=1) >= lo).all(axis=1) & (TRI.min(axis=1) <= hi).all(axis=1))[0]
    inter = []
    dmin = 1e9
    for ti in cand:
        a, b, c = TRI[ti]
        t = seg_tri_intersect(p, q, a, b, c)
        if t is not None: inter.append((int(ti), round(float(t), 3)))
        dmin = min(dmin, seg_tri_dist(p, q, a, b, c))
    report['edges'].append({'edge': e, 'candidates': int(len(cand)), 'intersections': inter,
                            'min_dist_mm': round(float(dmin) * 1000, 3)})
    print('edge %d: %d cand tris, intersections %s, min dist %.3fmm' % (e, len(cand), inter, dmin * 1000))
# sections: planes x = const through v0, v5, v10 stations
for name, xv in (('temporal_v0', CAND[0][0]), ('central_v5', CAND[5][0]), ('nasal_v10', CAND[10][0])):
    segs = []
    for tri in TRI:
        xs = tri[:, 0] - xv
        pts = []
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            if xs[i] == 0: pts.append(a)
            if xs[i] * xs[(i + 1) % 3] < 0:
                t = xs[i] / (xs[i] - xs[(i + 1) % 3])
                pts.append(a + (b - a) * t)
        if len(pts) >= 2: segs.append([pts[0].tolist(), pts[1].tolist()])
    report['sections'][name] = {'x': xv, 'segments': segs}
    print(name, 'x=%.5f segments=%d' % (xv, len(segs)))
json.dump(report, open(D + 'audit13.json', 'w'), indent=1)
print('audit saved')

# ----- end diag13/audit13.py -----

# ----- diag13/overlay13.py (rev13) -----
import json
from PIL import Image, ImageDraw
S07 = '/home/hatch/workspace/3dmodel_setup/s07/'
D = S07 + 'diag13/'
REF = '/home/hatch/workspace/3dmodel_setup/repo/reference/'
tn = json.load(open(S07 + 'diag12/traces_new.json'))
tg = json.load(open('/home/hatch/workspace/3dmodel_setup/s04/design_targets.json'))['R']
OLD = [(-0.04734,-0.02000,0.91338),(-0.04418,-0.02307,0.91147),(-0.04086,-0.02371,0.91081),
       (-0.03798,-0.02602,0.91310),(-0.03472,-0.02731,0.91288),(-0.03167,-0.02846,0.91280),
       (-0.02794,-0.02924,0.91280),(-0.02446,-0.02884,0.91051),(-0.02113,-0.02896,0.90896),
       (-0.01756,-0.02997,0.90888),(-0.01401,-0.03200,0.90777)]
NEW = [tuple(c) for c in json.load(open(D + 'design_final13.json'))['E15_final']]
VIS = (-0.03904, -0.01592)
# ---------- FRONT ----------
img = Image.open(REF + 'ph3_00078_.png').convert('RGB')
crop = (1020, 340, 1300, 540); S = 4
sub = img.crop(crop).resize(((crop[2]-crop[0])*S, (crop[3]-crop[1])*S), Image.LANCZOS)
dr = ImageDraw.Draw(sub)
def PF(u, z): return ((3120*u + 1252.7096 - crop[0]) * S, (-3120*z + 3273.2382 - crop[1]) * S)
dr.line([PF(u, z) for u, z in tg['lash_top']], fill=(255, 170, 0), width=2)   # lash outline amber
ftr = tn['front_trace_new']
vis = [p for p in ftr if VIS[0] <= p[0] <= VIS[1] and not (-0.0347 <= p[0] <= -0.0332)]
hid = [p for p in ftr if not (VIS[0] <= p[0] <= VIS[1])]
dr.line([PF(p[0], p[1]) for p in hid], fill=(170, 170, 170), width=2)          # hidden-interval trace grey
dr.line([PF(p[0], p[1]) for p in vis], fill=(255, 0, 255), width=2)            # visible trace magenta
for p in ftr:                                                                  # excluded dive samples X
    if -0.0347 <= p[0] <= -0.0332:
        x, y = PF(p[0], p[1]); dr.line([(x-5, y-5), (x+5, y+5)], fill=(0, 220, 255), width=2); dr.line([(x-5, y+5), (x+5, y-5)], fill=(0, 220, 255), width=2)
dr.line([PF(c[0], c[2]) for c in OLD], fill=(120, 120, 120), width=2)          # rev12 chain grey
for i in range(10):                                                            # rev13 chain: hidden orange / visible red
    a, b = NEW[i], NEW[i+1]; mid = (a[0] + b[0]) / 2
    col = (255, 0, 0) if VIS[0] <= mid <= VIS[1] else (255, 110, 0)
    dr.line([PF(a[0], a[2]), PF(b[0], b[2])], fill=col, width=3)
for i, c in enumerate(NEW):
    x, y = PF(c[0], c[2]); dr.ellipse([x-3, y-3, x+3, y+3], outline=(255, 255, 0), width=2)
    if i in (0, 2, 3, 6, 10): dr.text((x+4, y-5), 'v%d' % i, fill=(255, 255, 0))
sub.save(D + 'overlay13_front.png')
# ---------- SIDE ----------
img2 = Image.open(REF + 'ph3_00084_1.png').convert('RGB')
crop2 = (1300, 320, 1500, 500)
sub2 = img2.crop(crop2).resize(((crop2[2]-crop2[0])*S, (crop2[3]-crop2[1])*S), Image.LANCZOS)
dr2 = ImageDraw.Draw(sub2)
def PS(depth, z): return ((3120*depth + 1308.5188 - crop2[0]) * S, (-3120*z + 3273.2382 - crop2[1]) * S)
sc = {r['x']: r for r in json.load(open(S07 + 'diag10/side_class.json'))}
def znew(py): return (3273.2382 - py) / 3120.0
raw = [((x - 1308.5188) / 3120.0, znew(sc[x]['bot'])) for x in range(1380, 1413)]
acc = [p for x, p in zip(range(1380, 1413), raw) if x not in (1380, 1393, 1394, 1399, 1400)]
for x, p in zip(range(1380, 1413), raw):                                       # excluded columns X
    if x in (1380, 1393, 1394, 1399, 1400):
        X, Y = PS(p[0], p[1]); dr2.line([(X-5, Y-5), (X+5, Y+5)], fill=(0, 220, 255), width=2); dr2.line([(X-5, Y+5), (X+5, Y-5)], fill=(0, 220, 255), width=2)
dr2.line([PS(p[0], p[1]) for p in acc], fill=(255, 0, 255), width=2)           # accepted side trace
dr2.line([PS(-c[1], c[2]) for c in OLD], fill=(120, 120, 120), width=2)        # rev12 chain grey
for i in (7, 8):                                                               # old v7/v8 projections (on-iris)
    X, Y = PS(-OLD[i][1], OLD[i][2]); dr2.ellipse([X-6, Y-6, X+6, Y+6], outline=(200, 200, 200), width=2)
dr2.line([PS(-c[1], c[2]) for c in NEW], fill=(255, 0, 0), width=3)            # rev13 chain red
for i, c in enumerate(NEW):
    X, Y = PS(-c[1], c[2]); dr2.ellipse([X-3, Y-3, X+3, Y+3], outline=(255, 255, 0), width=2)
    if i in (0, 3, 6, 7, 8, 10): dr2.text((X+4, Y-5), 'v%d' % i, fill=(255, 255, 0))
sub2.save(D + 'overlay13_side.png')
print('overlays saved')

# ----- end diag13/overlay13.py -----

# ----- diag13/sections13.py (rev13) -----
import json
from PIL import Image, ImageDraw
D = '/home/hatch/workspace/3dmodel_setup/s07/diag13/'
rep = json.load(open(D + 'audit13.json'))
NEW = [tuple(c) for c in json.load(open(D + 'design_final13.json'))['E15_final']]
W, H = 560, 460
panels = []
titles = {'temporal_v0': 'TEMPORAL section x=v0 -0.04734', 'central_v5': 'CENTRAL section x=v5 -0.03167', 'nasal_v10': 'NASAL section x=v10 -0.01401'}
for key in ('temporal_v0', 'central_v5', 'nasal_v10'):
    sec = rep['sections'][key]; xv = sec['x']
    im = Image.new('RGB', (W, H), (18, 18, 22)); dr = ImageDraw.Draw(im)
    # axes: depth -y in [0.005, 0.045], z in [0.885, 0.935]
    def M(d, z): return (30 + (d - 0.005) / 0.040 * (W - 50), H - 30 - (z - 0.885) / 0.050 * (H - 60))
    for gd in (0.01, 0.02, 0.03, 0.04):
        x, _ = M(gd, 0.885); dr.line([(x, 10), (x, H - 30)], fill=(45, 45, 52)); dr.text((x - 8, H - 24), '%.0f' % (gd * 1000), fill=(150, 150, 150))
    for gz in (0.89, 0.90, 0.91, 0.92, 0.93):
        _, y = M(0.005, gz); dr.line([(30, y), (W - 20, y)], fill=(45, 45, 52)); dr.text((2, y - 5), '%.0f' % (gz * 1000), fill=(150, 150, 150))
    for a, b in sec['segments']:
        dr.line([M(-a[1], a[2]), M(-b[1], b[2])], fill=(170, 170, 170), width=1)
    for i, c in enumerate(NEW):
        if abs(c[0] - xv) <= 0.0035:
            x, y = M(-c[1], c[2])
            dr.ellipse([x-4, y-4, x+4, y+4], fill=(255, 60, 60))
            dr.text((x + 6, y - 5), 'v%d' % i, fill=(255, 120, 120))
    dr.text((30, 12), titles[key], fill=(255, 255, 120))
    dr.text((30, H - 24 + 14), '', fill=(150, 150, 150))
    panels.append(im)
sheet = Image.new('RGB', (W * 3 + 16, H + 18), (10, 10, 12))
for i, p in enumerate(panels): sheet.paste(p, (8 + i * (W + 4), 8))
sheet.save(D + 'sections13.png')
print('sections saved; segment counts:', {k: len(rep['sections'][k]['segments']) for k in rep['sections']})

# ----- end diag13/sections13.py -----

# ----- diag13/render13.py (rev13) -----
import bpy, math, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
SRC, PREFIX, MODE = argv[0], argv[1], argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.open_mainfile(filepath=SRC)
sc = bpy.context.scene
if MODE == 'A':
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob.data.shape_keys:
            for kb in ob.data.shape_keys.key_blocks: kb.value = 0.0
    arm = bpy.data.objects.get('Armature')
    if arm:
        for pb in arm.pose.bones:
            pb.rotation_euler = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
rim = bpy.data.objects['Rim_R_upper']
P = [Vector(v.co) for v in rim.data.vertices]
R, N = (0.00045, 8) if MODE == 'A' else (0.0003, 8)
OFF = Vector((0, -0.0012, 0)) if MODE == 'A' else Vector((0, 0, 0))
verts, faces = [], []
for i, p in enumerate(P):
    if i == 0: d = (P[1] - P[0]).normalized()
    elif i == len(P) - 1: d = (P[-1] - P[-2]).normalized()
    else: d = (P[i + 1] - P[i - 1]).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    t = d.cross(up).normalized(); b = d.cross(t).normalized()
    for k in range(N):
        a = 2 * math.pi * k / N
        verts.append(tuple(p + OFF + (t * math.cos(a) + b * math.sin(a)) * R))
for i in range(len(P) - 1):
    for k in range(N):
        k2 = (k + 1) % N
        faces.append((i * N + k, i * N + k2, (i + 1) * N + k2, (i + 1) * N + k))
me = bpy.data.meshes.new('RimTube'); me.from_pydata(verts, [], faces); me.update()
tube = bpy.data.objects.new('RimTube', me); sc.collection.objects.link(tube)
mat = bpy.data.materials.new('rim_red'); mat.use_nodes = True
bs = mat.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (1, 0.03, 0.03, 1)
bs.inputs['Emission Color'].default_value = (1, 0.02, 0.02, 1); bs.inputs['Emission Strength'].default_value = 0.8
me.materials.append(mat)
rim.hide_render = True
for e in ('REF_front', 'REF_sideL', 'REF_sideR'):
    if e in bpy.data.objects: bpy.data.objects[e].hide_render = True
if MODE == 'B':
    for nm in ('Patch_R', 'Patch_L'):
        if nm in bpy.data.objects: bpy.data.objects[nm].hide_render = True
w = sc.world if sc.world else bpy.data.worlds.new('W')
sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.92, 0.92, 0.92, 1)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = (0.9, 0.2, -2.6)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Standard'
OUT = '/home/hatch/workspace/3dmodel_setup/s07/diag13/'
def shot(name, tx, ty, tz, ortho, az_deg, res):
    az = math.radians(az_deg)
    cam.location = (tx + math.sin(az) * 0.5, ty - math.cos(az) * 0.5, tz + 0.02)
    cam.rotation_euler = (math.radians(90), 0, az)
    cam.data.ortho_scale = ortho
    sc.render.resolution_x = res; sc.render.resolution_y = res
    sc.render.filepath = OUT + name
    bpy.ops.render.render(write_still=True)
    print('rendered', name)
if MODE == 'A':
    shot(PREFIX + '_eye_front.png', -0.0307, -0.02, 0.9116, 0.10, 0, 1024)
    shot(PREFIX + '_eye_side.png', -0.0307, -0.02, 0.9116, 0.10, -90, 1024)
    shot(PREFIX + '_face.png', 0.0, -0.02, 0.90, 0.26, 0, 768)
else:
    shot(PREFIX + '_occ_side.png', -0.0307, -0.02, 0.9116, 0.10, -90, 1024)

# ----- end diag13/render13.py -----

# ----- diag13/protect13.py (rev13) -----
import bpy, json, sys, hashlib
import numpy as np

def fingerprint(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    out = {'objects': {}, 'actions': {}, 'images': {}}
    for ob in bpy.data.objects:
        d = {'type': ob.type, 'parent': ob.parent.name if ob.parent else None,
             'loc': [round(v, 6) for v in ob.location], 'rot': [round(v, 6) for v in ob.rotation_euler],
             'scale': [round(v, 6) for v in ob.scale],
             'hide_viewport': ob.hide_viewport, 'hide_render': ob.hide_render, 'hide_select': ob.hide_select,
             'collections': sorted(c.name for c in ob.users_collection)}
        if ob.type == 'MESH':
            me = ob.data
            V = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', V)
            Vr = np.round(V.reshape(-1, 3), 5)
            ms = sorted(map(tuple, Vr.tolist()))
            d['nverts'] = len(me.vertices); d['nedges'] = len(me.edges); d['npolys'] = len(me.polygons)
            d['vert_multiset_sha'] = hashlib.sha256(np.array(ms, dtype=np.float64).tobytes()).hexdigest()[:16]
            d['ordered_sha'] = hashlib.sha256(np.ascontiguousarray(Vr, dtype=np.float64).tobytes()).hexdigest()[:16]
            d['materials'] = [m.name if m else None for m in me.materials]
            if me.shape_keys:
                d['shape_keys'] = {kb.name: round(kb.value, 6) for kb in me.shape_keys.key_blocks}
            d['vgroups'] = [g.name for g in ob.vertex_groups]
        out['objects'][ob.name] = d
    for a in bpy.data.actions:
        out['actions'][a.name] = {'fcurves': len(a.fcurves) if hasattr(a, 'fcurves') else None}
    for im in bpy.data.images:
        out['images'][im.name] = list(im.size)
    return out

res = {}
for tag, path in (('restart', '/home/hatch/workspace/3dmodel_setup/s07/ckpt_rev13_restart.blend'),
                  ('final', '/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')):
    res[tag] = fingerprint(path)
    json.dump(res[tag], open('/home/hatch/workspace/3dmodel_setup/s07/diag13/fingerprint13_%s.json' % tag, 'w'), indent=1, sort_keys=True)
    print('fingerprinted', tag)
a, b = res['restart'], res['final']
names = sorted(set(a['objects']) | set(b['objects']))
for n in names:
    oa, ob = a['objects'].get(n), b['objects'].get(n)
    if oa != ob:
        print('DIFF object', n)
        if oa and ob:
            for k in sorted(set(oa) | set(ob)):
                if oa.get(k) != ob.get(k):
                    print('   ', k, ':', oa.get(k), '->', ob.get(k))
        else:
            print('    only in', 'restart' if ob is None else 'final')
for sect in ('actions', 'images'):
    if a[sect] != b[sect]:
        print('DIFF', sect)
        for k in sorted(set(a[sect]) | set(b[sect])):
            if a[sect].get(k) != b[sect].get(k): print('   ', k, a[sect].get(k), '->', b[sect].get(k))
print('PROTECT-DIFF DONE')

# ----- end diag13/protect13.py -----

# ================= STAGE01 rev14 (evidence only: old-definition reconciliation + full-precision dump) =================

# ----- diag13/reconcile14.py (rev14) -----
import json, math, sys
sys.path.insert(0, '/home/hatch/workspace/3dmodel_setup/s07/diag12')
from eval12 import sample as sample12, d2seg, clip as clip12, trS
import numpy as np
OLD = [(-0.04734,-0.02000,0.91338),(-0.04418,-0.02307,0.91147),(-0.04086,-0.02371,0.91081),
       (-0.03798,-0.02602,0.91310),(-0.03472,-0.02731,0.91288),(-0.03167,-0.02846,0.91280),
       (-0.02794,-0.02924,0.91280),(-0.02446,-0.02884,0.91051),(-0.02113,-0.02896,0.90896),
       (-0.01756,-0.02997,0.90888),(-0.01401,-0.03200,0.90777)]
chS = [(-c[1], c[2]) for c in OLD]
def sample_np(pts, step=0.0002):
    out = []
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i+1])
        L = np.linalg.norm(b - a); n = max(1, int(L / step))
        for k in range(n): out.append(a + (b - a) * (k / n))
    out.append(np.array(pts[-1])); return out
def clip_dense(chain2, lo, hi):
    out = []
    for i in range(len(chain2) - 1):
        a, b = chain2[i], chain2[i+1]
        for t in np.linspace(0, 1, 41):
            p = (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            if lo - 1e-9 <= p[0] <= hi + 1e-9: out.append(p)
    return out
def c2t_ptseg(chain_pts, trace):
    ds = [min(d2seg(pt, trace[i], trace[i+1]) for i in range(len(trace) - 1)) for pt in sample12(chain_pts)]
    return sum(ds) / len(ds) * 1000
def c2t_ptpt(chain_pts, trace):
    cs = sample_np(chain_pts); ts = sample_np(trace)
    ds = [min(np.linalg.norm(p - q) for q in ts) for p in cs]
    return float(np.mean(ds)) * 1000
lo, hi = trS[0][0], trS[-1][0]
cv_sparse = clip12(chS, lo, hi)
cv_dense = clip_dense(chS, lo, hi)
print('clip points: sparse %d, dense %d' % (len(cv_sparse), len(cv_dense)))
print('A rev12 exact (sparse clip + point-to-segment): %.3f' % c2t_ptseg(cv_sparse, trS))
print('B dense clip + point-to-segment:                %.3f' % c2t_ptseg(cv_dense, trS))
print('C sparse clip + point-to-point(0.2mm):          %.3f' % c2t_ptpt(cv_sparse, trS))
print('D dense clip + point-to-point(0.2mm) [rev13]:   %.3f' % c2t_ptpt(cv_dense, trS))
# where do A and D differ most? per-sample distances under A
dsA = [(pt, min(d2seg(pt, trS[i], trS[i+1]) for i in range(len(trS) - 1))) for pt in sample12(cv_sparse)]
dsA.sort(key=lambda x: -x[1])
print('largest A distances:', [(tuple(round(v, 5) for v in p), round(d * 1000, 2)) for p, d in dsA[:5]])

# ----- end diag13/reconcile14.py -----

# ----- diag13/reconcile14b.py (rev14) -----
import json, sys
sys.path.insert(0, '/home/hatch/workspace/3dmodel_setup/s07/diag12')
from eval12 import sample, d2seg, bidir, clip, trF, trS, W
NEW = [(-0.04734,-0.02000,0.91317),(-0.04418,-0.02230,0.91326),(-0.04086,-0.02460,0.91283),
       (-0.03798,-0.02602,0.91250),(-0.03472,-0.02731,0.91250),(-0.03167,-0.02926,0.91195),
       (-0.02794,-0.03084,0.91201),(-0.02446,-0.03230,0.91051),(-0.02113,-0.03317,0.90896),
       (-0.01756,-0.03332,0.90888),(-0.01401,-0.03360,0.90777)]
OLD = [(-0.04734,-0.02000,0.91338),(-0.04418,-0.02307,0.91147),(-0.04086,-0.02371,0.91081),
       (-0.03798,-0.02602,0.91310),(-0.03472,-0.02731,0.91288),(-0.03167,-0.02846,0.91280),
       (-0.02794,-0.02924,0.91280),(-0.02446,-0.02884,0.91051),(-0.02113,-0.02896,0.90896),
       (-0.01756,-0.02997,0.90888),(-0.01401,-0.03200,0.90777)]
def full12(chain, label):
    chF = [(c[0], c[2]) for c in chain]
    a = bidir(chF, trF); b = bidir(trF, chF)
    chS = [(-c[1], c[2]) for c in chain]
    cv = clip(chS, trS[0][0], trS[-1][0])
    a2 = bidir(cv, trS); b2 = bidir(trS, chS)
    print('%s [rev12 pipeline] FRONT c2t %.3f t2c %.3f | SIDE c2t %.3f t2c %.3f' %
          (label, sum(a)/len(a)*1000, sum(b)/len(b)*1000, sum(a2)/len(a2)*1000, sum(b2)/len(b2)*1000))
full12(OLD, 'rev12 chain')
full12(NEW, 'rev13 chain')

# ----- end diag13/reconcile14b.py -----

# ----- diag13/reconcile14c.py (rev14) -----
import sys
sys.path.insert(0, '/home/hatch/workspace/3dmodel_setup/s07/diag12')
from eval12 import sample, clip, trS
OLDs = [(0.02000,0.91338),(0.02307,0.91147),(0.02371,0.91081),(0.02602,0.91310),(0.02731,0.91288),
        (0.02846,0.91280),(0.02924,0.91280),(0.02884,0.91051),(0.02896,0.90896),(0.02997,0.90888),(0.03200,0.90777)]
cv = clip(OLDs, trS[0][0], trS[-1][0])
print('sparse clip anchors:', len(cv), '-> resampled points:', len(sample(cv)))
import numpy as np
def clip_dense(chain2, lo, hi):
    out = []
    for i in range(len(chain2) - 1):
        a, b = chain2[i], chain2[i+1]
        for t in np.linspace(0, 1, 41):
            p = (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            if lo - 1e-9 <= p[0] <= hi + 1e-9: out.append(p)
    return out
cvd = clip_dense(OLDs, trS[0][0], trS[-1][0])
print('dense clip anchors:', len(cvd), '-> resampled points:', len(sample(cvd)))

# ----- end diag13/reconcile14c.py -----

# ----- diag13/dump_fullprec.py (rev14) -----
import bpy, json
bpy.ops.wm.open_mainfile(filepath='/home/hatch/workspace/3dmodel_setup/s07/prod_work.blend')
rim = bpy.data.objects['Rim_R_upper']
verts = [[float(v.co.x), float(v.co.y), float(v.co.z)] for v in rim.data.vertices]
edges = [list(e.vertices) for e in rim.data.edges]
print('FULLPREC ' + json.dumps({'verts': verts, 'edges': edges,
      'counts': [len(rim.data.vertices), len(rim.data.edges), len(rim.data.polygons)]}))

# ----- end diag13/dump_fullprec.py -----
