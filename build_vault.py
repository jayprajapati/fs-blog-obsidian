#!/usr/bin/env python3
import os, sys, json, time, re, textwrap
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse

import requests
from markdownify import markdownify as md

BASE_URL = "https://fs.blog/wp-json/wp/v2"
OUTPUT_DIR = "fs-blog-vault"

CORE_CATEGORIES = {"Mental Models", "Decision Making", "Learning", "Reading"}


def slugify(text):
    return re.sub(r'[^a-z0-9-]', '', text.lower().replace(' ', '-'))


def fetch_all(endpoint, params=None, max_pages=50):
    items = []
    p = dict(params or {})
    p.setdefault("per_page", 100)
    for page in range(1, max_pages + 1):
        p["page"] = page
        resp = requests.get(f"{BASE_URL}/{endpoint}", params=p, timeout=30)
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        items.extend(batch)
        total = int(resp.headers.get("X-WP-TotalPages", 1))
        if page >= total:
            break
        time.sleep(0.3)
    return items


def clean_html(html):
    html = re.sub(r'<p class="wp-block-[^"]*">', '<p>', html)
    html = re.sub(r'</?figure[^>]*>', '', html)
    html = re.sub(r'<figcaption[^>]*>.*?</figcaption>', '', html, flags=re.DOTALL)
    html = re.sub(r'<div class="youtube-block">.*?</div>', '', html, flags=re.DOTALL)
    html = re.sub(r'<div class="videos-wrapper">.*?</div>', '', html, flags=re.DOTALL)
    html = re.sub(r'<script>.*?</script>', '', html, flags=re.DOTALL)
    html = re.sub(r'<noscript>.*?</noscript>', '', html, flags=re.DOTALL)
    html = re.sub(r'<img[^>]*>', '', html)
    return html


def html_to_md(html):
    html = clean_html(html)
    body = md(html, heading_style="ATX", strip=["script", "style"], bullets="-")
    body = re.sub(r'\n{3,}', '\n\n', body).strip()
    return body


def convert_internal_links(body, slug_to_article):
    def replace_link(m):
        text = m.group(1)
        url = m.group(2)
        path = urlparse(url).path.strip("/")
        if path in slug_to_article:
            target = slug_to_article[path]
            return f"[[{target['title']}]]"
        return m.group(0)
    return re.sub(r'\[([^\]]+)\]\(https?://fs\.blog/([^"\')\s]+)\)', replace_link, body)


def find_content_links(body, articles_by_lower_title, current_slug):
    linked = set()
    for lower_title, article in sorted(articles_by_lower_title.items(), key=lambda x: -len(x[0])):
        if article["slug"] == current_slug:
            continue
        title = article["title"]
        title_escaped = re.escape(title)
        words = title.split()
        if len(words) <= 2 and len(title) > 5:
            pattern = re.compile(r'(?<!\[)(?<!\w)' + title_escaped + r'(?!\w)(?!\])')
        elif len(words) >= 3:
            pattern = re.compile(r'(?<!\[)(?<!\w)' + title_escaped + r'(?!\w)(?!\])', re.IGNORECASE)
        else:
            continue
        if pattern.search(body) and article["slug"] not in linked:
            body = pattern.sub(f"[[{title}]]", body, count=1)
            linked.add(article["slug"])
    return body


def main():
    print("Fetching categories...")
    categories_raw = fetch_all("categories")
    cat_by_id = {c["id"]: c for c in categories_raw}

    core_cat_ids = [c["id"] for c in categories_raw if c["name"] in CORE_CATEGORIES]
    for cid in core_cat_ids:
        c = cat_by_id[cid]
        print(f"  {c['name']}: {c['count']} articles")

    print("Fetching posts...")
    all_posts = fetch_all("posts", {"categories": ",".join(str(i) for i in core_cat_ids)})

    articles = []
    for p in all_posts:
        post_cats = [cat_by_id[cid]["name"] for cid in p["categories"] if cid in cat_by_id]
        core_matches = [c for c in post_cats if c in CORE_CATEGORIES]
        if not core_matches:
            continue
        if p["title"]["rendered"].startswith("[FS Members"):
            continue
        slug = p["slug"]
        title = p["title"]["rendered"].strip()
        date = p["date"][:10]
        url = p["link"]
        body = html_to_md(p["content"]["rendered"])
        if not body:
            continue
        articles.append({
            "slug": slug,
            "title": title,
            "date": date,
            "url": url,
            "categories": core_matches,
            "body": body,
        })

    print(f"Collected {len(articles)} articles")

    slug_to_article = {a["slug"]: a for a in articles}
    articles_by_lower_title = {a["title"].lower(): a for a in articles}

    print("Building cross-links...")
    for a in articles:
        body = a["body"]
        body = convert_internal_links(body, slug_to_article)
        body = find_content_links(body, articles_by_lower_title, a["slug"])
        related = sorted([
            a2 for a2 in articles
            if a2["slug"] != a["slug"] and set(a["categories"]) & set(a2["categories"])
        ], key=lambda x: len(set(x["categories"]) & set(a["categories"])), reverse=True)
        if related:
            links = "\n".join(f"- [[{r['title']}]]" for r in related[:8])
            body += f"\n\n## Related\n{links}"
        a["body"] = body

    print("Writing vault...")
    vault = Path(OUTPUT_DIR)
    articles_dir = vault / "articles"
    categories_dir = vault / "categories"
    articles_dir.mkdir(parents=True, exist_ok=True)
    categories_dir.mkdir(parents=True, exist_ok=True)

    for a in articles:
        fm = (
            "---\n"
            f"title: {json.dumps(a['title'])}\n"
            f"date: {json.dumps(a['date'])}\n"
            f"url: {json.dumps(a['url'])}\n"
            f"categories: {json.dumps(a['categories'])}\n"
            f"tags: {json.dumps(a['categories'])}\n"
            f"aliases: {json.dumps([a['title']])}\n"
            "---\n\n"
        )
        (articles_dir / f"{a['slug']}.md").write_text(fm + a["body"])

    for cat_name in sorted(CORE_CATEGORIES):
        cat_slug = slugify(cat_name)
        cat_articles = [a for a in articles if cat_name in a["categories"]]
        lines = [f"# {cat_name}", "", f"**{len(cat_articles)} articles**", "", "## Articles", ""]
        for a in cat_articles:
            lines.append(f"- [[{a['title']}]]")
        (categories_dir / f"{cat_slug}.md").write_text("\n".join(lines) + "\n")

    readme = [
        "# Farnam Street — Obsidian Vault",
        "",
        "Core categories: Mental Models, Decision Making, Learning, Reading",
        "",
        f"**{len(articles)} articles** from [fs.blog](https://fs.blog)",
        "",
        "## Usage",
        "",
        "1. Open Obsidian → Open folder as vault → select this directory",
        "2. Open Graph View (Cmd/Ctrl+O → type 'graph view')",
        "3. Filter by tag or category to explore connections",
        "",
        "## Generated",
        f"Built on {datetime.now().strftime('%Y-%m-%d')} from fs.blog REST API",
        "",
    ]
    (vault / "README.md").write_text("\n".join(readme) + "\n")
    (vault / ".gitignore").write_text("__pycache__/\n*.pyc\n.venv/\n")

    print(f"\nDone! Vault at: {vault.resolve()}")
    print(f"  {len(articles)} articles")
    print(f"  {len(articles) * 2} estimated graph edges (category + content links)")


if __name__ == "__main__":
    main()
