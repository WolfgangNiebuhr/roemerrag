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

# 5 Bausteinsicht – Römer-RAG

Dieses Kapitel legt fest, welche Verantwortlichkeiten und Schnittstellenvorgaben die Bausteine erfüllen müssen.

Die [Lösungsstrategie](4-loesungsstrategie.md#erweiterbarkeit) erläutert die Prinzipien, nach denen Zuständigkeiten und Abhängigkeiten der Bausteine festgelegt sind.

Schnittstellen bieten optionale Modi und Rückgabewerte an, wenn konkrete Aufrufer im aktiven Projekt sie auswählen oder verwenden. Das hält Abhängigkeiten nachvollziehbar und erleichtert Änderungen.

Die [Laufzeitsicht](6-laufzeitsicht.md) beschreibt Aufrufreihenfolge und Netzwerkverhalten. Die [Verteilungssicht](7-verteilungssicht.md) ordnet die Bausteine Hosts, Pods und Containern zu. Das [README](../README.md) enthält Setup und Startbefehle.

## Gliederung

- [5.1 Gesamtsystem als Blackbox](5-1-gesamtsystem.md)
- [5.2 Ebene 1 – Whitebox](5-2-whitebox.md)
- [5.3 Ebene 2 – zentrale Bausteine](5-3-0-zentrale-bausteine.md)
