# Proof of concept: hand+brush writes an Arabic word (right->left); hand image composited with MULTIPLY on the paper.
import numpy as np, subprocess, math, sys
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
PAPER=np.array([250,250,248],np.float32)
hand=Image.open("studio/Motion_Graphics/assets/hand_brush_v2.png").convert("RGB")
a=np.asarray(hand).min(2); ys,xs=np.where(a<235); sel=(xs<200)&(ys>950)&(ys<1200); tip=(int(xs[sel].min()),int(ys[sel][xs[sel].argmin()]))
SC=1.15; hand=hand.resize((int(hand.width*SC),int(hand.height*SC)),Image.LANCZOS); tipS=(tip[0]*SC,tip[1]*SC)
hand_f=np.asarray(hand).astype(np.float32)/255
# text layer (Aref Ruqaa Bold, navy + gold word)
font=ImageFont.truetype("fonts/candidates/ArefRuqaa-Bold.ttf",230,layout_engine=ImageFont.Layout.RAQM)
layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer)
d.text((W-90,640),"رسام",font=font,fill="#0B1F4B",anchor="rs",direction="rtl",language="ar")
wid=d.textlength("رسام",font=font,direction="rtl",language="ar")
d.text((W-90-wid-60,640),"الرشاقة",font=font,fill="#D4A63A",anchor="rs",direction="rtl",language="ar")
arr=np.asarray(layer).astype(np.float32); alpha=arr[...,3:4]/255; rgb=arr[...,:3]
bb=np.where(arr[...,3]>10); x0,x1=int(bb[1].min()),int(bb[1].max()); ymid=(int(bb[0].min())+int(bb[0].max()))//2+25
ease=lambda t:t*t*(3-2*t)
def frame(i):
    t=i/FPS
    if t<0.6: p=0; ent=1-ease(t/0.6)               # hand enters
    elif t<2.9: p=ease((t-0.6)/2.3); ent=0          # writing
    elif t<3.5: p=1; ent=0                          # hold
    else: p=1; ent=0
    ex=ease(min(1,max(0,(t-3.2)/0.6)))              # hand exits
    X=x1-p*(x1-x0); wob=30*math.sin(p*math.pi*9)
    tx,ty=X, ymid+wob
    tx+=ent*500+ex*520; ty+=ent*700+ex*800
    cv=np.broadcast_to(PAPER,(H,W,3)).copy()
    m=np.zeros((H,W,1),np.float32); m[:, int(max(0,X-12)):, :]=1.0
    a_=alpha*m; cv=cv*(1-a_)+rgb*a_
    ox,oy=int(tx-tipS[0]),int(ty-tipS[1])           # hand top-left so that brush tip lands on (tx,ty)
    hh,hw=hand_f.shape[:2]
    X0,Y0=max(0,ox),max(0,oy); X1,Y1=min(W,ox+hw),min(H,oy+hh)
    if X1>X0 and Y1>Y0:
        sub=hand_f[Y0-oy:Y1-oy, X0-ox:X1-ox]; cv[Y0:Y1,X0:X1]=cv[Y0:Y1,X0:X1]*sub     # multiply
    return np.clip(cv,0,255).astype(np.uint8)
N=int(4.0*FPS)
pr=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p","studio/Final_Renders/poc_hand_write.mp4"],stdin=subprocess.PIPE)
for i in range(N): pr.stdin.write(frame(i).tobytes())
pr.stdin.close(); pr.wait(); print("tip in source image:",tip,"| frames:",N)
from PIL import Image as I
import cv2
c=cv2.VideoCapture("studio/Final_Renders/poc_hand_write.mp4"); ims=[]
for f in [10,30,50,75,95,118]:
    c.set(1,f); ok,fr=c.read(); ims.append(I.fromarray(cv2.cvtColor(cv2.resize(fr,(360,640)),cv2.COLOR_BGR2RGB)))
sh=I.new("RGB",(360*6,640)); [sh.paste(im,(i*360,0)) for i,im in enumerate(ims)]; sh.save("studio/Quality_Reports/poc_hand_strip.jpg",quality=85)
