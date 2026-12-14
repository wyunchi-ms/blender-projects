# Blender Projects

使用 Blender 5.2.1 LTS 制作的可编辑模型与动画。每个项目独立保存 Blender 工程、生成脚本和使用说明，尺寸单位均为米。

## 项目

| 项目 | 模型 | 说明 |
| --- | --- | --- |
| [御剑九重天 · 破界](projects/jiuchongtian/) | [Blender 动画工程](projects/jiuchongtian/output/cinema/Nine_Skies_Rush.blend) | 2 分钟第一人称御剑飞行，含 VR180 相机、GPU 试渲说明和 2D 传送预览脚本 |
| [北京天坛 · 祈年殿](projects/temple_of_heaven/) | [下载 .blend](projects/temple_of_heaven/output/Temple_of_Heaven_Qiniandian.blend) | 三重檐、蓝琉璃瓦、斗拱、原创蓝绿金色彩画、三层祈谷坛；内饰待后续制作 |
| [林肯号航空母舰 · CVN-72](projects/uss_abraham_lincoln/) | [下载 .blend](projects/uss_abraham_lincoln/output/USS_Abraham_Lincoln_CVN72.blend) | 船体、飞行甲板、舰岛、舰载机及外部设施；无内部舱室 |
| [颍川 · 战后](projects/yingchuan/) | [Blender 动画工程](projects/yingchuan/output/Yingchuan_Night.blend) | 2 分 32 秒、18 镜头低多边形动画，含运镜与中文字幕；MP4 可用脚本导出 |

### 北京天坛 · 祈年殿

![祈年殿整体](projects/temple_of_heaven/output/01_south_hero.png)

[支撑校验与修复报告](projects/temple_of_heaven/output/audit/PHYSICAL_SUPPORT_AUDIT.md) · [檐部彩画近景](projects/temple_of_heaven/output/03_eaves_detail.png) · [原创贴图](projects/temple_of_heaven/textures/hexicaihua_albedo_v2.png) · [尺寸与参考来源](projects/temple_of_heaven/references/SOURCES.md)

### 林肯号航空母舰 · CVN-72

![林肯号整体](projects/uss_abraham_lincoln/output/01_hero_port_bow.png)

[甲板俯视](projects/uss_abraham_lincoln/output/03_flight_deck_plan.png) · [舰岛近景](projects/uss_abraham_lincoln/output/04_island_detail.png) · [尺寸与参考来源](projects/uss_abraham_lincoln/references/SOURCES.md)

### 颍川 · 战后

根据《三国演义》情节制作的低多边形夜战动画：刘备、关羽、张飞赶赴颍川，见过皇甫嵩、朱儁后连夜返回广宗。片长 2 分 32 秒，18 个分镜拆为 20 个实际切镜，包含骑兵动作、摄影机运动、人物标签和 36 段中文字幕。对白、旁白和音效提示均以字幕呈现，视频无声。

[Blender 工程](projects/yingchuan/output/Yingchuan_Night.blend) · [渲染与导出说明](projects/yingchuan/README.md) · [生成脚本](projects/yingchuan/scripts/build_scene.py) · [字幕](projects/yingchuan/output/Yingchuan_Night.srt) · [镜头时间表](projects/yingchuan/output/shot_manifest.json)

仓库保存动画源文件；MP4、逐帧图片和预览保留在本地，可用脚本重新生成。视频导出规格为 960×540、24 fps；动画按 12 fps 采样。

## 目录约定

```text
projects/
├── jiuchongtian/
│   ├── README.md
│   ├── scripts/       # 场景生成、双目试渲、2D 传送预览和声音合成
│   └── output/        # 工程与精选静帧
├── temple_of_heaven/
│   ├── README.md
│   ├── scripts/       # 生成、渲染、穿模及支撑校验脚本
│   ├── references/    # 参数来源、参考照片及署名
│   ├── textures/      # 原创彩画贴图及生成提示词
│   └── output/        # 最终模型、预览及检查报告
├── uss_abraham_lincoln/
│   ├── README.md
│   ├── scripts/
│   ├── references/
│   └── output/
└── yingchuan/
    ├── README.md
    ├── scripts/       # 建模、运镜、渲染、编码及校验脚本
    └── output/        # 提交 .blend、字幕和镜头时间表
```

日志、Blender 自动备份及临时文件仅保留在本地，不提交。天坛和航母项目保存模型、贴图及精选预览；颍川项目仅提交源文件，忽略逐帧图片、预览、视频、分镜总览及生成的校验报告。

## 使用

```bash
git lfs install
git clone https://github.com/wyunchi-ms/blender-projects.git
```

模型文件 `*.blend` 使用 Git LFS 存储，克隆前需安装 Git LFS。已有本地仓库请运行 `git lfs install` 和 `git lfs pull` 下载模型实体。预览图、贴图和脚本仍由普通 Git 跟踪。直接下载 GitHub 源码 ZIP 时可能只得到模型的 LFS 指针文件，建议使用上述克隆方式。

新增或更新 `.blend` 后照常执行 `git add`、`git commit` 和 `git push`，Git LFS 会通过推送钩子上传模型。此次配置只迁移当前模型及后续版本，旧提交中的模型仍保留在 Git 历史中。

用 Blender 打开相应项目 `output/` 下的 `.blend`。天坛贴图及中文字体已打包；可切换到材质预览查看贴图，或按 F12 渲染。生成脚本的具体运行方式见各项目 README。脚本从自身位置解析项目目录，因此移动项目文件夹后仍可运行。

推荐使用 Blender 5.2.1 LTS。当前重建命令以 Windows PowerShell 为例；天坛生成脚本使用 `C:/Windows/Fonts/simkai.ttf`，在其他系统重新生成时需配置可用的中文字体路径。

## 许可与来源

保留仓库原有 [MIT License](LICENSE)。第三方参考照片与嵌入字体保留其原有权利和许可，不能据此视为 MIT 授权；各项目 `references/SOURCES.md` 列有照片来源、署名与已知许可。原创彩画贴图的工具及提示词记录在 [textures/PROMPT.md](projects/temple_of_heaven/textures/PROMPT.md)。

天坛和航母模型依据公开尺寸与照片进行外观重建，细部精度范围见各项目说明。颍川动画按提供的故事分镜演绎，不作为史实考据。
