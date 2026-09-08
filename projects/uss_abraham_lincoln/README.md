# 美国亚伯拉罕·林肯号航空母舰 · CVN-72

使用本机 Blender 5.2.1 LTS 建立的可编辑外观模型。

## 打开

[output/USS_Abraham_Lincoln_CVN72.blend](output/USS_Abraham_Lincoln_CVN72.blend)

尺寸采用米，船艏朝 +X，左舷朝 +Y，水线为 Z=0。主体飞行甲板约 333 × 76.8 米。模型包括水下船体，未制作内部舱室。

## 内容

- 船体、红色防污漆、水线带、舭龙骨、四轴螺旋桨与舵。
- 不对称飞行甲板、斜角着舰区、四条弹射器、挡焰板、四组拦阻索、四个舷侧升降机。
- 几何甲板标线、72 编号、系留点、甲板边缘安全网、悬挑支架与通道。
- 多层舰桥、窗框、Pri-Fly、舰岛编号、桅杆、雷达、卫星通信罩、天线、梯子与护栏。
- 救生筏、舷侧开口、通风格栅、锚、舰载小艇、自卫武器外形及光学助降设备。
- 15 架简化 F/A-18、1 架简化 E-2、牵引车与消防车。
- 4 个相机及摄影棚灯光，程序化材质，无外部纹理依赖。
- 外伸通信平台及支撑、舰岛管线、甲板接地区轮胎痕迹、细部船壳板缝。

集合 `01`–`10` 为模型。隐藏集合 `90 | Presentation studio` 即可移除地面及灯光；`91 | Cameras` 包含整体、右舷、俯视和舰岛特写相机。舰载机位于集合 `07`，可整体隐藏。

打开时使用材质配色的实体视图，方便流畅编辑。摄影棚物体在编辑视口中隐藏，最终渲染仍保留灯光和地面。按小键盘 0 可切换相机视图，按 F12 渲染当前相机。

## 预览图

- `output/01_hero_port_bow.png`：左舷前方整体。
- `output/02_starboard_quarter.png`：右舷后方整体。
- `output/03_flight_deck_plan.png`：飞行甲板正投影。
- `output/04_island_detail.png`：舰岛外侧特写。

## 重新生成

在本项目目录 `projects/uss_abraham_lincoln` 内用 PowerShell 执行：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts\build_lincoln.py
```

追加 `-- --no-render` 可只生成模型。脚本会覆盖输出目录中同名的模型文件。

生成四张最终视图：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\USS_Abraham_Lincoln_CVN72.blend --python scripts\render_views.py
```

来源、参考图片和具体精度范围见 `references/SOURCES.md`。这是公开参考基础上的外观重建，不是工程级精确复刻。
