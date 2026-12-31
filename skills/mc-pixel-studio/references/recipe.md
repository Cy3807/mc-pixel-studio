# 配方规范

通用字段为 id（小写英文字母开头，后接小写字母、数字、下划线或短横线，总长 ≤48）、title、kind、prompt、palette。palette 用单字符映射六位十六进制 RGB，不写井号。所有像素矩阵从上到下，每行一个等宽字符串。句点在不同类型中的含义见下。

## model

从 [小狐](../examples/citrus.json)、[企鹅](../examples/snow.json) 或 [灯舍](../examples/lodge.json) 学习配色、表情和部件连接。新作默认 density=16，16 个建模单位对应 16 个纹素。128×128 是存放所有面的图集尺寸。兼容显式的 32、64 密度。

boxes 由 1–128 个轴对齐长方体组成。每个有 name、at（左下前角 x,y,z）、size（宽、高、深）和 mat（底色字符）。坐标是整数，x 向右、y 向上、z 从观者向后。边界为 16 × 24 × 16，箱体最小 1 × 1 × 1，至少共用一个单位面连成整体，不可体积重叠。拆开被穿过的盒子或在表面直接绘制。优先用 20–40 块，图集满时合并同材质部件。

可选 faces 字段按面覆绘。south 是正面，north 为背面，分别是宽 × 高。east 和 west 是右、左面，大小为深 × 高。up 与 down 是宽 × 深。每个维度乘 density / 16，在 palette 模式下，句点保留 mat 底色，其他模式保留原明暗。正面第一列靠左，右面第一列靠前，顶面首行靠后。例：宽 3 高 2、密度 16 的小脸可用 `"faces":{"south":["k.k",".p."]}`。脚本将纵深转换为 Java 坐标。

model.bbmodel 内嵌贴图，可在 Blockbench 打开。model.json 使用独立图集。若接入 Java 资源包，把 atlas.png 复制到 assets/studio/textures/item/作品id.png，把 model.json 放到 assets/studio/models/item/作品id.json。按目标游戏版本另配物品定义和显示变换。

## item 与 block

size 取 16、32、64。画布必须是 size × size。

- [吊坠](../examples/dew.json) 用 art 画单个四向连通的主体，句点透明。outline 可指定一个轮廓色，使用时四周留一格透明，脚本补描边。成品为 art.png。
- [花砖](../examples/jade.json) 用 side 绘制不透明侧面，top、bottom 缺省沿用 side。让纹样跨过左右、上下边界延续，错缝砖行高和循环长度应整除边长。输出 side.png、top.png、bottom.png。preview.png 展示侧面平铺，仍需目视判断接缝。

## 卡通分面与循环动作

卡通新作用 `"finish": "palette"`。脚本逐面填充 mat，再用 faces 画出局部阴影和高光，颜色严格取自 palette，立体受光交给预览器。旧模型支持 `"finish": "facets"`，在大面按左上光分成相邻的明暗区域。省略时沿用原始贴图算法。先以 faces 绘出材质与纹样，再做分面。

需要动作时添加 motion。举例见 [雨林邮差](../examples/courier.json) 和 [偷星学徒](../examples/luna.json)。以下示例让第 0 块在四秒内绕竖轴摇摆。

```json
{"motion":{"seconds":4,"groups":[{"name":"head","parts":[0],"pivot":[8,10,7],"axis":"y","keys":[[0,0],[1,12],[3,-12],[4,0]]}]}}
```

- seconds 为正且不超过 60。groups 最多 64 组，name 用小写字母开头的小写英文、数字、下划线。parts 为 boxes 的零起始索引，每块最多归属一次，未列入的部件固定。parent 可引用先定义的组，子组跟随父组。
- pivot 是配方坐标中的绝对支点。axis 为 x、y、z 时，角度按右手系定义，正 z 朝观者。lift 表示竖直位移。keys 逐项为秒与角度或位移，时间严格递增，首尾覆盖整段且取值相同。线性插值，转折处加中间帧缓入缓出。
- 用 Blockbench 的动画面板打开 motion.bbmodel 检查循环。model.bbmodel 和 model.json 仍为静态。游戏动画需要目标加载器另行支持。
