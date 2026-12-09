---
title: 实测：Transformation Limit 为什么会让两段腿散开（已定位根因）
published: 2026-12-09
description: "三份逐节点矩阵数据 + 官方文档的两条规则：TL 默认吃整条父链，而它看不懂 3D 旋转。"
image: "/assets/harmony/topview-cam-vs-peg.png"
tags: ["动画", "绑定", "管线"]
category: 管线
---

上一篇是推理，这篇是**实测**。

用脚本把场景里 83 个 peg 的矩阵导出来，对比三种状态：未旋转、旋转 20°（有 TL）、旋转 20°（无 TL）。

结论：**TL 改写了膝盖参考点的变换，两条腿因此解算出不同结果。**

---

## 一、测量方法

Harmony 的 Script Editor（JavaScript）可以读节点矩阵：

```js
node.getMatrix("Top/group_1/Peg_5", frame.current())
```

返回 4×4 矩阵，取 `m03 / m13 / m23`（平移）和 `m20 / m22`（旋转分量）。

导出脚本见文末。共导出 83 个 peg，其中与本问题相关的：

| 节点 | 角色 |
|---|---|
| `Peg_1` / `Peg_3` | 两个端点（髋 / 脚） |
| `Peg_2` | 膝盖（TL 派生） |
| `Peg_4` / `Peg_5` | 两段腿（OrthoLock 之后） |
| `body_1-P_1-P-P-P` | 旋转控制 peg |

---

## 二、数据

| 节点 | A 未旋转 | B 旋转 20°（有 TL） | C 旋转 20°（无 TL） |
|---|---|---|---|
| `Peg_2`（膝盖） | (0.000, 0.000, 0.000) | (0.040, 0.000, **−0.130**) | (0.000, 0.000, 0.000) |
| `Peg_5`（段 1） | (0.000, 0.000, 0.056) | (−0.060, −0.019, −0.079) | (−0.018, 0.000, 0.004) |
| `Peg_4`（段 2） | (0.000, −0.000, 0.056) | (**0.088**, −0.007, −0.082) | (−0.018, 0.000, 0.004) |

### 两段之间的差

| 状态 | `Peg_4` − `Peg_5` |
|---|---|
| A 未旋转 | **0.000** |
| B 旋转 + 有 TL | **0.148** |
| C 旋转 + 无 TL | **0.000** |

**这就是“散开”的量化定义。** 有 TL 时两段相差 0.148；去掉 TL 后完全重合。

---

## 三、因果链（推断）

```
总 peg 旋转 20°
   ↓
TPC_2 算出上段的变换
   ↓
TL 按比例处理后交给 Peg_2（膝盖）
   → 实测：膝盖被移到 X +0.040、Z −0.130
   ↓
两条腿的 TPC 都以 Peg_2 为输入
   但角色不同：一条把它当主点，一条当副点
   （TPC_1 = Peg_3 + Peg_2；TPC = Peg_2 + Peg_1）
   ↓
同一次膝盖偏移，对两个 TPC 的影响不对称
   ↓
两条腿解出不同位置 → 相差 0.148
```

**参考点：膝盖只有一条，却被两条腿以不同身份使用。** 任何对膝盖的非对称改写都会被放大成两段分叉。

---

## 四、根因（已解决）

TL 官方文档里有两条规则，单看都没问题，叠起来就出事：

### 规则 1：TL 处理的是「整条父级链合成后的变换」

> The transformations that are processed by the Transform Limit node are **not the ones of its immediate parent**, but rather, the ones of the **entire hierarchy of parents it is connected to combined**.

不是只看直接父级，而是往上一直算到底。

### 规则 2：TL 不支持 3D 旋转

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

### 叠加的后果

```
rotat peg（3D 旋转）在 TL 上面
   ↓
TL 默认把整条父链合成进来 → 3D 旋转也在里面
   ↓
TL 看不懂 3D 旋转 → 揉坏了
   ↓
膝盖 Peg_2 拿到错误变换
   ↓
两条腿以不同主点解算 → 差 0.148
```

**不是 TL 有 bug，是它在处理一个它不支持的东西。**

### 解法：middle port

> If you need the Transformation-Limit node to only process the transformations of one or some of its parents and **ignore the parents past a certain point in the hierarchy**, simply connect the **first parent the Transformation-Limit node should ignore to its middle input port**.

操作：

```
body_1-P_1-P-P-P     ← rotat peg
      ↓
body_1-P_1-P-P        ← 接到所有 TL 的 middle port
      ↓
（TL 从这一层往下算，3D 旋转被排除）
```

接完之后：**TL 只处理平面内变换，膝盖正常，两段不再分叉。**

> 删掉 TL 也能"正常"，但会失去阻尼；接 middle port 是更好的方案。

---
## 五、改进路线

### A. 不用 TL

已在实测中验证：去掉后两段完全重合。

如果原本需要 TL 的“阻尼跟随”，用 TPC 自带参数替代：

| 需求 | 参数 |
|---|---|
| 降低膝盖跟随比例 | `Point Balance` |
| 限制拉伸范围 | `Distance Min / Max` |
| 整体衰减 | 接 `Constraint Switch` |

### B. 脚本替代（安全版 TL）

只在平面内计算膝盖，不改 Z：

```
逐帧：
  读 Peg_3 / Peg_1 的 XY
  按比例算出膝盖位置（Z 保持不变）
  写入 Peg_2 关键帧
```

代价：非实时，改动画后需要重新烘焙。

### C. 封装成 Macro

Harmony 支持把一组节点打包成 **Macro**（可复用的自定义节点）。

可以把「TPC + 修正后的参考点」封装起来，对外表现得像一个节点，内部结构固定，避免再次接错。

---

## 六、关于“能不能写一个节点”

| 方式 | 可行性 | 说明 |
|---|---|---|
| 原生 transform 节点 | ❌ | Harmony 不开放这类扩展 |
| **Macro（节点组打包）** | ✅ | 可以做成“一个节点”的外观，内部是固定子图 |
| **Master Controller 滑块** | ✅ | 脚本驱动，可把比例做成可调滑块 |
| 脚本烘焙 | ✅ | 最灵活，非实时 |
| C++ 插件 | ⚠️ | 只适合效果类，拿不到变换链内部 |

**结论：行为逻辑写不了，但“封装成一个节点”可以。**

---

## 七、参考

- [Transformation Limit Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
- 相关：[Harmony 里的 3D 旋转，在哪一层被吃掉](/posts/harmony-3d-rotation-flow/)
