# Harmony 伪 3D 绑定笔记

> 起因：想让 2D 角色"永远正对相机"，同时能用 3D 旋转做部件角度差。
> 结果：卡了三天，最后发现是 **两个节点谁在上面** 的问题。
> 这份记录保留结论和原理，避免以后再踩。

---

## 1. 结论先放这

```
Peg（位置 / Z 平移）
└── Two-Points-Constraint      ← IK 在平面里解
    └── Transformation-Limit   ← 只看到 2D 变换，功能完整
        └── OrthoLock          ← 3D 朝向在这里才产生
            └── Peg_Tilt       ← 3D 倾斜放这里，不会被吃掉
                └── Deformation
                    └── 画面
```

**一句话：IK 和 Limit 活在 2D 里，Ortho Lock 是 3D 的门 —— 2D 的先算完，再进 3D 的门。**

![两种顺序，结果相反](/assets/harmony/hierarchy.png)

---

## 2. 四条底层规则

### 规则 1：相机不在场景图里

| | 转 peg | 转相机 |
|---|---|---|
| 改变什么 | 物体在场景里的位置和朝向 | 什么都不改，只改投影 |
| 向下传递 | 会，子级全跟着变 | **不会** |
| 约束能否感知 | 能 | **完全感知不到** |

所以"转相机 = 在顶部加一个 peg"这个类比我一开始也想过，**是错的**。

### 规则 2：下方的变换传不上去

场景图是单向的：父级变换影响子级，子级影响不了父级。

**IK 的约束只看得到它上面的东西。** 你把 Z 改在约束下面，IK 完全不知道。

### 规则 3：Transformation Limit 不支持 3D 旋转

官方原文（[Harmony 24 文档](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)）：

> This node is designed to limit **2D and 3D translations**, but **not 3D rotations or scaling**.

它靠"把父级矩阵拆成平移/旋转/切变/缩放，按百分比重算，再重建"来工作。2D 下这个拆分唯一；**3D 下旋转没法按百分比插值**（欧拉角有万向锁，四元数没有通道概念），所以干脆不做。

### 规则 4：Ortho Lock 会把它上方的一切 3D 旋转归零

billboard 的职责就是"让画面永远正对相机"。它在的时刻，任何上游的 3D 旋转都会被当成"偏离"纠正掉。

- 放在它**上面**的 3D 倾斜 → 被吃掉，没反应
- 放在它**下面**的 3D 倾斜 → 保留

---

## 3. 三种变换放哪（决策表）

![三种变换放哪一层](/assets/harmony/matrix.png)

| 变换 | 放在哪 | 为什么 |
|---|---|---|
| **位置 / Z 平移** | TPC 之上（或之下也行） | 不参与 XY 求解；TL 支持 3D 平移 |
| **3D 倾斜（X/Y 旋转）** | Ortho Lock **之下** | 上面会被 billboard 归零 |
| **2D 旋转（Z 轴）** | 任意位置 | billboard 不管平面内旋转 |

**关于 Z 的补充**：同一个肢体必须用**同一个 Z**。Z 不同 → 相机一转，各部件按 `d·tanθ` 各自漂移 → 关节被拉开。

---

## 4. 这次的排错过程（症状 → 原因）

| 症状 | 我的判断 | 实际原因 |
|---|---|---|
| 转相机，腿散开 | Z 视差（`d·tanθ`） | ✅ 对，但只是一半 |
| | 怀疑 TPC 的 Flatten Type | ❌ 错，Flatten Type 只管平移 |
| 查文档后 | TL 不支持 3D 旋转 | ✅ 这是主因 |
| 把 Ortho Lock 挪到 TL 下面 | 相机问题解决 | ✅ |
| 但转 peg 又没反应 | billboard 吃掉上游旋转 | ✅ 符合规则 4 |
| 在 billboard 下加 Peg_Tilt | 倾斜恢复 | ✅ |

**教训：先查文档再推理。** 那个 `Flatten Type: Ignore 3D Transform` 名字看起来很可疑，我直接断定了，白走两个来回。

---

## 5. Two-Points-Constraint（TPC）重要选项

> 作用：让画面跟着两个 peg 的 pivot 移动，自动做拉伸/挤压。

### 核心机制

```
两个 Peg 的 pivot = 两个"关节点"
TPC 把画面平移、旋转、缩放，让它跟着这两点
```

### 选项表

| 选项 | 原理 | 什么时候调 |
|---|---|---|
| **Active** | 约束影响百分比（0~100）。接了 Constraint Switch 时两者相乘 | 做开关、衰弱效果 |
| **Volume Modifier** | 拉伸/挤压时**保宽度**的程度。100 = 挤压变宽、拉伸变窄；0 = 宽度恒定 | 手臂弯曲时的体积感 |
| **Volume Max / Min** | 宽度的上限/下限（相对原始宽度的百分比） | 防止压扁成一条线或鼓成球 |
| **Distance Max / Min** | 两点距离超过阈值就停止变形（相对静止距离的百分比） | 防止过度伸展 |
| **Skew Modifier** | 0 = 靠**旋转**跟随两点；100 = 靠**切变**跟随；中间 = 混合 | 想要"软"的跟随就用切变 |
| **Smoothing** | 超过 Distance Max 后，给一段缓冲让拉伸**逐渐**停住 | 避免突然"卡死" |
| **Point Balance** | 超过最大距离时，卡在哪个点：0 = 主点，100 = 副点 | 控制"哪头不动" |
| **Flatten Type** | ⭐ 见下 | |
| **Transform Type** | 主 peg 自身的缩放/旋转/切变要不要传到画面：`Translate` 忽略 / `Transform` 后叠 / `Local Transform` 先叠 | 主 peg 上有额外变换时 |
| **Primary Port** | 哪个输入口是"主点"。影响 Point Balance 方向、Z 位置来源、投影平面 | 一般左右腿各设一次 |

### Flatten Type（最容易被误解的一个）

| 值 | 行为 |
|---|---|
| **Ignore 3D Transform** | 只认两点的 XY，**完全忽略 Z**（默认） |
| **Allow 3D Transform** | 让画面跟着两点在 **3D 空间里旋转**（真 3D 跟随） |
| **Project to Plane** | 仍限制在 2D，但按相机视角**投影** 3D 位置，看起来有纵深 |

> 想"部件随 3D 目标转动" → `Allow 3D Transform`
> 想"永远平面，但跟着动" → `Ignore 3D Transform`

**注意**：Project to Plane 的投影平面由**主点的 Z** 决定，两点 Z 不同时会有偏差。

---

## 6. Transformation-Limit（TL）重要选项

> 作用：在父级和子级之间，按比例"削减"父级的变换。

### 核心机制

```
① 取整条父级链合成后的矩阵（不是只有直接父级）
② 拆成 平移/旋转/切变/缩放
③ 每项乘百分比
④ 用自己的 pivot 把结果重建给子级
```

⚠️ 第 ②~④ 步只处理 **2D 旋转 + 2D/3D 平移**。3D 旋转在这一步被丢弃。

### 选项表

| 选项 | 原理 | 用途 |
|---|---|---|
| **Active** | 整体影响百分比 | 衰弱、开关 |
| **Translate X/Y/Z** | 父级平移传递的百分比 | 做"部分跟随"的延迟感 |
| **Rotate** | 父级旋转（2D）传递的百分比 | 让子级只转一半 |
| **Skew / Scale X / Scale Y** | 对应通道的百分比，0 = 完全阻断 | 挡住不需要的形变 |
| **Allow Flipping** | 父级负缩放时子级是否跟着翻 | 翻面动画 |
| **Uniform Scale** | 平均 XY 缩放，保持比例 | 防止拉扁 |
| **Ignore Parents / Parent's Name** | 从第几层父级开始"不算数"（或按名字找） | 只要某几层的影响 |
| **Flatten Type** | ⭐ 只影响**平移**的 3D 处理：`Allow 3D Translate` / `Project 3D Translate to Plane` / `Project and Scale 3D Translate to Plane` | 假视差、保叠放顺序 |
| **Skew Type** | 切变怎么参与旋转：`Applied as Rotation` / `Ignored by Rotation` / `Optimized for Rotation` | 切变和旋转纠缠时 |
| **Control Position** | TL 自己的 pivot（重心），2D Path 或 Separate | 变换绕哪个点重算 |

### 为什么它不能支持 3D 旋转（原理）

| 问题 | 说明 |
|---|---|
| 旋转怎么给百分比？ | 欧拉角有万向锁，`(30°, 0°, 0°)` 的 50% 无定义 |
| 3D 切变怎么拆？ | 3×3 矩阵的旋转/缩放/切变分解在 3D 下**不唯一** |
| 重建顺序 | 3D 里 R·S ≠ S·R，选哪个都会意外 |

所以它的定位就是：**2D 切割动画的变换分配器**，不是 3D 绑定工具。

---

## 7. 排错速查

| 症状 | 先查这里 |
|---|---|
| 转相机时部件散开 | Z 差 × `tanθ`。缩小 Z 差，或一肢体一 Z |
| 转相机时关节脱开 | TL 是否在 Ortho Lock 之下（应该在上面） |
| 转 peg 没反应 | 该旋转是否在 Ortho Lock 之上（应放之下） |
| 腿突然卡在某个角度 | TL 的百分比被顶到极限，或 Distance Min/Max 触发 |
| 拉伸时宽度爆炸 | Volume Max / Min |
| 跟随时"猛一下停住" | Smoothing 加大 |

---

## 8. 名词对照

| 我平时的叫法 | 实际节点 |
|---|---|
| tpc / two point cons | Two-Points-Constraint |
| transformation limit / TL | Transformation-Limit |
| ortholock / billboard | Ortho Lock（peg 属性） |

---

## 9. 参考

- [Transformation Limit Node · Harmony 24](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/transformation-limit-node.html)
- [Two-Points Constraint Node · Harmony 24](https://docs.toonboom.com/help/harmony-24/premium/reference/node/constraint/two-point-constraint-node.html)
---

## 10. 关节接缝与形变（补记）

> 补记：形变本身能做形状插值，卡住的是**接缝的圆弧性**。

### 前提

TPC 的旋转是绕 pivot 的**刚体旋转**。接缝要严丝合缝，必须满足：

```
两段共享同一个圆心和同一个半径
旋转只绕这个圆心
```

### 冲突

Envelope 的权重在关节附近必须从"随动"过渡到"静止"，过渡带会让接缝偏离圆弧。

| 过渡带 | 形变 | 接缝 |
|---|---|---|
| 窄 | 僵硬 | 保持圆弧 |
| 宽 | 自然 | 半径失配，露缝/重叠 |

**所以：形状能变，接缝就保不住；接缝保住，形状就变不动。**

这不是"IK 坏了" —— 求解器仍在工作，是**视觉结果**对不上：段长和旋转是按两点算的，接缝已经不圆了。

### 四种处理

| 方案 | 成本 | 备注 |
|---|---|---|
| 刚性关节区（权重归零） | 低 | 关节会偏僵 |
| 关节补片 | 中 | TV 动画最常用 |
| 关节球 | 中高 | 对造型要求高 |
| 逐角度调权重 | 极高 | 高端做法，难维护 |

### 人形 vs 四足

| | 人形 | 马 |
|---|---|---|
| 截面 | 圆柱 | 蹄/掌骨/系部各异 |
| 形变幅度 | 小 | 大 |
| 接缝能否保持 | 基本可以 | 很难 |
| 传统 360 | 可行 | 成本陡增 |

这就是为什么实际项目会出现两套系统：人形传统（多角度换图 + 封套 + MC），四足平面（单角度 + Z + billboard）。

### 参考

- [Creating Envelope Deformation Rigs](https://docs.toonboom.com/fr/help/harmony-24/premium/deformation/create-envelope-deformation.html)
- [Deformer On Deformer Wizard](https://docs.toonboom.com/help/harmony-24/premium/master-controller/use-deformer-on-deformer-wizard.html)
