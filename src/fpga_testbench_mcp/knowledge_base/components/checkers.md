---
title: "结果检查方法"
category: components
tags: [checker, golden-data, assertion, self-checking]
summary: "Golden data 比较、assertion 检查、自检 testbench 设计"
difficulty: intermediate
---

# 结果检查方法

## 为什么需要自动结果检查

手动查看波形来验证结果是低效且不可靠的。一个好的 testbench 应该自动完成结果检查，只在出错时才需要工程师介入。

## 方法一：Golden Data 比较

将 DUT 的输出与已知正确的"黄金数据"进行比较。

### 方式 A：内嵌期望值

```verilog
reg [7:0] expected;

always @(posedge clk) begin
    if (!rst_n) begin
        expected <= 8'h00;
    end else begin
        expected <= data_in + 1;  // DUT 功能: 输出 = 输入 + 1
    end
end

always @(posedge clk) begin
    if (rst_n) begin
        if (data_out !== expected) begin
            $error("[%0t] 数据错误! 期望: 0x%02h, 实际: 0x%02h",
                   $time, expected, data_out);
        end else begin
            $display("[%0t] 数据正确: 0x%02h = 0x%02h + 1",
                     $time, data_out, data_in);
        end
    end
end
```

### 方式 B：参考模型（Reference Model）

对于复杂设计，使用独立的参考模型生成期望输出：

```verilog
module reference_model (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [7:0]  data_in,
    output reg  [7:0]  expected_out
);

    // 参考模型：用行为级描述实现与 DUT 相同的功能
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            expected_out <= 8'h00;
        end else begin
            // 行为级计算（DUT 是 RTL 级实现）
            if (data_in > 8'h80)
                expected_out <= data_in >> 1;
            else
                expected_out <= data_in << 1;
        end
    end

endmodule

// 在 testbench 中集成
reference_model u_ref (
    .clk         (clk),
    .rst_n       (rst_n),
    .data_in     (data_in),
    .expected_out(expected_out_pipe)
);
```

### 方式 C：从文件加载 Golden Data

```verilog
integer fd;
reg [7:0] golden_data;

initial begin
    fd = $fopen("golden_data.hex", "r");
    if (fd == 0) begin
        $error("无法打开 golden data 文件!");
        $finish;
    end
end

// 逐笔比对
always @(posedge clk) begin
    if (data_valid) begin
        if (!$feof(fd)) begin
            $fscanf(fd, "%h", golden_data);
            if (data_out !== golden_data) begin
                $error("[%0t] 比对错误! 期望: 0x%02h, 实际: 0x%02h",
                       $time, golden_data, data_out);
            end
        end
    end
end
```

## 方法二：自检 Testbench（Self-Checking）

在 testbench 中集成计分板（Scoreboard），自动追踪事务和比对结果。

```verilog
module self_checking_tb;

    // ========== 计分板 ==========
    // 队列：存储待检查的事务
    reg [7:0] expected_queue [$];  // SystemVerilog 语法
    reg [7:0] actual_queue [$];

    integer pass_count, fail_count;

    // 期望值入队
    always @(posedge clk) begin
        if (rst_n && input_valid) begin
            expected_queue.push_back(data_in + 1);
        end
    end

    // 实际值入队
    always @(posedge clk) begin
        if (rst_n && output_valid) begin
            actual_queue.push_back(data_out);
            check_result();
        end
    end

    // 结果检查
    task check_result();
        reg [7:0] exp, act;
    begin
        if (expected_queue.size() > 0 && actual_queue.size() > 0) begin
            exp = expected_queue.pop_front();
            act = actual_queue.pop_front();

            if (exp !== act) begin
                $error("[%0t] 比对错误! 期望: 0x%02h, 实际: 0x%02h",
                       $time, exp, act);
                fail_count++;
            end else begin
                pass_count++;
            end
        end
    end
    endtask

    // 最终报告
    final begin
        $display("========== 测试报告 ==========");
        $display("通过: %0d", pass_count);
        $display("失败: %0d", fail_count);
        $display("总计: %0d", pass_count + fail_count);

        // 检查队列是否还有残留
        if (expected_queue.size() > 0)
            $error("期望队列残留 %0d 项未检查!", expected_queue.size());
        if (actual_queue.size() > 0)
            $error("实际队列残留 %0d 项未检查!", actual_queue.size());

        if (fail_count > 0)
            $display("测试结果: 失败!");
        else
            $display("测试结果: 通过!");
    end

endmodule
```

## 方法三：使用 SystemVerilog Assertions (SVA)

```verilog
// 简单断言：数据不应为 X
assert_property_data_valid: assert property (
    @(posedge clk) disable iff (!rst_n)
    (data_valid |-> !$isunknown(data_out))
) else $error("[%0t] 数据输出为 X!", $time);

// 范围断言：计数器不应溢出
assert_property_counter_range: assert property (
    @(posedge clk) disable iff (!rst_n)
    (counter >= 0 && counter <= MAX_VALUE)
) else $error("[%0t] 计数器超出范围: %0d", $time, counter);

// 握手协议检查
assert_property_handshake: assert property (
    @(posedge clk) disable iff (!rst_n)
    (valid |-> ##[1:16] ready)
) else $error("[%0t] 握手超时!", $time);
```

## 检查策略选择指南

| 场景 | 推荐方法 | 理由 |
|------|---------|------|
| 简单组合逻辑 | 内嵌期望值 | 实现简单，期望容易计算 |
| 算法型 DUT | 参考模型 | 行为级参考更易理解和维护 |
| 有历史数据 | Golden Data 文件 | 可复用实际采集的数据 |
| 流水线 DUT | 计分板 | 自动处理顺序和延迟 |
| 协议接口 | SVA 断言 | 精确的时序检查 |
| 混合场景 | 多种方法组合 | 各取所长 |

## 常见错误和调试

**Q: 为什么比对总是失败？**
A: 检查以下几点：
1. 比对时机不对——是否考虑了流水线延迟？
2. 数据位宽不匹配——注意有无符号扩展
3. 异步时钟域——CDC 是否需要同步？

**Q: 流水线 DUT 如何比对？**
A: 将期望值同样延迟对应周期：

```verilog
// 假设 DUT 有 3 级流水线
reg [7:0] expected_d1, expected_d2, expected_d3;

always @(posedge clk) begin
    expected_d1 <= data_in + 1;
    expected_d2 <= expected_d1;
    expected_d3 <= expected_d2;
end

// 使用延迟后的期望值比对
always @(posedge clk) begin
    if (data_out !== expected_d3)
        $error("比对错误!");
end
```
