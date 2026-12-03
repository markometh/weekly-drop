# The Weekly Drop

Weekly footwear & streetwear release newsletter — https://markometh.github.io/weekly-drop/

- `data/NN.json` — one file per issue (shape: `docs/example-issue.json`)
- `python3 build.py` — rebuilds `issues/*.html` and `index.html` from all data files
- `python3 build.py --email NN /path/email.html` — also writes the image-free teaser mail
- `preview/` — temporary demo with 6 made-up issues (remove once real issues exist)
