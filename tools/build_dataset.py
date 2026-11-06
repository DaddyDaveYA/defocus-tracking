"""Build the cropped defocus dataset from all sweeps.
Usage: python build_dataset.py <root_with_sweep_folders> <qc.json> <out_dir> [session ...]
Crops are flat-field corrected (frame / smooth background) and saved as 8-bit PNG
where background = 128. Label z_rel = stage z - that sphere's measured focus peak."""
import sys,glob,os,re,json,csv,numpy as np,cv2
sys.path.insert(0,os.path.dirname(__file__))
from qc_helpers import zof,gray,flat
root,qcf,out=sys.argv[1:4]; only=set(sys.argv[4:])
q=json.load(open(qcf))
KEEP={'Sphere7':{'S7A':(1166,810),'S7B':(1608,965)},'Sphere_1':{'S1A':(1297,1021),'S1B':(2213,761)},
      'Sphere_2':{'S2':(810,1329)},'Sphere_3':{'S3':(1187,474)},'Sphere_4':{'S4':(535,1595)},
      'Sphere_5':{'S5':(1054,948)},'Sphere_6':{'S6':(986,997)},
      # 2026-11-06 session. Dropped: center sphere (1016,993) next to a fiber and (1332,64) on the
      # frame edge. S8G/S8H are a close but stable pair (218-226 px apart for the whole sweep).
      'Sphere_8':{'S8A':(345,286),'S8B':(1800,405),'S8C':(1967,627),'S8D':(338,959),
                  'S8E':(912,1559),'S8F':(483,1591),'S8G':(1460,1715),'S8H':(1680,1661)}}
# Magnetic spheres can drift toward each other mid-sweep. S8C slid ~35 px toward S8B between
# the +110 and +120 frames (center distance 278 -> 243 px) and stayed there, so for this pair
# only the frames shot before the move are kept: the 10-step sweep up to +110. The 5-step
# fill-ins were shot afterwards and are dropped too. (Closer pairs drag the radial-profile
# centering in defocus/features.py and wreck the baseline's |z| on those frames.)
ZMAX={'S8B':110,'S8C':110}
SKIP_ODD5={'S8B','S8C'}
SIZE=384; H=SIZE//2
os.makedirs(out,exist_ok=True); rows=[]
for d in sorted(glob.glob(root+'/*/*/')):
    sess=os.path.basename(os.path.normpath(d))
    if sess not in KEEP or (only and sess not in only): continue
    peaks={}
    for sid,(x,y) in KEEP[sess].items():
        s=min(q[sess]['spheres'],key=lambda s:(s['cx']-x)**2+(s['cy']-y)**2); peaks[sid]=s['peak_z']
    pos=dict(KEEP[sess])
    others=[(t['cx'],t['cy']) for t in q[sess]['spheres']]
    for f in sorted(glob.glob(d+'*.tif*'),key=lambda f:abs(zof(f))):  # start at focus, walk outward
        z=zof(f); F=flat(gray(cv2.imread(f,0))); fz=cv2.GaussianBlur(F,(0,0),3)
        for sid in KEEP[sess]:
            if z>ZMAX.get(sid,1e9) or (sid in SKIP_ODD5 and z%10==5): continue
            cx,cy=KEEP[sess][sid]
            for _ in range(3):
                x0,x1=int(max(cx-200,0)),int(min(cx+200,2448)); y0,y1=int(max(cy-200,0)),int(min(cy+200,2048))
                w=np.clip(0.92-fz[y0:y1,x0:x1],0,None)
                yy,xx=np.mgrid[y0:y1,x0:x1]
                # ignore pixels that belong to a neighbouring sphere (closer to its z=0 center
                # than to ours), so a blurred neighbour can't drag the centroid toward it
                x_ref,y_ref=KEEP[sess][sid]; d_own=np.hypot(xx-x_ref,yy-y_ref)
                for ox,oy in others:
                    if np.hypot(ox-x_ref,oy-y_ref)>30: w[np.hypot(xx-ox,yy-oy)<d_own]=0
                if w.sum()==0: break
                cx,cy=(w*xx).sum()/w.sum(),(w*yy).sum()/w.sum()
            X,Y=int(round(cx)),int(round(cy))
            if X-H<0 or Y-H<0 or X+H>F.shape[1] or Y+H>F.shape[0]: print('skip',sid,z); continue
            crop=np.clip(F[Y-H:Y+H,X-H:X+H]*128,0,255).astype(np.uint8)
            os.makedirs(f'{out}/{sid}',exist_ok=True)
            fn=f"{sid}/{sid}_z{z:+d}.png"; cv2.imwrite(f'{out}/{fn}',crop)
            rows.append(dict(file=fn,session=sess,sphere=sid,z_stage=z,focus_offset=round(peaks[sid],1),
                             z_rel=round(z-peaks[sid],1),cx=round(cx,1),cy=round(cy,1),source=os.path.basename(f)))
rows.sort(key=lambda r:(r['sphere'],r['z_stage']))
with open(f'{out}/labels.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows),'crops')
