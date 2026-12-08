---
title: Harmony 里的 3D 旋转，在哪一层被吃掉
published: 2026-12-08
description: "Peg、Ortho Lock、Transformation Limit、Two-Points Constraint —— 四个节点的数据流与 3D 旋转的归属。"
image: "/assets/harmony/topview-cam-vs-peg.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

上一篇讲了接缝和形变。这一篇讲另一件事：**一套分层 billboard 的伪 3D rig，为什么"转相机"正常、"转角色 peg"不正常。**

结论先放：**问题出在 Transformation Limit。它会把上游的 3D 旋转丢掉。**

---

## 一、目标

- 角色拆成若干平面，沿 Z 轴排开
- 每层永远正对镜头（不被斜切）
- 相机或角色一转，各层按深度错位，产生视差
- 同时 IK 要照常工作

![两种操作在俯视图下的对比](/assets/harmony/topview-cam-vs-peg.png)

---

## 二、四个节点的数据流

| 节点 | 输入 | 输出 | 对 3D 旋转的处理 |
|---|---|---|---|
| **Peg** | 父级变换 | 平移/旋转/缩放/切变 | 原样传递 |
| **Ortho Lock** | 父级链 + 相机 | 朝向对齐相机 | **覆盖**（设为相机朝向） |
| **Transformation Limit** | 整条父链的合成矩阵 | 按比例重建的变换 | **丢弃** |
| **Two-Points Constraint** | 两个 peg 的 pivot | 让子元素跟随两点 | 看 Flatten Type |

### Ortho Lock

官方描述（[Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)）：

> Ortholock forces your drawing layer to always follow the Camera angle. **It does not follow its position or zooming level, only the rotation.**

三个要点：

1. 它对齐的是**相机**，是**绝对朝向**
2. 上游来的 3D 旋转会被它覆盖掉
3. **位置和缩放不管** —— 位置照常跟父级

> 注意：文档明确说 Ortho Lock **放在 symbol 里不生效**（拿不到根场景的相机）。

### Transformation Limit

官方描述（[Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)）：

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

它的工作方式是：

```
① 取整条父链的合成矩阵
② 拆成 2D 旋转 + 平移 + 切变 + 缩放
③ 每项乘百分比
④ 重建，交给子级
```

第 ④ 步只重建**2D 旋转 + 平移** —— **3D 旋转在这里被丢弃，下游收不到。**

### Two-Points Constraint

把画面平移、旋转、缩放，使其跟随两个 peg 的 pivot。`Flatten Type` 决定两个点在 Z 方向的位置如何处理：

| 值 | 行为 |
|---|---|
| Ignore 3D Transform | 只认 XY，忽略 Z |
| Allow 3D Transform | 让元素跟着两点在 3D 里旋转 |
| Project to Plane | 限制在 2D，但按相机视角投影 |

---

## 三、三种操作分别发生什么

### ① 转相机 —— 正常

```
相机转 θ
  ↓
链上节点全部不变
  ↓
Ortho Lock 把朝向对到相机
  → 平面永远平行于胶片
  → 位置不受 Ortho Lock 影响，按 Z 位移
```

结果：**不变形 + 有视差**。这就是多层摄影机。

### ② 转 master peg（在 TL 之上）—— 失败

```
master 转 θ（3D）
  ↓
Transformation Limit   ← 3D 旋转在这里被丢弃
  ↓
下游收不到旋转
```

结果：画面几乎不动，或者位置被错误地压平。

**这是"转 peg 不行"的真正原因 —— 不是 Ortho Lock，是 TL 截断了 3D 旋转。**

### ③ 转 Ortho Lock 之下的 peg —— 能看到但会斜切

```
该 peg 转 θ
  ↓
Ortho Lock 已在它上面（不会再覆盖）
  ↓
旋转保留 → 画面被压扁
```

这就是"卡片转"的样子：能看出角度，但 2D 画会被斜切。

---

## 四、为什么分层错位看起来像"转身"

![分层错位与轮廓变化](/assets/harmony/multiplier-composite.png)

三层是**重叠**的。一错位，本来被挡住的层就露出来 —— 外轮廓变了，观感就是"转了"。

错位量：

| 投影 | 位移 |
|---|---|
| 正交 | Δz · sinθ |
| 透视 | Δz · tanθ |

旋转中心选在角色身上（而不是相机）：画面内容不变，只是整体不跑出画框。

---

## 五、为什么"转相机"和"转场景"数学上等价

![俯视图：相机转 vs 场景转](/assets/harmony/multiplane-proof.png)

画面只取决于相机与物体的相对变换：

```
图像 = P · V⁻¹ · M
```

- 相机转 θ：`V⁻¹ → V⁻¹ · R⁻¹`
- 场景整体转 −θ：`M → R⁻¹ · M`

两式相同 —— 对整个场景与相机施加同一个刚体变换，图像逐像素不变。

billboard 不破坏这个结论：它对齐的是"元素与相机的相对朝向"，场景整体旋转后相对朝向不变。

**所以数学上两者必须等价。若软件里不等价，只能是某个节点把 3D 旋转变换丢了。**

---

## 六、结论

> 分层 billboard 伪 3D 在 Harmony 里可以实现，但旋转的**位置**必须放对：
>
> - 相机转 → 正常
> - master peg 在 TL 之上转 → 被 TL 截断
> - Ortho Lock 之下转 → 可见但斜切

### 三种可行结构

**A. 相机驱动**

```
相机（唯一旋转源）
└── 角色全层级（Z 固定）
    └── OrthoLock（每层）
```

视差正确、不变形、IK 正常。代价：角色自己不会在画框里转。

**B. 卡片倾斜**

```
master peg（位置 / Z）
└── IK（TPC + TL）
    └── OrthoLock（整体一个）
        └── Peg_Tilt（3D 倾斜）
            └── 各部件
```

倾斜可见，整张卡一起歪。代价：IK 看不见这个倾斜。

**C. 真转身**

换图 + Master Controller，与分层无关。

---

## 七、验证顺序

1. **Z = 0，转 master peg 的 Y 20°** → 几乎不动（验证 TL 截断）
2. **临时旁路 TL（直连）再转 master** → 出现斜切（确认 TL 是原因）
3. **恢复 TL，改转 Ortho Lock 之下的 Peg_Tilt** → 整卡倾斜、不散

三步做完，结构就能定下来。

---

## 八、参考

- [Locking Drawings to the Camera Angle](https://docs.toonboom.com/fr/help/harmony-25/premium/3d-space/lock-drawing-camera-angle.html)
- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
- 上一篇：[2D 角色的 360° 旋转：换图、形变，与绕不开的接缝](/posts/harmony-360-rotation/)
