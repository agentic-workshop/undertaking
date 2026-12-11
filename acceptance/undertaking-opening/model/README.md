# Undertaking transition model

The production-linked host replay matched 191,945 transitions with 0 undefined events and observed 126 of 138 modeled edges. It reached every required session, panel, defence and drill retirement edge. The exhaustive fixture checked all 138 edges and 3,198 undefined input pairs. [Model manifest](manifest.json) · [Results and source hashes](summary.json)

Run `make -C mine model model-replay` to regenerate the test results. Run `python3 mine/tools/model/replay.py --check` to compare a fresh replay with this archive. [Generated state graph](../../../references/undertaking-state-machine.md)
