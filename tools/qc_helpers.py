import os,re,numpy as np,cv2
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
