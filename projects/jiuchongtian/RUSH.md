# 御剑九重天 · 破界

[Blender 工程](output/cinema/Nine_Skies_Rush.blend) · [动作版选帧](output/cinema/Rush_Scenes.jpg)

### 空间传送版

在 `output/cinema` 本地生成四段连看版 `Nine_Skies_Rush_Portals_20s.mp4` 和两分钟全片 `Nine_Skies_Rush_Portal_720p60.mp4`。

在第 22、51、70、96 秒穿过法阵。每次提前 1.6 秒打开入口，穿越后用 1.3 秒展开出口。各段均在原有时间内完成。连看版每段 5 秒，段间的短暂淡入淡出仅用于区分四次穿越。

入口根据 Blender 场景里的法阵位置和朝向投影。第二个视角实时绘制另一端的景色，逐渐跟上原相机的速度。飞剑通过单独的遮罩保留在前景。传送隧道由 `scripts/portals.glsl` 在 2D 预览渲染时生成。Blender 文件中的相机仍在四个时刻切换空间，双目 VR 还需要分别处理左右眼的视差。

用 Git LFS 下载动作版工程后，在项目目录运行以下命令。需要 Python、Blender 5.2.1、支持 OpenGL 3.3 的显卡，以及 PATH 中的 ffmpeg 和 ffprobe。沿用原声和 14 个章节。已有依赖可跳过安装，`proof` 用于检查关键帧。

```powershell
python -m pip install --target .venv/preview numpy opencv-python moderngl glcontext
$env:PYTHONPATH=(Resolve-Path .venv/preview).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Rush.blend -P scripts/export_ride.py
python scripts/ambience.py --rush
python scripts/portals.py proof
python scripts/portals.py movie
python scripts/finish_portals.py
```

### 原版动作预览

这一剪辑以普通屏幕观看为目标。分辨率 1280 × 720，60 fps，7,200 帧。工程保留第一人称御剑视角，时间线里的相机、剑身和双轨道都跟着翻转。普通相机从 21 mm 调为 18 mm，让贴身经过的山石和塔楼更容易进入视野。原来的慢速版本仍然保留。

### 动作来源

| 可借用的动作 | 乘客会看到什么 | 这版怎么处理 |
| --- | --- | --- |
| 贴水桶滚、倒挂滑行 | 地平线转过一周，或在颠倒的状态下继续前进 | 镜湖上方滚转，随后倒挂穿过上下两层仙宫。参考[环球影城的 VelociCoaster 介绍](https://media.universalorlando.com/wp-content/uploads/2020/09/Universal-Orlando-Resort-Reveals-New-Jurassic-World-VelociCoaster.pdf) |
| 反向发射、多次发射 | 同一段轨道先在身下倒退，再迅速迎面冲来 | 让飞剑被法阵拉回，随后二次弹射。参考[MACK Rides 的 Voltron Nevera](https://www.mack-rides.com/references/voltron-nevera) |
| 超倾弯、倒挂停留 | 倾角越过 90°，短暂侧倒或倒挂 | 绕塔第二段倾至约 105°。参考[Busch Gardens 的 Iron Gwazi 物理活动手册，第 97 页](https://buschgardens.com/tampa/-/media/commercial/busch-gardens-tampa-bay/files/physics-day/new-2024-2025---physics-day-workbook-%282%29.pdf#page=97) |
| 垂直回环、螺旋、俯冲回环、半环接半滚 | 分别改变俯仰、横滚及行进方向，也可以组合换向 | 采用上下回环、空间螺旋和绕塔爬升。其他组合可见[过山车动作索引](https://en.wikipedia.org/wiki/List_of_roller_coaster_elements) |

### 快速审片

| 秒数 | 动作 |
| --- | --- |
| 0–11.65 | 起步加速，从仙阁和浮山之间侧倾穿行 |
| 11.65–14.55 | 镜湖上方完整横滚，剑身保持在视野下方 |
| 22–31 | 穿入镜天，向上拉起做一个高 108 米的垂直回环，进出口横向错开 32 米 |
| 32.5–38.78 | 半滚进入倒挂，约 2.08 秒保持倒飞，再沿同一方向滚回 |
| 39–44 | 在法阵前制动，被拉回 41 米后重新发射 |
| 44–51 | 绕前进轴飞出两圈螺旋，再穿回主世界 |
| 51–70 | 云海下坠、反向翻滚、青龙掠过、超倾弯 |
| 70–81 | 升空、倒悬、近乎静止，低头看向下方后俯冲穿过四道法阵 |
| 81–91 | 围绕九霄塔盘旋两周，半径 60 米，上升 185 米 |
| 91–110 | 再次穿门，在雷云中做相反方向的翻滚 |
| 110–120 | 冲出云层，逐渐减速回到仙宫 |

### 检查范围

相机位置按每帧取样。新版路线约 6.61 公里，旧版约 2.79 公里。统计排除了 22、51、70、96 秒的空间跳转。最大连续飞行速度约 117 米每秒。数值来自三维场景，不能用于推断实际乘坐时的加速度或失重感。

相机上方向穿过水平面共 12 次进入倒置区间，其中包含超倾弯，不等于做了 12 个完整滚转。视角与轨道同步，四次空间切换在预览着色器中有短暂发光过渡。过场光效、简化云雾和临时声音在导出时生成。它们不会在 Blender 实体视图内播放。轨迹射线检查针对相机、剑身高度和两条轨道中心线，未模拟实体载具。雷电特效会与轨道交叠。尚未做头显测试。

### 复现

依赖及普通版生成方式见 [MOVIE.md](MOVIE.md)。以下命令在本项目目录下运行，输出文件与慢速版分开。第一条 Blender 命令根据第二版重建动作版，手工调整动作版后请跳过它。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Cinema.blend -P scripts/rush.py
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Rush.blend -P scripts/export_ride.py
& $blender -b --factory-startup --python-exit-code 1 -P scripts/rush_check.py
$env:PYTHONPATH=(Resolve-Path .venv/preview).Path
python scripts/metrics.py
python scripts/movie.py --rush movie
python scripts/ambience.py --rush
ffmpeg -nostdin -v error -y -i output/cinema/Rush_720p60_Silent.mp4 -i .venv/rush/air.wav -f ffmetadata -i scripts/rush_chapters.ffmeta -map 0:v -map 1:a -map_metadata 2 -map_chapters 2 -c:v copy -c:a aac -b:a 192k -movflags +faststart output/cinema/Nine_Skies_Rush_720p60.mp4
```
