# -*- coding: utf-8 -*-
"""
步骤4：过程能力分析(CPK) + 一页汇总报告
=====================================
CPK是什么（面试必考）：
  衡量"过程既准又稳"的能力指数。
    Cp  = (USL - LSL) / (6σ)              → 只看波动宽度够不够窄
    Cpk = min[(USL-μ)/(3σ), (μ-LSL)/(3σ)] → 同时看均值有没有偏
  行业标尺：Cpk<1.0 不合格 | 1.0~1.33 勉强 | 1.33~1.67 良好 | >1.67 优秀

  本项目亮点：分阶段计算CPK，展示"漂移前 vs 漂移后"的能力退化
  ——这正是YE工程师定位问题时间窗口的方法。

运行方法：
  python step4_cpk_report.py
输出：
  ../output/final_report.png   （一页式汇总，可直接放简历附件/面试展示）
  终端打印分析结论
"""
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
matplotlib.rcParams["axes.unicode_minus"] = False

USL, LSL, TARGET = 515.0, 485.0, 500.0

df = pd.read_csv("../output/cmp_thickness.csv")

def cpk(vals, usl=USL, lsl=LSL):
    mu, sigma = np.mean(vals), np.std(vals, ddof=1)
    cpu, cpl = (usl - mu) / (3 * sigma), (mu - lsl) / (3 * sigma)
    return min(cpu, cpl), mu, sigma

# ---------- 1. 分阶段CPK对比（定位问题窗口） ----------
stage1 = df[df["day"] <= 10]    # 正常期
stage2 = df[(df["day"] >= 11) & (df["day"] <= 25)]  # 缓慢漂移期（研磨垫老化）
stage3 = df[df["day"] >= 26]    # 突发异常期（slurry切换出错）

results = []
for name, seg in [("正常期(D1-10)", stage1), ("漂移期(D11-25)", stage2), ("异常期(D26-30)", stage3)]:
    c, mu, sd = cpk(seg["thickness_nm"])
    out_of_spec = ((seg["thickness_nm"] > USL) | (seg["thickness_nm"] < LSL)).mean() * 100
    results.append((name, mu, sd, c, out_of_spec))

rep = pd.DataFrame(results, columns=["阶段", "均值nm", "标准差nm", "Cpk", "超规格%"])
print(rep.to_string(index=False))

# ---------- 2. 一页式总报告（4张子图） ----------
fig, axes = plt.subplots(2, 2, figsize=(15, 9))
fig.suptitle("CMP工序厚度SPC监控分析报告（模拟数据）", fontsize=15, fontweight="bold")

# (a) 每日均值趋势
ax = axes[0][0]
daily = df.groupby("day")["thickness_nm"].mean()
ax.plot(daily.index, daily.values, "-o", ms=4, color="#4f9cf9")
ax.axhline(TARGET, color="#3ddc97", ls="-", lw=1.5, label="目标")
ax.axhspan(LSL, USL, alpha=0.08, color="#3ddc97", label="规格带485~515")
ax.axvline(10.5, color="#f5a623", ls="--", lw=1); ax.text(10.8, daily.min(), " 漂移开始(垫老化)", color="#f5a623", fontsize=9, va="bottom")
ax.axvline(25.5, color="#ff7b72", ls="--", lw=1); ax.text(20.5, daily.max(), "slurry切换异常 ", color="#ff7b72", fontsize=9, ha="right", va="top")
ax.set_title("(a) 每日均值趋势：两次异常清晰可见")
ax.set_xlabel("天"); ax.set_ylabel("厚度均值 (nm)"); ax.legend(fontsize=8); ax.grid(alpha=0.25)

# (b) 直方图+规格限+正态拟合
ax = axes[0][1]
ax.hist(df["thickness_nm"], bins=50, color="#7c5cff", alpha=0.65, density=True)
xs = np.linspace(df["thickness_nm"].min(), df["thickness_nm"].max(), 300)
ax.plot(xs, 1 / (np.std(df["thickness_nm"]) * np.sqrt(2 * np.pi)) *
        np.exp(-(xs - df["thickness_nm"].mean()) ** 2 / (2 * np.var(df["thickness_nm"]))),
        color="#eaf1ff", lw=1.5)
for x0, c, lbl in [(LSL, "#ff7b72", "LSL"), (USL, "#ff7b72", "USL")]:
    ax.axvline(x0, color=c, ls="--", lw=1.5)
    ax.text(x0, ax.get_ylim()[1] * 0.95, f" {lbl}", color=c, fontsize=9)
ax.set_title("(b) 厚度分布直方图 vs 规格限")
ax.set_xlabel("厚度 (nm)"); ax.grid(alpha=0.25)

# (c) 分阶段CPK柱状图
ax = axes[1][0]
colors = ["#3ddc97", "#f5a623", "#ff7b72"]
bars = ax.bar(rep["阶段"], rep["Cpk"], color=colors, width=0.55)
ax.axhline(1.33, color="#4f9cf9", ls="--", lw=1.2); ax.text(2.35, 1.36, "1.33", color="#4f9cf9", fontsize=9)
for b, val in zip(bars, rep["Cpk"]):
    ax.text(b.get_x() + b.get_width() / 2, val + 0.03, f"{val:.2f}", ha="center", fontsize=10)
ax.set_title("(c) 分阶段过程能力Cpk：能力退化定位")
ax.set_ylabel("Cpk"); ax.grid(alpha=0.25, axis="y")

# (d) 结论文本区
ax = axes[1][1]; ax.axis("off")
c_all = cpk(df["thickness_nm"])[0]
conclusion = (
    "分析结论\n"
    "────────────────────────\n"
    "1. 正常期Cpk=%.2f，过程能力充足；\n"
    "2. 第11天起规则3(连续6点上升)先触发报警，\n"
    "   早于产品超规格——SPC预警价值所在；\n"
    "3. 漂移期Cpk退化至%.2f，根因方向：研磨垫\n"
    "   老化(耗材寿命管理问题)；\n"
    "4. 第26天规则1触发(突跳)，根因：slurry批次\n"
    "   切换验证不充分，建议加强来料首件确认；\n"
    "5. 全程Cpk=%.2f，整改方向：耗材寿命预警\n"
    "   +更换耗材后首批加严抽检。"
) % (rep.loc[0, "Cpk"], rep.loc[1, "Cpk"], c_all)
ax.text(0.02, 0.95, conclusion, va="top", fontsize=11.5, family="Microsoft YaHei",
        color="#eaf1ff", bbox=dict(boxstyle="round", fc="#182742", ec="#22314f"))

plt.tight_layout()
plt.savefig("E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/final_report.png", dpi=150)
print("\n总报告已保存:E:/WorkBuddy project/2026-08-18-19-19-24/项目C-SPC良率分析/print/final_report.png")
print("=== 项目C代码部分全部完成，接下来按教程第5阶段整理GitHub与简历 ===")
