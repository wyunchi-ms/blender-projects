"""Mux the 120-second portal render, create a review reel and check both files."""
from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'.venv/preview'))
import cv2
import numpy as np

out = root/'output/cinema'
silent = out/'Rush_Portal_720p60_Silent.mp4'
audio = root/'.venv/rush/air.wav'
full = out/'Nine_Skies_Rush_Portal_720p60.mp4'
reel = out/'Nine_Skies_Rush_Portals_20s.mp4'
thresholds = (22, 51, 70, 96)

def encode(*args):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-y', *args], check=True)

def deliver():
    common = ['-c:a','aac','-b:a','192k','-movflags','+faststart']
    encode('-i',silent,'-i',audio,'-f','ffmetadata','-i',root/'scripts/rush_chapters.ffmeta',
           '-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2',
           '-c:v','copy',*common,full)
    # Use the WAV directly so the short extracts have only one AAC encode.
    args, filters, inputs = [], [], []
    for j,t in enumerate(thresholds):
        for source in (silent,audio):
            args += ['-ss',str(t-2.5),'-t','5','-i',source]
        filters += [
            f'[{j*2}:v]trim=end_frame=300,setpts=PTS-STARTPTS,'
            f'fade=t=in:d=0.1,fade=t=out:st=4.9:d=0.1[v{j}]',
            f'[{j*2+1}:a]atrim=end_sample=240000,asetpts=PTS-STARTPTS,'
            f'afade=t=in:d=0.08,afade=t=out:st=4.9:d=0.1[a{j}]'
        ]
        inputs.append(f'[v{j}][a{j}]')
    filters.append(''.join(inputs)+'concat=n=4:v=1:a=1[v][a]')
    encode(*args,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]',
           '-map_chapters','-1','-c:v','libx264','-crf','15','-preset','fast',
           '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
           '-pix_fmt','yuv420p',*common,reel)

def verify(path,seconds,chapters):
    data = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                                               '-show_chapters','-of','json',path]))
    vid, aud = data['streams'][:2]
    assert (vid['width'], vid['height'], vid['avg_frame_rate']) == (1280,720,'60/1')
    assert (aud['channels'],aud['sample_rate']) == (2,'48000')
    assert len(data['chapters']) == chapters
    assert all(abs(float(stream['duration'])-seconds)<.025 for stream in (vid,aud))
    print(path.name,vid['duration'],aud['duration'],path.stat().st_size,flush=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',path,'-map','0:a','-f','null','-'],check=True)
    video = cv2.VideoCapture(str(path))
    samples = {t*60+i for t in thresholds for i in (-60,0,51,78)}
    tiles, diff = [], []
    last = None
    while True:
        ok,img = video.read()
        if not ok:break
        if path == full and len(diff) in samples:
            tiles.append(cv2.resize(img,(352,198),interpolation=cv2.INTER_AREA))
        frame = cv2.resize(img,(160,90),interpolation=cv2.INTER_AREA)
        if path == full:assert frame.mean()>2
        diff.append(0 if last is None else cv2.absdiff(frame,last).mean())
        last = frame
    video.release()
    assert len(diff) == seconds*60
    print('Decoded',len(diff),'frames, exact repeats',diff[1:].count(0),flush=True)
    if path == full:
        for t in thresholds:
            f = t*60
            local = np.asarray(diff[f-96:f+79])
            print(t,'s: change at cut / max in window / time of max',
                  round(diff[f],2),round(local.max(),2),round(t+(local.argmax()-96)/60,2))
        sheet = np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,16,4)])
        cv2.imwrite(str(out/'draft_portals_final.jpg'),sheet,[cv2.IMWRITE_JPEG_QUALITY,95])

if __name__ == '__main__':
    if '--check-only' not in sys.argv:
        deliver()
    verify(reel,20,0)
    verify(full,120,14)
