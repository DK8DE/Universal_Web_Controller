# Changelog

## [Unreleased]

### Hinzugefügt

- Repository-Struktur für DK8DE Spec Driven Development.
- Leere, schema-gültige Spec-Gerüste unter `Spec/`.
- JSON-Schemas, ID-System und Review-Regeln.
- Python-Werkzeuge für Validierung, Projektgraph, Kontext, Abdeckung und Entwicklungsmonitor.
- GitHub-Workflow, Issue-Vorlagen und Pull-Request-Vorlage.
- ADR-0001 zur Festlegung des eigenen Entwicklungssystems.
- Überblickskatalog der Anforderungen mit dauerhaften IDs aus Spezifikation V0.25.
- Hardwareobjekte, Protokollbefehle, Architekturmodule, Testmatrix und Aufgabenregister aus Spezifikation V0.25.
- Optionales RP2354A-Zusatzmodul als nur bei Bedarf zu bauendes Hardwareobjekt ohne vorhandenen Schaltplan.
- Bedienbarer Projektgraph mit Gruppenübersicht, Suche, Auswahl und Detailansicht.
- Projektgraph als anklickbare Listenansicht ohne Zoom- und Zeichenfläche.
- Projektgraph und Entwicklungsmonitor im Erscheinungsbild der Spezifikation, mit eckigen Flächen.
- Projektgraph zeigt zu jedem Punkt den zugehörigen Spezifikationsabschnitt mit Originaltext und Bildern.
- Projektgraph bleibt über Betriebssysteme hinweg gleich, damit die GitHub-Prüfung der erzeugten Dateien gelingt.
- GitHub-Workflow verwendet Actions mit Node.js 24.

### Unverändert

- Die HTML-Spezifikation unter `Doku/` bleibt die verbindliche Gesamtdokumentation.
- Es wurde noch kein Projektcode für Firmware, APIs oder Konfigurator angelegt.
