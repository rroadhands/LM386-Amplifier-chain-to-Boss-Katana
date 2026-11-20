# LM386 Guitar Preamp / Boost (for Boss Katana)

An LM386 audio amplifier kit rebuilt as a gain/boost stage for the Boss Katana's guitar input. The repo holds:

- an LTspice simulation
- a KiCad schematic
- documentation for building the physical circuit

```
Guitar → VOLUME A10k → LM386N-4 (GAIN B1k + C3) → C6 220µ → [LEVEL A10k add-on] → Katana INPUT
9V (battery / DC jack) → SW1 → D1 1N4148 → C5 10µ ‖ C1 100n → pin 6
```
Reference designators match the kit's BOM (LM386 Audio Amplifier, rev. 6/12/2024). The kit's speaker isn't used.

## Repo layout
| Path | What it is |
|---|---|
| `ltspice/lm386_preamp.asc` | LTspice schematic: guitar pickup model, the circuit and a Katana input load |
| `ltspice/LM386.lib`, `LM386.asy` | Behavioral LM386 model and its symbol. Keep them in the same folder as the `.asc` |
| `kicad/lm386_preamp.kicad_pro/.kicad_sch` | KiCad 8+ project and schematic with footprints assigned (no PCB yet) |
| `docs/build-guide.md` | Wiring, power-up checks, how to use it with the Katana, simulated performance |
| `docs/BOM.csv` | Parts list |
| `sim/` | ngspice netlists: `from_schematic.cir` (generated), `sweep_tests.cir` (gain, pickup loading and clipping sweeps) |
| `tools/generate.py` | Builds the `.asc`, `.asy`, `.kicad_sch` and netlist from one parts list |

## Quick start
**LTspice:** open `ltspice/lm386_preamp.asc` and run it. The knobs are `.param vol / lvl / gpos` (0–1). `Rvol` sets the VOLUME pot value, so you can compare the kit's 10k against 100k or 250k. Probe `OW` (the signal to the Katana) and `OUT` (pin 5). To get a frequency plot, swap the `.tran` directive for the `.ac` one.

**KiCad:** open `kicad/lm386_preamp.kicad_pro`. Parts are connected by net labels, so you can move them around freely. To start a board, run *Tools → Update PCB from Schematic*.

**ngspice:** `cd sim && ngspice -b from_schematic.cir`

## How the files were checked
- The circuit was simulated in ngspice with the included model. Results are in `docs/build-guide.md`.
- The LTspice and KiCad files are built from the same parts list by `tools/generate.py`. The KiCad file was parsed successfully with `kiutils`, and both schematics were checked for accidental shorts.
- The `.asc` and `.kicad_sch` files haven't been opened in LTspice or KiCad yet. If one won't load, open an issue with the error.

## Part values
All parts come from the kit except RV3 (LEVEL), which is a recommended add-on. The kit doesn't include a schematic, so where each part goes is inferred from the standard LM386 datasheet circuit. Check it against your PCB's silkscreen. `docs/BOM.csv` maps each kit part to its role.
