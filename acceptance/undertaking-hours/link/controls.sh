#!/bin/sh
# Compare against both signed controls with the local release toolchain.
# The Node runtime must use the release PNG compressor for HTML identity.
set -eu
cd "$(dirname "$0")/../../.."
: "${NODE:=node}"
export NODE
unset UNDERTAKING_HOURS UNDERTAKING_TRIAL HOURS TRIAL
make -C mine campaign-player
make -C mine campaign-trial
# Pack explicitly. An existing HTML file may predate a Node change.
(cd mine && "$NODE" house/pack.mjs --campaign &&
    "$NODE" house/pack.mjs --campaign --trial)
pit=acceptance/undertaking-pit-books/release/6de07564
trial=acceptance/undertaking-trials/release
cmp "$pit/undertaking.gbc" mine/build/campaign/undertaking.gbc
cmp "$trial/Undertaking-Trials-4367a4aa.gbc" mine/build/campaign-trial/undertaking.gbc
echo 'Both control cartridges match their signed editions.'
"$NODE" -p '"Player tools  Node " + process.version + ", zlib " + process.versions.zlib'
cmp "$pit/Undertaking.html" mine/build/campaign/Undertaking.html
cmp "$trial/Undertaking.html" mine/build/campaign-trial/Undertaking.html
echo 'Both control players match their signed editions.'
