"""Build the cropped defocus dataset from all sweeps.
Usage: python build_dataset.py <root_with_sweep_folders> <qc.json> <out_dir>
Crops are flat-field corrected (frame / smooth background) and saved as 8-bit PNG
where background = 128. Label z_rel = stage z - that sphere's measured focus peak."""
import sys,glob,os,re,json,csv,numpy as np,cv2
sys.path.insert(0,os.path.dirname(__file__))
from qc_helpers import zof,gray,flat
root,qcf,out=sys.argv[1:4]
q=json.load(open(qcf))
KEEP={'Sphere7':{'S7A':(1166,810),'S7B':(1608,965)},'Sphere_1':{'S1A':(1297,1021),'S1B':(2213,761)},
      'Sphere_2':{'S2':(810,1329)},'Sphere_3':{'S3':(1187,474)},'Sphere_4':{'S4':(535,1595)},
      'Sphere_5':{'S5':(1054,948)},'Sphere_6':{'S6':(986,997)}}
SIZE=384; H=SIZE//2
os.makedirs(out,exist_ok=True); rows=[]
for d in sorted(glob.glob(root+'/*/*/')):
    sess=d.rstrip('/').split('/')[-1]
    if sess not in KEEP: continue
    peaks={}
    for sid,(x,y) in KEEP[sess].items():
        s=min(q[sess]['spheres'],key=lambda s:(s['cx']-x)**2+(s['cy']-y)**2); peaks[sid]=s['peak_z']
    pos=dict(KEEP[sess])
    for f in sorted(glob.glob(d+'*.tif*'),key=lambda f:abs(zof(f))):  # start at focus, walk outward
        z=zof(f); F=flat(gray(cv2.imread(f,0))); fz=cv2.GaussianBlur(F,(0,0),3)
        for sid in KEEP[sess]:
            cx,cy=KEEP[sess][sid]
            for _ in range(3):
                x0,x1=int(max(cx-200,0)),int(min(cx+200,2448)); y0,y1=int(max(cy-200,0)),int(min(cy+200,2048))
                w=np.clip(0.92-fz[y0:y1,x0:x1],0,None)
                if w.sum()==0: break
                yy,xx=np.mgrid[y0:y1,x0:x1]; cx,cy=(w*xx).sum()/w.sum(),(w*yy).sum()/w.sum()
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
