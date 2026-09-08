# 北京天坛 · 祈年殿外观模型

用本机 Blender 5.2.1 LTS 制作，可编辑，单位为米。模型范围为祈年殿及三层祈谷坛，内饰留待后续。

## 打开模型

[output/Temple_of_Heaven_Qiniandian.blend](output/Temple_of_Heaven_Qiniandian.blend)

北方为 +Y，主入口朝 -Y，室外地面接近 Z=0。已打包彩画图片和中文字体。默认用材质配色实体视图打开，方便旋转编辑；按小键盘 0 进入相机，F12 渲染。

## 已制作

- 三层圆坛及汉白玉线脚、四向九级石阶、南北御路、栏板、望柱与出水石首。
- 十二檐柱、十二开间、朱红门扇、实体菱形格栅、描金边框与正南入口。
- 三重檐曲面、独立分段筒瓦、瓦当、滴水、底瓦横向接缝。
- 三圈多层斗拱、挑出椽子、蓝绿底金色龙凤彩画；彩画已根据网上实物参考重新绘制为平光贴图。
- 蓝底竖向祈年殿匾、金色透雕框的视觉近似、鎏金宝顶。
- 石坪、日光环境、5个相机。

对象树按台基、殿身、三重檐、匾额、宝顶、简化骨架分组，石坪与摄影照明单列。三重檐各自包含屋面、檐口、斗拱和彩画；匾额可单独管理底板、金字、金框和固定件。集合09可隐藏简化骨架，集合08可隐藏广场。殿身的“内饰预留遮光层”可在制作内饰时移除。批量瓦件保持原网格，在编辑模式可选独立瓦件。完整分组及Shader布局见 [对象树与Shader整理说明](output/audit/SCENE_ORGANIZATION.md)。

## 预览

- `output/01_south_hero.png`：南侧整体与完整台基。
- `output/02_south_elevation.png`：南面建筑主立面。
- `output/03_eaves_detail.png`：斗拱、彩画、瓦当及匾额。
- `output/04_aerial.png`：屋面与台基俯视。

## 重新生成

在本项目目录 `projects/temple_of_heaven` 内执行：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts\build_temple.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python scripts\check_clearances.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python scripts\render_views.py
```

生成脚本将覆盖同名模型；渲染脚本将覆盖同名预览。源图片保存在references，彩画也已内嵌到模型。

新版纹样在`textures/hexicaihua_albedo_v2.png`，完整生成提示词及工具记录在`textures/PROMPT.md`。已改为曲面UV梁枋，移除照片贴片；匾额移到外檐前方，收窄相邻斗拱，台阶斜栏板改为连续网格。`scripts/check_clearances.py`检查匾额与屋胎/斗拱/椽子的相交，以及梁枋表面与底层、相邻斗拱的间距。木构连接、叠瓦搭接、台基埋入等正常接触不作为外观穿模。

## 尺寸与精度

台基直径90.3/79.3/68.2米、高5.2米；外檐柱圈直径24.2米；底层檐口直径32.72米；宝顶最高点38.13米。公开资料存在测量口径差异，屋面各层高度与细部依据照片估算。石刻、斗拱及彩画重复方式是视觉重建，不是测绘或施工级复刻。参数选择、原始来源和照片署名详见 [references/SOURCES.md](references/SOURCES.md)。

## 支撑关系校验

[支撑校验与修复报告](output/audit/PHYSICAL_SUPPORT_AUDIT.md)保留修复前后测量。已贴合三个金字，补匾额固定件、梁枋承托、御路实体、阶侧承托石与简化骨架；三层斗拱代表组均19/19连通，108个石栏柱脚的540个点有承托，骨架等217节点可沿几何接触追踪到地面。90组匾额定向穿模检查通过。这些结果只说明指定范围内的几何连接关系，未做材料、荷载或结构承载力验算。报告附插件说明与复现命令。
