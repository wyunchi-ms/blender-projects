# 颍川 · 战后

按用户提供的《三国演义》分镜制作的低多边形 Blender 动画。采用全部 18 个镜头的时间码，片长 2 分 32 秒；镜头 9 拆为三个切镜。

## 交付

仓库仅保存 Blender 工程、Python 源码、字幕和镜头时间表。MP4、逐帧图片、预览、分镜总览、日志及校验输出保留在本地，不提交；可按下方命令重新生成。

- `output/Yingchuan_Night.mp4`：960 × 540、24 fps、H.264 无声视频，对白、旁白和音效提示已烧录为中文字幕。
- `output/Yingchuan_Night.blend`：可编辑场景、人物、马匹、动作、运镜及字幕；中文字体打包。
- `output/Yingchuan_Night.srt`：单独字幕文件。
- `output/shot_manifest.json`：镜头和字幕时间表。

采用程式化人物和动作；刘备靛蓝、关羽青绿、张飞赭红，主要人物在相应镜头中有头顶姓名标签。战马具有摆腿和起伏动作。包括连续官道、夜林、燃烧营帐、散落辎重、溃兵、伤兵及军情地图。故事按所给剧本演绎，不作为史实考据。按照后续沟通采用脚本直接渲染导出 MP4。

## 重建

在仓库根目录用 PowerShell：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python projects\yingchuan\scripts\build_scene.py -- --render
python projects\yingchuan\scripts\export_video.py
```

只重建工程时，省略 `-- --render`。追加 `-- --preview` 可输出各主要镜头的静帧。脚本字体路径为 `C:/Windows/Fonts/simhei.ttf`，在其他系统重建需要替换成本地中文字体。MP4 以 24 fps 编码，原始动画采样为 12 fps，保留简化分镜动画的节奏。

打开 `.blend` 后，摄影机视图中播放时间轴即可检查运镜。时间轴标记对应各镜头；字幕为摄影机下的可编辑文字对象。独立 PNG 帧保存在 `output/frames/`，支持中断后续渲。
