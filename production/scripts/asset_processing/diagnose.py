"""Stage A diagnostics: border detection, pose-sheet segmentation, annotated grids."""
import os, json, sys
import numpy as np, cv2
PNG='/tmp/work/png'; OUT='/app/production/assets/references'
files=sorted(os.listdir(PNG))
def load(f): return cv2.imread(os.path.join(PNG,f))
borders={}
for f in files:
    im=load(f); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); h,w=g.shape
    rm=g.mean(1); rs=g.std(1); cm=g.mean(0); cs=g.std(0)
    def run(vals,stds,rev=False):
        idx=range(len(vals)-1,-1,-1) if rev else range(len(vals)); n=0
        for i in idx:
            if vals[i]<10 and stds[i]<6: n+=1
            else: break
        return n
    borders[f]=dict(w=w,h=h,top=run(rm,rs),bottom=run(rm,rs,True),left=run(cm,cs),right=run(cm,cs,True),
        mean=float(g.mean()))
    print(f,borders[f])
json.dump(borders,open('/tmp/work/borders.json','w'),indent=1)
def grid(im,label):
    h,w=im.shape[:2]; o=im.copy()
    for k in range(1,10):
        x=int(w*k/10); y=int(h*k/10)
        cv2.line(o,(x,0),(x,h),(0,255,255),1); cv2.line(o,(0,y),(w,y),(0,255,255),1)
        cv2.putText(o,f'.{k}',(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,0),1)
        cv2.putText(o,f'.{k}',(2,y-2),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,0),1)
    cv2.putText(o,label,(w//2,h-6),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),2)
    return o
def sheet(names,out,cols=2,tw=900):
    tiles=[]
    for n in names:
        im=load(n+'.png'); h,w=im.shape[:2]; s=tw/w
        tiles.append(grid(cv2.resize(im,(tw,int(h*s)),interpolation=cv2.INTER_AREA),n))
    rows=[]
    for i in range(0,len(tiles),cols):
        r=tiles[i:i+cols]; H=max(t.shape[0] for t in r)
        r=[cv2.copyMakeBorder(t,0,H-t.shape[0],0,0,cv2.BORDER_CONSTANT) for t in r]
        while len(r)<cols: r.append(np.zeros_like(r[0]))
        rows.append(np.hstack(r))
    cv2.imwrite(out,np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,85])
sheet(['17-02-system-awakening','19-frame-012','10-girl-in-tears','12-final-close-up-girl'],OUT+'/grid_A.jpg')
sheet(['16-final-close-up-boy','13-frame-013','15-03-pulled-into-the-void','14-01-reaching-through-the-rift'],OUT+'/grid_B.jpg')
sheet(['09-04-the-red-eyed-entity','22-08-hidden-in-the-shadows','11-the-giant-hand','08-05-burning-castle'],OUT+'/grid_C.jpg')
# ---- chase sheet segmentation
im=load('26-06-samurai-chase-sequence.png'); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
dark=(g<70).astype(np.uint8)
rows=dark.mean(1)
print('row dark fraction (every 20px):',[round(float(rows[y:y+20].mean()),2) for y in range(0,im.shape[0],20)])
ov=im.copy(); ov[dark>0]=(0,0,255)
for k in range(1,10): cv2.line(ov,(0,im.shape[0]*k//10),(im.shape[1],im.shape[0]*k//10),(0,255,255),1)
cv2.imwrite(OUT+'/chase_dark.jpg',ov)
