---
title: "BFM 设计模式"
category: components
tags: [bfm, task, interface, stimulus]
summary: "任务型 BFM、接口封装、激励生成等常用 BFM 设计模式"
difficulty: intermediate
---

# BFM 设计模式

## 什么是 BFM

BFM（Bus Functional Model，总线功能模型）是 testbench 中用于产生总线周期级激励的组件。BFM 将底层信号时序封装为高层次的 task/function，使测试用例编写更加简洁。

```
┌─────────────────────────────────┐
│         Test Case               │
│  write(addr, data);             │
│  read(addr);                    │
└──────────────┬──────────────────┘
               │ 高层调用
┌──────────────▼──────────────────┐
│            BFM                   │
│  - 时序管理                      │
│  - 协议握手                      │
│  - 信号驱动                      │
└──────────────┬──────────────────┘
               │ 信号级
┌──────────────▼──────────────────┐
│            DUT                   │
└─────────────────────────────────┘
```

## 模式一：Task 型 BFM

最基础的模式，直接使用 Verilog task 封装总线操作。

```verilog
module axi_lite_master_bfm (
    // AXI4-Lite 主机接口
    input  wire        clk,
    input  wire        rst_n,
    output reg  [31:0] awaddr,
    output reg         awvalid,
    input  wire        awready,
    output reg  [31:0] wdata,
    output reg         wvalid,
    input  wire        wready,
    input  wire [1:0]  bresp,
    input  wire        bvalid,
    output reg         bready,
    output reg  [31:0] araddr,
    output reg         arvalid,
    input  wire        arready,
    input  wire [31:0] rdata,
    input  wire [1:0]  rresp,
    input  wire        rvalid,
    output reg         rready
);

    // ---- 写操作 task ----
    task axi_write(input [31:0] addr, input [31:0] data);
    begin
        // 写地址通道
        @(posedge clk);
        awaddr  <= addr;
        awvalid <= 1'b1;
        // 写数据通道（与地址同时发出）
        wdata   <= data;
        wvalid  <= 1'b1;

        // 等待地址握手完成
        wait (awready && wready);
        @(posedge clk);
        awvalid <= 1'b0;
        wvalid  <= 1'b0;

        // 等待写响应
        bready <= 1'b1;
        wait (bvalid);
        @(posedge clk);
        bready <= 1'b0;

        if (bresp != 0)
            $error("[BFM] 写响应错误: addr=0x%08h bresp=%d", addr, bresp);
    end
    endtask

    // ---- 读操作 task ----
    task axi_read(input [31:0] addr, output [31:0] data);
    begin
        // 读地址通道
        @(posedge clk);
        araddr  <= addr;
        arvalid <= 1'b1;

        wait (arready);
        @(posedge clk);
        arvalid <= 1'b0;

        // 等待读数据
        rready <= 1'b1;
        wait (rvalid);
        data = rdata;
        @(posedge clk);
        rready <= 1'b0;

        if (rresp != 0)
            $error("[BFM] 读响应错误: addr=0x%08h rresp=%d", addr, rresp);
    end
    endtask

    // ---- 初始化 ----
    initial begin
        awaddr  = 0; awvalid = 0;
        wdata   = 0; wvalid  = 0;
        bready  = 0;
        araddr  = 0; arvalid = 0;
        rready  = 0;
    end

endmodule
```

### 在 Testbench 中使用

```verilog
// 例化 BFM
axi_lite_master_bfm bfm (
    .clk   (clk),
    .rst_n (rst_n),
    .awaddr(awaddr), .awvalid(awvalid), .awready(awready),
    .wdata (wdata),  .wvalid (wvalid),  .wready (wready),
    .bresp (bresp),  .bvalid (bvalid),  .bready (bready),
    .araddr(araddr), .arvalid(arvalid), .arready(arready),
    .rdata (rdata),  .rresp  (rresp),   .rvalid (rvalid), .rready(rready)
);

reg [31:0] read_data;

initial begin
    @(posedge rst_n);
    repeat (5) @(posedge clk);

    // 寄存器配置
    bfm.axi_write(32'h0000_0000, 32'h0000_0001);  // 写控制寄存器
    bfm.axi_write(32'h0000_0004, 32'hABCD_1234);  // 写数据寄存器

    // 读取状态
    bfm.axi_read(32'h0000_0008, read_data);        // 读状态寄存器
    $display("状态寄存器: 0x%08h", read_data);
end
```

## 模式二：时序参数化 BFM

将时序参数提取为变量，便于适配不同速度等级的设备。

```verilog
module spi_master_bfm #(
    parameter SCLK_PERIOD = 100,     // SCLK 周期（ns）
    parameter CPOL = 0,              // 时钟极性
    parameter CPHA = 0               // 时钟相位
) (
    output reg sclk,
    output reg mosi,
    input  wire miso,
    output reg cs_n
);

    task spi_transfer(input [7:0] tx_data, output [7:0] rx_data);
        integer i;
    begin
        cs_n = 0;
        rx_data = 0;

        for (i = 7; i >= 0; i = i - 1) begin
            // 设置 MOSI
            mosi = tx_data[i];

            // 产生时钟
            if (CPOL == 0) begin
                #(SCLK_PERIOD / 2);
                if (CPHA == 0) rx_data[i] = miso;  // 第一个边沿采样
                sclk = 1;
                #(SCLK_PERIOD / 2);
                if (CPHA == 1) rx_data[i] = miso;  // 第二个边沿采样
                sclk = 0;
            end else begin
                #(SCLK_PERIOD / 2);
                if (CPHA == 0) rx_data[i] = miso;
                sclk = 0;
                #(SCLK_PERIOD / 2);
                if (CPHA == 1) rx_data[i] = miso;
                sclk = 1;
            end
        end

        cs_n = 1;
        #(SCLK_PERIOD * 2);
    end
    endtask

    initial begin
        sclk = CPOL;
        mosi = 0;
        cs_n = 1;
    end

endmodule
```

## 模式三：文件驱动的 BFM

从外部文件读取激励数据，便于批量测试和回归。

```verilog
module file_driven_bfm (
    input  wire clk,
    input  wire rst_n,
    output reg  [7:0]  data_out,
    output reg         valid
);

    integer fd;
    integer scan_result;
    reg [7:0] stim_data;

    task load_stimulus(input string filename);
    begin
        fd = $fopen(filename, "r");
        if (fd == 0) begin
            $error("无法打开激励文件: %s", filename);
            $finish;
        end

        while (!$feof(fd)) begin
            scan_result = $fscanf(fd, "%h", stim_data);
            if (scan_result == 1) begin
                @(posedge clk);
                data_out <= stim_data;
                valid    <= 1'b1;
                @(posedge clk);
                valid    <= 1'b0;
            end
        end

        $fclose(fd);
    end
    endtask

endmodule
```

激励文件格式（`stimulus.txt`）：
```
55
AA
12
34
FF
00
```

## 模式四：带随机约束的 BFM

在传统 Verilog 中使用 `$random` 或 `$urandom` 生成带约束的随机激励。

```verilog
task random_write(int count);
    integer i;
    reg [31:0] addr, data;
begin
    for (i = 0; i < count; i = i + 1) begin
        // 生成对齐到 4 字节边界的随机地址
        addr = {$urandom() & 32'hFFFF_FFFC};

        // 约束地址范围
        if (addr > 32'h0001_0000) addr = addr % 32'h0001_0000;

        data = $urandom();

        $display("[%0t] 随机写: addr=0x%08h, data=0x%08h", $time, addr, data);
        axi_write(addr, data);
        repeat($urandom_range(1, 5)) @(posedge clk);
    end
end
endtask
```

## BFM 设计原则

1. **接口独立** — BFM 只负责信号级协议，不包含测试逻辑
2. **时序可配** — 关键时序参数用 parameter 暴露
3. **错误检查** — BFM 内部检查协议级别的错误
4. **日志输出** — 重要的总线操作输出日志，便于调试

## 参考资料

- `knowledge://bus-protocols/axi4` — AXI4 协议详解
- `knowledge://bus-protocols/avalon-mm` — Avalon-MM 协议详解
- `knowledge://components/checkers` — 结果检查方法
- `template://axi-bfm` — AXI4-Lite BFM 代码模板
