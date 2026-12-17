# Adaptive Agent Harness website

The [project site](https://phenomenoner.github.io/adaptive-agent-harness/) presents the same
synthetic log as [the Python example](../examples/recall.py). The browser searches a local
JavaScript string. Only the Python example writes the SQLite database, exits and reads it
from a second process. Neither example calls a model.

## Build and preview

From the repository root, use Python 3.11 or later. The build needs no downloads or API keys.

```sh
python -m unittest website.test_site
python website/build.py _site
python -m http.server 8000 --bind 127.0.0.1 --directory _site
```

Visit `http://127.0.0.1:8000/`. Choose a fresh or empty output directory for each build.
The builder copies only public assets and emits one HTML document per language, a sitemap
and a short text reference. Relative links work at the server root and under the GitHub
Pages project path. Metadata always uses the production URL.

## Making changes

- Edit translations in `locales/`. Keep the names, order and regional tags in
  `build.py` aligned with the [README language list](../README.md). Link each localized
  README back to its own page. The English page is the default.
- Keep the release pin in `build.py` on a published tag with a working example. Check
  the quick start, compatibility, storage limits, tool schema and source links together
  when changing it. Compare the example input and result with `assets/site.js`.
- Check the locale switcher with a keyboard, Arabic in right-to-left layout and long
  headings on a narrow phone. Search for `ok`, `refund=` and an absent string. The expected
  matching line counts are 400,000, 1 and 0. Verify that the example and source links
  remain readable with JavaScript off.

[GitHub Actions](../.github/workflows/pages.yml) validates relevant pull requests. On
`main`, the deploy job publishes only the generated output. The application packages
and the public example tag have their own release cycle.

## Assets

The illustration and geometric mark come from this repository. Manrope 5.3.2 and
Newsreader 5.3.1 are locally served variable font subsets from
[Fontsource Manrope](https://fontsource.org/fonts/manrope) and
[Fontsource Newsreader](https://fontsource.org/fonts/newsreader).
The [Manrope license](assets/fonts/manrope-OFL.txt) and
[Newsreader license](assets/fonts/newsreader-OFL.txt) accompany the files on the site.
Each font file has an exact SHA-256 entry in the repository's public file check.
