#!/bin/bash
# Fetches Jost (SIL Open Font License), the film's typeface, from the Google Fonts repository into fonts/. Needs curl.
set -e
cd "$(dirname "$0")"
mkdir -p fonts
curl -fsSL -o fonts/Jost.ttf 'https://raw.githubusercontent.com/google/fonts/main/ofl/jost/Jost%5Bwght%5D.ttf'
ls fonts
