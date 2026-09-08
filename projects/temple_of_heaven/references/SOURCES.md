# 祈年殿外观建模参考

检索日期：2026-09-08。范围为天坛标志性建筑祈年殿及三层祈谷坛；不包含整个天坛公园、皇穹宇、圜丘与配殿。

## 尺寸资料及采用口径

1. [天坛公园官网：祈年殿](https://tiantanpark.cn/scenic_spot_list/detail/1254.html)：坛殿通高约38米，外檐柱间直径约24米。用于区别柱圈直径与出檐直径。
2. [北京市公园管理中心：祈年殿](https://gygl.beijing.gov.cn/mlgy/mlgy_gyjg01/201912/t20191211_1048233.html)：殿身31.6米，台基5.2米，通高36.8米；三层坛径自下而上90.3、79.3、68.2米；外围12根檐柱；南向上檐悬青底金字九龙匾。
3. [北京市公园管理中心：天坛的主体建筑](https://gygl.beijing.gov.cn/whgy/whgy_wsgc/201912/t20191206_885633.html)：给出另一概略口径——殿高38米、直径32米、台高6米，并描述蓝瓦、红柱、鎏金宝顶及三重檐。
4. [北京市文物局《北京文博》相关建筑史资料](https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_362762/10861809/2020090816561436486.pdf)：检索可见殿身直径32.72米与高38米的记录。没有获得可直接用于建模的完整测绘立剖面。
5. [UNESCO 世界遗产说明](https://whc.unesco.org/en/list/881)：确认祈年殿与祭坛在天坛建筑群中的位置与三层圆形建筑形制。

采用：坛径90.3/79.3/68.2米、台高5.2米；外檐柱圈直径24.2米；最大檐口直径32.72米；地面至宝顶38.13米（对照官网约38米）。来源对“殿高”“坛殿通高”“殿身直径”并不统一，不能把本模型这些组合参数误称为同一份测绘成果。

## 实际使用的照片

- `qiniandian_overall_G41rn8.jpg`：[Beijing 2006 3-1](https://commons.wikimedia.org/wiki/File:Beijing_2006_3-1.jpg)，G41rn8，2006，CC BY-SA 4.0。用于整体曲线、三层相对比例、栏杆和台阶观察。原图保存，未用于模型贴图。
- `qiniandian_front_detail.jpg`：[Jooinn 正面近照](https://jooinn.com/beijing-temple-of-heaven-park.html)。用于观察三层檐下斗拱、瓦当、窗格、匾额悬挂位置。仅参考，未用于模型贴图；分享照片时请核查该站许可。
- `painted_dragon_Hermann_Luyken_CC0.jpg`：[2014.09.29.165744 Ornaments Temple of Heaven Bejing](https://commons.wikimedia.org/wiki/File:2014.09.29.165744_Ornaments_Temple_of_Heaven_Bejing.jpg)，Hermann Luyken，2014-09-29，[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。近照展示真实龙凤和玺彩画。仅保留为参考；第二版已移除照片裁片材质。
- `hexicaihua_exhibition_reference.jpg`：[北京日报：观展“锦色”万千——原来你是这样的和玺彩画](https://xinwen.bjd.com.cn/content/s62c6ae11e4b0c2cdf0a3a643.html)。图片为“祈年殿一层明间”彩画展品，展示蓝绿底、金色龙凤纹、枋心和折线边框。仅用于研究及生成时的风格参考，不作为成品贴图直接使用。

## 第二版原创贴图

按用户要求，使用内置imagegen参考彩画展品重新绘制平光蓝绿金色纹样，保存为`textures/hexicaihua_albedo_v2.png`。实得2172×724像素，上下各一个横向梁枋条纹，分别为双龙与双凤中心纹。曲面UV直接贴合圆形梁枋，不再用平面照片贴片。金色区域由颜色掩膜控制金属度；模型光照独立于贴图。完整提示词及工具方式见`textures/PROMPT.md`。

## 精度范围

已按资料约束主尺寸，结合照片重建轮廓。各重檐高度、屋面举折、出檐深度、瓦件数量、斗拱层数与构件截面、门扇宽度、望柱数量、石刻纹样均为可编辑的视觉近似。斗拱不是逐榫卯的施工结构；石栏与御路用简化卷云浮雕表达，没有声称逐件雕刻复原。彩画为重新绘制的有限纹样重复，不是逐开间原样复制。内部暂不制作。
