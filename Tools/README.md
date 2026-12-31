# Tools

Projektunabhängige Werkzeuge für DK8DE Spec Driven Development.

Diese Skripte lesen `Spec/`, den vorhandenen Quellbaum und optional die HTML-Spezifikation. Sie schreiben nur nach `Generated/` und verändern die Spezifikation nicht.

## Installation

```text
pip install -r Tools/requirements.txt
```

## Pipeline

```text
python Tools/run_sdd.py
```

Die Pipeline führt Validierung, Graph, Kontext, Abdeckungsprüfung und Bericht nacheinander aus.

## Tests der Werkzeuge

```text
python -m pytest Tools/tests
```

Die Werkzeugtests prüfen das Gerüst. Sie sind keine Produkttests des Controllers.
