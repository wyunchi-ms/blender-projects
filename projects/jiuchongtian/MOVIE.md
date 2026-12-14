# 御剑九重天 · 2D 动态预览

带临时音效的 `Nine_Skies_720p.mp4` 和无声版 `Nine_Skies_720p_Silent.mp4` 由下方命令生成到 `output/cinema`。

两份视频使用相同画面，1280 × 720，30 fps，120 秒，H.264。带声音版另含 48 kHz 双声道 AAC。音效使用本地合成的风声、钟鸣、弦音和雷声，响度随镜头段落变化。

预览使用第二版工程的普通相机和动画曲线，每两帧取一帧。离屏 OpenGL 绘制场景，用简化材质、深度雾、分层云和水面高光代替 Cycles 的光照计算，远景松树和山体减少了三角面。适合审视路线、节奏和构图。动态预览的阴影、发光、反射和云层会与精修静帧有差异，高速运动时细线和远景枝叶可能闪烁。没有渲染头显双目画面。

## 在项目目录重建

需要 Blender 5.2.1、Python 3、FFmpeg 以及可运行 OpenGL 3.3 的显卡。中间数据写在 .venv/ride 下，MP4 保留在本地。下面的命令会重新生成预览文件。

```powershell
python -m pip install --target .venv/preview numpy opencv-python moderngl glcontext
$env:PYTHONPATH=(Resolve-Path .venv/preview).Path
$blender='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Cinema.blend -P scripts/export_ride.py
python scripts/movie.py movie
python scripts/ambience.py
ffmpeg -y -i output/cinema/Nine_Skies_720p_Silent.mp4 -i .venv/ride/air.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart output/cinema/Nine_Skies_720p.mp4
```

单帧测试可运行 `python scripts/movie.py 7 40 64 78.75 94 118`。着色器使用本版工程的材质编号和地形网格布局，修改这些结构后应同步更新预览脚本。
