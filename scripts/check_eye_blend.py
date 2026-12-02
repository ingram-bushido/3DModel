import bpy, pathlib, json, hashlib, array, tempfile, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=pathlib.Path.cwd()
scratch=pathlib.Path(tempfile.gettempdir())/'character-eye-blender'
path=root/'working/character.blend'
def digest(coords):
 buf=array.array('f',[0])*(3*len(coords))
 coords.foreach_get('co',buf)
 return hashlib.sha256(buf.tobytes()).hexdigest()
def state():
 return {o.name:(digest(o.data.vertices),[digest(k.data) for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [],len(o.vertex_groups)) for o in bpy.context.scene.objects if o.type=='MESH'}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'working/diagnostic.glb'),merge_vertices=False)
prior=state()
bpy.ops.wm.open_mainfile(filepath=str(path))
after=state()
name='Incremental_LashRoot_+1'
assert set(prior)==set(after) and [k for k in prior if prior[k]!=after[k]]==[name]
s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
o=bpy.data.objects[name].evaluated_get(dg)
verts=[o.matrix_world@v.co for v in o.data.vertices]
m=o.data
edges=collections.Counter(tuple(sorted(pair)) for p in m.polygons for pair in p.edge_keys)
quads=[list(p.vertices) for p in m.polygons]
strand=[q for q in quads if max(q)>=166]
strand_tree=BVHTree.FromPolygons(verts,strand)
body=bpy.data.objects['b3009adc_9469_426a_a5c4_db407b27e1d3'].evaluated_get(dg)
skin=BVHTree.FromPolygons([body.matrix_world@v.co for v in body.data.vertices],[list(p.vertices) for p in body.data.polygons])
active=[a.evaluated_get(dg) for a in bpy.context.visible_objects if a.type=='MESH']
pts=[a.matrix_world@v.co for a in active for v in a.data.vertices]
summary=dict(vertices=len(verts),quad_count=len(quads),strand_quads=len(strand),body_strand_overlap_pairs=len(strand_tree.overlap(skin)),degenerate_faces=sum(p.area<1e-14 for p in m.polygons),edges_more_than_two=sum(v>2 for v in edges.values()),open_sheet_edges=sum(v==1 for v in edges.values()),active_meshes=[a.name for a in active],extent_mm=[round((max(p[i] for p in pts)-min(p[i] for p in pts))*1000,5) for i in range(3)],rig_bones=[len(a.data.bones) for a in s.objects if a.type=='ARMATURE'],shape_keys=list(o.data.shape_keys.key_blocks.keys()),other_mesh_coordinate_and_shape_key_hashes_match=True)
print('CHECK',summary)
(scratch/'validation.json').write_text(json.dumps(summary))
