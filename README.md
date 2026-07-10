# Farnam Street — Obsidian Vault

An [Obsidian](https://obsidian.md) vault containing **327 articles** from [Farnam Street](https://fs.blog) (fs.blog) by Shane Parrish, spanning the site's four core categories.

![Obsidian Graph View](https://img.shields.io/badge/Obsidian-%23483699.svg?logo=obsidian&logoColor=white)
![327 articles](https://img.shields.io/badge/articles-327-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Categories

| Category | Articles | |
|----------|---------|-|
| [Mental Models](categories/mental-models.md) | 121 | Decision-making frameworks, cognitive tools, and lenses for seeing the world |
| [Decision Making](categories/decision-making.md) | 101 | Practical guides on how to make better choices under uncertainty |
| [Learning](categories/learning.md) | 75 | How to learn faster, remember more, and think better |
| [Reading](categories/reading.md) | 35 | Deep dives on reading comprehension, note-taking, and intellectual habits |

## Usage

**Open in Obsidian:**
1. Open Obsidian → "Open folder as vault" → select this directory
2. Press `Cmd/Ctrl+G` to open Graph View
3. Use the filter box to explore by tag or category

Each article includes:
- **YAML frontmatter** — title, date, URL, categories, tags, and aliases for link resolution
- **Content-based wikilinks** — `[[Article Title]]` links when one article references another
- **Related section** — handoff links to same-category articles

## How It Works

Articles are fetched from the [WordPress REST API](https://fs.blog/wp-json/wp/v2/posts), converted from HTML to Markdown, and cross-linked in two ways:

1. **Internal link conversion** — existing `<a href="https://fs.blog/slug/">` links in article bodies become `[[Title]]` wikilinks
2. **Content matching** — when an article title appears in another article's text, it gets wrapped as a `[[wikilink]]` (up to one match per reference to avoid noise)
3. **Related articles** — the 8 most closely related articles (by shared categories) are listed at the bottom

## Rebuilding

Requires Python 3.12+:

```bash
pip install requests markdownify
python3 build_vault.py
```

This will re-fetch all articles from fs.blog and regenerate the vault. Note that articles behind the [FS Members](https://fs.blog/membership/) paywall are excluded.

## Disclaimer

All article content is the property of [Farnam Street Media Inc.](https://fs.blog). This vault is provided for **personal reference and study purposes only**. It is a restructured, offline-readable format of publicly available material. Please respect the original source and consider [subscribing](https://fs.blog/newsletter/) or [becoming a member](https://fs.blog/membership/) to support the work.

## License

The build script (`build_vault.py`) is MIT-licensed. The article content remains copyright © Farnam Street Media Inc.
