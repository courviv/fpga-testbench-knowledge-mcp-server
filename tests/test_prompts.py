"""Tests for MCP prompt generation.

Prompts are string-returning functions — we verify they produce coherent output.
"""

from fpga_testbench_mcp.server import create_testbench, debug_simulation


class TestCreateTestbenchPrompt:
    def test_returns_string_with_description(self):
        desc = "一个简单的 FIFO 模块，8 位数据宽度，16 深度"
        result = create_testbench(desc)
        assert isinstance(result, str)
        assert desc in result
        assert "testbench" in result.lower()

    def test_includes_knowledge_references(self):
        result = create_testbench("测试加法器")
        assert "knowledge://components/clock-reset" in result
        assert "template://basic-tb" in result

    def test_includes_step_by_step_guidance(self):
        result = create_testbench("测试乘法器")
        assert "DUT" in result
        assert "时钟" in result
        assert "复位" in result


class TestDebugSimulationPrompt:
    def test_returns_string_with_issue(self):
        issue = "波形全部显示为 X"
        result = debug_simulation(issue)
        assert isinstance(result, str)
        assert issue in result

    def test_includes_troubleshooting_steps(self):
        result = debug_simulation("时序违例")
        assert "波形" in result
        assert "调试" in result

    def test_includes_knowledge_references(self):
        result = debug_simulation("仿真卡住不动")
        assert "knowledge://" in result
