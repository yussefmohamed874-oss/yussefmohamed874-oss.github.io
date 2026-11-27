# Closing card: doctor photo (circle, gold ring) + plaque with emblem, "د. يوسف المصري" and "رسام الرشاقة". No address, no phones.
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np
em=Image.open("studio/Motion_Graphics/assets/clinic_emblem.png").convert("RGBA")
PW,PH,S=900,330,3
g=np.zeros((PH*S,PW*S,3),np.uint8); yy=np.linspace(0,1,PH*S)[:,None]; xx=np.linspace(0,1,PW*S)[None,:]
c0=np.array([8,20,44]);c1=np.array([14,58,74]); t=(0.65*xx+0.35*yy)[...,None]; g=(c0*(1-t)+c1*t).astype(np.uint8)
plaque=Image.fromarray(g).convert("RGBA"); mask=Image.new("L",plaque.size,0); ImageDraw.Draw(mask).rounded_rectangle((0,0,PW*S-1,PH*S-1),radius=44*S,fill=255); plaque.putalpha(mask)
E=250*S; emb=em.resize((E,E),Image.LANCZOS); ex,ey=36*S,(PH*S-E)//2
glow=Image.new("RGBA",plaque.size,(0,0,0,0)); gg=Image.new("RGBA",(E,E),(150,70,255,160)); gg.putalpha(emb.split()[3].point(lambda v:int(v*0.7))); glow.paste(gg,(ex,ey),gg); glow=glow.filter(ImageFilter.GaussianBlur(26*S))
plaque=Image.alpha_composite(plaque,glow); plaque.alpha_composite(emb,(ex,ey))
bx0,by0,bx1,by1=330*S,192*S,PW*S-48*S,PH*S-40*S
stroke=Image.new("RGBA",plaque.size,(0,0,0,0)); sd=ImageDraw.Draw(stroke); rng=np.random.default_rng(4)
top=[(bx0+i*(bx1-bx0)/40, by0+rng.normal(0,5*S)) for i in range(41)]; bot=[(bx1-i*(bx1-bx0)/40, by1+rng.normal(0,5*S)) for i in range(41)]
sd.polygon(top+bot,fill=(150,50,240,255)); stroke=stroke.filter(ImageFilter.GaussianBlur(1.5*S))
plaque=Image.alpha_composite(plaque,stroke.filter(ImageFilter.GaussianBlur(14*S))); plaque=Image.alpha_composite(plaque,stroke)
f1=ImageFont.truetype("fonts/Zain-Black.ttf",76*S,layout_engine=ImageFont.Layout.RAQM); f2=ImageFont.truetype("fonts/Zain-Black.ttf",60*S,layout_engine=ImageFont.Layout.RAQM)
tx=PW*S-52*S; ny=144*S
tl=Image.new("RGBA",plaque.size,(0,0,0,0)); ImageDraw.Draw(tl).text((tx,ny),"د. يوسف المصري",font=f1,fill=(190,140,255,255),anchor="rs",direction="rtl",language="ar")
plaque=Image.alpha_composite(plaque,tl.filter(ImageFilter.GaussianBlur(10*S))); d=ImageDraw.Draw(plaque)
d.text((tx,ny),"د. يوسف المصري",font=f1,fill="#FFFFFF",anchor="rs",direction="rtl",language="ar")
d.text(((bx0+bx1)//2,(by0+by1)//2+3*S),"رسام الرشاقة",font=f2,fill="#FFFFFF",anchor="mm",direction="rtl",language="ar")
plaque=plaque.resize((PW,PH),Image.LANCZOS); plaque.save("studio/Motion_Graphics/assets/clinic_plaque_v2.png")
badge=Image.open("studio/Motion_Graphics/assets/watermark_badge.png").convert("RGBA"); W,H=1080,1920
card=Image.new("RGBA",(W,H),(250,250,248,255)); D=640; bd=badge.resize((D,D),Image.LANCZOS)
sh=Image.new("RGBA",(W,H),(0,0,0,0)); blk=Image.new("RGBA",(D,D),(0,0,0,255)); blk.putalpha(bd.split()[3].point(lambda v:int(v*0.35))); sh.paste(blk,((W-D)//2+6,520+14),blk)
card=Image.alpha_composite(card,sh.filter(ImageFilter.GaussianBlur(16))); card.alpha_composite(bd,((W-D)//2,520))
sh2=Image.new("RGBA",(W,H),(0,0,0,0)); blk2=Image.new("RGBA",plaque.size,(0,0,0,255)); blk2.putalpha(plaque.split()[3].point(lambda v:int(v*0.3))); sh2.paste(blk2,((W-PW)//2+4,1250+12),blk2)
card=Image.alpha_composite(card,sh2.filter(ImageFilter.GaussianBlur(14))); card.alpha_composite(plaque,((W-PW)//2,1250))
card.convert("RGB").save("studio/Motion_Graphics/assets/closing_card_v2.png"); card.convert("RGB").resize((540,960)).save("studio/Quality_Reports/closing_card_v2_preview.jpg",quality=90)
