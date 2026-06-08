// ============================================================
// 模板: 时钟生成模块
// 说明: 可配置频率和占空比的时钟生成模块
// 参数:
//   {{clk_period}}  — 时钟周期（ns） (默认: 10)
//   {{duty_cycle}}  — 占空比（%）  (默认: 50)
// ============================================================

`timescale 1ns / 1ps

module clk_gen #(
    parameter CLK_PERIOD   = {{clk_period}},       // 时钟周期 (ns)
    parameter DUTY_CYCLE   = {{duty_cycle}},       // 占空比 (%)
    parameter INIT_VALUE   = 1'b0,                 // 初始值
    parameter JITTER_PCT   = 0                     // 抖动百分比 (0 表示无抖动)
) (
    output reg clk
);

    // 计算高低电平时间
    localparam real HIGH_TIME = CLK_PERIOD * DUTY_CYCLE / 100.0;
    localparam real LOW_TIME  = CLK_PERIOD - HIGH_TIME;

    // 初始值
    initial clk = INIT_VALUE;

    // 无抖动模式
    if (JITTER_PCT == 0) begin : ideal_clock
        always begin
            #HIGH_TIME clk = 1;
            #LOW_TIME  clk = 0;
        end
    end else begin : jittered_clock
        // 带抖动的时钟（用于时序裕量测试）
        integer hi_jitter, lo_jitter;
        always begin
            hi_jitter = $urandom_range(-JITTER_PCT * HIGH_TIME / 100,
                                        JITTER_PCT * HIGH_TIME / 100);
            lo_jitter = $urandom_range(-JITTER_PCT * LOW_TIME / 100,
                                        JITTER_PCT * LOW_TIME / 100);
            #(HIGH_TIME + hi_jitter) clk = 1;
            #(LOW_TIME  + lo_jitter) clk = 0;
        end
    end

endmodule
