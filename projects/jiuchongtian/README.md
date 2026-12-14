# 御剑九重天 · Nine Skies

## 在新电脑上渲染最新版

用 Git LFS 下载 [动作版工程 Nine_Skies_Rush.blend](output/cinema/Nine_Skies_Rush.blend)。全片 7200 帧，60 fps，时长两分钟。这个工程已有翻转、俯冲、绕塔和双目相机，可以直接试渲。

**空间传送的流光隧道目前仅在 [2D 预览流程](RUSH.md) 中合成。** 直接渲染 Blender 工程会在 22、51、70、96 秒切换空间。先检查单帧，等双目传送完成后再渲染整片。视频、音轨和缓存只在本地生成。

![动作版选帧](output/cinema/Rush_Scenes.jpg)

在已安装 Git LFS 的仓库根目录运行下面的 PowerShell 命令。以 Blender 5.2.1 和 RTX 4070 Ti SUPER 为例，命令行指定 OptiX，仅渲染第 63 秒的左右眼静帧。最后三个数依次是秒数、单眼边长和采样数。输出在 `output/cinema/NineSkies_63_180_LR.png`，左右排列。

```powershell
git lfs pull --include="projects/jiuchongtian/output/cinema/Nine_Skies_Rush.blend"
Set-Location projects/jiuchongtian
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Rush.blend -P scripts/stereo.py -- 63 1024 8 --cycles-device OPTIX
```

若使用 Blender 界面，请在「偏好设置 → 系统」的 Cycles 渲染设备中选择 OptiX 并勾选显卡，将「渲染属性 → 设备」设为 GPU 计算。工程保存时默认使用 CPU 和普通相机。上方脚本只在本次运行时启用 VR180 双目渲染。

其他版本见 [第二版美术精修](CINEMA.md) 和 [第二版动态预览](MOVIE.md)。

## 第一版飞行预演

[打开 Blender 工程](output/Nine_Skies.blend) · [VR180 左右眼静帧](output/NineSkies_14_180_LR.png)

这是可编辑的第一版飞行预演。用 Blender 5.2.1 LTS 和 Cycles 制作。时间线为 1 至 7200 帧，60 fps，共 120 秒。所有几何体、材质和动画都保存在工程内，单独复制 .blend 就可以打开。工程使用程序化材质，无需额外模型、贴图或插件。

默认从第 361 帧的普通相机视角打开，按数字键盘 0 可切换相机视图。实体视图只用于看布局，按 F12 查看灯光、薄雾和辉光。默认预览为 1440 × 810、6 采样、CPU，方便低配置电脑检查单帧。

## 审片

![六帧预览](output/Overview.png)

从左至右、从上至下按时间排列。每 0.2 秒抽样计算，前后半程峰值速度分别约为 17.2 和 62.1 米每秒。

| 秒 | 帧 | 画面 |
| --- | ---: | --- |
| 7 | 421 | [仙鹤穿过山门，飞剑从晨雾中升起](output/Sky_7.png) |
| 40 | 2401 | [贴湖转弯，绕过水上塔阁](output/Sky_40.png) |
| 65.5 | 3931 | [越过山脊，连续俯冲穿阵](output/Sky_65.5.png) |
| 78.75 | 4726 | [青龙从峡谷上方探身回望](output/Sky_78.75.png) |
| 94.5 | 5671 | [雷云中穿行，避开悬石](output/Sky_94.5.png) |
| 118 | 7081 | [破云后减速进入金色仙宫](output/Sky_118.png) |

## 制作与复查

- 在「02 | 御剑 · Flight」集合内选中「青冥 | trajectory • 120 s」，可在曲线编辑器调整轨迹。两台相机与剑身继承相同运动。如果要大改路线，修改构建脚本中的 knots 表并重新构建，以同步生成固定在世界中的轨道和法阵。
- 「Preview | 观景」用于普通截图。「VR180 | 双目」为等距柱状全景相机，水平和垂直各 180°，眼距 64 mm，启用球面立体与极点合并。立体脚本临时开启双视图，左眼在左，右眼在右。静帧按 180°、左右 3D、等距柱状投影查看，直接平铺显示时边缘会弯曲。
- 立体测试图每眼 1024 × 1024，可用于检查投影及近景视差。尚未进行 PICO 实机测试。成片候选为每眼 3840 × 3840，合并后 7680 × 3840，60 fps，正式采样和编码码率待样片验证。
- 这版重点是路线和美术。云海用起伏网格和高度雾近似，瀑布与水面未做流体模拟，青龙和建筑为风格化模型。尚未制作声音或输出动画。整段播放的舒适度、遮挡、细线闪烁和运动连续性需要动态样片检查。
- 4070 Ti SUPER 上可在 Blender 偏好设置的系统选项选择 OptiX，勾选显卡，再将 Cycles 设备设为 GPU 计算。先试一帧，确认显存及耗时。

## 复现单帧

在本目录用 PowerShell 执行。下面的命令只渲染指定时间点，使用已保存的工程。普通截图参数依次为宽度、采样数、一个或多个时间点（秒）。立体截图参数为整数秒、单眼边长和采样数。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup output/Nine_Skies.blend --python-exit-code 1 -P scripts/proof.py -- 1600 9 7 40 65.5 78.75 94.5 118
& $blender -b --factory-startup output/Nine_Skies.blend --python-exit-code 1 -P scripts/stereo.py -- 14 1024 5
& $blender -b --factory-startup output/Nine_Skies.blend --python-exit-code 1 -P scripts/check.py
```

检查脚本每 12 帧采样，沿相机、剑身高度和两侧轨道的近似中心线做分段射线检查。只报告命中物，不能排除所有动态穿插。

需要从头重建时，先另存手工修改。以下命令覆盖 output/Nine_Skies.blend。

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P scripts/build.py
```
