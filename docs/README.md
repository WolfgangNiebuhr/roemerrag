# Architekturdokumentation nach arc42

arc42 gliedert eine Architekturbeschreibung in zwölf Kapitel. Die folgende Übersicht hilft bei der Wahl des Kapitels für eine neue oder geänderte Aussage. Die Nummern folgen der Vorlage. Die Dateilinks zeigen, wie Römer-RAG die Kapitel abbildet. [Offizielle arc42-Übersicht](https://arc42.org/overview/)

## Zuständigkeit der Kapitel

| Kapitel | Leitfrage und Inhalt | Dateien in diesem Projekt |
| --- | --- | --- |
| 1 Einführung und Ziele | Wozu dient das System und für wen? Wesentliche fachliche Aufgaben, priorisierte Qualitätsziele und Erwartungen der Stakeholder. | [Einführung und Ziele](1-einfuehrung-und-ziele.md) |
| 2 Randbedingungen | Welche Vorgaben begrenzen die Lösungswahl? Verbindliche technische, organisatorische oder regulatorische Rahmenbedingungen. | [Randbedingungen](2-randbedingungen.md) |
| 3 Kontextabgrenzung | Wo endet das System? Externe Akteure und Systeme, fachlich ausgetauschte Informationen und technische Schnittstellen über die Systemgrenze. | [Kontextabgrenzung](3-kontextabgrenzung.md) |
| 4 Lösungsstrategie | Welche grundlegenden Ansätze prägen die Architektur und welchen Zielen dienen sie? Grober Systemzuschnitt, zentrale Entwurfsprinzipien und ihr Beitrag zu den Qualitätszielen. | [Lösungsstrategie](4-loesungsstrategie.md) |
| 5 Bausteinsicht | Woraus besteht die Software? Statische Zerlegung in Bausteine mit Verantwortlichkeiten, Schnittstellenvorgaben und Abhängigkeiten. Bei Bedarf zeigt eine Whitebox die innere Struktur eines zuvor als Blackbox beschriebenen Bausteins. | [Bausteinsicht](5-0-bausteinsicht.md), [5.1 Gesamtsystem als Blackbox](5-1-gesamtsystem.md), [5.2 Ebene 1 – Whitebox](5-2-whitebox.md), [5.3 Ebene 2 – zentrale Bausteine](5-3-0-zentrale-bausteine.md) |
| 6 Laufzeitsicht | Wie arbeiten die Bausteine in einem konkreten Szenario zusammen? Reihenfolge der Interaktionen bei ausgewählten Abläufen, etwa Verarbeitung, Start oder Fehlerbehandlung. | [Laufzeitsicht](6-laufzeitsicht.md) |
| 7 Verteilungssicht | Wo läuft welche Software? Zuordnung von Softwareartefakten zu Infrastruktur und Laufzeitumgebungen sowie deren Verbindungen und Netzwerkgrenzen. | [Verteilungssicht](7-verteilungssicht.md) |
| 8 Querschnittliche Konzepte | Welche Regeln und Muster gelten über mehrere Bausteine oder Verarbeitungsschritte hinweg? Gemeinsame Konventionen, etwa für Fehler, Daten oder Tests. | [8.1 Testkonzept](8-1-testkonzept.md), [8.2 Embedding-Sets](8-2-embedding-sets.md), [8.3 Fehlerbehandlung](8-3-error-handling.md), [8.4 Importkonzept](8-4-importkonzept.md) |
| 9 Architekturentscheidungen | Warum wurde eine wichtige Lösung oder Technologie gewählt? Entscheidungskontext, erwogene Alternativen, Begründung und Konsequenzen. | [Architekturentscheidungen](9-architekturentscheidungen.md) |
| 10 Qualitätsanforderungen | Woran lässt sich erkennen, dass die geforderte Qualität erreicht ist? Konkrete Qualitätsszenarien mit Auslöser, Bedingungen, erwarteter Reaktion und überprüfbarem Kriterium. | [Qualitätsanforderungen](10-qualitaetsanforderungen.md) |
| 11 Risiken und technische Schulden | Was könnte die Architektur gefährden und welche bekannten Defizite bestehen? Risiken mit möglichen Auswirkungen und technische Schulden mit Handlungsbedarf. | [11.1 Risiken](11-1-risiken.md), [11.2 Technische Schulden](11-2-technische-schulden.md) |
| 12 Glossar | Was bedeuten projektspezifische Fachbegriffe und Abkürzungen? Kurze, einheitliche Definitionen für die gesamte Architekturbeschreibung. | Derzeit ohne eigene Datei. |

## Aussagen beim Lesen und Bearbeiten zuordnen

1. **Die Leitfrage bestimmen.** Ein Thema kann in mehreren Kapiteln vorkommen. Bei der Fehlerbehandlung stehen die dienstübergreifenden Regeln für Fehlerantworten in Kapitel 8.3, die Zuständigkeit eines konkreten Handlers in Kapitel 5 und die Abfolge eines Fehlerpfads in Kapitel 6.
2. **Die Aussage im zuständigen Kapitel pflegen.** Andere Kapitel verweisen auf diese Stelle, wenn sie denselben Sachverhalt aus ihrer Perspektive brauchen. Kapitel 1 nennt etwa ein priorisiertes Qualitätsziel, Kapitel 10 macht es überprüfbar, Kapitel 4 skizziert den Lösungsansatz und Kapitel 9 hält bei Bedarf die begründete Entscheidung mit ihren Folgen fest.
3. **Die Soll-Architektur beschreiben.** Die Sichten, Konzepte und Schnittstellenvorgaben beschreiben den angestrebten Zustand des Projekts. Abweichungen der Umsetzung werden erst bei einem ausdrücklich beauftragten Soll-Ist-Analyselauf mit `$arc42-soll-ist-analyse` als technische Schulden erfasst. Bestätigte, relevante Befunde gehören in Kapitel 11.2. [Technische Schulden](11-2-technische-schulden.md)
4. **Projektregeln beim Bearbeiten beachten.** Vor Änderungen den Markdown-Quelltext und die dateispezifischen Hinweise in HTML-Kommentaren lesen. Start- und Bedienanleitungen gehören in die Projekt-README, datierte Änderungen und Prüfnachweise in das Changelog. [Arbeitsregeln](../AGENTS.md) · [Projekt-README](../README.md) · [Changelog](../changelog.md)
