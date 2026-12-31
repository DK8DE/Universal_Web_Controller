# DK8DE Universal USB Controller

Spezifikationsgetriebenes Entwicklungsrepository. Die verbindliche Gesamtdokumentation liegt in [`Doku/`](Doku/).

## Dokumentation

- [Spezifikation Universal Controller (HTML)](Doku/Spezifikation_Universal_Controller.html)
- [Schaltplan Revision 1E1](Doku/WebController_1E1.pdf)
- [Netzliste](Doku/Netzliste.csv)
- [Hardwareübersicht, Designentwürfe und Icon-Bibliothek](Doku/Bilder/)
- [Architekturentscheidungen](Doku/Entscheidungen/)

Die HTML-Spezifikation lokal im Browser öffnen; GitHub zeigt die Datei in der Repository-Ansicht als Quelltext an.

## Entwicklungsstand

Das Repository ist für **DK8DE Spec Driven Development** vorbereitet:

- Regeln: [`AGENTS.md`](AGENTS.md)
- Maschinenlesbare Gerüste: [`Spec/`](Spec/)
- Werkzeuge: [`Tools/`](Tools/)
- Erzeugte Übersichten: [`Generated/`](Generated/)
- Entwicklungsmonitor: [`Generated/DEVELOPMENT_STATUS.html`](Generated/DEVELOPMENT_STATUS.html)

Die JSON-Dateien unter `Spec/` sind noch leer. Die bestehende Spezifikation wird im nächsten Schritt in dieses Gerüst überführt. Projektcode für Firmware, APIs und Konfigurator ist noch nicht Bestandteil dieses Stands.

## Werkzeuge ausführen

```text
pip install -r Tools/requirements.txt
python Tools/run_sdd.py
```

Einzelne Werkzeuge:

```text
python Tools/validate_spec.py
python Tools/build_project_graph.py
python Tools/generate_context.py
python Tools/check_requirements.py
python Tools/generate_report.py
```

Kompakten Kontext für eine spätere Anforderung erzeugen:

```text
python Tools/generate_context.py --requirement PREFIX-001
```
