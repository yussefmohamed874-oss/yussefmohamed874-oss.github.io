# Hand+brush draws an illustration: phase 1 = outline follows the real line path (skeleton), phase 2 = colour sweep with a zig-zag hand.
import numpy as np, subprocess, math, sys, json, cv2
from PIL import Image
from skimage.morphology import skeletonize
from scipy.ndimage import label, gaussian_filter1d
LINE,COLOR,OUT=sys.argv[1],sys.argv[2],sys.argv[3]; SC=0.85; W,H,FPS=1080,1920,30; PAPER=np.array([214,235,250],np.float32)   # brand background #D6EBFA
hand=Image.open("studio/Motion_Graphics/assets/hand_brush_v3_fade.png").convert("RGB"); a=np.asarray(hand).min(2); ys,xs=np.where(a<235); k=int((xs+ys).argmin()); tip=(int(xs[k]),int(ys[k]))
hand=hand.resize((int(hand.width*SC),int(hand.height*SC)),Image.LANCZOS); tipS=(tip[0]*SC,tip[1]*SC)
hf=np.asarray(hand).astype(np.float32)/255; hf=np.where(hf>0.955,1.0,np.where(hf>0.90,0.90+(hf-0.90)*(0.10/0.055),hf)).astype(np.float32)
def place(png,cy):
    im=Image.open(png).convert("RGBA"); L=Image.new("RGBA",(W,H),(0,0,0,0)); L.paste(im,((W-im.width)//2,cy),im); return np.asarray(L).astype(np.float32)
LY=520; line=place(LINE,LY); col=place(COLOR,LY); la=line[...,3]/255; ca=col[...,3:4]/255; crgb=col[...,:3]; lrgb=line[...,:3]
ink=line[...,3]>40; yy,xx=np.where(ink|(col[...,3]>40)); y0,y1,x0,x1=yy.min(),yy.max()+1,xx.min(),xx.max()+1
crop=ink[y0:y1,x0:x1]; sk=skeletonize(crop); sy,sx=np.where(sk); pts=np.stack([sx,sy],1)
lab,n=label(sk,structure=np.ones((3,3))); comps=sorted(range(1,n+1),key=lambda c:-(lab==c).sum())
path=[];lift=[]
for c in comps:
    P=pts[lab[sy,sx]==c]
    if len(P)<15: continue
    left=list(range(len(P))); cur=int(P[:,1].argmin()); seq=[]                # start each piece from its top-most point
    while True:
        seq.append(cur); left.remove(cur)
        if not left: break
        dd=np.hypot(*(P[left]-P[cur]).T); cur=left[int(dd.argmin())]
    seq=[P[i] for i in seq]
    if path:
        a0,b0=np.array(path[-1]),np.array(seq[0])
        for t in np.linspace(0,1,8)[1:-1]: path.append(a0+(b0-a0)*t); lift.append(True)
    path+=seq; lift+=[False]*len(seq)
path=gaussian_filter1d(np.array(path,np.float32),2.0,axis=0)+np.array([x0,y0],np.float32); lift=np.array(lift); N=len(path)
ease=lambda t:t*t*(3-2*t)
T0=0.5; T1=T0+2.4; T2=T1+1.1; T3=T2+0.35; T4=T3+0.5; TOTAL=T4+0.4
stamp=np.zeros((H,W),np.uint8); done=0
def frame(i):
    global done
    t=i/FPS; ent=1-ease(min(1,t/0.45)); ex=ease(min(1,max(0,(t-T3)/(T4-T3))))
    p1=min(1,max(0,(t-T0)/(T1-T0))); p2=min(1,max(0,(t-T1)/(T2-T1)))
    if t<T1:
        kx=min(N-1,int(p1*(N-1)))
        while done<=kx:
            if not lift[done]: cv2.circle(stamp,(int(path[done][0]),int(path[done][1])),13,255,-1)
            done+=1
        tx,ty=path[kx]
    else:
        fy=y0-30+p2*(y1-y0+60); tx=(x0+x1)/2+(x1-x0)*0.52*math.sin(p2*math.pi*2*5)*(1 if p2<1 else 0); ty=min(fy,y1)
    lm=(cv2.GaussianBlur(stamp,(0,0),1.0).astype(np.float32)/255)*(la>0.02)
    yy_=np.arange(H)[:,None]; sweep=np.clip(((y0-30+p2*(y1-y0+60))-yy_)/60.0+0.5,0,1)*(p2>0) if t>=T1 else np.zeros((H,1),np.float32)
    cv=np.broadcast_to(PAPER,(H,W,3)).copy(); a_=ca*sweep[...,None]; cv=cv*(1-a_)+crgb*a_
    a2=(la*lm)[...,None]; cv=cv*(1-a2)+lrgb*a2
    tx+=ent*430+ex*480; ty+=ent*520+ex*620+math.sin(t*2.2)*4
    ox,oy=int(tx-tipS[0]),int(ty-tipS[1]); hh,hw=hf.shape[:2]; X0,Y0,X1,Y1=max(0,ox),max(0,oy),min(W,ox+hw),min(H,oy+hh)
    if X1>X0 and Y1>Y0: cv[Y0:Y1,X0:X1]*=hf[Y0-oy:Y1-oy,X0-ox:X1-ox]
    return np.clip(cv,0,255).astype(np.uint8)
pr=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
for i in range(int(TOTAL*FPS)): pr.stdin.write(frame(i).tobytes())
pr.stdin.close(); pr.wait(); print(json.dumps({"seconds":round(TOTAL,2),"skeleton_points":int(N)}))
