# 方块画室 · mc-pixel-studio

用一句话描述一个小摆件、一枚背包图标或一块铺地砖。支持 Skill 的助手负责设计，Python 工具把像素配方做成可编辑模型和贴图。

- 不收集他人数据。[本地处理范围](PRIVACY.md)
- 源码与发布包一致，所有配方和导出逻辑均可阅读。
- 没有自动更新，可自行核对版本后手动替换。[安全说明](SECURITY.md)

[下载离线画室](https://github.com/Cy3807/mc-pixel-studio/releases/download/v1.0.0/studio-offline.zip) · [29 件作品的提示词与配方](gallery/prompts.md) · [下载 Skill 和成品](https://github.com/Cy3807/mc-pixel-studio/releases/tag/v1.0.0)

解压离线画室，打开 `studio/index.html`，可浏览全部作品、复制提示词、下载配方。在「3D 动作展柜」里拖动旋转，点选单件可下载带动画的 GLB。

![像素旅行记 · 云端邮航、鲸歌海岸、樱花铃祭](gallery/voyage.gif)

## 开始创作

将 [skills/mc-pixel-studio](skills/mc-pixel-studio) 整个文件夹放入助手支持的 skills 目录，重新加载后输入下面任一提示词。也可下载源码，在仓库根目录直接运行。需要 Python 3.9 或更高版本，建议使用虚拟环境。

```sh
python3 -m pip install -r skills/mc-pixel-studio/requirements.txt
python3 skills/mc-pixel-studio/scripts/studio.py skills/mc-pixel-studio/examples/pilot.json out
```

用 Blockbench 打开 out/pilot/motion.bbmodel。精确复现用下方 JSON，换主题时复制提示词改写即可。相同环境和配方的输出可逐字节复现，单独重跑文字创作会有差异。工具在本地读取指定的 JSON，写入输出目录下以作品 ID 命名的新文件夹，不联网。再次运行请选择新的输出目录。

## 原生 16× 卡通套组

新作以每方块边长 16 个像素为基准。角色与道具按 1 格 1 像素设计，图标和方块为 16×16。卡通新作以同色系中间色表现明暗。

[像素旅行记的六份配方](skills/mc-pixel-studio/references/chibi.md#像素旅行记)包括云端邮航、鲸歌海岸、樱花铃祭。每套角色和道具共用色板，提供四秒循环动作。

[三间小铺的十二份配方](skills/mc-pixel-studio/references/chibi.md)包括莓果甜品屋、蘑菇邮局和月亮杂货铺。每组有带循环动作的角色与配套道具、物品图标和平铺方块，可在相应配方文件中复制 prompt 字段。

## 其他创作配方

![木作、工业和东方建筑三组模型与材质](gallery/collection.png)

### [胡桃木唱机](skills/mc-pixel-studio/examples/vinyl.json)

> \$mc-pixel-studio 写实木作系列。做一台中古黑胶唱机，置于胡桃木矮柜上。长直拼板、下沉式双抽屉、细黄铜拉手和四只深色脚。黑色唱盘留一圈沟槽，右侧银灰唱臂，合理比例。仅一处金属高光，干净的木色分面，不加眼睛、卡通描边或随机旧化。16×，导出静态模型和贴图。

### [北港电源箱](skills/mc-pixel-studio/examples/relay.json)

> \$mc-pixel-studio 冷调工业系列。做一台便携外勤电源，深蓝灰钣金、凸出的四角防撞护板、顶部提梁、前置青色电量表、右侧百叶散热片、少量橙色警示锁扣。阳极氧化金属以平直高光分面，线条成组，拒绝锈点、脏污、拟人表情和霓虹泛光。16×。

### [雪后院门](skills/mc-pixel-studio/examples/court.json)

> \$mc-pixel-studio 东方建筑系列。白墙黛瓦的小院门，真实榫卯比例，深灰层叠瓦垄、挑檐、细朱漆门柱、格栅双扇和一点黄铜门钉，墙脚有石阶。用大片留白、直线阴影表现安静的冬日，不加卡通表情、花饰和斑驳噪点。16×。

### [胡桃木拼板](skills/mc-pixel-studio/examples/walnut.json)

> \$mc-pixel-studio 画 16×16 方块材质，写实木作胡桃木拼板，横向错缝，沉稳暖棕，沿木纹留两三道顺纹色带。采用连续干净的同色阶，拒绝黑描边、随机噪点和脏污。三个面一致、不透明、可平铺，附九宫格预览。

### [钛灰风栅](skills/mc-pixel-studio/examples/vent.json)

> \$mc-pixel-studio 画 16×16 方块材质，冷调工业散热格栅，深灰蓝壳体，横向百叶，左下角一条极小的橙色警示线。采用连续干净的同色阶，拒绝黑描边、随机噪点和脏污。三个面一致、不透明、可平铺，附九宫格预览。

### [青瓦叠铺](skills/mc-pixel-studio/examples/tiles.json)

> \$mc-pixel-studio 画 16×16 方块材质，东方建筑青灰筒瓦，纵向瓦垄错落受光，四格一组，接缝压暗，素净无杂色。采用连续干净的同色阶，拒绝黑描边、随机噪点和脏污。三个面一致、不透明、可平铺，附九宫格预览。

### [橘子不分你](skills/mc-pixel-studio/examples/pilot.json)

> \$mc-pixel-studio 做一只坐着的橘红小狐狸，双爪搂住一颗带绿叶的金橘。黑耳尖、奶油白双颊、湿润的深棕眼睛和粉色腮红，右边竖起白尖大尾巴。头顶再冒一对小叶子。16× 像素密度，背面有深色毛纹，底部压暗。导出可编辑模型、图集和正反预览。

### [冰莓小掌柜](skills/mc-pixel-studio/examples/snow.json)

> \$mc-pixel-studio 做一只戴薄荷蓝毛线帽的圆滚滚小企鹅，围着珊瑚红条纹长围巾，翅膀端着一杯叠了奶油和两颗蓝莓的冰沙。深海蓝羽毛，奶白脸，金黄小脚，帽尖白绒球。16× 像素密度，背面有针织花纹。交付模型和双面预览。

### [春夜灯舍](skills/mc-pixel-studio/examples/lodge.json)

> \$mc-pixel-studio 做一盏小小的东方庭院石灯。深青色的两层翘檐像展开的翅膀，金色脊饰，暖橙透光窗上是菱形格栅，石座长苔，左侧斜伸一枝粉色樱花。16× 像素密度，背面也做窗花。导出模型和预览。

### [露珠吊坠](skills/mc-pixel-studio/examples/dew.json)

> \$mc-pixel-studio 画一枚 16×16 背包物品，黄铜小环挂着翡翠色水滴吊坠，中心是星形高光，底部压深蓝，外缘一像素墨色描边，背景透明。导出 PNG。

### [青苔花砖](skills/mc-pixel-studio/examples/jade.json)

> \$mc-pixel-studio 画一块 16×16 青瓷庭院砖，侧面是半砖错缝的小青砖，带苔绿亮边。顶面用金色花心和菱形回纹，底面保留素砖。三个面全不透明，横纵连续平铺，附九宫格预览。

## 编辑与验证

按[配方规范](skills/mc-pixel-studio/references/recipe.md)改动 palette、boxes 或逐行像素。用 `python3 -m unittest discover -s tests -v` 检查导出、错误处理和复现。Java 模型为静态长方体，含 motion 的配方另附可编辑的 Blockbench 动画工程 motion.bbmodel。默认 16×，兼容已有的 32×、64× 配方。成品需要自行接入目标资源包。

公开仓库从首次发布快照开始。[参与方式](CONTRIBUTING.md) · [源码 MIT](LICENSE) · [作品与名称](ASSETS.md) · [第三方组件](THIRD_PARTY_NOTICES.md)

作者 [Cy3807](https://github.com/Cy3807)
