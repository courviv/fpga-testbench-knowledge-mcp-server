"""Tests for MCP tool functions (call the underlying loader directly)."""

from fpga_testbench_mcp.resources import loader


class TestSearchKnowledge:
    def test_search_finds_axi(self):
        results = loader.search_knowledge("AXI")
        assert len(results) >= 1

    def test_search_returns_ranked(self):
        """第一个结果的分数不应低于后面的。"""
        results = loader.search_knowledge("覆盖率")
        if len(results) >= 2:
            # code-coverage 应该排在最前面
            assert results[0].id == "code-coverage"

    def test_search_with_category_constraint(self):
        results = loader.search_knowledge("覆盖率", category="methodology")
        assert len(results) == 1
        assert results[0].id == "code-coverage"


class TestListTopics:
    def test_list_all_topics(self):
        articles = loader.get_articles_by_category()
        assert len(articles) == 10

    def test_list_topics_by_category(self):
        articles = loader.get_articles_by_category("bus-protocols")
        assert len(articles) == 2
        ids = [a.id for a in articles]
        assert "axi4" in ids
        assert "avalon-mm" in ids

    def test_each_article_has_summary(self):
        for article in loader.get_articles_by_category():
            assert article.summary, f"{article.id} has no summary"


class TestGetTemplate:
    def test_get_template_basic_tb(self):
        content = loader.load_template("basic-tb", {"module_name": "test"})
        assert content is not None
        assert "module test_tb" in content

    def test_get_template_default_values(self):
        """不传参数时使用默认值。"""
        content = loader.load_template("basic-tb")
        # 默认 module_name = dut
        assert "module dut_tb" in content
        # 默认 clk_period = 10
        assert "CLK_PERIOD   = 10" in content

    def test_get_template_unknown_id(self):
        content = loader.load_template("unknown-template")
        assert content is None


class TestGetReference:
    def test_get_reference_returns_top_result(self):
        results = loader.search_knowledge("复位")
        assert len(results) > 0
        # clock-reset 应该排在最前面
        assert results[0].id == "clock-reset"

    def test_get_reference_returns_empty_for_garbage(self):
        results = loader.search_knowledge("xyzzy_garbage_query_12345")
        assert len(results) == 0
