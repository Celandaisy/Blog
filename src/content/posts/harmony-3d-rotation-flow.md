---
title: 调查报告：分层 billboard rig 的转 peg 失效问题
published: 2026-12-08
description: "对 Peg / Ortho Lock / Transformation Limit / TPC 的数据流核查，列出已确认事实、候选原因与判别实验。"
image: "/assets/harmony/topview-cam-vs-peg.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

这是一份调查记录，不是教程。

起因是一套 Harmony 里的分层 billboard rig：角色拆成若干平面沿 Z 排开，每层正对相机，希望转相机或转角色都能产生视差。现象是「转相机正常，转 master peg 不生效」。下面是核查结果，按证据强度分级。

---

## 一、已确认的事实

### 1. 数学上，转相机与转场景等价

画面由三项决定：`图像 = P · V⁻¹ · M`。

- 相机转 θ：`V⁻¹ → V⁻¹ · R⁻¹`
- 场景整体转 −θ：`M → R⁻¹ · M`

两式相同。对整个场景与相机施加同一个刚体变换，图像逐像素不变。

billboard 不破坏该结论：它对齐的是「元素与相机的相对朝向」，场景整体旋转后相对朝向不变。

**推论**：只要每层始终正对相机，转相机与转 peg 必须产生相同的相对几何，差别只能是整体平移。

![俯视图对比](/assets/harmony/topview-cam-vs-peg.png)

### 2. Ortho Lock 是「绝对朝向对齐相机」

官方原文（[Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)）：

> Ortholock forces your drawing layer to always follow the Camera angle. It does not follow its position or zooming level, only the rotation.

拆解：

| 行为 | 后果 |
|---|---|
| 朝向被设为相机朝向（绝对） | 上游 3D 旋转被覆盖 |
| 不跟随位置 | 位置照常跟父级 → 视差保留 |
| 不跟随缩放 | 推拉不改变大小 |

这条对方案有利：它正是所需的 billboard，且实现方式是「直接设置」而非「计算补偿量」。

另有一条官方限制：**Ortho Lock 放在 symbol 内不生效**（取不到根场景相机）。节点结构中的 `group_*` 容器需确认是否属于 symbol。

### 3. 视差量 = Δz · sinθ（正交）/ Δz · tanθ（透视）

| Δz | 10° | 20° | 30° |
|---|---|---|---|
| 10 px | 1.7 | 3.4 | 5.0 |
| 30 px | 5.2 | 10.3 | 15.0 |
| 60 px | 10.4 | 20.5 | 30.0 |

这说明两件事：视差强度由层间 Z 差直接决定；同一批数字也决定了接缝开口的宽度。

---

## 二、节点数据流

| 节点 | 输入 | 输出 | 对 3D 旋转的处理 |
|---|---|---|---|
| Peg | 父级变换 | 平移/旋转/缩放/切变 | 传递 |
| Ortho Lock | 父级链 + 相机 | 朝向 = 相机朝向 | 覆盖 |
| Transformation Limit | 整条父链的合成矩阵 | 按比例重建的变换 | **待验证**（见下） |
| Two-Points Constraint | 两个 peg 的 pivot | 子元素跟随两点 | 由 Flatten Type 决定 |

需要重点核查的是 Transformation Limit 与 Two-Points Constraint。

---

## 三、候选原因

### 候选 A：Transformation Limit 重建时丢失 3D 旋转

**证据强度：中（机制推理，未证实）**

官方原文（[Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)）：

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

文档说明它「不负责限制 3D 旋转」，但未说明 3D 旋转是**透传**还是**丢弃**。两种读法都成立。

其工作机制倾向于后者：

```
① 取整条父链的合成矩阵
② 拆成 2D 旋转 + 平移 + 切变 + 缩放
③ 各项乘百分比
④ 重建后交给子级
```

若第 ② 步无法分解出 3D 旋转，则第 ④ 步重建的结果中不含 3D 旋转。

**这是推理，不是文档结论。**

### 候选 B：Ortho Lock 位于被转节点之上

**证据强度：高（可直接观察）**

若被转的 peg 在 Ortho Lock 之上，其 3D 旋转会被覆盖，画面保持不变；若在之下，旋转保留，画面出现斜切。

**判别特征**：

| 画面表现 | 含义 |
|---|---|
| 完全不变 | 旋转被 Ortho Lock 覆盖 |
| 变窄 / 变斜 | 旋转保留，只是被斜切 |

### 候选 C：TPC 的目标点带 Z，`Flatten Type` 为 Ignore 3D

**证据强度：中（影响对齐，不影响「是否生效」）**

`Ignore 3D Transform` 使约束只使用目标点的 XY。若两个目标 peg 本身在 Z 上有偏移，约束解算位置与画面位置会不一致。

此项不解释「转 peg 无反应」，但会解释「转完之后接缝不对」。

---

## 四、判别实验

按顺序做，三步足以定位。

**实验 1：确认是「不变」还是「变斜」**

Z 全部为 0，转 master peg 的 Y 轴 20°。

- 完全不变 → 候选 B
- 变窄/变斜 → 旋转保留，继续实验 2

**实验 2：旁路 Transformation Limit**

将 TL 从链路中移除（父级直连下游），重复实验 1。

- 旁路后出现变化、装回后消失 → 候选 A 成立
- 旁路前后一致 → TL 不是原因

**实验 3：检查目标点 Z 与 Flatten Type**

查看两个 TPC 的目标 peg 是否带有 Z 偏移；若带，把 `Flatten Type` 改为 `Allow 3D Transform` 或 `Project to Plane` 对比结果。

---

## 五、可行结构

在原因确认前，以下三种结构均可独立成立。

**A. 相机驱动**

```
相机（唯一旋转源）
└── 角色全层级（Z 固定）
    └── OrthoLock（每层一个）
```

转相机时各层按 Z 错位、朝向不变。已实测可用。代价是角色无法在画框内自行旋转。

**B. 卡片倾斜**

```
master peg（位置 / Z）
└── IK（TPC + TL）
    └── OrthoLock（整体一个）
        └── Peg_Tilt（3D 倾斜）
            └── 各部件
```

倾斜发生在 Ortho Lock 之后，不会被覆盖；整卡同步倾斜，不会散。代价是 IK 无法感知该倾斜。

**C. 换图转身**

多角度图 + Master Controller。与分层方案无关。

---

## 六、为什么分层错位看起来像「转身」

![错位与轮廓变化](/assets/harmony/multiplier-composite.png)

三层重叠。相对错位后，原本被遮挡的层露出，外轮廓改变 —— 观感上才是「转了」。单纯的平移不产生这种效果。

---

## 七、未决问题

1. Transformation Limit 对 3D 旋转是透传还是丢弃（实验 2）
2. Ortho Lock 在 `group` 容器内是否仍能取得根场景相机
3. TPC 目标点是否带 Z，`Flatten Type` 当前取值是否合适
4. 旋转中心选在前腿平面中心时，是否需要额外补偿整体平移

---

## 八、参考

- [Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)
- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
- 相关：[2D 角色的 360° 旋转：换图、形变，与绕不开的接缝](/posts/harmony-360-rotation/)
