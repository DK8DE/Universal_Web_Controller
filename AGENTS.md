# AGENTS.md – DK8DE Spec Driven Development

Diese Regeln gelten für Menschen und für jedes KI-System, das in diesem Repository arbeitet.

## Verbindliche Quellen

1. Die HTML-Spezifikation `Doku/Spezifikation_Universal_Controller.html` ist die verbindliche Gesamtdokumentation.
2. Die JSON-Dateien unter `Spec/` sind eine strukturierte Ableitung. Sie dürfen der HTML-Spezifikation nicht widersprechen.
3. Es werden keine zwei unabhängig gepflegten Spezifikationen geführt.
4. Architecture Decision Records liegen unter `Doku/Entscheidungen/`.

## Aktuelle Phase

Das Repository befindet sich in der Spezifikationsphase.

- Zuerst Struktur und Werkzeuge.
- Danach die bestehende Spezifikation in `Spec/` überführen.
- Projektcode in `Firmware/`, `JavaScript/`, `Python/` und `WebConfig/` entsteht erst danach.

Werkzeuge unter `Tools/` dürfen Projektinhalt weder erfinden noch stillschweigend aus der HTML-Datei in Anforderungen umschreiben. Die Überführung ist ein eigener, bewusster Schritt.

## Anforderungs-IDs

- Jede Anforderung erhält eine dauerhafte ID nach `Spec/ID_SYSTEM.json`.
- IDs werden nicht umnummeriert, nicht wiederverwendet und nicht an Kapitelnummern gebunden.
- Quellcode kennzeichnet umgesetzte Anforderungen mit `implements: PREFIX-001`.
- Tests kennzeichnen geprüfte Anforderungen mit `verifies: PREFIX-001`.
- Jeder Eintrag in `Spec/TEST_MATRIX.json` verweist auf mindestens eine Anforderungs-ID.

## Arbeitsweise

1. Vor einer Änderung `Generated/PROJECT_INDEX.md` lesen.
2. Danach nur die betroffenen Kontextdateien laden: Anforderungen, Hardware, Architektur, Protokoll, Tests, Aufgaben.
3. Die vollständige HTML-Spezifikation nur laden, wenn der kompakte Kontext nicht ausreicht.
4. Keine Implementierung ohne zugehörige Anforderungs-ID, sobald die Überführung begonnen hat.
5. Nach Werkzeug- oder Spec-Änderungen die Pipeline ausführen:

```text
python Tools/run_sdd.py
```

## Kontextregeln für KI-Systeme

Für eine konkrete Aufgabe zuerst laden:

- betroffene Anforderungen
- relevante Hardwareparameter
- Schnittstellendefinition
- unmittelbar betroffene Module
- zugehörige Tests
- diese Datei und `Spec/REVIEW_RULES.json`

Weitere Dateien erst bei Bedarf laden. Eingebettete SVG-Grafiken der HTML-Spezifikation sind für normale Entwicklungsfragen kein Pflichtkontext.

## Review

Nach einer Implementierung gelten die Fragen in `Spec/REVIEW_RULES.json`.

- Die Instanz, die Code erzeugt, ist nicht die einzige Bewertung.
- Eine unabhängige Review-Phase ist vorgesehen.
- Verbindlich bleiben reproduzierbare Tests, Compilerprüfungen und Hardwaremessungen.
- Prozentwerte im Entwicklungsmonitor dürfen nur aus Anforderungen, Implementierungsnachweisen und Testergebnissen entstehen.

## Werkzeuge

| Befehl | Zweck |
| --- | --- |
| `python Tools/validate_spec.py` | Schemas, IDs und Querverweise prüfen |
| `python Tools/build_project_graph.py` | Projektgraph erzeugen |
| `python Tools/generate_context.py` | Kompakte Kontextdateien erzeugen |
| `python Tools/check_requirements.py` | Abdeckung und Lücken prüfen |
| `python Tools/generate_report.py` | Entwicklungsmonitor erzeugen |
| `python Tools/run_sdd.py` | Gesamte Pipeline ausführen |

Abhängigkeiten der Werkzeuge: `pip install -r Tools/requirements.txt`

## Was in dieser Phase unterbleiben soll

- Kein Firmware-, API- oder Konfigurator-Code.
- Keine erfundenen Prozentwerte oder Implementierungsstände.
- Keine stillschweigende Änderung der HTML-Spezifikation durch Werkzeuge.
