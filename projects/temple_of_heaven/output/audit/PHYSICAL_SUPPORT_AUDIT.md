# 祈年殿模型 · 支撑关系校验与修复

日期：2026-09-08，Blender 5.2.1 LTS。

**已修复本轮确认的几何支撑缺项，定向检查通过。这个结论不等于工程承载力验算通过。** 内部新增的是可隐藏的简化骨架，装饰性内饰仍留待后续；真实榫卯、材料与荷载尚未建模。

## 修复前后

修复前来自提交 `025fd4b` 的模型，数据保留在 [修复前测量](physical_support_audit_before.json)。修复后的实际网格测量见 [当前校验数据](physical_support_audit.json)。

| 部位 | 修复前 | 当前处理与复查 |
| --- | --- | --- |
| 匾额金字 | 三个字背面距蓝底板约42 mm | 字背面贴入底板约0.5 mm，三字接触检查通过，保留向外浮雕 |
| 匾额固定 | 原挂杆接触金框及椽子，但缺少明确固定节点 | 增加承托横木、背部固定片、斜撑、框上固定片和螺栓；两根挂杆分别拆成网格岛检查，均连接金框及具有地面接触路径的背部固定片 |
| 下檐两道梁枋 | 净距190 mm，中间没有承托 | 在两道梁枋之间补实体环形承托，两端均有接触 |
| 中檐斗拱 | 南向样组19节点仅5个连到梁枋，最近断口约15 mm | 加厚连接木块；三层代表组现在均19/19局部连通 |
| 六块御路石 | 每块仅4顶点1面，中心下方约0.875–0.945 m缺实体 | 改为8顶点6面的闭合楔形实体，底面进入下层基础；6块厚度和底部承托检查通过 |
| 台阶石栏 | 108个柱脚中心中40处缺直接承托，间距超过0.1 m | 补阶侧承托石并延长端部覆盖柱脚；108根柱脚的中心和四角，共540个点，在1 mm容差内均有承托 |
| 楼层整体支撑 | 只有12根外檐柱，中上层缺内部骨架 | 增加12根金柱、4根龙井柱、环梁、径向梁、斜撑、曲椽、上层短柱和顶柱；骨架、基础、屋胎与宝顶的217个审计节点均能沿几何接触追踪到地面 |
| 彩画与基层 | 彩画离木基层约40 mm | 改为约0.35–0.5 mm的绘制表层间距，基层为有厚度的环梁；表层仍在基层外，不发生反向穿透 |

新增骨架放在集合 **09 | 简化承重骨架 · 非测绘结构**，匾额固定件统一放在 **05 | 匾额 → 固定件与承托**。12根金柱、4根龙井柱的数量及龙井柱19.2 m高度参考[北京市公园管理中心介绍](https://gygl.beijing.gov.cn/mlgy/mlgy_gyjg01/201912/t20191211_1048233.html)。柱位、梁截面、斜撑和匾额金属件是建模假设，不能当作真实祈年殿节点复原或施工图。

![简化骨架示意；瓦、屋胎、斗拱和门窗在此图中隐藏，局部外檐连接需结合完整模型查看](05_support_frame.png)

## 检查方法与范围

使用 [audit_physical_support.py](../../scripts/audit_physical_support.py) 只读检查保存后的 `.blend`，不通过对象父子关系、名称或同属一个Mesh来假定连接。

1. 读取应用对象变换后的网格，用BVH检查表面相交；用顶点和面中心到另一表面的距离补充间距测量，接触容差1 mm。
2. 斗拱批量网格拆成独立网格岛；每层选一组南向径向构件，共3组、每组含梁枋19个节点。其他方位由生成脚本旋转重复，本次并未逐一测量全部方位。
3. 建立基础、柱、梁、屋胎、宝顶和新增简化骨架的几何接触图。接触边是双向的，只能证明连接连续性，不能推断力的方向或节点抗弯、抗拉能力。
4. 检查御路闭合边和厚度；向下射线检查御路底部及石栏柱脚。射线前先判断采样点是否埋入基础，避免把基础厚度错报为悬空。
5. 匾额的字、板、框、挂杆、固定片分别检查；两根挂杆单独审计，避免同一批量Mesh掩盖断开。

[check_clearances.py](../../scripts/check_clearances.py) 另行通过匾额对屋胎、斗拱、椽飞和封檐板的 **90组定向相交检查**，并检查彩画表层及相邻斗拱的间距。木构搭接、石材埋入基础和瓦片搭接是明确建模的正常连接。当前没有宣称全部百万面网格两两不相交，也没有把局部几何接触等同于真实榫卯。

距离采样是最近表面距离的上界估计，不能保证发现所有边对边的最近距离；几何接触图也没有荷载、摩擦、材料强度、连接刚度或稳定性信息。当前的8类定向缺项计数均为0；这是有限范围内的回归校验，不是“没有任何物理问题”的证明。

当前文件 SHA-256：`7c8819ea29d50bcf69d602e50e632946e25fc5e4a99d522e0a18c001d227a357`。

## 插件是否有用

| 工具 | 可以检查 | 当前限制 |
| --- | --- | --- |
| [3D Print Toolbox](https://extensions.blender.org/add-ons/print3d-toolbox/) | 体积、坏几何、厚度、打印相关网格问题 | 不能自动识别古建传力路径或确认匾额锚固可靠 |
| [Blender自带Rigid Body Constraints](https://docs.blender.org/manual/en/latest/physics/rigid_body/constraints/introduction.html) | 定义质量、碰撞体和关节后，在重力下观察运动与约束行为 | Fixed约束需要人为定义；随意加约束会掩盖悬空，并不能自动验收结构 |
| [Phänotyp](https://github.com/bewegende-Architektur/Phaenotyp) / [参数说明](https://phaenotyp.bewegende-architektur.com/doku.php?id=gui) | 借助PyNite分析简化建筑杆系，设置材料、截面、荷载与支座 | 维护者README目前关注Blender 5.1，本次未验证5.2兼容；需要单独建立结构分析模型 |

本次实际使用自编Blender Python几何计算，未安装插件、未运行有限元。若继续做力学验算，需要明确木材和石材参数、节点性质、自重、风与地震等工况。展示用颜色材质不能代替这些参数。

## 复现

在 `projects/temple_of_heaven` 目录执行：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python-exit-code 1 --python scripts\build_temple.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python-exit-code 1 --python scripts\audit_physical_support.py -- --strict
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python-exit-code 1 --python scripts\check_clearances.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python-exit-code 1 --python scripts\render_views.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background output\Temple_of_Heaven_Qiniandian.blend --python-exit-code 1 --python scripts\render_support_view.py
```

生成脚本覆盖模型，审计脚本只读模型并覆盖当前报告；修复前JSON保留不动。骨架示意图的隐藏操作仅作用于渲染进程，不写回模型。
