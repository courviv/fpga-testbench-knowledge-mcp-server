---
title: "Avalon-MM 接口与 Testbench 集成"
category: bus-protocols
tags: [avalon, intel, bfm, memory-mapped]
summary: "Avalon-MM 接口时序、BFM 设计与 testbench 集成方法"
difficulty: intermediate
---

# Avalon-MM 接口与 Testbench 集成

## Avalon 接口概述

Avalon 是 Intel（原 Altera）FPGA 平台的标准互联接口，定义在 Platform Designer（原 Qsys）中使用。

### Avalon 系列接口

| 类型 | 全称 | 用途 |
|------|------|------|
| Avalon-MM | Memory-Mapped | 存储器映射访问（类似 AXI4） |
| Avalon-ST | Streaming | 流式数据传输（类似 AXI4-Stream） |
| Avalon-MM CSR | Control/Status Register | 寄存器配置（类似 AXI4-Lite） |

## Avalon-MM 基本信号

```
Master                          Slave
───────                        ───────
address ─────────────────────→ address
read    ─────────────────────→ read
readdata←───────────────────── readdata
write   ─────────────────────→ write
writedata─────────────────────→ writedata
waitrequest←────────────────── waitrequest
readdatavalid←──────────────── readdatavalid
clk     ─────────────────────→ clk
reset_n ─────────────────────→ reset_n
```

### 核心信号说明

| 信号 | 方向 | 宽度 | 说明 |
|------|------|------|------|
| `address` | M→S | 1-32 | 字节地址 |
| `read` | M→S | 1 | 读请求 |
| `readdata` | S→M | 8/16/32/64 | 读数据 |
| `readdatavalid` | S→M | 1 | 读数据有效（流水线模式） |
| `write` | M→S | 1 | 写请求 |
| `writedata` | M→S | 8/16/32/64 | 写数据 |
| `waitrequest` | S→M | 1 | 从设备忙，主机需等待 |
| `byteenable` | M→S | 2/4/8 | 字节使能（可选） |
| `burstcount` | M→S | 1-11 | 突发传输长度（可选） |

## Avalon-MM 传输时序

### 基本读传输（无等待）

```
clk         ┌─┐  ┌─┐  ┌─┐  ┌─┐  ┌─┐
       ─────┘ └──┘ └──┘ └──┘ └──┘ └──

address    ──<─A0─>──────────────
read       ──────┐        ┌──────
                 └────────┘

readdata   ──────────<─D0─>──────
readdatavalid─────────┐    ┌─────
                      └────┘
```

**关键时序：**
- `address` 和 `read` 在同一个时钟沿有效
- `readdata` 在下一个时钟周期返回
- `readdatavalid` 与 `readdata` 同时有效

### 带等待的写传输

```
clk         ┌─┐  ┌─┐  ┌─┐  ┌─┐  ┌─┐  ┌─┐
       ─────┘ └──┘ └──┘ └──┘ └──┘ └──┘ └──

address    ──<─A0──────────────────>──
write      ──────┐              ┌──────
                 └──────────────┘
writedata  ──<─D0──────────────────>──

waitrequest──────┐     ┌──────────────
                 └─────┘
                 ←等待→  (主机保持信号不变)
```

## Avalon-MM Master BFM 实现

```verilog
module avalon_mm_master_bfm #(
    parameter DATA_WIDTH = 32,
    parameter ADDR_WIDTH = 32,
    parameter BYTE_WIDTH = DATA_WIDTH / 8
) (
    input  wire                     clk,
    input  wire                     rst_n,

    // Avalon-MM 主机接口
    output reg  [ADDR_WIDTH-1:0]    address,
    output reg                      read,
    input  wire [DATA_WIDTH-1:0]    readdata,
    input  wire                     readdatavalid,
    output reg                      write,
    output reg  [DATA_WIDTH-1:0]    writedata,
    output reg  [BYTE_WIDTH-1:0]    byteenable,
    input  wire                     waitrequest
);

    // ============ 写操作 ============
    task avalon_write(input [ADDR_WIDTH-1:0] addr,
                      input [DATA_WIDTH-1:0] data);
    begin
        @(posedge clk);
        address    = addr;
        write      = 1'b1;
        writedata  = data;
        byteenable = {BYTE_WIDTH{1'b1}};  // 所有字节有效

        // 等待 waitrequest 释放
        while (waitrequest) @(posedge clk);

        @(posedge clk);
        write      = 1'b0;
        address    = {ADDR_WIDTH{1'b0}};

        $display("[Avalon BFM] 写完成: addr=0x%0h data=0x%0h", addr, data);
    end
    endtask

    // ============ 读操作 ============
    task avalon_read(input  [ADDR_WIDTH-1:0] addr,
                     output [DATA_WIDTH-1:0] data);
    begin
        @(posedge clk);
        address = addr;
        read    = 1'b1;

        // 等待 waitrequest 释放
        while (waitrequest) @(posedge clk);

        @(posedge clk);
        address = {ADDR_WIDTH{1'b0}};
        read    = 1'b0;

        // 等待读数据有效（流水线延迟）
        while (!readdatavalid) @(posedge clk);
        data = readdata;

        $display("[Avalon BFM] 读完成: addr=0x%0h data=0x%0h", addr, data);
    end
    endtask

    // ============ 初始化 ============
    initial begin
        address    = 0;
        read       = 0;
        write      = 0;
        writedata  = 0;
        byteenable = 0;
    end

endmodule
```

## Avalon-MM 与 AXI4 对比

| 特性 | Avalon-MM | AXI4 |
|------|-----------|------|
| 通道结构 | 共享地址/数据总线 | 5 个独立通道 |
| 握手方式 | waitrequest 反压 | VALID/READY 双向握手 |
| 流水线读 | readdatavalid 指示 | 独立读数据通道 |
| 突发传输 | burstcount 信号 | awlen/arlen 字段 |
| 字节使能 | byteenable | wstrb |
| 使用平台 | Intel (Altera) | Xilinx + 通用 |
| 复杂度 | 较简单 | 较复杂 |

## Testbench 集成示例

```verilog
module avalon_slave_tb;

    reg clk, rst_n;

    // ========== 时钟复位 ==========
    initial clk = 0;
    always #5 clk = ~clk;  // 100MHz

    initial begin
        rst_n = 0;
        #100 rst_n = 1;
    end

    // ========== BFM 例化 ==========
    wire [31:0] av_addr, av_wdata, av_rdata;
    wire        av_read, av_write, av_wait, av_readvalid;
    wire [3:0]  av_be;

    avalon_mm_master_bfm #(32, 32) bfm (
        .clk(clk), .rst_n(rst_n),
        .address(av_addr), .read(av_read), .readdata(av_rdata),
        .readdatavalid(av_readvalid), .write(av_write),
        .writedata(av_wdata), .byteenable(av_be),
        .waitrequest(av_wait)
    );

    // ========== DUT 例化 ==========
    my_avalon_slave u_dut (
        .clk(clk), .rst_n(rst_n),
        .avs_address(av_addr), .avs_read(av_read),
        .avs_readdata(av_rdata), .avs_readdatavalid(av_readvalid),
        .avs_write(av_write), .avs_writedata(av_wdata),
        .avs_byteenable(av_be), .avs_waitrequest(av_wait)
    );

    // ========== 测试 ==========
    reg [31:0] rdata;

    initial begin
        @(posedge rst_n);
        repeat (10) @(posedge clk);

        // 配置和验证
        bfm.avalon_write(32'h0000_0000, 32'h0000_0001);  // 控制寄存器
        bfm.avalon_write(32'h0000_0004, 32'hABCD_1234);  // 数据寄存器
        bfm.avalon_read (32'h0000_0008, rdata);           // 状态寄存器

        if (rdata[0])
            $display("DUT 初始化成功!");
        else
            $error("DUT 初始化失败!");

        $finish;
    end

endmodule
```

## 常见问题

**Q: waitrequest 一直为高是什么原因？**
A: 检查 DUT 是否处于复位状态，或者是否有未完成的传输。某些从设备在上电后需要初始化才能响应。

**Q: readdatavalid 延迟不确定怎么办？**
A: Avalon-MM 的读延迟可以是固定或可变的。在 BFM 中使用 `while (!readdatavalid) @(posedge clk)` 可以处理任意延迟。

**Q: 如何支持突发传输？**
A: 添加 `burstcount` 信号，在单个地址周期后传输指定数量的数据：

```verilog
task avalon_burst_write(input [31:0] addr, input [31:0] data [], input int len);
    integer i;
begin
    @(posedge clk);
    address    = addr;
    write      = 1;
    burstcount = len;
    for (i = 0; i < len; i++) begin
        writedata = data[i];
        while (waitrequest) @(posedge clk);
        if (i < len-1) @(posedge clk);
    end
    write = 0;
end
endtask
```
