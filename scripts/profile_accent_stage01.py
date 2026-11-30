'''Independent side-facing accent test, using actual projected triangles. No production replacement.
Usage: python profile_accent_stage01.py INPUT_ROOT INDEPENDENT_GLB JOINT_GLB OUTPUT_DIR
'''
from pathlib import Path
import sys
args=sys.argv[:];p=Path(__file__).with_name('joint_lash_stage01.py');s=p.read_text();sys.argv=[str(p),args[1],args[2],args[4]];exec(compile(s[:s.index('# Instead of a one-view')],str(p),'exec'));sys.argv=args
rr=Path(args[3]).read_bytes();assert sha(rr)=='762ed184ce267ef7fc2ebeaa9eed07c4c46416120ecc94b064f169a34a5558fa';jointsha=sha(rr);nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);binbuf=rr[28+nn:];bb=bytearray(binbuf);prior=loadparts();prevtex={m:texture(m) for m in set(p[2] for p in prior)};h=copy.deepcopy(g)
original_parts=prior
s=ind[ind.index('def bary('):ind.index('# Native reference pigment')];s=s.replace('float(x+12)','float(x+1.0)');exec(s)
traces=[('temporal_wing',[[1364,417.4,418.2],[1368,417,419.6],[1373,416.3,421],[1378,415.4,422],[1382,414.5,422.2]]),('nasal_accent',[[1403,412.2,415.2],[1406,413.2,421.6],[1409,414.5,428.8],[1411,416.6,432.5],[1413,418.5,424.5],[1415,420.2,420.8]])]
exec(src[src.index('def add(a,typ,target):'):src.index('for i in range(7,11):')]);m=len(h['materials']);h['materials'].append(dict(name='Independent side-facing accent',doubleSided=False,pbrMetallicRoughness=dict(baseColorFactor=[44/255,14/255,12/255,1],metallicFactor=0,roughnessFactor=1),extensions={'KHR_materials_unlit':{}}));stats=[]
for sign in [-1,1]:
 for name,t in traces:
  try:v,f,uv,no,Q,a=strip(np.array(t),sign,True,.10)
  except AssertionError as e:stats.append(dict(sign=sign,kind=name,status='infeasible',reason=str(e)));continue
  a.update(sign=sign,kind=name,status='constructed',front_lateral_range=rawcoords(v,sign)[:,0].tolist(),trace=t);stats.append(a);pr=dict(attributes=dict(POSITION=add(v,'VEC3',34962),NORMAL=add(no,'VEC3',34962),TEXCOORD_0=add(uv,'VEC2',34962)),indices=add(f.ravel(),'SCALAR',34963),material=m);idx=len(h['meshes']);h['meshes'].append(dict(name=f'{name}_{sign}',primitives=[pr],extras=dict(quad_indices=Q.tolist(),intentional_sheet=True)));h['nodes'].append(dict(mesh=idx,name=f'{name}_{sign}'));h['scenes'][0]['nodes'].append(len(h['nodes'])-1)
print('BUILD',[(a['sign'],a['kind'],a['status'],a.get('max_clearance_px')) for a in stats],flush=True)
bb.extend(b'\0'*((-len(bb))%4));h['buffers'][0]['byteLength']=len(bb);jj=json.dumps(h,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);rr=struct.pack('<4sII I4s',b'glTF',2,12+8+len(jj)+8+len(bb),len(jj),b'JSON')+jj+struct.pack('<I4s',len(bb),b'BIN\0')+bb
(out/'diagnostic.glb').write_bytes(rr);rr=(out/'diagnostic.glb').read_bytes();nn=struct.unpack_from('<I',rr,12)[0];g=json.loads(rr[20:20+nn]);oldbin=binbuf;binbuf=rr[28+nn:];assert binbuf[:len(oldbin)]==oldbin;candidate=loadparts();assert all(all(np.array_equal(x[i],y[i]) for i in [0,1,3,4]) for x,y in zip(prior,candidate));newtex={m:texture(m) for m in set(p[2] for p in candidate)}
def native_culled(ps,tex,sign,side):
 # Respect actual triangle orientation for the intentionally one-sided new sheets.
 q=[]
 for i,(v,f,m,uv,no) in enumerate(ps):
  if i>=11:
   n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);f=f[n[:,1]*sign>0] if side else f[n[:,0]>0]
  q.append((v,f,m,uv,no))
 return native(q,tex,sign,side)
metrics=[]
for sign in [-1,1]:
 for side in [False,True]:
  mask=([sm,slm] if side else [flm,fm])[int(sign>0)];eye=(side_eye if side else front_eye)[int(sign>0)]
  for label,ps,tex in [('before',prior,prevtex),('after',candidate,newtex)]:
   ids,rgb=native_culled(ps,tex,sign,side);r,c,b=rgb.transpose(2,0,1).astype(float);dark=(r<135)&(c<70)&(b<70)&(r>b*1.18);metrics.append(dict(sign=sign,side=side,mesh=label,eye_overlap=int((eye&np.isin(ids,[3,4,5,6])).sum()),lash_over_eye=int((eye&(ids>=7)).sum()),dark_iou=float((dark&mask).sum()/max(1,(dark|mask).sum())),accent_pixels=int((ids>=11).sum()),accent_outside_reference=int(((ids>=11)&~mask).sum())))
print('METRICS',metrics,flush=True)
validation=(scripts/'curvature_stage01.py').read_text();exec(validation[validation.index('from shapely.strtree import STRtree\n@njit'):validation.index('static=[]\nfor lid,sc,ir')]);contacts=[]
for i in range(11,len(candidate)):
 A=candidate[i][0][candidate[i][1]];lo=A.min((0,1));hi=A.max((0,1));D=np.concatenate([v[f] for v,f,*_ in candidate[:i]]);D=D[np.all(D.max(1)>=lo-1e-8,axis=1)&np.all(D.min(1)<=hi+1e-8,axis=1)];contacts.append(dict(i=i,base=audit(A,D),self=audit(A,A,True),degenerate=int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-12).sum())))
print('CONTACT',contacts,flush=True)
rendersrc=(scripts/'refine_lash_render.py').read_text();exec(rendersrc[rendersrc.index('def cropview'):rendersrc.index("font='/usr/share/fonts")]);rrs=rendersrc[rendersrc.index("font='/usr/share/fonts"):rendersrc.index('log=Path(')];rrs=rrs.replace('Independent lash / sharper liner diagnostic','One-sided profile accent test').replace('UNAPPROVED | Eye occlusion remains. No rig/morph or engine integration.','UNAPPROVED | Side accent only. No rig/morph or engine integration.');exec(rrs)
report=dict(status='unapproved side-facing independent accent diagnostic',input_sha256=jointsha,source_sha256=sha(source),output_sha256=sha(rr),original_parts_exact=True,original_buffer_prefix_exact=True,stats=stats,native_metrics=metrics,contacts=contacts,comparison_sha256=sha((out/'comparison.png').read_bytes()),limitations=['Only temporal wings feasible under bounded local clearance; nasal accent infeasible.','No front-projection fit imposed on side-facing accent; front conflict measured after build.','Four native mask views and five crop renders, no full 48-view or dynamic/UE5.']);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',report['output_sha256'],flush=True)
