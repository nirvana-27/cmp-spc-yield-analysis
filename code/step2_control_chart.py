# -*- coding: utf-8 -*-
"""
步骤2：画 X-bar / R 控制图（SPC的核心工具）
=====================================
原理（面试必考，务必理解）：
  - 子组(subgroup)：从每批25片中随机抽5片作为一组，计算组均值X-bar和组内极差R
  - X-bar图：监控"过程均值有没有漂移" → 抓缓慢漂移
  - R图：监控"组内波动有没有变大" → 抓设备不稳定
  - 控制限 = 中心线 +/- 3倍标准误，系数A2/D3/D4是统计学家算好的查表值(n=5)

  X-bar图控制限：UCL = Xbar_bar + A2 * R_bar    LCL = Xbar_bar - A2 * R_bar
  R图控制限：  UCL = D4 * R_bar                  LCL = D3 * R_bar
  (n=5时：A2=0.577, D3=0, D4=2.114)

运行方法：
  python step2_control_chart.py
输出：
  ../output/xbar_r_chart.png
"""
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

# 解决matplotlib中文乱码（Windows必备两行）
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
matplotlib.rcParams["axes.unicode_minus"] = False

# ---------- 1. 读取数据，按批次抽子组 ----------
df = pd.read_csv("../output/cmp_thickness.csv")
SUBGROUP_N = 5  # 每批抽5片组成子组（SPC经典子组大小）

rng = np.random.default_rng(seed=7)
subgroups = df.groupby("lot_id").apply(
    lambda g: g.sample(n=SUBGROUP_N, random_state=rng.integers(1e9))["thickness_nm"].values
)

xbar = subgroups.apply(np.mean)  # 每个子组的均值 → X-bar序列
r    = subgroups.apply(lambda x: x.max() - x.min())  # 每个子组的极差 → R序列

# ---------- 2. 计算控制限（用前10批"干净"数据建立基线，产线惯例） ----------
BASELINE = 10
xbar_bar = xbar[:BASELINE].mean()   # 中心线CL
r_bar    = r[:BASELINE].mean()

A2, D3, D4 = 0.577, 0.0, 2.114      # n=5 的控制图系数（查表值）
ucl_x, lcl_x = xbar_bar + A2 * r_bar, xbar_bar - A2 * r_bar
ucl_r, lcl_r = D4 * r_bar, D3 * r_bar

print(f"X-bar图: CL={xbar_bar:.2f}  UCL={ucl_x:.2f}  LCL={lcl_x:.2f}")
print(f"R图    : CL={r_bar:.2f}  UCL={ucl_r:.2f}")

# ---------- 3. 画双图 ----------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True)

x = np.arange(len(xbar))
ax1.plot(x, xbar, "-o", ms=3, color="#4f9cf9", label="子组均值 X-bar")
ax1.axhline(xbar_bar, color="#3ddc97", lw=1.5, label=f"CL={xbar_bar:.1f}")
ax1.axhline(ucl_x, color="#ff7b72", ls="--", lw=1.5, label=f"UCL={ucl_x:.1f}")
ax1.axhline(lcl_x, color="#ff7b72", ls="--", lw=1.5, label=f"LCL={lcl_x:.1f}")
ax1.set_ylabel("厚度均值 (nm)")
ax1.set_title("CMP工序厚度 X-bar 控制图（均值监控）")
ax1.legend(loc="upper left", fontsize=9)
ax1.grid(alpha=0.25)

ax2.plot(x, r, "-o", ms=3, color="#f5a623", label="子组极差 R")
ax2.axhline(r_bar, color="#3ddc97", lw=1.5, label=f"CL={r_bar:.1f}")
ax2.axhline(ucl_r, color="#ff7b72", ls="--", lw=1.5, label=f"UCL={ucl_r:.1f}")
ax2.set_ylabel("极差 R (nm)")
ax2.set_xlabel("子组序号（每批抽5片）")
ax2.set_title("R 控制图（波动监控）")
ax2.legend(loc="upper left", fontsize=9)
ax2.grid(alpha=0.25)

plt.tight_layout()
plt.savefig("E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/xbar_r_chart.png", dpi=150)
print("图已保存:E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/xbar_r_chart.png")
print(">>> 肉眼先看看：X-bar图后半段发生了什么？——下一步用代码自动报警")
