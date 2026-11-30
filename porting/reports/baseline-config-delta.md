# Peridot 6.1 → ACK 6.18 static audit

Mode: `snapshot-text-only`

Target commit: `138c7acc83d7a377e26da64fa7ee9e4e869c70ef`

6.1 source commit: `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`

Legacy precedence: gki_defconfig → pineapple_GKI.config → peridot_GKI.config.

## Explicit config text

| Comparison | Symbols |
| --- | ---: |
| different-value | 13 |
| legacy-only | 504 |
| same | 699 |
| target-only | 132 |

Values are explicit source text, not resolved configuration decisions.


Legacy binary sample: 143 modules; dependencies in module-dependencies.json.

## Limits

* No Kconfig dependency resolution or generated .config comparison.
* Not-found means no declaration in this target tree, not proof of no replacement.
* Vendor module trees are not scanned for target Kconfig declarations.
* DTS filename scan does not prove SoC support or lack of support.
* 143 modules are a partial legacy dependency sample.
* No compilation, module ABI validation or hardware boot test performed.
