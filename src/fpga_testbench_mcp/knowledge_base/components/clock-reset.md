---
title: "时钟与复位生成"
category: components
tags: [clock, reset, generation, timing]
summary: "Testbench 中时钟生成方式与复位策略（同步/异步）"
difficulty: beginner
---

# 时钟与复位生成

## 时钟生成方法

### 方法一：`always` 块生成时钟（最常用）

```verilog
`timescale 1ns / 1ps

parameter CLK_PERIOD = 10;  // 10ns = 100MHz

reg clk;

initial clk = 0;
always #(CLK_PERIOD / 2) clk = ~clk;
```

### 方法二：可配置的时钟生成器

```verilog
module clk_gen #(
    parameter CLK_PERIOD = 10,       // 时钟周期（ns）
    parameter DUTY_CYCLE = 50,       // 占空比（%）
    parameter INITIAL_VALUE = 1'b0
) (
    output reg clk
);

    localparam HIGH_TIME = CLK_PERIOD * DUTY_CYCLE / 100;
    localparam LOW_TIME  = CLK_PERIOD - HIGH_TIME;

    initial clk = INITIAL_VALUE;

    always begin
        #HIGH_TIME clk = 1;
        #LOW_TIME  clk = 0;
    end

endmodule
```

### 方法三：生成多相时钟/分频时钟

```verilog
reg clk;
reg clk_2x;    // 2倍频
reg clk_div2;  // 2分频
reg clk_div4;  // 4分频

parameter CLK_PERIOD = 10;

// 基础时钟
initial clk = 0;
always #(CLK_PERIOD / 2) clk = ~clk;

// 2倍频时钟
initial clk_2x = 0;
always #(CLK_PERIOD / 4) clk_2x = ~clk_2x;

// 2分频时钟
initial clk_div2 = 0;
always @(posedge clk) clk_div2 = ~clk_div2;

// 4分频时钟
initial clk_div4 = 0;
always @(posedge clk_div2) clk_div4 = ~clk_div4;
```

### 方法四：时钟使能控制

```verilog
reg clk;
reg clk_en;

initial clk = 0;
always begin
    #(CLK_PERIOD / 2);
    if (clk_en) clk = ~clk;  // 仅在使能时翻转
    else        clk = clk;    // 保持
end
```

## 复位策略

### 同步复位

```verilog
// 同步复位 — 复位信号在时钟边沿被采样
always @(posedge clk) begin
    if (!rst_n) begin
        // 复位操作
        counter <= 4'd0;
        state   <= IDLE;
    end else begin
        // 正常工作
        counter <= counter + 1;
    end
end
```

**优点：**
- 电路完全同步，无亚稳态风险
- STA（静态时序分析）简单

**缺点：**
- 需要时钟存在才能复位
- 复位信号需满足建立/保持时间

### 异步复位

```verilog
// 异步复位 — 复位信号不依赖时钟边沿
always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        counter <= 4'd0;
    end else begin
        counter <= counter + 1;
    end
end
```

**优点：**
- 无需时钟即可复位
- 复位响应快

**缺点：**
- 复位释放时可能产生亚稳态
- 需要复位恢复时间（Recovery Time）检查

### 异步复位、同步释放（推荐）

```verilog
// Testbench 中生成异步复位、同步释放
reg rst_n;
reg rst_n_ff1, rst_n_ff2;  // 同步器

always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        rst_n_ff1 <= 1'b0;
        rst_n_ff2 <= 1'b0;
    end else begin
        rst_n_ff1 <= 1'b1;
        rst_n_ff2 <= rst_n_ff1;
    end
end

// 使用同步后的复位信号（连接到 DUT）
wire rst_n_synced = rst_n_ff2;
```

在 testbench 中，这一步通常直接用简单的方式：

```verilog
initial begin
    rst_n = 0;
    #(CLK_PERIOD * 10);   // 保持复位 10 个周期
    @(posedge clk);        // 在时钟边沿释放（同步释放）
    rst_n = 1;
end
```

## 完整 Testbench 时钟复位模板

```verilog
`timescale 1ns / 1ps

module tb_top;

    // ================= 时钟和复位 =================
    reg clk;
    reg rst_n;

    parameter CLK_PERIOD    = 10;   // 100 MHz
    parameter RESET_CYCLES  = 10;

    // 时钟生成
    initial clk = 0;
    always #(CLK_PERIOD / 2) clk = ~clk;

    // 复位生成
    initial begin
        rst_n = 0;
        repeat (RESET_CYCLES) @(posedge clk);
        rst_n = 1;
    end

    // ================= DUT 例化 =================
    // ...

    // ================= 测试激励 =================
    initial begin
        // 等待复位释放
        @(posedge rst_n);
        repeat (5) @(posedge clk);

        // 测试代码
        // ...

        $display("=== 仿真完成 ===");
        $finish;
    end

endmodule
```

## 常见问题

**Q: 时钟精度应该设置多少？**
A: 一般使用 `` `timescale 1ns / 1ps ``。对于高速设计（>500MHz），可以提高到 `1ns / 10fs`。

**Q: 如何处理多时钟域设计？**
A: 为每个时钟域分别生成时钟，接口处注意 CDC（跨时钟域）时序：

```verilog
reg clk_sys;   // 系统时钟 100MHz
reg clk_bus;   // 总线时钟 50MHz
reg clk_ddr;   // DDR 时钟 200MHz

parameter SYS_PERIOD = 10;
parameter BUS_PERIOD = 20;
parameter DDR_PERIOD = 5;
```

**Q: 复位需要多长时间？**
A: 一般 5-20 个时钟周期。关键是要覆盖设计中最长的复位序列（如 PLL 锁定时间）。
