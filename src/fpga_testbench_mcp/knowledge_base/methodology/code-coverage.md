---
title: "代码覆盖率基础"
category: methodology
tags: [verilog, coverage, toggle, fsm]
summary: "Toggle、语句、分支、FSM 覆盖率概念与收集方法"
difficulty: beginner
---

# 代码覆盖率基础

## 什么是代码覆盖率

代码覆盖率（Code Coverage）是衡量测试完备性的重要指标。它告诉你在仿真过程中，DUT 的哪些代码被实际执行过、哪些没有。

代码覆盖率不能告诉你"测试是否正确"，但能告诉你"哪些代码还没测到"。

## 覆盖率类型

### 1. 行覆盖率（Line/Statement Coverage）

统计每条可执行语句是否被执行过。

```verilog
always @(posedge clk) begin
    if (en) begin                          // 行1
        data_out <= data_in + 1;           // 行2 ← 当 en=0 时这行不执行
    end else begin                         // 行3
        data_out <= data_out;              // 行4
    end
end
```

**目标：** 每条语句至少执行一次。

### 2. 分支覆盖率（Branch Coverage）

统计每个条件分支的 true/false 路径是否都被走到。

```verilog
// 分支1: en == 1 → 执行 data_out <= data_in + 1
// 分支2: en == 0 → 执行 data_out <= data_out
if (en)
    data_out <= data_in + 1;
else
    data_out <= data_out;

// 分支3: mode == 2'b00
// 分支4: mode == 2'b01
// 分支5: mode == 2'b10
// 分支6: mode == 2'b11
case (mode)
    2'b00: result = a + b;
    2'b01: result = a - b;
    2'b10: result = a * b;
    2'b11: result = a / b;
endcase
```

**目标：** 每个条件分支的两个方向都要覆盖。

### 3. 翻转覆盖率（Toggle Coverage）

统计每个信号的 0→1 和 1→0 翻转是否发生过。

```verilog
reg [3:0] counter;
// Toggle 覆盖要求:
// counter[0]: 0→1 ✓  1→0 ✓
// counter[1]: 0→1 ✓  1→0 ✓
// counter[2]: 0→1 ✗  1→0 ✗ （高位可能从未翻转）
// counter[3]: 0→1 ✗  1→0 ✗
```

**目标：** 每个 bit 都发生过 0→1 和 1→0 翻转。

### 4. 状态机覆盖率（FSM Coverage）

统计状态机的所有状态和状态转换是否都被访问过。

```
        ┌───┐
  reset→│IDLE│
        └─┬─┘
     start│
        ┌─▼────┐
        │BUSY  │
        └─┬──┬─┘
    done │  │ error
    ┌────▼┐ ┌▼────┐
    │DONE │ │ERROR│
    └─────┘ └─────┘

需要覆盖:
- 所有4个状态 ✓
- 所有5个状态转换 ✓
```

## 如何在仿真工具中收集覆盖率

### ModelSim/QuestaSim

```tcl
# 编译时开启覆盖率
vlog -cover bstf +cover=sbfecs source.v

# 或使用图形界面
vsim -coverage work.dut_tb

# 仿真结束后查看覆盖率报告
coverage report -file coverage_report.txt
coverage save coverage.ucdb
```

常用选项：
- `+cover=s` — 语句覆盖率
- `+cover=b` — 分支覆盖率
- `+cover=t` — 翻转覆盖率
- `+cover=f` — FSM 覆盖率
- `+cover=ecs` — 表达式/条件覆盖率

### Vivado XSim

```tcl
# 在仿真设置中勾选覆盖率收集
set_property -name {xsim.simulate.xsim.more_options} \
    -value {-coverage all} -objects [get_filesets sim_1]

# 或命令行
xelab -coverage all work.dut_tb
xsim work.dut_tb -runall
```

## 覆盖率目标建议

| 覆盖率类型 | 最低目标 | 推荐目标 |
|-----------|---------|---------|
| 语句覆盖率 | 95% | 100% |
| 分支覆盖率 | 90% | 100% |
| 翻转覆盖率 | 85% | 95% |
| FSM 覆盖率  | 95% | 100% |

### 无法达到 100% 的常见原因

1. **防御性代码** — 理论上不可达的 `default` 分支
2. **综合约束** — `full_case`/`parallel_case` 等综合指令
3. **仅仿真代码** — pragma 保护的仿真专用代码
4. **冗余逻辑** — 需要清理的死代码

对于确实无法覆盖的代码，建议使用覆盖率排除（Coverage Exclude）：

```verilog
// coverage off
assign debug_signal = internal_a ^ internal_b;
// coverage on
```

## 覆盖率驱动的验证流程

```
┌──────────┐    ┌──────────┐    ┌──────────┐
│ 编写测试  ├───→│ 运行仿真  ├───→│ 收集覆盖率│
└──────────┘    └──────────┘    └─────┬────┘
       ↑                              │
       │         ┌──────────┐         │
       └─────────┤ 分析缺口  │←────────┘
                 └──────────┘
```

1. 编写初始测试用例
2. 运行仿真并收集覆盖率
3. 分析覆盖率报告，找出未覆盖的代码
4. 针对未覆盖的代码编写新测试
5. 重复直到覆盖率达标

## 常见问题

**Q: 覆盖率 100% 是不是就够用了？**
A: 不够。100% 代码覆盖率只说明代码被跑过，不代表功能正确。还需要配合功能覆盖率（Functional Coverage）使用。

**Q: 翻转覆盖率和状态覆盖率有什么区别？**
A: 翻转覆盖率关注的是每个 bit 的 0/1 变化，状态覆盖率关注的是 FSM 状态的跳转路径。两者互补。

**Q: 覆盖率会增加多少仿真时间？**
A: 通常增加 20%-50% 的仿真时间。对于大型设计，可以只在回归测试的部分用例中开启。
