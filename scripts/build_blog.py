"""
build_blog.py - content/ + data/stats.json → docs/ 정적 사이트 생성 (site.json만 바꿔 재사용)

  content/blog/*.md    가이드 글
  content/extra/*.md   같은 slug 글 뒤에 이어 붙이는 보강 내용
  content/topics.json  주제 분류
  content/tools/*.html 계산기(머리말 + HTML)
  scripts/reports.py   data/stats.json 으로 만드는 데이터 리포트

실행: python scripts/build_blog.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import markdown as md_lib
from jinja2 import Environment, FileSystemLoader

BASE_DIR    = Path(__file__).parent.parent
DOCS_DIR    = BASE_DIR / "docs"
CONTENT_DIR = BASE_DIR / "content"
TMPL_DIR    = Path(__file__).parent / "templates"
SITE        = json.loads((BASE_DIR / "site.json").read_text(encoding="utf-8"))
TODAY_STR   = str(date.today())

sys.path.insert(0, str(Path(__file__).parent))

EXPAND = None
env = Environment(loader=FileSystemLoader(str(TMPL_DIR)), autoescape=True)


def render(tmpl, out_path, **ctx):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(env.get_template(tmpl).render(site=SITE, **ctx), encoding="utf-8")


def split_front(raw):
    meta, body = {}, raw
    if raw.startswith("---"):
        _, head, body = raw.split("---", 2)
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
    return meta, body.strip()


def to_html(text):
    return md_lib.markdown(text, extensions=["tables", "md_in_html"])


def _expander():
    """reports.py 에 expand(text, stats) 가 있으면 보강 글의 {{...}} 표식을 데이터 표로 바꾼다"""
    try:
        import reports
        stats = json.loads((BASE_DIR / "data" / "stats.json").read_text(encoding="utf-8"))
    except (ImportError, FileNotFoundError):
        return None
    return (lambda text: reports.expand(text, stats)) if hasattr(reports, "expand") else None


def load_md(path):
    """상단 --- key: value --- 헤더 + 마크다운 본문"""
    meta, body = split_front(path.read_text(encoding="utf-8"))
    meta.setdefault("slug", path.stem)
    meta.setdefault("date", TODAY_STR)
    meta.setdefault("description", "")
    extra = CONTENT_DIR / "extra" / f"{path.stem}.md"
    if extra.exists():
        emeta, ebody = split_front(extra.read_text(encoding="utf-8"))
        body = body + "\n\n" + ebody
        meta["updated"] = emeta.get("updated", TODAY_STR)
        if EXPAND:
            body = EXPAND(body)
    meta["html"] = to_html(body)
    return meta


def is_draft(m):
    return m.get("draft", "").lower() == "true"


def load_tools():
    out = []
    for f in sorted((CONTENT_DIR / "tools").glob("*.html")):
        meta, body = split_front(f.read_text(encoding="utf-8"))
        meta.setdefault("slug", f.stem)
        meta["html"] = body
        meta.setdefault("order", "99")
        out.append(meta)
    return sorted(out, key=lambda m: (int(m["order"]), m["slug"]))


def load_reports():
    try:
        import reports
    except ImportError:
        return []
    stats = json.loads((BASE_DIR / "data" / "stats.json").read_text(encoding="utf-8"))
    return reports.build(stats)


def load_topics(posts):
    path = CONTENT_DIR / "topics.json"
    topics = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    by_slug = {p["slug"]: p for p in posts}
    used = set()
    for t in topics:
        missing = [s for s in t["slugs"] if s not in by_slug]
        if missing:
            raise SystemExit(f"topics.json: 없는 글 {missing}")
        t["posts"] = [by_slug[s] for s in t["slugs"]]
        t["intro_html"] = to_html(t["intro"])
        used.update(t["slugs"])
        for p in t["posts"]:
            p.setdefault("topic", t)
    rest = [p["slug"] for p in posts if p["slug"] not in used]
    if rest:
        raise SystemExit(f"topics.json: 분류 안 된 글 {rest}")
    return topics


def ld_article(m, url):
    return json.dumps({
        "@context": "https://schema.org", "@type": "Article",
        "headline": m["title"], "description": m["description"],
        "datePublished": m.get("date", TODAY_STR), "dateModified": m.get("updated", m.get("date", TODAY_STR)),
        "inLanguage": "ko-KR",
        "author": {"@type": "Organization", "name": SITE["author"]},
        "publisher": {"@type": "Organization", "name": SITE["name"], "url": SITE["domain"]},
        "mainEntityOfPage": url,
    }, ensure_ascii=False)


def main():
    global EXPAND
    EXPAND = _expander()
    domain = SITE["domain"]
    posts = [m for m in (load_md(f) for f in sorted((CONTENT_DIR / "blog").glob("*.md"))) if not is_draft(m)]
    posts.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    pages = [m for m in (load_md(f) for f in sorted((CONTENT_DIR / "pages").glob("*.md"))) if not is_draft(m)]
    topics = load_topics(posts)
    tools = load_tools()
    reports = load_reports()
    nav = dict(topics=topics, tools=tools, reports=reports)

    for m in posts:
        t = m["topic"]
        i = next(k for k, p in enumerate(t["posts"]) if p["slug"] == m["slug"])
        others = [t["posts"][(i + k) % len(t["posts"])] for k in range(1, min(6, len(t["posts"])))]
        url = f"{domain}/blog/{m['slug']}.html"
        render("blog_post.html", DOCS_DIR / "blog" / f"{m['slug']}.html",
               post=m, topic=t, others=others, ld_json=ld_article(m, url), **nav)

    for t in topics:
        render("topic.html", DOCS_DIR / "topic" / f"{t['key']}.html", topic=t, **nav)

    for r in reports:
        url = f"{domain}/data/{r['slug']}.html"
        render("report.html", DOCS_DIR / "data" / f"{r['slug']}.html", report=r, ld_json=ld_article(r, url), **nav)
    for t in tools:
        render("tool.html", DOCS_DIR / "tools" / f"{t['slug']}.html", tool=t, **nav)
    if reports:
        render("section.html", DOCS_DIR / "data" / "index.html", kind="data", items=reports,
               title=SITE["reports_title"], lead=SITE["reports_lead"], **nav)
    if tools:
        render("section.html", DOCS_DIR / "tools" / "index.html", kind="tools", items=tools,
               title=SITE["tools_title"], lead=SITE["tools_lead"], **nav)

    render("home.html", DOCS_DIR / "index.html", posts=posts, **nav)
    for m in pages:
        render("page.html", DOCS_DIR / f"{m['slug']}.html", page=m, **nav)
    render("404.html", DOCS_DIR / "404.html", **nav)

    urls = [(f"{domain}/", "1.0")]
    urls += [(f"{domain}/data/", "0.9")] if reports else []
    urls += [(f"{domain}/tools/", "0.9")] if tools else []
    urls += [(f"{domain}/data/{r['slug']}.html", "0.9") for r in reports]
    urls += [(f"{domain}/tools/{t['slug']}.html", "0.9") for t in tools]
    urls += [(f"{domain}/topic/{t['key']}.html", "0.7") for t in topics]
    urls += [(f"{domain}/blog/{m['slug']}.html", "0.8") for m in posts]
    urls += [(f"{domain}/{m['slug']}.html", "0.4") for m in pages]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, pri in urls:
        lines.append(f"  <url><loc>{loc}</loc><lastmod>{TODAY_STR}</lastmod><priority>{pri}</priority></url>")
    lines.append("</urlset>")
    (DOCS_DIR / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")
    print(f"posts {len(posts)} / topics {len(topics)} / reports {len(reports)} / tools {len(tools)} / sitemap {len(urls)}")


if __name__ == "__main__":
    main()
