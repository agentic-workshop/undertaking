#!/bin/sh
# Called from the Sites source checkout. Keep GitHub's standalone mine build separate.
set -eu
cd "$(dirname "$0")/.."
npm run build:campaign
test -s dist/client/play.html
test -s dist/client/mine-player/play.html
test -s dist/server/index.js

# Sites packages the worker from the root of the selected source checkout.
if [ -d ../dist ]; then
  previous=$(mktemp -d .generated/previous.XXXXXXXX)
  mv ../dist "$previous/dist"
fi
mkdir -p ../dist
cp -R dist/. ../dist/
