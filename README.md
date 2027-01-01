# AC2Car

The website for the AC2Car slot car system: https://ac2car.com

| Folder | What's in it |
| --- | --- |
| `site/content/pages` | The information pages |
| `site/content/guide` | How It Works, Build a Track and Questions |
| `site/content/galleries.json` | The track stories, and which photos go in which group |
| `site/content/posts` | The blog posts |
| `site/static/plans` | Plans and schematics (PDF), each with a small picture |
| `site/static/images` | Pictures used in pages and posts |
| `site/static/photos` | The track galleries |
| `tools` | The script that builds the site |
| `docs` | The finished site, which GitHub Pages publishes. Don't edit it by hand |

To change the site, edit the files in `site`, then rebuild and push to `gh-pages`:

    python3 tools/build.py docs

The 4, 6 and 8 car pages of the track wiring PDF are drawn by `tools/make_track_wiring.py`. Run it before the build if you change them.

Keep `site/static/CNAME`. The ac2car.com address depends on it.
