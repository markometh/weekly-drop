# The Weekly Drop

Weekly footwear & streetwear release newsletter — https://markometh.github.io/weekly-drop/

| Path | What |
| --- | --- |
| `data/NN.json` | one file per issue (shape: `docs/example-issue.json`) |
| `build.py` | `python3 build.py` rebuilds `issues/`, `index.html`, `archive.html`, `search.html`, `search.json` |
| | `python3 build.py --check` validates the data · `--email NN out.html` writes the image-free teaser mail |
| `assets/` | `style.css`, `site.js` (light/dark, brand filter, search), favicons, share image |
| `preview/` | temporary demo with 6 made-up issues — delete once real issues exist |
