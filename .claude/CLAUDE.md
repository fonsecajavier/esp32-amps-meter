# esp32-amps-meter - Claude Code Instructions

# Important:

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them. Don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- The user is a software developer and an electronics beginner: explain the *why* of a
  circuit or a pin choice in plain words, and prefer a picture (PNG) over ASCII art.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked. No abstractions for single-use code.
- Baby steps: one new thing per sketch or per wiring change, verified before the next.
- Sketches are learning tools. Favour readable, commented Arduino code over clever C++.

## 3. Surgical Changes

**Touch only what you must.**

- Don't "improve" adjacent code, comments, or formatting.
- Match existing style. Keep `TEST_PINS[]`-style tables, `#define` pin maps and the
  header comment block that documents wiring at the top of each sketch.
- Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Verify on the real hardware.**

- "Compiles" is not done. Done = uploaded, serial output read back, behaviour confirmed.
- Read the serial port yourself after an upload (raw termios in Python works; `arduino-cli
  monitor` needs a TTY and prints nothing from a script).
- Hardware that can't be verified from this shell (wire placed, LED lit, button pressed):
  say exactly what the user should see and ask them to confirm.

## MANDATORY: Obsidian Vault Integration

**This rule is non-negotiable for every session in this project.**

- **Vault path**: `../esp32-amps-meter-obsidian-docs/` (sibling of this repo, its own git repo).
- **Tooling**: if the `obsidian:obsidian-cli` / `obsidian:obsidian-markdown` skills are
  available, use them. Otherwise read and search the vault with the normal file tools
  (Read, Grep, Glob) and write notes with Write/Edit. Notes are plain Markdown with
  `[[wikilinks]]`; nothing else is required for Obsidian to index them.
- **Never write secrets into vault notes**: WiFi credentials, the DuckDNS token, MQTT
  passwords, Home Assistant tokens. Reference them by file name (`ac_monitor/secrets.h`,
  `~/duckdns/duck.conf` on the Pi) and use placeholders in examples.

### Required at session start (READ)

Before any non-trivial task (new sketch, wiring change, new board or module, Pi work,
debugging a symptom), check the vault for prior context. At minimum search for:
- Notes matching the board, module, sensor, pin or library you're touching
- `decisions/` for the area (pin map, topic names, library choices)
- `debugging/` for any error message or symptom mentioned
- The most recent `sessions/` note for ongoing work

If the vault has nothing relevant, state that explicitly before proceeding.

### Required at session end (WRITE)

After completing significant work, persist what was learned to the vault. Paths are
under `../esp32-amps-meter-obsidian-docs/`:

| Work type | Folder | Filename |
|-----------|--------|----------|
| A session of building/wiring/sketch work | `sessions/` | `YYYY-MM-DD-<slug>.md` |
| Architecture or hardware decision (pin map, topic schema, library, board) | `decisions/` | `<decision-slug>.md` |
| Root cause of a symptom (board, toolchain, Pi, network) | `debugging/` | `<issue-slug>.md` |
| Facts about a board, module, sensor or chip (pinout, labels, quirks) | `hardware/` | `<part-slug>.md` |
| Raspberry Pi / Mosquitto / Home Assistant / DuckDNS setup | `pi/` | `<topic-slug>.md` |
| Implementation plan for a phase | `plans/` | `<phase-slug>-plan.md` |

**Note format** (frontmatter required):

```markdown
---
tags: [esp32-amps-meter, <area>, claude]
created: YYYY-MM-DD
agent: claude
---

# Title

## Context
What was being addressed.

## Decision / Finding
Key facts: pins, part labels, commands, file:line, exact error text.

## Why
Rationale, tradeoffs, alternatives rejected.
```

Areas used in tags: `hardware`, `wiring`, `sketch`, `toolchain`, `serial`, `tft`, `encoder`,
`clamps`, `mqtt`, `pi`, `wifi`, `home-assistant`, `docs`.

### What "significant" means here

Always write a note for: any pin assignment or wiring verified on the real board; any
module or board pin-label mapping; any toolchain quirk (arduino-cli, esptool, ports,
upload/reset behaviour, library install); any boot or crash symptom diagnosed; any Pi
configuration change; any MQTT topic or payload decision; any library or driver choice.

Skip note-writing only for: typo fixes, cosmetic diagram tweaks, Q&A that produced no
change in code, wiring or understanding.

Also update the vault `README.md` index when adding a note that others should find
from the top.

---

## Project Overview

Home energy monitor for 4 minisplit ACs, built as a learning project. Full plan and
inventory: `PLAN.md`. Phase-1 circuit: `docs/clamp-circuit.md`. Pin test and TFT module
wiring: `docs/pin-test.md`.

- **Main node**: ESP32-S3-DevKitC-1 N16R8 (16 MB flash, 8 MB OPI PSRAM). 4x SCT-013-030
  clamps on ADC1 (GPIO4-7, mid-rail biased), 2" ST7789 TFT with EC11 encoder + KEY0,
  buzzer, WS2812B status LEDs, SHT41. Lives in the laundry room next to the panel.
- **Room nodes** (later): 4x ESP32-C3 SuperMini with SHT41, LD2410C presence, IR blaster.
- **Hub**: Raspberry Pi 3B+ at 192.168.5.112 (ssh `fonsecajavier`), Mosquitto 2.0.21 on
  1883 (anonymous, LAN only), DuckDNS, Home Assistant Container planned.
- A LilyGO T-Energy-S3 was the first board (`hello_battery/`); it is now a spare.

### Repo layout

| Path | What |
|------|------|
| `pin_test/` | Header pin test + TFT/encoder playground. Log mirrored on TFT and both USB ports. |
| `ac_monitor/` | Phase 1: RMS current per clamp to MQTT. Needs `ac_monitor/secrets.h` (gitignored). |
| `hello_battery/` | T-Energy-S3 hello world (battery voltage). |
| `docs/` | Circuit doc, pin-test doc, PNG breadboard diagrams + `docs/img/draw_breadboard.py` generator. |
| `tools/monitor.sh`, `tools/flash.sh` | Auto-reconnecting serial monitor and a flash script that pauses it. |

### Toolchain

- arduino-cli 1.5.x (Homebrew), esp32 core 3.3.12. Board options live in each sketch's
  `sketch.yaml`: FQBN `esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB`.
- Build/flash: `arduino-cli compile --upload <sketch>` or `tools/flash.sh <sketch>`.
- Ports on this Mac: DevKit "USB" port = `/dev/cu.usbmodem1201` (native CDC, uploads +
  `Serial`). DevKit "UART" port = `/dev/cu.usbmodem5D280948621` (WCH CH343, `Serial0`,
  shows ROM boot lines and crashes; `tools/monitor.sh uart`).
- Libraries installed: PubSubClient, Adafruit GFX + ST7735/ST7789 + BusIO.
- Regenerate diagrams: `python3 docs/img/draw_breadboard.py out.svg <0|1|2|3>` then
  headless Chrome `--headless=new --screenshot --window-size=1340,806`.
- macOS Local Network privacy blocks python sockets / nc / arp from the LAN in this shell;
  use `curl` or `ssh` to reach the Pi.

### Hard rules for this board

- GPIO35-37 are the OPI PSRAM bus on the N16R8. Never drive, probe or short them.
- GPIO19/20 are native USB (the serial console). GPIO43/44 are UART0 to the CH343.
- GPIO0, 3, 45, 46 are strapping pins. Nothing may hold GPIO0 low during a reset or the
  chip boots into download mode and the sketch never runs (`boot:0x22` on the UART port).
- WiFi on = ADC2 unusable. Clamps stay on ADC1 (GPIO1-10).
- Arduino's auto-prototype insertion happens at the first function definition in a
  `.ino`: keep every `enum`/`struct` above the first function or types "aren't declared".

### Secrets

`ac_monitor/secrets.h` (WiFi, MQTT host) is gitignored; `secrets.h.example` is the
template. The DuckDNS token lives only in `~/duckdns/duck.conf` on the Pi. Never paste
either into chat, commits, or vault notes.

## Workflow Guidelines

- Commit after each verified step with a message that says what was verified.
- Keep `PLAN.md` "Current status" and the relevant `docs/*.md` in sync with what changed.
- When the user says a wiring label differs from the doc (e.g. VDD not VCC, TRA/TRB/PSH/K0),
  update the doc, the sketch comments and `PLAN.md` to use the label printed on the part.
