<!--

purpose: "Aufgabenstellung, wichtigste Architekturqualitätsziele und Erwartungen der Stakeholder im Überblick"
agent_instructions:
  - Dies ist Teil einer Architekturdokumentation nach Arc42
  - "Die wesentlichen Aufgaben und den Nutzen des Systems aus Sicht der Stakeholder kurz beschreiben. Relevante Rollen und ihre Erwartungen ausdrücklich benennen."
  - "Die drei bis höchstens fünf wichtigsten Qualitätsziele der Architektur mit ihrer Bedeutung festhalten. Detaillierte Prüfszenarien in Kapitel 10 pflegen und von hier verlinken. Lösungsansätze stehen in Kapitel 4."
  - "Gültige Änderungen direkt einarbeiten. Datierte Nachträge sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md pflegen."

-->

# 1 Einführung und Ziele

## 1.1 Aufgabenstellung

Das RAG-System dient dazu, unterschiedliche Parameter und Strategien für Retrieval Augmented Generation experimentell zu untersuchen und ihre Ergebnisse zu vergleichen. Texte zur römischen Geschichte bilden den Beispielkorpus. Der Experimentator importiert Texte, variiert Verarbeitung und Modelle, stellt Fragen und beurteilt die gefundenen Textstellen, generierten Antworten und verfügbaren Metriken.

Das System unterstützt folgende Aufgaben:

- Texte in Chunks zerlegen, optional mit Keywords anreichern, Embeddings erzeugen und zusammen mit dem Quelltext speichern.
- Importvarianten über Set-Kennungen auswählen und Retrieval mit unterschiedlichen Suchparametern untersuchen.
- Antworten aus gefundenen Textabschnitten generieren und Quell-Chunk-IDs sowie Generierungsmetriken ausgeben.
- Modelle und Reranking über lokale Werkzeuge beziehungsweise HTTP-Schnittstellen erproben. Die RAG-API kann Retrievaltreffer vor der Antwortgenerierung durch den separaten Reranker neu bewerten lassen. [Laufzeitsicht](6-laufzeitsicht.md#61-fragebeantwortung)

Neue Ideen sollen sich schrittweise als Experimente ergänzen lassen. Das Projekt ist eine lokale Experimentierumgebung; eine fachlich korrekte Modellantwort ist durch den RAG-Ablauf allein nicht garantiert. Komponenten und aktueller Funktionsumfang stehen in der [Bausteinsicht](5-bausteinsicht.md).

Zur Aufgabenstellung gehört, RAG-Konfigurationen anhand derselben Referenzfragen, Soll-Antworten und Belege zu bewerten. Der Experimentator soll gespeicherte Bewertungen später abrufen und ausgewählte frühere und aktuelle Experimente grafisch vergleichen können. [EVAL-09](../requirements/EVAL-09.md) · [EVAL-10](../requirements/EVAL-10.md)

## 1.2 Qualitätsziele

Die folgenden fünf Qualitäten sind gefordert. Kapitel 10 konkretisiert sie mit Prüfszenarien.

| Qualität | Bedeutung für den Experimentator | Prüfszenario |
|---|---|---|
| Erweiterbarkeit | Neue Ideen, Verarbeitungsstrategien und Experimente können mit überschaubaren, lokal begrenzten Änderungen ergänzt werden. | [ERW-01](10-qualitaetsanforderungen.md#erw-01-strategie-ergänzen), [ERW-02](10-qualitaetsanforderungen.md#erw-02-experimente-vergleichen) |
| Testbarkeit | Änderungen für neue Experimente lassen sich prüfen, damit bestehende Funktionen und Experimente weiterhin funktionieren. | [TST-01](10-qualitaetsanforderungen.md#tst-01-verarbeitungswege-absichern), [TST-02](10-qualitaetsanforderungen.md#tst-02-lokalen-bestand-bei-prüfungen-schützen), [TST-03](10-qualitaetsanforderungen.md#tst-03-störung-einem-verarbeitungsschritt-zuordnen) |
| Vergleichbarkeit von Experimenten (funktionale Eignung nach ISO/IEC 25010:2023) | Der Experimentator kann frühere und aktuelle Läufe anhand ihrer ursprünglich ermittelten Metrikwerte vergleichen. Wirksame Konfiguration, Stand von Referenzdatensatz und Dokumentbasis sowie Bewertungsgrundlagen bleiben je Lauf nachvollziehbar. Unterschiede in der Metrikdefinition und Bewertbarkeit sind sichtbar. | [FUE-01 bis FUE-03](10-qualitaetsanforderungen.md#funktionale-eignung) |
| Kosteneffizienz | Der Experimentator soll typische Versuchsreihen lokal mit vorhandener Hardware und ohne verpflichtende Lizenz-, Abonnement- oder nutzungsabhängige Gebühren durchführen können. | [KOS-01](10-qualitaetsanforderungen.md#kos-01-varianten-lokal-vergleichen), [KOS-02](10-qualitaetsanforderungen.md#kos-02-rechenaufwand-bei-der-importwiederaufnahme-begrenzen) |
| Beobachtbarkeit | Der Experimentator soll das Verhalten der RAG-API bei einzelnen Anfragen nachvollziehen können. Das Monitoring soll sich unabhängig von den fachlichen APIs weiterentwickeln lassen. | [BEO-01](10-qualitaetsanforderungen.md#beo-01-erfolgreiche-anfrage-verfolgen), [BEO-02](10-qualitaetsanforderungen.md#beo-02-anfrage-ohne-kontext-verfolgen), [BEO-03](10-qualitaetsanforderungen.md#beo-03-fehler-und-wiederholungen-verfolgen) |

Das [Testkonzept](8-1-testkonzept.md) beschreibt die vorhandenen Teststufen und ihre Grenzen. Offene Verbesserungen stehen im [Schuldenregister](11-2-technische-schulden.md); sie gelten nur bei ausdrücklicher Markierung als Risiken im [Risikoregister](11-1-risiken.md).

## 1.3 Stakeholder

| Stakeholder | Interesse und Erwartungen |
|---|---|
| Experimentator | Neue Parameter-Ideen selbstständig umsetzen, Parameter und Strategien vergleichen, Auswirkungen anhand von Quellen und Metriken beurteilen und bestehende Experimente durch Tests erhalten. Die Umgebung soll auf verschiedenen Plattformen nutzbar sein und typische Versuchsreihen ohne laufende Anbietergebühren ermöglichen. |
| Entwickler | Neue Strategien implementieren |
