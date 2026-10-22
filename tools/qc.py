import sys,glob,re,os,json,numpy as np,cv2
from scipy import ndimage as nd
def zof(b):
    b=os.path.basename(b)
    if 'zero' in b: return 0
    m=re.match(r'z_(plus|minus)_(\d+)',b); return (1 if m[1]=='plus' else -1)*int(m[2])
def gray(a):
    ph=[a[i::2,j::2].mean() for i in (0,1) for j in (0,1)]
    return cv2.cvtColor(a,cv2.COLOR_BayerBG2GRAY) if min(ph)<0.95*max(ph) else a
def flat(g):
    small=cv2.resize(g,(g.shape[1]//8,g.shape[0]//8),interpolation=cv2.INTER_AREA)
    bg=cv2.resize(cv2.medianBlur(small,61),(g.shape[1],g.shape[0]),interpolation=cv2.INTER_LINEAR).astype(np.float32)
    return g.astype(np.float32)/np.maximum(bg,1)
out={}
for d in sorted(glob.glob(sys.argv[1]+'/*/*/')):
    name=d.rstrip('/').split('/')[-1]
    files=sorted(glob.glob(d+'*.tif*'),key=zof)
    F={zof(f):flat(gray(cv2.imread(f,0))) for f in files}
    f0=cv2.GaussianBlur(F[0],(0,0),3)
    lab,n=nd.label(f0<0.8)
    sph=[]
    for i in range(1,n+1):
        m=lab==i; area=m.sum()
        if area<3000: continue
        ys,xs=np.nonzero(m); cy,cx=ys.mean(),xs.mean()
        w,h=np.ptp(xs)+1,np.ptp(ys)+1; fill=area/(np.pi*w*h/4)
        edge=min(cx,cy,2448-cx,2048-cy)
        sph.append(dict(cx=float(cx),cy=float(cy),dia=float((w+h)/2),fill=float(fill),edge=float(edge)))
    res=[]
    for s in sph:
        cx,cy=s['cx'],s['cy']; curve=[]
        for z in sorted(F):
            fz=cv2.GaussianBlur(F[z],(0,0),3); 
            for _ in range(3):
                x0,x1=int(max(cx-200,0)),int(min(cx+200,2448)); y0,y1=int(max(cy-200,0)),int(min(cy+200,2048))
                w=np.clip(0.92-fz[y0:y1,x0:x1],0,None)
                if w.sum()==0: break
                yy,xx=np.mgrid[y0:y1,x0:x1]; cx,cy=(w*xx).sum()/w.sum(),(w*yy).sum()/w.sum()
            r=110; c=F[z][int(max(cy-r,0)):int(cy+r),int(max(cx-r,0)):int(cx+r)]
            c=cv2.resize(c,(c.shape[1]//2,c.shape[0]//2),interpolation=cv2.INTER_AREA)
            g=np.hypot(cv2.Sobel(c,cv2.CV_32F,1,0),cv2.Sobel(c,cv2.CV_32F,0,1))
            curve.append((z,float((g**2).mean()),float(cx),float(cy)))
        zs=np.array([c[0] for c in curve]); t=np.array([c[1] for c in curve])
        k=int(t.argmax()); 
        if 0<k<len(t)-1:
            p=np.polyfit(zs[k-1:k+2],t[k-1:k+2],2); zpk=-p[1]/(2*p[0])
        else: zpk=float(zs[k])
        xs=[c[2] for c in curve]; ys=[c[3] for c in curve]
        res.append(dict(**s,peak_z=float(zpk),peak_frame=int(zs[k]),drift_x=float(np.ptp(xs)),drift_y=float(np.ptp(ys)),curve=[(int(a),round(b,5)) for a,b,_,_ in curve]))
    out[name]=dict(zmin=min(F),zmax=max(F),n=len(F),spheres=res)
    print(name,'n',len(F),'z',min(F),max(F))
    for r in res: print('   (%d,%d) dia %.0f fill %.2f edge %.0f | peak %.1f (frame %d) drift %.0f,%.0f'%(r['cx'],r['cy'],r['dia'],r['fill'],r['edge'],r['peak_z'],r['peak_frame'],r['drift_x'],r['drift_y']))
json.dump(out,open(sys.argv[2],'w'))
