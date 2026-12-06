---
title: Harmony 伪 3D 绑定：IK、billboard 和 Z 深度怎么共存
published: 2026-12-06
description: "2D 角色要永远正对相机，部件又要能 3D 倾斜 —— 卡了三天，最后发现只是两个节点谁在上面。"
image: "/assets/harmony/hierarchy.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

先说结论，省得你跟我踩一样的坑：

**IK 和 Transformation Limit 活在 2D 里，Ortho Lock 是 3D 的门 —— 2D 的先算完，再进 3D 的门。**

![两种顺序，结果相反](/assets/harmony/hierarchy.png)

---

## 我想要的效果

角色是 2D 切割的，但想让它在镜头转动时**不变形**（永远正对相机），同时各部件还能有点 3D 倾斜，做出角度差。

所以给每个部件都加了：

- **Ortho Lock**（让它永远面朝相机）
- **Two-Points-Constraint** 做 IK
- **Transformation-Limit** 分配变换

结果：

- 转 peg → 好好的
- 转相机 → 腿直接散架

---

## 踩坑过程（基本是错误示范）

**第一反应**：是不是 Z 轴排开的锅？

算了一下，正交投影下相机转 θ，z = -d 的层会横向位移 `d·tanθ`。z = -200 转 15°，就是 54 像素。**确实是个大问题**，但把所有 Z 压到 0 之后，还是散。

**第二步**：是不是 TPC 的 `Flatten Type: Ignore 3D Transform` 惹的？

名字看起来太可疑了，"忽略 3D 变换"，那改成保留 3D 不就行了？结果这个参数**只管平移，根本不管旋转**，改完毫无变化。

**第三步**：去翻官方文档，一眼看到这行：

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

—— 是 Transformation Limit 的锅。

**第四步**：把 Ortho Lock 挪到 Transformation Limit **下面**。相机问题解决了。

**第五步**：转 peg 又没反应了。因为 billboard 会把它上面所有 3D 旋转归零。

**第六步**：在 Ortho Lock 下面再加一个 peg 专做倾斜。全好了。

---

## 四条底层规则

### ① 相机不在场景图里

这条最容易搞错。

| | 转 peg | 转相机 |
|---|---|---|
| 改变了什么 | 物体在场景里的位置和朝向 | **什么都没改**，只改了投影 |
| 会往下传吗 | 会，子级全跟着 | **不会** |
| 约束能感知吗 | 能 | **完全感知不到** |

所以「转相机 = 在顶上再加一个 peg」这个类比**不成立**。

### ② 下面的变换传不上去

场景图单向：父级影响子级，反过来不行。

**IK 只看得到它上面的东西。** 你在约束下面改 Z，IK 完全不知道。

### ③ Transformation Limit 不支持 3D 旋转

它靠"把父级矩阵拆开、按百分比重算、再重建"工作。2D 下拆分是唯一的，3D 下不是：

- 欧拉角有万向锁，`(30°, 0°, 0°)` 的 50% 没有定义
- 四元数更没有"每个通道给个百分比"这回事

所以它干脆只做平移。

### ④ Ortho Lock 会把上面的 3D 旋转归零

billboard 的职责就是"让画面永远正对相机"。它在的时刻，上游任何 3D 旋转都会被当成"偏离"纠正掉。

- 放在它**上面**的倾斜 → 没反应
- 放在它**下面**的倾斜 → 保留

---

## 正确层级

```
Peg（位置 / Z 平移）
└── Two-Points-Constraint      ← IK 在平面里解
    └── Transformation-Limit   ← 只看到 2D 变换
        └── OrthoLock          ← 3D 朝向在这里才产生
            └── Peg_Tilt       ← 3D 倾斜放这里
                └── Deformation
                    └── 画面
```

**三种变换分别放哪：**

![三种变换放哪一层](/assets/harmony/matrix.png)

| 变换 | 放哪 | 原因 |
|---|---|---|
| 位置 / Z 平移 | TPC 之上（或之下也行） | 不参与 XY 求解 |
| 3D 倾斜（X/Y） | Ortho Lock **之下** | 上面会被归零 |
| 2D 旋转（Z 轴） | 任意 | billboard 不管平面内旋转 |

> Z 要额外注意：**同一个肢体必须用同一个 Z**。Z 不同，相机一转各部件按 `d·tanθ` 各自漂移，关节就被拉开了。

---

## Two-Points-Constraint 里值得关注的选项

它的作用：让画面跟着两个 peg 的 pivot 动，自动做拉伸挤压。

| 选项 | 原理 | 什么时候调 |
|---|---|---|
| **Active** | 影响百分比 | 做开关/衰弱 |
| **Volume Modifier** | 拉伸挤压时保宽度。100 = 挤压变宽、拉伸变窄；0 = 宽度恒定 | 弯曲时的体积感 |
| **Volume Max / Min** | 宽度上下限 | 防止压成一条线或鼓成球 |
| **Distance Max / Min** | 距离超阈值就停止变形 | 防过度伸展 |
| **Skew Modifier** | 0 = 靠旋转跟随；100 = 靠切变跟随 | 想更"软"就用切变 |
| **Smoothing** | 到极限后给一段缓冲，逐渐停住 | 防突然卡死 |
| **Point Balance** | 超距时卡主点还是副点 | 控制哪头不动 |
| **Flatten Type** | 见下 | |
| **Transform Type** | 主 peg 的缩放/旋转要不要传到画面 | 主 peg 有额外变换时 |
| **Primary Port** | 哪个口是主点 | 左右腿各设一次 |

### Flatten Type 三个值

| 值 | 行为 |
|---|---|
| `Ignore 3D Transform` | 只认两点 XY，**完全忽略 Z**（默认） |
| `Allow 3D Transform` | 让画面跟着两点在 3D 空间旋转 |
| `Project to Plane` | 仍是 2D，但按相机视角投影 3D 位置，看起来有纵深 |

想"随 3D 目标转" → 用 `Allow 3D Transform`。
想"永远平面但跟着动" → `Ignore 3D Transform`。

---

## Transformation-Limit 里值得关注的选项

| 选项 | 说明 |
|---|---|
| **Active** | 整体影响百分比 |
| **Translate X/Y/Z** | 父级平移的传递百分比 |
| **Rotate** | 父级 2D 旋转的传递百分比 |
| **Skew / Scale X / Y** | 对应通道，0 = 完全阻断 |
| **Allow Flipping** | 负缩放时是否跟着翻 |
| **Uniform Scale** | 平均 XY，保比例 |
| **Ignore Parents** | 从第几层父级开始不算数 |
| **Flatten Type** | **只影响平移**的 3D 处理 |
| **Skew Type** | 切变怎么参与旋转 |
| **Control Position** | 它自己的 pivot，变换绕哪点重算 |

文档里有句很关键：它处理的是**整条父级链合成后的变换**，不是只有直接父级。想只取其中几层，用 middle port 或 `Ignore Parents`。

---

## 关节接缝、形变与 IK 的关系

前面的章节讲的是节点顺序。但真正限制"能不能用传统 360 方案"的，是**关节接缝**。

### 前提：IK 的旋转是刚性的

Two-Points Constraint 的官方描述是：把画面平移、旋转、缩放，让它跟着两个 peg 的 pivot 走。

这里的旋转是**绕 pivot 的刚体旋转**，不是变形。于是：

```
两段的 pivot 就是关节点
接缝必须是以 pivot 为圆心的圆弧
两段共享同一个圆心和半径
```

只有这三条成立，旋转时接缝才严丝合缝。

### 形变介入之后

Envelope 这类封套变形的工作方式是**沿曲线移动顶点**，权重在关节附近必须从"随动"过渡到"静止"。这个过渡带必然让接缝偏离圆弧：

| 过渡带 | 形变效果 | 接缝 |
|---|---|---|
| 窄 | 僵硬，形状跟不上 | 保持圆弧 |
| 宽 | 自然 | 半径失配，露缝或重叠 |

由此得到一个结构性矛盾：

> **形状能变，接缝就保不住；接缝保住，形状就变不动。**

### 为什么表现为"IK 效果不好"

IK 本身没有失效，它仍在按两点求解。失效的是画面结果：

1. 段长由两点距离决定（stretch / squash）
2. 旋转由两点连线方向决定
3. 接缝已不再是圆弧，旋转到一定角度就出现缝或折叠

求解器算的是 peg 的变换，画出来的是变过形的图，两者在接缝处对不上。**约束在数学上成立，在视觉上不成立。**

### 四种工程处理

| 方案 | 做法 | 成本 | 风险 |
|---|---|---|---|
| 刚性关节区 | 接缝半径内权重归零，保持圆弧，形变只发生在管身 | 低 | 关节附近偏僵 |
| 关节补片 | 单独一层圆形盖片压住接缝，跟随关节旋转 | 中 | 补片边缘要处理 |
| 关节球 | 关节独立成球体，两段只延伸到球边缘 | 中高 | 对造型要求高 |
| 逐角度维护权重 | 每个角度、每个姿势单独调权重 | 极高 | 难维护，改一处要全改 |

电视动画里最常见的是**关节补片**：目标不是把接缝做完美，而是把它盖住。

### 角色形态决定方案

| | 人形 | 四足（马） |
|---|---|---|
| 肢体截面 | 近似圆柱 | 蹄、掌骨、系部形状各异 |
| 形变幅度 | 小 | 大 |
| 接缝能否保持圆弧 | 基本可以 | 很难 |
| 传统 360 方案 | 可行（MC + 换图 + 封套） | 成本陡增 |

四足动物的腿在不同角度下不是"同一根管子换方向"，而是**换了轮廓**：正面看不到掌骨，侧面能看到系部的楔形，3/4 是两者混合且关节位置不完全对应。

所以实际项目里常见**两套系统并存**：

- 人形走传统方案：多角度换图 + 封套 + Master Controller
- 四足走平面方案：单一角度 + Z 分层 + billboard，把"角度变化"交给摄影机视差，而不是形状插值

### 判断清单

做 360 绑定之前先问四句：

1. 肢体截面是否近似圆形？
2. 关节能否做成圆弧？
3. 角度变化是否必须改变轮廓？
4. 形变区能否避开接缝？

前三项都为"是"、第四项能做到，传统方案可行；
任一项为"否"，先考虑补片或球体，或者改用绘图层面的方案。

### 参考

- [Creating Envelope Deformation Rigs](https://docs.toonboom.com/fr/help/harmony-24/premium/deformation/create-envelope-deformation.html) —— 文档说明 Envelope 默认对位图与贴图效果不佳，需改用加权变形
- [Using the Deformer On Deformer Wizard](https://docs.toonboom.com/help/harmony-24/premium/master-controller/use-deformer-on-deformer-wizard.html) —— 多级形变叠加的处理方式

---

## 排错速查

| 症状 | 先查什么 |
|---|---|
| 转相机时部件散开 | Z 差 × tanθ，缩小 Z 或一肢体一 Z |
| 转相机时关节脱开 | Transformation Limit 是否在 Ortho Lock 之下（应该在上面） |
| 转 peg 没反应 | 这个旋转是不是在 Ortho Lock 之上（应放下） |
| 腿卡在某个角度 | Distance Min/Max 触发，或百分比顶到极限 |
| 拉伸时宽度爆炸 | Volume Max / Min |

---

## 最后

这套东西折腾了三天，最后改动只有**一行**：把 Ortho Lock 从 IK 上面挪到下面。

写下来主要是提醒自己：**以后先查文档，再推理。**

我一开始花了很多时间去猜 `Flatten Type`，结果那个参数跟 3D 旋转毫无关系 —— 文档里一句话就写清楚了。

参考：

- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
