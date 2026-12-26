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

# 5.3.5 Monitoring

[Übersicht der zentralen Bausteine](5-3-0-zentrale-bausteine.md)

| Baustein | Verantwortung und Schnittstelle |
|---|---|
| Instrumentierung der RAG-API | OpenTelemetry misst die gesamte eingehende HTTP-Anfrage. Decorators kapseln die Span-Verwaltung der fachlichen Verarbeitungsschritte. Die Schritte liefern Zwischenergebnisse und fachliche Fehler als Span-Attribute oder Ereignisse. Der HTTP-Transport gibt Trace-Kontext und Versuchskennung weiter, misst einzelne Versuche an Ziele ohne eigene Instrumentierung und erfasst bei Timeouts und Verbindungsfehlern Dauer und Fehlermeldung aus Aufrufersicht. |
| Instrumentierung der Vector-API und des Rerankers | Die HTTP-Serverinstrumentierung misst die eigenen eingehenden Aufrufe. Trace-Kontext und Versuchskennung ordnen die Server-Spans der RAG-Anfrage und dem jeweiligen Versuch zu. |
| Tempo | Empfängt die OpenTelemetry-Traces der drei APIs und stellt sie über seine Abfrageschnittstelle für Suche und Aggregation bereit. |
| Alloy | Liest die Journaleinträge der drei API-Container anhand ihrer Containernamen. Leitet JSON-Zeilen mit dem Label `service` an Loki weiter und speichert seine Lesepositionen. |
| Loki | Empfängt die Logs von Alloy über die Push-Schnittstelle und stellt sie über LogQL zur Suche bereit. Die Request-ID bleibt ein Feld der JSON-Zeile. |
| Grafana | Fragt Tempo und Loki über eigene Datenquellen ab. Beobachter untersuchen Logs und Traces einzelner Aufrufe anhand der Request-ID und vergleichen Betriebskennzahlen in Dashboards. |

Die APIs exportieren Traces an Tempo und schreiben Anwendungslogs auf stderr. Podman übernimmt die Anwendungslogs ins Journal. Alloy und Loki arbeiten außerhalb der fachlichen API-Aufrufe. [ADR 9.10](9-architekturentscheidungen.md#910-monitoring-über-strukturierte-ereignisse) · [Podman-Verteilung des Monitorings](7-verteilungssicht.md#76-monitoring-pod)

Die zentrale Logsuche stellt das JSON-Abschlussereignis jeder API mit Request-ID, Dienst, Route, Status und Dauer bereit. Alloy setzt die Sammlung nach einem eigenen Neustart fort. Ein beim regulären Update unter demselben Namen ersetzter API-Container bleibt von der Sammlung erfasst.

## Betriebsabnahme der Logsuche

Die Betriebsabnahme der Logsammlung verwendet je API einen lesenden HTTP-Aufruf mit eindeutiger Request-ID am regulären Container. In `podman logs` und in Grafana Explore über die provisionierte Loki-Datenquelle muss dasselbe JSON-Abschlussereignis mit Dienst, Route, Status und Dauer auffindbar sein. Nach einem Neustart von Alloy prüft ein neuer Aufruf je API die Fortsetzung der Sammlung. Die Auswahl nach stabilem Containernamen muss auch nach dem Austausch eines API-Containers im regulären Update-Ablauf greifen.

## Datenhaltung des Monitorings

| Datenbestand | Zuständigkeit und Nutzung |
|---|---|
| Trace-Speicher | Tempo speichert die von den APIs gelieferten Traces in seinem lokalen Speicher. Grafana liest Einzeltraces und aggregierte Daten über die Tempo-Abfrageschnittstelle. |
| Logspeicher und Lesepositionen | Loki speichert JSON-Logs mit TSDB auf dem lokalen Dateisystem und verwaltet deren Aufbewahrung. Alloy speichert die Lesepositionen gesondert. |
| Grafana-Datenbank | Grafana verwaltet in seiner SQLite-Datenbank die in der Oberfläche angelegten Dashboards, Datenquellen und Benutzerkonten. |
| Konfigurations- und Dashboard-Dateien | Tempo, Loki und Alloy lesen ihre jeweilige Konfiguration aus Dateien. Grafana liest die Provisionierungsdateien für beide Datenquellen und die Dashboard-Definitionen. |

Die Zuordnung dieser Datenbestände zu Volumes und Dateieinbindungen beschreibt die [Verteilungssicht](7-verteilungssicht.md#74-persistente-daten-und-lebensdauer).
