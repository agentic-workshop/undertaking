#!/usr/bin/env bash
set -euo pipefail

player_dir=${1:?Supply the path to the staged player directory.}
source_sha=$(git rev-parse HEAD)
git_dir=$(git rev-parse --absolute-git-dir)
release_ref=refs/heads/undertaking-site-builds

for file in play.html current.gbc telemetry.json state-model.json js/binjgb.js js/binjgb.wasm; do
  if [[ ! -s "$player_dir/$file" ]]; then
    printf 'Missing or empty player file: %s\n' "$file" >&2
    exit 1
  fi
done

# Build the release tree in a separate index and leave the source checkout intact.
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
cp -R -- "$player_dir" "$scratch/player"
export GIT_INDEX_FILE="$scratch/index"

stage() {
  git -C "$scratch" --git-dir="$git_dir" --work-tree="$scratch" add --force -- "$@"
}

stage player
asset_tree=$(git write-tree)

for attempt in 1 2 3 4 5; do
  release_head=
  remote_release=$(git ls-remote --heads origin "$release_ref")
  if [[ -n "$remote_release" ]]; then
    git fetch --no-tags origin "$release_ref"
    release_head=$(git rev-parse FETCH_HEAD)
  fi

  # Fetch main after the release branch to include the observed release's source.
  git fetch --no-tags origin refs/heads/main
  if ! git merge-base --is-ancestor "$source_sha" FETCH_HEAD; then
    printf 'Source %s is outside the current main history.\n' "$source_sha" >&2
    exit 1
  fi

  if [[ -n "$release_head" ]]; then
    published_source=$(git show "$release_head:release.json" | python3 -c '
import json
import re
import sys

source = json.load(sys.stdin)["source_sha"]
if not isinstance(source, str) or not re.fullmatch(r"[0-9a-f]{40}", source):
    sys.exit("Invalid source_sha in existing release.json")
print(source)
')
    if git merge-base --is-ancestor "$source_sha" "$published_source"; then
      printf 'Release already covers source %s.\n' "$source_sha"
      exit 0
    fi
    if ! git merge-base --is-ancestor "$published_source" "$source_sha"; then
      printf 'Source %s diverges from published source %s.\n' "$source_sha" "$published_source" >&2
      exit 1
    fi
    asset_commit=$(git commit-tree "$asset_tree" -p "$release_head" -m "Build Undertaking player from $source_sha")
  else
    asset_commit=$(git commit-tree "$asset_tree" -m "Build Undertaking player from $source_sha")
  fi

  printf '{"source_sha":"%s","asset_commit":"%s"}\n' "$source_sha" "$asset_commit" > "$scratch/release.json"
  stage release.json
  pointer_tree=$(git write-tree)
  pointer_commit=$(git commit-tree "$pointer_tree" -p "$asset_commit" -m "Publish Undertaking player from $source_sha")

  # A competing push requires another ancestry check against the new release head.
  if git push origin "$pointer_commit:$release_ref"; then
    printf 'Published source %s with player assets at %s.\n' "$source_sha" "$asset_commit"
    exit 0
  fi
  if (( attempt < 5 )); then
    sleep "$attempt"
  fi
done

printf 'Could not advance %s after five push attempts.\n' "$release_ref" >&2
exit 1
