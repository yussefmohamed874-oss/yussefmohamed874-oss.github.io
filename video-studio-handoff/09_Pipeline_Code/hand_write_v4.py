# v4: two writing styles. A = soft reveal front + small zig-zag (like the reference). B = brush stamps along stroke path.
import numpy as np, subprocess, math, sys, json, cv2
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize
from scipy.ndimage import label, uniform_filter1d, gaussian_filter1d
MODE=sys.argv[1]; OUT=sys.argv[2]; SC=float(sys.argv[3]); WRITE_S=float(sys.argv[4])
W,H,FPS=1080,1920,30; PAPER=np.array([214,235,250],np.float32)   # brand background #D6EBFA
HANDF=sys.argv[5] if len(sys.argv)>5 else "studio/Motion_Graphics/assets/hand_brush_v3_fade.png"
hand=Image.open(HANDF).convert("RGB"); a=np.asarray(hand).min(2); ys,xs=np.where(a<235)
k=int((xs+ys).argmin()); tip=(int(xs[k]),int(ys[k]))
hand=hand.resize((int(hand.width*SC),int(hand.height*SC)),Image.LANCZOS); tipS=(tip[0]*SC,tip[1]*SC)
hf=np.asarray(hand).astype(np.float32)/255; hf=np.where(hf>0.955,1.0,np.where(hf>0.90,0.90+(hf-0.90)*(0.10/0.055),hf)).astype(np.float32)
hand_cover=(hf.min(2)<0.93)
font=ImageFont.truetype("fonts/candidates/ArefRuqaa-Bold.ttf",185,layout_engine=ImageFont.Layout.RAQM)
layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer); SW=4          # SW = faux-bold stroke so it looks like a thick marker
d.text((W-110,700),"رسام",font=font,fill="#0B1F4B",anchor="rs",direction="rtl",language="ar",stroke_width=SW,stroke_fill="#0B1F4B")
wid=d.textlength("رسام",font=font,direction="rtl",language="ar")
d.text((W-110-wid-70,700),"الرشاقة",font=font,fill="#D4A63A",anchor="rs",direction="rtl",language="ar",stroke_width=SW,stroke_fill="#D4A63A")
bb=np.where(np.asarray(layer)[...,3]>10); dx=int(W/2-(bb[1].min()+bb[1].max())/2); l2=Image.new("RGBA",(W,H),(0,0,0,0)); l2.paste(layer,(dx,0)); layer=l2
arr=np.asarray(layer).astype(np.float32); alpha=arr[...,3:4]/255; rgb=arr[...,:3]; ink=arr[...,3]>40
yy,xx=np.where(ink); y0,y1,x0,x1=yy.min(),yy.max()+1,xx.min(),xx.max()+1; ymid=(y0+y1)//2
ease=lambda t:t*t*(3-2*t)
T_ENTER,T_PAUSE=0.45,0.15; T_W0=T_ENTER+T_PAUSE; T_W1=T_W0+WRITE_S; T_EX0=T_W1+0.35; T_EX1=T_EX0+0.5; TOTAL=T_EX1+0.4
if MODE=="B":
    crop=ink[y0:y1,x0:x1]; sk=skeletonize(crop); sy,sx=np.where(sk); pts=np.stack([sx,sy],1)
    lab,n=label(sk,structure=np.ones((3,3))); comps=sorted(range(1,n+1),key=lambda c:-pts[lab[sy,sx]==c][:,0].max())
    path=[];lift=[]
    for c in comps:
        P=pts[lab[sy,sx]==c]
        if len(P)<12: continue
        left=list(range(len(P))); cur=int(P[:,0].argmax()); seq=[]
        while True:
            seq.append(cur); left.remove(cur)
            if not left: break
            dd=np.hypot(*(P[left]-P[cur]).T); cur=left[int(dd.argmin())]
        seq=[P[i] for i in seq]
        if path:                                        # pen lift: travel fast without ink
            a0,b0=np.array(path[-1]),np.array(seq[0])
            for t in np.linspace(0,1,10)[1:-1]: path.append(a0+(b0-a0)*t); lift.append(True)
        path+=seq; lift+=[False]*len(seq)
    path=np.array(path,np.float32); path=gaussian_filter1d(path,2.0,axis=0)+np.array([x0,y0],np.float32); lift=np.array(lift)
    seg=np.r_[0,np.cumsum(np.hypot(*np.diff(path,axis=0).T))]; N=len(path)
    stamp=np.zeros((H,W),np.uint8); done=0
def tip_and_reveal(p,t):
    global stamp,done
    if MODE=="A":
        X=x1+30-p*(x1-x0+60); zig=ymid-5+75*math.sin(p*math.pi*2*4.5)*(1 if p<1 else 0)
        yy_=np.arange(H)[:,None]; xs_=np.arange(W)[None,:]; edge=np.clip((xs_-X)/45.0+0.5,0,1)   # soft vertical front
        return (X,zig),(edge[...,None]*np.ones((H,1,1),np.float32)*(p>0))
    kx=min(N-1,int(p*(N-1)))
    while done<=kx:
        if not lift[done]: cv2.circle(stamp,(int(path[done][0]),int(path[done][1])),19,255,-1)
        done+=1
    m=cv2.GaussianBlur(stamp,(0,0),1.2).astype(np.float32)/255
    return tuple(path[kx]),(m*(ink|(cv2.dilate(ink.astype(np.uint8),np.ones((3,3)))>0))).astype(np.float32)[...,None]
def frame(i):
    t=i/FPS; ent=1-ease(min(1,t/T_ENTER)); ex=ease(min(1,max(0,(t-T_EX0)/(T_EX1-T_EX0)))); p=min(1,max(0,(t-T_W0)/WRITE_S)); p=ease(p)*0.5+p*0.5   # mostly linear: constant writing speed
    (tx,ty),rev=tip_and_reveal(p,t)
    ox_=tx+ent*430+ex*480; oy_=ty+ent*520+ex*620+(math.sin(t*2.2)*4)         # tiny hand sway while writing
    cv=np.broadcast_to(PAPER,(H,W,3)).copy(); a_=alpha*rev; cv=cv*(1-a_)+rgb*a_
    ox,oy=int(ox_-tipS[0]),int(oy_-tipS[1]); hh,hw=hf.shape[:2]
    X0,Y0,X1,Y1=max(0,ox),max(0,oy),min(W,ox+hw),min(H,oy+hh); cov=0.0
    if X1>X0 and Y1>Y0:
        cv[Y0:Y1,X0:X1]*=hf[Y0-oy:Y1-oy,X0-ox:X1-ox]
        r=((rev[...,0]>0.5)&ink); tot=r.sum(); hc=hand_cover[Y0-oy:Y1-oy,X0-ox:X1-ox]; cov=float((r[Y0:Y1,X0:X1]&hc).sum()/max(1,tot))
    return np.clip(cv,0,255).astype(np.uint8),cov
pr=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
covs=[]
for i in range(int(TOTAL*FPS)):
    f,c=frame(i); pr.stdin.write(f.tobytes()); covs.append(c)
pr.stdin.close(); pr.wait()
w=[c for i,c in enumerate(covs) if T_W0*FPS<i<T_W1*FPS]
print(json.dumps({"mode":MODE,"seconds":round(TOTAL,2),"write_s":WRITE_S,"hand_cover_avg_%":round(100*np.mean(w),1),"max_%":round(100*np.max(w),1),"scale":SC}))
