# swissbench

A Python package to compare Swiss System implementations.

## Engines

This project merely provides a wrapper for each engine. The engines themselves
are not part of it.

Engines can be installed via

```sh
uv run python -m install.all
uv run python -m install.py4swiss
```

Depending on the engine, this requires Git, Make and a C++ compiler, Go, Cargo,
JDK 25, Node.js with npm, or PHP with Composer.

| Name | Version | Language | License |
|---|---|---|---|
| [bbpPairings][bbpPairings] | v6.0.0 | C++ | Apache License 2.0 |
| [bragd][bragd] | 504b6a9 | Rust | MIT License |
| [caissify-pairings][caissify-pairings] | 0.8.0 | Python | Apache License 2.0 |
| [chesspairing][chesspairing] | v0.6.0 | Go | Apache License 2.0 |
| [@echecs/swiss][@echecs/swiss] | 5.0.0 | TypeScript | MIT License |
| [fide-swiss-pairing-engine][fide-swiss-pairing-engine] | c5cc7a3 | Java | Apache License 2.0 |
| [Gacrux][Gacrux] | 1.12.66 | Python | MIT License |
| [openpairing-php][openpairing-php] | 4e5bfe1 | PHP | Apache License 2.0 |
| [@openpairings/gridswiss][@openpairings/gridswiss] | 0.1.3 | TypeScript | Apache License 2.0 |
| [pairing-core][pairing-core] | 0.4.1 | Python | MIT License |
| [py4swiss][py4swiss] | v0.6.0 | Python | MIT License |

[bbpPairings]: https://github.com/BieremaBoyzProgramming/bbpPairings
[bragd]: https://github.com/mwo-dk/bragd
[caissify-pairings]: https://github.com/lexisvar/caissify_pairings
[chesspairing]: https://github.com/gnutterts/chesspairing
[@echecs/swiss]: https://swiss.echecs.dev
[fide-swiss-pairing-engine]: https://github.com/MarkDechamps/fide-swiss-pairing-engine
[Gacrux]: https://github.com/OttoMilvang/TieBreakServer
[openpairing-php]: https://github.com/stefanoloberti/openpairing-php
[@openpairings/gridswiss]: https://www.npmjs.com/package/@openpairings/gridswiss
[pairing-core]: https://github.com/20kevit/pairing-core
[py4swiss]: https://github.com/Moritz72/py4swiss

## Optimality

Pairing engines are checked for optimality by using a mix of objective
(evaluated as either `True` or `False`) and comparative (evaluated as a numeric
value) criteria.

For comparative criteria, the lowest evaluation among the
tested engines is used as the reference value. An engine is considered optimal
for a criterion if its evaluation matches this value. This establishes relative
optimality among the tested engines, not necessarily global optimality. All
tested engines may produce suboptimal results.

Criteria are identified by a short code and usually system-specific, with the
two criteria below as the only universal ones.

- `T`: Engine Timeout
- `U`: Unknown Error

### FIDE Dutch System

The [FIDE Dutch System][FIDE Dutch System] (effective from 1 February 2026)

- `C1`-`C21`: Absolute, Completion, PAB, and Quality Criteria (2.1 - 2.4)
- `D1`: Heterogeneous S1 ↔ Limbo Exchange (3.7.3)
- `D2`: Heterogeneous S2 Transposition (3.7.2)
- `D3-1`-`D3-4`: Homogeneous S1 ↔ S2 Exchange (4.3.2, 1-4)
- `D4`: Homogeneous S2 Transposition (4.2.2)
- `E`: Color Criteria (5.2.1 - 5.2.5)
- `M`: Missing Pairing (in situations where a legal pairing does exist)
- `N`: Not To Pair (e.g. pairing players that have a bye)
- `O`: Order (by higher score, then lower score, then lower starting number)

`C6`-`C21`, `D1`-`D4`, and `M` are comparative, all others objective.

[FIDE Dutch System]: https://handbook.fide.com/chapter/C0403202602

### FIDE Dubov System

The [FIDE Dubov System][FIDE Dubov System] (effective from 1 February 2026)

- `B1`-`B3`: Bye Criteria (3.1.3 - 3.1.5)
- `C1`-`C10`: Absolute, Completion, and Quality Criteria (2.1 - 2.3)
- `D1`: Upfloater Sorting (3.2.2)
- `D2`: G1 Shifts (3.2.4.1)
- `D3`: G2 Shifts (3.2.4.2)
- `D4`: G2 Sorting (3.2.6)
- `E`: Color Criteria (5.2.1 - 5.2.5)
- `M`: Missing Pairing (in situations where a legal pairing does exist)
- `N`: Not To Pair (e.g. pairing players that have a bye)
- `O`: Order (by higher score, then lower score, then lower starting number)

`B1`-`B3`, `C5`-`C10`, `D1`-`D4`, and `M` are comparative, all others objective.

[FIDE Dubov System]: https://handbook.fide.com/chapter/C040401202602

### FIDE Burstein System

The [FIDE Burstein System][FIDE Burstein System]
(effective from 1 February 2026)

- `B1`-`B3`: Bye Criteria (3.1.3 - 3.1.5)
- `C1`-`C8`: Absolute, Completion, and Quality Criteria (2.1 - 2.3)
- `D`: Transposition (4.3)
- `E`: Color Criteria (5.2.1 - 5.2.5)
- `M`: Missing Pairing (in situations where a legal pairing does exist)
- `N`: Not To Pair (e.g. pairing players that have a bye)
- `O`: Order (by higher score, then lower score, then lower starting number)

`B1`-`B3`, `C5`-`C8`, `D`, and `M` are comparative, all others objective.

[FIDE Burstein System]: https://handbook.fide.com/chapter/C040402202602

## Usage

Running

```bash
python -m scripts.check_optimality \
  --method dutch \
  --tournaments 100 \
  --seed 0 \
  --log-directory logs
```

will compare pairing engines in the Dutch system on 100 tournaments of varying
player and round numbers and print the table below.

| Criterion | bbpPairings | chesspairing | py4swiss |
| --- | :---: | :---: | :---: |
| C1 | ✅ | ✅ | ✅ |
| C2 | ✅ | ✅ | ✅ |
| C3 | ✅ | ✅ | ✅ |
| C4 | ✅ | ✅ | ✅ |
| C5 | ✅ | ✅ | ✅ |
| C6 | ✅ | ✅ | ✅ |
| C7 | ✅ | ✅ | ✅ |
| C8 | ✅ | ✅ | ✅ |
| C9 | ✅ | ✅ | ✅ |
| C10 | ✅ | ✅ | ✅ |
| C11 | ✅ | ✅ | ✅ |
| C12 | ✅ | ✅ | ✅ |
| C13 | ✅ | ✅ | ✅ |
| C14 | ✅ | ✅ | ✅ |
| C15 | ✅ | ✅ | ✅ |
| C16 | ✅ | ✅ | ✅ |
| C17 | ✅ | ❌ | ✅ |
| C18 | ✅ | ✅ | ✅ |
| C19 | ✅ | ✅ | ✅ |
| C20 | ✅ | ✅ | ✅ |
| C21 | ✅ | ✅ | ✅ |
| D1 | ✅ | ✅ | ✅ |
| D2 | ✅ | ✅ | ✅ |
| D3-1 | ✅ | ✅ | ✅ |
| D3-2 | ✅ | ✅ | ✅ |
| D3-3 | ✅ | ✅ | ✅ |
| D3-4 | ✅ | ✅ | ✅ |
| D4 | ✅ | ✅ | ✅ |
| E | ✅ | ✅ | ✅ |
| M | ✅ | ✅ | ✅ |
| N | ✅ | ✅ | ✅ |
| O | ✅ | ❌ | ✅ |
| T | ✅ | ✅ | ✅ |
| U | ✅ | ✅ | ✅ |

This means that `chesspairing` produced at least one pairing with a worse
evaluation for the Quality Criterion `C17` than the best observed value. Since
`C17` is comparative, this does not establish that the other engines found
globally optimal pairings. It only establishes that they achieved the best
observed evaluation among the tested engines. Furthermore, the ordering of pairings did not adhere
to ordering rule defined by this project in at least one case.

For the failing cases, up to five TRF files are written to `logs/`.
