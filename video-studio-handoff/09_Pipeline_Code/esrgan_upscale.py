# Real-ESRGAN x4plus on CPU. Usage: python esrgan_upscale.py in.png out.png [tile]
import sys, cv2, torch, time
from basicsr.archs.rrdbnet_arch import RRDBNet
from realesrgan import RealESRGANer
m=RRDBNet(num_in_ch=3,num_out_ch=3,num_feat=64,num_block=23,num_grow_ch=32,scale=4)
up=RealESRGANer(scale=4,model_path="models/realesrgan/RealESRGAN_x4plus.pth",model=m,tile=int(sys.argv[3]) if len(sys.argv)>3 else 128,tile_pad=10,pre_pad=0,half=False,device=torch.device("cpu"))
img=cv2.imread(sys.argv[1],cv2.IMREAD_UNCHANGED); t=time.time()
out,_=up.enhance(img,outscale=4); cv2.imwrite(sys.argv[2],out); print(f"ESRGAN OK {img.shape[1]}x{img.shape[0]} -> {out.shape[1]}x{out.shape[0]} in {time.time()-t:.1f}s")
