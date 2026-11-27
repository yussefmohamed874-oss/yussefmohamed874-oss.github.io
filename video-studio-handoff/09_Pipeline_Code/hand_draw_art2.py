# v2: draws a generated illustration (white background) on the brand paper: outline follows the real line path, then colour sweep.
import numpy as np, subprocess, math, sys, json, cv2
from PIL import Image
from skimage.morphology import skeletonize
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
ART,OUT,HANDF=sys.argv[1],sys.argv[2],sys.argv[3]; ART_W=int(sys.argv[4]) if len(sys.argv)>4 else 900; DRAW_S=float(sys.argv[5]) if len(sys.argv)>5 else 5.0
SC=0.85; W,H,FPS=1080,1920,30; PAPER=np.array([214,235,250],np.float32)
hand=Image.open(HANDF).convert("RGB"); a=np.asarray(hand).min(2); ys,xs=np.where(a<235); k=int((xs+ys).argmin()); tip=(int(xs[k]),int(ys[k]))
hand=hand.resize((int(hand.width*SC),int(hand.height*SC)),Image.LANCZOS); tipS=(tip[0]*SC,tip[1]*SC)
hf=np.asarray(hand).astype(np.float32)/255; hf=np.where(hf>0.955,1.0,np.where(hf>0.90,0.90+(hf-0.90)*(0.10/0.055),hf)).astype(np.float32)
art=cv2.imread(ART)[...,::-1]; nz=np.where(art.min(2)<225); y0a,y1a,x0a,x1a=nz[0].min(),nz[0].max()+1,nz[1].min(),nz[1].max()+1
art=art[y0a:y1a,x0a:x1a]; sc=ART_W/art.shape[1]; art=cv2.resize(art,(ART_W,int(art.shape[0]*sc)),interpolation=cv2.INTER_AREA)
art=np.where(art.min(2,keepdims=True)>238,255,art).astype(np.uint8)                        # snap near-white to pure white (no JPEG halo)
CY=900; ah,aw=art.shape[:2]; ox0=(W-aw)//2; oy0=CY-ah//2
canvas_art=np.full((H,W,3),255,np.uint8); canvas_art[oy0:oy0+ah,ox0:ox0+aw]=art
artf=canvas_art.astype(np.float32)/255; shade=PAPER/255*artf                              # art multiplied onto the paper
dark=(canvas_art.max(2)<95); dk=cv2.GaussianBlur(dark.astype(np.float32),(0,0),0.8)
sk=skeletonize(dark); sy,sx=np.where(sk); P=np.stack([sx,sy],1).astype(np.float32); n=len(P)
tree=cKDTree(P); vis=np.zeros(n,bool); cur=int(P[:,1].argmin()); order=[cur]; lift=[False]; vis[cur]=True
for _ in range(n-1):
    kq=16
    while True:
        d,idx=tree.query(P[cur],k=min(kq,n)); idx=np.atleast_1d(idx); un=idx[~vis[idx]]
        if len(un): nxt=int(un[0]); dist=float(np.hypot(*(P[nxt]-P[cur]))); break
        if kq>=n: nxt=None; break
        kq*=4
    if nxt is None: break
    order.append(nxt); lift.append(dist>14); vis[nxt]=True; cur=nxt
path=P[order]; lift=np.array(lift); path=gaussian_filter1d(path,1.5,axis=0); N=len(path)
ys_,xs_=np.where(canvas_art.min(2)<235); ay0,ay1,ax0,ax1=ys_.min(),ys_.max(),xs_.min(),xs_.max()
ease=lambda t:t*t*(3-2*t)
T0=0.5; T1=T0+DRAW_S; T2=T1+2.0; T3=T2+0.4; T4=T3+0.5; TOTAL=T4+0.4
stamp=np.zeros((H,W),np.uint8); done=0
def frame(i):
    global done
    t=i/FPS; ent=1-ease(min(1,t/0.45)); ex=ease(min(1,max(0,(t-T3)/(T4-T3)))); p1=min(1,max(0,(t-T0)/(T1-T0))); p2=min(1,max(0,(t-T1)/(T2-T1)))
    if t<T1:
        kx=min(N-1,int(ease(p1)*0.4*N+p1*0.6*N)) if N>1 else 0
        while done<=kx:
            if not lift[done]: cv2.circle(stamp,(int(path[done][0]),int(path[done][1])),12,255,-1)
            done+=1
        tx,ty=path[min(kx,N-1)]
    else:
        fy=ay0-40+p2*(ay1-ay0+80); tx=(ax0+ax1)/2+(ax1-ax0)*0.5*math.sin(p2*math.pi*2*6)*(1 if p2<1 else 0); ty=min(fy,ay1)
    m1=(cv2.GaussianBlur(stamp,(0,0),1.0).astype(np.float32)/255)*dk
    yy_=np.arange(H)[:,None]; sweep=(np.clip(((ay0-40+p2*(ay1-ay0+80))-yy_)/70.0+0.5,0,1)*(1 if t>=T1 else 0)).astype(np.float32)
    mm=np.maximum(m1,np.broadcast_to(sweep,(H,W)))[...,None]
    cv=PAPER*(1-mm)+(shade*255)*mm
    tx+=ent*430+ex*480; ty+=ent*520+ex*620+math.sin(t*2.2)*4
    ox,oy=int(tx-tipS[0]),int(ty-tipS[1]); hh,hw=hf.shape[:2]; X0,Y0,X1,Y1=max(0,ox),max(0,oy),min(W,ox+hw),min(H,oy+hh)
    if X1>X0 and Y1>Y0: cv[Y0:Y1,X0:X1]*=hf[Y0-oy:Y1-oy,X0-ox:X1-ox]
    return np.clip(cv,0,255).astype(np.uint8)
pr=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
for i in range(int(TOTAL*FPS)): pr.stdin.write(frame(i).tobytes())
pr.stdin.close(); pr.wait(); print(json.dumps({"seconds":round(TOTAL,2),"skeleton_points":int(n),"path_points":int(N),"lifts":int(lift.sum())}))
