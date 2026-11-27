#!/usr/bin/env python
"""Prepare an image generated on a WHITE background (ChatGPT/Gemini): flood-fill the outer white to transparent
(inner whites like eyes are kept), and split a dark-outline layer so the hand can draw it. Usage: prepare_asset.py in.png out_prefix"""
import sys, numpy as np, cv2
src=cv2.imread(sys.argv[1],cv2.IMREAD_COLOR); out=sys.argv[2]
h,w=src.shape[:2]; nearwhite=(src.min(2)>232).astype(np.uint8)
ff=np.zeros((h+2,w+2),np.uint8); bg=np.zeros((h,w),np.uint8)
for seed in [(0,0),(w-1,0),(0,h-1),(w-1,h-1)]:
    if nearwhite[seed[1],seed[0]]:
        m=np.zeros((h+2,w+2),np.uint8); cv2.floodFill(nearwhite.copy(),m,seed,2,flags=4|cv2.FLOODFILL_MASK_ONLY|(1<<8)); bg|=m[1:-1,1:-1]
bg=cv2.dilate(bg,np.ones((3,3),np.uint8)) if bg.any() else bg
alpha=(1-bg).astype(np.float32); alpha=cv2.GaussianBlur(alpha,(0,0),1.0)
rgba=np.dstack([src[...,::-1],(alpha*255).astype(np.uint8)])
cv2.imwrite(out+"_color.png",cv2.cvtColor(rgba,cv2.COLOR_RGBA2BGRA))
dark=(src.max(2)<95).astype(np.float32); dark=cv2.GaussianBlur(dark,(0,0),0.8)*alpha                      # outline = dark pixels
line=np.dstack([np.zeros((h,w,3),np.uint8),(np.clip(dark,0,1)*255).astype(np.uint8)])
cv2.imwrite(out+"_line.png",line); print("ok",w,h,"outline px:",int((dark>0.5).sum()))
