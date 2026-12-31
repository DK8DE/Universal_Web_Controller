# DK8DE Universal USB Controller

Kompakte Projektübersicht für Menschen und KI-Systeme.

## Phase

- Phase: `spezifikation`
- Implementierung begonnen: `nein`
- Verbindliche Spezifikation: `Doku/Spezifikation_Universal_Controller.html`
- Spec-Version in PROJECT.json: `0.25`

## Bestand

- Anforderungen: 295
- Tests: 15
- Aufgaben: 15
- Module: 28
- Hardwareobjekte: 84
- Protokollbefehle: 26

## Anforderungen nach Präfix

- SYS – System, Anwendungsbereich und Dokumentstand: 11 (SYS-001 … SYS-011)
- HW – Hardware der Hauptplatine: 12 (HW-001 … HW-012)
- EXT – Optionale RP2354A-Encoder-Erweiterung: 8 (EXT-001 … EXT-008)
- CFG – Konfiguration, Profile und Speicherung: 18 (CFG-001 … CFG-018)
- IDN – Identität, Handles und Zuordnung: 11 (IDN-001 … IDN-011)
- BTN – Taster, Schalter und Ereignisse: 13 (BTN-001 … BTN-013)
- ENC – Encoder-Auswertung: 12 (ENC-001 … ENC-012)
- LED – LED-, RGB- und NeoPixel-Steuerung: 26 (LED-001 … LED-026)
- DSP – OLED-Display und Menüs: 18 (DSP-001 … DSP-018)
- PROTO – Serielles Kommunikationsprotokoll: 19 (PROTO-001 … PROTO-019)
- JS – JavaScript-API: 22 (JS-001 … JS-022)
- PY – Python-API: 16 (PY-001 … PY-016)
- EDIT – Grafischer Konfigurator: 17 (EDIT-001 … EDIT-017)
- UPD – Firmware-Updates und Versionen: 17 (UPD-001 … UPD-017)
- DIAG – Diagnose und Fehlerbehandlung: 19 (DIAG-001 … DIAG-019)
- ARCH – Softwarearchitektur und Entwicklung: 22 (ARCH-001 … ARCH-022)
- REF – Referenzanwendung FT-991/A: 11 (REF-001 … REF-011)
- USB – USB, MIDI, HID und Machbarkeitsnachweis: 15 (USB-001 … USB-015)
- UI – Visuelles Design System: 8 (UI-001 … UI-008)

## Zuerst lesen

1. `AGENTS.md`
2. `Generated/PROJECT_INDEX.md`
3. Nur die zur Aufgabe gehörenden Dateien unter `Spec/` und `Generated/CONTEXT/`
4. Die HTML-Spezifikation nur bei Bedarf

## Werkzeuge

- `python Tools/run_sdd.py`
- `python Tools/generate_context.py --requirement PREFIX-001`

## Hinweise

- Die HTML-Spezifikation bleibt verbindlich.
- JSON-Kataloge unter `Spec/` sind eine Ableitung der HTML-Spezifikation.
- Leere JSON-Listen bedeuten: Inhalt ist noch nicht überführt.
- Prozentwerte entstehen nur aus Anforderungen, Nachweisen und Tests.
