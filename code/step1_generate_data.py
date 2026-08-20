# -*- coding: utf-8 -*-
"""
步骤1：生成模拟的CMP工序厚度数据
=====================================
背景设定：
  你是Fab厂的实习生，负责监控CMP（化学机械抛光）工序的氧化层厚度。
  - 每天生产 3 个批次(lot)，每批 25 片wafer
  - 目标厚度 500 nm，规格上下限 500 +/- 15 nm（USL=515, LSL=485）
  - 工艺本身有随机波动，标准差约 5 nm

  数据里故意埋了两个"故事"（等你的SPC工具把它们抓出来）：
  故事1：第11天开始，研磨垫缓慢老化 → 厚度每天悄悄漂移 +0.35 nm
  故事2：第26天，slurry批次切换出错 → 厚度突然跳高约 10 nm

运行方法（在code目录下执行）：
  python step1_generate_data.py
输出：
  ../output/cmp_thickness.csv   （原始数据，2300行左右）
"""
import numpy as np   # numpy：科学计算库，负责随机数和数组运算
import pandas as pd  # pandas：表格数据处理库，产线上叫"数据清洗"

# ---------- 0. 固定随机种子：保证每次运行结果一样（科研好习惯） ----------
rng = np.random.default_rng(seed=42)

# ---------- 1. 基本参数 ----------
DAYS        = 30        # 模拟30天
LOTS_PER_DAY = 3        # 每天3个批次
WAFERS_PER_LOT = 25     # 每批25片（Fab标准批次大小）
TARGET   = 500.0        # 目标厚度 nm
SIGMA    = 4.0          # 工艺标准差 nm
DRIFT_START_DAY = 11    # 第11天开始缓慢漂移（研磨垫老化）
DRIFT_RATE      = 0.35  # 每天漂移量 nm
JUMP_START_DAY  = 26    # 第26天突发异常（slurry切换出错）
JUMP_SIZE       = 10.0  # 突跳幅度 nm

rows = []  # 用一个列表收集每一片wafer的记录
lot_no = 1
for day in range(1, DAYS + 1):
    # -- 计算当天的"真实均值"：目标值 + 累积漂移 + 突跳 --
    mean_today = TARGET
    if day >= DRIFT_START_DAY:
        mean_today += (day - DRIFT_START_DAY + 1) * DRIFT_RATE  # 缓慢漂移
    if day >= JUMP_START_DAY:
        mean_today += JUMP_SIZE  # 突发跳变

    for _ in range(LOTS_PER_DAY):
        for wafer in range(1, WAFERS_PER_LOT + 1):
            # 每片wafer的真实厚度 = 当天均值 + 随机噪声（正态分布）
            thickness = rng.normal(loc=mean_today, scale=SIGMA)
            rows.append({
                "day": day,
                "lot_id": f"LOT{lot_no:04d}",
                "wafer_id": wafer,
                "thickness_nm": round(thickness, 2),
            })
        lot_no += 1

# ---------- 2. 存成CSV（产线数据的标准交换格式） ----------
df = pd.DataFrame(rows)
df.to_csv("../output/cmp_thickness.csv", index=False, encoding="utf-8-sig")

# ---------- 3. 打印概览，确认数据合理 ----------
print(f"共生成 {len(df)} 条记录 = {DAYS}天 x {LOTS_PER_DAY}批 x {WAFERS_PER_LOT}片")
print(f"整体均值 {df['thickness_nm'].mean():.2f} nm, 整体标准差 {df['thickness_nm'].std():.2f} nm")
print("\n前5行预览：")
print(df.head())
print("\n>>> 下一步：运行 step2_control_chart.py 画X-bar/R控制图")
