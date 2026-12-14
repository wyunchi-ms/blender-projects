"""Decode review movie, verify length, and assemble actual frames for inspection."""
from pathlib import Path
import cv2, numpy as np, subprocess, json
base=Path(__file__).resolve().parents[1]/'output'/'cinema'
movie=base/'Nine_Skies_Rush_720p60.mp4'
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(movie)]))
vid,aud=info['streams'][:2]
print(vid['codec_name'],vid['width'],vid['height'],vid['r_frame_rate'],vid['duration'],aud['duration'],len(info['chapters']),movie.stat().st_size,flush=True)
assert (vid['width'],vid['height'],vid['r_frame_rate'],float(vid['duration']))==(1280,720,'60/1',120)
assert abs(float(aud['duration'])-120)<.03 and len(info['chapters'])==14
frames=[round(60*i) for i in (2,7,13.1,18.3,21.95,23,26.5,28,32,35.5,41,47,56,63.5,67.2,72.4,76.4,78.7,82,85,92,99.6,107,117.4)]
pic=[]
cap=cv2.VideoCapture(str(movie));last=None
level=[];changes=[]
while True:
    ok,img=cap.read()
    if not ok:break
    if len(level) in frames:pic.append(cv2.resize(img,(352,198),interpolation=cv2.INTER_AREA))
    small=cv2.resize(img,(112,63)).astype('f')
    level.append(small.mean())
    if last is not None:changes.append(np.abs(small-last).mean())
    last=small
print('frames, minimum mean, duplicates, largest changes at',len(level),min(level),sum(x==0 for x in changes),np.round(np.argsort(changes)[-10:]/60,2))
assert len(level)==7200 and min(level)>1
cv2.imwrite(str(base/'draft_rush_timeline.jpg'),np.vstack([np.hstack(pic[j:j+4]) for j in range(0,24,4)]))
cv2.imwrite(str(base/'Rush_Scenes.jpg'),np.vstack([np.hstack([pic[i] for i in ix]) for ix in [(0,2,7),(9,13,16),(17,19,22)]]),[cv2.IMWRITE_JPEG_QUALITY,93])
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-map','0:a','-f','null','-'],check=True)
