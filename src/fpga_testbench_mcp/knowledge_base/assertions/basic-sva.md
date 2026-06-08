---
title: "SystemVerilog Assertion 入门"
category: assertions
tags: [sva, assertion, property, sequence]
summary: "SVA 基础语法、常用断言模式与仿真中的应用"
difficulty: intermediate
---

# SystemVerilog Assertion (SVA) 入门

## 什么是 SVA

SystemVerilog Assertions（SVA）是一种描述硬件时序行为的声明式语言。它可以在仿真中自动检查设计行为是否符合预期，是验证中最强大的工具之一。

> **注意：** SVA 是 SystemVerilog 的特性，但大多数 Verilog 仿真器（ModelSim、VCS、XSim）都支持 SVA。即使你的设计用纯 Verilog 编写，testbench 也可以使用 SVA。

## 立即断言 vs 并发断言

### 立即断言（Immediate Assertion）

在过程块中执行，像普通的 `if` 语句：

```verilog
always @(posedge clk) begin
    if (state == ACTIVE) begin
        assert (data_valid == 1'b1)
            $display("断言通过");
        else
            $error("断言失败: state=ACTIVE 但 data_valid=0");
    end
end
```

**特点：**
- 在过程块内执行
- 只在仿真时间的一个点检查
- 类似软件中的 assert

### 并发断言（Concurrent Assertion）

在时钟边沿自动触发，检查跨时间周期的时序属性：

```verilog
// 并发断言：req 发出后，必须在 1~5 个周期内收到 ack
property req_ack_property;
    @(posedge clk) disable iff (!rst_n)
    req |-> ##[1:5] ack;
endproperty

assert_req_ack: assert property (req_ack_property)
    $display("req->ack 时序正确");
else
    $error("req 未在规定时间内收到 ack!");
```

**特点：**
- 基于时钟自动评估
- 可以描述跨周期的时序关系
- 更强大也更复杂

## SVA 核心语法

### 序列（Sequence）

序列描述信号随时间变化的行为：

```verilog
// 基本序列：start 后跟两个 data_valid
sequence valid_seq;
    start ##1 data_valid ##1 data_valid;
endsequence

// 带参数的序列
sequence data_handshake(valid, ready);
    valid && ready;  // 握手发生
endsequence
```

### 属性（Property）

属性是断言的核心，描述一个必须成立的命题：

```verilog
// 基础属性
property simple_check;
    @(posedge clk) a && b;  // 每个周期 a 和 b 都为真？通常不实用
endproperty

// 蕴含属性（最常用）
property implication_check;
    @(posedge clk)
    req |-> ##[1:5] ack;  // req 后 1~5 周期内 ack
endproperty

// |-> 与 |=> 的区别
property overlap_impl;
    @(posedge clk)
    a |-> b;  // a 和 b 可在同一周期
endproperty

property nonoverlap_impl;
    @(posedge clk)
    a |=> b;  // b 必须在下一个周期（等同于 a |-> ##1 b）
endproperty
```

### 常用时序算子

| 算子 | 含义 | 示例 |
|------|------|------|
| `##N` | 延迟 N 个周期 | `a ##2 b` — a 后第 2 个周期 b |
| `##[M:N]` | 延迟 M~N 个周期 | `a ##[1:4] b` — a 后 1~4 个周期内 b |
| `[*N]` | 连续重复 N 次 | `a[*3]` — a 持续 3 个周期 |
| `[=N]` | 非连续重复 N 次 | `a[=3]` — a 出现 3 次（可不连续） |
| `[->N]` | 跟随重复（go-to） | `a[->3] ##1 b` — a 第 3 次出现后 b |
| `$rose(sig)` | 信号上升沿 | `$rose(req)` |
| `$fell(sig)` | 信号下降沿 | `$fell(grant)` |
| `$stable(sig)` | 信号稳定 | `$stable(config)` |
| `$past(sig, N)` | N 周期前的值 | `$past(data, 2)` |

## 常用断言模式

### 模式 1：握手协议检查

```verilog
// VALID 发出后必须在 16 个周期内收到 READY
property handshake_timeout(valid, ready, max_wait);
    @(posedge clk) disable iff (!rst_n)
    valid |-> ##[1:max_wait] ready;
endproperty

assert_handshake: assert property (handshake_timeout(
    data_valid, data_ready, 16
)) else $error("握手超时!");
```

### 模式 2：数据稳定性检查

```verilog
// 当 valid 有效时，data 在握手完成前必须保持稳定
property data_stable(valid, ready, data);
    @(posedge clk) disable iff (!rst_n)
    valid && !ready |=> $stable(data);
endproperty
```

### 模式 3：FIFO 不溢出/不读空

```verilog
// FIFO 不能写满时还写
property fifo_no_overflow(wr_en, full);
    @(posedge clk) disable iff (!rst_n)
    wr_en |-> !full;
endproperty

// FIFO 不能读空时还读
property fifo_no_underflow(rd_en, empty);
    @(posedge clk) disable iff (!rst_n)
    rd_en |-> !empty;
endproperty
```

### 模式 4：状态机合法跳转

```verilog
// 状态机只能按合法路径跳转
property fsm_legal_transition;
    @(posedge clk) disable iff (!rst_n)
    (state == IDLE)  |=> (state inside {IDLE, BUSY}) &&
    (state == BUSY)  |=> (state inside {BUSY, DONE, ERROR}) &&
    (state == DONE)  |=> (state inside {DONE, IDLE}) &&
    (state == ERROR) |=> (state == IDLE);
endproperty
```

### 模式 5：计数器/范围检查

```verilog
// 计数器不超出范围
property counter_in_range(cnt, max_val);
    @(posedge clk) disable iff (!rst_n)
    cnt <= max_val;
endproperty

// 计数器递增正确
property counter_increment(cnt);
    @(posedge clk) disable iff (!rst_n)
    (cnt_en && !cnt_clr) |=> (cnt == $past(cnt) + 1);
endproperty
```

## 在 Testbench 中使用 SVA

### 方式一：直接在 testbench 中写

```verilog
module dut_tb;

    // ... DUT 例化 ...

    // 检查 DUT 的输出不会出现 X
    property no_x_on_valid;
        @(posedge clk) disable iff (!rst_n)
        data_valid |-> !$isunknown(data_out);
    endproperty

    assert_no_x: assert property (no_x_on_valid)
        $display("OK");
    else
        $error("data_out 出现 X!");

endmodule
```

### 方式二：绑定到 DUT（bind）

```verilog
// 在独立文件中定义 SVA 模块
module dut_assertions (
    input wire clk,
    input wire rst_n,
    input wire data_valid,
    input wire [7:0] data_out
);

    property no_x_check;
        @(posedge clk) disable iff (!rst_n)
        data_valid |-> !$isunknown(data_out);
    endproperty

    assert property (no_x_check);

endmodule

// 在 testbench 中 bind
bind dut dut_assertions u_assertions (
    .clk(clk), .rst_n(rst_n), ...
);
```

## 覆盖率属性（Cover Property）

除了断言，SVA 还可以用于覆盖率的收集：

```verilog
// 检查是否覆盖到"req 后 1 周期 ack"的场景
cover_req_ack_fast: cover property (
    @(posedge clk) disable iff (!rst_n)
    req |-> ##1 ack
);

// 检查是否覆盖到"连续读 4 次"的场景
cover_burst_read: cover property (
    @(posedge clk) disable iff (!rst_n)
    rd_en [*4]
);
```

## 仿真器中的 SVA 控制

```tcl
# ModelSim: 开启断言
vlog -sv +assert source.sv

# VCS: 开启断言
vcs -assert svaext

# 仿真时控制断言
# $asserton;   — 开启所有断言
# $assertoff;  — 关闭所有断言
# $assertkill; — 终止所有断言检查
```

## 常见问题

**Q: 断言太多会不会拖慢仿真？**
A: 会有影响。建议：
- 关键协议接口必须加断言
- 内部逻辑选择性添加
- 可以使用 `$assertoff` 在长仿真中临时关闭

**Q: 并发断言和立即断言怎么选？**
A:
- 检查时序关系 → 并发断言
- 检查当前值/组合逻辑 → 立即断言
- 检查状态机 → 两者皆可，并发断言更清晰

**Q: disable iff 是什么意思？**
A: 在复位期间禁用断言检查，避免误报。通常写作：
```verilog
@(posedge clk) disable iff (!rst_n)
```
