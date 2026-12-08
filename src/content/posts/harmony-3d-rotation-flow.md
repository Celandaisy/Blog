---
title: 伪 3D 分层：四个节点到底怎么传数据
published: 2026-12-08
description: "Peg、Ortho Lock、Transformation Limit、TPC 的数据流梳理，以及转 peg 为什么不生效的两种可能。"
image: "/assets/harmony/topview-cam-vs-peg.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

这篇不是教程，是我自己捋思路用的。

你现在的方案是「分层 + billboard + 视差」，转相机没问题，转 master peg 有问题。下面把四个节点各自干什么、能确定什么、还差哪个实验，一条条写清楚。

---

## 先说能确定的三件事

### ① 转相机和转角色，数学上必须等价

画面 = `P · V⁻¹ · M`（投影 · 相机 · 物体）。

- 相机转 θ：`V⁻¹ → V⁻¹·R⁻¹`
- 场景整体转 −θ：`M → R⁻¹·M`

两式一模一样。对整个场景和相机同时施加一个刚体变换，图像逐像素不变。

billboard 也不破坏这个结论：它对齐的是「元素与相机的相对朝向」，场景整体旋转后这个相对朝向不变。

**所以只要你的层永远正对相机，转相机和转 peg 必须得到同一张图。** 不等价，一定是某个节点把东西吃了。

![俯视图对比](/assets/harmony/topview-cam-vs-peg.png)

### ② Ortho Lock 是「绝对朝向」，不是「相对补偿」

官方原文（[Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)）：

> Ortholock forces your drawing layer to always follow the Camera angle. It does not follow its position or zooming level, only the rotation.

拆开看：

| 它做什么 | 后果 |
|---|---|
| 把朝向对齐相机（绝对） | 上游的 3D 旋转会被覆盖掉 |
| 不管位置 | 位置照常跟父级走 → 视差还在 |
| 不管缩放 | 推拉镜头时大小不变 |

这条对我们有利：**它就是你要的 billboard，而且它是"直接设为相机朝向"，不是"算一个补偿量"**。所以上游怎么转，它都会给你掰回来。

顺带一个坑：文档明确写了 **Ortho Lock 放在 symbol 里不生效**（拿不到根场景的相机）。你节点图里有 `group_1-P` 这种容器，得确认 Ortho Lock 不在 symbol 内部。

### ③ 视差确实是 `Δz · sinθ`

正交投影，相机转 θ，深度差 Δz 的两层，画面横向位移差就是 `Δz·sinθ`；透视下是 `Δz·tanθ`。

这解释了：

| Δz | 10° | 20° | 30° |
|---|---|---|---|
| 10 px | 1.7 | 3.4 | 5.0 |
| 30 px | 5.2 | 10.3 | 15 |
| 60 px | 10.4 | 20.5 | 30 |

层间差几十像素，转 20° 就是十几像素的错位 —— 接缝会开。

---

## 四个节点各自的实际职责

| 节点 | 它拿什么 | 它给什么 | 关键点 |
|---|---|---|---|
| **Peg** | 父级变换 | 加了平移/旋转/缩放/切变 | 纯传递，3D 也传 |
| **Ortho Lock** | 父级链 + 相机 | 朝向被设成相机朝向 | 覆盖上游旋转；位置不管 |
| **Transformation Limit** | 整条父链的合成矩阵 | 按比例重建后的变换 | 只对**平移**做比例 |
| **Two-Points Constraint** | 两个 peg 的 pivot | 让子元素跟着这两点 | `Flatten Type` 决定 Z 怎么处理 |

真正需要抠细节的是 TL 和 TPC。

---

## Transformation Limit：能确定的和不能确定的

官方原文（[Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)）：

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

**能确定的**：

- 节点面板里那几个百分比，作用对象是 Translate X/Y/Z、Rotate（2D）、Skew、Scale
- 3D 旋转不在它的比例体系里

**不能确定的**（这点我上一版说话太满）：

> 3D 旋转是「原样透传」，还是「重建时被丢掉」？

文档只说"不负责限制 3D 旋转"，没说清是"不限制所以直接过"还是"不支持所以丢失"。**两种都读得通。**

但它自己的机制暗示了后一种：

```
① 取整条父链的合成矩阵
② 拆成 2D 旋转 + 平移 + 切变 + 缩放
③ 乘比例
④ 重建，交给子级
```

如果第 ② 步只拆得出 2D 旋转，那第 ④ 步重建出来的东西里就没有 3D 旋转 —— 等于丢了。

**这是推理，不是文档原话。** 要靠实验确认：

### 决定性实验

```
Z 全部 = 0
临时把 TL 旁路（父级直连到下面）
转 master peg 的 Y 20°
```

| 结果 | 说明 |
|---|---|
| 旁路后能看到斜切，装回 TL 就没有 | **TL 确实吃了 3D 旋转** |
| 旁路前后一样（都不动） | 不是 TL，问题在别处（见下） |

---

## 如果不是 TL，还有两个嫌疑

### 嫌疑 A：Ortho Lock 放错位置

如果被转的那个 peg 在 Ortho Lock **下面**，那旋转不该被吃（会被保留 → 斜切）。
如果它在 Ortho Lock **上面**，旋转会被覆盖 → 画面不变。

**判断方法**：转一下，看画面是"完全不变"还是"变窄/变斜"。
- 完全不变 → 被覆盖（Ortho Lock 在上）
- 变窄 → 旋转保留（Ortho Lock 在下），只是斜切

### 嫌疑 B：TPC 的 Flatten Type

`Ignore 3D Transform` 会让约束只认 XY。如果你有两个目标点本身带 Z，那约束解出来的位置和画面就会偏。

这一条不影响"转 peg 是否生效"，但会影响"转完对不对齐"。

---

## TPC 的三个 Flatten Type（顺带记一下）

| 值 | 行为 | 什么时候用 |
|---|---|---|
| `Ignore 3D Transform` | 只认两点的 XY，忽略 Z | 纯平面角色 |
| `Allow 3D Transform` | 元素跟着两点在 3D 里旋转 | 目标点真的在 3D 空间动 |
| `Project to Plane` | 限制 2D，但按相机视角投影 3D 位置 | 想有纵深但不改变叠放顺序 |

---

## 为什么分层错位看起来像"转身"

![错位与轮廓](/assets/harmony/multiplier-composite.png)

三层是叠在一起的。一错位，被挡住的层露出来 —— **外轮廓变了**，人才会读成"转了"。

只是平移不算转身，露出新轮廓才算。

---

## 三种能跑起来的结构

### A. 相机驱动（你现在这个是通的）

```
相机（唯一旋转源）
└── 角色全层级（Z 固定）
    └── OrthoLock（每层一个）
```

转相机 → 各层按 Z 错位、朝向不变。**这条路已验证可用。**

### B. 卡片倾斜（想让角色自己在画框里歪）

```
master peg（只做位置 / Z）
└── IK（TPC + TL）
    └── OrthoLock（整个角色一个）
        └── Peg_Tilt（3D 倾斜）
            └── 各部件
```

倾斜发生在 Ortho Lock 之后 → 不会被覆盖。整卡一起歪，不会散。

代价：IK 看不到这个倾斜（它在 TPC 下面）。

### C. 真转身

换图 + Master Controller。跟分层方案无关。

---

## 一句话总结

> 数学上转相机 ≡ 转 peg。
> Ortho Lock 不背锅 —— 它就是把朝向绝对对齐相机。
> 转 peg 不生效，最可能是 **TL 重建时丢掉了 3D 旋转**，但这条需要"旁路 TL"实验确认。

---

## 参考

- [Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)
- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
- 上一篇：[2D 角色的 360° 旋转：换图、形变，与绕不开的接缝](/posts/harmony-360-rotation/)
