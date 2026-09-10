"""Encode Blender PNG frames into a silent H.264 MP4, and export SRT captions."""
from pathlib import Path
import json, subprocess, shutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
data=json.loads((OUT/'shot_manifest.json').read_text(encoding='utf8'))
def stamp(t):
 ms=round(t*1000); return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(OUT/'Yingchuan_Night.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{body}' for i,(a,b,body) in enumerate(data['subtitles']))+'\n',encoding='utf8')
ffmpeg=shutil.which('ffmpeg')
if not ffmpeg: raise RuntimeError('FFmpeg is required on PATH')
files=list((OUT/'frames').glob('frame_*.png'))
expected=data['fps']*data['duration']
if len(files)!=expected: raise RuntimeError(f'Expected {expected} frames, found {len(files)}')
for i in range(1,expected+1):
 if not (OUT/'frames'/f'frame_{i:04}.png').exists(): raise RuntimeError(f'Missing frame {i}')
subprocess.run([ffmpeg,'-y','-framerate',str(data['fps']),'-i',str(OUT/'frames'/'frame_%04d.png'),'-vf','hqdn3d=1.5:1.5:3:3,fps=24,fade=t=in:st=0:d=0.6,fade=t=out:st=150.5:d=1.5','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-an',str(OUT/'Yingchuan_Night.mp4')],check=True)
print(OUT/'Yingchuan_Night.mp4')
