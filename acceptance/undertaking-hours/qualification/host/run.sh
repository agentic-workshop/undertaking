#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$here/../../../.."
checks=acceptance/undertaking-hours
suites='actors appeals articles ascent audit balance beasts campaigns cases clock colliery combinations council crews
engineering field finance flow fuel geology glossary graph guide heirlooms house investments
journal last_bell leaders loyalty mandates market navigation operation patents petitions
portraits region research returns risk settlement sheets stag standing statements strata survey_trials talents veterans wet'

case "${1:-}" in
    --list) printf '%s\n' $suites; exit 0 ;;
    -h|--help) printf 'Usage: sh %s [--list | SUITE ...]\n' "$0"; exit 0 ;;
esac
if [ "$#" -eq 0 ]; then set -- $suites; fi
for name do
    if ! printf '%s\n' $suites | grep -Fxq -- "$name"; then
        printf 'Unknown Hours host suite %s. Use --list.\n' "$name" >&2
        exit 2
    fi
done

# The existing make-backed checks use explicit scratch-only recipe targets.
# Keep them serial even inside a parallel make invocation.
unset MAKEFILES MAKEOVERRIDES MFLAGS HOURS TRIAL COUT FACE_DIR JOURNAL_BUILD_DIR
export MAKEFLAGS=-j1
export HOURS_HOST_ONLY=1
export CC="${CC:-${HOST_CC:-cc}}" PYTHON="${PYTHON:-python3}"
export HOST_CC="$CC" STRATA_PYTHON="${STRATA_PYTHON:-$PYTHON}"

work=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-host.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
case $(uname -s) in
    Darwin) discard=-Wl,-dead_strip,-no_fixup_chains ;;
    *) discard=-Wl,--gc-sections ;;
esac

font() {
    (cd mine && node house/art/export.mjs "$scratch" >/dev/null)
}

compile() {
    "$CC" -std=c99 -Wall -Wextra -Werror -pedantic \
        -ffunction-sections -fdata-sections "$discard" \
        -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
        -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -I"$scratch" \
        "$@" -o "$scratch/check"
}

run_suite() (
    set -eu
    name=$1
    scratch=$2
    dir=$checks/$name
    hours=mine/campaign/hours
    # Reuse the launchers where present. For checks previously documented as
    # build commands, link the existing fixture and production sources here.
    case "$name" in
        appeals)
            LCC= sh "$dir/model/check.sh" ;;
        articles)
            sh "$checks/flow/layout.sh" "$dir/check.c" ;;
        audit|cases|heirlooms|investments|mandates|risk|sheets|survey_trials|veterans)
            sh "$dir/check.sh" ;;
        balance)
            sh "$dir/run.sh" --per-chart 1 --output "$scratch/results.csv" ;;
        campaigns)
            sh "$dir/run.sh" --per-chart 1 --style prepared --style lean \
                --style press-on --style walk-away --output "$scratch/results.csv" ;;
        beasts|combinations|crews|engineering|returns)
            sh "$dir/run.sh" ;;
        clock|colliery|field|fuel|house|journal|last_bell|navigation|operation|settlement)
            sh "$dir/host.sh" ;;
        geology|graph)
            sh "$dir/check.sh" ;;
        leaders)
            bash "$dir/check.sh" ;;
        flow)
            sh "$dir/layout.sh" ;;
        ascent|council|finance|research|statements|wet)
            sh "$checks/flow/layout.sh" "$checks/flow/$name/check.c" ;;
        glossary)
            "$PYTHON" -B "$dir/check.py" ;;
        portraits)
            sh "$dir/run.sh" "$scratch" ;;
        region)
            bash "$dir/run.sh" ;;
        strata)
            bash "$dir/check.sh" "$scratch" ;;
        actors)
            (cd mine && node campaign/mine/export.mjs "$scratch" --hours)
            compile "$dir/check.c" "$hours/giants.c" mine/src/zoom_objects.c
            "$scratch/check" ;;
        guide)
            font
            node mine/campaign/codex/compiler/pack.mjs "$scratch" --hours
            node mine/campaign/codex/compiler/verify.mjs "$scratch" --hours
            "$CC" -std=c99 -Wall -Wextra -Werror -pedantic -DMINE_HOURS \
                -Imine/src -Imine/campaign/codex/navigation -I"$scratch" \
                mine/campaign/codex/navigation/trail.c "$dir/trail.c" -o "$scratch/trail"
            ids=$(node -p 'const rows=require(process.argv[1]).records; ["first","drum","first_note","pit_credit"].map(key=>rows.find(row=>row.key===key).id).join(" ")' "$scratch/codex.json")
            "$scratch/trail" $ids
            compile -fsanitize=address,undefined mine/campaign/primer.c mine/campaign/tutorial.c \
                mine/campaign/tutor_pages.c "$dir/layout.c"
            "$scratch/check" ;;
        loyalty)
            font
            compile -fpack-struct=1 "$dir/check.c" \
                "$hours/loyalty.c" "$hours/training.c" "$hours/leaders.c" \
                "$hours/careers.c" "$hours/talents.c" "$hours/research.c" mine/campaign/survey.c
            "$scratch/check" ;;
        market)
            font
            compile -O2 -fpack-struct=1 "$dir/check.c" \
                mine/campaign/survey.c mine/campaign/trade.c mine/campaign/exchange.c \
                "$hours/market.c" "$hours/clock.c"
            "$scratch/check" ;;
        patents)
            font
            compile -fpack-struct=1 "$dir/patent_test.c" \
                "$hours/research.c" "$hours/science.c" "$hours/engineering.c" \
                mine/src/sim_research.c
            "$scratch/check" ;;
        petitions)
            font
            node "$hours/docket.mjs" --story petitions "$scratch/docket.c"
            compile "$dir/model.c" "$hours/cases.c" "$hours/standing.c" \
                mine/campaign/survey.c mine/campaign/sleeper.c "$scratch/docket.c"
            "$scratch/check" ;;
        stag)
            font
            node "$hours/docket.mjs" --story stag "$scratch/docket.c"
            compile "$dir/model.c" "$hours/cases.c" "$scratch/docket.c"
            "$scratch/check" ;;
        standing)
            font
            set -- "$dir/standing_test.c"
            for unit in council finance sleeper streets survey trade letters tenders; do
                set -- "$@" "mine/campaign/$unit.c"
            done
            for unit in standing factions clock careers research talents market regional loyalty risk relics articles; do
                set -- "$@" "$hours/$unit.c"
            done
            compile -fpack-struct=1 "$@"
            "$scratch/check" ;;
        talents)
            font
            set -- "$dir/check.c"
            for unit in talents tactics leaders careers research science risk security gear standing loyalty crews fuel geology plans engineering articles; do
                set -- "$@" "$hours/$unit.c"
            done
            for unit in survey reach shifts; do set -- "$@" "mine/campaign/$unit.c"; done
            for unit in sim sim_freight world world_sites world_ore placement; do
                set -- "$@" "mine/src/$unit.c"
            done
            compile "$@"
            "$scratch/check" ;;
        *) exit 2 ;;
    esac
)

passed=0
failed=0
index=0
for name do
    index=$((index + 1))
    scratch=$work/$index-$name
    mkdir "$scratch"
    # The fixture subshell enables errexit. The runner records its status
    # and continues with the remaining suites.
    set +e
    run_suite "$name" "$scratch" >"$scratch/run.log" 2>&1
    result=$?
    set -e
    if [ "$result" -eq 0 ]; then
        passed=$((passed + 1))
        printf 'PASS %s\n' "$name"
        if [ "${HOURS_HOST_VERBOSE:-0}" = 1 ]; then cat "$scratch/run.log"; fi
    else
        failed=$((failed + 1))
        printf 'FAIL %s\n' "$name" >&2
        cat "$scratch/run.log" >&2
    fi
done
printf 'Hours host suites: %s passed, %s failed.\n' "$passed" "$failed"
[ "$failed" -eq 0 ]
