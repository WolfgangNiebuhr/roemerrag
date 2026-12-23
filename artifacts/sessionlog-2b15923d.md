# Chatverlauf

## Nutzer

Prüfe EVAL-09 und EVAL-10 gegen die Soll-Architektur und die aktuelle Umsetzung. Was ist bereits abgedeckt und was fehlt noch? Nimm noch keine Änderungen vor.

## Codex (Zwischenmeldung)

Ich prüfe die Anforderungen zu EVAL-09 und EVAL-10 gegen die arc42-Vorgaben, die regulären Einstiegspunkte und die vorhandenen Tests. Die Prüfung bleibt rein lesend.

## Codex

**EVAL-09 ist durch die vorhandenen RAG-Evaluationsendpunkte vorbereitet. Die fachliche Bewertung eines Referenzdatensatzes fehlt. EVAL-10 ist offen. Die vorhandenen Grafana-Dashboards zeigen Betriebsdaten und einzelne Aufrufe.**

### EVAL-09 · Referenzdatensatz auswerten

| Regeln | Bereits vorhanden | Fehlt |
|---|---|---|
| R1, R5, R6 · Referenzbelege und Gold-Chunks | Die Vector-API kann über `GET /find` mit einem SQL-`ILIKE`-Muster innerhalb eines Embedding-Sets nach Chunk-IDs suchen. Damit lassen sich geordnete Passagen mit Platzhaltern innerhalb desselben Chunks suchen. `analyze.py --compare-gold` vergleicht eine einzelne Frage per Embedding-Distanz mit einem hinterlegten Text oder einem Chunk bekannter ID. [Vector-API](/D:/Src/RAG/Vector/app.py:136) · [Chunksuche](/D:/Src/RAG/Vector/vector_business.py:195) · [Analyse-CLI](/D:/Src/RAG/analyze.py:38) | Ein Referenzdatensatz mit Soll-Antworten und Belegen, die automatische Zuordnung aller Belege zu eindeutigen Gold-Chunk-IDs je Frage und Set sowie der Ausweis der Belegabdeckung und der Fragen ohne Gold-Chunk. |
| R2 · Varianten und Nachvollziehbarkeit | Retrieve, Rerank und Generate lassen sich unabhängig aufrufen und mit geänderten Parametern wiederholen. Die Set-ID identifiziert die Importvariante. `analyze.py` führt für eine Frage Retrieve und Generate aus. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:104) · [Set-ID-Konzept](/D:/Src/RAG/docs/9-architekturentscheidungen.md:53) | Ein Auswertungslauf über dieselbe Fragensammlung mit verschiedenen Konfigurationen und ein Ergebnis, das den Stand des Referenzdatensatzes, den Stand der Dokumentbasis und die wirksame Konfiguration gemeinsam festhält. Ein Wiederholungsimport kann Chunks unter derselben Set-ID aktualisieren. Die Set-ID allein reicht daher für den historischen Dokumentstand nicht aus. |
| R3, R4, R7 · Qualitätsmetriken | Die Endpunkte liefern geordnete Treffer mit IDs, die erzeugte Antwort und den aus den verwendeten Chunks zusammengesetzten Kontext. Dazu kommen Laufzeiten und Provider-Metriken. [Evaluationsendpunkte](/D:/Src/RAG/rag/app.py:137) · [Kontextbildung](/D:/Src/RAG/rag/generation.py:57) | MRR und Recall@k einschließlich Mittelung, ausgewiesenem `k` und Ausschluss von Fragen ohne Gold-Chunk. Answer Correctness muss sowohl die Soll-Antwort als auch die Belegstützung berücksichtigen. Außerdem fehlt ein gemeinsamer Weg, zusätzliche Metriken zu erheben, zu speichern und später zu vergleichen. |

Für Answer Correctness gibt es eine konkrete Lücke am bestehenden Einstieg. `/evaluate/generate` gibt den zusammengesetzten Chunktext als `context` zurück. Eine benutzerdefinierte Promptvorlage darf `{context}` jedoch weglassen. In diesem Fall enthält die API-Antwort Quellenmaterial, das dem Modell im Prompt gar nicht übergeben wurde. Für R7 ist der tatsächlich übergebene Quellenkontext maßgeblich. [Promptaufbau und Validierung](/D:/Src/RAG/rag/generation.py:12)

### EVAL-10 · Ergebnisse langfristig vergleichen

- **R1 · Speicherung und Abruf fehlen.** Die vorhandenen Logs und Traces helfen bei der Diagnose einzelner Aufrufe. Loki und Tempo sind mit jeweils 168 Stunden Aufbewahrung konfiguriert. Ein dauerhaft abrufbares Versuchsergebnis mit den ursprünglich berechneten Qualitätswerten und ihren Bewertungsgrundlagen ist nicht implementiert. [Loki](/D:/Src/RAG/monitoring/loki.yaml:33) · [Tempo](/D:/Src/RAG/monitoring/tempo.yaml:19)
- **R2 · Die grafische Auswahl und Gegenüberstellung fehlen.** Das vorhandene Panel „Versuchsläufe“ zeigt Abschlussereignisse von RAG-Aufrufen. Es gibt keine Auswahl gespeicherter fachlicher Bewertungen mit Konfiguration, Belegabdeckung und Zahl bewertbarer Fragen. Ebenso fehlt die getrennte Darstellung von beispielsweise Recall@5 und Recall@10. [Dashboard](/D:/Src/RAG/monitoring/dashboards/api-logs.json:58)
- **R3 · Die drei Ergebniszustände fehlen im fachlichen Vergleich.** Ein früherer Lauf ohne Erhebung einer Metrik, ein Lauf ohne bewertbare Fragen und ein gemessener Wert von `0` brauchen jeweils eine eigene Darstellung. [EVAL-10](/D:/Src/RAG/requirements/EVAL-10.md:11)

**Architektonisch** geben ADR 9.6 und die Laufzeitsicht den Anschluss vor. Die RAG-Endpunkte bleiben zustandslos und verwenden dieselben Verarbeitungsschritte wie `/process`. Der Aufrufer steuert die Abfolge und verwaltet Eingaben und Zwischenergebnisse. Die arc42-Dokumentation legt derzeit keinen konkreten Baustein für die langfristige Speicherung und den fachlichen Qualitätsvergleich fest. ADR 9.10 beschreibt Grafana für die Beobachtung von Versuchsreihen anhand von Betriebsdaten. [ADR 9.6](/D:/Src/RAG/docs/9-architekturentscheidungen.md:149) · [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:173) · [ADR 9.10](/D:/Src/RAG/docs/9-architekturentscheidungen.md:305)

**Prüfstand:** Vorhandene Unit- und Podman-Tests decken den Einzelvergleich, die Verkettung der Evaluationsendpunkte und Retrieval-Diagnosen ab. Die fachlichen Abnahmebeispiele EVAL-09-S1 bis S5 und EVAL-10-S1 bis S3 bleiben offen. Für diese Bestandsprüfung habe ich Quelltext, Architektur und vorhandene Tests gelesen. Ich habe keine Tests ausgeführt und keine Dateien geändert. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:106) · [EVAL-09-Prüfnachweis](/D:/Src/RAG/requirements/EVAL-09.md:50) · [EVAL-10-Prüfnachweis](/D:/Src/RAG/requirements/EVAL-10.md:33)

### Vorschlag zum weiteren Vorgehen

> Erarbeite auf Basis der Prüfung einen konkreten Umsetzungsvorschlag für EVAL-09 und EVAL-10. Zeige, was sich wiederverwenden lässt, welche Architekturentscheidungen nötig sind und wie die Abnahme aussieht. Ändere noch nichts.

## Nutzer

betrachte zuerst die bisher erfassten qualitäten in kapitel 1 und  lösunsstrategien in kapitel 4. was muss dort ergänzt werden, um auch eval-09 und eval-10 abzudecken? Mir ist für das Experiment-tracking wichtig, möglichst standard-komponenten einzusetzen, aber auch eine klare trennun von aufgaben vorzunehmen. zum beispiel hat logging via grafana  die aufgabe, neben dem fehler-tracking das zustandekommen einzelner ergebnisse nachvollziehbar zu machen. das ist nicht das selbe wie messreihen und experimente zu verwalten

## Codex (Zwischenmeldung)

Ich lese Kapitel 1 und 4 im Zusammenhang mit EVAL-09 und EVAL-10 und arbeite heraus, welche Qualitätsziele und Zuständigkeiten dort ergänzt werden sollten. Die Dateien bleiben unverändert.

## Codex

Kapitel 1 sollte **die langfristige Nachvollziehbarkeit und Vergleichbarkeit fachlicher Versuchsergebnisse** als Qualitätsziel verankern. Kapitel 4 sollte dafür **fachliche Evaluation, Experiment-Tracking und Betriebsdiagnose** als drei Zuständigkeiten beschreiben. Grafana bleibt das Werkzeug, mit dem sich das Zustandekommen einzelner Ergebnisse und Fehler anhand von Logs und Traces untersuchen lässt.

## Kapitel 1 · Einführung und Ziele

- **1.1 Aufgabenstellung.** Zwei Aufgaben ergänzen. Der Experimentator bewertet unterschiedliche RAG-Konfigurationen mit derselben Sammlung von Referenzfragen, Soll-Antworten und Belegen. Er ruft frühere Bewertungen später wieder ab und wählt aus, welche Experimente er grafisch vergleicht.
- **1.2 Qualitätsziele.** Ich würde die bestehende Zeile **Erweiterbarkeit** zu **Erweiterbarkeit und Vergleichbarkeit von Experimenten** erweitern. Damit bleibt es bei den vorgesehenen fünf Qualitätszielen. Die bisherige Erweiterbarkeit bleibt erhalten, einschließlich der Möglichkeit, neue Metriken zu ergänzen. Hinzu kommt der Anspruch, dass sich ursprünglich ermittelte Werte auch nach Änderungen am Datenbestand oder am Bewertungsverfahren mit ihren jeweiligen Bewertungsgrundlagen abrufen und einordnen lassen. ERW-02 deckt heute die Zuordnung wirksamer Parameter und die Wiederverwendung von Zwischenergebnissen ab. Für den Langzeitabruf und den grafischen Vergleich braucht Kapitel 10 ein ergänzendes Szenario. [Kapitel 1](/D:/Src/RAG/docs/1-einfuehrung-und-ziele.md:19) · [ERW-02](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:22)
- **1.3 Stakeholder.** Beim Experimentator ergänzen, dass er die Läufe selbst auswählt und anhand der sichtbaren Konfigurationen und Bewertungsgrundlagen beurteilt, welche Schlüsse der Vergleich zulässt. Das Qualitätsziel **Beobachtbarkeit** bleibt auf einzelne Anfragen und deren Diagnose ausgerichtet.

## Kapitel 4 · Lösungsstrategie

Unter **Erweiterbarkeit** würde ich die Aussage präzisieren, dass durch wiederverwendbare Zwischenergebnisse frühere Varianten für Vergleiche verfügbar bleiben. Zwischenergebnisse helfen beim Wiederholen eines Verarbeitungsschritts. Der spätere Vergleich einer abgeschlossenen Bewertung braucht dauerhaft gespeicherte Versuchsergebnisse. Dafür sollte Kapitel 4 die folgenden Zuständigkeiten festhalten. [Kapitel 4](/D:/Src/RAG/docs/4-loesungsstrategie.md:18)

| Zuständigkeit | Strategische Festlegung |
|---|---|
| **Fachliche Evaluation** | Ein Experimentclient orchestriert die vorhandenen zustandslosen RAG-Schritte. Die Evaluation ordnet Referenzbelege den Chunks des verwendeten Sets zu, ermittelt Belegabdeckung und berechnet die Qualitätsmetriken. Sie erfasst je Lauf den Stand von Referenzdatensatz und Dokumentbasis, die wirksame Konfiguration und das verwendete Bewertungsverfahren. Für Answer Correctness zählt der tatsächlich an das Modell übergebene Quellenkontext. |
| **Experiment-Tracking** | Eine möglichst lokal betreibbare Standardkomponente übernimmt Laufverwaltung, dauerhafte Speicherung, Wiederabruf und grafischen Vergleich ausgewählter Experimente. Die Produktauswahl sollte daran hängen, ob sich Bewertungsgrundlagen und ergänzte Metriken je Lauf nachvollziehen lassen, Recall@5 und Recall@10 eigenständig erscheinen und die Darstellung „nicht erhoben“, „nicht bewertbar“ und `0` eindeutig unterscheidet. Die fachliche Berechnung bleibt bei der Evaluation. |
| **Betriebsdiagnose** | Grafana mit Loki und Tempo macht Aufrufketten, Zwischenergebnisse, Laufzeiten, Fehler und Wiederholungen sichtbar. Eine Zuordnung vom Versuch zur Request-ID kann die Fehlersuche für einzelne Fragen unterstützen. Der Wiederabruf der fachlichen Versuchsergebnisse bleibt unabhängig von der Aufbewahrungsdauer der Logs und Traces. |

Für die spätere Auswahl der Standardkomponente würde ich **EVAL-10-S1 bis S3 als konkreten Eignungsnachweis** verwenden. Der entscheidende Ablauf ist, einen früheren und einen aktuellen Lauf aus dem gespeicherten Bestand auszuwählen und ihre ursprünglichen Werte samt Bewertungsgrundlagen wiederzusehen. Dabei müssen unterschiedliche `k` und die drei Ergebniszustände in der Darstellung erhalten bleiben. Das prüft genau den Teil, für den sonst projektspezifische Vergleichslogik nötig würde. [EVAL-10](/D:/Src/RAG/requirements/EVAL-10.md:15)

Ich habe keine Dateien geändert und keine Produktentscheidung getroffen.

### Vorschlag zum weiteren Vorgehen

> Arbeite die vorgeschlagenen Ergänzungen in Kapitel 1 und 4 ein. Halte die Zuständigkeiten für Evaluation, Experiment-Tracking und Betriebsdiagnose klar getrennt und lass die Produktauswahl offen.

## Nutzer

vergleichbarkeit von experimenten ist für mich was ganz anderes als erweiterbarkeit. die ziele sollen sich an iso25010 orientieren, welches qualitätsziel daraus passt für die vergleichbarkeitsziele besser?

## Codex (Zwischenmeldung)

Ich prüfe die Begriffe der ISO/IEC 25010, damit sich das Qualitätsziel präzise zuordnen lässt.

## Codex

Am besten passt **Funktionale Eignung** (*Functional Suitability*) nach ISO/IEC 25010:2023, mit **funktionaler Korrektheit** als Schwerpunkt. Ich würde „Vergleichbarkeit von Experimenten“ in Kapitel 1 als eigenes projektspezifisches Qualitätsziel führen und es diesem ISO-Merkmal zuordnen. [ISO/IEC 25010:2023 – Produktqualitätsmodell](https://www.iteh.eu/catalog/standards/iso/8c5bd63e-9e67-4b55-90e3-8cb2b10a2030/iso-iec-25010-2023)

Innerhalb der funktionalen Eignung lassen sich die Anforderungen präzise zuordnen:

- **Funktionale Korrektheit** betrifft die Berechnung und Darstellung der Werte. Die Metriken folgen ihren definierten Bewertungsregeln, beim Abruf erscheinen die ursprünglich ermittelten Werte, und der Vergleich unterscheidet Recall@5 von Recall@10 sowie `0` von „nicht bewertbar“ und „nicht erhoben“.
- **Funktionale Angemessenheit** betrifft die Aufgabe des Experimentators. Er kann frühere und aktuelle Läufe gezielt auswählen und sieht die Konfiguration, den Datenstand und die Belegabdeckung, die er braucht, um Unterschiede einzuordnen. [ISO/IEC 25010 im arc42-Qualitätsmodell](https://quality.arc42.org/standards/iso-25010)

Für die Zeile in Kapitel 1 würde ich formulieren:

| Qualität | Bedeutung für den Experimentator |
|---|---|
| Vergleichbarkeit von Experimenten (funktionale Eignung) | Der Experimentator kann frühere und aktuelle RAG-Experimente anhand ihrer ursprünglich ermittelten Metrikwerte vergleichen. Die wirksame Konfiguration, der Stand von Referenzdatensatz und Dokumentbasis sowie die Bewertungsgrundlagen bleiben je Lauf nachvollziehbar. Unterschiede in der Metrikdefinition oder Bewertbarkeit sind in der Gegenüberstellung erkennbar. |

Da Kapitel 1 bereits fünf priorisierte Ziele enthält, erfordert die Aufnahme eine Priorisierungsentscheidung. Für das erklärte Projektziel würde ich **Vergleichbarkeit höher als plattformübergreifende Lauffähigkeit** gewichten und sie an deren Stelle in die fünf wichtigsten Qualitätsziele aufnehmen. Die Plattformanforderung kann weiterhin in Kapitel 10 stehen. Ich habe keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Setze das in Kapitel 1, 4 und 10 um. Nimm Vergleichbarkeit als funktionale Eignung statt Kompatibilität in die Top 5 auf. Trenne Evaluation, Experiment-Tracking mit Standardkomponenten und Grafana-Diagnose klar.

## Nutzer

Setze das in Kapitel 1, 4 und 10 um. Nimm Vergleichbarkeit als funktionale Eignung statt Kompatibilität in die Top 5 auf. Trenne Evaluation, Experiment-Tracking mit Standardkomponenten und Grafana-Diagnose klar.

## Codex (Zwischenmeldung)

Ich nehme Vergleichbarkeit als funktionale Eignung in die Top 5 auf und ergänze die Strategie und Prüfszenarien. Die Plattformanforderung bleibt in Kapitel 10 erhalten.

## Codex

**Vergleichbarkeit von Experimenten** ersetzt Kompatibilität in den fünf priorisierten Qualitätszielen und ist der **funktionalen Eignung nach ISO/IEC 25010:2023** zugeordnet. Die Anforderung zum Betrieb auf weiteren Plattformen bleibt als KOM-01 erhalten. [Kapitel 1](/D:/Src/RAG/docs/1-einfuehrung-und-ziele.md:37) · [KOM-01](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:42)

[Kapitel 4](/D:/Src/RAG/docs/4-loesungsstrategie.md:28) legt drei Zuständigkeiten fest:

- **Evaluation** bewertet Referenzfragen und ermittelt Qualitätsmetriken.
- **Experiment-Tracking** verwaltet Läufe, speichert Bewertungen dauerhaft und ermöglicht den grafischen Vergleich mit möglichst lokal betreibbaren Standardkomponenten. Die Produktauswahl bleibt offen.
- **Grafana-Diagnose** macht anhand von Logs und Traces nachvollziehbar, wie einzelne RAG-Ergebnisse zustande kamen und wo Fehler auftraten.

[Kapitel 10](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:32) enthält drei Prüfszenarien für die Referenzbewertung, den späteren Vergleich gespeicherter Läufe und die eindeutige Darstellung von Recall-Grenzen, fehlender Erhebung, fehlender Bewertbarkeit und gemessener null.

Dokumentdiff und Verweise sind geprüft. Die Änderung ist im [Changelog](/D:/Src/RAG/changelog.md:19) erfasst. Laufzeittests waren für diese reine Dokumentationsänderung nicht erforderlich.

### Vorschlag zum weiteren Vorgehen

> Prüfe, welche lokal betreibbaren Standardkomponenten fürs Experiment-Tracking infrage kommen. Vergleiche sie anhand von EVAL-10-S1 bis S3 und zeige, wo Eigenentwicklung nötig wäre. Nimm noch keine Änderungen vor.

## Nutzer

Prüfe, welche lokal betreibbaren Standardkomponenten fürs Experiment-Tracking infrage kommen. Vergleiche sie anhand von EVAL-10-S1 bis S3 und zeige, wo Eigenentwicklung nötig wäre. Nimm noch keine Änderungen vor.

## Codex (Zwischenmeldung)

Ich prüfe lokal betreibbare Tracking-Werkzeuge anhand der drei Abnahmefälle und unterscheide dabei native Funktionen, nötige Konfiguration und Eigenentwicklung. Ich ändere keine Dateien.

## Codex

**MLflow ist der beste erste Kandidat.** Es bringt lokale Speicherung, Laufverwaltung und eine Vergleichsoberfläche mit und kann die vom RAG-Experimentclient berechneten Kennzahlen direkt übernehmen. **Der entscheidende offene Punkt ist EVAL-10-S3:** Für keines der geprüften Werkzeuge konnte ich anhand der Dokumentation belegen, dass die Standardansicht „nicht erhoben“, „nicht bewertbar“ und gemessene `0` je Lauf und Metrik eindeutig darstellt. [MLflow Tracking](https://mlflow.org/docs/latest/tracking/index.html) · [EVAL-10](/D:/Src/RAG/requirements/EVAL-10.md:15)

## Vergleich anhand der Abnahmefälle

| Komponente und lokaler Betrieb | S1 · Frühere und aktuelle Läufe auswählen | S2 · Bewertungsgrundlagen und Recall@k | S3 · Fehlende Bewertung und Nullwert |
|---|---|---|---|
| **MLflow** · Tracking-Server mit SQLite und lokalem Artefaktspeicher. [Betrieb](https://mlflow.org/docs/latest/self-hosting) · [Tracking](https://mlflow.org/docs/latest/tracking/index.html) | Laufdaten, frei benannte Kennzahlen, Parameter und Artefakte sind Standard. Ausgewählte Läufe lassen sich vergleichen. Offen bleibt die ausdrückliche Kennzeichnung einer später hinzugekommenen Metrik beim älteren Lauf. | `Recall@5` und `Recall@10` lassen sich als getrennte Metrikschlüssel speichern. Dokumentstand, Referenzstand, Set, Belegabdeckung und Zahl bewertbarer Fragen muss der Client liefern und als sichtbare Parameter oder Kennzahlen ablegen. | Numerische Werte lassen sich direkt speichern. Die Bedeutung eines fehlenden Werts muss der Client zusätzlich liefern. Zu prüfen ist, ob der Standardvergleich diese Statusangabe beim zugehörigen Wert zeigt. |
| **ClearML** · Selbst gehosteter Server mit Elasticsearch, MongoDB und Redis. [Betrieb](https://clear.ml/docs/latest/docs/deploying_clearml/clearml_server_config/) · [Laufvergleich](https://clear.ml/docs/latest/docs/webapp/webapp_exp_comparing/) | Die Weboberfläche vergleicht ausgewählte Tasks, Parameter, Artefakte und Kennzahlen. Sie kann skalare Werte als Diagramme darstellen. Der explizite Zustand einer beim älteren Task fehlenden Zusatzmetrik ist offen. | Getrennte skalare Kennzahlen und Konfigurationsfelder bilden die Grundlagen ab. Für ausgewählte Diagramme können weitere Parameter und Kennzahlen im Tooltip eingeblendet werden. | Statusfelder müssten zusätzlich zu den Skalaren abgelegt werden. Eine eindeutige Darstellung direkt bei jeder Kennzahl ist offen. Für die dokumentierten Vergleichsfunktionen fällt mehr lokaler Betriebsaufwand an als bei MLflow mit SQLite. |
| **Aim** · Lokales Repository mit Weboberfläche. [Lokaler Betrieb und SDK](https://aimstack.readthedocs.io/_/downloads/en/latest/pdf/) · [Metrics Explorer](https://github.com/aimhubio/aim/blob/main/docs/source/ui/pages/explorers.md) | Der Explorer kann Läufe und Metriken filtern und grafisch vergleichen. Zu prüfen ist, wie gut sich einzelne Endwerte ausgewählter Läufe zusammen mit deren Parametern darstellen lassen. Die dokumentierte Ansicht ist auf Metrikreihen ausgerichtet. | Getrennte Metriknamen und Laufparameter sind möglich. Ob die Belegabdeckung und die Zahl bewertbarer Fragen im konkreten Vergleich gut sichtbar sind, braucht einen UI-Test. | Auch hier braucht jeder fehlende Wert einen eigenen fachlichen Status. Für eine gemeinsame Darstellung von Status und Messwert gibt es in den geprüften Unterlagen keinen Nachweis. |
| **Opik** · Lokaler Compose-Stack mit Datensatzversionierung und Experimentvergleich. [Betrieb](https://www.comet.com/docs/opik/self-host/local_deployment/) · [Datensätze](https://www.comet.com/docs/opik/evaluation/advanced/manage_datasets) · [Vergleich](https://www.comet.com/docs/opik/tracing/dashboards/dashboards) | Vergleich ausgewählter Experimente, grafische Kennzahlen und ein Bezug zur Datensatzversion sind vorhanden. Bereits berechnete Ergebnisse können importiert werden. Der dokumentierte Import verknüpft Ergebnisse mit Datensatzeinträgen. [Import](https://www.comet.com/docs/opik/evaluation/advanced/log_experiments_with_rest_api) | Recall je `k` kann über getrennte Namen abgebildet werden. Opik kennt die Referenzdatensatzversion. Dokumentstand, Chunk-Zuschnitt, Belegabdeckung und Zahl bewertbarer Fragen bleiben Projektdaten. Zu prüfen ist, ob die Vergleichsgrafik die vom Client berechneten **Laufaggregate** unverändert zeigt. | Die explizite Darstellung beider Fehlzustände ist offen. Der native Vergleich ist außerdem an denselben Datensatz beziehungsweise dieselbe Test-Suite gebunden. Die vorliegenden Abnahmebeispiele passen dazu. [Auswahlregeln](https://www.comet.com/docs/opik/changelog/) |

## Wo Eigenentwicklung nötig ist

1. **Evaluation und Übergabe an den Tracker.** Der Experimentclient berechnet Gold-Chunks, Belegabdeckung, MRR, Recall@k und Answer Correctness nach EVAL-09. Ein Adapter übergibt den abgeschlossenen Lauf mitsamt wirksamer Konfiguration, Datenständen und Bewertungsgrundlagen. Die Berechnung und die Bedeutung der Ergebnisse bleiben dadurch beim Experimentclient. [EVAL-09](/D:/Src/RAG/requirements/EVAL-09.md) · [Lösungsstrategie](/D:/Src/RAG/docs/4-loesungsstrategie.md:28)
2. **Metrikstatus festhalten.** Pro Lauf und Kennzahl braucht es einen expliziten Status und bei einer Messung den numerischen Wert, einschließlich `0`. Bei einer neu eingeführten Kennzahl muss auch für ältere Läufe erkennbar sein, dass sie damals nicht erhoben wurde. Ein leerer Diagrammpunkt allein erfüllt die Abnahme nicht. [EVAL-10-R3](/D:/Src/RAG/requirements/EVAL-10.md:13)
3. **Vergleichsansicht nur bei Bedarf ergänzen.** Wenn die Standardoberfläche Zahlen und Status im selben Vergleich eindeutig zuordnet, genügt der Adapter. Falls sie die Statusangaben nur in separaten Laufdetails zeigt, bleibt eine gezielte Erweiterung der Vergleichsansicht. Speicherung, Laufverwaltung und Abruf können weiterhin beim Tracker liegen. Grafana bleibt für die Diagnose einzelner RAG-Aufrufe zuständig. [Lösungsstrategie](/D:/Src/RAG/docs/4-loesungsstrategie.md:28)

Für einen späteren **MLflow-Eignungstest** würde ich zuerst vorbereitete Läufe ohne Modellaufrufe verwenden. Damit lassen sich Auswahl nach Neustart, unveränderte gespeicherte Werte, Recall@5 und Recall@10 sowie alle drei Statusfälle prüfen. Der Ausschlag für die Auswahl ist, ob die Standardoberfläche die Statusfälle **in derselben Vergleichsansicht** verständlich zeigt. ClearML ist die nächste Option, wenn dessen Vergleichsansicht diese Lücke mit Konfiguration schließt. Opik ist besonders interessant, falls zusätzlich die Versionierung des Referenzdatensatzes und die Auswertung auf Fragenebene im Tracking-Werkzeug liegen sollen.

Die Bewertung beruht auf der Projektdokumentation und den Herstellerdokumentationen. Ich habe keinen Stack unter Podman gestartet, die Oberflächen nicht praktisch abgenommen und keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Mach den MLflow-Eignungstest lokal mit vorbereiteten Läufen für EVAL-10-S1 bis S3. Prüfe besonders, ob die Standardansicht „nicht erhoben“, „nicht bewertbar“ und 0 eindeutig unterscheidet. Nimm noch keine Änderungen am Projekt vor.

## Nutzer

Mach den MLflow-Eignungstest lokal mit vorbereiteten Läufen für EVAL-10-S1 bis S3. Prüfe besonders, ob die Standardansicht „nicht erhoben“, „nicht bewertbar“ und 0 eindeutig unterscheidet. Nimm noch keine Änderungen am Projekt vor.

## Codex (Zwischenmeldung)

Ich prüfe, welche lokalen Werkzeuge verfügbar sind, und setze den Test mit einer separaten MLflow-Datenbank und vorbereiteten Läufen auf. Das Projekt bleibt unverändert.

## Codex (Zwischenmeldung)

Die Testdaten sind vorbereitet. Ich prüfe sowohl fehlende Metrikwerte ohne Zusatzangabe als auch explizite Statusfelder, damit sichtbar wird, was die unveränderte MLflow-Oberfläche darstellen kann.

## Codex

**MLflow 3.19.0 unterscheidet in der Standard-Metriktabelle einen gemessenen Wert von `0` von einem fehlenden Wert. „Nicht erhoben“ und „nicht bewertbar“ erscheinen dort beide als `NaN`.** Mit einem expliziten Statusparameter pro Metrik sind alle drei Fälle auf derselben Standard-Vergleichsseite eindeutig sichtbar. Der Statustext steht dabei im Abschnitt **Parameters**, der Messwert im Abschnitt **Metrics**.

Ich habe die vorbereiteten Läufe in einer separaten SQLite-Datenbank gespeichert und anschließend im lokalen MLflow-Server über **Model training → Runs → Compare** in Chrome ausgewählt.

| Abnahmefall | Beobachtung |
|---|---|
| **S1 · Frühere und aktuelle Läufe** | Der Vergleich zeigte genau die zwei ausgewählten Läufe mit ihren gespeicherten Werten und Suchkonfigurationen. Der dritte Lauf blieb außen vor. Die Zusatzmetrik erschien als `NaN` beim früheren Lauf und `0.9` beim aktuellen Lauf. Mit `Additional_status` war beim früheren Lauf zusätzlich „nicht erhoben“ sichtbar. |
| **S2 · Unterschiedliches k und unterschiedliche Belegabdeckung** | MRR war gemeinsam grafisch sichtbar. `Recall k5` und `Recall k10` erschienen als getrennte Kennzahlen. Chunk-Größe, Belegabdeckung und die 100 beziehungsweise 60 bewertbaren Fragen waren den Läufen zugeordnet. MLflow lehnte `Recall@5` als Metrikschlüssel ab. Für den Test habe ich deshalb `Recall k5` und `Recall k10` verwendet. |
| **S3 · Nicht bewertbar und gemessene Null** | Die MRR-Zeile zeigte `NaN` für den Lauf ohne Gold-Chunks und `0` für den bewertbaren Lauf ohne Treffer. Im direkten Dreiervergleich mit `MRR_status` zeigte der Parameterabschnitt „nicht erhoben“, „nicht bewertbar“ und „gemessen“. Die Metrikzeile darunter zeigte `NaN`, `NaN` und `0`. |

**Folgerung für die Integration:** Ein Adapter muss den fachlichen Status je Lauf und Metrik explizit übergeben, gerade auch für Zusatzmetriken, die in älteren Läufen noch nicht erhoben wurden. Wenn der getrennte Ausweis in **Parameters** und **Metrics** genügt, ist dafür keine eigene Vergleichsoberfläche nötig. Soll der Statustext direkt in der Metrikzelle anstelle von `NaN` erscheinen, bleibt diese Darstellung mit der getesteten Standardansicht offen.

[Browsernachweis für die drei Zustände](C:/Users/wnieb/AppData/Local/Temp/rag-mlflow-d317ace677304aa3973f3cdc942c2132/statuses.png) · [Nachweis für S1 mit Statusparameter](C:/Users/wnieb/AppData/Local/Temp/rag-mlflow-d317ace677304aa3973f3cdc942c2132/s1-status.png) · [Nachweis für S2](C:/Users/wnieb/AppData/Local/Temp/rag-mlflow-d317ace677304aa3973f3cdc942c2132/s2.png)

Der Test verwendete vorbereitete Werte. Er prüfte den Abruf und die Darstellung, nicht die Berechnung nach EVAL-09. Der Testserver wurde beendet. Projektdateien und bestehende Datenbestände wurden nicht verändert.

### Vorschlag zum weiteren Vorgehen

> Halte den Eignungstest im Changelog fest und dokumentiere MLflow mit expliziten Statusparametern als Architekturentscheidung. Die getrennte Anzeige auf derselben Vergleichsseite reicht mir. Noch nichts implementieren.

## Nutzer

Halte den Eignungstest im Changelog fest und dokumentiere MLflow mit expliziten Statusparametern als Architekturentscheidung. Die getrennte Anzeige auf derselben Vergleichsseite reicht mir. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich dokumentiere MLflow mit expliziten Statusparametern als Architekturentscheidung und halte den lokalen Eignungstest im Changelog fest. Die Umsetzung bleibt offen.

## Codex

Der lokale Eignungstest mit MLflow 3.19.0 ist für EVAL-10-S1 bis S3 im [Changelog](/D:/Src/RAG/changelog.md:21) dokumentiert.

[ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:343) legt MLflow für das lokale Experiment-Tracking fest. Je Lauf und Kennzahl wird ein expliziter Statusparameter geführt. Die Standard-Vergleichsseite zeigt „nicht erhoben“, „nicht bewertbar“ oder „gemessen“ unter **Parameters** und den numerischen Wert einschließlich `0` unter **Metrics**. Diese getrennte Anzeige auf derselben Seite erfüllt die vereinbarte Anforderung.

Die [Lösungsstrategie](/D:/Src/RAG/docs/4-loesungsstrategie.md:28) verweist auf die Entscheidung und ordnet Grafana weiterhin der Betriebsdiagnose zu. Der Dokumentdiff wurde geprüft. Die Änderungen betreffen ausschließlich die Dokumentation, daher habe ich den Laufzeittest nicht wiederholt.

### Vorschlag zum weiteren Vorgehen

> Konkretisiere als Nächstes in Kapitel 5 und 6, wie der Experimentclient die Evaluation ausführt und Ergebnisse samt Statusparametern an MLflow übergibt. Noch nichts implementieren.

## Nutzer

Konkretisiere als Nächstes in Kapitel 5 und 6, wie der Experimentclient die Evaluation ausführt und Ergebnisse samt Statusparametern an MLflow übergibt. Noch nichts implementieren. das bestehende analyze.py ist nicht geeignet um daraus einen experiment-client zu machen, lass uns ein neues cli dafür entwickeln. ich sehe einen speziellen punkt, der eventuell separat zu betrachten ist: die für die metriken benötigten chunk-ids müssen noch je embedding-set ermittelt werden, das sollte aus laufzeitgründen nicht bei jedem lauf neu geschehen, sondern pro embedding-set nur einmal oder zumindest nur auf anforderung. Die gold-fragen und antworten liegen im moment in mehreren  dateien im json-format vor, mit listen von frage-elementten der form   {
    "kapitel": "Kapitel I. Einleitung",
    "frage": "Wie beeinflusste die geographische Beschaffenheit des Mittelmeerraums die Herausbildung der frühen Hochkulturen der Alten Welt?",
    "antwort": "Das Mittelmeer verband als großes Binnenmeer Afrika, Asien und Europa und schuf durch Küstenformen und Inseln einen gemeinsamen Kulturraum. So konnten verschiedene Völker trotz unterschiedlicher Herkunft historisch ein Ganzes bilden.",
    "beleg": [
      "Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an",
      "die drei Teile der Alten Welt scheidet und verbindet"
    ]
  },

## Codex (Zwischenmeldung)

Ich prüfe die Baustein- und Laufzeitsicht und beschreibe dort das neue CLI, die separat angestoßene Gold-Chunk-Zuordnung und die Übergabe an MLflow. Die Änderung bleibt auf die Dokumentation beschränkt.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:207) beschreibt ein **eigenständiges Experiment-CLI**. Es liest eine oder mehrere vorhandene JSON-Fragenlisten mit `kapitel`, `frage`, `antwort` und `beleg`. `analyze.py` bleibt das Werkzeug für die Diagnose einzelner Fragen.

[Kapitel 6](/D:/Src/RAG/docs/6-laufzeitsicht.md:309) beschreibt zwei getrennt aufrufbare Abläufe:

- **Gold-Chunks vorbereiten.** Das CLI ermittelt auf Anforderung die Treffer je Beleg und die eindeutigen Gold-Chunk-IDs je Frage. Die Zuordnung gilt für den konkreten Referenzstand, das Embedding-Set und dessen Chunkbestand. Mehrere Versuchsläufe verwenden dieselbe Zuordnung ohne erneute Belegsuche. Ein geänderter Chunkbestand macht sie auch bei gleicher Set-ID ungültig.
- **Experiment bewerten und veröffentlichen.** Das CLI verwendet die RAG-Evaluationsendpunkte, berechnet die Kennzahlen und übergibt die wirksame Konfiguration, Bewertungsgrundlagen, Messwerte und expliziten Statusparameter an MLflow. Für Answer Correctness zählt der Quellenkontext, der dem Modell tatsächlich übergeben wurde.

Ein Abnahmebeispiel deckt die Wiederverwendung über zwei Konfigurationen, die Ablehnung einer veralteten Zuordnung und die Unterscheidung zwischen gemessener Null und „nicht bewertbar“ ab. CLI-Kommandonamen, Speicherformat und die technische Erkennung des Chunkbestands sind noch offen.

Der Dokumentdiff und die Verweise wurden geprüft. Die Änderung steht im [Changelog](/D:/Src/RAG/changelog.md:21). Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie wir die Gold-Chunk-Zuordnung speichern und Änderungen am Chunkbestand bei gleicher Embedding-Set-ID zuverlässig erkennen. Vergleiche die Optionen am bestehenden Importablauf. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie wir die Gold-Chunk-Zuordnung speichern. Änderungen am chunkbestand bei gleicher Embedding-Set-ID müssen nicht automatisch erkannt werden, das liegt in der Verantwortung des experimentators. Vergleiche die Optionen am bestehenden Importablauf. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe, welche Artefakte der Import bereits erzeugt und wie er Wiederholungsimporte behandelt. Daran vergleiche ich die Speicheroptionen für die Gold-Chunk-Zuordnung.

## Codex

Ich empfehle **eine eigenständige, versionierte JSON-Datei je Gold-Chunk-Zuordnung**, die der Experimentator einmal auf Anforderung erzeugt und bei Bewertungen ausdrücklich auswählt. Sie gilt für einen Referenzstand, ein Embedding-Set und den vom Experimentator angegebenen Dokumentstand. Mehrere Retrieval- oder Reranking-Varianten können dieselbe Datei verwenden.

Das entspricht dem bestehenden Importablauf: `chunks.json` und `enriched.json` sind versionierte Zwischenartefakte, die der Anwender zur Wiederverwendung explizit auswählt. Beim Wiederholungsimport können dieselben Chunk-IDs neue Texte erhalten. Nach erfolgreichem Schreiben entfernt der Import überzählige Chunks. Deshalb sollte die Gold-Zuordnung nach einem vollständig abgeschlossenen Import gegen den Bestand der Vector-API ermittelt werden. Ein einzelnes Importartefakt beschreibt die Verarbeitung eines Dokuments und belegt für sich allein keinen vollständigen Set-Bestand. [Importkonzept](/D:/Src/RAG/docs/8-4-importkonzept.md:149) · [Importablauf](/D:/Src/RAG/Ingest/pipeline.py:303)

| Speicheroption | Bewertung am bestehenden Importablauf |
|---|---|
| **Eigenständiges JSON-Artefakt** | Passt zur expliziten Wiederverwendung der Importartefakte. Kann mehrere Referenzdateien und den gesamten relevanten Set-Bestand abdecken. Der Experimentator muss die Datei beim Lauf auswählen und nach einer Bestandsänderung bei Bedarf eine neue erzeugen. |
| **Eintrag in `chunks.json` oder `enriched.json`** | Hält die Zuordnung nahe am jeweiligen Dokument. Bei einem Set mit mehreren Dokumenten müsste der Client Zuordnungen über mehrere Importartefakte zusammenführen. Änderungen am Referenzdatensatz würden zudem eine Auswertungsschicht in den Importartefakten nachziehen. |
| **Tabelle im Vektorspeicher** | Bietet zentrale Abfrage über Set und Referenzstand. Dafür wären Datenbankschema, API und Regeln für die Lebensdauer der Zuordnungen nötig. Der bestehende Import schreibt und bereinigt Chunks je Dokument und Set. Aus diesem Ablauf ergibt sich kein Vorteil für die gewünschte manuelle Freigabe der Zuordnung. |
| **MLflow-Artefakt** | Eignet sich zur Archivierung einer vom Lauf verwendeten Zuordnung. Als primärer Speicher müsste das CLI eine bereits vor dem Lauf benötigte Eingabe aus MLflow auswählen. Sinnvoller ist ein lokales Eingabeartefakt, dessen Kennung oder Kopie der abgeschlossene Lauf in MLflow festhält. |

**Inhalt der empfohlenen Datei.** Formatversion, Embedding-Set-ID, angegebener Dokumentstand, Identität der ausgewählten Referenzdateien und Erstellungszeit. Pro Frage sollte die Datei die zugeordneten Chunk-IDs **je Beleg** und die eindeutigen Gold-Chunk-IDs **je Frage** enthalten. Die Belegtreffer sind nötig, weil zwei Belege im selben Chunk die Belegabdeckung zweimal erhöhen können, während dessen ID für die Retrieval-Metriken einmal zählt. [EVAL-09](/D:/Src/RAG/requirements/EVAL-09.md:13)

**Verantwortung nach einem Wiederholungsimport.** Das CLI prüft Format, Referenzstand und Embedding-Set-ID der ausgewählten Datei. Ob die Zuordnung weiterhin zum aktuellen Chunkbestand desselben Sets passt, beurteilt der Experimentator. Hat sich etwa der Text von `pg3060-12` geändert, kann die Set-ID samt Chunk-ID gleich bleiben. Der Experimentator stößt nach Abschluss des Imports eine neue Zuordnung an und wählt sie für weitere Läufe aus. Frühere MLflow-Läufe behalten ihren Bezug zur damals verwendeten Zuordnung.

Damit ist die automatische Ablehnung eines geänderten Chunkbestands unter derselben Set-ID aus dem bisherigen Abnahmebeispiel in Kapitel 6 zu streichen. Dort sollte stattdessen der Ablauf mit **expliziter Neuzuordnung und Auswahl** geprüft werden. [Bisheriges Abnahmebeispiel](/D:/Src/RAG/docs/6-laufzeitsicht.md:328)

Ich habe keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das separate versionierte JSON-Artefakt in Kapitel 5 und 6. Passe das Abnahmebeispiel an: Der Experimentator stößt nach einer Bestandsänderung die Neuzuordnung an und wählt sie explizit aus. Noch nichts implementieren.

## Nutzer

Dokumentiere das separate versionierte JSON-Artefakt in kapitel 9 als ADR und ergänze gegebenenfalls Kapitel 5 und 6. Passe das Abnahmebeispiel an: Der Experimentator stößt nach einer Bestandsänderung die Neuzuordnung an und wählt sie explizit aus. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich dokumentiere das versionierte JSON-Artefakt als ADR und passe Kapitel 5 und 6 auf die manuell angestoßene Neuzuordnung und explizite Auswahl an. Es bleibt bei Dokumentationsänderungen.

## Codex

[ADR 9.13](/D:/Src/RAG/docs/9-architekturentscheidungen.md:373) legt die Gold-Chunk-Zuordnung als **separates, versioniertes JSON-Artefakt** fest. Es hält Referenzstand, Embedding-Set-ID, angegebenen Dokumentstand und die Treffer je Beleg und Frage fest.

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:207) und [Kapitel 6](/D:/Src/RAG/docs/6-laufzeitsicht.md:309) beschreiben die explizite Auswahl des Artefakts. Die Verantwortung für seine Übereinstimmung mit dem aktuellen Chunkbestand liegt beim Experimentator. Im angepassten Abnahmebeispiel stößt er nach einem Wiederholungsimport unter derselben Set-ID die Neuzuordnung an und wählt das neue Artefakt aus. Frühere MLflow-Läufe behalten ihren Bezug zur ursprünglichen Zuordnung.

Der Dokumentdiff und die Verweise wurden geprüft. Die Änderung ist im [Changelog](/D:/Src/RAG/changelog.md:21) festgehalten. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Konkretisiere als Nächstes die CLI-Aufrufe für Vorbereitung und Bewertung sowie das JSON-Schema der Gold-Chunk-Zuordnung. Zeig den Ablauf an einem konkreten Beispiel. Noch nichts implementieren.

## Nutzer

Kapitel 6.4 soll wie die anderen Abschnitte in Kapitel 6 Laufzeitdiagramme zeigen

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 6.4 zwei Mermaid-Sequenzdiagramme für die Vorbereitung der Gold-Chunk-Zuordnung und den Bewertungsdurchlauf mit MLflow.

## Codex

Kapitel 6.4 enthält jetzt zwei Mermaid-Sequenzdiagramme:

- [Gold-Chunk-Zuordnung vorbereiten](/D:/Src/RAG/docs/6-laufzeitsicht.md:311) zeigt die Belegsuche über die Vector-API und das Speichern des versionierten JSON-Artefakts.
- [Bewertung ausführen und Lauf veröffentlichen](/D:/Src/RAG/docs/6-laufzeitsicht.md:342) zeigt die Prüfung des ausgewählten Artefakts, die RAG-Aufrufe mit optionalem Reranking und die Übergabe von Messwerten und Statusparametern an MLflow.

Die Diagramme wurden mit dem beschriebenen Ablauf abgeglichen. Der Git-Diff-Check war erfolgreich. [Changelog](/D:/Src/RAG/changelog.md:21)

### Vorschlag zum weiteren Vorgehen

> Konkretisiere als Nächstes die CLI-Aufrufe und das JSON-Format für die Gold-Chunk-Zuordnung. Zeige je ein Beispiel für die Vorbereitung und einen Bewertungslauf mit explizit gewähltem Artefakt. Noch nichts implementieren.

## Nutzer

das abnahmebeispiel gehört nicht in die laufzeitsicht. so wie das aktuell formuliert ist sind das qualitätsszenarien für kapitel 10

## Codex (Zwischenmeldung)

Ich überführe das Abnahmebeispiel aus Kapitel 6.4 in prüfbare Qualitätsszenarien in Kapitel 10. Die Laufzeitdiagramme und die Beschreibung des Soll-Ablaufs bleiben in Kapitel 6.4.

## Codex

Das Abnahmebeispiel steht jetzt als zwei prüfbare Qualitätsszenarien in Kapitel 10:

- [FUE-04 – Gold-Chunk-Zuordnung wiederverwenden](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:41) prüft Belegabdeckung, Metrikwerte und die Wiederverwendung des Artefakts ohne erneute Belegsuche.
- [FUE-05 – Gold-Chunks nach Wiederholungsimport neu zuordnen](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:42) prüft die explizite Neuzuordnung und Auswahl sowie den Vergleich mit früheren Läufen in MLflow.

[Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:309) enthält die Laufzeitdiagramme und verweist auf beide Szenarien. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Konkretisiere als Nächstes die Bedienung des neuen CLI und das Schema des JSON-Artefakts. Zeige den Ablauf von der Gold-Chunk-Vorbereitung bis zum MLflow-Lauf anhand eines Beispiels. Noch nichts implementieren.

## Nutzer

Konkretisiere als Nächstes die Bedienung des neuen CLI und das Schema des JSON-Artefakts. Zeige den Ablauf von der Gold-Chunk-Vorbereitung bis zum MLflow-Lauf anhand eines Beispiels. Noch nichts implementieren.

## Codex

Ich schlage zwei CLI-Kommandos vor: **`prepare-gold`** erzeugt die Gold-Chunk-Zuordnung, **`run`** bewertet eine Versuchskonfiguration mit einem ausdrücklich ausgewählten Artefakt. Die folgenden Befehle und Feldnamen sind ein Entwurf für die Bedienung.

## 1. Gold-Chunks vorbereiten

```powershell
python -m experiment_client prepare-gold `
  --reference references/kapitel-01.json `
  --reference references/kapitel-02.json `
  --embedding-set-id rom-chunks-1000 `
  --document-version mommsen-2026-12-22-a `
  --output artifacts/evaluation/rom-chunks-1000-a.gold.json
```

`--reference` ist wiederholbar. Der Client behandelt die angegebenen JSON-Listen gemeinsam als einen Referenzdatensatz und prüft die Felder `kapitel`, `frage`, `antwort` und `beleg`. Er sucht jeden Beleg im gewählten Embedding-Set. `...` steht für ausgelassenen Text zwischen festen Passagen. Für einen Treffer müssen alle Passagen in derselben Reihenfolge im selben Chunk vorkommen.

`--document-version` ist die vom Experimentator vergebene Kennung des vollständig importierten Dokumentstands. Nach einem geänderten Import unter derselben Set-ID vergibt er einen neuen Dokumentstand, startet `prepare-gold` erneut und wählt für weitere Läufe die neue Datei. Ein vorhandener Ausgabepfad führt zu einem Fehler. Das neue Artefakt wird erst nach erfolgreicher Vorbereitung bereitgestellt.

## 2. Schema des versionierten JSON-Artefakts

Beispiel mit zwei Fragen und drei Belegen. Zwei Belege der ersten Frage treffen denselben Chunk. Die zweite Frage hat keinen Gold-Chunk.

```json
{
  "format_version": 1,
  "created_at": "2026-12-22T10:30:00Z",
  "embedding_set_id": "rom-chunks-1000",
  "document_version": "mommsen-2026-12-22-a",
  "references": [
    {
      "file": "kapitel-01.json",
      "sha256": "<64 Hexzeichen des Dateiinhalts>"
    },
    {
      "file": "kapitel-02.json",
      "sha256": "<64 Hexzeichen des Dateiinhalts>"
    }
  ],
  "questions": [
    {
      "reference_index": 0,
      "question_index": 0,
      "evidence_matches": [
        { "evidence_index": 0, "chunk_ids": ["pg3060-12"] },
        { "evidence_index": 1, "chunk_ids": ["pg3060-12"] }
      ],
      "gold_chunk_ids": ["pg3060-12"]
    },
    {
      "reference_index": 1,
      "question_index": 0,
      "evidence_matches": [
        { "evidence_index": 0, "chunk_ids": [] }
      ],
      "gold_chunk_ids": []
    }
  ]
}
```

- **Indizes beginnen bei null.** `reference_index` verweist auf `references`, `question_index` auf die Fragenliste der Datei und `evidence_index` auf deren `beleg`-Liste. `run` prüft die Referenzdateien in der angegebenen Reihenfolge anhand ihrer Digests. Kopien an einem anderen Pfad bleiben damit verwendbar. Änderungen am Dateiinhalt erfordern eine neue Vorbereitung.
- **Leere Trefferlisten werden gespeichert.** So lassen sich fehlende Belegtreffer von einem unvollständigen Artefakt unterscheiden. Der Client prüft, dass jede Frage und jeder Beleg genau einmal erfasst ist und `gold_chunk_ids` der eindeutigen Vereinigung der Belegtreffer entspricht.
- **Die Belegabdeckung wird abgeleitet.** Im Beispiel sind zwei von drei Belegen abgedeckt und eine von zwei Fragen für MRR und Recall bewertbar. Frage, Soll-Antwort und Belegtexte bleiben in den Referenzdateien. Der Digest prüft deren Stand. Die Zuordnung zum aktuellen Chunkbestand verantwortet der Experimentator.

## 3. Bewertung ausführen und in MLflow ansehen

```powershell
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'

python -m experiment_client run `
  --reference references/kapitel-01.json `
  --reference references/kapitel-02.json `
  --gold artifacts/evaluation/rom-chunks-1000-a.gold.json `
  --config evaluation/configs/rom-cosine.json `
  --experiment rom-retrieval `
  --run-name cosine-k1
```

Die Versuchskonfiguration enthält die Embedding-Set-ID, Suchmetrik, Treffergrenze, optionale Reranking-Einstellungen, Antwortmodell und Bewertungseinstellungen einschließlich Recall-`k` und der für die Retrieval-Metriken verwendeten Rangliste. `run` prüft die Set-ID gegen das Artefakt und verwendet dessen Gold-Chunk-IDs ohne erneute Belegsuche. Die RAG-Aufrufe und die fachliche Bewertung folgen dem Ablauf aus [Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:309).

Angenommen, die bewertete Rangliste liefert für die erste Frage einen anderen Chunk auf Rang 1 und `pg3060-12` auf Rang 2. Dann speichert der Client für diesen Lauf:

| In MLflow | Beispiel |
|---|---|
| **Metrics** | `MRR = 0.5`, `Recall k1 = 0`, `Answer Correctness = 0.8` als beispielhafter Wert der Antwortbewertung |
| **Parameters** | `MRR_status = gemessen`, `Recall k1_status = gemessen`, `Answer Correctness_status = gemessen` |
| **Bewertungsgrundlagen** | Dokumentstand, Set-ID, Referenzdigests, Belegabdeckung `2/3`, eine für Retrieval bewertbare Frage und die wirksame Konfiguration |
| **Gold-Chunk-Zuordnung** | Eine Kopie des verwendeten JSON-Artefakts beim MLflow-Lauf, damit seine Bewertungsgrundlage später abrufbar bleibt |

Sind nach einer Neuzuordnung alle Fragen ohne Gold-Chunk, speichert der Client für MRR und Recall den Status `nicht bewertbar` und lässt den numerischen Wert aus. Wurde eine Kennzahl für den Lauf gar nicht erhoben, lautet ihr Status `nicht erhoben`. In **Compare** stehen die Statusparameter unter **Parameters** und gemessene Werte einschließlich `0` unter **Metrics**. Das CLI gibt nach bestätigter Übergabe die MLflow-Lauf-ID aus. [ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:343)

Die wesentlichen Entwurfsentscheidungen sind damit die **explizite Artefaktauswahl**, die **Bindung an die exakten Referenzdateien** und die **Kopie beim MLflow-Lauf**. Ich habe keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Übernimm den Entwurf für prepare-gold und run samt JSON-Schema und durchgängigem Beispiel in die Dokumentation. Halte auch die Kopie der Zuordnung beim MLflow-Lauf fest. Noch nichts implementieren.

## Nutzer

warum sollte ich die fragen und antworten weiter separat pflegen, macht es sinn, diese mit in die ausgabe des prepare-runs zu übernehmen? Wird dadurch der eigentliche run nicht einfacher, und weniger anfällig für bedienfehler?

## Codex

Ja. Ich würde **Fragen, Soll-Antworten und Belege in das von `prepare-gold` erzeugte Artefakt übernehmen**. Die ursprünglichen JSON-Dateien bleiben der Ort, an dem du den Referenzdatensatz pflegst. Das vorbereitete Artefakt enthält eine Momentaufnahme davon samt Gold-Chunk-Zuordnung und wird direkt für den Lauf verwendet.

Dadurch entfällt bei `run` die erneute Auswahl der Referenzdateien. Du kannst weder versehentlich einen anderen Fragenstand übergeben noch Dateien vergessen oder in falscher Reihenfolge angeben. Der Client braucht nur das vorbereitete Artefakt und die Versuchskonfiguration:

```powershell
python -m experiment_client run `
  --gold artifacts/evaluation/rom-chunks-1000-a.gold.json `
  --config evaluation/configs/rom-cosine.json `
  --experiment rom-retrieval `
  --run-name cosine-k1
```

Im Artefakt würde ich Treffer direkt beim jeweiligen Beleg speichern. Dadurch entfällt für den Lauf auch die Zuordnung über Belegindizes:

```json
{
  "kapitel": "Kapitel I. Einleitung",
  "frage": "Wie beeinflusste die geographische Beschaffenheit des Mittelmeerraums die Herausbildung der frühen Hochkulturen der Alten Welt?",
  "antwort": "Das Mittelmeer verband als großes Binnenmeer Afrika, Asien und Europa.",
  "belege": [
    {
      "text": "Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an",
      "chunk_ids": ["pg3060-12"]
    },
    {
      "text": "die drei Teile der Alten Welt scheidet und verbindet",
      "chunk_ids": ["pg3060-12"]
    }
  ],
  "gold_chunk_ids": ["pg3060-12"]
}
```

Das Beispiel kürzt die Soll-Antwort. `prepare-gold` würde sie vollständig übernehmen. Dateinamen und Digests der Eingaben können im Artefakt als Herkunftsnachweis erhalten bleiben. Beim Lauf prüft der Client die Formatversion, die interne Konsistenz und die Embedding-Set-ID gegen die Versuchskonfiguration. Die ursprünglichen Referenzdateien muss er dafür nicht öffnen.

Der verbleibende manuelle Schritt ist die **Auswahl des zum aktuellen Chunkbestand passenden Artefakts**. Nach einer Änderung der Fragen, Antworten, Belege oder des Chunkbestands erzeugst du ein neues Artefakt. Eine beim MLflow-Lauf gespeicherte Kopie hält fest, welche Referenzinhalte und Gold-Chunk-IDs tatsächlich in die Bewertung eingingen.

Ich würde den bisherigen CLI-Entwurf entsprechend ändern. Dateien habe ich noch nicht geändert.

### Vorschlag zum weiteren Vorgehen

> Übernimm das so in den CLI-Entwurf und dokumentiere es in ADR 9.13 sowie Kapitel 5 und 6. Das Artefakt enthält Fragen, Soll-Antworten und Belege samt Zuordnung, und run braucht keine separaten Referenzdateien. Noch nichts implementieren.

## Nutzer

wieviel funktionalität wird im experiment-client bei dem konzept tatsächlich noch gemeinsam für prepare und run verwendet?

## Codex

**Wenig. `prepare` und `run` teilen im Wesentlichen den Vertrag für das JSON-Artefakt.** Ihre fachlichen Abläufe sind eigenständig.

| Bereich | `prepare` | `run` |
|---|---|---|
| Eingaben | Liest die ursprünglichen Fragen, Soll-Antworten und Belege. | Liest das vorbereitete Artefakt und die Versuchskonfiguration. |
| Fachliche Arbeit | Sucht Belege über die Vector-API und bildet je Frage die eindeutige Menge der Gold-Chunk-IDs. | Ruft die RAG-Evaluationsendpunkte auf und bewertet Treffer und Antworten anhand der gespeicherten Referenzdaten. |
| Ergebnis | Schreibt das vollständige, versionierte Artefakt. | Übergibt Laufdaten, Metriken und Statusparameter an MLflow. |

**Gemeinsam nutzen würde ich das Artefaktmodell und seine Validierung.** `prepare` validiert vor dem Schreiben, `run` nach dem Lesen. Beide können dieselbe kleine Logik für Belegabdeckung und Zahl bewertbarer Fragen verwenden, wenn `prepare` diese Zahlen bei der Ausgabe meldet und `run` sie an MLflow übergibt. Die Belegsuche selbst wird dadurch beim Lauf nicht wiederholt.

Ich würde deshalb **zwei getrennte Module hinter einer gemeinsamen CLI** vorsehen. So bleibt der Bedienablauf `prepare-gold` → `run` unter einem Einstieg auffindbar, während JSON-Quelldateien und Belegsuche nur im Vorbereitungsmodul liegen und MLflow nur im Bewertungsmodul. Das selbstständige Artefakt ist die Schnittstelle zwischen beiden.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das CLI mit zwei getrennten Modulen für prepare-gold und run und dem selbstständigen JSON-Artefakt als Schnittstelle. Passe Kapitel 5, 6 und ADR 9.13 an und zeige den Ablauf an einem Beispiel. Noch nichts implementieren.

## Nutzer

Dokumentiere das CLI mit zwei getrennten Modulen für prepare-gold und run und dem selbstständigen JSON-Artefakt als Schnittstelle. Passe Kapitel 5, 6 und ADR 9.13 an und zeige den Ablauf an einem Beispiel. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich dokumentiere die beiden CLI-Module und das selbstständige JSON-Artefakt als ihre Schnittstelle. Kapitel 6 erhält ein Beispiel vom Aufruf von `prepare-gold` bis zum gespeicherten MLflow-Lauf.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:207) und [ADR 9.13](/D:/Src/RAG/docs/9-architekturentscheidungen.md:373) beschreiben zwei getrennte Module unter einem CLI:

- **`prepare-gold`** liest die Referenzdateien, ermittelt die Gold-Chunks und schreibt ein selbstständiges, versioniertes JSON-Artefakt mit vollständigen Fragen, Soll-Antworten, Belegen und Chunk-Zuordnungen.
- **`run`** liest das ausgewählte Artefakt und die Versuchskonfiguration. Es führt die Bewertung aus und speichert in MLflow die Kennzahlen, Statusparameter und eine Kopie des verwendeten Artefakts. Die ursprünglichen Referenzdateien werden für den Lauf nicht benötigt.

[Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:386) zeigt den Ablauf mit aktualisierten Sequenzdiagrammen und einem PowerShell-Beispiel bis zum MLflow-Lauf. Der Dokumentdiff wurde geprüft und die Änderung im [Changelog](/D:/Src/RAG/changelog.md:21) festgehalten. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Implementiere als Nächstes nur prepare-gold: Referenzdateien einlesen, Gold-Chunk-IDs über die Vector-API ermitteln und das selbstständige JSON-Artefakt schreiben. run und die MLflow-Anbindung bleiben vorerst offen.

## Nutzer

prüfe die architektur für eval-09 und eval-10 auf vollständigkeit und konsistenz. falls es noch lücken oder implizite annahmen gibt, zeige mir eine liste der offenen punkte

## Codex (Zwischenmeldung)

Ich gleiche EVAL-09 und EVAL-10 mit den Architekturentscheidungen, Bausteinen, Laufzeitabläufen und Qualitätsszenarien ab und sammle offene Entscheidungen sowie Widersprüche.

## Codex

Die Architektur deckt den Hauptablauf von EVAL-09 und EVAL-10 ab: `prepare-gold` erstellt das selbstständige Artefakt, `run` bewertet eine Konfiguration über die RAG-Endpunkte, und MLflow speichert und vergleicht die Läufe. Der lokale MLflow-Test hat gezeigt, dass explizite Statusparameter und numerische Werte auf derselben Vergleichsseite sichtbar sind. Offen sind vor allem die fachliche Semantik der Bewertung und der Umgang mit historischen Läufen. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:207) · [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:309) · [MLflow-Eignungstest](/D:/Src/RAG/changelog.md#mlflow-für-eval-10-lokal-erprobt)

## Offene Punkte vor der Umsetzung

| Punkt | Was noch zu entscheiden oder festzulegen ist |
|---|---|
| **1. Answer Correctness berechnen** · EVAL-09-R3/R7 | Das Soll beschreibt, wann eine Antwort besser abschneiden muss. Offen sind Bewertungsverfahren, Skala, Aggregation über Fragen und Behandlung von Ersatzantworten bei `no_context`. Falls ein Modell bewertet, sind auch dessen Konfiguration und Bewertungsrubrik Teil der Bewertungsgrundlage. Die Fälle S4 und S5 müssen für das gewählte Verfahren nachweisbar sein. [EVAL-09](/D:/Src/RAG/requirements/EVAL-09.md:16) |
| **2. Tatsächlich übergebenen Quellenkontext sichern** · EVAL-09-R7 | `/evaluate/generate` liefert den aus Chunks zusammengesetzten Kontext. Eine benutzerdefinierte Promptvorlage darf `{context}` weglassen. Es ist festzulegen, ob `run` nur Vorlagen zulässt, die den Kontext übergeben, oder ob die API den tatsächlich verwendeten Quellenkontext ausdrücklich ausweist. Kapitel 6 fordert diese Garantie bereits, legt den Mechanismus aber offen. [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:342) · [Promptaufbau](/D:/Src/RAG/rag/generation.py:12) |
| **3. Rangliste und Bewertungsgrenze definieren** · EVAL-09-R3, EVAL-10-R2 | Das Beispiel bewertet die Retrieval-Liste. Für Läufe mit Reranking bleibt offen, ob zusätzlich oder stattdessen die neu geordnete Liste bewertet wird. Wenn beide möglich sind, muss die Listenstufe aus dem Metrikschlüssel oder der Vergleichsdarstellung eindeutig hervorgehen. Auch die Regel für `k` bei einer konfigurierten Treffergrenze unter `k` fehlt. Eine aufgrund des Bestands kurze Trefferliste ist dabei ein eigener Fall. [CLI-Beispiel](/D:/Src/RAG/docs/6-laufzeitsicht.md:386) · [EVAL-10](/D:/Src/RAG/requirements/EVAL-10.md:10) |
| **4. Belegmatching präzisieren** · EVAL-09-R1/R5/R6 | Reihenfolge, vollständiger Treffer im selben Chunk und Deduplizierung sind festgelegt. Offen bleibt, wie Großschreibung, Zeilenumbrüche, Leerraum und ein wörtliches `...` behandelt werden. `GET /find` verwendet `ILIKE` auf dem gespeicherten `chunktext`. Bei angereicherten Chunks enthält dieser auch Keywords. Zu entscheiden ist, ob der Beleg vollständig im ursprünglichen Quelltext liegen muss und ob `/find` Kandidaten liefert oder die fachliche Zuordnung abschließend entscheidet. [Vector-Suche](/D:/Src/RAG/Vector/vector_business.py:195) · [Importkonzept](/D:/Src/RAG/docs/8-4-importkonzept.md:142) |
| **5. Artefakt- und Konfigurationsvertrag abschließen** · EVAL-09-R1/R2/R6 | Kapitel 5 und ADR 9.13 nennen die Inhalte des Artefakts. Für eine prüfbare Schnittstelle fehlen noch Pflichtfelder und Typen, die Identität einer Frage, die Behandlung doppelter Fragen oder Belege und die Regeln für ungültige oder unbekannte Formatversionen. Außerdem ist festzulegen, wie der Ausweis **je Frage** erfolgt. Die Anzahl bewertbarer Fragen im MLflow-Lauf allein deckt den geforderten Ausweis der einzelnen Fragen ohne Gold-Chunk nicht ab. Das gespeicherte Artefakt liefert bereits die nötigen Daten. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:207) · [ADR 9.13](/D:/Src/RAG/docs/9-architekturentscheidungen.md:373) |
| **6. Wirksame Konfiguration zuverlässig erfassen** · EVAL-09-R2 | Die Architektur verlangt die wirksamen Werte. Die RAG-Endpunkte können aber Defaults aus ihrer Umgebung beziehen. Zu klären ist, welche Parameter `run` explizit setzt, welche effektiven Werte der Dienst bestätigt und welche Herkunftsinformationen der Experimentator angibt. Besonders relevant sind Embedding-Modell, Antwortmodell, verwendete Prompts und Reranking-Parameter. Der manuell angegebene Dokumentstand und die Verantwortung für einen stabilen Chunkbestand sind bereits entschieden. [RAG-Schnittstelle](/D:/Src/RAG/docs/5-bausteinsicht.md:119) · [ADR 9.13](/D:/Src/RAG/docs/9-architekturentscheidungen.md:373) |
| **7. Zusatzmetriken für historische Läufe ausweisen** · EVAL-09-R4, EVAL-10-S1/R3 | Der Eignungstest hat den Status `nicht erhoben` mit einem bereits gesetzten Parameter gezeigt. Ein früherer Lauf kann beim Anlegen den Schlüssel einer erst später eingeführten Metrik noch nicht kennen. Es braucht einen festgelegten Weg, den Status nachzutragen oder beim Vergleich abzuleiten. Dazu gehört eine stabile Metrikidentität mit Parametern wie `k` und gegebenenfalls einer Bewertungsverfahrensversion. [ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:343) · [EVAL-10-S1](/D:/Src/RAG/requirements/EVAL-10.md:15) |
| **8. Fehler, Teilpublikation und Wiederholung regeln** · EVAL-09-R3, EVAL-10-R1 | Kapitel 6 unterscheidet technische Fehler von den fachlichen Statuswerten. Offen ist, ob ein Fehler bei einer einzelnen Frage den gesamten Lauf abbricht und wie ein teilweise an MLflow übertragener Lauf sichtbar bleibt. Bei einer Wiederholung muss feststehen, ob derselbe Lauf vervollständigt oder ein neuer angelegt wird. Abgeschlossene Vergleichsergebnisse brauchen einen eindeutig erkennbaren Veröffentlichungszustand. [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:342) |

## Noch fehlende Abstimmung der Architektursichten

- **Kapitel 3 und 7** sollten die Systemgrenze und den Betrieb von MLflow ergänzen. Offen sind die Einordnung des lokal betriebenen Tracking-Dienstes sowie der dauerhafte Speicher für Laufdaten **und** Artefaktkopien. Der Eignungstest nutzte eine temporäre SQLite-Datenbank. Die produktive Ablage und der Wiederabruf nach einem Neustart brauchen eine Festlegung. [Kontextabgrenzung](/D:/Src/RAG/docs/3-kontextabgrenzung.md:16) · [Verteilungssicht](/D:/Src/RAG/docs/7-verteilungssicht.md)
- **Kapitel 8.1** deckt bisher die vorhandenen RAG-Evaluationsendpunkte ab. Für das neue CLI fehlt die Zuordnung der Qualitätsszenarien zu den regulären Einstiegen. Dazu gehören die Artefakterzeugung und Wiederverwendung, die Bewertungsregeln einschließlich S4/S5 und der spätere Abruf eines vom CLI veröffentlichten Laufs in MLflow. Der bisherige Browsernachweis benutzte vorbereitete Läufe und belegt die Darstellung, nicht den durchgängigen Ablauf. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:104) · [Qualitätsszenarien](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md#funktionale-eignung)

Die wichtigsten Entscheidungen für den nächsten Entwurf sind **Answer Correctness samt Kontextgarantie**, **die bewertete Rangliste** und **der Status später eingeführter Metriken bei historischen Läufen**. Diese drei Punkte beeinflussen unmittelbar, ob die gespeicherten Werte fachlich richtig interpretiert und verglichen werden können.

Ich habe die Architektur lesend geprüft. Es wurden keine Dateien geändert und keine Laufzeittests ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Kläre zuerst Answer Correctness: Welche Bewertungsverfahren kommen lokal infrage, wie sichern wir den tatsächlich übergebenen Quellenkontext und wie prüfen wir EVAL-09-S4 und S5? Noch nichts implementieren.

## Nutzer

Kläre zuerst Answer Correctness: Welche Bewertungsverfahren kommen lokal infrage, wie sichern wir den tatsächlich übergebenen Quellenkontext und wie prüfen wir EVAL-09-S4 und S5? Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe den Promptpfad und die beiden Abnahmebeispiele. Danach vergleiche ich lokal ausführbare Bewertungsverfahren und leite ab, wie sich Quellenkontext und erwartete Rangfolge prüfen lassen.

## Codex

Ich empfehle **eine aussagenbasierte Bewertung mit einem lokalen Ollama-Modell und einer festen Berechnungsregel im Experimentclient**. Das Modell klassifiziert Aussagen. Der Client berechnet daraus den Wert. Für EVAL-09-S4 und S5 dienen manuell geprüfte Aussagen und Belegzuordnungen als Referenz.

## Welche Verfahren lokal infrage kommen

| Verfahren | Eignung für EVAL-09 |
|---|---|
| **Manuelle Bewertung anhand einer Rubrik** | Eignet sich zur Abnahme und Kalibrierung. Ein Mensch kann sinngemäße Aussagen, fehlende Details und unbelegte Zahlen getrennt beurteilen. Für viele Versuchsläufe ist der Aufwand hoch. |
| **Lokales LLM mit einer Gesamtnote** | Einfach anzubinden, aber schwer zu überprüfen. Bei einer schlechteren Note bleibt ohne Einzelnachweise offen, ob das Modell eine fehlende Soll-Aussage oder eine unbelegte Zusatzbehauptung erkannt hat. |
| **Lokales LLM mit Bewertung einzelner Aussagen** | Das Modell ordnet Soll-Aussagen der Ist-Antwort zu und prüft separat jede Tatsachenbehauptung der Ist-Antwort gegen den tatsächlich übergebenen Quellenkontext. Ollama kann die Antwort auf ein JSON-Schema beschränken. Die inhaltliche Qualität der Klassifikation muss mit Referenzfällen geprüft werden. Der Ansatz zur Belegstützung lehnt sich an FActScore an. [Ollama Structured Outputs](https://ollama.com/blog/structured-outputs) · [FActScore](https://aclanthology.org/2023.emnlp-main.741/) |
| **Ähnlichkeitsmetriken oder vorhandene Bibliotheksmetriken** | Für Vorvergleiche brauchbar. Textähnlichkeit kann eine unbelegte Zahl bei ansonsten gleicher Antwort übersehen. Ragas `Answer Correctness` vergleicht die Antwort mit der Referenz. Für R7 müsste die Prüfung gegen den tatsächlich übergebenen Kontext ergänzt werden. [Ragas Answer Correctness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/answer_correctness/) |

Als erste Bewertungsregel würde ich pro Frage zwei Werte zwischen `0` und `1` bilden:

- **Soll-Abdeckung** ist der Anteil der Soll-Aussagen, die die Ist-Antwort sinngemäß richtig wiedergibt. Eine widersprüchlich wiedergegebene Aussage zählt nicht als erfüllt.
- **Belegstützung** ist der Anteil der Tatsachenbehauptungen der Ist-Antwort, die durch den übergebenen Quellenkontext gestützt sind. Dazu zählen auch Zusatzbehauptungen. Für jede als gestützt bewertete Aussage liefert der Bewerter eine Fundstelle im Kontext.

Für den Einstieg genügt das **arithmetische Mittel mit gleichen Gewichten**. Damit erhöht bei gleicher Belegstützung jede bessere Soll-Abdeckung den Wert. Bei gleicher Soll-Abdeckung senkt jede schlechtere Belegstützung den Wert. Je Lauf würde ich die Fragewerte gleich gewichten und beide Teilwerte für die Erklärung aufbewahren. Einen reinen Hinweis auf fehlenden Kontext würde ich bei einer Frage mit fachlicher Soll-Antwort mit `0` bewerten. Ein technischer Fehler des Bewerters bleibt ein technischer Fehler. Bewertungsregel, Rubrik und Bewertermodell gehören versioniert zu den Bewertungsgrundlagen. [EVAL-09-R7](/D:/Src/RAG/requirements/EVAL-09.md:16)

## Wie der Quellenkontext gesichert wird

Für die erste Fassung würde ich **die Promptvorlagen im Experimentclient begrenzen**. `run` verwendet den Standardprompt oder eine Vorlage mit einem echten `{context}`-Platzhalter. Nach der Generierung übernimmt es den von `/evaluate/generate` zurückgegebenen Kontext und die zugehörigen Chunk-IDs als Bewertungsgrundlage. Der Bewerter erhält diesen Kontext zusammen mit Frage, Ist- und Soll-Antwort. Die Gold-Belege bleiben Grundlage der Retrieval-Bewertung. [Promptaufbau](/D:/Src/RAG/rag/generation.py:12) · [Generierungsendpunkt](/D:/Src/RAG/rag/app.py:201)

Die Platzhalterprüfung schließt die bekannte Lücke zwischen zusammengestelltem und im Request verwendetem Kontext. **Eine Kürzung durch den Modellserver ist ein eigener Fall.** Für die Abnahme würde ich deshalb kurze Eingaben verwenden. Für längere Läufe braucht es eine überprüfbare Eingabegrenze oder einen Nachweis, welche Quellenpassagen nach einer Kürzung tatsächlich verarbeitet wurden. Falls beliebige Promptvorlagen zugelassen werden sollen, ist ein von der RAG-API am Provider-Aufruf erfasster Quellenkontext die belastbarere Schnittstelle.

## Wie S4 und S5 geprüft werden

1. **Bewertungsregel deterministisch prüfen.** Für beide Paare dieselbe Frage, Soll-Antwort und denselben kurzen Quellenkontext verwenden. Die erwarteten Aussagen und Fundstellen werden vorab manuell festgehalten. Bei **S4** bleibt die Soll-Abdeckung gleich. Nur die Zusatzbehauptung „mehr als hundert Handelsrouten“ ist unbelegt. Der Wert muss sinken. Bei **S5** sind sämtliche Aussagen beider Antworten gestützt. Die vollständigere Antwort deckt mehr Soll-Aussagen ab und muss höher liegen. [EVAL-09-S4 und S5](/D:/Src/RAG/requirements/EVAL-09.md:38)
2. **Lokalen Bewerter mit denselben festen Antworten prüfen.** Die Antworten werden vorgegeben, damit sich die Bewertung unabhängig von der Antwortgenerierung prüfen lässt. Erfolgskriterien sind die beiden strikten Rangfolgen **und** die richtige Begründung je Teilwert. Eine richtige Rangfolge bei falsch klassifizierter Zusatzbehauptung reicht nicht. Modellkennung, Rubrik und Einstellungen werden festgehalten und die Paare mehrfach bewertet, um instabile Urteile sichtbar zu machen.
3. **Kontextübergabe am regulären Einstieg prüfen.** Mit kontrolliertem Provider-Aufruf vergleichen, welcher Quellenblock in der tatsächlich abgesendeten Anfrage steht und was der Bewerter erhält. Eine benutzerdefinierte Vorlage ohne `{context}` muss bei der vorgeschlagenen Clientregel vor dem Modellaufruf abgewiesen werden. Anschließend die beiden festen Antwortpaare über denselben Bewertungsweg wie einen normalen CLI-Lauf prüfen.

Damit sind **Bewertungsverfahren und Kontextvertrag** als Vorschlag konkret. Die Eignung eines bestimmten lokalen Bewertermodells ist noch offen. Ich habe keine Dateien geändert, kein Modell gestartet und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere die aussagenbasierte Answer Correctness mit lokalem Ollama-Bewerter als ADR. Ergänze die Kontextgarantie in Kapitel 5 und 6 und die Prüfung von S4 und S5 im Testkonzept. Noch nichts implementieren.

## Nutzer

Das thema "prompt ohne Kontext" halte ich für irrelevant, nicht nur an dieser Stelle. ich verstehe das so, dass ein falsch definierter prompt keine aus dem retrieval stammenden chunks bekäme und deshalb das ganze system eigentlich kein RAG ist. Verstehe ich die aussagen zum kontext damit richtig?

## Codex

Ja, **für den einzelnen Lauf** verstehst du das richtig. Wenn der Prompt die gefundenen Chunktexte weglässt und sie dem Antwortmodell auch auf keinem anderen Weg übergeben werden, läuft zwar das Retrieval, aber seine Ergebnisse fließen nicht in die Antwortgenerierung ein. Für diesen Lauf ist die Generierung also nicht retrieval-gestützt. Das System als Ganzes bleibt ein RAG-System.

Für **Answer Correctness** zählt der Quellenkontext **nach** Trefferauswahl und optionalem Reranking, so wie er an das Antwortmodell übergeben wurde. Der Standardprompt tut genau das. Ein erfolgreicher Suchlauf ohne nutzbare Treffer ist ein anderer regulärer Fall: Der Dienst meldet `no_context` und gibt eine Ersatzantwort aus.

Damit können wir die Bewertung für reguläre RAG-Läufe entwerfen. Eine Promptkonfiguration, die vorhandene Quellen absichtlich weglässt, braucht dafür keinen eigenen Bewertungsfall.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere die aussagenbasierte Answer-Correctness-Bewertung mit lokalem Ollama-Modell, den tatsächlich übergebenen Quellenkontext und die Prüfung von S4 und S5. Lass Prompts ohne Kontext als Sonderfall weg. Noch nichts implementieren.

## Nutzer

wie läuft die bewertung genau ab, erkläre mir das nochmal. was wird an ollama geschickt, was wird im code selber berechnet, wie kommt der score dann insgesamt zustande

## Codex

Die vorgeschlagene Bewertung läuft **pro Frage in zwei Ollama-Aufrufen**. Das Antwortmodell erzeugt die RAG-Antwort. Ein lokales Bewertermodell prüft anschließend einzelne Aussagen. **Den numerischen Score berechnet der Experimentclient.**

## 1. Was an Ollama geht

**Antwortgenerierung.** Die RAG-API schickt dem Antwortmodell die Frage, die Anweisungen zur Beantwortung und die ausgewählten Chunktexte nach optionalem Reranking. Ollama liefert die **Ist-Antwort**.

**Antwortbewertung.** Der Experimentclient schickt dem Bewertermodell:

- die **Frage**,
- die **Soll-Antwort** aus dem vorbereiteten JSON-Artefakt,
- die erzeugte **Ist-Antwort**,
- den **Quellenkontext**, der für die Antwortgenerierung übergeben wurde,
- eine feste **Bewertungsrubrik** und ein JSON-Ausgabeformat.

Der Bewerter liefert zwei strukturierte Listen. In der ersten zerlegt er die **Soll-Antwort** in einzelne Aussagen und markiert, welche davon die Ist-Antwort sinngemäß richtig wiedergibt. In der zweiten zerlegt er die **Ist-Antwort** in eigenständige Tatsachenbehauptungen und markiert, welche der Quellenkontext stützt. Für gestützte Behauptungen nennt er die jeweilige Fundstelle. Eine zusätzliche Behauptung kann belegt sein, auch wenn sie in der Soll-Antwort fehlt.

## 2. Was der Client selbst berechnet

Der Client prüft das Antwortformat und kontrolliert, ob die angegebenen Fundstellen im übergebenen Kontext vorkommen. Ob eine Fundstelle eine Behauptung **inhaltlich** stützt, beurteilt das Bewertermodell. Anschließend zählt der Client die Klassifikationen und berechnet:

\[
\begin{aligned}
\text{Soll-Abdeckung} &= \frac{\text{richtig wiedergegebene Soll-Aussagen}}{\text{alle Soll-Aussagen}}\\[4pt]
\text{Belegstützung} &= \frac{\text{gestützte Tatsachenbehauptungen der Ist-Antwort}}{\text{alle Tatsachenbehauptungen der Ist-Antwort}}\\[4pt]
\text{Answer Correctness je Frage} &= \frac{\text{Soll-Abdeckung} + \text{Belegstützung}}{2}
\end{aligned}
\]

Die **Answer Correctness des Laufs** ist der Mittelwert der Fragewerte. Jede Frage zählt gleich viel. Eine reine `no_context`-Ersatzantwort auf eine Frage mit fachlicher Soll-Antwort würde nach dem Vorschlag `0` erhalten. Ein technischer Fehler des Bewerters liefert keinen fachlichen Messwert.

## 3. Wie das in S4 und S5 aussieht

Angenommen, die Soll-Antwort enthält drei Einzelaussagen.

| Fall | Soll-Abdeckung | Belegstützung | Score |
|---|---:|---:|---:|
| Vollständige, belegte Antwort | 3/3 | 3/3 | **1,00** |
| **S4:** Dieselbe Antwort plus unbelegte Behauptung über mehr als hundert Handelsrouten | 3/3 | 3/4 | **0,875** |
| **S5:** Nur die belegte Aussage zur Verbindung von Afrika, Asien und Europa | 1/3 | 1/1 | **0,667** |

In S4 fällt der Wert wegen der unbelegten Behauptung. In S5 steigt er von rund `0,667` auf `1,00`, wenn die Antwort auch die übrigen Soll-Aussagen abdeckt und alle Aussagen gestützt bleiben.

**Fest im Code** wären die Zählung, die Gewichtung und die Mittelung. **Vom Bewertermodell abhängig** bleibt, wie es Aussagen abgrenzt und inhaltlich zuordnet. Deshalb sollte die Abnahme für S4 und S5 sowohl die Wertefolge als auch die einzelnen Klassifikationen prüfen. Die Gleichgewichtung ist der vorgeschlagene Startpunkt.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das vorgeschlagene Verfahren für Answer Correctness mit lokalem Ollama-Bewerter und gleich gewichteter Soll-Abdeckung und Belegstützung als ADR. Ergänze den Ablauf in Kapitel 6 und die Prüfung von S4/S5. Noch nichts implementieren.

## Nutzer

vergleiche das verfahren mit dem von deepeval angebotenen.

## Codex (Zwischenmeldung)

Ich prüfe DeepEvals Metriken und Ollama-Anbindung und vergleiche sie mit unserem Vorschlag anhand von S4 und S5.

## Codex

**DeepEval kommt als lokale Standardkomponente infrage.** Sein **G-Eval** kann Soll-Antwort und Quellenkontext gemeinsam nach unserer Rubrik bewerten. Der Unterschied liegt darin, **wer den Score festlegt**: Bei G-Eval vergibt das Bewertermodell eine Gesamtnote. Bei unserem Vorschlag klassifiziert es einzelne Aussagen, und der Experimentclient berechnet daraus den Score nach einer festen Formel. DeepEval lässt sich für beide Ansätze mit einem lokalen Ollama-Modell anbinden. [DeepEval G-Eval](https://deepeval.com/docs/metrics-llm-evals) · [Ollama-Anbindung](https://deepeval.com/integrations/models/ollama)

| Ansatz | Was Modell und Code übernehmen | Bedeutung für S4 und S5 |
|---|---|---|
| **G-Eval „Answer Correctness“** | Das Modell bekommt Ist- und Soll-Antwort. Für EVAL-09 würden wir zusätzlich `retrieval_context` aus dem tatsächlich übergebenen Quellenkontext einbinden und feste Bewertungsschritte vorgeben. Das Modell liefert eine Gesamtnote samt Begründung. | Die Rubrik kann beide Fälle abdecken. Ob eine unbelegte Zusatzbehauptung in S4 zuverlässig abgewertet und die vollständigere Antwort in S5 zuverlässig aufgewertet wird, muss mit dem konkreten lokalen Modell geprüft werden. [DeepEval-Leitfaden zu Answer Correctness](https://deepeval.com/guides/guides-answer-correctness-metric) · [Testfallfelder](https://deepeval.com/docs/evaluation-test-cases) |
| **DeepEval `FaithfulnessMetric`** | Das Modell extrahiert und beurteilt Aussagen der Ist-Antwort anhand des Kontexts. DeepEval berechnet den Anteil positiv bewerteter Aussagen. Die Soll-Antwort geht in diese Metrik nicht ein. | Für **S4** ist entscheidend, dass eine im Kontext fehlende Behauptung abgewertet wird, auch wenn sie ihm nicht widerspricht. Die Dokumentation beschreibt die Standardregel über fehlenden Widerspruch. Das reicht als Nachweis für S4 nicht aus. **S5** braucht zusätzlich einen Soll-Abgleich, weil beide Antworten vollständig belegt sein können. [DeepEval Faithfulness](https://deepeval.com/docs/metrics-faithfulness) |
| **Unser aussagenbasierter Vorschlag** | Das Modell klassifiziert Soll-Aussagen und Tatsachenbehauptungen getrennt. Der Client zählt die Urteile, berechnet Soll-Abdeckung und Belegstützung und bildet daraus den Mittelwert. | Bei korrekter Klassifikation folgt die verlangte Rangfolge direkt aus der Formel. In S4 sinkt nur die Belegstützung. In S5 steigt nur die Soll-Abdeckung. Beide Effekte lassen sich anhand der Einzelurteile prüfen. |

DeepEval bietet mit **`DAGMetric`** auch explizite Bewertungszweige mit festgelegten Ergebnissen. Das ist sinnvoll, wenn die Rubrik feste Entscheidungspfade hat. Für unseren Fall mit unterschiedlich vielen Aussagen müssten die aussagenweise Klassifikation und die Anteilsrechnung weiterhin als eigene Bewertungslogik definiert werden. DeepEval kann dafür den Testfall, die Ollama-Anbindung und die Testausführung bereitstellen. MLflow bleibt für Laufablage und Vergleich zuständig. [DeepEval DAG](https://deepeval.com/docs/metrics-dag)

**Meine Empfehlung:** G-Eval mit fest vorgegebenen Bewertungsschritten zuerst als Standardvariante gegen S4 und S5 prüfen. Beide Verfahren sollten dafür **dieselben festen Ist-Antworten, dieselbe Soll-Antwort, denselben Quellenkontext und dasselbe lokale Bewertermodell** erhalten. Zeigt G-Eval wiederholt die richtige Rangfolge **aus dem richtigen Grund**, kann es für EVAL-09 genügen. Wenn die Bewertung pro Aussage nachvollziehbar sein oder die Rangfolge bei gegebenen Einzelurteilen aus der Formel folgen soll, würde ich den aussagenbasierten Score beibehalten und DeepEval für den Prüflauf nutzen.

Der Vergleich beruht auf der DeepEval-Dokumentation. Ein lokaler Modellvergleich wurde noch nicht ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Mach den Vergleich lokal mit G-Eval und dem aussagenbasierten Verfahren für EVAL-09-S4 und S5. Verwende dieselben festen Antworten, denselben Quellenkontext und dasselbe Ollama-Modell. Ändere noch nichts am Projekt.

## Nutzer

Mach den Vergleich lokal mit G-Eval und dem aussagenbasierten Verfahren für EVAL-09-S4 und S5. Verwende dieselben festen Antworten, denselben Quellenkontext und dasselbe Ollama-Modell. Ändere noch nichts am Projekt.

## Codex (Zwischenmeldung)

Ich prüfe, welche Ollama-Modelle lokal verfügbar sind, und führe beide Verfahren in einem temporären Verzeichnis mit denselben festen Eingaben aus. Das Projekt bleibt unverändert.

## Codex (Zwischenmeldung)

 `gemma4:e4b` ist beim Laden in Ollamas CUDA-Runner fehlgeschlagen. Ich wiederhole den Vergleich mit dem bereits installierten `gemma3:4b` als gemeinsamem Bewertermodell. Die festen Antworten und der Quellenkontext bleiben gleich.

## Codex (Zwischenmeldung)

G-Eval erzeugt bisher die erwartete Rangfolge, vermischt bei S5 aber fehlende Soll-Aussagen mit fehlender Belegstützung. Beim aussagenbasierten Verfahren hat das Modell Aussagen ausgelassen oder der falschen Liste zugeordnet. Ich prüfe zusätzlich mit fest vorgegebenen Aussagen, ob die Fehler bei der Extraktion oder auch bei der Klassifikation entstehen.

## Codex

**G-Eval lieferte lokal für S4 und S5 in allen drei Wiederholungen die richtige Rangfolge. Fachlich war nur S4 überzeugend.** Bei S5 wertete G-Eval die kürzere Antwort zwar korrekt ab, begründete das aber teilweise mit fehlender Belegstützung. Die einzige Aussage dieser Antwort war durch den Kontext gestützt. Es fehlten Soll-Aussagen.

Ich habe DeepEval 4.3.7 und das aussagenbasierte Verfahren mit demselben lokalen Ollama-Modell `gemma3:4b` bei Temperatur `0` geprüft. Beide erhielten dieselbe Mittelmeerfrage, dieselbe Soll-Antwort, denselben vorbereiteten Quellenkontext und dieselben drei festen Ist-Antworten. Der erste Versuch mit `gemma4:e4b` scheiterte beim Laden im CUDA-Runner.

| Abnahme | G-Eval | Aussagenbasiert mit nummerierten Fundstellen |
|---|---|---|
| **S4 · Vollständige Antwort gegenüber derselben Antwort mit unbelegter Handelsroutenzahl** | `1,00 > 0,70` in allen drei Läufen. Die Begründung erkannte die unbelegte Zusatzbehauptung. | `1,00 > 0,875` in allen drei Läufen, jedoch aus dem falschen Grund. Das Modell behandelte die Zusatzbehauptung als fehlende **Soll-Aussage**. Es senkte damit die Soll-Abdeckung, während die Belegstützung bei `1,00` blieb. |
| **S5 · Vollständige gegenüber kürzerer, vollständig belegter Antwort** | `1,00 > 0,40 / 0,30 / 0,30`. Die fehlenden Soll-Aussagen wurden erkannt. Die Begründung wertete dieselben Auslassungen zusätzlich als fehlende Belegstützung. | `1,00 = 1,00` in allen drei Läufen. Das Modell ließ die fehlenden Aussagen aus der Soll-Liste weg. Damit verlor die Formel die Grundlage für den Abzug. |

Auch die Variante mit wörtlichen Fundstellen war instabil. Sie lieferte leere Listen oder paraphrasierte Fundstellen, die der Client verwarf. Ein zusätzlicher Versuch mit vorgegebenen Aussagen zeigte, dass das Modell auch beim Klassifizieren noch Soll- und Ist-Liste verwechselte.

**Für die Entscheidung:** G-Eval hat mit diesem Modell und dieser Rubrik die Rangfolge zuverlässiger getroffen. Für den fachlichen Nachweis von EVAL-09-R7 würde ich keines der beiden Verfahren in der getesteten Fassung freigeben. Der nächste gezielte Versuch wäre, **Soll-Abdeckung und Belegstützung separat abzufragen**. Belegstützung bewertet dann ausschließlich tatsächlich gemachte Behauptungen. S5 muss zeigen, dass dieser Teilwert für beide Antworten gleich bleibt.

[Testskript mit den festen Eingaben](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/compare_gemma3.py) · [G-Eval-Rohdaten](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/geval.jsonl) · [Aussagenbasierte Rohdaten](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/atomic-numbered.jsonl)

Der Vergleich prüfte die Bewertung fester Antworten. Projektdateien wurden nicht geändert.

### Vorschlag zum weiteren Vorgehen

> Prüfe als Nächstes Soll-Abdeckung und Belegstützung in zwei getrennten Modellaufrufen. Verwende dieselben Antworten, denselben Quellenkontext und gemma3:4b für S4 und S5. Ändere noch nichts am Projekt.

## Nutzer

wiederhole die prüfung nochmal mit gemma4:e4b , eigentlich funktioniert das modell bei mir

## Codex (Zwischenmeldung)

Ich wiederhole den Vergleich mit `gemma4:e4b`. Zuerst prüfe ich einen einzelnen Ollama-Aufruf, danach laufen beide Bewertungsverfahren nacheinander mit denselben Testfällen.

## Codex (Zwischenmeldung)

`gemma4:e4b` läuft diesmal lokal. Die aussagenbasierte Variante erkennt die unbelegte Handelsroutenzahl in allen drei Durchgängen. Bei der Teilantwort hat sie einmal zwei fehlende Soll-Aussagen aus ihrer Liste ausgelassen. G-Eval läuft noch.

## Codex

**`gemma4:e4b` lief diesmal lokal. G-Eval erfüllte S4 und S5 in allen drei Wiederholungen mit der fachlich richtigen Begründung.** Das aussagenbasierte Verfahren erfüllte S4 dreimal und S5 zweimal.

Beide Verfahren erhielten dieselben festen Antworten, dieselbe Soll-Antwort und denselben Quellenkontext wie im vorherigen Test. Die vollständige, belegte Antwort erhielt bei beiden Verfahren in allen Durchgängen `1,00`.

| Abnahmefall | G-Eval | Aussagenbasiert mit nummerierten Fundstellen |
|---|---|---|
| **S4 · Antwort mit unbelegter Handelsroutenzahl** | `0,80 / 0,60 / 0,60`. Die Begründung erkannte jedes Mal, dass die Soll-Aussagen vollständig enthalten waren und nur die Zusatzbehauptung unbelegt war. | Dreimal `0,875`. Die Soll-Abdeckung blieb bei `1,00`, die Belegstützung sank korrekt auf `0,75`. |
| **S5 · Kürzere, vollständig belegte Antwort** | Dreimal `0,20`. Die Begründung unterschied korrekt zwischen der belegten Aussage und den zwei fehlenden Soll-Aussagen. | `1,00 / 0,667 / 0,667`. Im ersten Durchgang fehlten die zwei unerfüllten Soll-Aussagen in der Modellklassifikation. Dadurch berechnete der Client fälschlich volle Soll-Abdeckung. |

Für diese beiden Abnahmefälle ist **G-Eval mit `gemma4:e4b` der bessere Kandidat**. Die Rangfolgen und Begründungen waren stabil. Die Höhe des Abzugs in S4 schwankte trotz Temperatur `0`, was bei der Interpretation kleiner Score-Unterschiede zwischen Experimenten relevant ist.

[G-Eval-Rohdaten](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/geval-gemma4.jsonl) · [Aussagenbasierte Rohdaten](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/atomic-gemma4.jsonl)

Der Test prüfte die Bewertung fester Antworten. Projektdateien wurden nicht geändert.

### Vorschlag zum weiteren Vorgehen

> Halte den Eignungstest im Changelog fest und dokumentiere G-Eval mit gemma4:e4b und fester Bewertungsrubrik als Architekturentscheidung für Answer Correctness. Noch nichts implementieren.

## Nutzer

Halte den Eignungstest in einer separaten markdown-datei fest und dokumentiere G-Eval mit gemma4:e4b und fester Bewertungsrubrik als Architekturentscheidung für Answer Correctness. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich halte den Test mit Eingaben, Rubrik und Ergebnissen in einer eigenen Markdown-Datei fest und ergänze die Architekturentscheidung für G-Eval mit `gemma4:e4b`. Es wird nichts implementiert.

## Codex

Der [separate Eignungstest](/D:/Src/RAG/docs/eignungstest-answer-correctness.md) hält die festen Eingaben, die getestete Rubrik, alle Einzelwerte und die Grenzen des Nachweises fest. G-Eval lieferte mit `gemma4:e4b` in S4 und S5 bei drei Wiederholungen die richtige Rangfolge und Begründung. Die Höhe des Abzugs in S4 schwankte.

[ADR 9.14](/D:/Src/RAG/docs/9-architekturentscheidungen.md:403) legt DeepEval G-Eval mit lokalem `gemma4:e4b` und einer festen, versionierten Bewertungsrubrik für Answer Correctness fest. Die Rubrik gewichtet Soll-Abdeckung und Quellenstützung gleich. Maßgeblich ist der Quellenkontext, der dem Antwortmodell tatsächlich übergeben wurde.

Die Laufzeitsicht verweist auf die Entscheidung. Der neue Prüfnachweis ist in Git vorgemerkt und die Änderung im [Changelog](/D:/Src/RAG/changelog.md:21) verzeichnet. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, welche Rangliste für MRR und Recall@k maßgeblich sein soll, vor oder nach dem Reranking. Zeige auch, wie wir k bei einer kürzeren Trefferliste behandeln. Noch nichts implementieren.

## Nutzer

erggänze die dokumentation des eignustests auch um die ergebnisse mit gemma3, die auswirkung der modellwahl ist interessant

## Codex (Zwischenmeldung)

Ich ergänze die Gemma-3-Einzelwerte im Prüfnachweis und stelle gegenüber, wie sich die Modellwahl auf Rangfolge, Begründung und die Zuordnung einzelner Aussagen ausgewirkt hat.

## Codex

Der [Eignungstest](/D:/Src/RAG/docs/eignungstest-answer-correctness.md:36) enthält jetzt die Einzelwerte aller drei Durchgänge mit `gemma3:4b` und einen direkten Vergleich mit `gemma4:e4b`.

- **G-Eval:** Beide Modelle lieferten die erwarteten Rangfolgen. Bei S5 unterschied `gemma4:e4b` in der Begründung korrekt zwischen fehlenden Soll-Aussagen und der vorhandenen Belegstützung. Bei S4 schwankte sein Abzug stärker.
- **Aussagenbasierte Bewertung:** Beide Modelle erreichten in S4 denselben Wert von `0,875`. Bei `gemma3:4b` entstand er durch eine fehlerhafte Zuordnung zur Soll-Liste. Bei `gemma4:e4b` entstand er durch die korrekt erkannte unbelegte Zusatzbehauptung.

Die Einzelwerte wurden mit den vorhandenen Rohdaten abgeglichen. Der Test wurde dafür nicht erneut ausgeführt. [Changelog](/D:/Src/RAG/changelog.md:21)

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, welche Rangliste für MRR und Recall@k zählen soll, wenn Reranking aktiv ist. Wie gehen wir damit um, wenn weniger als k Treffer vorliegen? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, welche Rangliste für MRR und Recall@k zählen soll, wenn Reranking aktiv ist. Wie gehen wir damit um, wenn weniger als k Treffer vorliegen? Noch nichts implementieren. ich möchte für mrr und recall die werte NACH dem reranking sehen. für einen vergleich mit und ohne reranking würde ich zwei experimente laufen lassen und dann die ergebnisse gegenüberstellen

## Codex

**Bei aktivem Reranking zählen für MRR und Recall@k die Treffer in der Reihenfolge, die der Reranking-Schritt tatsächlich zurückgibt.** Ohne Reranking zählt die Retrieval-Liste. Für den Vergleich laufen zwei Experimente mit derselben Bewertungsgrundlage und denselben übrigen Einstellungen. MLflow zeigt je Lauf, ob Reranking aktiv war und welche Treffergrenzen galten.

Für **weniger als `k` Treffer** würde ich zwei Fälle unterscheiden:

| Fall | Regel |
|---|---|
| **Die Konfiguration erlaubt mindestens `k` Treffer, aber die Ergebnisliste ist kürzer.** | Recall@k verwendet alle tatsächlich vorhandenen Treffer. `k` bleibt unverändert. Der Nenner ist weiterhin die Anzahl der Gold-Chunk-IDs der Frage. Bei einer bewertbaren Frage mit leerer Ergebnisliste gehen MRR und Recall@k jeweils mit `0` in die Mittelung ein. |
| **Die Konfiguration begrenzt die Ergebnisliste von vornherein auf weniger als `k` Treffer.** | Ich würde den Lauf vor den Modellaufrufen mit einem Konfigurationsfehler abbrechen. Für Recall@5 müssen also sowohl die Retrieval-Grenze als auch bei aktivem Reranking dessen `top_k` mindestens 5 betragen. So lässt sich Recall@5 bei beiden Läufen unter derselben vorgesehenen Treffergrenze vergleichen. |

**Beispiel:** Für Recall@5 liefert das Reranking tatsächlich nur drei Treffer. Die Frage hat zwei Gold-Chunks, und einer davon steht auf Rang 2. Dann beträgt der Recall@5-Beitrag `1/2 = 0,5` und der MRR-Beitrag `1/2 = 0,5`. Fehlen der Frage Gold-Chunk-IDs, bleibt sie wie bisher für beide Metriken „nicht bewertbar“.

Damit ist die Rangliste durch den Laufmodus festgelegt. Die Ablehnung einer konfigurierten Grenze unter `k` ist mein Vorschlag für die Validierung. Ich habe keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere die Rangliste nach Reranking und die Regeln für weniger als k Treffer in Kapitel 5 und 6. Übernimm die Validierung, dass konfigurierte Treffergrenzen mindestens k sein müssen, und ergänze die Prüfszenarien in Kapitel 10. Noch nichts implementieren.

## Nutzer

was ist mit "ablehnung einer konfigurierten grenze unter k" gemeint? ich habe mir bisher immer nur einen parameter top_k für den reranker vorgestellt, der angibt wieviele ergebnisse ich von reranker haben will, der selbe wert wäre auch für die recall-metrik gedacht. waum sollte ich zwei prameter dafürbrauchen?

## Codex

Du brauchst dafür **keine zwei Parameter**. Meine vorige Antwort ging von einem separat einstellbaren Recall-`k` aus. Wenn `top_k` zugleich die gewünschte Zahl der Reranker-Ergebnisse und das `k` für Recall vorgibt, entfällt die von mir vorgeschlagene Prüfung zwischen diesen beiden Werten.

Bei `top_k = 5` bewertest du die Rangliste **nach dem Reranking** und speicherst `Recall@5`. Liefert der Reranker tatsächlich nur drei Treffer, zählen alle drei und die Kennzahl heißt weiterhin `Recall@5`. MRR verwendet dieselbe Rangliste und zählt den Rang des ersten Gold-Chunks.

Für einen Lauf **ohne Reranking** würde ich `top_k` im Experiment-CLI ebenfalls als Grenze der **bewerteten** Rangliste verwenden. Bei `top_k = 5` zählen dann die ersten fünf Retrieval-Treffer. So lassen sich beide Läufe bei demselben `k` vergleichen.

Die vorhandene Retrieval-Treffergrenze `num_results` hat eine eigene Aufgabe. Sie bestimmt, **wie viele Kandidaten** überhaupt zur Auswahl stehen. Du kannst zum Beispiel 20 Kandidaten abrufen und mit `top_k = 5` in beiden Läufen die besten fünf der jeweiligen Rangliste bewerten. Ein zusätzliches `k` für Recall ist dafür überflüssig.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so in Kapitel 5, 6 und 10: top_k begrenzt die bewertete Rangliste und ist zugleich das k für Recall. Mit Reranking zählt die sortierte Ausgabe, sonst die Retrieval-Liste. Kürzere Listen bleiben gültig. Noch nichts implementieren.

## Nutzer

Dokumentiere das so in Kapitel 5, 6 und 10: top_k begrenzt die bewertete Rangliste und ist zugleich das k für Recall. Mit Reranking zählt die sortierte Ausgabe, sonst die Retrieval-Liste. Kürzere Listen bleiben gültig. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze den gemeinsamen `top_k`-Vertrag in Kapitel 5 und 6 und formuliere in Kapitel 10 ein Prüfszenario für beide Laufmodi und kürzere Trefferlisten.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:220) und [Kapitel 6](/D:/Src/RAG/docs/6-laufzeitsicht.md:383) legen fest: `top_k` begrenzt die für MRR und Recall bewertete Rangliste und ist zugleich das `k` für Recall. Mit Reranking zählt dessen sortierte Ausgabe, sonst die Retrieval-Reihenfolge. Kürzere Listen bleiben gültig. Bewertet werden alle vorhandenen Treffer, und die Recall-Kennung bleibt gleich.

[FUE-06 in Kapitel 10](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:43) zeigt den Vergleich bei `top_k = 5`: Mit und ohne Reranking beträgt Recall@5 jeweils `0,5`, auch wenn der Reranker nur drei Treffer liefert. MRR ändert sich durch die neue Reihenfolge von `0,5` auf `1`.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes das Belegmatching für prepare-gold. Wie behandeln wir Großschreibung, Leerraum und Wildcards, und reicht GET /find auch bei Chunks mit Keyword-Anreicherung? Noch nichts implementieren.

## Nutzer

wie wird diese parametrisierung und die wahl mit / ohne rerank an die experiment-cli übergeben?

## Codex

Über die **Versuchskonfiguration**, die du `run` mit `--config` übergibst. Für den Vergleich legst du zwei Konfigurationen an und verwendest in beiden Läufen dasselbe Gold-Chunk-Artefakt. Die konkreten JSON-Feldnamen sind noch ein Vorschlag.

```json
{
  "embedding_set_id": "rom-chunks-1000",
  "metric": "cosine",
  "num_results": 20,
  "top_k": 5,
  "reranking": {
    "enabled": true
  }
}
```

Für den zweiten Lauf setzt du `reranking.enabled` auf `false`. `num_results` fordert in beiden Läufen 20 Retrieval-Kandidaten an. Bei aktiviertem Reranking übergibt das CLI `top_k = 5` an den Reranking-Endpunkt. Bei deaktiviertem Reranking verwendet es die ersten fünf Retrieval-Treffer. In beiden Läufen ist die Recall-Kennzahl **Recall@5**.

```powershell
$gold = 'artifacts/evaluation/rom-chunks-1000-a.gold.json'

python -m experiment_client run --gold $gold `
  --config evaluation/configs/rom-mit-reranking.json `
  --experiment rom-retrieval --run-name mit-reranking

python -m experiment_client run --gold $gold `
  --config evaluation/configs/rom-ohne-reranking.json `
  --experiment rom-retrieval --run-name ohne-reranking
```

MLflow speichert die wirksame Konfiguration je Lauf. So ist im Vergleich sichtbar, dass `num_results` und `top_k` gleich waren und welcher Lauf Reranking verwendet hat.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere die JSON-Versuchskonfiguration mit num_results, top_k und reranking.enabled in Kapitel 5 und ergänze in Kapitel 6 das CLI-Beispiel mit zwei Läufen, einmal mit und einmal ohne Reranking. Noch nichts implementieren.

## Nutzer

Dokumentiere die JSON-Versuchskonfiguration mit num_results, top_k und reranking.enabled in Kapitel 5 und ergänze in Kapitel 6 das CLI-Beispiel mit zwei Läufen, einmal mit und einmal ohne Reranking. Noch nichts implementieren. die verssuchskonfiguration braucht auch parameter für das reranking-modell, das generierungs-modell, das embedding-modell (obwohl das implizit durch das embedding-set vorgegeben ist, muss das system das wissen), und den prompt für die generierung

## Codex (Zwischenmeldung)

Ich ergänze den Konfigurationsvertrag mit Modellen und Generierungsprompt. Das Beispiel in Kapitel 6 zeigt zwei Läufe, bei denen nur `reranking.enabled` wechselt.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:222) dokumentiert die JSON-Versuchskonfiguration mit `num_results`, `top_k`, `reranking.enabled`, den Modellkennungen und den System- und Benutzerprompts für die Generierung. `embedding_model` gibt das für das Set erwartete Modell an. Das CLI gleicht es vor dem Lauf mit dem von der RAG-API gemeldeten Modell ab.

[Kapitel 6](/D:/Src/RAG/docs/6-laufzeitsicht.md:389) zeigt zwei CLI-Aufrufe mit demselben Gold-Chunk-Artefakt und identischen Einstellungen bis auf `reranking.enabled`. Beide Läufe verwenden `top_k = 5` und lassen sich in MLflow anhand von MRR und Recall@5 vergleichen.

Das JSON-Beispiel und der Dokumentdiff wurden geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes das Belegmatching für prepare-gold: Wie behandeln wir Großschreibung, Leerraum und Wildcards, und soll bei angereicherten Chunks nur der ursprüngliche Quelltext zählen? Noch nichts implementieren.

## Nutzer

benenne den baustein / die cli von experiment_client in evaluate um

## Codex (Zwischenmeldung)

Ich suche die Verweise auf den geplanten Baustein und benenne ihn samt CLI-Aufrufen in `evaluate` um.

## Codex

Der geplante Baustein heißt jetzt `evaluate`. Die CLI-Beispiele verwenden `python -m evaluate prepare-gold` und `python -m evaluate run`.

Bausteinsicht, Laufzeitdiagramme und Architekturverweise sind angepasst. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:207) · [CLI-Beispiel](/D:/Src/RAG/docs/6-laufzeitsicht.md:389)

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes das Belegmatching für evaluate prepare-gold: Wie behandeln wir Großschreibung, Leerraum und Wildcards, und sollen bei angereicherten Chunks nur die Originaltexte zählen? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes das Belegmatching für evaluate prepare-gold: Wie behandeln wir Großschreibung, Leerraum und Wildcards, und sollen bei angereicherten Chunks nur die Originaltexte zählen? Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe, wie der Import Originaltext und Keywords speichert und was die vorhandene Textsuche leisten kann. Daraus leite ich die Regeln für `evaluate prepare-gold` ab.

## Codex

Ich empfehle **Groß- und Kleinschreibung zu ignorieren, Leerraum zu vereinheitlichen und bei angereicherten Chunks ausschließlich den Originaltext als Beleg zu werten**. Damit bilden Gold-Chunks ab, welche Quellpassagen der Chunk-Zuschnitt tatsächlich erhalten hat. Eine generierte Anreicherung kann die Suche verbessern, sollte aber keine zusätzliche Belegabdeckung erzeugen. [EVAL-09-R1 und R5](/D:/Src/RAG/requirements/EVAL-09.md:9)

| Aspekt | Vorgeschlagene Regel |
|---|---|
| **Großschreibung** | Beleg und Originaltext werden für den Vergleich Unicode-normalisiert und ohne Beachtung der Groß- und Kleinschreibung verglichen. Schreibvarianten wie `Völkerstämme` und `Voelkerstaemme` bleiben verschieden. |
| **Leerraum** | Aufeinanderfolgende Leerzeichen, Tabs und Zeilenumbrüche werden auf ein Leerzeichen reduziert. `die drei Teile` trifft damit auch über einen Zeilenumbruch hinweg. Silbentrennung und Satzzeichen bleiben erhalten. |
| **Wildcards** | `...` zwischen festen Passagen steht für beliebigen, auch leeren Text. Die festen Passagen müssen nach der Normalisierung wörtlich, in derselben Reihenfolge und vollständig in einem Chunk vorkommen. Für drei wörtliche Punkte würde ich `\...` vorsehen. `%` und `_` bleiben gewöhnliche Zeichen. |

**Beispiel:** `Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an` trifft auch bei anderer Großschreibung oder umgebrochenen Zeilen. Steht die erste Passage nur in der Keyword-Anreicherung und der Rest im Originaltext, zählt der Chunk nicht als Beleg. Steht der Beleg vollständig in zwei Original-Chunks, zählen beide IDs. Treffen mehrere Belege denselben Chunk, zählt seine ID für die Frage nur einmal. [EVAL-09-R5 und R6](/D:/Src/RAG/requirements/EVAL-09.md:13)

**Die offene Architekturfrage ist der Zugriff auf den Originaltext.** Die Importartefakte enthalten `source_text` und Anreicherung getrennt. Die Vector-API speichert den zusammengesetzten `chunktext`, und `GET /find` sucht mit `ILIKE` genau darauf. Die Suche kann daher Treffer aus der Anreicherung liefern und bei abweichendem Leerraum gültige Treffer übersehen. Auch das Abschneiden der ersten Zeile wäre keine verlässliche Regel für alle Importvarianten. [Importkonzept](/D:/Src/RAG/docs/8-4-importkonzept.md:142) · [Chunksuche](/D:/Src/RAG/Vector/vector_business.py:195)

Für den bestehenden Importablauf würde ich **die explizit ausgewählten Importartefakte des abgeschlossenen Bestands als Eingabe für `prepare-gold`** bevorzugen. Dort ist `source_text` bereits vorhanden. Dafür muss der Experimentator die vollständige, zum Set gehörende Artefaktsammlung bereitstellen und ihrem Dokumentstand zuordnen. Fehlt diese bei einem älteren Set, bleibt die Originaltext-Zuordnung für diesen Bestand offen. Soll `prepare-gold` dagegen allein mit der Set-ID auskommen, müsste die Vector-API Originaltexte gesondert speichern und zugänglich machen. Das wäre eine Änderung am Import- und Speichervertrag.

Die Matching-Regeln und die Wahl der Originaltextquelle sind damit Vorschläge zur Entscheidung. Ich habe keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere die vorgeschlagenen Matching-Regeln in Kapitel 5 und 6. Für prepare-gold sollen nur die Originaltexte aus den explizit ausgewählten Importartefakten des abgeschlossenen Bestands zählen. Noch nichts implementieren.

## Nutzer

voelkerstaemme und Völkerstämme sollen gleich behandelt werden. die regel zu leerraum und wildcards passt.

## Codex

Dann gilt für das Belegmatching: **`voelkerstaemme` und `Völkerstämme` sind gleichwertig.** Ich würde dafür die deutschen Umlautschreibweisen `ä`/`ae`, `ö`/`oe` und `ü`/`ue` im Beleg und im Chunktext jeweils auf dieselbe Vergleichsform bringen. Groß- und Kleinschreibung bleibt unerheblich.

Die bestätigten Regeln für Leerraum und Wildcards gelten weiter. Ein Zeilenumbruch innerhalb einer festen Passage zählt wie ein Leerzeichen. `...` erlaubt beliebigen oder leeren Text zwischen zwei festen Passagen. Alle festen Passagen müssen nach dieser Normalisierung in der vorgegebenen Reihenfolge im selben Chunk vorkommen.

Offen bleibt die Entscheidung, ob bei angereicherten Chunks ausschließlich der Originaltext zählt und woher `prepare-gold` ihn bezieht. Es wurden keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Bei angereicherten Chunks soll nur der Originaltext aus den Importartefakten zählen. Dokumentiere das zusammen mit den Regeln für Großschreibung, Umlaute, Leerraum und Wildcards in Kapitel 5 und 6. Noch nichts implementieren.

## Nutzer

ich habe nochmal nachgedacht, die belegtexte stammen aus dem originaltext und sind genau so geschrieben wie es im chunk steht, wir brauchen die umlaut-umwandlung nicht wirklich wenn dies die /find-schnittstelle und suche in der datenbank komplizierter machen würde

## Codex

Dann lassen wir die Umlautumwandlung weg. `Völkerstämme` und `Voelkerstaemme` bleiben unterschiedliche Schreibweisen. Da die Belege direkt aus dem Quelltext stammen, braucht `/find` dafür keine zusätzliche Suchlogik.

Die übrigen Regeln bleiben bestehen: Groß- und Kleinschreibung wird ignoriert, Leerraum wird vereinheitlicht, und `...` erlaubt beliebigen oder leeren Text zwischen festen Passagen. Die vorhandene `ILIKE`-Suche kann Kandidaten liefern. Ein Suchmuster mit wörtlichen Leerzeichen reicht bei abweichenden Zeilenumbrüchen allerdings nicht aus, um alle gültigen Treffer zu finden.

Offen bleibt, ob bei angereicherten Chunks nur der Originaltext als Beleg zählt. Das ist eine eigene Entscheidung, weil `/find` den kombinierten Text aus Anreicherung und Original durchsucht. Es wurden keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Bei angereicherten Chunks soll nur der Originaltext als Beleg zählen. Wie können wir dafür die bestehende /find-Schnittstelle nutzen, ohne den Import- und Speichervertrag zu ändern? Noch nichts implementieren.

## Nutzer

welche lösungsmöglichkeiten gibt es dafür? manche chunks haben gar keine anreicherung, weil das llm manchmal keine generiert

## Codex

Dass die Anreicherung **pro Chunk leer sein kann**, ist entscheidend. Der Import speichert entweder `Anreicherung + Zeilenumbruch + Originaltext` oder, bei leerer Anreicherung, den Originaltext direkt. Aus der Set-ID oder dem ersten Zeilenumbruch lässt sich deshalb nicht erkennen, wo der Originaltext beginnt. Pauschales Abschneiden könnte bei einem Chunk ohne Anreicherung echten Quelltext entfernen. [Importcode](/D:/Src/RAG/Ingest/pipeline.py:215)

| Lösung | Was sie für `evaluate prepare-gold` bedeutet |
|---|---|
| **Den gespeicherten `chunktext` vollständig durchsuchen** | Funktioniert mit der bestehenden Vector-API und mit gemischten Beständen. Eine Anreicherung kann allerdings einen Gold-Treffer erzeugen, etwa wenn die erste feste Passage nur in den Keywords und die zweite im Original vorkommt. Damit misst die Belegabdeckung den gespeicherten Gesamttext. |
| **Originaltexte aus den Importartefakten verwenden** | `prepare-gold` sucht in `source_text` und übernimmt die dort gespeicherten Chunk-IDs. Ob eine Anreicherung leer ist, spielt dabei keine Rolle. Datenbank und API bleiben wie bisher. Der Experimentator muss die vollständigen, zum importierten Dokumentstand passenden Artefakte auswählen. Für ältere Sets können diese fehlen. [Importkonzept](/D:/Src/RAG/docs/8-4-importkonzept.md:142) |
| **Die Grenze zum Originaltext mit jedem Chunk speichern** | Der Import speichert beispielsweise den Startoffset des Originaltexts. Bei leerer Anreicherung ist er `0`. `prepare-gold` kann damit den Originalteil aus dem gespeicherten Text prüfen. Das braucht eine Erweiterung des Import- und Speichervertrags. Bei älteren Chunks ohne Offset bleibt die Grenze unbekannt. |
| **Originaltext als eigenes Feld speichern und durchsuchen** | Die Vector-API kann gezielt im Originaltext suchen. Das unterstützt am klarsten einen Aufruf allein mit der Set-ID, kostet aber ein zusätzliches Textfeld sowie Änderungen an Schema, API und Import. Für vorhandene Sets braucht es eine Übernahme aus den Importartefakten oder einen Neuimport. |

**Für den jetzigen Stand würde ich die Importartefakte verwenden**, sofern sie für die vorgesehenen Sets vollständig vorliegen. So bleibt die Bedeutung der Belegabdeckung eindeutig: Sie misst, welche Originalpassagen der Chunk-Zuschnitt erhalten hat. Anreicherungen beeinflussen weiterhin, welche Chunks das Retrieval findet und welchen Kontext das Antwortmodell bekommt.

Falls `prepare-gold` künftig **allein mit der Set-ID** funktionieren soll, würde ich den Originaltext als eigenes Feld bevorzugen. Bis dahin würde ich bei fehlenden Importartefakten einen klaren Eingabefehler melden. Ein stiller Rückgriff auf den Gesamttext würde die Bedeutung der Belegabdeckung zwischen Läufen verändern.

Es wurden keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Verwende für prepare-gold den Originaltext aus den Importartefakten. Dokumentiere die Entscheidung und die vereinbarten Matching-Regeln in Kapitel 5, 6 und 10: ohne Umlautumwandlung, mit Leerraumnormalisierung und Wildcards. Noch nichts implementieren.

## Nutzer

ich entscheide mich dafür, auf dem gesamten chunk zu suchen und keine trennung zwischen original und anreicherung vorzunehmen. die beleg-texte sind vorraussichtlich hinreichend anders als etwa eine keyword-liste

## Codex (Zwischenmeldung)

Ich halte fest, dass `prepare-gold` den gesamten gespeicherten `chunktext` durchsucht. Dabei präzisiere ich die bestätigten Matching-Regeln in der Laufzeitsicht.

## Codex

`evaluate prepare-gold` durchsucht den **gesamten gespeicherten `chunktext`** des gewählten Embedding-Sets. Chunks mit und ohne Anreicherung werden gleich behandelt. Ein Treffer zählt, wenn alle festen Belegpassagen in der vorgegebenen Reihenfolge im selben Chunk vorkommen. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:207)

Die [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:311) hält auch die Matching-Regeln fest: Groß- und Kleinschreibung wird ignoriert, Leerraum vereinheitlicht und `...` erlaubt beliebigen oder leeren Text. Umlautschreibweisen bleiben erhalten. `/find` liefert Kandidaten, die anschließend am vollständigen Chunktext geprüft werden.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Zeige am Mittelmeer-Beleg konkret, welches Suchmuster `evaluate prepare-gold` an `/find` schickt und wie die anschließende Prüfung mit Zeilenumbrüchen und `...` umgeht. Reicht dafür die bestehende Schnittstelle? Noch nichts implementieren.

## Nutzer

Zeige am Mittelmeer-Beleg konkret, welches Suchmuster `evaluate prepare-gold` an `/find` schickt und wie die anschließende Prüfung mit Zeilenumbrüchen und `...` umgeht. Reicht dafür die bestehende Schnittstelle? Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe die Parameter von `/find` und des Chunk-Abrufs und leite daraus das konkrete Suchmuster für den Mittelmeer-Beleg ab.

## Codex

**Ja, die vorhandenen Endpunkte reichen für eine zweistufige Suche.** `/find` liefert Chunk-IDs als Kandidaten. `evaluate prepare-gold` lädt die zugehörigen Chunktexte und entscheidet anhand der fachlichen Matching-Regeln, welche IDs als Gold-Chunks zählen.

Für den Mittelmeer-Beleg in der Schreibweise der JSON-Referenzdatei:

```text
Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an
```

würde ich folgenden **dekodierten** `query`-Parameter an `/find` schicken:

```text
%Rings%um%das%mannigfaltig%gegliederte%Binnenmeer%siedelten%Voelkerstaemme%sich%an%
```

Der Aufruf ist `GET /find` mit `embedding_set_id` und diesem `query`-Wert. Der HTTP-Client kodiert die Prozentzeichen beim Aufbau der URL. Jedes `%` erlaubt beliebigen oder leeren Text. Das Muster toleriert daher auch Zeilenumbrüche zwischen Wörtern. Es lässt absichtlich zusätzliche Wörter an Stellen zu, an denen der Beleg nur Leerraum erlaubt. Genau deshalb sind die zurückgegebenen IDs zunächst Kandidaten. [Vector-API](/D:/Src/RAG/Vector/app.py:136) · [Datenbanksuche mit `ILIKE`](/D:/Src/RAG/Vector/vector_business.py:195)

**Die abschließende Prüfung** lädt jede ID über `GET /chunks/<chunk_id>` mit derselben Set-ID und prüft den vollständigen gespeicherten `chunktext`. Sie vereinheitlicht Groß- und Kleinschreibung und ersetzt zusammenhängenden Leerraum durch ein Leerzeichen. Dann sucht sie die drei festen Passagen wörtlich und in Reihenfolge. Nur **zwischen** diesen Passagen erlaubt `...` beliebigen oder leeren Text. [Chunk-Abruf](/D:/Src/RAG/Vector/app.py:68)

| Ausschnitt im Chunk | Ergebnis |
|---|---|
| `Rings um das` gefolgt von einem Zeilenumbruch und `mannigfaltig gegliederte Binnenmeer`, danach die übrigen Passagen | **Treffer.** Der Zeilenumbruch wird zu einem Leerzeichen. |
| `Rings um das sehr mannigfaltig gegliederte Binnenmeer`, danach die übrigen Passagen | **Nur Kandidat.** Das zusätzliche `sehr` unterbricht eine feste Passage. |
| Die erste Passage steht in Chunk A, die übrigen stehen nur in Chunk B | **Kein Treffer.** Alle Passagen müssen im selben Chunk stehen. |

Ein Detail bleibt für die Eingabesyntax offen: Das Abnahmebeispiel verwendet typografisch `…`, die JSON-Beispiele verwenden `...`. Für `prepare-gold` ist bisher `...` als Wildcard beschrieben. Ob auch `…` als Wildcard gelten soll, lässt sich im Client entscheiden. Dafür braucht es keine Änderung an der Vector-API. [EVAL-09-S3](/D:/Src/RAG/requirements/EVAL-09.md:32)

Die Schnittstelle wurde im Quelltext geprüft. Es wurde kein Suchlauf ausgeführt und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das konkrete Suchmuster und die anschließende Prüfung am Mittelmeer-Beleg in Kapitel 6.4. `...` und `…` sollen beide als Wildcard gelten. Nutze die bestehende Vector-API. Noch nichts implementieren.

## Nutzer

Dokumentiere das konkrete Suchmuster und die anschließende Prüfung am Mittelmeer-Beleg in Kapitel 6.4. `...` und `…` sollen beide als Wildcard gelten. Nutze die bestehende Vector-API. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 6.4 das konkrete `/find`-Muster und zeige, wie `prepare-gold` die Kandidaten am gespeicherten Chunktext prüft. Beide Auslassungszeichen werden als Wildcards dokumentiert.

## Codex

[Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:345) enthält jetzt das konkrete `/find`-Suchmuster für den Mittelmeer-Beleg und die anschließende Prüfung über `GET /chunks/<chunk_id>`.

`...` und `…` erzeugen dasselbe Suchmuster und erlauben beliebigen oder leeren Text zwischen festen Passagen. Das Beispiel zeigt auch, warum ein Zeilenumbruch innerhalb einer festen Passage zulässig ist, ein dort eingefügtes Wort den Kandidaten aber verwirft.

Der Dokumentdiff wurde geprüft. Die bestehende Vector-API bleibt unverändert. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie MLflow bei später ergänzten Metriken für frühere Läufe „nicht erhoben“ anzeigen kann. Reicht dafür die Standard-Vergleichsansicht mit Statusparametern? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie MLflow bei später ergänzten Metriken für frühere Läufe „nicht erhoben“ anzeigen kann. Reicht dafür die Standard-Vergleichsansicht mit Statusparametern? Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe, ob MLflow einen fehlenden Status in der Standardansicht ableitet und ob sich neue Statusparameter an abgeschlossenen Läufen ergänzen lassen.

## Codex

**Ja, die MLflow-Standardansicht reicht aus, wenn der Statusparameter bei früheren Läufen nachgetragen wird.** Ohne diesen Eintrag zeigt die Metriktabelle für den fehlenden Wert `NaN`. Die Oberfläche leitet daraus kein „nicht erhoben“ ab. Der bisherige Browser-Eignungstest hat gezeigt, dass ein expliziter Statusparameter im Abschnitt **Parameters** derselben Vergleichsseite sichtbar ist. [MLflow-Eignungstest](/D:/Src/RAG/changelog.md#mlflow-für-eval-10-lokal-erprobt)

Ich würde den Nachtrag **einmalig beim Einführen einer Metrik** vorsehen:

- Bei abgeschlossenen Läufen, für die feststeht, dass die neue Metrik damals nicht erhoben wurde, wird beispielsweise `Additional_status = nicht erhoben` ergänzt. Für die Metrik selbst wird kein Zahlenwert geschrieben.
- Neue Läufe speichern den Status bei der Veröffentlichung. Bei „gemessen“ speichern sie auch den Wert, einschließlich `0`. „Nicht bewertbar“ bleibt ein eigener Status.
- Der Nachtrag ergänzt nur fehlende Statusparameter. Einen vorhandenen Status oder Messwert lässt er bestehen. Ein fehlender Zahlenwert allein reicht als Grundlage für den Nachtrag nicht aus, weil die Kennzahl auch nicht bewertbar gewesen sein könnte.

Ich habe das Nachtragen mit **MLflow 3.19.0** in einer separaten SQLite-Testdatenbank geprüft. `MlflowClient.log_param` konnte den neuen Parameter direkt zur bestehenden Lauf-ID hinzufügen. Der Lauf blieb `FINISHED`, seine Abschlusszeit und der gespeicherte MRR blieben unverändert. Damit sind das Nachtragen und die Anzeige expliziter Parameter jeweils belegt. Die Browseransicht wurde für diesen Nachtrag nicht erneut geöffnet. [MLflow Client API](https://mlflow.org/docs/latest/api_reference/python_api/mlflow.client.html)

Damit genügt die Standardoberfläche. Offen bleibt die Festlegung, wie der einmalige Metadatennachtrag ausgelöst wird. Projektdateien und bestehende MLflow-Läufe wurden nicht geändert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den einmaligen Nachtrag von „nicht erhoben“ für frühere MLflow-Läufe in ADR 9.12 und Kapitel 6.4. Der Nachtrag soll bei Einführung einer Metrik explizit angestoßen werden. Noch nichts implementieren.

## Nutzer

Dokumentiere den einmaligen Nachtrag von „nicht erhoben“ für frühere MLflow-Läufe in ADR 9.12 und Kapitel 6.4. Der Nachtrag soll bei Einführung einer Metrik explizit angestoßen werden. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in ADR 9.12 und Kapitel 6.4, wann der Nachtrag angestoßen wird, welche Läufe er betrifft und welche Daten er ergänzt.

## Codex

[ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:366) und [Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:404) legen fest: Bei Einführung einer Metrik stößt der Experimentator den Statusnachtrag **einmalig und ausdrücklich** an. Er ergänzt „nicht erhoben“ nur bei abgeschlossenen Läufen, für die die fehlende Erhebung feststeht. Vorhandene Statusparameter, Messwerte und Abschlussdaten bleiben erhalten.

Kapitel 6.4 zeigt, wie die MLflow-Standardansicht den nachgetragenen Status unter **Parameters** ausweist. Der bisherige SQLite-Test ist im [Changelog](/D:/Src/RAG/changelog.md:21) festgehalten. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes den Umgang mit Fehlern bei evaluate run: Was passiert, wenn eine einzelne Frage fehlschlägt oder die Übergabe an MLflow nur teilweise gelingt? Wie soll eine Wiederholung ablaufen? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes den Umgang mit Fehlern bei evaluate run: Was passiert, wenn eine einzelne Frage fehlschlägt oder die Übergabe an MLflow nur teilweise gelingt? Wie soll eine Wiederholung ablaufen? Noch nichts implementieren.

## Codex

Ich würde **Bewertung und Veröffentlichung getrennt wiederholen**. Scheitert eine Frage technisch, wird die Bewertung neu ausgeführt. Scheitert erst die Übergabe an MLflow, wird mit demselben bereits berechneten Ergebnis weiterveröffentlicht.

| Fall | Vorgeschlagenes Verhalten |
|---|---|
| **Eine einzelne Frage scheitert technisch** | `evaluate run` bricht nach den regulären Wiederholungen des betroffenen Aufrufs ab und meldet die Frage, den Verarbeitungsschritt und, falls vorhanden, die Request-ID. Es veröffentlicht keinen vollständigen Versuchswert. Ein Mittelwert über die bis dahin erfolgreich bewerteten Fragen hätte eine andere Bewertungsbasis. |
| **Eine Frage liefert regulär keine Treffer oder `no_context`** | Der Lauf geht weiter. Bei vorhandenen Gold-Chunk-IDs ergibt eine leere Trefferliste einen gemessenen Beitrag von `0` für MRR und Recall. Ohne Gold-Chunk-IDs bleibt die Frage für diese beiden Metriken „nicht bewertbar“. |
| **Die Bewertung ist vollständig, die MLflow-Übergabe scheitert** | `evaluate` hält das vollständige Ergebnis vor der ersten Übertragung lokal zur Wiederaufnahme fest. Dazu gehören die berechneten Werte, Statusparameter, Konfiguration und die verwendete Artefaktkopie. Der MLflow-Lauf gilt erst als abgeschlossen, wenn alle erforderlichen Daten bestätigt sind. Teilweise veröffentlichte Läufe bleiben als unvollständig erkennbar. |

### Wiederholung

1. **Nach einem Bewertungsfehler** startet der Experimentator `evaluate run` erneut mit derselben Konfiguration und demselben Gold-Artefakt. Für die erste Fassung würde ich alle Fragen erneut bewerten. Eine Wiederaufnahme mitten im Fragensatz würde zusätzlich festlegen müssen, wann frühere Einzelresultate für denselben Lauf noch gültig sind.
2. **Nach einem MLflow-Fehler** stößt der Experimentator die Veröffentlichung des lokal gespeicherten Ergebnisses erneut an. Es gibt keine neuen RAG- oder Bewerteraufrufe. Der Client verwendet dieselbe MLflow-Lauf-ID, prüft die bereits gespeicherten Daten und ergänzt nur Fehlendes. Widersprechen vorhandene Daten dem lokalen Ergebnis, meldet er einen Konflikt. Das ist relevant, weil MLflow bei einem fehlgeschlagenen Sammelaufruf bereits einen Teil der Daten geschrieben haben kann. [MLflow REST API – Log Batch](https://mlflow.org/docs/latest/api_reference/rest-api.html)
3. **Bei verlorener Antwort auf die Laufanlage** braucht das lokale Ergebnis eine eindeutige Veröffentlichungskennung, die bereits bei der Anlage mitgegeben wird. Beim Wiederholen sucht der Client zuerst danach. So kann er einen bereits angelegten Lauf wiederfinden, auch wenn seine Lauf-ID noch nicht lokal gespeichert wurde. Ein bereits vollständig veröffentlichter Lauf gilt nach erfolgreichem Abgleich als erledigt.

Für die Abnahme würde ich **einen Fehler bei der zweiten Frage** und **einen Übertragungsabbruch nach den ersten MLflow-Schreibvorgängen** provozieren. Im ersten Fall darf kein abgeschlossener Vergleichslauf entstehen. Im zweiten muss die Wiederholung denselben Lauf mit denselben Werten vervollständigen. Es dürfen dabei weder neue Modellaufrufe noch ein zweiter MLflow-Lauf entstehen.

Das ist ein Entwurf für den Fehler- und Wiederholungsvertrag. Bedienform und Speicherformat für die Wiederaufnahme bleiben offen. Es wurde nichts geändert oder implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den Fehler- und Wiederholungsablauf in Kapitel 6.4 und die Abnahme in Kapitel 10: Bei Fragefehler neu bewerten, bei MLflow-Fehler das gespeicherte Ergebnis im selben Lauf vervollständigen. Noch nichts implementieren.

## Nutzer

bei technischen Fehlern wird der gesamte lauf neu gestartet. schon in mlflow vorhandene Teilergebnisse werden manuell gelöscht. die behandlung von "keine treffer" oder no_context passt so

## Codex (Zwischenmeldung)

Ich halte in Kapitel 6.4 fest, dass technische Fehler einen vollständigen Neustart erfordern und der Experimentator teilweise veröffentlichte MLflow-Läufe manuell löscht.

## Codex

[Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:410) hält fest: Bei einem technischen Fehler bricht `evaluate run` ab. Sind Teilergebnisse in MLflow angekommen, löscht der Experimentator den unvollständigen Lauf manuell. Beim Neustart werden alle Fragen erneut bewertet und die Ergebnisse in einem neuen MLflow-Lauf veröffentlicht.

Leere Trefferlisten und `no_context` bleiben reguläre fachliche Ergebnisse. Das Sequenzdiagramm und der [Changelog](/D:/Src/RAG/changelog.md:21) sind aktualisiert. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie MLflow lokal unter Podman betrieben wird und wo Laufdaten und Artefakte dauerhaft liegen. Vergleiche SQLite mit dem vorhandenen PostgreSQL. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie MLflow lokal unter Podman betrieben wird und wo Laufdaten und Artefakte dauerhaft liegen. Vergleiche SQLite mit dem vorhandenen PostgreSQL. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe die bestehende Podman- und PostgreSQL-Struktur und vergleiche, wie MLflow Laufdaten und Artefakte mit SQLite oder PostgreSQL dauerhaft ablegen kann.

## Codex

Ich empfehle **einen separaten MLflow-Container unter Podman mit SQLite und lokalem Artefaktspeicher**. Für den vorgesehenen Einzelplatzbetrieb mit `evaluate` als schreibendem Client reicht das aus. Der Experimentator kann frühere Läufe auch dann vergleichen, wenn `vectorpod`, RAG-API und Ollama gestoppt sind. [MLflow Self-Hosting](https://mlflow.org/docs/latest/self-hosting) · [Bestehende Verteilungssicht](/D:/Src/RAG/docs/7-verteilungssicht.md:86)

## Vorgeschlagener lokaler Betrieb

| Teil | Vorschlag |
|---|---|
| **Tracking-Dienst** | Ein eigener Container `mlflow-tracking` außerhalb von `vectorpod`. API und Weboberfläche sind vom Windows-Host beispielhaft über `http://127.0.0.1:5001` erreichbar. Der Container kann intern Port `5000` nutzen. Der Hostport `5000` ist bereits für den Reranker vorgesehen. [Portübersicht](/D:/Src/RAG/docs/7-verteilungssicht.md:122) |
| **Laufdaten** | Experimente, Laufstatus, Parameter einschließlich Metrikstatus und numerische Messwerte liegen in SQLite, beispielsweise unter `/var/lib/mlflow/mlflow.db`. |
| **Artefakte** | Die beim Lauf gespeicherte Kopie des Gold-Chunk-JSON und weitere Laufartefakte liegen beispielsweise unter `/var/lib/mlflow/artifacts`. MLflow nimmt Uploads entgegen und liefert Downloads über den Tracking-Server. `evaluate` braucht nur die Tracking-URI. [MLflow Tracking Server](https://mlflow.org/docs/latest/self-hosting/architecture/tracking-server) |
| **Dauerhafte Ablage** | Ein Podman Named Volume `mlflow-data` wird auf `/var/lib/mlflow` eingebunden. Bei einem Containerwechsel wird dasselbe Volume erneut eingebunden. Für eine Sicherung werden SQLite-Datenbank und Artefakte gemeinsam erfasst, im Einzelplatzbetrieb am einfachsten bei gestopptem Tracking-Dienst. |

## SQLite oder vorhandenes PostgreSQL?

| Kriterium | SQLite im MLflow-Container | Vorhandenes PostgreSQL in `vectorpod` |
|---|---|---|
| **Einrichtung** | Ein Tracking-Container und ein Datenvolume. | Separate Datenbank, etwa `mlflow_db`, und eigene Datenbankrolle im vorhandenen PostgreSQL. Zusätzlich braucht der Tracking-Container eine konfigurierte Verbindung zum Datenbankdienst. |
| **Lebenszyklus** | Laufhistorie und UI sind unabhängig vom Start und Umbau des RAG-Stacks verfügbar. | Der historische Vergleich hängt von `vectordb` ab. Beim Stopp von `vectorpod` verliert MLflow den Zugriff auf die Laufdaten. |
| **Schreiblast** | Passt zu einzelnen oder nacheinander ausgeführten Evaluationsläufen. | Bietet Vorteile, wenn mehrere Clients häufig gleichzeitig schreiben. [MLflow Backend Stores](https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/) |
| **Sicherung** | Datenbank und Artefakte liegen im selben Volume und lassen sich gemeinsam sichern. | Die Laufdaten lassen sich über den etablierten PostgreSQL-Dump sichern. Die MLflow-Artefakte brauchen weiterhin ein eigenes Volume und eine dazu passende Sicherung. Der bisherige Dump von `vector_db` würde die separate MLflow-Datenbank nicht enthalten. [Bestehender Sicherungsablauf](/D:/Src/RAG/README.md:231) |

Der maßgebliche Abnahmefall für EVAL-10 wäre, einen Lauf mitsamt Gold-Artefakt zu speichern, den Tracking-Container neu zu erstellen und **bei gestopptem `vectorpod`** sowohl den ursprünglichen Metrikwert und Status als auch das Artefakt wieder abzurufen. Das prüft die dauerhafte Ablage und die für den lokalen Betrieb gewünschte Unabhängigkeit.

Das ist ein Betriebsvorschlag. Die bisherige SQLite-Erprobung lief außerhalb von Podman. Ich habe keinen Container gestartet und keine Projektdateien geändert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere MLflow als separaten Podman-Container mit SQLite und persistentem Volume für Laufdaten und Artefakte in ADR 9.12 und Kapitel 7. Ergänze den Wiederanlauf als Qualitätsszenario in Kapitel 10. Noch nichts implementieren.

## Nutzer

Dokumentiere MLflow als separaten Podman-Container (name: mlflow) mit SQLite und persistentem Volume für Laufdaten und Artefakte in ADR 9.12 und Kapitel 7. Ergänze den Wiederanlauf als Qualitätsszenario in Kapitel 10. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze den Container `mlflow` mit SQLite und persistentem Volume in ADR 9.12 und Kapitel 7. Kapitel 10 erhält ein Szenario für den Wiederanlauf nach einem Containerwechsel bei gestopptem `vectorpod`.

## Codex

[ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:364) und [Kapitel 7](/D:/Src/RAG/docs/7-verteilungssicht.md:199) legen MLflow als separaten Podman-Container `mlflow` fest. Die SQLite-Laufdaten und Artefakte liegen gemeinsam im persistenten Named Volume `mlflow-data`. Für den Windows-Zugriff ist `127.0.0.1:5001` vorgesehen. Das CLI-Beispiel verwendet dieselbe Adresse.

[FUE-07](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:44) prüft nach Neuerstellung des Containers bei gestopptem `vectorpod`, ob Lauf-ID, ursprüngliche Messwerte, Statusparameter und das unveränderte Gold-Chunk-Artefakt weiterhin abrufbar sind.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert und kein Container gestartet.

### Vorschlag zum weiteren Vorgehen

> Ergänze als Nächstes das Testkonzept in Kapitel 8.1 für EVAL-09 und EVAL-10: prepare-gold, evaluate run und den Wiederanlauf von MLflow unter Podman. Welche Prüfungen laufen containerfrei, welche brauchen echte Dienste? Noch nichts implementieren.

## Nutzer

in der laufzeitsicht steht zu viel. "technische Fehler und neustart"  gehört zum evaluate-baustein in kapitel 5. Status für frühere MLFlow-Läufe wurde ich zum Baustein mlflow in kapitel 5 verlagern. das Aufruf-Beispiel für die cli gehört in ein entsprechendes kapitel in der übergreifenden README.md. Auch die textuellen Beschreibungen der schritte zu den diagrammen scheinen teilweise redundant, beschreibe dort nur dinge die das diagramm nicht deutlich macht

## Codex (Zwischenmeldung)

Ich kürze Kapitel 6.4 auf die Laufzeitdiagramme und ergänzende Details. Fehlerbehandlung und Statusnachtrag wandern zu den zuständigen Bausteinen in Kapitel 5, das CLI-Beispiel in die Projekt-README.

## Codex

[Kapitel 6.4](/D:/Src/RAG/docs/6-laufzeitsicht.md:309) zeigt jetzt die Sequenzdiagramme mit ergänzenden Erläuterungen zur Belegsuche und zu den Bewertungsregeln. Wiederholungen der dargestellten Schritte wurden gekürzt.

- [Technische Fehler und Neustart](/D:/Src/RAG/docs/5-bausteinsicht.md:256) stehen beim Baustein `evaluate`.
- Der [Statusnachtrag für frühere Läufe](/D:/Src/RAG/docs/5-bausteinsicht.md:266) steht beim MLflow-Baustein. ADR 9.12 verweist auf die neue Stelle.
- Das [CLI-Beispiel](/D:/Src/RAG/README.md:454) steht in der Projekt-README und ist als vorgesehene Bedienung gekennzeichnet.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Ergänze als Nächstes Kapitel 8.1 um die Abnahme für `evaluate prepare-gold`, `evaluate run` und MLflow. Ordne die Qualitätsszenarien den passenden Teststufen zu. Noch nichts implementieren.

## Nutzer

Ergänze als Nächstes Kapitel 8.1 um die Abnahme für `evaluate prepare-gold`, `evaluate run` und MLflow. Ordne die Qualitätsszenarien den passenden Teststufen zu. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ordne die Qualitätsszenarien in Kapitel 8.1 den vorhandenen Teststufen zu und ergänze die Abnahme über die beiden CLI-Einstiege und die MLflow-Vergleichsansicht.

## Codex

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:128) ordnet jetzt **FUE-01 bis FUE-07** den passenden Teststufen zu:

- **Unit- und CLI-Schnittstellentests** prüfen Belegmatching, Metrikberechnung, Ranglistenauswahl und Fehlerbehandlung.
- **Podman-Integration** prüft `evaluate prepare-gold` gegen die echte Vector-API und die Neuzuordnung nach einem Wiederholungsimport.
- **Optionale Modellintegration** prüft EVAL-09-S4 und S5 mit G-Eval und lokalem `gemma4:e4b`.
- **MLflow-Integration mit Browser** prüft den Vergleich veröffentlichter Läufe, den Statusnachtrag und den Wiederanlauf nach einem Containerwechsel.

Die durchgängige Abnahme verbindet `prepare-gold`, `run` und den Abruf in MLflow mit isolierten Testressourcen. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert und kein Abnahmetest ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Ergänze als Nächstes Kapitel 3 um `evaluate` und MLflow. Zeige, wo die Systemgrenze verläuft und welche Daten zwischen CLI, RAG-API, Vector-API, Ollama und MLflow ausgetauscht werden. Noch nichts implementieren.

## Nutzer

Ergänze als Nächstes Kapitel 3 um `evaluate` und MLflow. Zeige, wo die Systemgrenze verläuft und welche Daten zwischen CLI, RAG-API, Vector-API, Ollama und MLflow ausgetauscht werden. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 3 die Systemgrenze für `evaluate`, Ollama und MLflow und beschreibe die Datenflüsse über die beteiligten Schnittstellen. Die Änderung bleibt auf die Dokumentation beschränkt.

## Codex

[Kapitel 3](/D:/Src/RAG/docs/3-kontextabgrenzung.md:16) ordnet `evaluate`, RAG-API, Vector-API und den lokal betriebenen MLflow-Dienst innerhalb der Systemgrenze ein. Der Experimentator und Ollama liegen außerhalb.

Die [Datenflüsse der Referenzbewertung](/D:/Src/RAG/docs/3-kontextabgrenzung.md:54) zeigen, wie `prepare-gold` Kandidaten und Chunktexte von der Vector-API abruft, wie `run` die RAG-Schritte aufruft und welche Laufdaten, Statusparameter und Artefakte es an MLflow übergibt. Die Schnittstellen zu Ollama unterscheiden Import, Antwortgenerierung und Answer Correctness.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Prüfe EVAL-09 und EVAL-10 jetzt noch einmal auf Vollständigkeit und Konsistenz. Welche Entscheidungen fehlen noch, bevor wir mit der Implementierung von `evaluate` beginnen können? Noch nichts implementieren.

## Nutzer

für den technischen kontext brauche ich auch ein diagramm

## Codex (Zwischenmeldung)

Ich ergänze ein Mermaid-Diagramm im technischen Kontext, das die Systemgrenze und die Schnittstellen der Referenzbewertung sichtbar macht.

## Codex

[Kapitel 3.2](/D:/Src/RAG/docs/3-kontextabgrenzung.md:37) enthält jetzt ein Mermaid-Diagramm für den technischen Kontext. Es zeigt das System als Blackbox und die Zugänge über CLI, Browser und HTTP/JSON sowie die Dateiübergaben und die Verbindung zu Ollama.

Der Dokumentdiff wurde geprüft. Die Mermaid-Darstellung wurde nicht gerendert.

### Vorschlag zum weiteren Vorgehen

> Prüfe jetzt nochmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig und konsistent ist. Welche Punkte müssen wir vor der Implementierung noch klären? Noch nichts ändern.

## Nutzer

Prüfe jetzt nochmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig und konsistent ist. Welche Punkte müssen wir vor der Implementierung noch klären? Noch nichts ändern.

## Codex (Zwischenmeldung)

Ich prüfe die offenen Punkte aus der letzten Durchsicht erneut gegen die inzwischen festgelegten Entscheidungen und suche nach Widersprüchen zwischen Anforderungen, Architektursichten und Testkonzept.

## Codex

Die Architektur deckt den Ablauf von den Referenzdateien bis zum historischen MLflow-Vergleich ab. Gegenüber der letzten Prüfung sind die Ranglistenauswahl, das Belegmatching, G-Eval als Bewerter, der Statusnachtrag, der Neustart nach technischen Fehlern und der persistente MLflow-Betrieb geklärt. **Ein fachlicher Widerspruch und mehrere Schnittstellendetails bleiben vor der Implementierung offen.**

## Fachlich zu klären

1. **EVAL-09-S1 widerspricht der inzwischen festgelegten `top_k`-Regel.** S1 erwartet bei Recall@1 im ersten Lauf MRR `0,25`, weil ein Gold-Chunk auf Rang 2 für eine von zwei bewertbaren Fragen zählt. Mit der neuen Regel begrenzt `top_k = 1` auch die MRR-Rangliste. Rang 2 fällt heraus und der erwartete MRR ist `0`. Wenn die neue Regel gilt, muss S1 entsprechend angepasst werden. Der zweite Lauf bleibt bei MRR `0,5`. [EVAL-09-S1](/D:/Src/RAG/requirements/EVAL-09.md:20) · [Ranglistenregel](/D:/Src/RAG/docs/5-bausteinsicht.md:220)
2. **Answer Correctness vom Fragewert zum Laufwert festlegen.** G-Eval, `gemma4:e4b` und die Rubrik sind entschieden. Offen ist, ob der Laufwert als gleichgewichteter Mittelwert über alle Fragen berechnet wird und wie `no_context` eingeht. Die Ersatzantwort könnte von G-Eval regulär bewertet werden oder einen festgelegten Wert erhalten. Ebenfalls offen ist, wie der tatsächlich übergebene Quellenkontext bei langen Eingaben abgesichert wird, falls der Modellserver kürzt. Der Eignungstest mit festen Antworten belegt diese Integrationsfälle noch nicht. [ADR 9.14](/D:/Src/RAG/docs/9-architekturentscheidungen.md:407) · [Eignungstest](/D:/Src/RAG/docs/eignungstest-answer-correctness.md)
3. **Trefferauswahl für die Generierung beim Reranking-Vergleich festlegen.** Für MRR und Recall ist in beiden Modi dieselbe Grenze vereinbart. Für die Generierung bleibt die Beschreibung bei „ausgewählten Treffern“. Wenn der Reranker bis zu fünf Chunks zurückgibt, der Lauf ohne Reranking aber alle 20 Retrieval-Kandidaten an Generate übergibt, vergleicht Answer Correctness zugleich unterschiedliche Kontextmengen. Für den beabsichtigten Vergleich würde ich die Generierung in beiden Modi auf dieselbe jeweils bewertete Rangliste bis `top_k` stützen. [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:357)

## Schnittstellen vor der Umsetzung präzisieren

| Offener Punkt | Benötigte Festlegung |
|---|---|
| **Gold-Artefakt und Ausweis je Frage** | Das selbstständige Artefakt ist beschlossen. Es fehlen das verbindliche Schema v1, die Identität einer Frage, die Regeln für doppelte oder leere Einträge und der Umgang mit unbekannten Formatversionen. Außerdem braucht EVAL-09-R6 einen konkreten Ausweis der **einzelnen** Fragen ohne Gold-Chunk. Die gespeicherte Gesamtzahl allein reicht dafür nicht. [ADR 9.13](/D:/Src/RAG/docs/9-architekturentscheidungen.md:377) · [EVAL-09-R6](/D:/Src/RAG/requirements/EVAL-09.md:14) |
| **Wirksame Konfiguration und Bewertungsgrundlagen in MLflow** | Festlegen, welche kompakten Werte direkt im Standardvergleich stehen und welche vollständigen Daten als Artefakt vorliegen, etwa die Prompts, Referenzherkunft und Bewerterkonfiguration. Der Abgleich des Embedding-Modells ist beschrieben. Für Antwort- und Reranking-Modell sollte klar sein, wie die vom Dienst gemeldete Kennung erfasst wird und wie ein konfiguriertes, aber übersprungenes Modell ausgewiesen wird. [Versuchskonfiguration](/D:/Src/RAG/docs/5-bausteinsicht.md:222) · [EVAL-10-R2](/D:/Src/RAG/requirements/EVAL-10.md:10) |
| **Zusatzmetriken und expliziter Statusnachtrag** | Der Nachtrag ist fachlich geregelt. Offen bleiben der konkrete Einstieg, die Auswahl der betroffenen Lauf-IDs und die stabilen Schlüssel für Kennzahl und Status, auch bei einer geänderten Bewertungsdefinition. Für EVAL-09-R4 sollte feststehen, wie eine Zusatzmetrik eingebunden wird, damit dieselbe Veröffentlichung und derselbe Vergleichspfad greifen. [ADR 9.12](/D:/Src/RAG/docs/9-architekturentscheidungen.md:343) · [EVAL-09-S2](/D:/Src/RAG/requirements/EVAL-09.md:26) |
| **Unvollständige MLflow-Läufe auffindbar machen** | Der vollständige Neustart und das manuelle Löschen sind entschieden. Offen bleibt der Fall, in dem MLflow den Lauf anlegt, seine Antwort mit der Lauf-ID aber verloren geht. Der Experimentator braucht eine Möglichkeit, genau den unvollständigen Lauf eindeutig zu finden. [Fehler und Neustart](/D:/Src/RAG/docs/5-bausteinsicht.md:256) |

**Für den Implementierungsstart** würde ich zuerst S1 mit der `top_k`-Regel abgleichen, die Generierungsgrenze und den Umgang mit `no_context` festlegen und das JSON-Artefakt v1 abschließen. Für Belegmatching und MLflow-Betrieb sehe ich keine weitere Grundsatzentscheidung. Die vorhandene Vector-API und der separate MLflow-Container sind als Soll festgelegt. Ihre durchgängige Eignung ist in Kapitel 8.1 als Abnahme vorgesehen. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:128)

Ich habe lesend geprüft. Es wurden keine Dateien geändert und keine Tests ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Passe EVAL-09-S1 an die festgelegte top_k-Regel an: Bei top_k = 1 zählt Rang 2 auch für MRR nicht. Für die Generierung soll in beiden Laufmodi dieselbe bis top_k begrenzte Rangliste verwendet werden. Noch nichts implementieren.

## Nutzer

Passe EVAL-09-S1 an die festgelegte top_k-Regel an: Bei top_k = 1 zählt Rang 2 auch für MRR nicht. Für die Generierung soll in beiden Laufmodi dieselbe bis top_k begrenzte Rangliste verwendet werden. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich korrigiere den erwarteten MRR in EVAL-09-S1 und halte fest, dass Metriken und Generierung in beiden Laufmodi dieselbe bis `top_k` begrenzte Rangliste verwenden.

## Codex

[EVAL-09-S1](/D:/Src/RAG/requirements/EVAL-09.md:20) ist korrigiert: Bei `top_k = 1` zählt Rang 2 auch für MRR nicht. **MRR und Recall@1 betragen jeweils `0` im ersten und `0,5` im zweiten Experiment.**

Mit Reranking zählt die sortierte Ausgabe, ohne Reranking die Retrieval-Reihenfolge. `evaluate` begrenzt die jeweilige Liste auf `top_k` und verwendet sie in derselben Reihenfolge für MRR, Recall und Generierung. Das steht jetzt in der [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:220), der [Laufzeitsicht](/D:/Src/RAG/docs/6-laufzeitsicht.md:357) und als Prüfvorgabe im [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:139).

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie die Answer-Correctness-Werte je Frage zum Laufwert aggregiert werden und wie no_context dabei eingeht. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie die Answer-Correctness-Werte je Frage zum Laufwert aggregiert werden und wie no_context dabei eingeht. Noch nichts implementieren.

## Codex

Ich empfehle, **Answer Correctness als arithmetischen Mittelwert über alle Referenzfragen** zu berechnen. Jede Frage zählt gleich viel. Eine regulär generierte Antwort erhält den G-Eval-Wert. Bei `no_context` trägt die Frage den Wert **`0`** bei, und `evaluate` überspringt für diese Ersatzantwort den Bewerteraufruf.

| Ergebnis je Frage | Beitrag zum Laufwert |
|---|---|
| Antwort wurde generiert | G-Eval bewertet die Ist-Antwort anhand der Soll-Antwort und des verwendeten Quellenkontexts. |
| RAG-API meldet `no_context` | Der Client setzt den Fragewert auf `0` und hält `no_context` als Grund fest. |
| RAG-Aufruf oder G-Eval scheitert technisch | Der gesamte Lauf bricht nach der vereinbarten Fehlerregel ab. |

Der Referenzdatensatz erwartet für jede Frage eine fachliche Antwort. `no_context` ist eine reguläre und ehrliche Ersatzantwort, erfüllt aber dieses Bewertungsziel nicht. Würde man solche Fragen aus der Mittelung nehmen, könnte ein Experiment mit häufig leerem Kontext allein durch die Bewertung seiner wenigen beantworteten Fragen besser abschneiden.

Beispiel: Zwei generierte Antworten erhalten `0,8` und `0,6`, die dritte Frage endet mit `no_context`. Der Laufwert beträgt **`(0,8 + 0,6 + 0) / 3 ≈ 0,467`**. Enden alle Fragen mit `no_context`, ist das Laufergebnis **`0` mit Status „gemessen“**. Ich würde zusätzlich die Anzahl der `no_context`-Fragen je Lauf ausweisen, damit im Vergleich sichtbar ist, wie oft dieser Fall zum Ergebnis beigetragen hat.

**Die Gold-Chunk-Regel für MRR und Recall bleibt davon unabhängig.** Auch eine Frage ohne Gold-Chunk zählt für Answer Correctness. Wenn sie mit dem tatsächlich übergebenen Kontext beantwortet wurde, erhält sie regulär einen G-Eval-Wert.

Das ist der Vorschlag für die Aggregation. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so: Answer Correctness ist der Mittelwert über alle Fragen. no_context zählt als gemessene 0 ohne G-Eval-Aufruf. Weise die Anzahl der no_context-Fälle je Lauf in MLflow aus. Noch nichts implementieren.

## Nutzer

Dokumentiere das so: Answer Correctness ist der Mittelwert über alle Fragen. no_context zählt als gemessene 0 ohne G-Eval-Aufruf. Weise die Anzahl der no_context-Fälle je Lauf in MLflow aus. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze die Aggregationsregel für Answer Correctness und dokumentiere, wie `no_context` in den Laufwert und die MLflow-Ausgabe eingeht.

## Codex

[EVAL-09-R3](/D:/Src/RAG/requirements/EVAL-09.md:11) und [ADR 9.14](/D:/Src/RAG/docs/9-architekturentscheidungen.md:426) halten fest: **Answer Correctness ist der arithmetische Mittelwert über alle Referenzfragen.** `no_context` zählt als gemessene `0` ohne G-Eval-Aufruf. Enden alle Fragen mit `no_context`, bleibt der Laufwert `0` mit dem Status „gemessen“.

MLflow weist die Zahl der betroffenen Fragen je Lauf als `no_context_count` aus. Das [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:144) beschreibt die Prüfung gemischter Läufe und des Falls, dass alle Fragen `no_context` ergeben.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes das verbindliche JSON-Schema v1 für das Gold-Chunk-Artefakt: Pflichtfelder, eindeutige Frage-IDs und Umgang mit doppelten Einträgen oder unbekannten Formatversionen. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes das verbindliche JSON-Schema v1 für das Gold-Chunk-Artefakt: Pflichtfelder, eindeutige Frage-IDs und Umgang mit doppelten Einträgen oder unbekannten Formatversionen. Noch nichts implementieren.

## Codex

Ich empfehle **ein striktes, selbstständiges Schema v1**. Das Artefakt enthält die vollständigen Referenzinhalte und ihre Gold-Chunk-Zuordnung. `evaluate run` kann es ohne die ursprünglichen Referenzdateien prüfen und verwenden. Die folgende Fassung ist der vorgeschlagene verbindliche Vertrag.

## Pflichtfelder

| Ebene | Pflichtfelder und Regeln |
|---|---|
| **Artefakt** | `format_version` ist die Ganzzahl `1`. `created_at` ist ein UTC-Zeitstempel. `embedding_set_id` und `document_version` sind nichtleere Zeichenketten. `references` und `questions` sind nichtleere Listen. |
| **Referenzdatei** | Jeder Eintrag in `references` enthält `file` als Herkunftsangabe und `sha256` als Digest der ursprünglichen Dateibytes. Der Dateiname dient der Anzeige. Die Identität hängt am Digest, sodass ein anderer Ablagepfad sie nicht ändert. |
| **Frage** | `question_id`, `reference_sha256`, `question_index`, `kapitel`, `frage`, `antwort`, `belege` und `gold_chunk_ids`. Der Referenzdigest muss in `references` vorkommen. `question_index` ist die nullbasierte Position in der ursprünglichen Fragenliste. `kapitel`, `frage` und `antwort` sind nichtleere Zeichenketten. |
| **Beleg** | `belege` enthält mindestens einen Eintrag. Jeder Eintrag hat den vollständigen Belegtext in `text` und eine Liste eindeutiger, nichtleerer `chunk_ids`. `[]` bedeutet, dass der Beleg geprüft wurde und keinen vollständigen Treffer hatte. |

`gold_chunk_ids` ist die eindeutige Vereinigung aller Chunk-IDs aus den Belegen der Frage. `prepare-gold` bildet sie, `run` prüft sie. Belegabdeckung und Zahl bewertbarer Fragen werden aus dem Artefakt berechnet. So gibt es für diese Werte keine zweite, potenziell abweichende Angabe.

## Frage-IDs und Duplikate

Ich würde die Frage-ID als **`<Referenzdatei-SHA-256>:<question_index>`** bilden. Zwei Vorbereitungen mit denselben Referenzdateien erzeugen für dieselbe Frage dieselbe ID, auch bei anderem Embedding-Set oder anderer Reihenfolge der an `prepare-gold` übergebenen Dateien. Ändert sich der Inhalt einer Referenzdatei, ändern sich die IDs dieser Datei. Die ID bezeichnet damit eine Frage **in einem konkreten Referenzstand**.

- **Doppelt übergebene Referenzdatei:** Gleicher Digest führt zu einem Eingabefehler, auch bei unterschiedlichen Dateinamen.
- **Doppelte Frage:** Eine doppelte `question_id` oder ein identischer Frageeintrag aus Kapitel, Frage, Soll-Antwort und Belegen führt zu einem Eingabefehler. Gleicher Fragetext mit unterschiedlicher Soll-Antwort oder unterschiedlichen Belegen darf vorkommen. Dadurch bleiben bewusst unterschiedliche Bewertungsfälle möglich.
- **Doppelter Beleg innerhalb einer Frage:** Belegtexte, die nach den vereinbarten Matching-Regeln gleich sind, führen zu einem Eingabefehler. Dazu zählen etwa Unterschiede nur in Großschreibung, Leerraum oder der Schreibweise `...` gegenüber `…`. So zählt ein versehentlich wiederholter Beleg nicht doppelt in der Belegabdeckung. Derselbe Beleg darf zu unterschiedlichen Fragen gehören.
- **Mehrere Belege treffen denselben Chunk:** Das ist gültig. Die Chunk-ID darf bei jedem dazugehörigen Beleg stehen und erscheint genau einmal in `gold_chunk_ids`. Doppelte IDs innerhalb einer einzelnen gespeicherten ID-Liste sind ein Formatfehler.

## Validierung und Formatversion

`prepare-gold` prüft die Eingaben und das fertig erzeugte Artefakt vor der Freigabe. `run` prüft die Datei **vor RAG-Aufrufen und vor dem Anlegen eines MLflow-Laufs**. Fehlende Pflichtfelder, falsche Typen, unbekannte Felder und widersprüchliche Zuordnungen führen zu einem Eingabefehler mit Dateipfad und betroffenem Feld. Eine fehlende oder unbekannte `format_version` wird ausdrücklich abgelehnt. Eine spätere Migration wäre ein eigener Vorgang.

Damit bleiben **„Beleg geprüft, kein Treffer“** und **„Artefakt unvollständig“** eindeutig unterscheidbar. Die Prüfung deckt Format, Referenzzuordnung und Konsistenz ab. Ob das Artefakt noch zum aktuellen Chunkbestand derselben Set-ID passt, verantwortet wie vereinbart der Experimentator.

Ich habe keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das JSON-Schema v1 für das Gold-Chunk-Artefakt verbindlich in Kapitel 5, mit einem Beispiel sowie den Regeln für Frage-IDs, Duplikate und unbekannte Formatversionen. Noch nichts implementieren.

## Nutzer

das passt so nicht, die dateien sind schon fertig vorhanden und ich will die nicht neu erzeugen. eine beispieldatei @file:C:/Users/wnieb/OneDrive/RAG/mommsen_rag_gold_pg3060.json

## Codex (Zwischenmeldung)

Ich prüfe die vorhandene Beispieldatei und leite daraus ab, was `prepare-gold` direkt einlesen kann und welche Angaben erst im abgeleiteten Artefakt entstehen.

## Codex

Die vorhandenen Referenzdateien können als Eingabe für `evaluate prepare-gold` dienen. Mein Schemaentwurf bezog sich auf das **erzeugte Gold-Chunk-Artefakt**. In die Quelldateien musst du weder Frage-IDs noch eine Formatversion oder Chunk-IDs eintragen. Diese Angaben ergänzt das CLI beim Erstellen des separaten Artefakts.

Ich habe [mommsen_rag_gold_pg3060.json](C:/Users/wnieb/OneDrive/RAG/mommsen_rag_gold_pg3060.json:64) geprüft. Die Datei enthält **45 Fragen mit 85 Belegen** im vorhandenen Format `kapitel`, `frage`, `antwort`, `beleg`. Es gibt keine doppelten Fragetexte. An einer Stelle ist die Datei syntaktisch ungültig: In Zeile 64 enden `„Brüder"` und `„Vettern"` mit geraden Anführungszeichen, die der JSON-Parser als Ende der Antwort interpretiert. Mit `„Brüder“` und `„Vettern“` ließ sich die gesamte Datei einlesen. Ich habe das nur im Speicher geprüft. Dafür braucht es keine Neuerzeugung der Referenzen.

Für den Vertrag würde ich deshalb festhalten: **`prepare-gold` liest die vorhandenen Fragenlisten direkt**, meldet bei ungültigem JSON Dateiname, Zeile und Spalte und erzeugt bei gültiger Eingabe das versionierte Ausgabe-Artefakt. **`run`** prüft anschließend nur die Version und Konsistenz dieses Artefakts. Die Beispieldatei und das Projekt sind unverändert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das in Kapitel 5: prepare-gold liest die vorhandenen Fragenlisten unverändert ein und meldet JSON-Fehler mit Datei, Zeile und Spalte. Schema v1 und Frage-IDs gelten nur für das erzeugte Artefakt. Noch nichts implementieren.

## Nutzer

Dokumentiere das in Kapitel 5: prepare-gold liest die vorhandenen Fragenlisten unverändert ein und meldet JSON-Fehler mit Datei, Zeile und Spalte. Schema v1 und Frage-IDs gelten nur für das erzeugte Artefakt. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 5 den Eingabevertrag für die vorhandenen Fragenlisten und grenze ihn vom erzeugten Artefakt mit Schema v1 und Frage-IDs ab.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:216) hält fest: `prepare-gold` liest vorhandene JSON-Fragenlisten in ihrem bestehenden Format ein und lässt die Quelldateien unverändert. Bei einem JSON-Syntaxfehler bricht das CLI ab und meldet Datei, Zeile und Spalte.

Schema v1 und eindeutige Frage-IDs gelten ausschließlich für das erzeugte Gold-Chunk-Artefakt. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Konkretisiere jetzt in Kapitel 5 das Schema v1 für das erzeugte Gold-Chunk-Artefakt anhand der Mittelmeerfrage. Lege fest, wie Frage-IDs gebildet und Duplikate sowie unbekannte Versionen behandelt werden. Noch nichts implementieren.

## Nutzer

Konkretisiere jetzt in Kapitel 5 das Schema v1 für das erzeugte Gold-Chunk-Artefakt anhand der Mittelmeerfrage. Lege fest, wie Frage-IDs gebildet und Duplikate sowie unbekannte Versionen behandelt werden. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 5 den Schema-v1-Vertrag mit der Mittelmeerfrage als JSON-Beispiel und lege die Regeln für IDs, Duplikate und unbekannte Versionen fest.

## Codex

[Kapitel 5.3.6](/D:/Src/RAG/docs/5-bausteinsicht.md:220) beschreibt Schema v1 anhand der Mittelmeerfrage mit ihren vollständigen Referenzinhalten und einer beispielhaften Chunk-Zuordnung.

- **Frage-ID:** SHA-256 der ursprünglichen Referenzdatei plus nullbasierte Position in der Fragenliste. Dieselbe Datei und Position ergeben über mehrere Vorbereitungen hinweg dieselbe ID.
- **Duplikate:** Doppelte Referenzdateien, Frage-IDs, identische Frageeinträge und doppelte Belege innerhalb einer Frage führen zu einem Eingabefehler. Treffen mehrere Belege denselben Chunk, erscheint dessen ID in der Gold-Chunk-Liste einmal.
- **Versionen:** `run` weist fehlende oder unbekannte Formatversionen vor RAG-Aufrufen und vor der MLflow-Laufanlage zurück.

Das JSON-Beispiel wurde auf Lesbarkeit und Konsistenz geprüft. Die Referenzdateien wurden nicht geändert. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, welche Teile der wirksamen Konfiguration und Bewertungsgrundlagen direkt im MLflow-Vergleich sichtbar sein sollen und welche als Artefakt gespeichert werden. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, welche Teile der wirksamen Konfiguration und Bewertungsgrundlagen direkt im MLflow-Vergleich sichtbar sein sollen und welche als Artefakt gespeichert werden. Noch nichts implementieren.

## Codex

Ich empfehle: **Alles, was der Experimentator für die Einordnung zweier Läufe braucht, steht direkt im MLflow-Vergleich. Vollständige Texte und Details je Frage liegen als Artefakte beim Lauf.** So lassen sich Unterschiede erkennen, ohne für jeden Vergleich Dateien öffnen zu müssen.

## Direkt im MLflow-Vergleich

| Bereich | Sichtbare Werte |
|---|---|
| **Bewertungsgrundlage** | Kennung des Referenzstands, angegebener Dokumentstand, Embedding-Set-ID und eindeutige Kennung des verwendeten Gold-Chunk-Artefakts. Dazu die Zahl der Referenzfragen, die Zahl der für Retrieval bewertbaren Fragen und die Belegabdeckung als Anteil, etwa `85/100`. |
| **Wirksame RAG-Konfiguration** | Embedding-Modell, Suchmetrik, `num_results`, `top_k`, Reranking-Modus, wirksames Reranking-Modell und wirksames Antwortmodell. Bei ausgeschaltetem Reranking erscheint das Modell als „nicht angewendet“. Eine trotzdem konfigurierte Modellkennung bleibt in der vollständigen Konfiguration erhalten. |
| **Prompts und Bewertungsverfahren** | Kurze, stabile Kennungen für System- und Benutzerprompt sowie Version der Answer-Correctness-Rubrik, Bewertermodell und DeepEval-Version. Damit ist erkennbar, ob sich die Bewertungsmethode oder ein Prompt zwischen Läufen geändert hat. |
| **Ergebnisse** | Unter **Metrics** stehen MRR, Recall je `k`, Answer Correctness, `no_context_count` und gemessene Zusatzmetriken. Unter **Parameters** stehen die zugehörigen expliziten Statusparameter. Eine gemessene `0` bleibt als numerischer Wert sichtbar. |

Für Modellkennungen würde ich **die bestätigten wirksamen Werte** anzeigen, soweit der Dienst sie meldet. Bei einer reinen Ersatzantwort war kein Antwortmodell im Einsatz. Läuft ein ganzes Experiment in `no_context`, sollte der Vergleich daher die konfigurierte Modellkennung und den fehlenden Einsatz erkennen lassen. Die vorhandenen Mengenangaben bleiben dabei hilfreich.

## Als Artefakte beim Lauf

- **Verwendetes Gold-Chunk-Artefakt:** unveränderte Kopie mit Referenzdatei-Digests, Fragen, Soll-Antworten, Belegen und Gold-Chunk-IDs. Damit bleibt die genaue Bewertungsgrundlage auch nach einem Wiederholungsimport abrufbar.
- **Vollständige Laufkonfiguration:** Eingabekonfiguration und wirksame Werte einschließlich der vollständigen System- und Benutzerprompts, der Bewertungsrubrik und ihrer Version. Hier lässt sich auch festhalten, ob eine Modellkennung angefordert, vom Dienst bestätigt oder in diesem Lauf nicht angewendet wurde.
- **Ergebnisbericht je Frage:** Frage-ID, bewertete Rangliste, MRR- und Recall-Beitrag oder „nicht bewertbar“, Answer-Correctness-Wert, `no_context` und gegebenenfalls die G-Eval-Begründung. Ist-Antwort und der tatsächlich übergebene Quellenkontext machen die Antwortbewertung später nachvollziehbar. Damit ist auch konkret ausgewiesen, **welche** Fragen keinen Gold-Chunk hatten.

Für die noch offenen Kennungen würde ich **Inhaltsdigests** verwenden. Der Referenzstand ergibt sich aus den Digests der ausgewählten Referenzdateien, unabhängig von deren Auswahlreihenfolge. Die Kennung der konkreten Gold-Zuordnung bezieht sich auf das gespeicherte Artefakt. Für Prompts zählt jeweils der vollständige Vorlagentext. Damit bleiben in der Vergleichsansicht Referenzstand, konkrete Zuordnung und Promptänderungen unterscheidbar.

Das ist ein Vorschlag für die Ablage und Darstellung. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so in Kapitel 5 beim MLflow-Baustein: Welche Werte stehen direkt im Vergleich, welche Details werden als Artefakte gespeichert und wie werden die Kennungen gebildet? Noch nichts implementieren.

## Nutzer

Die Gold-chunk-artefakte brauche ich nicht. welche kennungen sind offen?

## Codex

Ich verstehe „die Gold-Chunk-Artefakte brauche ich nicht“ so, dass **MLflow keine Kopie** speichern soll. `evaluate run` verwendet die vorbereitete Datei weiterhin als Eingabe. Eine eigene Kennung für die Gold-Zuordnung wäre dann nur nötig, wenn du in MLflow später unterscheiden willst, welche konkrete Zuordnung ein Lauf verwendet hat.

Für den Vergleich sind noch diese Kennungen offen:

| Kennung | Was noch festzulegen ist |
|---|---|
| **Referenzstand** | Die einzelnen Dateien haben im Schema v1 bereits SHA-256-Digests. Offen ist eine gemeinsame Kennung für die ausgewählte Fragensammlung. Für den Vergleich würde ich einen lesbaren Namen und einen Digest der sortierten Dateidigests speichern. |
| **Generierungsprompts** | Die vollständigen System- und Benutzerprompts stehen in der Versuchskonfiguration. Offen ist, ob dafür kurze Namen oder Inhaltsdigests im Vergleich sichtbar sein sollen. Wenn du Prompts selten variierst, kann die vollständige Konfiguration genügen. |
| **Answer-Correctness-Verfahren** | Die Rubrik soll versioniert sein. Offen ist ihre konkrete Anfangskennung und ob eine geänderte Rubrik unter einem eigenen Metrikschlüssel erscheint. Das ist relevant, wenn sich durch die Änderung die Bedeutung des Scores ändert. |
| **Zusatzmetriken und ihre Statusparameter** | Für neue Kennzahlen fehlt noch ein einheitliches Namensschema. Metrikschlüssel und zugehöriger Statusparameter müssen sich auch beim Nachtrag für ältere Läufe eindeutig zuordnen lassen. |

**Bereits festgelegt** sind die Embedding-Set-ID, der manuell angegebene Dokumentstand und die Frage-IDs. Dafür braucht es keine weiteren Kennungen. Wenn du auf die MLflow-Kopie verzichtest, müssen wir die bisher dokumentierte Speicherung und den Artefaktabruf im Wiederanlauf-Szenario entsprechend anpassen. Ich habe noch nichts geändert.

### Vorschlag zum weiteren Vorgehen

> Ja, nur die Kopie in MLflow soll entfallen. Dokumentiere das und passe das Wiederanlauf-Szenario an. Für den Referenzstand reicht der Digest, für Prompts die vollständige Konfiguration. Noch nichts implementieren.

## Nutzer

Ja, nur die Kopie in MLflow soll entfallen. können wir für die kennungen etas ähnliches wie die embedding-set-ids machen, indem wir die experiment-configs entsprechend benennen und in mlflow den namen der experiment-config speichern? das risiko der abweichung wenn die config nachträglich verändert wird ist mir bewusst

## Codex

Ja. Ich würde der Experimentkonfiguration ein frei vergebenes Feld **`name`** geben, analog zur manuellen Vergabe der Embedding-Set-ID. `evaluate run` speichert diesen Namen in MLflow als Parameter `experiment_config_name`. So bleibt die Konfiguration im Vergleich sichtbar, auch wenn du die Datei verschiebst oder umbenennst.

Wenn du eine Konfiguration fachlich änderst, vergibst du für künftige Läufe einen neuen Namen, etwa `rom-cosine-top5-rerank-v2`. Zwei Läufe mit demselben Namen behaupten damit dieselbe Konfiguration. Die Verantwortung für diese Zuordnung liegt bei dir.

**Damit können separate Prompt-Kennungen entfallen.** Im MLflow-Vergleich bleiben zusätzlich die unmittelbar relevanten wirksamen Werte sichtbar, etwa Embedding-Set, Modelle, `num_results`, `top_k` und Reranking-Modus. Der Referenzstand und der Dokumentstand bleiben eigene Angaben, weil dieselbe Konfiguration mit verschiedenen Bewertungsgrundlagen verwendet werden kann. Recall@5 und Recall@10 behalten eigene Metrikschlüssel.

Die Gold-Chunk-Datei bleibt lokale Eingabe für `evaluate run`. **Die Kopie in MLflow entfällt.** Der Wiederanlauf-Nachweis prüft dann den Abruf von Lauf-ID, Konfigurationsname, Bewertungsgrundlagen, Status und Messwerten. Es wurden noch keine Dateien geändert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so: Die Versuchskonfiguration erhält ein frei vergebenes Feld `name`, das MLflow als `experiment_config_name` speichert. Entferne die Gold-Chunk-Kopie aus den MLflow-Vorgaben und passe FUE-07 an. Noch nichts implementieren.

## Nutzer

Dokumentiere das so: Die Versuchskonfiguration erhält ein frei vergebenes Feld `name`, das MLflow als `experiment_config_name` speichert. Entferne die Gold-Chunk-Kopie aus den MLflow-Vorgaben und passe FUE-07 an. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze das frei vergebene Konfigurationsfeld `name` und prüfe alle Soll-Verweise auf die Gold-Chunk-Kopie in MLflow, einschließlich FUE-07.

## Codex

Die [Versuchskonfiguration](/D:/Src/RAG/docs/5-bausteinsicht.md:279) enthält jetzt das frei vergebene Feld `name`. `evaluate` speichert es in MLflow als `experiment_config_name`. Bei fachlichen Änderungen vergibt der Experimentator für neue Läufe einen neuen Namen.

Das [Gold-Chunk-Artefakt](/D:/Src/RAG/docs/9-architekturentscheidungen.md:399) bleibt lokale Eingabe für `evaluate run`. Die Vorgabe, eine Kopie in MLflow abzulegen, wurde aus den betroffenen Sichten und dem Testkonzept entfernt. [FUE-07](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:44) prüft beim Wiederanlauf Lauf-ID, Konfigurationsname, Bewertungsgrundlagen, Statusparameter und ursprüngliche Messwerte.

Das JSON-Beispiel und der Dokumentdiff wurden geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie Zusatzmetriken in `evaluate` eingebunden werden, wie ihre Metrik- und Statusparameter in MLflow heißen und wie der Nachtrag für frühere Läufe angestoßen wird. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie Zusatzmetriken in `evaluate` eingebunden werden, wie ihre Metrik- und Statusparameter in MLflow heißen und wie der Nachtrag für frühere Läufe angestoßen wird. Noch nichts implementieren.

## Codex

Ich empfehle **eine interne Liste unterstützter Zusatzmetriken, eine explizite Auswahl in der Versuchskonfiguration und einen eigenen CLI-Befehl für den Statusnachtrag**. Damit bleibt `evaluate run` auf die Bewertung und Veröffentlichung des aktuellen Laufs beschränkt.

### Zusatzmetriken einbinden

Eine Zusatzmetrik wird in `evaluate` ergänzt und unter einem stabilen Schlüssel registriert. Sie erhält die bereits erfassten Ergebnisse pro Frage, etwa die bewertete Rangliste, Ist-Antwort und den Generierungsstatus. Für jede Metrik wird festgelegt, welche Fragen sie berücksichtigt, wie sie den Laufwert berechnet und wann sie „nicht bewertbar“ ist.

Die Versuchskonfiguration wählt Zusatzmetriken ausdrücklich aus:

```json
"additional_metrics": ["answer_length_chars_v1"]
```

Fehlt das Feld oder ist die Liste leer, werden nur die Pflichtmetriken erhoben. Ein unbekannter oder doppelt angegebener Schlüssel führt vor RAG-Aufrufen und MLflow-Laufanlage zu einem Eingabefehler. Die Metriken können in derselben Veröffentlichung wie MRR, Recall und Answer Correctness gespeichert werden. Ein externes Plugin-Format ist dafür zunächst entbehrlich.

### Namen und Status in MLflow

Für Zusatzmetriken würde ich den registrierten Schlüssel zugleich als **Metriknamen** verwenden und den Statusparameter daraus ableiten:

| Fall | **Metrics** | **Parameters** |
|---|---|---|
| Gemessen | `answer_length_chars_v1 = 142.5` | `answer_length_chars_v1_status = gemessen` |
| Nicht bewertbar | Kein Zahlenwert | `answer_length_chars_v1_status = nicht bewertbar` |
| Nicht erhoben | Kein Zahlenwert | `answer_length_chars_v1_status = nicht erhoben` |

Ein numerischer Wert von `0` wird regulär mit dem Status `gemessen` gespeichert. Ändert sich die fachliche Berechnung, erhält sie einen neuen Schlüssel, etwa `_v2`. Dadurch bleiben frühere Werte unter ihrer ursprünglichen Kennzahl vergleichbar. Die vorhandenen Schlüssel für Pflichtmetriken können bestehen bleiben, einschließlich der getrennten Recall-Schlüssel je `k`.

### Nachtrag ausdrücklich anstoßen

Ich würde den Nachtrag über einen separaten Unterbefehl mit **Metrikschlüssel und ausgewählten MLflow-Lauf-IDs** auslösen:

```powershell
python -m evaluate backfill-metric-status `
  --metric answer_length_chars_v1 `
  --run-id <frühere-lauf-id-1> `
  --run-id <frühere-lauf-id-2>
```

Mit der Auswahl bestätigt der Experimentator, dass die Metrik bei diesen abgeschlossenen Läufen nicht erhoben wurde. Der Befehl ergänzt den Status nur, wenn weder Statusparameter noch Messwert vorhanden sind. Ein bereits nachgetragener Status wird bei einer Wiederholung übersprungen. Ein vorhandener Messwert ohne Status wird als Abweichung gemeldet. Messwerte und Abschlussdaten bleiben erhalten. Reguläre `run`-Aufrufe lösen keinen Nachtrag aus.

Für die Abnahme genügt ein konkreter Vergleich: Einen Lauf abschließen, danach eine Zusatzmetrik einführen und einen zweiten Lauf mit ihr bewerten. Nach dem expliziten Nachtrag zeigt MLflow im früheren Lauf „nicht erhoben“ und im neuen Lauf den tatsächlichen Messwert samt Status. Das deckt **EVAL-09-S2 und EVAL-10-S1** über denselben Veröffentlichungs- und Vergleichspfad ab.

Das ist der vorgeschlagene Konfigurations- und Bedienvertrag. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so in Kapitel 5 und ADR 9.12: Auswahl über additional_metrics, stabile Metrikschlüssel mit _status und expliziter Nachtrag über backfill-metric-status für ausgewählte Lauf-IDs. Noch nichts implementieren.

## Nutzer

mir fehlt noch ein verständnis dafür, wie der Eintrag in additional_metrics dazu führen soll, dass auch werte dafür erzeugt und nach mlflow geschrieben werden.

## Codex

`additional_metrics` ist eine **Auswahlliste**. Jeder Eintrag verweist auf eine bereits in `evaluate` hinterlegte Berechnung. Die JSON-Datei legt fest, **welche** Berechnung läuft. Die Berechnung selbst steht im Python-Code.

Am Beispiel von `"additional_metrics": ["answer_length_chars_v1"]` läuft das so ab:

1. **Beim Start** löst `evaluate run` den Schlüssel `answer_length_chars_v1` in seiner Liste unterstützter Metriken auf. Dort ist hinterlegt, welche Python-Funktion diese Kennzahl berechnet. Ein unbekannter Schlüssel führt vor dem ersten RAG-Aufruf zu einem Eingabefehler.
2. **Während des Laufs** sammelt `evaluate` die Ergebnisse pro Frage, darunter die generierte Antwort und ihren Status. Die Zusatzmetrik verwendet diese ohnehin vorhandenen Daten.
3. **Nach der letzten Frage** ruft `evaluate` die ausgewählte Funktion auf. Für dieses Beispiel könnte sie die Zeichen der tatsächlich generierten Antworten zählen und daraus den Mittelwert bilden. Bei zwei Antworten mit 120 und 165 Zeichen gibt sie `142,5` mit dem Status `gemessen` zurück. Gab es ausschließlich `no_context`, gibt sie nach dieser Beispieldefinition `nicht bewertbar` zurück.
4. **Beim Veröffentlichen** verarbeitet derselbe MLflow-Adapter die Ergebnisse der Pflicht- und Zusatzmetriken. Er schreibt `answer_length_chars_v1 = 142,5` unter **Metrics** und `answer_length_chars_v1_status = gemessen` unter **Parameters**. Beim Status `nicht bewertbar` schreibt er nur den Statusparameter.

Der entscheidende Punkt: **Eine neue Zusatzmetrik braucht einmal ihre Berechnungsfunktion und einen registrierten Schlüssel.** Danach kannst du sie in beliebig vielen Versuchskonfigurationen per JSON auswählen. Der MLflow-Adapter braucht dafür keine Sonderlogik, weil er für jede Kennzahl denselben Vertrag verwendet: **Schlüssel, Status und bei einer Messung der numerische Wert**.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere in Kapitel 5 die Registrierung und Ausführung von `additional_metrics` samt Metrikschlüsseln und Statusparametern in MLflow. Ergänze den expliziten Statusnachtrag und das Beispiel `answer_length_chars_v1`. Noch nichts implementieren.

## Nutzer

welchen vorteil hat das, der die komplexität dahinter rechtfertigt? ich könnte auch einfach in evaluate den code anpassen und die metriken aufrufen die ich haben will

## Codex

Für deinen bisherigen Ablauf würde ich **Zusatzmetriken direkt im Code von `evaluate` aufrufen**. Der Vorteil einer Auswahl per `additional_metrics` wäre, mit demselben Code unterschiedliche Metriksätze pro Lauf zu wählen. Das lohnt sich etwa, wenn eine teure Metrik mit zusätzlichen Modellaufrufen nur für ausgewählte Versuche laufen soll. Wenn du eine Kennzahl einmal ergänzt und danach für alle neuen Läufe erhebst, bringt die Konfigurationsauswahl wenig.

Was sich trotzdem lohnt, ist **ein gemeinsamer Weg zur Veröffentlichung**. Jede Berechnung liefert ihren Metrikschlüssel, ihren Status und bei einer Messung den Wert. Derselbe MLflow-Code schreibt daraus den Zahlenwert und den zugehörigen Statusparameter. Eine neue Metrik braucht dann ihre Berechnung und einen Aufruf an der passenden Stelle. Das genügt für EVAL-09-R4, das die Erweiterung, Speicherung und Vergleichbarkeit zusätzlicher Metriken fordert.

Der **explizite Statusnachtrag** bleibt sinnvoll. Wenn du eine Kennzahl im Code ergänzt, kannst du für ausgewählte frühere Läufe einmalig „nicht erhoben“ nachtragen, damit MLflow den Unterschied zu „nicht bewertbar“ und `0` sichtbar macht.

Mein Vorschlag für die erste Fassung ist daher **direkte Aufrufe im Code, gemeinsame MLflow-Veröffentlichung und expliziter Statusnachtrag**. `additional_metrics` würde ich erst einführen, wenn die Auswahl pro Lauf einen konkreten Nutzen hat.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so: Zusatzmetriken direkt im Code aufrufen, gemeinsam in MLflow veröffentlichen und „nicht erhoben“ für frühere Läufe explizit nachtragen. Kein `additional_metrics` in der Konfiguration. Noch nichts implementieren.

## Nutzer

Dokumentiere das so: Zusatzmetriken direkt im Code aufrufen, gemeinsam in MLflow veröffentlichen und „nicht erhoben“ für frühere Läufe explizit nachtragen. Kein `additional_metrics` in der Konfiguration. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 5, wie Zusatzmetriken direkt im Code eingebunden und über denselben MLflow-Pfad veröffentlicht werden. Der explizite Statusnachtrag bleibt beim MLflow-Baustein beschrieben.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:315) legt fest, dass `evaluate run` Zusatzmetriken direkt im Code aufruft und sie über denselben MLflow-Pfad wie die Pflichtmetriken veröffentlicht. Die Versuchskonfiguration enthält kein Feld `additional_metrics`.

Bei Einführung einer Zusatzmetrik stößt der Experimentator den Nachtrag „nicht erhoben“ für die betroffenen früheren Läufe ausdrücklich an.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie ich einen unvollständigen MLflow-Lauf eindeutig finde, wenn MLflow ihn angelegt hat, aber die Antwort mit der Lauf-ID verloren geht. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie ich einen unvollständigen MLflow-Lauf eindeutig finde, wenn MLflow ihn angelegt hat, aber die Antwort mit der Lauf-ID verloren geht. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe, ob MLflow schon bei der Laufanlage eine Suchkennung speichern kann, die auch bei verlorener Antwort erhalten bleibt.

## Codex

`evaluate run` sollte **vor der MLflow-Laufanlage eine eindeutige Kennung für diesen Veröffentlichungsversuch erzeugen**, etwa eine UUID. Das CLI gibt sie vor dem Aufruf aus und übergibt sie bereits bei der Laufanlage als MLflow-Tag `evaluate_attempt_id`. Wenn MLflow den Lauf speichert und nur die Antwort verloren geht, lässt er sich über dieses Tag wiederfinden. MLflow unterstützt Tags direkt bei `create_run` und die Suche danach in der Oberfläche. [MLflow Client API](https://www.mlflow.org/docs/latest/api_reference/python_api/mlflow.client.html#mlflow.client.MlflowClient.create_run) · [MLflow-Laufsuche](https://mlflow.org/docs/latest/search-runs/)

Im betroffenen MLflow-Experiment filterst du nach der Kennung aus der CLI-Ausgabe:

```text
tags.evaluate_attempt_id = 'e287587f-a672-48d0-9261-e9bb415b9814'
```

- **Ein Treffer:** Prüfe den Laufstatus. Ist der Lauf unvollständig, löschst du ihn wie vereinbart manuell.
- **Kein Treffer:** Suche erneut, sobald der Tracking-Dienst erreichbar ist und die ursprüngliche Anfrage abgearbeitet sein kann. Eine leere Suche unmittelbar nach einem Timeout ist noch kein Beleg dafür, dass kein Lauf angelegt wurde.
- **Mehrere Treffer:** Das ist ein Konflikt. Das Tag dient der Suche. MLflow erzwingt dafür keine Eindeutigkeit. Deshalb sollte `evaluate` nach einem unklaren Ausgang der Laufanlage keinen zweiten Anlageaufruf für denselben Versuch senden.

Beim vollständigen Neustart bekommt `evaluate run` eine **neue** `evaluate_attempt_id`. Der frei vergebene Laufname und `experiment_config_name` können gleich bleiben. Die Kennung dient allein dazu, den betroffenen Veröffentlichungsversuch eindeutig zu finden.

Das ist der vorgeschlagene Ablauf. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so in Kapitel 5 und im Testkonzept: evaluate gibt die evaluate_attempt_id vor der MLflow-Laufanlage aus und übergibt sie als Tag, damit ich den Lauf bei verlorener Antwort finden und manuell löschen kann. Noch nichts implementieren.

## Nutzer

Dokumentiere das so in Kapitel 5 und im Testkonzept: evaluate gibt die evaluate_attempt_id vor der MLflow-Laufanlage aus und übergibt sie als Tag, damit ich den Lauf bei verlorener Antwort finden und manuell löschen kann. Noch nichts implementieren. als attempt_id will ich menschenlesbare timestamps, keine guids

## Codex (Zwischenmeldung)

Ich dokumentiere eine lesbare UTC-Zeitkennung und ergänze den Testfall, in dem MLflow den Lauf speichert, die Antwort mit der Lauf-ID aber verloren geht.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:327) legt fest, dass `evaluate` die `evaluate_attempt_id` **vor der MLflow-Laufanlage** als lesbaren UTC-Zeitstempel ausgibt, etwa `2026-12-22T14:26:24.123456Z`. Dieselbe Kennung wird beim Anlegen als Tag gespeichert. Geht die Antwort mit der Lauf-ID verloren, kannst du im betreffenden Experiment nach dem Tag filtern und den eindeutig gefundenen unvollständigen Lauf manuell löschen.

Das [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:148) beschreibt den Nachweis mit einer unterdrückten Antwort nach erfolgreicher Laufanlage. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie wir bei langen Eingaben sicherstellen, dass G-Eval den tatsächlich von Ollama verwendeten Quellenkontext bewertet. Was passiert, wenn Ollama den Prompt kürzt? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie wir bei langen Eingaben sicherstellen, dass G-Eval den tatsächlich von Ollama verwendeten Quellenkontext bewertet. Was passiert, wenn Ollama den Prompt kürzt? unterwelchen bedingungen passiert sowas überhaupt? Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe den aktuellen Generierungsaufruf und Ollamas Regeln für Kontextfenster und Kürzung. Daraus leite ich ab, welche Garantie `evaluate` für G-Eval braucht.

## Codex

Ich würde für `evaluate run` **stille Kontextkürzung bei beiden Modellaufrufen ausschließen**: bei der Antwortgenerierung und bei G-Eval. Passt eine Eingabe nicht in das verfügbare Kontextfenster, bricht der Lauf nach der vereinbarten Fehlerregel ab. Das ist ein technischer Fehler, kein `no_context` und keine gemessene `0`.

## Wann Ollama kürzt

Entscheidend ist das **tatsächlich verwendete Kontextfenster in Tokens**. Bei der Generierung zählen der gerenderte System- und Benutzerprompt, die Frage, die ausgewählten Chunktexte und die Tokens der Modellvorlage. Hinzu kommt der Platz für die Ausgabe einschließlich eventueller Denktokens. `top_k` begrenzt die Zahl der Chunks und gibt damit keine Token-Obergrenze vor. Das aktive Kontextfenster hängt von der Ollama-Konfiguration und den verfügbaren Ressourcen ab. [Ollama-Kontextlänge](https://docs.ollama.com/context-length)

Ollama 0.40.25 unterscheidet zwei Fälle:

| Fall | Was passieren kann |
|---|---|
| **Der fertige Prompt ist schon vor der Generierung zu lang.** | Bei aktivierter Kürzung kann der Runner Prompt-Tokens entfernen, bevor das Modell antwortet. Dabei können Teile der Quellenpassagen verloren gehen. |
| **Der Prompt passt zunächst, aber bei der Ausgabe wird das Fenster voll.** | Bei aktivierter Kontextverschiebung kann der Runner ältere Tokens aus dem aktiven Kontext verdrängen, um weiterzugenerieren. Ohne Verschiebung kann die Ausgabe am verbleibenden Budget enden. Eine begrenzte Ausgabe und eine gekürzte Eingabe sind zwei verschiedene Fälle. |

Der `/api/generate`-Handler dieser Version aktiviert `truncate` und `shift` standardmäßig, wenn die Felder fehlen. Der aktuelle RAG-Aufruf setzt keines der beiden Felder. Er gibt den aus den Chunks gebildeten Kontext zurück, aus dem allein sich eine Kürzung im Runner nicht ablesen lässt. Auch `prompt_eval_count` sagt nicht, **welche** Quellenpassagen das Modell behalten hat. [Ollama-Handler v0.40.25](https://github.com/ollama/ollama/blob/v0.40.25/server/routes.go#L712-L725) · [Ollama-Runner v0.40.25](https://github.com/ollama/ollama/blob/v0.40.25/llm/llama_server.go#L292-L341) · [RAG-Generierung](/D:/Src/RAG/rag/generation.py:27)

## Vorgeschlagener Vertrag für `evaluate`

- **Antwortgenerierung:** Für den Evaluationspfad `truncate: false` und `shift: false` als Felder auf oberster Ebene des Ollama-Requests vorsehen. Bei einem zu langen Prompt meldet `evaluate` Frage und Verarbeitungsschritt und bricht den Lauf ab. Es entfernt keine Chunks stillschweigend. Der Experimentator kann für einen neuen Lauf das Kontextfenster vergrößern oder `top_k` reduzieren. Ein kleineres `top_k` ändert zugleich die Bewertungsgrundlage von MRR und Recall. [Ollama-Requestfelder v0.40.25](https://github.com/ollama/ollama/blob/v0.40.25/api/types.go#L107-L113)
- **G-Eval:** Der Bewerter erhält denselben Quellenblock. Auch sein Ollama-Aufruf braucht die Garantie gegen Kürzung. Sein Prompt enthält zusätzlich Soll-Antwort, Ist-Antwort und Rubrik und kann deshalb überlaufen, obwohl die Antwortgenerierung erfolgreich war. Für DeepEval ist zu prüfen, wie der Ollama-Adapter die beiden Felder tatsächlich im Request setzt. Ein fehlgeschlagener Bewerteraufruf oder ein unvollständiges Urteil ist ein technischer Laufabbruch.
- **Abnahme:** Mit dem eingesetzten Ollama-Runner je einen passenden und einen absichtlich zu langen Prompt prüfen, für Antwortmodell und Bewerter getrennt. Beim passenden Lauf muss G-Eval genau den Quellenblock aus der Generierungsanfrage erhalten. Beim Überlauf darf kein abgeschlossener MLflow-Lauf veröffentlicht werden. Zusätzlich prüfen, dass beim Erreichen der Ausgabegrenze keine Kontextverschiebung erfolgt.

Der Vertrag verhindert, dass G-Eval Belege zur Verfügung hat, die dem Antwortmodell durch stille Kürzung entzogen wurden. Ich habe den Projektcode und den Quelltext der lokal installierten Ollama-Version geprüft. Die Grenzfälle wurden noch nicht am lokalen Runner ausgeführt. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Prüfe das lokal mit gemma4:e4b für Antwortgenerierung und G-Eval. Teste passende und zu lange Prompts und prüfe, ob truncate: false und shift: false bei Ollama ankommen. Noch nichts am Projekt ändern.

## Nutzer

Prüfe das lokal mit gemma4:e4b für Antwortgenerierung und G-Eval. Teste passende und zu lange Prompts und prüfe, ob truncate: false und shift: false bei Ollama ankommen. Noch nichts am Projekt ändern. prüfe auch ob ich immer noch die größe des kontextfenster für ollama konfiguriert habe

## Codex (Zwischenmeldung)

Ich prüfe die Ollama-Konfiguration und teste `gemma4:e4b` mit kurzen und zu langen Eingaben. Für G-Eval zeichne ich lokal auf, welche Felder tatsächlich bei Ollama ankommen. Das Projekt bleibt unverändert.

## Codex (Zwischenmeldung)

Das Modell lief ohne Testvorgabe mit 4096 Tokens Kontext. Mit den beiden Schutzfeldern lehnt Ollama die langen Eingaben ab. Beim kurzen G-Eval-Fall war mein Testlimit für die Ausgabe zu knapp. Ich wiederhole diesen Fall mit mehr Ausgabebudget.

## Codex

**Ollama verwendet für `gemma4:e4b` ohne Vorgabe im Request aktuell 4096 Tokens Kontext.** Ich habe keinen expliziten Override gefunden. `OLLAMA_CONTEXT_LENGTH` ist auf Prozess-, Benutzer- und Systemebene nicht gesetzt. Ollamas Serverlog meldet `OLLAMA_CONTEXT_LENGTH:0`, und beim Laden ohne `num_ctx` meldete `/api/ps` tatsächlich **4096**.

## Lokaler Grenztest

Ich habe Ollama **0.40.25** und DeepEval **4.3.7** verwendet. Für die Grenzfälle setzte ich das Kontextfenster nur im jeweiligen Testrequest auf **2048 Tokens**. `truncate: false` und `shift: false` standen dabei auf oberster Ebene des JSON-Requests.

| Pfad | Passender Prompt | Zu langer Prompt |
|---|---|---|
| **Antwortgenerierung · `/api/generate`** | HTTP 200. `gemma4:e4b` gab die erwartete Antwort. | HTTP 400. Ollama meldete **10.252 Tokens bei 2048 verfügbaren** und lieferte keine Antwort. |
| **G-Eval · `/api/chat`** | HTTP 200. G-Eval lieferte einen Score von `1,0` mit Begründung. | HTTP 400. Ollama meldete **10.532 Tokens bei 2048 verfügbaren**. G-Eval meldete einen Fehler und lieferte keinen Score. |

**Der unveränderte DeepEval-Adapter sendete beide Felder nicht.** Das zeigte der lokale HTTP-Mitschnitt. Für den geschützten G-Eval-Test ergänzte ein temporärer Loopback-Proxy die Felder vor der Weiterleitung an Ollama. Im Projekt müsste die Ollama-Anbindung von G-Eval diese Felder ausdrücklich mitsenden. Beim ersten kurzen Test endete die Ausgabe wegen meines Limits von 350 Tokens vor dem Bewertungs-JSON. Mit höherem Ausgabebudget war die Bewertung erfolgreich.

Auch der überlange Generierungsprompt **ohne** die beiden Felder erhielt auf diesem Runner HTTP 400. Eine stille Kürzung wurde hier also nicht beobachtet. Der Test belegt die Ablehnung zu langer Eingaben mit beiden Feldern. **Kontextverschiebung am Ende einer langen Ausgabe wurde nicht separat geprüft.**

[Rohdaten des lokalen Tests](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/context-probe-repeat-results.json)

Projektdateien und dauerhafte Ollama-Einstellungen wurden nicht geändert.

### Vorschlag zum weiteren Vorgehen

> Halte den lokalen Test im Changelog fest und dokumentiere in Kapitel 5 und 8.1, dass Generierung und G-Eval `truncate: false` und `shift: false` an Ollama senden und bei zu langem Prompt abbrechen. Noch nichts implementieren.

## Nutzer

Halte den lokalen Test im Changelog fest und dokumentiere in Kapitel 5 und 8.1, dass Generierung und G-Eval `truncate: false` und `shift: false` an Ollama senden und bei zu langem Prompt abbrechen. notiere ausserdem, dass für größere Top-K-Werte OLLAMA_CONTEXT_LENGTH angepasst werden muss. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich dokumentiere den Soll-Vertrag für beide Ollama-Aufrufe und halte im Changelog fest, was der lokale Test gezeigt hat. Die Kontextgröße beschreibe ich als Betriebsparameter, der bei größerem `top_k` ans tatsächliche Tokenbudget angepasst werden muss.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:279) legt fest, dass Generierung und G-Eval `truncate: false` und `shift: false` an Ollama senden. Ein zu langer Prompt führt zum technischen Abbruch des gesamten Laufs. Wenn ein größeres `top_k` das aktive Kontextfenster überschreitet, muss `OLLAMA_CONTEXT_LENGTH` an das Tokenbudget beider Aufrufe angepasst werden.

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:144) beschreibt die Abnahme für passende und zu lange Prompts sowie die Prüfung der tatsächlich gesendeten Felder. Der [Changelog](/D:/Src/RAG/changelog.md:21) hält den lokalen Test fest, einschließlich des temporären Proxys für G-Eval und der noch ungeprüften Kontextverschiebung an der Ausgabegrenze.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Prüfe jetzt auch die noch offene Kontextverschiebung an der Ausgabegrenze lokal mit `gemma4:e4b`. Was passiert mit und ohne `shift: false`, wenn das Kontextfenster während der Ausgabe voll wird? Noch nichts am Projekt ändern.

## Nutzer

Prüfe jetzt auch die noch offene Kontextverschiebung an der Ausgabegrenze lokal mit `gemma4:e4b`. Was passiert mit und ohne `shift: false`, wenn das Kontextfenster während der Ausgabe voll wird? Noch nichts am Projekt ändern.

## Codex (Zwischenmeldung)

Ich fülle das Kontextfenster mit derselben Eingabe in beiden Varianten und vergleiche Ollamas Abbruchgrund, Tokenzahlen und Runner-Logs. Die Testparameter gelten nur für die einzelnen Requests.

## Codex

**Mit `gemma4:e4b` stoppte Ollama lokal an der Kontextgrenze, unabhängig von `shift`.** Das Modell gab eine sichtbar abgeschnittene Antwort mit HTTP `200` und `done_reason: "length"` zurück. In den Runner-Logs war keine Kontextverschiebung sichtbar.

Das tatsächlich aktive Kontextfenster betrug **2048 Tokens**. Der Prompt benötigte **583 Tokens**, angefordert waren bis zu **2300 Ausgabetokens**. `truncate: false` war in allen Varianten gesetzt, damit der Test die Ausgabegrenze prüft.

| Endpunkt | Getestete Varianten | Ergebnis je Variante |
|---|---|---|
| `/api/generate` | `shift: false`, Feld weggelassen, `shift: true` | **1462 Ausgabetokens**, `done_reason: "length"` |
| `/api/chat` | `shift: false`, Feld weggelassen | **1462 Ausgabetokens**, `done_reason: "length"` |

**Für `evaluate` heißt das:** Ein erfolgreicher HTTP-Aufruf kann eine unvollständige Ausgabe liefern. Bei G-Eval kann die Grenze auch das Bewertungs-JSON abschneiden. Der Test zeigt das Verhalten des lokalen Runners. Ob `shift: false` auf einem Runner mit aktiver Kontextverschiebung einen Unterschied macht, ließ sich hier nicht nachweisen.

Der erste Versuch mit angeforderten `1024` Kontexttokens erreichte die Grenze nicht, weil der Runner tatsächlich `2048` verwendete. Für den maßgeblichen Lauf habe ich deshalb das aktive Fenster im Runner-Log geprüft und das Ausgabebudget erhöht. Der `/api/chat`-Test erfolgte direkt gegen Ollama. Projektdateien und dauerhafte Ollama-Einstellungen wurden nicht geändert.

[Rohdaten für `/api/generate`](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/shift-output-boundary-results.json) · [Rohdaten für `/api/chat`](/C:/Users/wnieb/AppData/Local/Temp/rag-eval09-judge-local/shift-chat-boundary-results.json)

### Vorschlag zum weiteren Vorgehen

> Halte den Test zur Ausgabegrenze im Changelog fest und dokumentiere in Kapitel 5 und 8.1, dass `evaluate` bei `done_reason: length` auch bei HTTP 200 abbricht. Noch nichts implementieren.

## Nutzer

Halte den Test zur Ausgabegrenze im Changelog fest und dokumentiere in Kapitel 5 und 8.1, dass `evaluate` bei `done_reason: length` auch bei HTTP 200 abbricht. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich dokumentiere den Abbruch bei `done_reason: length` für Generierung und G-Eval und halte die lokal beobachteten Ergebnisse an der Ausgabegrenze im Changelog fest.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:283) legt fest: Meldet Ollama bei der Antwortgenerierung oder bei G-Eval `done_reason: length`, bricht `evaluate` den gesamten Lauf **auch bei HTTP 200** als technischen Fehler ab.

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:147) sieht dafür getrennte Prüfungen vor. Eine abgeschnittene Antwort wird nicht an G-Eval weitergegeben, und auch syntaktisch gültiges Bewertungs-JSON führt bei diesem Abbruchgrund zu keinem abgeschlossenen MLflow-Lauf.

Der lokale Test mit `gemma4:e4b` ist im [Changelog](/D:/Src/RAG/changelog.md:21) festgehalten. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Prüfe jetzt nochmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig und konsistent ist und welche Punkte vor der Implementierung noch offen sind. Noch nichts ändern.

## Nutzer

Prüfe jetzt nochmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig und konsistent ist und welche Punkte vor der Implementierung noch offen sind. Noch nichts ändern.

## Codex (Zwischenmeldung)

Ich prüfe die inzwischen getroffenen Entscheidungen gegen EVAL-09 und EVAL-10 und unterscheide dabei offene Architekturfragen von Nachweisen, die erst bei der Umsetzung erbracht werden können.

## Codex

Die Architektur für **EVAL-09 und EVAL-10 ist im Grundsatz vollständig**. Gold-Chunk-Vorbereitung, bewertete Rangliste, Answer Correctness, Fehlerbehandlung und der persistente MLflow-Betrieb sind festgelegt. Den früheren Widerspruch in EVAL-09-S1 sehe ich nicht mehr: Bei `top_k = 1` zählt Rang 2 für keine der beiden Retrieval-Metriken. Die Generierung verwendet dieselbe begrenzte Liste. Es bleiben vor allem Lücken in den Schnittstellenverträgen.

## Vor der Implementierung klären

| Priorität | Offener Punkt | Was festzulegen ist |
|---|---|---|
| **1** | **Quellenkontext im Generierungsprompt absichern** | `truncate: false`, `shift: false` und der Abbruch bei `done_reason: length` sind festgelegt. Die Konfiguration erlaubt eigene Promptvorlagen, und die vorhandene RAG-Validierung akzeptiert Vorlagen ohne `{context}`. Für `evaluate run` sollte klar sein, dass der konfigurierbare Benutzerprompt den Quellenblock tatsächlich einbindet und dass die Schutzregeln für den Evaluationspfad gelten. Dieser Eingabevertrag sichert die Bewertungsgrundlage von G-Eval. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:275) · [Promptvalidierung](/D:/Src/RAG/rag/generation.py:72) |
| **2** | **Nicht bewertbare Fragen einzeln ausweisen** | EVAL-09-R6 verlangt, dass erkennbar ist, **welche Fragen** keinen Gold-Chunk haben. Das lokale Gold-Artefakt enthält die nötigen Daten, und MLflow erhält die Gesamtzahl bewertbarer Fragen. Es fehlt die Festlegung, wo der Experimentator den Status je Frage sieht, etwa in einem lokalen Ergebnisbericht oder direkt in der CLI-Ausgabe. Dafür ist keine Gold-Artefakt-Kopie in MLflow erforderlich. [EVAL-09-R6](/D:/Src/RAG/requirements/EVAL-09.md:14) · [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:220) |
| **3** | **MLflow-Datenvertrag vervollständigen** | `experiment_config_name`, der Dokumentstand und der Status pro Kennzahl sind beschlossen. Offen sind die konkret sichtbare Kennung des **Referenzstands** und der **Bezug zur verwendeten lokalen Gold-Zuordnung**, den FUE-05 weiterhin erwartet. Ebenso fehlt die verbindliche Liste der wirksamen Parameter in MLflow. Dazu gehört, wie ein konfiguriertes, aber übersprungenes Antwort- oder Reranking-Modell ausgewiesen wird und wo vollständige Prompts und Bewerterdaten nachvollziehbar bleiben. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:313) · [FUE-05](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:42) |
| **4** | **Bedienung des einmaligen Statusnachtrags festlegen** | Die Regeln stehen fest: explizit auslösen, nur ausgewählte abgeschlossene Läufe berücksichtigen und vorhandene Werte erhalten. Offen ist der reguläre Einstieg. Der frühere Vorschlag `evaluate backfill-metric-status --metric … --run-id …` würde Metrik und Lauf-IDs ausdrücklich benennen. Außerdem sollte der Vertrag festlegen, wie eine fachlich geänderte Metrik einen neuen Schlüssel erhält, damit historische Werte und Status dieselbe Bedeutung behalten. [MLflow-Baustein](/D:/Src/RAG/docs/5-bausteinsicht.md#status-für-frühere-mlflow-läufe-nachtragen) |
| **5** | **Abschluss eines MLflow-Laufs eindeutig markieren** | Neustart, Zeitstempel-Tag und manuelles Löschen sind geregelt. Für die Veröffentlichung sollte ausdrücklich feststehen, dass ein Lauf erst nach Bestätigung aller erforderlichen Schreibvorgänge als `FINISHED` gilt. Dann lässt sich bei verlorener Antwort auch entscheiden, ob der gefundene Lauf vollständig ist oder bereinigt werden muss. [Fehler und Neustart](/D:/Src/RAG/docs/5-bausteinsicht.md#technische-fehler-und-neustart) |

## Bei der Umsetzung nachzuweisen

- **G-Eval-Anbindung:** Der lokale Test belegte das Verhalten mit einem temporären Proxy. Der DeepEval-Standardadapter sendete die beiden Schutzfelder nicht. Die reguläre Anbindung muss daher nachweislich `truncate` und `shift` auf oberster Ebene senden und `done_reason: length` auswerten, bevor sie ein Urteil übernimmt. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:144)
- **Belegmatching und dauerhaftes Tracking:** Die bestehende Vector-API und das MLflow-Betriebsmodell sind als Soll festgelegt. Offen bleiben die durchgängigen Nachweise über `prepare-gold`, `run`, die Standard-Vergleichsansicht und den Containerwechsel mit persistentem Volume. Dazu gehört auch der Nachtrag einer tatsächlich erst später eingeführten Metrik. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:128) · [FUE-07](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:44)

Für den Implementierungsstart würde ich zuerst **den Promptvertrag, den Ausweis je Frage und den konkreten MLflow-Datenvertrag** abschließen. Für die Wahl des Trackers, der Gold-Artefaktstruktur oder des Bewertungsverfahrens sehe ich keine weitere Grundsatzentscheidung.

Ich habe lesend geprüft. Es wurden keine Dateien geändert und keine Laufzeittests ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Kläre zuerst den Promptvertrag für `evaluate run`: Wie stellen wir sicher, dass auch eigene Promptvorlagen den Quellenkontext tatsächlich an Ollama übergeben? Noch nichts implementieren.

## Nutzer

Kläre zuerst den Promptvertrag für `evaluate run`: Wie stellen wir sicher, dass auch eigene Promptvorlagen den Quellenkontext tatsächlich an Ollama übergeben? Noch nichts implementieren.

## Codex

Ich empfehle, dass `evaluate run` eigene Benutzerpromptvorlagen nur akzeptiert, wenn sie **genau einen wirksamen `{context}`-Platzhalter** und einen wirksamen `{question}`-Platzhalter enthalten. Den Systemprompt kann der Experimentator frei formulieren. An der bestehenden Aufteilung in `generation.system_prompt` und `generation.user_prompt` ändert sich dadurch nichts.

1. **Vor dem Lauf die Vorlage prüfen.** `evaluate run` prüft die tatsächlichen Formatfelder. `{{context}}` beispielsweise erzeugt den wörtlichen Text `{context}` und bindet deshalb keinen Quellenkontext ein. Unbekannte Felder und ungültige Formatierung führen ebenfalls vor den Modellaufrufen zu einem Konfigurationsfehler.
2. **Den Quellenblock einmal bilden und weiterreichen.** Die RAG-API setzt die ausgewählten Chunktexte in ihrer Reihenfolge zu einem Block zusammen. Sie setzt diesen Block beim Rendern der Vorlage in `{context}` ein und sendet den fertigen Prompt an Ollama. Nach erfolgreicher Generierung liefert sie denselben Block an `evaluate` zurück. G-Eval erhält diesen Block direkt aus der Generierungsantwort. [Kontextbildung](/D:/Src/RAG/rag/generation.py:57)
3. **Die Kontextgrenze absichern.** Die vereinbarten Schutzfelder `truncate: false` und `shift: false` gelten weiterhin für beide Modellaufrufe. Ein zu langer Prompt oder `done_reason: length` führt zum technischen Laufabbruch. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:279)

Eine zulässige eigene Vorlage wäre zum Beispiel:

```text
Beantworte die Frage anhand der folgenden Quellen.

<quellen>
{context}
</quellen>

Frage: {question}
```

**Der entscheidende Prüfnachweis liegt am Ollama-Aufruf.** Ein Schnittstellentest sollte zwei markierte Chunktexte verwenden und prüfen, dass sie im tatsächlich gesendeten `prompt` vollständig und in der richtigen Reihenfolge stehen. Anschließend prüft er, dass G-Eval exakt denselben Quellenblock erhält. Ein zweiter Fall mit `{{context}}` muss zeigen, dass der Lauf vor dem ersten Modellaufruf abbricht.

Das ist der vorgeschlagene Vertrag für `evaluate run`. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den Promptvertrag in Kapitel 5 und 8.1: genau ein wirksames `{context}` und ein wirksames `{question}`. Prüfe im Testkonzept, dass Ollama und G-Eval denselben Quellenblock erhalten. Noch nichts implementieren.

## Nutzer

ich habe doch den kontext schon im client, wenn ich die /evaluate-Endpunkte nutze, und nur diese geben doch alle für die metriken nötigen Zwischeergebnisse zurück bzw haben die nötigen parametrisierungs-möglichkeiten. habe ich da einen denkfehler?

## Codex

Ja, für den geplanten Ablauf verstehst du das richtig. **`evaluate run` hat die Treffer selbst und entscheidet, welche davon an die Generierung gehen.** Die `/evaluate`-Endpunkte sind dafür der passende Einstieg.

- **`/evaluate/retrieve`** liefert die geordneten Treffer mit Chunk-IDs und Texten. **`/evaluate/rerank`** liefert bei Bedarf die neu sortierte Auswahl. Der Client begrenzt die jeweilige Liste auf `top_k`, berechnet damit MRR und Recall und übergibt dieselbe Liste an Generate.
- **`/evaluate/generate`** nimmt diese Treffer, das Antwortmodell und die Promptvorlagen entgegen. Es liefert die Ist-Antwort und den daraus gebildeten Quellenblock. Der Client gibt diesen Block zusammen mit der Soll-Antwort aus dem Gold-Artefakt an G-Eval weiter.

Die Feinheit liegt beim **Rendern der Vorlage**. Der Client weiß, welche Chunks er an `/evaluate/generate` sendet. Die RAG-API setzt sie erst beim Rendern in den Ollama-Prompt ein. Für eigene Vorlagen genügt daher der vereinbarte Eingabevertrag: `evaluate run` prüft, dass die Vorlage einen wirksamen `{context}`-Platzhalter enthält. Die Schutzregeln gegen Kürzung greifen am Ollama-Aufruf.

**Dafür braucht der Client keinen zusätzlichen Endpunkt und keinen zweiten Weg zur Kontextbildung.** Der Test am Ollama-Aufruf soll belegen, dass die vorhandene Kette den vom Client ausgewählten Quellenblock vollständig weitergibt.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den Promptvertrag in Kapitel 5 und 8.1: Eigene Vorlagen brauchen einen wirksamen `{context}`-Platzhalter. Der Test prüft, dass Ollama und G-Eval denselben vollständigen Quellenblock erhalten. Noch nichts implementieren.

## Nutzer

ich bin noch nicht sicher ob ich verstehe was du vorschlägst. wie soll gebprüft werden, ob ollama und g-eval den selben context-Block bekommen?

## Codex

Die Gleichheit würde ich **in einem Schnittstellentest prüfen**, nicht bei jedem Experimentlauf. Der Test beobachtet zwei Übergaben und vergleicht den Quellenblock als Text.

1. **Bei der Antwortgenerierung:** Der Test gibt der RAG-API zwei feste Chunktexte, etwa `Quelle A\nQuelle B`. Er fängt den HTTP-Request an Ollama ab und prüft, dass dieser Block vollständig und in derselben Reihenfolge im gerenderten Prompt steht. Die RAG-API gibt den Block im Feld `context` zurück.
2. **Bei der Bewertung:** Der Test fängt den Aufruf von G-Eval ab und prüft, dass dessen `retrieval_context` genau diesen zurückgegebenen Block enthält, etwa `["Quelle A\nQuelle B"]`.

**Verglichen wird der Quellenblock.** Die vollständigen Prompts unterscheiden sich, weil G-Eval zusätzlich die Ist-Antwort, die Soll-Antwort und die Bewertungsrubrik erhält.

Im regulären Lauf übernimmt `evaluate run` einfach `context` aus der Antwort von `/evaluate/generate` und reicht ihn an G-Eval weiter. Der Schnittstellentest belegt die Gleichheit **an den Übergaben**. Die bereits festgelegten Schutzregeln am Ollama-Aufruf verhindern, dass ein überlanger oder abgeschnittener Aufruf als erfolgreiche Bewertung eingeht.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den Promptvertrag in Kapitel 5 und den Schnittstellentest in 8.1: Der Quellenblock im Ollama-Prompt muss mit dem an G-Eval übergebenen `context` aus `/evaluate/generate` übereinstimmen. Noch nichts implementieren.

## Nutzer

ich will gar nicht dass /evaluate/generate den Kontextblock zurückgibt, ich weiss ja wie der gebildet wird und habe alle dafür nötigen daten

## Codex

Ja, der Client kann den Quellenblock selbst bilden. **Meine Empfehlung, `context` aus der Antwort von `/evaluate/generate` zu übernehmen, ist dafür überflüssig.**

`evaluate run` und die RAG-API sollten dieselbe Python-Funktion zur Kontextbildung verwenden. Beide erhalten die geordnete, auf `top_k` begrenzte Trefferliste. Die Funktion wendet dieselben Regeln für leere Texte an und verbindet die übrigen Chunktexte in Reihenfolge. Die RAG-API setzt das Ergebnis in den Generierungsprompt ein. `evaluate` übergibt den aus derselben Liste gebildeten Block an G-Eval. Ein Schnittstellentest vergleicht den Quellenblock im tatsächlich gesendeten Ollama-Prompt mit dem `retrieval_context` für G-Eval. Im laufenden Betrieb braucht es dafür keinen Vergleich.

Das Entfernen von `context` aus der API-Antwort ändert den bestehenden HTTP-Vertrag. **Soll das Feld für alle Aufrufer entfallen, oder soll lediglich `evaluate run` unabhängig davon arbeiten?** Ich habe noch nichts geändert.

### Vorschlag zum weiteren Vorgehen

> Das Feld `context` soll für alle Aufrufer von `/evaluate/generate` entfallen. Dokumentiere die gemeinsame Kontextbildung in RAG-API und `evaluate` und passe den Schnittstellenvertrag an. Noch nichts implementieren.

## Nutzer

halte fest dass evaluate den context selber zusammenbaut. das context-feld aus dem generate-aufruf soll perspektivisch weg, aber ändere den schnittstellen-vertrag jetzt nicht. berücksichtge jedoch dass evaluate und neue tests das feld nicht nutzen dürfen

## Codex (Zwischenmeldung)

Ich dokumentiere die Kontextbildung aus der ausgewählten Trefferliste und ergänze die Prüfvorgabe, dass `evaluate` und neue Tests das Antwortfeld `context` nicht verwenden. Der bestehende HTTP-Vertrag bleibt bestehen.

## Codex

`evaluate run` bildet den Quellenblock für G-Eval selbst aus derselben geordneten, auf `top_k` begrenzten Trefferliste, die es an `/evaluate/generate` sendet. Das steht in der [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:275) und im [Laufzeitdiagramm](/D:/Src/RAG/docs/6-laufzeitsicht.md:383).

Das Antwortfeld `context` bleibt vorerst Teil des bestehenden HTTP-Vertrags. Seine spätere Entfernung ist vermerkt. **`evaluate` und neue Tests dürfen das Feld weder auswerten noch voraussetzen.** Der [Schnittstellentest](/D:/Src/RAG/docs/8-1-testkonzept.md:144) vergleicht stattdessen den tatsächlich an Ollama gesendeten Quellenblock mit dem an G-Eval übergebenen Block.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wie `evaluate` die einzelnen Fragen ohne Gold-Chunk als „nicht bewertbar“ ausweist. Reicht die CLI-Ausgabe oder brauchen wir einen lokalen Ergebnisbericht? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wie `evaluate` die einzelnen Fragen ohne Gold-Chunk als „nicht bewertbar“ ausweist. Reicht die CLI-Ausgabe oder brauchen wir einen lokalen Ergebnisbericht? Noch nichts implementieren.

## Codex

**Für EVAL-09-R6 reicht die CLI-Ausgabe.** Ich würde vorerst keinen separaten Ergebnisbericht einführen. Das lokale Gold-Chunk-Artefakt enthält bereits jede Frage mit ihrer ID und ihren `gold_chunk_ids`. Welche Fragen betroffen waren, lässt sich dort auch später anhand der leeren Listen nachvollziehen.

`evaluate run` sollte die betroffenen Fragen in der Abschlussübersicht mit **Fragetext und Frage-ID** ausweisen:

```text
Für MRR und Recall@5 bewertbar: 42 von 45 Fragen

Nicht bewertbar für MRR und Recall@5
- Welche Stellung nahmen die italischen Völker innerhalb des antiken Mittelmeerraums ein?
  Frage-ID: <Referenzdigest>:1
  Grund: kein Gold-Chunk im gewählten Embedding-Set
```

Diese Fragen bleiben aus beiden Retrieval-Mittelwerten ausgeschlossen. Eine Frage **mit** Gold-Chunk, dessen ID in der bewerteten Rangliste fehlt, zählt dagegen mit gemessener `0`. Für **Answer Correctness** gehen weiterhin alle Fragen in den Laufwert ein.

In MLflow würden weiterhin die **Belegabdeckung, die Zahl bewertbarer Fragen und die Metrikwerte mit ihren Statusparametern** stehen. Ein eigener lokaler Ergebnisbericht lohnt sich erst, wenn du später auch **tatsächliche Treffer, Einzelwerte oder G-Eval-Begründungen je Frage und Lauf** abrufen möchtest. Diese Informationen gehen über die Gold-Zuordnung hinaus.

Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das in Kapitel 5 und 8.1: Die CLI weist Fragen ohne Gold-Chunk mit Fragetext und Frage-ID als „nicht bewertbar“ für MRR und Recall aus. Die CLI-Ausgabe reicht, kein separater Ergebnisbericht. Noch nichts implementieren.

## Nutzer

Dokumentiere das in Kapitel 5 und 8.1: Die CLI weist Fragen ohne Gold-Chunk mit Fragetext und Frage-ID als „nicht bewertbar“ für MRR und Recall aus. Die CLI-Ausgabe reicht, kein separater Ergebnisbericht. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 5 den Ausweis je Frage und im Testkonzept die Prüfung der CLI-Ausgabe anhand von Fragetext und Frage-ID.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:281) legt fest, dass `evaluate run` jede Frage ohne Gold-Chunk mit Fragetext und `question_id` als **„nicht bewertbar für MRR und Recall@k“** ausweist. Dafür genügt die CLI-Abschlussübersicht.

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:144) prüft den Unterschied zu einer bewertbaren Frage ohne Gold-Treffer, die mit gemessener `0` in beide Mittelwerte eingeht.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes den MLflow-Datenvertrag: Wie weisen wir Referenzstand, verwendete Gold-Chunk-Zuordnung und wirksame Konfiguration im Vergleich aus, ohne das Gold-Chunk-Artefakt hochzuladen? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes den MLflow-Datenvertrag: Wie weisen wir Referenzstand, verwendete Gold-Chunk-Zuordnung und wirksame Konfiguration im Vergleich aus, ohne das Gold-Chunk-Artefakt hochzuladen? Noch nichts implementieren.

## Codex

Ich würde jeden MLflow-Lauf über **Referenzstand, konkrete Gold-Zuordnung und wirksame Konfiguration** beschreiben. Im Vergleich stehen dafür kurze Parameter. Die Gold-Chunk-Datei bleibt lokal.

| Frage beim Vergleich | MLflow-Parameter | Bedeutung |
|---|---|---|
| **Wurden dieselben Referenzfragen verwendet?** | `reference_dataset_id` | SHA-256 über die sortierte Liste der Referenzdatei-Digests aus dem Gold-Artefakt, in einer festgelegten Schreibweise. Derselbe Satz von Dateien ergibt dieselbe Kennung, auch bei anderer Auswahlreihenfolge oder einem anderen Embedding-Set. |
| **Welche konkrete Gold-Zuordnung lag zugrunde?** | `gold_artifact_sha256`, `gold_artifact_name`, `document_version`, `embedding_set_id` | Der Digest identifiziert die exakte lokale Datei. Der Dateiname hilft beim Auffinden. Dokumentstand und Set-ID geben den fachlichen Bezug an. Eine neu erzeugte Datei kann wegen ihres neuen Erstellungszeitpunkts einen anderen Digest haben, auch wenn ihre Chunk-Zuordnung gleich ist. |
| **Mit welchen Einstellungen lief das Experiment?** | `experiment_config_name`, `embedding_model`, `metric`, `num_results`, `top_k`, `reranking_enabled`, `reranker_model`, `answer_model` | Der frei vergebene Name bleibt die lesbare Kennung. Die übrigen Parameter zeigen die für den Vergleich entscheidenden Einstellungen direkt. Ein übersprungener Reranker wird als „nicht angewendet“ ausgewiesen. Beim Antwortmodell sollte erkennbar sein, wenn im gesamten Lauf wegen `no_context` keine Generierung stattfand. |
| **Wie wurde bewertet?** | Anzahl Referenzfragen, Anzahl für Retrieval bewertbarer Fragen, abgedeckte und gesamte Belege, Bewertermodell, Rubrik- und DeepEval-Version | Diese Angaben machen unterschiedliche Bewertungsgrundlagen sichtbar. MRR, Recall je `k`, Answer Correctness und `no_context_count` stehen unter **Metrics**. Die zugehörigen Statusparameter stehen unter **Parameters**. |

**Beispiel:** Zwei Läufe mit und ohne Reranking haben dieselbe `reference_dataset_id`, denselben `gold_artifact_sha256` und denselben Dokumentstand. Im Vergleich unterscheiden sich `experiment_config_name`, `reranking_enabled` und der Einsatz des Reranker-Modells. Nach einem Wiederholungsimport können die Referenzkennung und die Set-ID gleich bleiben, während der neue Dokumentstand und der Digest der neu vorbereiteten Gold-Datei sichtbar wechseln.

Für die **vollständigen Prompts** würde ich eine kleine Kopie der **wirksamen Versuchskonfiguration** als separates MLflow-Artefakt empfehlen. Sie enthält Konfigurationstexte und die Bewertungsrubrik, aber keine Fragen, Soll-Antworten, Belege oder Gold-Chunk-IDs. Damit lassen sich die tatsächlich verwendeten Prompts auch dann nachlesen, wenn die lokale Konfigurationsdatei später bearbeitet wird. Falls du auch diese Kopie weglassen willst, funktioniert der direkte Vergleich weiterhin. Die vollständige historische Konfiguration bleibt dann so lange abrufbar, wie du die entsprechend benannte lokale Datei aufbewahrst.

Das ist der vorgeschlagene Datenvertrag. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den MLflow-Datenvertrag so in Kapitel 5: Referenzstand, Gold-Zuordnung und wirksame Parameter im Vergleich, die vollständige Konfiguration als Laufartefakt. Das Gold-Chunk-Artefakt bleibt lokal. Noch nichts implementieren.

## Nutzer

Dokumentiere den MLflow-Datenvertrag so in Kapitel 5: Referenzstand, Gold-Zuordnung und wirksame Parameter im Vergleich, die vollständige Konfiguration als Laufartefakt. Das Gold-Chunk-Artefakt bleibt lokal. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze in Kapitel 5, welche Angaben direkt im MLflow-Vergleich stehen und was die vollständige Konfiguration als Laufartefakt enthält. Die Gold-Chunk-Datei bleibt lokal.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:325) beschreibt den MLflow-Datenvertrag. Im Standardvergleich sind Referenzstand, verwendete Gold-Zuordnung, wirksame Laufparameter, Bewertungsgrundlagen sowie Messwerte und Status sichtbar.

Die vollständige Konfiguration einschließlich Prompts und Bewertungsrubrik wird als Laufartefakt gespeichert. Die Gold-Chunk-Datei bleibt lokal. MLflow hält dazu Dateiname, Digest, Dokumentstand und Embedding-Set-ID fest.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes die konkrete Bedienung des Statusnachtrags: Wie rufe ich `evaluate backfill-metric-status` auf und wie wähle ich die betroffenen früheren MLflow-Läufe aus? Noch nichts implementieren.

## Nutzer

Kläre als Nächstes die konkrete Bedienung des Statusnachtrags: Wie rufe ich `evaluate backfill-metric-status` auf und wie wähle ich die betroffenen früheren MLflow-Läufe aus? Noch nichts implementieren.

## Codex

Ich würde den Nachtrag über **explizit ausgewählte MLflow-Lauf-IDs** auslösen. Du entscheidest, bei welchen früheren Läufen feststeht, dass die Kennzahl damals nicht erhoben wurde. Der Befehl durchsucht keine Experimente automatisch und leitet den Status nicht aus einem leeren Metrikfeld ab.

1. Öffne in MLflow das betreffende Experiment und kopiere aus den Laufdetails die **Run ID** jedes abgeschlossenen Laufs, den du ergänzen willst.
2. Rufe den Befehl mit dem **exakten Metrikschlüssel** und je Lauf einem `--run-id` auf. Die IDs hier sind Beispiele.

```powershell
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5001'

python -m evaluate backfill-metric-status `
  --metric answer_length_chars_v1 `
  --run-id '0123456789abcdef0123456789abcdef' `
  --run-id 'fedcba9876543210fedcba9876543210'
```

Der Befehl setzt bei einem Lauf mit Status `FINISHED` den Parameter `answer_length_chars_v1_status` auf **„nicht erhoben“**, sofern für die Kennzahl weder ein Statusparameter noch ein Messwert vorhanden ist. Bereits vorhandene Statusparameter bleiben bestehen. Ein Messwert ohne Status wird als Abweichung gemeldet. Unbekannte Lauf-IDs und nicht abgeschlossene Läufe werden als Fehler gemeldet. Die Ausgabe nennt je Lauf-ID, ob ein Status ergänzt, der Lauf übersprungen oder ein Fehler festgestellt wurde.

Anschließend kannst du den früheren und den aktuellen Lauf in MLflow vergleichen. Unter **Parameters** steht beim früheren Lauf „nicht erhoben“. Unter **Metrics** erscheint beim aktuellen Lauf der tatsächlich gemessene Wert. Ein erneuter Aufruf mit denselben IDs lässt bereits ergänzte Statusparameter bestehen.

Das ist der vorgeschlagene Bedienvertrag. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere den Statusnachtrag in Kapitel 5 und das Aufrufbeispiel in der README.md: `evaluate backfill-metric-status` mit `--metric` und wiederholbarem `--run-id` für explizit ausgewählte abgeschlossene Läufe. Noch nichts implementieren.

## Nutzer

Dokumentiere den Statusnachtrag in Kapitel 5 und das Aufrufbeispiel in der README.md: `evaluate backfill-metric-status` mit `--metric` und wiederholbarem `--run-id` für explizit ausgewählte abgeschlossene Läufe. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze den Befehlsvertrag beim MLflow-Baustein und das PowerShell-Beispiel mit zwei ausdrücklich ausgewählten Lauf-IDs in der README.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:359) dokumentiert `evaluate backfill-metric-status` mit `--metric` und wiederholbarem `--run-id`. Der Befehl bearbeitet ausdrücklich ausgewählte Läufe mit Status `FINISHED` und ergänzt „nicht erhoben“ nur, wenn weder Status noch Messwert vorhanden sind.

Die [README](/D:/Src/RAG/README.md:486) zeigt, wo du die Lauf-IDs in MLflow findest und wie du zwei davon im PowerShell-Aufruf übergibst.

Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes, wann ein MLflow-Lauf als FINISHED markiert wird und wie wir vor dem Abschluss prüfen, dass alle Laufdaten und das Konfigurationsartefakt gespeichert sind. Noch nichts implementieren.

## Nutzer

Kläre als Nächstes, wann ein MLflow-Lauf als FINISHED markiert wird und wie wir vor dem Abschluss prüfen, dass alle Laufdaten und das Konfigurationsartefakt gespeichert sind. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich prüfe, welche MLflow-Operationen für das Schreiben, Rücklesen und Abschließen eines Laufs verfügbar sind. Daraus leite ich die Abschlussregel für `evaluate run` ab.

## Codex

**`evaluate run` setzt einen MLflow-Lauf erst auf `FINISHED`, wenn die Bewertung vollständig ist und der Client die veröffentlichten Daten samt Konfigurationsartefakt erfolgreich aus MLflow zurückgelesen und abgeglichen hat.**

1. **Bewertung abschließen.** `evaluate` berechnet alle Ergebnisse und stellt die erwarteten Laufdaten sowie das vollständige Konfigurationsartefakt zusammen. Scheitert eine Frage technisch, legt der Client keinen MLflow-Lauf an.
2. **Lauf anlegen und synchron schreiben.** Der neue Lauf steht zunächst auf `RUNNING`. `evaluate` schreibt die Parameter, Statuswerte und numerischen Metriken und lädt das Konfigurationsartefakt hoch. MLflow kann bei einem fehlgeschlagenen Sammelaufruf bereits einen Teil der Daten gespeichert haben. [MLflow REST API – Log Batch](https://mlflow.org/docs/latest/api_reference/rest-api.html)
3. **Vollständigkeit prüfen.** `evaluate` liest den Lauf über seine Lauf-ID zurück und gleicht die erwarteten Parameter, Statuswerte und Messwerte ab. Dabei prüft es beispielsweise, dass eine gemessene `0` vorhanden ist und für eine „nicht bewertbare“ Kennzahl kein Zahlenwert geschrieben wurde. Das Konfigurationsartefakt lädt es über MLflow herunter und vergleicht den Inhalt bytegenau mit der hochgeladenen Datei. Eine Dateiliste allein belegt nur, dass der Pfad sichtbar ist. [MLflow Client API](https://mlflow.org/docs/latest/api_reference/python_api/mlflow.client.html)
4. **Abschluss bestätigen.** Erst nach erfolgreichem Abgleich setzt `evaluate` den Lauf auf `FINISHED`. Das CLI meldet Erfolg, sobald MLflow den Abschluss bestätigt oder der Status beim Rücklesen als `FINISHED` feststeht. [MLflow Client API – `set_terminated`](https://mlflow.org/docs/latest/api_reference/python_api/mlflow.client.html#mlflow.client.MlflowClient.set_terminated)

**Bei einem Fehler vor dem Abschluss** meldet `evaluate` die Lauf-ID, sofern bekannt, und die `evaluate_attempt_id`. Ein teilweise gespeicherter Lauf wird nicht als `FINISHED` markiert. Du löschst ihn wie vereinbart manuell und startest die Bewertung vollständig neu.

**Geht nur die Antwort auf den Abschlussaufruf verloren**, liest `evaluate` den Status derselben Lauf-ID zurück. Steht er auf `FINISHED`, ist der bereits geprüfte Lauf abgeschlossen. Ist MLflow für die Prüfung unerreichbar, meldet das CLI den Abschluss als **unbestätigt**. Vor dem Löschen prüfst du den Status des gefundenen Laufs.

Ich habe die MLflow-Schnittstellen geprüft. Es wurden keine Dateien geändert und nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere das so in Kapitel 5 und 8.1: FINISHED erst nach Rücklesen und Abgleich der Laufdaten und des Konfigurationsartefakts. Bei verlorener Abschlussantwort den Status derselben Lauf-ID prüfen. Noch nichts implementieren.

## Nutzer

Dokumentiere das so in Kapitel 5 und 8.1: FINISHED erst nach Rücklesen und Abgleich der Laufdaten und des Konfigurationsartefakts. Bei verlorener Abschlussantwort den Status derselben Lauf-ID prüfen. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze die Abschlussregel in Kapitel 5 und die Prüffälle für unvollständige Speicherung und eine verlorene Abschlussantwort in Kapitel 8.1.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:345) legt fest, dass `evaluate` einen MLflow-Lauf erst nach dem Rücklesen und Abgleich der Laufdaten und des bytegenau geprüften Konfigurationsartefakts auf `FINISHED` setzt.

Geht die Abschlussantwort verloren, prüft `evaluate` den Status **derselben Lauf-ID**. Ist die Prüfung technisch nicht möglich, meldet das CLI den Abschluss als unbestätigt.

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:156) enthält die zugehörigen Prüffälle. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Prüfe jetzt noch einmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig, konsistent und bereit für die Implementierung ist. Welche Punkte sind noch offen? Noch nichts ändern.

## Nutzer

Prüfe jetzt noch einmal, ob die Architektur für EVAL-09 und EVAL-10 vollständig, konsistent und bereit für die Implementierung ist. Welche Punkte sind noch offen? Noch nichts ändern.

## Codex (Zwischenmeldung)

Ich prüfe die Entscheidungen und Abnahmeszenarien erneut und unterscheide dabei echte Widersprüche, offene Schnittstellendetails und ausstehende Laufzeitnachweise.

## Codex

**Die Architektur ist bereit für die Implementierung.** Der Soll-Ablauf deckt EVAL-09 und EVAL-10 ab, von der Gold-Chunk-Vorbereitung über die Bewertung bis zum dauerhaften MLflow-Vergleich. Ich sehe keinen fachlichen Widerspruch mehr wie den früheren MRR-Fall bei `top_k = 1`. Vor der Abnahme bleiben zwei Schnittstellendetails und eine Lücke im Testkonzept.

| Offener Punkt | Was noch festzulegen ist |
|---|---|
| **Eigene Promptvorlagen verbindlich prüfen** | Kapitel 5 fordert, dass die Vorlage den Quellenblock über `{context}` einbindet. Die bestehende RAG-Validierung prüft aber nur, welche Platzhalter zulässig sind. Sie verlangt keinen `{context}`-Platzhalter. Für `evaluate run` sollte ausdrücklich feststehen, dass eine Vorlage ohne wirksamen `{context}` vor den Modellaufrufen abgewiesen wird. `{{context}}` ist ein konkreter Negativfall. Der bestehende HTTP-Vertrag kann dabei bleiben. [Bausteinsicht](/D:/Src/RAG/docs/5-bausteinsicht.md:275) · [Promptvalidierung](/D:/Src/RAG/rag/generation.py:72) |
| **MLflow-Datenvertrag für die Umsetzung vervollständigen** | Die sichtbaren Kennungen und die Trennung zwischen lokalem Gold-Artefakt und hochgeladener Konfiguration sind entschieden. Für die automatisierte Prüfung fehlen noch die konkreten Schlüssel für Frage- und Belegzahlen sowie Bewerterangaben und der feste Name des Konfigurationsartefakts. Außerdem sollte der Vertrag unterscheiden, ob eine Modellkennung vom Dienst bestätigt, nur konfiguriert oder im gesamten Lauf nicht angewendet wurde. [MLflow-Datenvertrag](/D:/Src/RAG/docs/5-bausteinsicht.md:325) |
| **FUE-07 um den Artefaktabruf ergänzen** | Vor `FINISHED` wird die hochgeladene Konfiguration bereits bytegenau zurückgelesen. FUE-07 prüft nach Neuerstellung des Containers bisher nur Laufdaten, Status und Messwerte. Für den Langzeitnachweis sollte das Szenario auch den erneuten Download des unveränderten **Konfigurationsartefakts** aus dem wieder eingebundenen Volume verlangen. [FUE-07](/D:/Src/RAG/docs/10-qualitaetsanforderungen.md:44) · [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:140) |

**Offene Nachweise während der Implementierung:** `prepare-gold` muss das Matching gegen die echte Vector-API zeigen. `run` muss am regulären Einstieg nachweisen, dass Ollama und G-Eval denselben Quellenblock erhalten, beide Schutzfelder tatsächlich gesendet werden und `done_reason: length` den Lauf abbricht. Der MLflow-Nachweis muss einen echten CLI-Lauf durch Veröffentlichung, Statusnachtrag und Wiederanlauf verfolgen. Die lokalen Vorversuche decken einzelne Mechanismen ab. Die vollständige Abnahme ist in beiden Anforderungen noch als ausstehend vermerkt. [Testkonzept](/D:/Src/RAG/docs/8-1-testkonzept.md:128) · [EVAL-09-Prüfnachweis](/D:/Src/RAG/requirements/EVAL-09.md:50) · [EVAL-10-Prüfnachweis](/D:/Src/RAG/requirements/EVAL-10.md:33)

Für den Start von `prepare-gold` ist keine weitere Grundsatzentscheidung nötig. Für `run` würde ich den Promptvertrag und die konkreten MLflow-Felder vor der Umsetzung der jeweiligen Schnittstelle festhalten. Ich habe keine Dateien geändert und keine Tests ausgeführt.

### Vorschlag zum weiteren Vorgehen

> Dokumentiere in Kapitel 5 und 8.1, dass `evaluate run` eigene Promptvorlagen ohne wirksamen `{context}` vor dem ersten Modellaufruf ablehnt. `{{context}}` soll als Negativfall geprüft werden. HTTP-Vertrag unverändert lassen. Noch nichts implementieren.

## Nutzer

Dokumentiere in Kapitel 5 und 8.1, dass `evaluate run` eigene Promptvorlagen ohne wirksamen `{context}` vor dem ersten Modellaufruf ablehnt. `{{context}}` soll als Negativfall geprüft werden. HTTP-Vertrag unverändert lassen. Noch nichts implementieren.

## Codex (Zwischenmeldung)

Ich ergänze die Validierung als Soll-Regel für `evaluate run` und nehme `{{context}}` als Negativfall ins Testkonzept auf.

## Codex

[Kapitel 5](/D:/Src/RAG/docs/5-bausteinsicht.md:277) legt fest, dass `evaluate run` eigene Benutzerpromptvorlagen ohne wirksamen `{context}` vor dem ersten Modellaufruf ablehnt. `{{context}}` ergibt wörtlichen Text und bindet deshalb keinen Quellenblock ein.

[Kapitel 8.1](/D:/Src/RAG/docs/8-1-testkonzept.md:147) enthält beide Negativfälle und einen Positivfall mit wirksamem Platzhalter. Der bestehende HTTP-Vertrag blieb unverändert. Der Dokumentdiff wurde geprüft. Es wurde nichts implementiert.

### Vorschlag zum weiteren Vorgehen

> Kläre als Nächstes die konkreten MLflow-Schlüssel für Frage- und Belegzahlen sowie Bewerterangaben und den festen Dateinamen des Konfigurationsartefakts. Noch nichts implementieren.
