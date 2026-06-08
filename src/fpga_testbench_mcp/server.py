"""FPGA Testbench Knowledge MCP Server — 主入口。"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from fpga_testbench_mcp.resources import loader

# ---------------------------------------------------------------------------
# Server instance
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "FPGA Testbench Knowledge Base",
    json_response=True,
)


# ============================================================================
# RESOURCES
# ============================================================================


@mcp.resource("index://categories")
def resource_categories() -> str:
    """列出所有知识类别及其描述。"""
    categories = loader.get_categories()
    lines = ["# FPGA Testbench 知识库 - 类别索引\n"]
    for cat in categories:
        articles = loader.get_articles_by_category(cat.id)
        lines.append(f"## {cat.name} ({cat.id})")
        lines.append(f"{cat.description}\n")
        for a in articles:
            lines.append(f"- **{a.title}** `knowledge://{a.category}/{a.id}` — {a.summary} [难度: {a.difficulty}]")
        lines.append("")
    return "\n".join(lines)


@mcp.resource("knowledge://{category}/{article_id}")
def resource_knowledge(category: str, article_id: str) -> str:
    """通过 category/article_id 获取知识文章内容。

    示例:
    - knowledge://methodology/directed-testing
    - knowledge://bus-protocols/axi4
    """
    article = loader.load_article(article_id)
    if article is None:
        return f"# 未找到文章\n\n文章 `{category}/{article_id}` 不存在。请使用 `list_topics` 查看可用文章。\n"

    lines = [
        f"# {article.meta.title}",
        f"",
        f"**分类:** {article.meta.category}",
        f"**标签:** {', '.join(article.meta.tags)}",
        f"**难度:** {article.meta.difficulty}",
        f"",
        "---",
        f"",
        article.content,
    ]
    return "\n".join(lines)


@mcp.resource("template://{template_id}")
def resource_template(template_id: str) -> str:
    """获取 Verilog 代码模板。

    示例:
    - template://basic-tb
    - template://clock-gen
    - template://axi-bfm
    """
    content = loader.load_template(template_id)
    if content is None:
        return f"// 未找到模板\n// 模板 '{template_id}' 不存在。请使用 `list_templates` 查看可用模板。\n"

    meta = loader.get_template_meta(template_id)
    header = f"// 模板: {meta.title}\n// 说明: {meta.description}\n"
    if meta.params:
        header += "// 参数:\n"
        for p in meta.params:
            header += f"//   {{{{ {p.name} }}}} — {p.description} (默认: {p.default})\n"
    header += "\n"
    return header + content


# ============================================================================
# TOOLS
# ============================================================================


@mcp.tool()
def search_knowledge(query: str, category: str | None = None) -> str:
    """搜索 FPGA testbench 知识库。

    Args:
        query: 搜索关键词，如 "时钟生成"、"AXI BFM"、"覆盖率"
        category: 可选，限定搜索类别。可选值: methodology, bus-protocols, components, assertions, tools

    Returns:
        搜索结果列表，包含文章标题、摘要和资源 URI
    """
    results = loader.search_knowledge(query, category)
    if not results:
        cats = ", ".join(c.id for c in loader.get_categories())
        return (
            f"未找到与「{query}」相关的文章。\n\n"
            f"建议:\n"
            f"- 尝试其他关键词\n"
            f"- 使用 `list_topics` 浏览全部主题\n"
            f"- 可用类别: {cats}"
        )

    lines = [f"# 搜索结果: 「{query}」", f"共找到 {len(results)} 篇相关文章:\n"]
    for r in results:
        lines.append(f"## {r.title}")
        lines.append(f"- **分类:** {r.category}")
        lines.append(f"- **资源 URI:** `{r.uri}`")
        lines.append(f"- **摘要:** {r.summary}")
        if r.snippet:
            lines.append(f"- **片段:** {r.snippet}")
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
def list_topics(category: str | None = None) -> str:
    """列出知识库中的所有知识主题。

    Args:
        category: 可选，限定类别。不传则列出所有主题。

    Returns:
        知识主题列表，包含标题、摘要和资源 URI
    """
    articles = loader.get_articles_by_category(category)

    if category:
        cat_info = next((c for c in loader.get_categories() if c.id == category), None)
        header = f"# {cat_info.name if cat_info else category} — 知识主题\n"
    else:
        header = "# 全部知识主题\n"

    lines = [header]
    current_cat = ""
    for a in articles:
        if category is None and a.category != current_cat:
            current_cat = a.category
            cat_info = next((c for c in loader.get_categories() if c.id == current_cat), None)
            lines.append(f"## {cat_info.name if cat_info else current_cat}\n")
        lines.append(
            f"- **{a.title}** `knowledge://{a.category}/{a.id}` — "
            f"{a.summary} [难度: {a.difficulty}]"
        )

    lines.append(f"\n共 {len(articles)} 篇文章。使用知识 URI 可查阅全文。")
    return "\n".join(lines)


@mcp.tool()
def list_templates() -> str:
    """列出所有可用的 Verilog 代码模板。

    Returns:
        模板列表，包含名称、说明和可用参数
    """
    templates = loader.get_template_metas()
    lines = ["# 可用 Verilog 代码模板\n"]

    for t in templates:
        lines.append(f"## {t.title} `template://{t.id}`")
        lines.append(f"{t.description}\n")
        if t.params:
            lines.append("**参数:**")
            for p in t.params:
                lines.append(f"- `{p.name}` — {p.description} (默认: `{p.default}`)")
        lines.append("")

    lines.append("使用 `template://{id}` 资源 URI 获取模板完整代码。")
    lines.append("使用 `get_template` 工具可进行参数替换。")
    return "\n".join(lines)


@mcp.tool()
def get_template(template_id: str, module_name: str = "", clk_period: str = "", **kwargs: str) -> str:
    """获取并自定义 Verilog 代码模板。

    Args:
        template_id: 模板 ID，如 basic-tb、clock-gen、axi-bfm
        module_name: 模块名称（替换模板中的 {{module_name}}）
        clk_period: 时钟周期（替换模板中的 {{clk_period}}）
        **kwargs: 其他模板参数，如 data_width、addr_width、duty_cycle 等

    Returns:
        替换参数后的 Verilog 代码
    """
    params: dict[str, str] = {}
    if module_name:
        params["module_name"] = module_name
    if clk_period:
        params["clk_period"] = clk_period
    params.update(kwargs)

    content = loader.load_template(template_id, params)
    if content is None:
        available = ", ".join(t.id for t in loader.get_template_metas())
        return f"// 未找到模板 '{template_id}'。可用模板: {available}\n"
    return content


@mcp.tool()
def get_reference(topic: str) -> str:
    """获取特定主题的快速参考信息。

    根据主题名称，返回对应的知识文章摘要和关键要点。

    Args:
        topic: 主题名称，如 "axi"、"clock"、"reset"、"coverage"、"sva" 等

    Returns:
        相关主题的快速参考信息
    """
    # 先搜索匹配的文章
    results = loader.search_knowledge(topic)
    if not results:
        return f"未找到与「{topic}」相关的参考信息。"

    lines = [f"# 快速参考: 「{topic}」\n"]
    for r in results[:3]:
        article = loader.load_article(r.id)
        if article is None:
            continue
        # 取正文前 500 字作为快速参考
        preview = article.content[:500].strip()
        if len(article.content) > 500:
            preview += "\n\n> 💡 使用 `knowledge://{}/{}/` 查阅完整文章".format(r.category, r.id)
        lines.append(f"## {r.title}")
        lines.append(f"**分类:** {r.category} | **难度:** {loader.get_article_meta(r.id).difficulty if loader.get_article_meta(r.id) else 'N/A'}")
        lines.append("")
        lines.append(preview)
        lines.append("")

    return "\n".join(lines)


# ============================================================================
# PROMPTS
# ============================================================================


@mcp.prompt()
def create_testbench(description: str) -> str:
    """引导创建 Verilog testbench。

    提供待测模块的描述，获得创建 testbench 的分步指导。

    Args:
        description: 待测模块的功能描述，如接口信号、时序要求等
    """
    return f"""你是一位资深的 FPGA 验证工程师。请帮助用户根据以下描述创建一个 Verilog testbench。

待测模块描述:
{description}

请按以下步骤指导用户:

1. **分析 DUT 接口** — 识别输入/输出信号、时钟和复位
2. **设计 testbench 结构** — 确定需要的组件（时钟生成、复位生成、激励产生、结果检查）
3. **编写时钟和复位** — 提供时钟生成和复位序列的 Verilog 代码
4. **编写激励** — 根据功能描述编写测试激励
5. **添加结果检查** — 添加自动结果比较和错误报告
6. **提供完整代码** — 将所有组件整合成完整的 testbench

相关知识库资源:
- `knowledge://components/clock-reset` — 时钟与复位生成
- `knowledge://components/bfm-patterns` — BFM 设计模式
- `knowledge://components/checkers` — 结果检查方法
- `knowledge://methodology/directed-testing` — 定向测试方法
- `template://basic-tb` — 基础 Testbench 骨架模板"""


@mcp.prompt()
def debug_simulation(issue: str) -> str:
    """引导排查仿真问题。

    描述仿真中遇到的问题，获得系统性的调试指导。

    Args:
        issue: 仿真问题的描述，如 "波形全 X"、"时序违例"、"仿真卡住" 等
    """
    return f"""你是一位资深的 FPGA 仿真调试专家。请帮助用户排查以下仿真问题。

问题描述:
{issue}

请按以下步骤系统性排查:

1. **确认问题现象** — 精确描述问题，确定是编译错误、运行时错误还是结果不正确
2. **检查常见原因** — 对应常见问题和解决方案:
   - 波形全 X/高阻 → 检查复位释放、未初始化的信号
   - 时序违例 → 检查时钟频率、时序约束、信号对齐
   - 仿真卡住 → 检查是否有无限循环、组合逻辑环
   - 结果不对 → 检查激励时序、期望值计算、比较逻辑
3. **使用波形调试** — 如何利用波形窗口定位问题
4. **添加调试代码** — 在 testbench 中添加 $display/$monitor 辅助调试
5. **提供具体修复方案** — 给出可操作的修复代码

相关知识库资源:
- `knowledge://components/clock-reset` — 时钟与复位常见问题
- `knowledge://tools/modelsim` — ModelSim 波形调试技巧
- `knowledge://tools/vivado-xsim` — Vivado 仿真调试
- `knowledge://assertions/basic-sva` — 使用断言辅助定位问题"""


# ============================================================================
# Entry point
# ============================================================================


def main() -> None:
    """启动 FPGA Testbench Knowledge MCP Server (stdio 传输)。"""
    mcp.run(transport="stdio")
