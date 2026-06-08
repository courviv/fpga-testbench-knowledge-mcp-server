---
title: "AXI4 协议基础与 BFM 设计"
category: bus-protocols
tags: [axi4, amba, bfm, protocol]
summary: "AXI4 通道结构、握手机制与简化 BFM 实现"
difficulty: intermediate
---

# AXI4 协议基础与 BFM 设计

## AXI4 概述

AXI4（Advanced eXtensible Interface 4）是 ARM AMBA 规范中的高性能总线协议，广泛用于 FPGA 和 ASIC 设计中的 IP 互联。

### AXI4 三种变体

| 类型 | 特点 | 典型用途 |
|------|------|---------|
| AXI4 | 全功能，支持突发传输 | 高速存储器访问 |
| AXI4-Lite | 简化版，单次传输，无突发 | 寄存器配置接口 |
| AXI4-Stream | 无地址，纯数据流 | 视频/数据流处理 |

## AXI4 通道结构

AXI4 使用 5 个独立的单向通道：

```
                 ┌──────────────┐
   写地址通道 ──→ │              │
   (AW)          │              │
   写数据通道 ──→ │    Slave     │
   (W)           │   (DUT)     │
   写响应通道 ←── │              │
   (B)           │              │
   读地址通道 ──→ │              │
   (AR)          │              │
   读数据通道 ←── │              │
   (R)           └──────────────┘
```

### 各通道信号

| 通道 | 信号 | 方向 | 说明 |
|------|------|------|------|
| 写地址 (AW) | `awaddr`, `awvalid`, `awready` | M→S | 写地址和传输属性 |
| 写数据 (W) | `wdata`, `wstrb`, `wvalid`, `wready`, `wlast` | M→S | 写数据，wstrb 为字节使能 |
| 写响应 (B) | `bresp`, `bvalid`, `bready` | S→M | 写完成响应 |
| 读地址 (AR) | `araddr`, `arvalid`, `arready` | M→S | 读地址和传输属性 |
| 读数据 (R) | `rdata`, `rresp`, `rvalid`, `rready`, `rlast` | S→M | 读数据和传输完成标志 |

## 握手机制

所有通道使用相同的 VALID/READY 握手：

```
clk    ┌─┐  ┌─┐  ┌─┐  ┌─┐  ┌─┐
       │ │  │ │  │ │  │ │  │ │
     ──┘ └──┘ └──┘ └──┘ └──┘ └──

VALID ────────┐                 ┌───────
              └─────────────────┘

READY ────────────┐     ┌───────────────
                  └─────┘

     ← 握手发生 →
```

**握手规则：**
1. 发送方（Source）在 VALID 有效后必须保持信号稳定直到握手完成
2. 接收方（Destination）可以在 VALID 有效后任意时刻拉高 READY
3. 握手在 VALID=1 且 READY=1 的时钟上升沿完成
4. VALID 不能依赖 READY（防止死锁）

## AXI4-Lite BFM 实现

完整的 AXI4-Lite Master BFM，支持单次读写：

```verilog
module axi4_lite_master_bfm #(
    parameter DATA_WIDTH = 32,
    parameter ADDR_WIDTH = 32
) (
    input  wire                     clk,
    input  wire                     rst_n,

    // 写地址通道
    output reg  [ADDR_WIDTH-1:0]    awaddr,
    output reg  [2:0]               awprot,
    output reg                      awvalid,
    input  wire                     awready,

    // 写数据通道
    output reg  [DATA_WIDTH-1:0]    wdata,
    output reg  [DATA_WIDTH/8-1:0]  wstrb,
    output reg                      wvalid,
    input  wire                     wready,

    // 写响应通道
    input  wire [1:0]               bresp,
    input  wire                     bvalid,
    output reg                      bready,

    // 读地址通道
    output reg  [ADDR_WIDTH-1:0]    araddr,
    output reg  [2:0]               arprot,
    output reg                      arvalid,
    input  wire                     arready,

    // 读数据通道
    input  wire [DATA_WIDTH-1:0]    rdata,
    input  wire [1:0]               rresp,
    input  wire                     rvalid,
    output reg                      rready
);

    // ============ 写操作 ============
    task write(input [ADDR_WIDTH-1:0] addr, input [DATA_WIDTH-1:0] data);
    begin
        // 阶段1: 发送写地址
        awaddr  <= addr;
        awprot  <= 3'b000;
        awvalid <= 1'b1;

        // 阶段2: 同时发送写数据
        wdata   <= data;
        wstrb   <= {(DATA_WIDTH/8){1'b1}};  // 所有字节有效
        wvalid  <= 1'b1;

        // 等待两个握手都完成
        wait (awready && wready);
        @(posedge clk);
        awvalid <= 1'b0;
        wvalid  <= 1'b0;

        // 阶段: 等待写响应
        bready <= 1'b1;
        wait (bvalid);
        @(posedge clk);
        bready <= 1'b0;

        if (bresp != 2'b00)
            $error("[AXI BFM] 写错误! addr=0x%0h, resp=%b", addr, bresp);
        else
            $display("[AXI BFM] 写完成: addr=0x%0h data=0x%0h", addr, data);
    end
    endtask

    // ============ 读操作 ============
    task read(input [ADDR_WIDTH-1:0] addr, output [DATA_WIDTH-1:0] data);
    begin
        // 发送读地址
        araddr  <= addr;
        arprot  <= 3'b000;
        arvalid <= 1'b1;

        wait (arready);
        @(posedge clk);
        arvalid <= 1'b0;

        // 等待读数据
        rready <= 1'b1;
        wait (rvalid);
        @(posedge clk);
        data = rdata;
        rready <= 1'b0;

        if (rresp != 2'b00)
            $error("[AXI BFM] 读错误! addr=0x%0h, resp=%b", addr, rresp);
        else
            $display("[AXI BFM] 读完成: addr=0x%0h data=0x%0h", addr, data);
    end
    endtask

    // ============ 初始化 ============
    initial begin
        awaddr  = 0; awprot = 0; awvalid = 0;
        wdata   = 0; wstrb  = 0; wvalid  = 0;
        bready  = 0;
        araddr  = 0; arprot = 0; arvalid = 0;
        rready  = 0;
    end

endmodule
```

## AXI4 突发传输（Burst）

AXI4 全功能版本支持突发传输，一次地址可以传输多个数据：

```verilog
task burst_write(
    input [ADDR_WIDTH-1:0] start_addr,
    input [7:0]            burst_len,    // 突发长度-1 (1~16)
    input [2:0]            burst_size,   // 每拍字节数
    input [1:0]            burst_type    // FIXED/INCR/WRAP
);
    integer i;
begin
    // 发送地址（含突发信息）
    awaddr  = start_addr;
    awlen   = burst_len;
    awsize  = burst_size;
    awburst = burst_type;
    awvalid = 1;
    // ... (突发数据发送逻辑)
end
endtask
```

| burst_type | 值 | 行为 |
|---|---|---|
| FIXED | 2'b00 | 所有数据传输到同一地址（FIFO 场景） |
| INCR | 2'b01 | 地址递增（最常用） |
| WRAP | 2'b10 | 地址在边界内回绕（Cache 行填充） |

## Testbench 集成示例

```verilog
module axi_register_tb;

    reg clk, rst_n;
    // AXI 接口信号...
    // DUT 例化...

    axi4_lite_master_bfm #(
        .DATA_WIDTH(32),
        .ADDR_WIDTH(32)
    ) bfm (.clk(clk), .rst_n(rst_n), ...);

    reg [31:0] rdata;

    initial begin
        clk = 0;
        rst_n = 0;
        #100 rst_n = 1;
        repeat (5) @(posedge clk);

        // 配置 DUT 寄存器
        bfm.write(32'h0000_0000, 32'h0000_0003);  // 控制寄存器: 使能+启动
        bfm.write(32'h0000_0004, 32'hDEAD_BEEF);  // 数据寄存器
        bfm.read (32'h0000_0008, rdata);           // 读状态寄存器

        if (rdata[0] !== 1'b1)
            $error("状态寄存器 bit0 应为 1!");
    end

endmodule
```

## 常见问题

**Q: AXI4 和 AXI4-Lite 的主要区别？**
A: AXI4-Lite 不支持突发传输，每次只传一个数据（burst_len=0），适合寄存器配置。

**Q: 握手超时怎么处理？**
A: 在 BFM 中添加超时机制：

```verilog
task wait_handshake_with_timeout(input int timeout_cycles);
    repeat (timeout_cycles) begin
        @(posedge clk);
        if (awready && awvalid) return;  // 握手成功
    end
    $error("[BFM] 握手超时!");
endtask
```

**Q: AXI4-Stream 怎么用？**
A: AXI4-Stream 只有 TVALID/TREADY/TDATA 三个核心信号，无地址，适合单向数据流。详见 `knowledge://bus-protocols/avalon-mm` 与 Avalon-ST 的对比。

## 参考资料

- `template://axi-bfm` — AXI4-Lite BFM 完整代码模板
- `knowledge://components/bfm-patterns` — BFM 设计模式
