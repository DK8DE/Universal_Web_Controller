# ADR-0001: Eigenes Spec-Driven-Development-System

- Status: angenommen
- Datum: 2026-12-31
- Ersetzt: —
- Ersetzt durch: —

## Kontext

Die Produktspezifikation liegt als umfangreiche HTML-Datei vor. Für die weitere Arbeit werden eindeutige Anforderungs-IDs, maschinenlesbare Schnittstellen, nachvollziehbare Aufgaben und automatisierte Prüfungen benötigt. Fremde Frameworks wie OpenSpec oder Graphify sollen nicht vorausgesetzt werden.

## Entscheidung

Das Projekt verwendet **DK8DE Spec Driven Development**:

1. Die HTML-Spezifikation bleibt die verbindliche Gesamtdokumentation.
2. Strukturierte JSON-Dateien unter `Spec/` sind eine verknüpfte, prüfbare Ableitung und keine zweite unabhängige Spezifikation.
3. Jede Anforderung erhält eine dauerhafte ID.
4. Python-Werkzeuge unter `Tools/` validieren, indexieren und berichten den Stand.
5. Implementierungscode entsteht erst, wenn die Spezifikation in dieses Gerüst überführt ist.

## Begründung

Normale Dateien, Git und Python bleiben unabhängig von einem bestimmten KI-System. Die bestehende Spezifikation kann schrittweise übernommen werden, ohne sie zu ersetzen.

## Auswirkungen

- Neue Anforderungen, Hardware- und Protokolldaten werden zuerst in der HTML-Spezifikation und danach in `Spec/` gepflegt.
- Werkzeuge dürfen den Projektinhalt nicht selbst erfinden.
- Firmware, JavaScript, Python-API und Konfigurator bleiben leer, bis die Überführung abgeschlossen ist.

## Verweise

- Spezifikation: `Doku/Spezifikation_Universal_Controller.html`
- Regeln: `AGENTS.md`
- Schemas: `Spec/Schemas/`
