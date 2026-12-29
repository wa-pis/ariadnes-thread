# Current paired-tree archive byte attribution

Predicate: `'.part' in path or suffix in ('.zip','.gz','.xz','.tar','.bz2')` (case-sensitive).

| Revision | Tracked blobs | Tracked logical bytes | Archive-class blobs | Archive logical bytes | Archive byte % | Split-part blobs / logical bytes | Split-part byte % |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `9e74fa07831fad3b283495308df186c7b9173f86` | 5,027 | 8,898,754,001 | 649 | 8,388,291,532 | 94.263664% | 111 / 6,858,661,143 | 77.074399% |
| `4d3f160ae5b8786f7326a174d3d975099cf57517` | 5,055 | 8,925,489,283 | 656 | 8,414,822,024 | 94.278552% | 111 / 6,858,661,143 | 76.843531% |

Archive percentages describe logical tracked **bytes**, not wall time. Both source trees are immutable and precede the later final evidence/documentation archives; those additions are outside the measured 4d3 tree.

## Limits

- Git tracked blob sizes are logical byte volumes, not observed physical reads, unique extents, CPU shares or runtime percentages.
- Only Git tree metadata was read. No archive or scientific payload was opened; no native/test/Conda process ran.
- Three rounds describe a completed actual producer-before, producer-after and independent-auditor whole-tree pattern; censored baseline observations may finish fewer rounds.
- These exact immutable trees precede later evidence/documentation archives. Such later files are not included in the measured 4d3 tree.
- Filename classes are an explicit classification, not a content inspection of blobs.
