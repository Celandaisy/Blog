---
title: 2D 角色的 360° 旋转：换图、形变，与绕不开的接缝
published: 2026-12-06
description: "2D 切割角色要转起来，有三条路线。真正卡住的不是形变能力，而是关节接缝的圆弧性。"
image: "/assets/harmony/joint-seam.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

2D 切割角色要做 360° 旋转，方法不止一种。但不管选哪条路，最后都会撞上同一个问题：**关节接缝**。

这篇把三条路线、形变系统的限制、以及「为什么形变一做，IK 就对不上」讲清楚。

---

## 一、三条路线

| 路线 | 做法 | 角度上限 | 主要成本 |
|---|---|---|---|
| **换图** | 按角度准备多套图，MC 驱动切换 | 理论无限 | 美术量（每角度一张） |
| **形变** | 少量图 + 封套/弯曲变形插值出新轮廓 | 中等 | 权重调校 |
| **平面 + 视差** | 单一角度 + Z 分层 + billboard，用视差伪造纵深 | 约 20~30° | 美术量最低，角度受限 |

三者可以混合：小角度用视差，大角度切图，中间用形变过渡。

---

## 二、形变路线的前提：接缝必须是圆弧

Two-Points Constraint 的官方描述是：**平移、旋转、缩放**画面，让它跟着两个 peg 的 pivot 走。

关键在"旋转"这两个字：它是**绕 pivot 的刚体旋转**，不是变形。

于是接缝要闭合，必须满足：

```
两段的 pivot 就是关节点
接缝是以 pivot 为圆心的圆弧
两段共享同一个圆心和半径
```

只有这三条成立，旋转到任何角度，两段都能严丝合缝地咬合。

![接缝与形变](/assets/harmony/joint-seam.png)

---

## 三、形变介入之后

Envelope 这类封套变形的工作方式是**沿曲线移动顶点**。权重在关节附近必须从"随动"过渡到"静止"，这个过渡带必然让接缝偏离圆弧：

| 过渡带 | 形变效果 | 接缝 |
|---|---|---|
| 窄 | 僵硬，形状跟不上 | 保持圆弧 |
| 宽 | 自然 | 半径失配，露缝或折叠 |

由此得到一个结构性矛盾：

> **形状能变，接缝就保不住；接缝保住，形状就变不动。**

### 为什么表现为「IK 效果不好」

约束并没有失效，它仍在按两个点求解。失效的是画面：

1. 段长由两点距离决定（stretch / squash）
2. 旋转由两点连线方向决定
3. 接缝已不是圆弧，转到一定角度就出现缝或重叠

求解器算的是 peg 的变换，画出来的是变过形的图，两者在接缝处对不上。**约束在数学上成立，在视觉上不成立。**

这也解释了为什么四足角色的腿一转角度就"散"：不是约束算错了，而是接缝本来就不是圆。

---

## 四、形变系统的叠加限制

想把"形变"和"动力学系统"叠在一起，还会撞上第二层限制。

### ① 封套占用了形变通道

一旦某个肢体上了 Envelope，就很难再叠 shape-aware 那类需要保持形状特征的变形。两者对同一批顶点的控制是冲突的。

Harmony 提供了 **Deformer On Deformer** 的处理方式（[官方说明](https://docs.toonboom.com/help/harmony-24/premium/master-controller/use-deformer-on-deformer-wizard.html)），但多级形变叠加后，形状控制会变得难预测：改上层影响下层，调下层又破坏上层的结果。

### ② 位图需要加权变形

文档里有一条明确的限制：**Envelope 默认对位图与贴图效果不佳**，需要用加权变形（[Creating Envelope Deformation Rigs](https://docs.toonboom.com/fr/help/harmony-24/premium/deformation/create-envelope-deformation.html)）。矢量图没这个问题，但一旦用位图素材（贴图、纹理），权重就得额外处理。

### ③ 关节附近的权重是"手工资产"

过渡带的形状没有解析解，只能靠手调。这意味着：

- 每个角度、每个姿势都要单独调
- 加一个新姿势，可能要回调旧姿势的权重
- 改一次骨骼比例，权重全废

这是"高端 rig 看起来完美"背后的真实成本 —— 不是技术难，是**维护量大**。

---

## 五、四种接缝处理

| 方案 | 做法 | 成本 | 风险 |
|---|---|---|---|
| **刚性关节区** | 接缝半径内权重归零，保持圆弧，形变只发生在管身 | 低 | 关节附近偏僵 |
| **关节补片** | 单独一层圆形盖片压住接缝，跟随关节旋转 | 中 | 补片边缘要处理 |
| **关节球** | 关节独立成球体，两段只延伸到球边缘 | 中高 | 对造型要求高 |
| **逐角度维护权重** | 每个角度、每个姿势单独调权重 | 极高 | 难维护，改一处要全改 |

电视动画里最常见的是**关节补片**：目标不是把接缝做完美，而是把它盖住。

---

## 六、人形与四足：为什么会出现两套系统

| | 人形 | 四足（马） |
|---|---|---|
| 肢体截面 | 近似圆柱 | 蹄、掌骨、系部形状各异 |
| 形变幅度 | 小 | 大 |
| 接缝能否保持圆弧 | 基本可以 | 很难 |
| 传统 360 方案 | 可行 | 成本陡增 |

四足动物的腿在不同角度下不是"同一根管子换方向"，而是**换了轮廓**：

- 正面：看不到掌骨，蹄子朝前
- 侧面：能看到系部的楔形、蹄子的侧面轮廓
- 3/4：两者混合，且关节位置不完全对应

轮廓差异越大，需要的形变越大，接缝就越难保持圆弧。这是一个**连锁反应**，不是单独某一处的问题。

所以实际项目里常见两套系统并存：

- **人形**走传统方案：多角度换图 + 封套 + Master Controller
- **四足**走平面方案：单一角度 + Z 分层 + billboard，把"角度变化"交给摄影机视差

---

## 七、传统 360 的完整链路

传统方法能做到"看起来和真转一样"，链路是：

```
相机绕角色转
   ↓
Master Controller 让平面角色反向旋转（永远正对相机）
   ↓
按角度阈值换图（正面 / 3-4 / 侧面 / 背面）
   ↓
封套做角度之间的形状过渡
```

其中 MC 的部分是官方能力，文档写得很直接：

> For example, you can create a slider widget that **rotates your character's rig in 360°**.
>
> —— [About the Master Controller](https://docs.toonboom.com/help/harmony-24/premium/master-controller/about-master-controller.html)

**几何上没有任何限制，限制只在美术量**：每个角度都需要一张图，角度越细，图越多。

---

## 八、平面方案的位置

平面方案（Z 分层 + billboard）走的是另一条路：

- 不做形状插值，只用**部件之间的相对位移**制造纵深
- billboard 保证每张图不被拉斜
- 角度上限大约 20~30°，再大就明显是纸片

它的优势在流程侧：**角色不需要为某个角度预先画图**，镜头可以在动画阶段甚至后期再定。对于背景是 3D 渲染、机位由摄影机数据驱动的管线，这一点比角度上限更重要。

具体实现（节点顺序、Ortho Lock 与 Transformation Limit 的冲突）见上一篇：[Harmony 伪 3D 绑定：IK、billboard 和 Z 深度怎么共存](/posts/harmony-fake-3d/)。

---

## 九、选择清单

做 360 绑定之前先问四句：

1. 肢体截面是否近似圆形？
2. 关节能否做成圆弧？
3. 角度变化是否必须改变轮廓？
4. 形变区能否避开接缝？

前三项都为"是"、第四项能做到 → 传统方案可行。
任一项为"否" → 先考虑补片或球体，或者改用绘图层面的方案。

---

## 十、参考

- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Creating Envelope Deformation Rigs](https://docs.toonboom.com/fr/help/harmony-24/premium/deformation/create-envelope-deformation.html)
- [Using the Deformer On Deformer Wizard](https://docs.toonboom.com/help/harmony-24/premium/master-controller/use-deformer-on-deformer-wizard.html)
- [About the Master Controller](https://docs.toonboom.com/help/harmony-24/premium/master-controller/about-master-controller.html)
