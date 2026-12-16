# Clock Edition controller evidence

The recorded native evidence uses the candidate in [candidate-link.json](candidate-link.json). The source candidate directory contains link.json and the accounts, decisions, refusals, favour, footer, field and sound output directories. All native observations with a ROM hash must match the link record before files are copied. This check does not establish the provenance of a capture on its own. Generate each directory in the same candidate run and retain the matching ROM and symbols.

Refresh from a completed candidate output directory. The command copies the existing named LCDs, observations, refusal captures and link record. It stops if a required input is absent or a recorded ROM hash differs.

```sh
python3 -B acceptance/undertaking-shift-clock/controls/refresh_evidence.py /path/to/candidate
```

The decision host suite also covers 648 survey papers when passed `../surveys/check.c`. Its [host result](surveys/host.txt) includes 21 blocked papers, three last-shift rescues and 40 three-shift costs. [Refusal host results](refusals/host.txt) also passed. Footer host coverage is 37 prompts with a maximum width of 149 pixels. The native footer replay needs face.h beside the ROM and the matching symbol file. Supply `--rom` explicitly to native replays when using an isolated candidate. Each replay uses a disposable output directory and copies of its journals.
