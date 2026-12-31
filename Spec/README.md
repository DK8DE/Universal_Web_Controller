# Spec

Maschinenlesbare Ableitung der verbindlichen HTML-Spezifikation.

Die JSON-Dateien enthalten die aus der HTML-Spezifikation V0.25 überführten Kataloge. Die HTML-Datei bleibt verbindlich. Das optionale 8x-Rotary-Zusatzmodul mit RP2354A ist als Hardwareobjekt erfasst; Schaltplan, Layout und Netzliste fehlen noch. Numerische CDC-Opcodes sind noch nicht festgelegt.

| Datei | Zweck |
| --- | --- |
| `PROJECT.json` | Projektkennung, Phase, Verweis auf die HTML-Spezifikation |
| `REQUIREMENTS.json` | Anforderungen mit dauerhaften IDs |
| `HARDWARE.json` | GPIOs, Busse, Geräte, Grenzwerte |
| `ARCHITECTURE.json` | Module und Schnittstellen |
| `PROTOCOL.json` | Befehle, Datentypen, Ereignisse |
| `TASKS.json` | Entwicklungsaufgaben |
| `TEST_MATRIX.json` | Tests und zugehörige Anforderungen |
| `DEPENDENCIES.json` | Repository- und Paketabhängigkeiten |
| `ID_SYSTEM.json` | Verbindliche ID-Muster |
| `REVIEW_RULES.json` | Prüfkriterien nach einer Implementierung |
| `Schemas/` | JSON-Schemas für die Validierung |

Pflege-Regel: Zuerst die HTML-Spezifikation ändern, danach die JSON-Ableitung nachziehen. `Tools/validate_spec.py` prüft Schema und Querverweise.
