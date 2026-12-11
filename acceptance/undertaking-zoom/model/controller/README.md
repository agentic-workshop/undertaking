# ONO-043 controller validation

The standalone control fixture emitted 312 transition records. It exercised all 27 executable zoom edges with zero undefined pairs. The exhaustive table fixture exercised all 167 state/event edges across 13 machines. The controller checks cover centring, ring origin limits, same-site view changes, both camera axes, supersession, reversal, rejection, overview recovery from both detail states, all reset sources and serial wrap. The [validation record](result.json) binds the [runtime trace](runtime.tsv), sources and compiler.

The [shared host fixture](../../../../mine/tests/zoom_controls_test.c) also drives the normal pad route through the renderer and HAL. Its checks include the fixed HUD, current hardware scroll registers, matching cursor and simulation tick, a detail panel, live Codex exit and return, both camera axes, fallback text, retained orders and seed restart. The [projection fixture](../../../../mine/tests/host/zoom_projection_test.c) checks entering strips, banked uploads, panel clipping and OAM reservation rollback. The renderer-linked host checks passed on the integrated scratch build. The integration candidate carries exact-cartridge and browser qualification.

Reproduce the standalone runtime and table checks from `mine/`.

```sh
check_dir="$(mktemp -d)"
cc -std=c99 -Wall -Wextra -Werror -pedantic -Isrc \
  -DZOOM_CONTROLLER_ONLY -DMINE_FSM_TRACE \
  src/fsm.c src/zoom_controls.c tests/zoom_controls_test.c \
  tools/model/trace_sink.c -o "$check_dir/controller"
MINE_FSM_TRACE_PATH="$check_dir/runtime.tsv" "$check_dir/controller"
python3 tools/fsm_graph.py --check --trace "$check_dir/runtime.tsv"
make model
```
