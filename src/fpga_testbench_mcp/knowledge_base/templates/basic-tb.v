// ============================================================
// 模板: 基础 Testbench 骨架
// 说明: 包含时钟、复位、DUT 例化、简单激励的完整 testbench 模板
// 参数:
//   {{module_name}} — 被测模块名称 (默认: dut)
//   {{clk_period}}  — 时钟周期（ns） (默认: 10)
// ============================================================

`timescale 1ns / 1ps

module {{module_name}}_tb;

    // =================== 参数定义 ===================
    parameter CLK_PERIOD   = {{clk_period}};   // 时钟周期
    parameter RESET_CYCLES = 10;               // 复位周期数

    // =================== 信号声明 ===================
    reg        clk;
    reg        rst_n;

    // TODO: 根据 DUT 接口添加信号
    // reg  [7:0] data_in;
    // wire [7:0] data_out;
    // reg        data_valid;

    // =================== DUT 例化 ===================
    {{module_name}} u_dut (
        .clk  (clk),
        .rst_n(rst_n)
        // TODO: 连接其余端口
        // .data_in (data_in),
        // .data_out(data_out)
    );

    // =================== 时钟生成 ===================
    initial clk = 0;
    always #(CLK_PERIOD / 2) clk = ~clk;

    // =================== 复位生成 ===================
    initial begin
        rst_n = 0;
        repeat (RESET_CYCLES) @(posedge clk);
        rst_n = 1;
    end

    // =================== 测试激励 ===================
    initial begin
        // 等待复位释放
        @(posedge rst_n);
        repeat (5) @(posedge clk);

        // --------------------------------------------------
        // Test Case 1
        // --------------------------------------------------
        $display("[%0t] ===== Test Case 1 =====", $time);
        // TODO: 添加激励代码

        // --------------------------------------------------
        // Test Case 2
        // --------------------------------------------------
        $display("[%0t] ===== Test Case 2 =====", $time);
        // TODO: 添加激励代码

        // --------------------------------------------------
        // 仿真结束
        // --------------------------------------------------
        #(CLK_PERIOD * 20);
        $display("[%0t] ===== 仿真完成 =====", $time);
        $finish;
    end

    // =================== 波形保存 ===================
    initial begin
        $dumpfile("{{module_name}}_tb.vcd");
        $dumpvars(0, {{module_name}}_tb);
    end

    // =================== 超时保护 ===================
    initial begin
        #10000000;  // 10ms 超时
        $error("仿真超时!");
        $finish;
    end

endmodule
