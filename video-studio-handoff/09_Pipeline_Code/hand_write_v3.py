# v2: brush follows the real stroke path of each letter (skeleton ordering) + measures how much of the written ink the hand covers.
import numpy as np, subprocess, math, sys, json
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize
from scipy.spatial import cKDTree
from scipy.ndimage import label, uniform_filter1d
W,H,FPS=1080,1920,30
HAND=sys.argv[1] if len(sys.argv)>1 else "studio/Motion_Graphics/assets/hand_brush_v2.png"
OUT=sys.argv[2] if len(sys.argv)>2 else "studio/Final_Renders/poc_hand_write_v2.mp4"
SC=float(sys.argv[3]) if len(sys.argv)>3 else 0.8
TXT_Y=int(sys.argv[4]) if len(sys.argv)>4 else 640
PAPER=np.array([250,250,248],np.float32)
hand=Image.open(HAND).convert("RGB"); a=np.asarray(hand).min(2); ys,xs=np.where(a<235)
k=int((xs+ys).argmin()); tip=(int(xs[k]),int(ys[k]))          # tip = upper-left-most visible pixel (pose v3: brush points up-left, hand below)
hand=hand.resize((int(hand.width*SC),int(hand.height*SC)),Image.LANCZOS); tipS=(tip[0]*SC,tip[1]*SC)
hand_f=np.asarray(hand).astype(np.float32)/255; hand_f=np.where(hand_f>0.955,1.0,np.where(hand_f>0.90,0.90+(hand_f-0.90)*(0.10/0.055),hand_f)).astype(np.float32);  # snap near-white (JPEG noise) to pure white so no faint box shows after multiply
hand_cover=(hand_f.min(2)<0.93)          # where the hand is visibly not paper
font=ImageFont.truetype("fonts/candidates/ArefRuqaa-Bold.ttf",175,layout_engine=ImageFont.Layout.RAQM)
layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer)
d.text((W-90,TXT_Y),"رسام",font=font,fill="#0B1F4B",anchor="rs",direction="rtl",language="ar")
wid=d.textlength("رسام",font=font,direction="rtl",language="ar")
d.text((W-90-wid-60,TXT_Y),"الرشاقة",font=font,fill="#D4A63A",anchor="rs",direction="rtl",language="ar")
_bb=np.where(np.asarray(layer)[...,3]>10); _dx=int(W/2-(_bb[1].min()+_bb[1].max())/2); _l2=Image.new("RGBA",(W,H),(0,0,0,0)); _l2.paste(layer,(_dx,0)); layer=_l2
arr=np.asarray(layer).astype(np.float32); alpha=arr[...,3:4]/255; rgb=arr[...,:3]; ink=arr[...,3]>40
yy,xx=np.where(ink); y0,y1,x0,x1=yy.min(),yy.max()+1,xx.min(),xx.max()+1
crop=ink[y0:y1,x0:x1]; sk=skeletonize(crop); sy,sx=np.where(sk); pts=np.stack([sx,sy],1)
lab,n=label(sk,structure=np.ones((3,3))); comps=sorted(range(1,n+1),key=lambda c:-pts[lab[sy,sx]==c][:,0].max())
order=[]
for c in comps:                                       # components right -> left, greedy walk inside each
    P=pts[lab[sy,sx]==c]
    if len(P)<12: continue
    left=list(range(len(P))); cur=int(P[:,0].argmax()); seq=[]
    while True:
        seq.append(cur); left.remove(cur)
        if not left: break
        dd=np.hypot(*(P[left]-P[cur]).T); cur=left[int(dd.argmin())]
    order+= [P[i] for i in seq]
order=np.array(order); N=len(order)
tree=cKDTree(order); iy,ix=np.where(crop); _,near=tree.query(np.stack([ix,iy],1)); T=np.full(crop.shape,N+1,np.int32); T[iy,ix]=near
path=uniform_filter1d(order.astype(np.float32),size=9,axis=0)+np.array([x0,y0],np.float32)
ease=lambda t:t*t*(3-2*t)
T0,T1,T2,T3=0.6,3.6,3.9,4.6                          # enter, write, hold, exit
tl=np.zeros((H,W),np.int32)+N+1; tl[y0:y1,x0:x1]=T
def frame(i):
    t=i/FPS
    ent=1-ease(min(1,t/T0)); ex=ease(min(1,max(0,(t-T2)/(T3-T2)))); p=ease(min(1,max(0,(t-T0)/(T1-T0))))
    k=min(N-1,int(p*N)); tx,ty=path[k]; tx+=ent*520+ex*560; ty+=ent*760+ex*860
    reveal=(tl<=k)[...,None]; cv=np.broadcast_to(PAPER,(H,W,3)).copy(); a_=alpha*reveal; cv=cv*(1-a_)+rgb*a_
    ox,oy=int(tx-tipS[0]),int(ty-tipS[1]); hh,hw=hand_f.shape[:2]
    X0,Y0,X1,Y1=max(0,ox),max(0,oy),min(W,ox+hw),min(H,oy+hh); cov=0.0
    if X1>X0 and Y1>Y0:
        sub=hand_f[Y0-oy:Y1-oy,X0-ox:X1-ox]; cv[Y0:Y1,X0:X1]*=sub
        hc=hand_cover[Y0-oy:Y1-oy,X0-ox:X1-ox]; r=(reveal[...,0]&ink)[Y0:Y1,X0:X1]; tot=(reveal[...,0]&ink).sum()
        cov=float((r&hc).sum()/max(1,tot))
    return np.clip(cv,0,255).astype(np.uint8),cov
pr=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",OUT],stdin=subprocess.PIPE)
covs=[]
for i in range(int(5.0*FPS)):
    f,c=frame(i); pr.stdin.write(f.tobytes()); covs.append(c)
pr.stdin.close(); pr.wait()
w=[c for i,c in enumerate(covs) if T0*FPS<i<T1*FPS]
print(json.dumps({"skeleton_points":N,"hand_covers_written_ink_%_avg":round(100*np.mean(w),1),"max_%":round(100*np.max(w),1),"scale":SC,"text_y":TXT_Y}))
