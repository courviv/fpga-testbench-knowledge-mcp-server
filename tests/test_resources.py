"""Tests for knowledge base resource loading."""

import pytest
from fpga_testbench_mcp.resources import loader


class TestCategories:
    """测试类别加载。"""

    def test_get_categories_returns_all(self):
        cats = loader.get_categories()
        assert len(cats) == 5
        ids = [c.id for c in cats]
        assert "methodology" in ids
        assert "bus-protocols" in ids
        assert "components" in ids
        assert "assertions" in ids
        assert "tools" in ids

    def test_category_has_name_and_description(self):
        for cat in loader.get_categories():
            assert cat.name
            assert cat.description


class TestArticles:
    """测试文章加载。"""

    def test_get_all_articles(self):
        articles = loader.get_articles_by_category()
        assert len(articles) == 10

    def test_get_articles_by_category(self):
        methodology = loader.get_articles_by_category("methodology")
        assert len(methodology) == 2
        ids = [a.id for a in methodology]
        assert "directed-testing" in ids
        assert "code-coverage" in ids

    def test_get_articles_by_nonexistent_category(self):
        articles = loader.get_articles_by_category("nonexistent")
        assert len(articles) == 0

    def test_get_article_meta(self):
        meta = loader.get_article_meta("clock-reset")
        assert meta is not None
        assert meta.title
        assert meta.category == "components"
        assert len(meta.tags) > 0

    def test_get_article_meta_nonexistent(self):
        meta = loader.get_article_meta("nonexistent-article")
        assert meta is None

    def test_load_article(self):
        article = loader.load_article("directed-testing")
        assert article is not None
        assert article.meta.id == "directed-testing"
        assert len(article.content) > 100  # 非空内容

    def test_load_nonexistent_article(self):
        article = loader.load_article("no-such-article")
        assert article is None


class TestTemplates:
    """测试模板加载。"""

    def test_get_all_templates(self):
        templates = loader.get_template_metas()
        assert len(templates) == 3
        ids = [t.id for t in templates]
        assert "basic-tb" in ids
        assert "clock-gen" in ids
        assert "axi-bfm" in ids

    def test_get_template_meta(self):
        meta = loader.get_template_meta("basic-tb")
        assert meta is not None
        assert meta.title
        assert len(meta.params) == 2  # module_name, clk_period

    def test_get_template_meta_nonexistent(self):
        meta = loader.get_template_meta("no-template")
        assert meta is None

    def test_load_template_without_params(self):
        """不传参数时使用默认值。"""
        content = loader.load_template("basic-tb")
        assert content is not None
        # 默认 module_name=dut, clk_period=10
        assert "module dut_tb" in content
        assert "CLK_PERIOD   = 10" in content

    def test_load_template_with_params(self):
        content = loader.load_template(
            "basic-tb",
            {"module_name": "my_fifo", "clk_period": "20"},
        )
        assert content is not None
        assert "module my_fifo_tb" in content
        assert "CLK_PERIOD   = 20" in content

    def test_load_template_partial_params(self):
        """只替换部分参数时，其余使用默认值。"""
        content = loader.load_template(
            "clock-gen",
            {"duty_cycle": "75"},
        )
        assert content is not None
        assert "DUTY_CYCLE   = 75" in content
        # clk_period 应使用默认值 10
        assert "CLK_PERIOD   = 10" in content

    def test_load_nonexistent_template(self):
        content = loader.load_template("no-template")
        assert content is None


class TestSearch:
    """测试搜索功能。"""

    def test_search_returns_results(self):
        results = loader.search_knowledge("时钟")
        assert len(results) > 0
        # 最相关的结果应该是时钟相关的
        assert any("clock" in r.id.lower() for r in results[:3])

    def test_search_with_category_filter(self):
        results = loader.search_knowledge("仿真", category="tools")
        assert len(results) > 0
        for r in results:
            assert r.category == "tools"

    def test_search_no_results(self):
        results = loader.search_knowledge("量子计算机xyzzy123")
        assert len(results) == 0

    def test_search_result_has_uri(self):
        results = loader.search_knowledge("AXI")
        for r in results:
            assert r.uri.startswith("knowledge://")

    def test_search_case_insensitive(self):
        lower = loader.search_knowledge("axi")
        upper = loader.search_knowledge("AXI")
        assert len(lower) == len(upper)
