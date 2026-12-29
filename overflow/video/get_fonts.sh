#!/bin/bash
# Fetches Instrument Serif and Inter Tight (SIL Open Font License) from npm's Fontsource packages
# and converts them to TTF for Pillow. Needs npm and `pip install fonttools brotli`.
set -e
cd "$(dirname "$0")"
mkdir -p out/fonts && cd out/fonts
npm pack @fontsource/instrument-serif @fontsource/inter-tight --silent >/dev/null
for t in fontsource-*.tgz; do mkdir -p "${t%.tgz}"; tar xzf "$t" -C "${t%.tgz}" --strip-components=1; done
python3 - <<'EOF'
import glob
from fontTools.ttLib import TTFont
pick = {'serif-italic.ttf': 'instrument-serif-latin-400-italic.woff2', 'serif.ttf': 'instrument-serif-latin-400-normal.woff2',
        'sans.ttf': 'inter-tight-latin-400-normal.woff2', 'sans-medium.ttf': 'inter-tight-latin-500-normal.woff2'}
for out, name in pick.items():
    f = TTFont(glob.glob(f'fontsource-*/files/{name}')[0]); f.flavor = None; f.save(out); print(out)
EOF
