# Builds the final soundtrack: music (ducked under VO) + SFX placed on exact frame-aligned times + VO, loudnorm to -14 LUFS.
import subprocess, json, re, sys
C="cand/"; TOTAL=13.0
sfx=[ # (file, peak_offset_in_file_s, target_global_peak_time_s, gain_dB, label)
 ("sfx_1492_1492-preview.mp3",1.08,2.20,-4,"riser->impact"),
 ("sfx_1686_1686-preview.mp3",0.09,2.20,-3,"title impact"),
 ("sfx_1485_1485-preview.mp3",0.09,2.35,-8,"word1 click"),
 ("sfx_1485_1485-preview.mp3",0.09,2.85,-8,"word2 click"),
 ("sfx_1485_1485-preview.mp3",0.09,3.60,-12,"subtitle tick"),
 ("sfx_1490_1490-preview.mp3",0.71,5.20,-5,"transition whoosh"),
 ("sfx_1491_1491-preview.mp3",0.30,7.25,-6,"flash whoosh"),
 ("sfx_1485_1485-preview.mp3",0.09,8.90,-8,"bar1"),("sfx_1485_1485-preview.mp3",0.09,9.25,-8,"bar2"),("sfx_1485_1485-preview.mp3",0.09,9.60,-8,"bar3"),
 ("sfx_2150_2150-preview.mp3",0.18,8.64,-7,"tagline 1"),("sfx_2150_2150-preview.mp3",0.18,9.75,-7,"tagline 2"),
 ("sfx_1687_1687-preview.mp3",0.06,10.80,-6,"outro hit"),
]
VO_START=5.4
import librosa, numpy as np
def onset(path,thr=0.2):
    y,_=librosa.load(path,sr=48000,mono=True); e=librosa.feature.rms(y=y,frame_length=240,hop_length=48)[0]; e=e/e.max()
    return int(np.argmax(e>thr))*48/48000
sfx=[(f,(onset(C+f) if lab not in ("riser->impact","transition whoosh","flash whoosh") else po),tp,g,lab) for (f,po,tp,g,lab) in sfx]
ins=["-i",C+"music_156_156.mp3","-i","vo_48k.wav"]+sum([["-i",C+s[0]] for s in sfx],[])
fc=[]
fc.append(f"[0:a]atrim=0:{TOTAL},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,volume=-14dB,afade=t=in:st=0:d=1.2,afade=t=out:st={TOTAL-1.0}:d=1.0[m]")
fc.append(f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=80,equalizer=f=3000:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,adelay={int(VO_START*1000)}|{int(VO_START*1000)},apad=whole_dur={TOTAL}[vo]")
fc.append("[vo]asplit=2[vo1][vosc]")
fc.append("[m][vosc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md]")
labels=["md","vo1"]
for i,(f,po,tp,g,lab) in enumerate(sfx):
    d=int(round((tp-po)*1000)); d=max(d,0)
    fc.append(f"[{i+2}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g}dB,adelay={d}|{d},apad=whole_dur={TOTAL}[s{i}]"); labels.append(f"s{i}")
fc.append("".join(f"[{l}]" for l in labels)+f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{TOTAL}[mix]")
cmd=["ffmpeg","-hide_banner","-loglevel","error","-y"]+ins+["-filter_complex",";".join(fc),"-map","[mix]","-ar","48000","-c:a","pcm_s16le","premix.wav"]
subprocess.run(cmd,check=True)
# two-pass loudnorm to -14 LUFS / -1.5 dBTP
r=subprocess.run(["ffmpeg","-hide_banner","-i","premix.wav","-af","loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
j=json.loads(r[r.rfind("{"):r.rfind("}")+1])
af=f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i","premix.wav","-af",af,"-ar","48000","-c:a","pcm_s16le","final_audio.wav"],check=True)
print("premix measured:",j["input_i"],"LUFS, TP",j["input_tp"])
