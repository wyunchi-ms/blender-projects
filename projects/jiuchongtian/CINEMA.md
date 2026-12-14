# 御剑九重天 · 第二版审片

[精修工程](output/cinema/Nine_Skies_Cinema.blend) · [前后对照](output/cinema/Comparison.png)

这版沿用第一版的 120 秒路线、60 fps 时间线和双目相机。工程在 Blender 5.2.1 LTS 中生成，打开时定位在第 421 帧。几何体和材质随文件保存，可以直接将这份 .blend 复制到另一台电脑。

| 位置 | 画面 | 这一帧适合看什么 |
| --- | --- | --- |
| 第 421 帧 | [7 秒 · 晨光出岫](output/cinema/Cinema_7.png) | 山脊轮廓、崖松、远近景的色温和亮度 |
| 第 3841 帧 | [64 秒 · 云海俯冲](output/cinema/Cinema_64.png) | 岩壁裂隙、云层与山腰交叠、轨道辨识度 |
| 第 4726 帧 | [78.75 秒 · 青龙回首](output/cinema/Cinema_78.75.png) | 眼神、口鼻、鳞片、角、须鬃和身体剪影 |

## 编辑

- 第 11 组是天光和云海。体积材质「岚涌」使用三维噪声控制密度和漂移，用发光颜色近似云层内部的散射。为控制 CPU 预览时间，没有模拟多次散射。
- 第 05 组保留了山的位置和主体网格。第 12 组放置崖松。山壁细分后增加岩脊、碎石断层和裂隙，苔色受法线和噪声控制。
- 第 13 组是重新建模的青龙，含龙首、带形态键的躯干、成排鳞片、分叉角、须鬃和爪。鬃毛跟随模型运动，未做逐根动力学模拟。
- 观景相机焦距由 18.5 mm 调为 21 mm。灵气轨道收细，部分法阵和灯笼在渲染中隐藏。VR180 的全景投影不受普通相机焦距影响。

## 复现

这三张图是普通相机的单帧 Cycles 渲染，1600 × 900，最高 12 采样并降噪。没有导出整片，未验证头显中的运动舒适度。体积云、毛发和细线在最终输出前应检查动态稳定性。

在项目目录中运行以下命令即可从保存后的第二版工程复现单帧。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
& $blender -b --factory-startup --python-exit-code 1 output/cinema/Nine_Skies_Cinema.blend -P scripts/cine_proof.py -- 1600 12 7 64 78.75
```

从第一版重新生成时使用下方命令。这一步会覆盖第二版工程，手工修改请预先另存。

```powershell
& $blender -b --factory-startup --python-exit-code 1 output/Nine_Skies.blend -P scripts/cinema.py -- save
```
