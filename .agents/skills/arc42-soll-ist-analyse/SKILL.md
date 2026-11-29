---
name: arc42-soll-ist-analyse
description: Vergleicht auf ausdrücklichen Auftrag die arc42-Sollarchitektur von Römer-RAG mit der aktiven Umsetzung und erfasst bestätigte, relevante Abweichungen in Kapitel 11.2.
---

# arc42-Soll-Ist-Analyse

Arbeite nur auf ausdrücklichen Auftrag zur Analyse von Architekturabweichungen. Verwende den vom Auftrag benannten Umfang. Ohne Eingrenzung prüfe die aktiven Bausteine und ihre regulären Einstiege.

1. Lies die Arbeitsregeln in `AGENTS.md`, die Kapitelzuordnung in `docs/README.md` und die für den Umfang maßgeblichen Soll-Aussagen. Halte pro Prüffrage den zuständigen Abschnitt und die überprüfbare Soll-Aussage fest. Kennzeichne widersprüchliche oder unklare Vorgaben im Analysebericht.
2. Verfolge den regulären Einstieg über seine tatsächlichen Aufrufer bis zur betroffenen Grenze. Prüfe auf dem Weg die wirksame Konfiguration, Validierung, Adapter und bei Bedarf Schema oder Persistenz. Schließe `archive` und alle Verzeichnisse namens `k8s` aus. Belege das Ist mit konkreten Fundstellen und nutze einschlägige Tests aus Kapitel 8.1, wenn statische Evidenz für die Aussage nicht genügt. Laufzeitprüfungen verwenden isolierte Testressourcen.
3. Erfasse eine Abweichung nur, wenn eine eindeutige Soll-Vorgabe, ein belegter Widerspruch im aktiven Pfad und eine konkrete Auswirkung vorliegen. Fasse Befunde mit derselben Ursache zusammen. Nenne vorübergehende Arbeitsstände, offene Fragen und fehlende Laufzeitnachweise bei Bedarf im Bericht.
4. Gleiche bestätigte Befunde mit bestehenden TS-Einträgen ab. Bei einem Analyselauf aktualisiere passende Einträge oder ergänze neue in `docs/11-2-technische-schulden.md`. Beachte dabei die dortigen Vorgaben zu TS-ID, Status und Schweregrad P1–P3. Verlinke die maßgebliche Soll-Vorgabe und belege das Ist mit Fundstellen. Bei einem reinen Prüf- oder Berichtsauftrag liefere die Befunde im Bericht. Belasse die Soll-Kapitel und den Anwendungscode beim Analyseauftrag unverändert.
5. Berichte über Umfang, überprüfte Vorgaben, Befunde mit TS-ID soweit vorhanden und Grenzen der Prüfung. Wenn du das Register änderst, dokumentiere die Änderung und die ausgeführten Prüfungen im Changelog.
