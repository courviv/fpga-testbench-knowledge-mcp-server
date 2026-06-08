// ============================================================
// 模板: AXI4-Lite Master BFM
// 说明: 简化的 AXI4-Lite 主机总线功能模型，支持读写操作
// 参数:
//   {{data_width}} — 数据位宽 (默认: 32)
//   {{addr_width}} — 地址位宽 (默认: 32)
// ============================================================

`timescale 1ns / 1ps

module axi4_lite_master_bfm #(
    parameter DATA_WIDTH = {{data_width}},
    parameter ADDR_WIDTH = {{addr_width}},
    parameter TIMEOUT    = 1000     // 握手超时周期数
) (
    input  wire                     clk,
    input  wire                     rst_n,

    // ---- 写地址通道 ----
    output reg  [ADDR_WIDTH-1:0]    awaddr,
    output reg  [2:0]               awprot,
    output reg                      awvalid,
    input  wire                     awready,

    // ---- 写数据通道 ----
    output reg  [DATA_WIDTH-1:0]    wdata,
    output reg  [DATA_WIDTH/8-1:0]  wstrb,
    output reg                      wvalid,
    input  wire                     wready,

    // ---- 写响应通道 ----
    input  wire [1:0]               bresp,
    input  wire                     bvalid,
    output reg                      bready,

    // ---- 读地址通道 ----
    output reg  [ADDR_WIDTH-1:0]    araddr,
    output reg  [2:0]               arprot,
    output reg                      arvalid,
    input  wire                     arready,

    // ---- 读数据通道 ----
    input  wire [DATA_WIDTH-1:0]    rdata,
    input  wire [1:0]               rresp,
    input  wire                     rvalid,
    output reg                      rready
);

    // ================================================================
    // 初始化
    // ================================================================
    initial begin
        awaddr  = 0;
        awprot  = 3'b000;
        awvalid = 1'b0;
        wdata   = 0;
        wstrb   = {(DATA_WIDTH/8){1'b1}};
        wvalid  = 1'b0;
        bready  = 1'b0;
        araddr  = 0;
        arprot  = 3'b000;
        arvalid = 1'b0;
        rready  = 1'b0;
    end

    // ================================================================
    // 写操作 Task
    // ================================================================
    task write(
        input [ADDR_WIDTH-1:0] addr,
        input [DATA_WIDTH-1:0] data
    );
        integer timeout_cnt;
    begin
        // 等待复位释放
        if (!rst_n) @(posedge rst_n);

        // ---- 阶段 1: 发送写地址和数据 ----
        @(posedge clk);
        awaddr  <= addr;
        awvalid <= 1'b1;
        wdata   <= data;
        wvalid  <= 1'b1;

        // 等待握手完成（带超时）
        timeout_cnt = 0;
        while (!(awready && wready)) begin
            @(posedge clk);
            timeout_cnt = timeout_cnt + 1;
            if (timeout_cnt > TIMEOUT) begin
                $error("[AXI BFM] 写握手超时! addr=0x%0h", addr);
                awvalid <= 1'b0;
                wvalid  <= 1'b0;
                return;
            end
        end

        @(posedge clk);
        awvalid <= 1'b0;
        wvalid  <= 1'b0;

        // ---- 阶段 2: 等待写响应 ----
        bready <= 1'b1;
        timeout_cnt = 0;
        while (!bvalid) begin
            @(posedge clk);
            timeout_cnt = timeout_cnt + 1;
            if (timeout_cnt > TIMEOUT) begin
                $error("[AXI BFM] 写响应超时! addr=0x%0h", addr);
                bready <= 1'b0;
                return;
            end
        end

        if (bresp != 2'b00)
            $error("[AXI BFM] 写错误! addr=0x%0h, bresp=%b", addr, bresp);
        else
            $display("[AXI BFM] 写完成: addr=0x%0h data=0x%0h", addr, data);

        @(posedge clk);
        bready <= 1'b0;
    end
    endtask

    // ================================================================
    // 读操作 Task
    // ================================================================
    task read(
        input  [ADDR_WIDTH-1:0] addr,
        output [DATA_WIDTH-1:0] data
    );
        integer timeout_cnt;
    begin
        if (!rst_n) @(posedge rst_n);

        // ---- 阶段 1: 发送读地址 ----
        @(posedge clk);
        araddr  <= addr;
        arvalid <= 1'b1;

        timeout_cnt = 0;
        while (!arready) begin
            @(posedge clk);
            timeout_cnt = timeout_cnt + 1;
            if (timeout_cnt > TIMEOUT) begin
                $error("[AXI BFM] 读地址握手超时! addr=0x%0h", addr);
                arvalid <= 1'b0;
                return;
            end
        end

        @(posedge clk);
        arvalid <= 1'b0;

        // ---- 阶段 2: 等待读数据 ----
        rready <= 1'b1;
        timeout_cnt = 0;
        while (!rvalid) begin
            @(posedge clk);
            timeout_cnt = timeout_cnt + 1;
            if (timeout_cnt > TIMEOUT) begin
                $error("[AXI BFM] 读数据超时! addr=0x%0h", addr);
                rready <= 1'b0;
                return;
            end
        end

        data = rdata;
        if (rresp != 2'b00)
            $error("[AXI BFM] 读错误! addr=0x%0h, rresp=%b", addr, rresp);
        else
            $display("[AXI BFM] 读完成: addr=0x%0h data=0x%0h", addr, data);

        @(posedge clk);
        rready <= 1'b0;
    end
    endtask

endmodule
