# Build guide: LM386 Audio Amplifier kit as a preamp for a Boss Katana

The reference designators below match the kit's BOM (rev. 6/12/2024). The kit doesn't come with a schematic, so where each part goes is inferred from its value and the standard LM386 datasheet circuit. Check this against the silkscreen on your PCB. If the board labels say something different, trust the board.

## How the kit is used here
| Part | Kit's job | In this preamp |
|---|---|---|
| 8 Ω speaker | Load | **Not used.** Leave it unconnected |
| VOLUME A10k (RV1) | Input volume | Same job |
| GAIN B1k (RV2) + C3 10 µF | Gain set by pins 1 and 8 | Same job: about 40x (32 dB) up to about 200x (46 dB) |
| C6 220 µF | Speaker coupling | Output coupling to the Katana |
| R1 10 Ω + C2 47 nF | Zobel network | Same job, keeps the chip stable |
| C4 10 µF | Pin 7 bypass | Same job |
| C5 10 µF + C1 100 nF | Supply decoupling | Same job |
| D1 1N4148, SW1 | Reverse-polarity protection, power switch | Same job |
| **RV3 LEVEL A10k** | — | **Add-on, not in the kit** (recommended) |

## Two things to know before you solder
1. **The output is hot.** Even at the lowest gain setting (about 40x), a normal pickup drives the LM386 into clipping at about 6.6 V peak-to-peak. A guitar puts out a few hundred mV. Without an output level control, you'll be using the kit's VOLUME knob as your level control. A 10k log pot wired as RV3 (lug 1 to C6−, wiper to the OUT jack tip, lug 3 to ground) gives you a separate level knob, so you can set gain and output independently. It costs about $1.
2. **The 10k VOLUME pot dulls the guitar.** In simulation, a passive pickup into the 10k pot loses about 5 dB of level, and the treble starts rolling off around **1 kHz**. Swapping in a larger log pot of the same 16 mm size pushes that up:

   | VOLUME pot | Treble −3 dB point |
   |---|---|
   | 10k (kit) | ~1.0 kHz |
   | 100k | ~3.1 kHz |
   | 250k | ~4.0 kHz |

   The chip's own 50 kΩ input limits how far a bigger pot can help. A JFET buffer in front fixes this completely (see Upgrades). If you use active pickups, you can ignore this.

## Safety rules for your Katana
- The OUT jack goes into the Katana's **guitar INPUT** only. Never connect it to the speaker out, phones/rec out or power amp in. Don't connect the kit's speaker at the same time.
- Turn the Katana's volume down the first time you plug in, along with RV3 (or VOLUME, if you skipped RV3). Bring them up slowly.
- Use 9 V from the battery snap or a pedal supply. Boss-style plugs are **centre-negative**. D1 protects the circuit if the polarity is wrong.
- Use the **¼" jacks** for IN and OUT. The kit's 3.5 mm jacks aren't needed.

## Assembly order
1. Fit the low parts first: R1, then D1 (the stripe end goes toward +9V/pin 6), then the IC socket (the notch marks pin 1).
2. Fit C1 and C2.
3. Fit the electrolytics and check polarity: C3 + to pin 1, C4 + to pin 7, C5 + to +9V, C6 + to pin 5.
4. Mount the pots and connect them through the 3-pin headers or directly with wire:
   - VOLUME: lug 1 = IN tip, wiper = pin 3, lug 3 = ground
   - GAIN: lug 1 = C3−, wiper and lug 3 = pin 8 (if your PCB wires it differently, follow the PCB)
5. Wire SW1 in series with the battery or DC jack's + lead. Run the jack sleeves and supply − to one shared ground point.

## First power-up
Before the chip goes in:
- Socket pin 6 should read about 8.3 V (9 V minus about 0.7 V across D1).
- With the supply plugged in backwards, pin 6 should read 0 V.

Power off, insert the LM386 (notch toward pin 1), and power on again:
- Pin 5 and pin 7 should both sit at about half the supply, around 4.2 V.
- The circuit should draw about 4–8 mA.

## Settings with the Katana
- **Light grit or boost:** Katana on the Clean channel, GAIN at minimum, VOLUME about halfway, LEVEL to taste.
- **Fuzzy drive:** GAIN at maximum. At 200x the chip clips hard and hisses. That's how the LM386 behaves, not a fault.
- **Pushing the Crunch channel:** keep GAIN low and use LEVEL as a boost.

## Simulated results (9 V supply, behavioral model)
| Measurement | Result |
|---|---|
| LM386 stage gain at 1 kHz | 32 dB (GAIN at min) / 45.5 dB (GAIN at max) |
| Output clipping | ~6.6 Vpp at pin 5 |
| Signal into Katana, LEVEL at half, 100 mV-peak pickup, min gain | ~2 Vpp |

To reproduce these: run `ngspice -b sweep_tests.cir` in the `sim/` folder, or open `ltspice/lm386_preamp.asc` and change the `.param` line.

## Upgrades
- **JFET buffer** (J201 or MPF102, as in the "Ruby" amp). Gives the pickups a 1 MΩ input for full treble.
- **3PDT footswitch** (true bypass) plus an LED, to make it a stompbox.
- **Tone control:** a 4.7k resistor + 22 nF cap low-pass with a 25k pot, placed after C6.
- **PCB:** in KiCad, *Tools → Update PCB from Schematic*. The footprints are already assigned. You could also just use the kit's PCB.
