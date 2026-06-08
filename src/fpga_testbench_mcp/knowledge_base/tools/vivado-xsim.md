---
title: "Vivado XSim 使用指南"
category: tools
tags: [vivado, xsim, xilinx, simulation]
summary: "Vivado 仿真流程、XSim 配置与常见问题排查"
difficulty: beginner
---

# Vivado XSim 使用指南

## 概述

XSim 是 Xilinx Vivado 内置的 HDL 仿真器。虽然功能上不如 ModelSim/VCS 全面，但对于纯 Xilinx FPGA 设计，XSim 可以免去第三方仿真器的授权和配置。

## 仿真流程

```
RTL 源文件  →  添加仿真源文件  →  设置仿真选项  →  运行仿真  →  查看波形
```

### 在 Vivado GUI 中仿真

1. **添加仿真源文件**：Flow Navigator → Add Sources → Add or Create Simulation Sources
2. **设置顶层**：在 Sources 窗口右键 testbench 文件 → Set as Top
3. **启动仿真**：Flow Navigator → Simulation → Run Simulation
4. **选择行为仿真还是时序仿真**：通常选 Behavioral Simulation

### 在 Tcl 控制台仿真

```tcl
# 1. 编译仿真库（仅首次需要）
compile_simlib -simulator xsim -directory ./sim_lib

# 2. 设置仿真源文件
add_files -fileset sim_1 ./tb_dut.v
add_files -fileset sim_1 ./dut.v

# 3. 设置顶层模块
set_property top tb_dut [get_filesets sim_1]

# 4. 启动行为仿真
launch_simulation

# 5. 运行
run all
# 或运行指定时间
run 1us
```

## 命令行仿真（脱离 Vivado GUI）

可以使用 `xelab` 和 `xsim` 命令独立运行仿真：

```bash
# 1. 分析/编译 (xvlog)
xvlog --sv --work work ../rtl/dut.v
xvlog --sv --work work tb_dut.v

# 2. 精化 (xelab)
xelab --debug typical --snapshot tb_dut_snapshot work.tb_dut

# 3. 仿真 (xsim)
xsim tb_dut_snapshot --runall
```

### 带覆盖率的命令行仿真

```bash
# 编译
xvlog --sv --work work ../rtl/*.v tb_dut.v

# 精化（开启覆盖率）
xelab -coverage all --debug typical --snapshot tb_top work.tb_dut

# 运行
xsim tb_top --runall

# 查看覆盖率报告
xcrg -dir xsim.dir/xml_dump -report_format html -report_dir cov_report
```

## 仿真设置选项

在 Vivado 中通过属性设置仿真选项：

```tcl
# 设置仿真时间
set_property -name {xsim.simulate.runtime} -value {10us} \
    [get_filesets sim_1]

# 设置调试级别
set_property -name {xsim.elaborate.debug_level} -value {typical} \
    [get_filesets sim_1]
# 可选值: off | typical | all

# 设置 timescale
set_property -name {xsim.simulate.xsim.more_options} \
    -value {-timescale 1ns/1ps} [get_filesets sim_1]

# 设置覆盖率
set_property -name {xsim.simulate.xsim.more_options} \
    -value {-coverage all} [get_filesets sim_1]

# 设置日志文件
set_property -name {xsim.simulate.log} \
    -value {sim_output.log} [get_filesets sim_1]

# 设置波形数据库
set_property -name {xsim.simulate.wdb} \
    -value {wave.wdb} [get_filesets sim_1]

# 设置 SAIF 文件（功耗分析用）
set_property -name {xsim.simulate.saif} \
    -value {power.saif} [get_filesets sim_1]
```

## 波形查看

XSim 使用自己的波形格式 `.wdb`（Waveform Database）。

### 在 Tcl 中添加波形

```tcl
# 在仿真运行前添加信号
add_wave {{/tb_dut/clk}}
add_wave {{/tb_dut/rst_n}}
add_wave {{/tb_dut/u_dut/*}}

# 分组添加
add_wave_group "DUT接口" {
    /tb_dut/clk
    /tb_dut/rst_n
    /tb_dut/data_in
    /tb_dut/data_out
}

# 设置显示格式
add_wave -hex {{/tb_dut/data_in}}
add_wave -dec {{/tb_dut/counter}}
```

### 保存/恢复波形配置

```tcl
# 保存当前波形配置
save_wave_config wave_cfg.wcfg

# 恢复波形配置
open_wave_config wave_cfg.wcfg

# 启动仿真时加载波形配置
launch_simulation -wave_config wave_cfg.wcfg
```

## 使用 .tcl 脚本自动化仿真

```tcl
# sim_xsim.tcl — XSim 自动化仿真脚本
# 用法: vivado -mode batch -source sim_xsim.tcl

# 创建项目
create_project sim_proj ./sim_proj -part xc7z020clg400-1

# 添加源文件
add_files -fileset sim_1 {
    ../rtl/dut.v
    ../rtl/submodule.v
    tb_dut.v
}

# 设置顶层
set_property top tb_dut [get_filesets sim_1]

# 设置仿真选项
set_property -name {xsim.simulate.runtime} -value {1ms} \
    [get_filesets sim_1]
set_property -name {xsim.elaborate.debug_level} -value {typical} \
    [get_filesets sim_1]

# 启动仿真
launch_simulation

# 添加波形信号
add_wave {{/tb_dut/clk}}
add_wave {{/tb_dut/rst_n}}
add_wave {{/tb_dut/*}}

# 运行
run all

# 关闭
close_sim
```

## 使用 testbench 中的系统函数

```verilog
// 在 testbench 中控制 XSim 的仿真行为

// 保存波形到指定文件
initial begin
    $dumpfile("wave.vcd");   // 生成 VCD 波形
    $dumpvars(0, tb_dut);    // 层级 0 = 所有信号
end

// 最大仿真时间限制
`define SIM_TIMEOUT 10000000  // 10ms 超时

initial begin
    #`SIM_TIMEOUT;
    $display("仿真超时!");
    $finish;
end
```

## 常用 Tcl 命令速查

```tcl
# 仿真控制
run 100ns                # 运行 100ns
run all                  # 运行到结束
restart                  # 重新开始
current_time             # 查看当前仿真时间

# 信号操作
add_force clk {0 0ns 1 5ns} -repeat_every 10ns  # 生成时钟
add_force rst_n 0                                 # 强制复位
remove_forces                                     # 清除所有强制
get_value data_out                                # 获取信号值
get_value -hex data_out                           # 十六进制获取

# 波形窗口
add_wave {{/tb_dut/signal_name}}
remove_wave {{/tb_dut/signal_name}}
close_wave           # 关闭波形窗口

# 日志
current_fileset -simset  # 切换到仿真文件集
```

## 常见问题排查

**Q: 仿真卡住不动？**
A:
1. 检查是否有组合逻辑环或无限循环
2. 在 Tcl 中查看当前时间：`current_time`
3. 使用 `run 100ns` 代替 `run all` 看是否推进
4. 检查 `wait` 语句是否有死锁

**Q: 找不到 Xilinx 仿真库？**
A:
```tcl
# 编译仿真库
compile_simlib -simulator xsim -family all -directory ./sim_lib
# 或在项目设置中指向预编译库
set_property -name {xsim.simulate.user_compiled_library_dir} \
    -value {./sim_lib} [get_filesets sim_1]
```

**Q: 如何减小波形文件大小？**
A:
1. 在 `add_wave` 时只添加关键信号，不要 `add_wave /*`
2. 设置仿真时间上限，不要 `run all` 无限运行
3. 使用 `log_wave` 而不是 `add_wave`，可以选择性记录

**Q: XSim 和 ModelSim 的波形格式不兼容怎么办？**
A: 在 testbench 中使用 `$dumpfile` 生成标准 VCD 格式，可以在 GTKWave、ModelSim、VCS 中打开：

```verilog
initial begin
    $dumpfile("waveform.vcd");
    $dumpvars(0, tb_top);
end
```

## XSim vs ModelSim 对比

| 特性 | XSim | ModelSim/Questa |
|------|------|-----------------|
| 授权 | 随 Vivado 免费 | 需单独授权 |
| Xilinx IP 支持 | 原生支持 | 需编译 Xilinx 仿真库 |
| UVM 支持 | 基础支持 | 完整支持 |
| 波形格式 | .wdb | .wlf |
| 覆盖率 | 支持 | 更全面 |
| 仿真速度 | 中等 | 较快（优化更好） |
| 适用场景 | 纯 Xilinx 中小设计 | 大型/多厂商设计 |
