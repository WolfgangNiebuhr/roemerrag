<!--

purpose: "Kompakte Zusammenfassung der prägenden Architekturentscheidungen mit Bezug zu Zielen und Randbedingungen."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Diese Anweisungen gelten für das gesamte Kapitel 4 und bleiben im HTML-Kommentar."
  - "Grundlegende Lösungsansätze wie den groben Systemzuschnitt und die Ansätze zur Erreichung der wichtigsten Qualitätsziele beschreiben."
  - "Pro Ansatz knapp erläutern, was gewählt wurde und warum. Die Begründung auf Projektziele, Qualitätsziele oder maßgebliche Randbedingungen beziehen."
  - "Für Schnittstellendetails, Abläufe und Konfigurationswerte auf die Bausteinsicht (5), Laufzeitsicht (6), Verteilungssicht (7) oder Querschnittskonzepte (8) verweisen."
  - "Gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen. Datierte Nachträge, Änderungshistorie, Prüfnachweise und Ausrollstände ausschließlich in ../changelog.md pflegen."

-->

# 4 Lösungsstrategie – Römer-RAG

Die Strategie richtet sich an den [Qualitätszielen aus Kapitel 1](1-einfuehrung-und-ziele.md#12-qualitätsziele) aus.

## Erweiterbarkeit

Der Systemzuschnitt folgt den fachlichen Zuständigkeiten für Dokumentimport, Speicherung und Suche, Neubewertung von Treffern und Fragebeantwortung. Innerhalb der Bausteine sind Verarbeitungsschritte, Ablaufsteuerung und die Anbindung externer Systeme durch definierte Schnittstellen getrennt. Dadurch lassen sich neue Strategien dort ergänzen, wo sich die fachliche Verarbeitung ändert. Anpassungen an externen Formaten bleiben an der jeweiligen Anbindung. [Bausteinsicht](5-bausteinsicht.md#52-ebene-1--whitebox)

Der Experimentator kann Verarbeitungsvarianten gezielt auswählen und ihre Datenbestände getrennt halten. Vorhandene Zwischenergebnisse erlauben es, einzelne Schritte mit geänderten Parametern zu wiederholen. Zusätzliche Bewertungsmetriken werden in der Evaluation ergänzt und ihre Ergebnisse über denselben Weg gespeichert und verglichen. [Embedding-Sets](8-2-embedding-sets.md#pflege-und-aussagekraft) · [EVAL-09](../requirements/EVAL-09.md)

## Testbarkeit

Die Trennung von Verarbeitung, Ablaufsteuerung und externen Abhängigkeiten macht einzelne Schritte mit kontrollierten Eingaben und ersetzten Abhängigkeiten prüfbar. Definierte Schnittstellen erlauben zusätzlich, das Zusammenspiel über die regulären Einstiegspunkte mit getrennten Testdaten zu prüfen. Dadurch lassen sich neue Verarbeitungswege und ihre Fehlerfälle gezielt absichern und bestehende Abläufe auf Regressionen prüfen. [Testkonzept](8-1-testkonzept.md)

## Funktionale Eignung

Die fachliche Evaluation liegt bei `evaluate`. Er verwendet die zustandslosen Evaluationsendpunkte mit denselben Verarbeitungsschritten wie der reguläre RAG-Ablauf. Er ordnet Referenzbelege den Chunks des gewählten Embedding-Sets zu, ermittelt Belegabdeckung und Bewertbarkeit und berechnet die Qualitätsmetriken. Für Answer Correctness verwendet er die Soll-Antwort und den Quellenkontext, der dem Antwortmodell tatsächlich übergeben wurde. Zu jedem Lauf erfasst er den Stand von Referenzdatensatz und Dokumentbasis, die wirksame Konfiguration und die Bewertungsgrundlagen. [ADR 9.6](9-architekturentscheidungen.md#96-zustandslose-evaluationsendpunkte) · [EVAL-09](../requirements/EVAL-09.md)

Das Experiment-Tracking nutzt lokal betriebenes MLflow für die Laufverwaltung, die dauerhafte Ablage und den grafischen Vergleich ausgewählter Läufe. Explizite Statusparameter machen zusammen mit den numerischen Metrikwerten auf derselben Vergleichsseite sichtbar, ob eine Kennzahl erhoben, bewertbar und mit welchem Wert sie gemessen wurde. Der Abruf gespeicherter Bewertungen bleibt unabhängig von der Aufbewahrung der Betriebslogs und Traces. [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen) · [EVAL-10](../requirements/EVAL-10.md) · [Qualitätsszenarien](10-qualitaetsanforderungen.md#funktionale-eignung)

## Betrieb auf weiteren Plattformen

Plattformabhängige Einrichtung und Anbindung werden in der Bereitstellung und Betriebskonfiguration gebündelt. Adressen und Pfade werden für die jeweilige Umgebung konfiguriert. So kann derselbe fachliche Ablauf für Import und Fragebeantwortung auf weiteren Plattformen mit angepasster Einrichtung und angepassten Startschritten ausgeführt werden. [Verteilungssicht](7-verteilungssicht.md) · [Architekturentscheidung zur Referenzumgebung](9-architekturentscheidungen.md#97-lokale-referenzumgebung) · [Qualitätsszenario KOM-01](10-qualitaetsanforderungen.md#kom-01-zusätzliche-zielplattform-betreiben)

## Kosteneffizienz

Für typische Versuche bevorzugt das Projekt frei verfügbare, lokal ausführbare Modelle und Open-Source-Bibliotheken, deren Lizenzen die vorgesehene Nutzung erlauben. Die Modellauswahl berücksichtigt die für den Versuch benötigte Qualität und den Rechenbedarf auf der vorhandenen Hardware. Lokale Ausführung vermeidet nutzungsabhängige Dienstgebühren. Gespeicherte Zwischenergebnisse lassen sich für Variantenvergleiche wiederverwenden. Dadurch müssen unveränderte Schritte seltener erneut ausgeführt werden. [Qualitätsszenario KOS-01](10-qualitaetsanforderungen.md#kos-01-varianten-lokal-vergleichen)

## Beobachtbarkeit

Die RAG-API verwendet eine ID, um ausgehende API-Aufrufe, Laufzeiten, Zwischenergebnisse und Fehler eindeutig der jeweiligen Anfrage zuzuordnen. Sie erfasst die Monitoringdaten außerhalb der fachlichen Antwortverarbeitung. Ein eigenständiges Diagnosewerkzeug wertet sie aus. Das Monitoring bezieht seine Daten über einen eigenen Weg, sodass Änderungen an den fachlichen Antwortformaten und Erweiterungen des Monitorings unabhängig voneinander möglich sind. [Qualitätsziel](1-einfuehrung-und-ziele.md#12-qualitätsziele)

Grafana wertet Betriebslogs aus Loki und Traces aus Tempo aus. Der Experimentator kann damit Fehler verfolgen und anhand der Request-ID nachvollziehen, wie ein einzelnes RAG-Ergebnis zustande kam. [Monitoring-Entscheidung](9-architekturentscheidungen.md#910-monitoring-über-strukturierte-ereignisse)
