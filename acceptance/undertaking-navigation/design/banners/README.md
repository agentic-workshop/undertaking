# ONO-260 menu paintings

Six original scenes drawn at Game Boy Color resolution for the Half and Quarter menu profiles. The scenes use dark plum shadows, amber lamps and petrol accents. Each Half plate is 160 by 80 pixels. The 160 by 40 Quarter banner uses the five tile rows from source rows 2 through 6. The small movements use the existing illustration patch system.

The proof sheets read left to right and top to bottom. The entries in each row share a ROM bank.

| Bank | Left | Right | Packed art tables |
| --- | --- | --- | ---: |
| 0 | House counting room | Working mine cross-section | 7,180 bytes |
| 1 | Council under stained glass | City of Saint Orra | 7,306 bytes |
| 2 | Trade and rail freight | Journal and research study | 7,138 bytes |

![Half illustrations](half.png)

![Quarter crops](quarter.png)

The trade plate shows a wagon with bound crates behind the locomotive. The engine has spoked drivers, a connecting rod, a drive cylinder and rails that widen toward the foreground. The Quarter composition preserves the most informative part of each plate, including the hoisting cage, the council’s stained glass and the study ledger. The [animated patch proof](animated.png) shows the second tile set with every motion group visible at once.

## Rebuild and check

From the repository root, run the verifier with Node, a C compiler and Python with Pillow available.

```sh
python3 acceptance/undertaking-navigation/design/banners/verify_banners.py
```

The verifier generates both copies of each C bank and checks that the bytes match. It decodes the packed Game Boy tiles in both aspect ratios and exercises the C loaders against a host model of the tile store and window map. The host confirms the Quarter crop uses art IDs below 100, the text slots beginning at 128 stay available and the animation patches point to the right tiles in both profiles. [Detailed art check](art-check.json) · [Generator](../../../../mine/campaign/menu/banners.mjs)
