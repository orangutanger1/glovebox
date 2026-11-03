#!/bin/bash
# Animated headers for every locale with its own art (es-MX/fr-CA/en-* share their base's).
cd "$(dirname "$0")"
for loc in en-US de-DE es-ES fr-FR it ja ko nl-NL pl pt-BR sv; do
  python3 header_anim.py "$loc" || echo "FAILED $loc"
done
