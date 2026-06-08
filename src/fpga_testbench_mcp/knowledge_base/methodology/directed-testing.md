---
title: "定向测试方法"
category: methodology
tags: [verilog, testbench, directed-testing]
summary: "Verilog 定向测试的基本方法和最佳实践"
difficulty: beginner
---

# 定向测试方法

## 什么是定向测试

定向测试（Directed Testing）是最基础的 FPGA 验证方法。验证工程师针对 DUT 的特定功能，手动编写确定的激励信号，并观察输出波形或自动比对结果。

与约束随机测试（Constrained Random）不同，定向测试的每个测试用例都有明确的输入和期望输出。

## Testbench 基本结构

一个典型的 Verilog testbench 包含以下组成部分：

```
┌─────────────────────────────────────────┐
│              Testbench                   │
│                                          │
│  ┌──────────┐        ┌──────────────┐   │
│  │ 时钟生成器 │        │  复位生成器    │   │
│  └─────┬─────┘        └──────┬───────┘   │
│        │                     │           │
│  ┌─────▼─────────────────────▼───────┐   │
│  │              DUT                   │   │
│  │    (Device Under Test)             │   │
│  └─────┬─────────────────────┬───────┘   │
│        │                     │           │
│  ┌─────▼─────┐         ┌─────▼───────┐   │
│  │ 激励产生器 │         │  结果检查器   │   │
│  └───────────┘         └─────────────┘   │
└─────────────────────────────────────────┘
```

### 最小 Testbench 示例

```verilog
`timescale 1ns / 1ps

module dut_tb;

    // =================== 信号声明 ===================
    reg        clk;
    reg        rst_n;
    reg  [7:0] data_in;
    wire [7:0] data_out;

    // =================== DUT 例化 ===================
    dut u_dut (
        .clk     (clk),
        .rst_n   (rst_n),
        .data_in (data_in),
        .data_out(data_out)
    );

    // =================== 时钟生成 ===================
    parameter CLK_PERIOD = 10;  // 10ns = 100MHz

    initial clk = 0;
    always #(CLK_PERIOD / 2) clk = ~clk;

    // =================== 测试激励 ===================
    initial begin
        // 初始化
        rst_n   = 0;
        data_in = 8'h00;

        // 释放复位
        #(CLK_PERIOD * 5);
        rst_n = 1;
        #(CLK_PERIOD * 2);

        // Test Case 1: 写入 0x55
        @(posedge clk);
        data_in = 8'h55;
        #(CLK_PERIOD * 2);

        // Test Case 2: 写入 0xAA
        @(posedge clk);
        data_in = 8'hAA;
        #(CLK_PERIOD * 2);

        // 结束仿真
        #(CLK_PERIOD * 10);
        $display("=== 仿真结束 ===");
        $finish;
    end

endmodule
```

## 编写测试用例的最佳实践

### 1. 使用 `task` 封装操作

将常用的操作封装为 task，提高代码复用性和可读性：

```verilog
// 写操作 task
task write_data(input [7:0] data);
begin
    @(posedge clk);
    data_in = data;
    $display("[%0t] 写入数据: 0x%02h", $time, data);
end
endtask

// 使用 task
initial begin
    rst_n = 0;
    data_in = 8'h00;
    #(CLK_PERIOD * 5);
    rst_n = 1;
    #(CLK_PERIOD * 2);

    write_data(8'h55);
    write_data(8'hAA);
end
```

### 2. 添加自动结果检查

不要让仿真只是输出波形——应该自动比对结果：

```verilog
reg [7:0] expected_data;

always @(posedge clk) begin
    if (!rst_n) begin
        expected_data <= 8'h00;
    end else begin
        // 根据 DUT 功能计算期望值
        expected_data <= data_in + 1;  // 示例：DUT 输出 = 输入 + 1
    end
end

// 自动比对
always @(posedge clk) begin
    if (rst_n) begin
        if (data_out !== expected_data) begin
            $error("[%0t] 数据错误! 期望: 0x%02h, 实际: 0x%02h",
                   $time, expected_data, data_out);
        end else begin
            $display("[%0t] 数据正确: 0x%02h", $time, data_out);
        end
    end
end
```

### 3. 合理使用 `$display` / `$monitor` / `$error`

| 系统函数 | 用途 |
|---------|------|
| `$display` | 在调用时打印一次信息 |
| `$monitor` | 当监控信号变化时自动打印 |
| `$error` | 打印错误信息（不终止仿真） |
| `$fatal` | 打印错误并立即终止仿真 |
| `$warning` | 打印警告信息 |

### 4. 使用 `define` 或 `parameter` 管理配置

```verilog
`define CLK_PERIOD   10
`define RESET_CYCLES 5
`define SIM_TIMEOUT   1000000

// 超时保护
initial begin
    #`SIM_TIMEOUT;
    $error("仿真超时!");
    $finish;
end
```

## 常见问题

**Q: 波形全是 X（未知态）怎么办？**
A: 通常是因为：
1. 没有正确释放复位信号
2. 输入信号未驱动（悬空）
3. 寄存器未初始化

**Q: 仿真时间不推进？**
A: 检查是否有零延迟的无限循环组合逻辑，或 `always` 块敏感信号列表不完整。

**Q: 如何组织多个 test case？**
A: 建议使用 `$test$plusargs` 或宏定义在运行时选择不同的测试用例：

```verilog
initial begin
    if ($test$plusargs("TEST_CASE1")) begin
        run_test_case1();
    end else if ($test$plusargs("TEST_CASE2")) begin
        run_test_case2();
    end
end
```

## 参考资料

- `knowledge://components/clock-reset` — 时钟与复位生成详解
- `knowledge://components/checkers` — 结果检查方法详解
- `knowledge://components/bfm-patterns` — BFM 设计模式
- `template://basic-tb` — 基础 Testbench 代码模板
