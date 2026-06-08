"""Knowledge base loader — 解析 index.yaml、加载文章和模板、搜索功能。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import frontmatter
import yaml


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class Category:
    id: str
    name: str
    description: str


@dataclass
class ArticleMeta:
    id: str
    category: str
    file: str
    title: str
    tags: list[str] = field(default_factory=list)
    summary: str = ""
    difficulty: str = "beginner"


@dataclass
class Article:
    meta: ArticleMeta
    content: str


@dataclass
class TemplateParam:
    name: str
    description: str
    default: str = ""


@dataclass
class TemplateMeta:
    id: str
    file: str
    title: str
    description: str
    params: list[TemplateParam] = field(default_factory=list)


@dataclass
class SearchResult:
    id: str
    title: str
    category: str
    summary: str
    uri: str
    snippet: str = ""


# ---------------------------------------------------------------------------
# Knowledge base root
# ---------------------------------------------------------------------------

_KB_ROOT = Path(__file__).resolve().parent.parent / "knowledge_base"


def _kb_path(relative_path: str) -> Path:
    return _KB_ROOT / relative_path


# ---------------------------------------------------------------------------
# Index loading & caching
# ---------------------------------------------------------------------------

_index_cache: dict | None = None


def load_index() -> dict:
    """加载并缓存 index.yaml。"""
    global _index_cache
    if _index_cache is not None:
        return _index_cache

    index_path = _kb_path("index.yaml")
    with open(index_path, encoding="utf-8") as f:
        _index_cache = yaml.safe_load(f)
    return _index_cache


def get_categories() -> list[Category]:
    """获取所有知识类别。"""
    raw = load_index()
    return [
        Category(id=c["id"], name=c["name"], description=c["description"])
        for c in raw.get("categories", [])
    ]


def get_articles_by_category(category_id: str | None = None) -> list[ArticleMeta]:
    """按类别获取文章列表，category_id 为空时返回全部。"""
    raw = load_index()
    articles = []
    for a in raw.get("articles", []):
        if category_id is None or a["category"] == category_id:
            articles.append(
                ArticleMeta(
                    id=a["id"],
                    category=a["category"],
                    file=a["file"],
                    title=a["title"],
                    tags=a.get("tags", []),
                    summary=a.get("summary", ""),
                    difficulty=a.get("difficulty", "beginner"),
                )
            )
    return articles


def get_article_meta(article_id: str) -> ArticleMeta | None:
    """获取单篇文章的元数据。"""
    for a in get_articles_by_category():
        if a.id == article_id:
            return a
    return None


def get_template_metas() -> list[TemplateMeta]:
    """获取所有模板元数据。"""
    raw = load_index()
    templates = []
    for t in raw.get("templates", []):
        params = [
            TemplateParam(name=p["name"], description=p.get("description", ""), default=p.get("default", ""))
            for p in t.get("params", [])
        ]
        templates.append(
            TemplateMeta(
                id=t["id"],
                file=t["file"],
                title=t["title"],
                description=t.get("description", ""),
                params=params,
            )
        )
    return templates


def get_template_meta(template_id: str) -> TemplateMeta | None:
    """获取单个模板的元数据。"""
    for t in get_template_metas():
        if t.id == template_id:
            return t
    return None


# ---------------------------------------------------------------------------
# Article loading
# ---------------------------------------------------------------------------

def load_article(article_id: str) -> Article | None:
    """加载单篇文章（含 frontmatter 和正文）。"""
    meta = get_article_meta(article_id)
    if meta is None:
        return None

    file_path = _kb_path(meta.file)
    if not file_path.exists():
        return None

    post = frontmatter.load(file_path, encoding="utf-8")
    return Article(meta=meta, content=post.content)


# ---------------------------------------------------------------------------
# Template loading
# ---------------------------------------------------------------------------

def load_template(template_id: str, params: dict[str, str] | None = None) -> str | None:
    """加载代码模板，可选参数替换 `{{param}}` 占位符。"""
    meta = get_template_meta(template_id)
    if meta is None:
        return None

    file_path = _kb_path(meta.file)
    if not file_path.exists():
        return None

    content = file_path.read_text(encoding="utf-8")

    # 构建完整的参数字典: 默认值 + 用户传入值
    resolved: dict[str, str] = {p.name: p.default for p in meta.params}
    if params:
        resolved.update(params)

    # 替换所有占位符
    for key, value in resolved.items():
        content = content.replace(f"{{{{{key}}}}}", str(value))

    return content


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

def search_knowledge(
    query: str,
    category: str | None = None,
    max_results: int = 20,
) -> list[SearchResult]:
    """全文搜索知识库，匹配标题、摘要、标签和文章正文。

    返回按相关性排序的 SearchResult 列表。
    """
    raw = load_index()
    query_lower = query.lower()
    results: list[tuple[SearchResult, int]] = []  # (result, score)

    for a in raw.get("articles", []):
        if category and a["category"] != category:
            continue

        score = 0
        title = a.get("title", "")
        summary = a.get("summary", "")
        tags = a.get("tags", [])
        article_id = a["id"]
        cat = a["category"]

        # 标题匹配 – 高权重
        if query_lower in title.lower():
            score += 10

        # 标签匹配
        for tag in tags:
            if query_lower in tag.lower():
                score += 5

        # 摘要匹配
        if query_lower in summary.lower():
            score += 3

        # 正文匹配
        content = ""
        file_path = _kb_path(a["file"])
        if file_path.exists():
            try:
                post = frontmatter.load(file_path, encoding="utf-8")
                content = post.content
            except Exception:
                pass

        body_matches = [
            m.start() for m in re.finditer(re.escape(query_lower), content.lower())
        ]
        score += len(body_matches) * 2

        if score > 0:
            # 生成上下文片段
            snippet = ""
            if body_matches and content:
                first = body_matches[0]
                start = max(0, first - 60)
                end = min(len(content), first + len(query) + 120)
                snippet = content[start:end].strip()
                if start > 0:
                    snippet = "..." + snippet
                if end < len(content):
                    snippet += "..."

            results.append((
                SearchResult(
                    id=article_id,
                    title=title,
                    category=cat,
                    summary=summary,
                    uri=f"knowledge://{cat}/{article_id}",
                    snippet=snippet,
                ),
                score,
            ))

    # 按分数降序排列
    results.sort(key=lambda x: x[1], reverse=True)
    return [r[0] for r in results[:max_results]]
