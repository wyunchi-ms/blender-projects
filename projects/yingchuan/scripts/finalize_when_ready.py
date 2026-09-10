"""Wait for all render frames, then encode, build a contact sheet and verify the MP4."""
from pathlib import Path
import time,subprocess,sys,json,shutil
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'output'
expected=1824
while True:
 frames=list((OUT/'frames').glob('frame_*.png'))
 if len(frames)==expected:
  time.sleep(3)
  try:
   for f in frames:
    with Image.open(f) as im: im.verify()
   break
  except Exception: pass
 time.sleep(20)
subprocess.run([sys.executable,str(ROOT/'scripts'/'export_video.py')],check=True)
data=json.loads((OUT/'shot_manifest.json').read_text(encoding='utf8'))
sheet=Image.new('RGB',(1600,880),(12,19,29)); draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/simhei.ttf',19)
for i,sh in enumerate(data['shots']):
 t=(sh['start']+sh['end'])/2; frame=round(t*12)+1
 with Image.open(OUT/'frames'/f'frame_{frame:04}.png') as im:
  im=im.resize((320,180),Image.Resampling.LANCZOS); x=i%5*320; y=i//5*220; sheet.paste(im,(x,y))
 draw.text((x+10,y+188),f"{sh['number']:02}  {sh['title']}",font=font,fill=(208,220,229))
sheet.save(OUT/'Storyboard.jpg',quality=92)
probe=subprocess.run([shutil.which('ffprobe'),'-v','error','-show_format','-show_streams','-of','json',str(OUT/'Yingchuan_Night.mp4')],capture_output=True,text=True,check=True)
info=json.loads(probe.stdout); v=[s for s in info['streams'] if s['codec_type']=='video'][0]
assert len(info['streams'])==1 and v['codec_name']=='h264'
assert (v['width'],v['height'])==(960,540)
assert v['r_frame_rate']=='24/1'
assert abs(float(info['format']['duration'])-152)<.05
assert int(v['nb_frames'])==3648
(OUT/'video_verification.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([shutil.which('ffmpeg'),'-v','error','-i',str(OUT/'Yingchuan_Night.mp4'),'-f','null','-'],check=True)
(OUT/'COMPLETE.txt').write_text('MP4 encoded and fully decoded successfully. 152 seconds; 960x540; 24 fps; 3648 frames; no audio.\n',encoding='utf8')
print('FINALIZATION_COMPLETE',flush=True)
