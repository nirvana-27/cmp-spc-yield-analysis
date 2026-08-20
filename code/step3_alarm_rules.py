# -*- coding: utf-8 -*-
"""
步骤3：Western Electric 判异规则——让程序自动"报警"
=====================================
控制图只画图还不够，产线上要程序自动判断"过程失控(OOC)"。
这里实现最常用的4条判异规则（面试高频考点）：

  规则1：1个点落在控制限外（A区外）            → 抓突发异常
  规则2：连续9个点在中心线同一侧               → 抓缓慢漂移（均值位移）
  规则3：连续6个点持续上升或持续下降            → 抓趋势性劣化（如研磨垫老化）
  规则4：连续3个点中有2个点落在同一侧2σ区外     → 抓早期预警

  注：3σ控制限内部再分A/B/C区——距中心线2σ~3σ是A区。

运行方法：
  python step3_alarm_rules.py
输出：
  ../output/ooc_alarm_report.csv   （报警清单，可直接放进周报）
  终端打印报警统计
"""
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
matplotlib.rcParams["axes.unicode_minus"] = False

# ---------- 1. 重建子组（与step2相同逻辑） ----------
df = pd.read_csv("../output/cmp_thickness.csv")
SUBGROUP_N = 5
rng = np.random.default_rng(seed=7)
sub = df.groupby("lot_id").apply(
    lambda g: g.sample(n=SUBGROUP_N, random_state=rng.integers(1e9))["thickness_nm"].values
)
xbar = sub.apply(np.mean).reset_index()
xbar.columns = ["lot_id", "xbar"]

# ---------- 2. 控制限（复用step2结果） ----------
BASELINE = 10
xbar_bar = xbar["xbar"][:BASELINE].mean()
r_bar    = sub.apply(lambda x_: x_.max() - x_.min())[:BASELINE].mean()
A2 = 0.577
ucl, lcl = xbar_bar + A2 * r_bar, xbar_bar - A2 * r_bar
sigma_est = r_bar / 2.326            # n=5时 d2=2.326，用极差反推sigma（产线标准做法）
zone_a_hi = xbar_bar + 2 / 3 * (ucl - xbar_bar)   # 中心线与UCL之间三等分 → 2σ线
zone_a_lo = xbar_bar - 2 / 3 * (ucl - xbar_bar)

v = xbar["xbar"].values
n = len(v)
alarms = []  # 收集报警记录

def same_side_run(vals, k):
    """判断是否存在连续k个点同侧 → 规则2"""
    hits = []
    side = np.sign(vals - xbar_bar)
    run, s0 = 0, 0
    for i, s in enumerate(side):
        if s == s0 and s != 0:
            run += 1
        else:
            run, s0 = 1, s
        if run >= k:
            hits.append(i)
    return hits

def trend_run(vals, k):
    """判断连续k个点单调上升/下降 → 规则3"""
    hits = []
    d = np.sign(np.diff(vals))
    run_up = run_dn = 0
    for i, s in enumerate(d):
        run_up = run_up + 1 if s > 0 else 0
        run_dn = run_dn + 1 if s < 0 else 0
        if run_up >= k - 1 or run_dn >= k - 1:
            hits.append(i + 1)
    return hits

# 规则1：超出控制限
for i in range(n):
    if v[i] > ucl or v[i] < lcl:
        alarms.append((i, "规则1", "1点超出3σ控制限"))

# 规则2：连续9点同侧
for i in same_side_run(v, 9):
    alarms.append((i, "规则2", "连续9点位于中心线同侧"))

# 规则3：连续6点趋势
for i in trend_run(v, 6):
    alarms.append((i, "规则3", "连续6点持续上升/下降"))

# 规则4：连续3点中2点在同侧A区外(2σ~3σ)
for i in range(2, n):
    win = v[i-2:i+1]
    hi = np.sum(win > zone_a_hi)
    lo = np.sum(win < zone_a_lo)
    if hi >= 2 or lo >= 2:
        alarms.append((i, "规则4", "连续3点中2点落同侧2σ区外"))

# ---------- 3. 输出报警报告 ----------
alarm_df = pd.DataFrame(alarms, columns=["subgroup_idx", "rule", "description"]).drop_duplicates()
alarm_df.insert(0, "lot_id", xbar["lot_id"].values[alarm_df["subgroup_idx"]])
alarm_df.to_csv("../output/ooc_alarm_report.csv", index=False, encoding="utf-8-sig")

print(f"共触发 {len(alarm_df)} 次报警")
print(alarm_df["rule"].value_counts().to_string())
print("\n报警记录已保存: ../output/ooc_alarm_report.csv")

# ---------- 4. 报警点可视化 ----------
fig, ax = plt.subplots(figsize=(14, 5))
ax.plot(v, "-o", ms=3, color="#4f9cf9", label="X-bar")
ax.axhline(xbar_bar, color="#3ddc97", lw=1.5)
ax.axhline(ucl, color="#ff7b72", ls="--", lw=1.5)
ax.axhline(lcl, color="#ff7b72", ls="--", lw=1.5)
ax.scatter(alarm_df["subgroup_idx"], v[alarm_df["subgroup_idx"]],
           s=90, facecolors="none", edgecolors="#ff7b72", linewidths=2,
           label="OOC报警点", zorder=5)
ax.set_title("SPC自动监控：判异规则触发的OOC点（圆圈标记）")
ax.set_xlabel("子组序号"); ax.set_ylabel("厚度均值 (nm)")
ax.legend(); ax.grid(alpha=0.25)
plt.tight_layout()
plt.savefig("E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/alarm_chart.png", dpi=150)
print("图已保存:E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/alarm_chart.png")
print(">>> 最后一步：step4_cpk_report.py 计算过程能力并出总报告")
