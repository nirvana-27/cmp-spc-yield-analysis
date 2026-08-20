# CMP 工艺 SPC 良率分析 (Statistical Process Control for CMP)

> 基于 Python 实现的半导体 CMP 工艺统计过程控制 (SPC) 全流程分析

## 项目背景

化学机械研磨 (CMP) 是晶圆制造关键工艺，研磨厚度直接影响器件性能和良率。本项目模拟 30 天 CMP 产线数据 (2250 条记录)，埋入两次典型工艺异常 (研磨垫老化漂移 + slurry 突跳)，通过 SPC 方法实现：

1. **过程监控**: X-bar / R 控制图实时追踪批次均值与极差
2. **异常预警**: Western Electric 判异规则自动识别 OOC (Out of Control)
3. **能力评估**: 分阶段 Cpk 分析，量化工艺能力退化过程
4. **良率追溯**: 从 OOC 预警到 OOS 超规格的完整事故链

## 核心方法

- **子组抽样**: 每批 (lot) 抽取 5 片晶圆，计算子组均值 X-bar 和极差 R
- **控制限计算**: 基于前 10 批稳态数据建立基线 (X-bar-bar, R-bar)，使用 A2/D3/D4 系数法
  - UCL = X-bar-bar + A2 * R-bar, LCL = X-bar-bar - A2 * R-bar
  - UCL_R = D4 * R-bar
- **Western Electric 判异规则 (4 条)**:
  - Rule 1: 单点超出 3 sigma (突发异常)
  - Rule 2: 连续 9 点在中心线同侧 (均值偏移)
  - Rule 3: 连续 6 点单调递增/递减 (趋势漂移)
  - Rule 4: 连续 3 点中 2 点超出 2 sigma (预警)
- **Cpk 过程能力指数**: Cpk = min((USL - mu) / (3 * sigma), (mu - LSL) / (3 * sigma))
  - 规格限: USL = 515 nm, LSL = 485 nm, 目标值 500 nm

## 目录结构

```
code/
  step1_generate_data.py    # CMP 模拟数据生成 (30天 x 3批 x 25片 = 2250行)
  step2_control_chart.py    # X-bar / R 控制图绘制
  step3_alarm_rules.py      # Western Electric 判异规则 + OOC 报警
  step4_cpk_report.py       # 分阶段 Cpk 分析 + 四宫格总报告
output/
  cmp_thickness.csv         # 原始厚度数据
  ooc_alarm_report.csv      # OOC 报警记录
print/
  xbar_r_chart.png           # X-bar / R 控制图
  alarm_chart.png            # OOC 报警图
  final_report.png           # 四宫格总报告
```

## 运行环境

- Python 3.10+
- numpy, pandas, matplotlib

```bash
pip install numpy pandas matplotlib
```

## 运行方法

```bash
cd code
python step1_generate_data.py
python step2_control_chart.py
python step3_alarm_rules.py
python step4_cpk_report.py
```

## 关键结果

### 控制限 (基于前 10 批基线)

| 控制图 | 中心线 CL | 上限 UCL | 下限 LCL |
|--------|-----------|----------|----------|
| X-bar  | 499.57 nm | 505.09 nm | 494.06 nm |
| R      | 9.56 nm   | 20.21 nm  | -        |

### 分阶段 Cpk 分析

| 阶段 | 均值 (nm) | sigma | Cpk   | 超规格比例 | 状态 |
|------|-----------|-------|-------|------------|------|
| 正常期 (D1-10)  | 499.6 | 4.0 | 1.25 | 0.0%  | 临界合格 |
| 漂移期 (D11-25) | 503.8 | 5.3 | 0.97 | 3.1%  | 能力不足 |
| 异常期 (D26-30) | 515.2 | 4.1 | -0.08 | 51.3% | 完全失控 |

### OOC 报警统计

| 规则 | 触发次数 | 抓什么异常 |
|------|----------|------------|
| Rule 1 (超 3 sigma)    | 20 | slurry 突跳 |
| Rule 2 (连续 9 点同侧) | 41 | 均值偏移 |
| Rule 3 (连续 6 点趋势) | 1  | 垫老化漂移 |
| Rule 4 (3 点中 2 点超 2 sigma) | 35 | 早期预警 |

## 技术亮点

- SPC 核心价值的数据证明: Rule 4 在 Rule 1 之前 15 天预警，证明 "事前预警" 优于 "事后报废"
- 控制限 vs 规格限的区分: OOC (过程失控) 不等于 OOS (产品报废)，但 OOC 不处理就会演变为 OOS
- Cpk 退化叙事完整: 1.25 (临界) -> 0.97 (不足) -> -0.08 (失控)，对应垫老化 + slurry 异常的完整事故链
- Cpk 为负数的工程含义: 均值已漂移到规格限之外，产品批量报废

## 应用场景

- Fab 工艺工程师 / 质量工程师面试项目
- CMP 工艺良率管理教学案例
- SPC 统计方法在半导体制造中的实践应用
