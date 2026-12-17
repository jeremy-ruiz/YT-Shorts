#!/usr/bin/env bash
# Downloads a chunky caption font into fonts/ (first URL that works). assemble.py reads the family name itself.
mkdir -p fonts
for u in \
  "https://github.com/google/fonts/raw/main/ofl/lilitaone/LilitaOne-Regular.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/fredoka/Fredoka%5Bwdth,wght%5D.ttf" \
  "https://github.com/google/fonts/raw/main/ofl/fredokaone/FredokaOne-Regular.ttf" \
  "https://raw.githubusercontent.com/google/fonts/main/ofl/lilitaone/LilitaOne-Regular.ttf"; do
  if curl -fsSL -o fonts/caption.ttf "$u"; then echo "caption font: $u"; exit 0; fi
done
echo "no caption font downloaded, using DejaVu Sans"; rm -rf fonts; exit 0
