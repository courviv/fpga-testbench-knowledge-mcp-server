---
title: "ModelSim/QuestaSim 使用指南"
category: tools
tags: [modelsim, questasim, simulation, waveform]
summary: "仿真脚本编写、波形查看、常用 Tcl 命令与调试技巧"
difficulty: beginner
---

# ModelSim/QuestaSim 使用指南

## 概述

ModelSim 和 QuestaSim 是 Siemens EDA（原 Mentor Graphics）的 HDL 仿真器。ModelSim 面向 FPGA 设计，QuestaSim 是增强版，支持更多高级验证功能。

| 版本 | 特点 |
|------|------|
| ModelSim PE | 基础版，适合中小型 FPGA |
| ModelSim DE | 增强版，更大设计容量 |
| QuestaSim | 全功能版，支持 UVM、覆盖率等 |

## 基本仿真流程

```
源文件(.v)  →  编译(vlog)  →  精化(vopt)  →  仿真(vsim)  →  波形查看
```

### 命令行流程

```tcl
# 1. 创建工作库
vlib work

# 2. 编译设计文件
vlog -work work ../rtl/dut.v
vlog -work work ../rtl/submodule.v
vlog -work work tb_dut.v

# 3. 启动仿真（不优化，调试用）
vsim -voptargs="+acc" work.tb_dut

# 4. 添加波形
add wave -divider "时钟和复位"
add wave tb_dut/clk tb_dut/rst_n

add wave -divider "DUT 接口"
add wave -hex tb_dut/data_in
add wave -hex tb_dut/data_out
add wave       tb_dut/data_valid

# 5. 运行仿真
run -all
# 或运行指定时间
run 1us
```

### 使用 .do 脚本

将命令保存为 `.do` 文件，一键运行：

```tcl
# sim.do — 仿真脚本
vlib work
vmap work work

# 编译
vlog -work work -sv +acc ../rtl/*.v
vlog -work work -sv +acc ./*.v

# 启动仿真
vsim -voptargs="+acc" -i work.tb_dut

# 添加波形
add wave -divider "时钟和复位"
add wave sim:/tb_dut/clk
add wave sim:/tb_dut/rst_n

add wave -divider "DUT"
add wave -hex sim:/tb_dut/u_dut/*

# 运行
run -all

# 保存波形
# wave format 在 ModelSim 启动时用: vsim -do sim.do -wlf wave.wlf
```

使用方法：
```bash
vsim -do sim.do
```

## 常用 Tcl 命令

### 波形管理

```tcl
# 添加信号到波形窗口
add wave signal_name
add wave -hex bus_signal           # 十六进制显示
add wave -bin bus_signal           # 二进制显示
add wave -dec counter              # 十进制显示
add wave -unsigned counter         # 无符号十进制

# 添加层级中的所有信号
add wave /tb_dut/u_dut/*

# 添加分隔线
add wave -divider "时钟域1"

# 删除信号
delete wave signal_name

# 放大/缩小
wave zoom full                     # 显示全部
wave zoom range 100ns 500ns       # 显示指定范围

# 光标操作
cursor add -time 250ns marker1
cursor set marker1
```

### 信号操作

```tcl
# 强制信号值
force /tb_dut/clk 0 0, 1 5ns -repeat 10ns
force /tb_dut/rst_n 0
force /tb_dut/rst_n 1 100ns

# 释放强制
noforce /tb_dut/rst_n

# 检查信号值
examine /tb_dut/data_out
examine -hex /tb_dut/data_out
examine -time 500ns /tb_dut/data_out
```

### 仿真控制

```tcl
# 运行控制
run 100ns              # 运行 100ns
run -all               # 运行到 $finish
run -continue          # 继续运行

# 断点
bp /tb_dut/dut.v 42   # 在源码 42 行设置断点
bp /tb_dut/dut.v 42 -cond {data_valid == 1}

# 重启
restart -f             # 重新开始仿真

# 退出
quit -sim
```

### 日志与输出

```tcl
# 记录 Transcript 窗口内容
transcript file sim_log.txt
transcript on

# 将信号值记录到文件
log -r /*               # 记录所有信号
log /tb_dut/u_dut/*     # 记录特定模块的信号

# 保存/加载波形
dataset save wave.wlf
dataset open wave.wlf
```

## 常用编译/仿真选项

```tcl
# 编译选项
vlog -sv                    # SystemVerilog 模式
vlog +acc                   # 全局可访问（调试用）
vlog +acc=rn                # 只使能寄存器/网络访问
vlog -cover sbceft          # 开启覆盖率
vlog -lint                  # 开启 lint 检查
vlog -timescale "1ns/1ps"   # 设置时间精度

# 仿真选项
vsim -voptargs="+acc"       # 保留所有可访问性
vsim -coverage              # 开启覆盖率收集
vsim -c                     # 命令行模式（无 GUI）
vsim -do script.do          # 启动时执行脚本
vsim -wlf wave.wlf          # 指定波形文件
vsim -assertdebug           # 断言调试
```

## 调试技巧

### 1. 定位 X 态传播源头

```tcl
# 添加所有信号，过滤 X 态
add wave -hex -color red /tb_dut/u_dut/*
when {/tb_dut/u_dut/data_out == 8'hXX} {
    echo "X detected at [expr $now/1ns] ns"
    # stop  ; # 可选: 停止仿真
}
```

### 2. 信号驱动源跟踪

```tcl
# 查看信号的驱动（Drivers）
drivers /tb_dut/u_dut/counter

# 查看信号的读取者（Readers）
readers /tb_dut/u_dut/counter
```

### 3. 数据流窗口（Dataflow）

在 GUI 中：选中信号 → 右键 → Add to Dataflow → 查看驱动/负载关系。

### 4. 存储器窗口

```tcl
# 查看存储器内容
mem display -addr 0 -words 256 /tb_dut/u_dut/ram_core
```

### 5. 虚拟信号

```tcl
# 创建虚拟总线
virtual signal {/tb_dut/u_dut/byte0 /tb_dut/u_dut/byte1
                /tb_dut/u_dut/byte2 /tb_dut/u_dut/byte3} my_32bit_bus
add wave -hex my_32bit_bus
```

## .f 文件批量编译

使用文件列表（.f）管理大型项目的编译顺序：

```
# filelist.f
+incdir+../include
../rtl/defines.v
../rtl/dut_top.v
../rtl/sub_a.v
../rtl/sub_b.v
../tb/dut_tb.v
```

编译命令：
```tcl
vlog -f filelist.f
```

## 常见问题排查

**Q: Error: (vsim-3033) 未找到顶层模块？**
A: 检查：
1. 模块名是否正确（区分大小写）
2. 是否已编译该文件（vlog）
3. 工作库是否正确（vsim work.module_name）

**Q: 波形窗口没有信号变化？**
A: 检查：
1. `timescale 设置是否正确
2. 是否添加了正确的信号路径（注意层级）
3. 使用 `add wave -r /*` 添加所有信号排查

**Q: 如何加速长时间仿真？**
A:
1. 使用 `vopt` 优化：`vsim -vopt work.tb`
2. 关闭波形记录：`log -r /*` 只记录关键信号
3. 使用命令行模式：`vsim -c`
4. 减少不必要的 `$display`

**Q: 如何在 ModelSim 中查看代码覆盖率？**
A:
```tcl
vlog -cover sbceft *.v
vsim -coverage work.tb
run -all
coverage report -file cov_report.txt
```
