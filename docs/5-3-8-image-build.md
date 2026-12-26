<!--

purpose: "Statische Zerlegung des Systems in Bausteine mit Verantwortlichkeiten, Schnittstellen und Abhängigkeiten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Das Gesamtsystem auf der obersten Ebene als Whitebox zeigen und seine Bausteine als Blackboxes mit Zweck, Verantwortung und relevanten Schnittstellen erklären. Nur wichtige Bausteine auf weiteren Ebenen verfeinern und auf die Implementierung verweisen."
  - "Interne statische Beziehungen hier pflegen und für externe Systemgrenzen (3), zeitliche Interaktionen (6) und Infrastrukturzuordnung (7) auf die jeweiligen Sichten verweisen."
  - "Bausteine, Verantwortlichkeiten, Abhängigkeiten und Schnittstellen als Soll beschreiben. Implementierungsverweise dienen der Orientierung. Umsetzungsberichte und offene Umstellungspunkte gehören nicht in diese Sicht."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 5.3.8 Image-Build

[Übersicht der zentralen Bausteine](5-3-0-zentrale-bausteine.md)

Das [gemeinsame Buildskript](../scripts/build_image.py) baut die Images der Vector-API, der RAG-API und des Rerankers aus einem temporären Kontext. Der Kontext enthält ausschließlich die für den jeweiligen Dienst deklarierten Dateien und die deklarierten gemeinsamen Dateien. Das Skript entfernt den Kontext nach erfolgreichem und nach fehlgeschlagenem Build.
