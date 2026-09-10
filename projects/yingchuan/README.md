# 颍川 · 战后

按《三国演义》情节分镜制作的低多边形 Blender 动画。采用全部 18 个镜头的时间码，片长 2 分 32 秒；镜头 9 拆为三个切镜，共 20 个实际切镜、36 段字幕。

## 交付

仓库仅保存 Blender 工程、Python 源码、字幕和镜头时间表。MP4、逐帧图片、预览、分镜总览、日志及校验输出保留在本地，不提交；可按下方命令重新生成。

- `output/Yingchuan_Night.mp4`：960 × 540、24 fps、H.264 无声视频，对白、旁白和音效提示已烧录为中文字幕。
- `output/Yingchuan_Night.blend`：可编辑场景、人物、马匹、动作、运镜及字幕；中文字体打包。
- `output/Yingchuan_Night.srt`：单独字幕文件。
- `output/shot_manifest.json`：镜头和字幕时间表。

采用程式化人物和动作；刘备靛蓝、关羽青绿、张飞赭红，主要人物在相应镜头中有头顶姓名标签。战马具有摆腿和起伏动作。包括连续官道、夜林、燃烧营帐、散落辎重、溃兵、伤兵及军情地图。故事按剧本演绎，不作为史实考据。视频通过脚本直接渲染导出 MP4。

## 播放与导出

先安装 Git LFS 并执行 `git lfs pull`，确保下载的是实际 `.blend` 文件。用 Blender 5.2.1 LTS 打开工程，在摄影机视图中播放时间轴即可查看动画；时间轴标记对应各镜头，字幕是摄影机下的可编辑文字对象。

导出需要 Blender、Python 3 和已加入 PATH 的 FFmpeg。以下命令在仓库根目录的 PowerShell 中运行，Blender 安装路径可按本机修改：

```powershell
New-Item -ItemType Directory -Force projects/yingchuan/output/frames, projects/yingchuan/output/previews | Out-Null
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b projects/yingchuan/output/Yingchuan_Night.blend -o '//frames/frame_' -s 1 -e 1824 -a
python projects/yingchuan/scripts/export_video.py
```

共渲染 1824 个 PNG 帧，再编码成包含 3648 帧的 24 fps MP4。导出脚本会检查帧序列是否完整，并加入片头、片尾淡入淡出；不会生成音轨。

中断后可用以下脚本补齐帧序列，已有帧会跳过：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b projects/yingchuan/output/Yingchuan_Night.blend --python projects/yingchuan/scripts/render_range.py -- 1 1824
python projects/yingchuan/scripts/export_video.py
```

## 重建

在仓库根目录用 PowerShell：

```powershell
New-Item -ItemType Directory -Force projects/yingchuan/output/frames, projects/yingchuan/output/previews | Out-Null
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python projects\yingchuan\scripts\build_scene.py -- --render
python projects\yingchuan\scripts\export_video.py
```

只重建工程时，省略 `-- --render`。追加 `-- --preview` 可输出各主要镜头的静帧。脚本字体路径为 `C:/Windows/Fonts/simhei.ttf`，在其他系统重建需要替换成本地中文字体。MP4 以 24 fps 编码，原始动画采样为 12 fps，保留简化分镜动画的节奏。

可选的 `scripts/verify_project.py` 在 Blender 内检查时间轴、字体打包和关键人物构图；`scripts/finalize_when_ready.py` 等待所有帧完成后自动编码、生成分镜总览，并用 FFprobe 和 FFmpeg 校验视频。后者还需安装 Pillow：`python -m pip install Pillow`。这些工具生成的报告与图片不提交到仓库。
