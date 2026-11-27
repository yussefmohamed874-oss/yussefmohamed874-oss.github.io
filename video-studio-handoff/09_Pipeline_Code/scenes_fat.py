# Scene list for: "الدهون بتروح فين؟" (times are estimates from the narration; refine after listening/review)
A="studio/Motion_Graphics/fat_video/assets/"
DURATION=160.04; WATERMARK=True
NAVY="#0B1F4B"; GOLD="#D4A63A"
def T(text,t,d,clear,cy,size=130,color=NAVY,cx=540): return dict(kind="text",text=text,t=t,dur=d,clear=clear,cx=cx,cy=cy,size=size,color=color)
def CLIP(file,t,clear,cx,cy,size,src=0.0,shape="circle",fy=0.5,fd=0.9): return dict(kind="clip",file="studio/Motion_Graphics/fat_video/clips/"+file,t=t,clear=clear,cx=cx,cy=cy,size=size,src=src,shape=shape,fy=fy,frame_dur=fd)
def ART(file,t,d,clear,cx,cy,w,box=None): return dict(kind="art",file=A+file,t=t,dur=d,clear=clear,cx=cx,cy=cy,w=w,box=box)
BIGC=(207,276,909,2411)
ITEMS=[
 # S1 hook 0-11
 T("الدهون بتروح فين؟",0.3,1.9,11.0,330,130), CLIP("g3.mp4",2.3,6.7,540,1020,760,src=0.1,shape="circle"), ART("man_scale_fat.jpg",7.0,3.9,11.0,540,1130,700),
 # S2 candle 11.4-24.9
 T("زي الشمعة",11.6,1.4,24.7,330,150,GOLD),
 ART("candles.jpg",13.0,4.8,24.7,380,1050,380,BIGC), ART("candles.jpg",19.5,3.2,24.7,760,1330,330,(813,1654,1392,2480)), CLIP("g1.mp4",18.6,24.7,800,690,380,src=6.6,shape="circle"),
 # S3 people's sayings 24.9-43.4 (burn / sweat, then "turns into muscle")
 T("كلام الناس.. وخرافات",25.2,2.2,43.0,330,110), ART("runner_burn_sweat.jpg",27.0,8.0,37.6,540,1130,760),
 ART("fat_to_muscle_x.jpg",38.2,4.5,43.0,540,1130,620),
 # S4 not magic 43.4-48.8
 T("مش سحر!",43.6,1.2,48.5,330,170), ART("scale_fat.jpg",44.8,3.5,48.5,540,1100,640), T("وزن حقيقي",46.4,1.8,48.5,1700,150,GOLD),
 # S5 Meerman 48.8-71
 T("٢٠١٤",49.0,1.2,70.8,330,160,GOLD), T("روبن ميرمان",50.6,1.7,70.8,500,110), ART("scientist.jpg",52.2,6.0,62.4,540,1110,680),
 T("خسّ ١٥ كيلو",57.8,1.9,62.6,1700,120,GOLD), T("حسبها بالورقة والقلم",62.8,2.3,67.0,1700,100), CLIP("g2.mp4",62.7,67.0,540,1000,720,src=5.4,shape="roundrect"), T("العضو ده هو..؟",67.2,2.4,70.8,1700,120),
 # S6 lungs! 71.4-73
 T("رئتينك!",71.4,1.1,73.0,960,260),
 # S7 explanation 73-96
 ART("lungs.jpg",73.2,6.0,81.6,540,1000,640), T("بتتكسر لحاجتين",82.0,1.8,88.4,300,120,GOLD), ART("fat_explosion.jpg",82.6,4.8,88.4,540,1100,700),
 T("ثاني أكسيد الكربون",89.0,2.2,95.8,420,90), ART("donut_84_16.png",88.6,3.4,92.2,540,1100,640), T("٨٤٪",91.0,1.0,92.2,1100,120), CLIP("g2.mp4",92.3,95.8,540,1060,720,src=2.6,shape="circle"),
 # S8 wow 96.1-99.6
 T("آه والله!",96.2,1.3,99.4,330,170,GOLD), ART("exhale_anatomy.jpg",96.6,2.8,99.4,540,1150,640),
 # S9 16% 99.6-110
 T("١٦٪ بس",99.9,1.4,109.8,330,170,GOLD), ART("fat_to_water.jpg",101.0,4.6,109.8,540,1130,560), T("عرق + حمام + دموع",105.8,2.6,109.8,1700,100),
 # S10 the "advisor" 110-123
 CLIP("g3.mp4",110.2,113.6,540,1000,720,src=4.9,shape="circle"), T("طب لو نهجت؟",113.9,1.5,122.8,330,150), ART("breathing_man.jpg",113.9,3.8,118.6,540,1050,720), T("هخس؟",117.2,1.0,118.6,1650,170,GOLD),
 ART("dizzy_man.jpg",119.0,3.2,122.8,540,1050,720), T("لأ.. هتدوخ!",120.4,1.6,122.8,1650,140),
 # S11 back to the candle 123.1-144.2
 T("مش هيقلّ!",123.6,1.4,133.0,330,150), ART("blow_candle.jpg",124.0,4.5,128.6,540,1050,760), CLIP("g1.mp4",128.8,133.0,540,1020,720,src=0.0,shape="roundrect"),
 T("الأكل + الحركة = الكبريت",133.6,3.0,143.9,330,100), ART("match_food_shoe.jpg",134.0,6.0,143.9,540,1050,940), T("الرئة تطلّعها بره",140.4,2.0,143.9,1700,110,GOLD),
 # S12 closing 144.4-160
 T("دهونك بتطير في الهوا",144.8,2.6,160.5,330,110), ART("walker_breath.jpg",145.2,5.0,160.5,540,1050,700), T("رسام الرشاقة",152.4,2.3,160.5,1700,150,GOLD),
]
