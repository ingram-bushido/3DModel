"""Resolve actual projected triangle contact for an exterior sheet on its support."""
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix, eye, vstack, hstack
from scipy.optimize import linprog

pack=Path(sys.argv[1])
sys.path.append(str(pack.parent/'geometry-deps'))
import shapely
data=np.load(pack)
v,f,b,g=[data[k] for k in ('v','f','b','g')]
def triangles(vertices,faces):
    tri=vertices[faces]
    mat=np.concatenate((tri[:,:,:2],np.ones((*tri.shape[:2],1))),axis=2)
    ok=np.abs(np.linalg.det(mat))>1e-7
    return faces[ok],shapely.polygons(tri[ok,:,:2]),np.linalg.inv(mat[ok])
f,p,inv=triangles(v,f)
g,q,jinv=triangles(b,g)
a,z=shapely.STRtree(q).query(p,predicate='intersects')
keep=(v[f[a],2].min(1)<b[g[z],2].max(1)+.03)
a,z=a[keep],z[keep]
patch=shapely.intersection(p[a],q[z])
xy,owners=shapely.get_coordinates(patch,return_index=True)
h=np.column_stack([xy,np.ones(len(xy))])
va=np.einsum('ij,ijk->ik',h,inv[a[owners]]);vb=np.einsum('ij,ijk->ik',h,jinv[z[owners]])
ids=f[a[owners]]
need=np.einsum('ij,ij->i',b[g[z[owners]],2],vb)-np.einsum('ij,ij->i',v[ids,2],va)+.03
positive=need>0
ids,need,va=ids[positive],need[positive],va[positive]
delta=np.zeros(len(v))
if len(need):
    constraints=coo_matrix((va.ravel(),(np.repeat(np.arange(len(ids)),3),ids.ravel())),shape=(len(ids),len(v))).tocsr()
    # A narrow smooth falloff around the contact avoids introducing a spike.
    edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    e=len(edges)
    diff=coo_matrix((np.tile([1.,-1.],e),(np.repeat(np.arange(e),2),edges.ravel())),shape=(e,len(v))).tocsr()
    A=vstack([hstack([-constraints,coo_matrix((len(ids),e))]),hstack([diff,-eye(e)]),hstack([-diff,-eye(e)])])
    result=linprog(np.r_[np.ones(len(v)),np.full(e,1.5)],A_ub=A,b_ub=np.r_[-need,np.zeros(2*e)],bounds=(0,None),method='highs')
    if not result.success:raise ValueError(result.message)
    delta=result.x[:len(v)]
    assert delta.max()<4,delta.max()
np.save(pack.with_suffix('.npy'),delta)
print(pack.stem,'clearance correction in native px',delta.max(),flush=True)

