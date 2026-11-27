#!/usr/bin/env bash
# The audio chain used for the first "الدهون بتروح فين" cut. Run from video_studio/ with the 3 AI Studio takes in studio/Sound_Design/gemini_raw/.
set -euo pipefail
cd studio/Sound_Design; mkdir -p narration
ffmpeg -y -i gemini_raw/take_0202.wav -ar 48000 -af "loudnorm=I=-16:TP=-1.5:LRA=9" narration/b1.wav
ffmpeg -y -i gemini_raw/take_0203.wav -ar 48000 -af "volume=-6dB,loudnorm=I=-16:TP=-1.5:LRA=9" narration/b2.wav     # block 2 was clipping
ffmpeg -y -i gemini_raw/take_0205.wav -ar 48000 -af "loudnorm=I=-16:TP=-1.5:LRA=9" narration/b3.wav
ffmpeg -y -f lavfi -i anullsrc=r=48000:cl=mono -t 0.25 narration/gap.wav
printf "file 'b1.wav'\nfile 'gap.wav'\nfile 'b2.wav'\nfile 'gap.wav'\nfile 'b3.wav'\n" > narration/list.txt
ffmpeg -y -f concat -safe 0 -i narration/list.txt -c copy narration/narration_full.wav
# music bed: Mixkit music 156 (free licence), looped with a 3s cross-fade; ducked under the voice; mute 70.9-71.7s before "رئتينك"
ffmpeg -y -i music.mp3 -i music.mp3 -filter_complex "[0:a][1:a]acrossfade=d=3:c1=tri:c2=tri[a]" -map "[a]" -ar 48000 -ac 2 narration/music_bed.wav
ffmpeg -y -i narration/narration_full.wav -i narration/music_bed.wav -filter_complex "
[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][vsc];
[1:a]atrim=0:160.04,asetpts=PTS-STARTPTS,volume=-21dB,afade=t=in:st=0:d=1.5,afade=t=out:st=157:d=3,volume='if(between(t,70.9,71.7),0,1)':eval=frame[m];
[m][vsc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=500[md];
[v][md]amix=inputs=2:normalize=0:duration=first[mix]" -map "[mix]" -ar 48000 narration/mix_pre.wav
ffmpeg -y -i narration/mix_pre.wav -af "loudnorm=I=-14:TP=-1.5:LRA=9" -ar 48000 narration/audio_final.wav          # (two-pass measured version was used originally)
cd ../..
# mux with the silent render, then append the feather closing (the old outro is cancelled)
ffmpeg -y -i studio/Final_Renders/fat_silent.mp4 -i studio/Sound_Design/narration/audio_final.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest studio/Final_Renders/fat_main.mp4
ffmpeg -y -i studio/Final_Renders/fat_main.mp4 -i studio/Motion_Graphics/assets/closing_feather.mp4 -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 192k studio/Final_Renders/final_1080.mp4
