#!/bin/sh
# A host compiler wrapper that makes the production journal's fixture bytes readable.
set -eu
work=$(mktemp -d "${TMPDIR:-/tmp}/ono-wet-journal.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat campaign/journal.c >"$work/journal.c"
cat >>"$work/journal.c" <<'EOF'

#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

void wet_write_save(const char *name)
{
    const char *folder=getenv("WET_FIXTURE_DIR");
    assert(folder);
    char path[4096];
    int used=snprintf(path,sizeof path,"%s/%s.sav",folder,name);
    assert(used>0 && (size_t)used<sizeof path);
    memset(storage,0,sizeof storage);
    newest=temporary=0;
    assert(campaign_save()==OKAY && !temporary);
    FILE *out=fopen(path,"wb");
    assert(out);
    assert(fwrite(storage,1,sizeof storage,out)==sizeof storage);
    assert(!fclose(out));
}
EOF

remaining=$#
while [ "$remaining" -gt 0 ]; do
    source=$1
    shift
    remaining=$((remaining-1))
    if [ "$source" = campaign/journal.c ]; then
        source=$work/journal.c
    fi
    set -- "$@" "$source"
done
"${WET_CC:-cc}" -DWET_NATIVE_SAVES "$@"
