<!--

purpose: "Änderungshistorie des Römer-RAG-Projekts; Anleitungen stehen in README.md."
order: "Neueste Änderungen zuerst (umgekehrt chronologisch)."
agent_instructions:
  - "Neue Datumsgruppen direkt unter der Überschrift Changelog einfügen, neuestes Datum zuerst."
  - "Innerhalb desselben Tages neue Einträge vor älteren Einträgen einfügen."
  - "Datum im Format YYYY-MM-DD angeben; unbekannte Daten nicht erfinden."
  - "Änderungen, Prüfungen und Ausrollstände hier protokollieren; dauerhafte Anleitungen in README.md pflegen."
  - "Bei wesentlichen Wiederholungen kurz festhalten, was den neuen Versuch ausgelöst hat, welche Annahme oder Umsetzung korrigiert wurde und wie das Ergebnis geprüft wurde."
  - "Historische Prüfergebnisse als damaligen Stand erhalten, nicht als neuen Testlauf ausgeben."

-->

# Changelog

Aus README und docs übernommene Änderungshistorie. Gleichdatierte Einträge folgen der umgekehrten Reihenfolge der dortigen Nachträge. Nicht datierbare Einträge stehen am Ende. Anleitungen: [README](README.md). Fachkonzepte: [Testkonzept](docs/8-1-testkonzept.md) und [Error-Handling](docs/8-3-error-handling.md).

## 2026-12-27

### Mommsen-Gesamtlauf veröffentlicht und Dauer geprüft

Der Lauf verwendete `artifacts/mommsen-gold-gesamt.json` mit denselben fachlichen Einstellungen wie der PG3060-Lauf. Bei Cosinus-Suche mit 20 Kandidaten, Reranking und `top_k = 3` ergaben sich MRR 0,101979, Recall@3 0,119482, Answer Correctness 0,504 und 0 Antworten ohne Kontext. Von 225 Fragen waren 219 für Retrieval bewertbar.

MLflow bestätigte `FINISHED`, beide Eingabedatei-Parameter und das Konfigurationsartefakt. Die gespeicherten Zeitstempel ergeben 3.798,239 Sekunden Laufzeit gegenüber separat gemessenen 3.798,810 Sekunden für den CLI-Prozess. Die Oberfläche zeigte **Duration = 1.1h**. [MLflow-Lauf](http://127.0.0.1:5001/#/experiments/1/runs/efbd693140db458483cdbcf06558626c)

### MLflow zeigt die gesamte Dauer eines Evaluationslaufs

`evaluate run` übergibt bei der Laufanlage den Startzeitpunkt des CLI-Unterbefehls. Die Laufanlage erfolgt weiterhin nach der Bewertung. Der Rückleseabgleich prüft den Startzeitpunkt vor `FINISHED`. Damit umfasst **Duration** auch Retrieval, Antwortgenerierung und Answer Correctness. Der frühere Mommsen-Lauf hatte 1,914 Sekunden gespeichert, da sein Startzeitpunkt erst bei der Veröffentlichung gesetzt wurde.

432 Unit-Tests bestanden. Ein CLI-Prüflauf mit echtem MLflow und isolierter SQLite-Datenbank meldete 3,927 Sekunden inklusive 2,5 Sekunden kontrollierter Bewertungszeit. Während der Bewertung existierte noch kein MLflow-Lauf. Ein erneuter Podman- oder Modelllauf wurde für diese Zeitstempelkorrektur nicht ausgeführt.

### Gemeinsames Mommsen-Gold-Artefakt erzeugt

`prepare-gold` ordnete alle 225 Fragen aus PG3060 bis PG3065 dem Set `snowflake-arctic-embed-v2` zu. Die Vector-API lieferte vollständige Treffer für 530 von 563 Referenzbelegen. 219 Fragen haben mindestens einen Gold-Chunk. Nach der Ablehnung dreier wortgleicher Belegduplikate wurden nur deren Wiederholungen in zwei Referenzkopien entfernt. Die Dateien in `golddata` blieben unverändert. Format, alle sechs Referenzprüfsummen und die Frageanzahlen wurden am erzeugten Artefakt geprüft. [Gold-Artefakt](artifacts/mommsen-gold-gesamt.json)

### JSON-Syntax der Gold-Referenzdateien geprüft

Zwei Anführungszeichen innerhalb einer Soll-Antwort in `golddata/mommsen_rag_gold_pg3060.json` wurden maskiert. Alle sechs JSON-Dateien in `golddata` lassen sich parsen. Die korrigierte Datei stimmt im SHA-256-Digest mit der Referenz des vorhandenen PG3060-Gold-Artefakts überein. Für die reine Syntaxkorrektur waren keine Laufzeittests erforderlich.

### MLflow-Läufe erhalten Pfad und Dateinamen der Eingaben

`evaluate run` veröffentlicht `gold_artifact_path` relativ zum Projektstamm und `experiment_config_filename` als ursprünglichen Dateinamen. Beide Angaben erscheinen unter **Parameters**, stehen im archivierten `configuration.json` und werden vor `FINISHED` zurückgelesen. Unter Windows kennzeichnet „nicht relativ darstellbar“ Gold-Dateien auf einem anderen Laufwerk.

431 Unit-Tests bestanden. Zwei CLI-Läufe aus einem temporären Arbeitsverzeichnis bestätigten Parameter, Artefaktinhalt und `FINISHED` mit echtem MLflow und isolierter SQLite-Datenbank. Geprüft wurden der Mommsen-Pfad und eine Gold-Datei auf einem anderen Laufwerk. RAG-Antworten waren kontrolliert vorgegeben. Ein erneuter Podman- oder Modelllauf wurde für diese Tracking-Metadaten nicht ausgeführt.

### Mommsen PG3060 mit 20 Kandidaten und Top 3 in MLflow bewertet

Der Lauf verwendete das Gold-Artefakt für `snowflake-arctic-embed-v2`, Cosinus-Suche mit 20 Kandidaten, aktiviertes Reranking und `top_k = 3`. Antwortmodell und G-Eval-Bewerter waren `gemma4:e4b`. Von 45 Referenzfragen gingen 44 in die Retrieval-Metriken ein. MLflow lieferte nach der Veröffentlichung den Status `FINISHED`, MRR 0,310606, Recall@3 0,409091, Answer Correctness 0,624444 und 0 Antworten ohne Kontext zurück. Das archivierte Konfigurationsartefakt war abrufbar. Die Versuche vor dem erfolgreichen Lauf erzeugten keinen MLflow-Lauf. [MLflow-Lauf](http://127.0.0.1:5001/#/experiments/1/runs/8580a643138b46589ba61c7f4a863b9d)

### Gold-Chunk-Zuordnung für Mommsen PG3060 erzeugt

Der Lauf gegen `snowflake-arctic-embed-v2` fand vollständige Treffer für 80 von 85 Referenzbelegen. 44 von 45 Fragen haben mindestens einen Gold-Chunk. Der Dokumentstand bezeichnet den beim Lauf abgefragten Vector-Bestand. Zwei fehlende JSON-Maskierungen wurden in der Referenzkopie ergänzt. Der im Gold-Artefakt gespeicherte SHA-256-Digest wurde gegen diese Kopie geprüft. [Gold-Artefakt](artifacts/evaluation/mommsen-pg3060-snowflake-arctic-embed-v2-20261227T095215735Z/mommsen.gold.json)

### RAG-API mit EVAL-Kontextgrenze ausgerollt

Im laufenden `vectorpod` wurde das Image `localhost/rag-api:eval-2026-12-27` mit der ID `1be148d75ca8ccef64a14e1e776cbf673fc2b8878d2280e2585a91fadb56871e` als `rag-api` eingesetzt. Vier RAG-API-Integrationstests mit dem Zielimage und Ollama bestanden im isolierten Testpod. Live lieferten `/actuator/health` den Status `UP`, `/process` eine Antwort mit zwei neu sortierten und in der Vector-API abrufbaren Quellen sowie `/evaluate/generate` eine Antwort mit aktivierter strikter Kontextgrenze.

Zu Beginn beantwortete der unter einem Sicherungsnamen laufende Vorgänger Anfragen auf Port 5600. Nach erfolgreicher Live-Prüfung wurden dieser gestoppte Vorgänger und der bereits vor dem Rollout ausgefallene RAG-Container entfernt. Der Pod meldet wieder `Running`. Datenbankidentität, Mounts, Embedding-Sets und die Anzahl von 21.616 Chunks wurden vor und nach dem Wechsel abgeglichen.

### Laufzeitabnahme für EVAL-09 und EVAL-10 im isolierten Podman-Betrieb

Die Abnahme verwendet eigene Container und Volumes für PostgreSQL, Vector-API, RAG, Reranker und MLflow 3.19.0. Die Modelle laufen über den lokalen Ollama-Dienst. Für die Visualisierung öffnet Playwright die MLflow-Standardansicht in Microsoft Edge. Die dokumentierten CLI-Optionen `--reference` und `--run-name` funktionieren jetzt mit wiederholten Referenzdateien beziehungsweise einem im Tracking sichtbaren Laufnamen. In MLflow 3.19.0 führt die Bedienanleitung über **Model training** zur Laufübersicht. 431 containerfreie Unit-Tests und vier gezielte Podman-Tests bestanden. Der Browserfall bestand zusätzlich mit dem HTTP-Testproxy. DeepEval 4.3.7 meldete eine Deprecation-Warnung für `LLMTestCaseParams`. [Laufzeittests](tests/podman/test_evaluate_tracking.py)

- **Echte Modellkette und Wiederholungsimport.** Im ersten CLI-Lauf mit `top_k = 1` lag der Gold-Chunk außerhalb der bewerteten Liste. MRR war 0. Echtes Reranking setzte ihn für dasselbe Artefakt auf Rang 1. MRR und Recall@1 betrugen 1. Ein Wiederholungsimport über die Importpipeline ersetzte den Beleg unter derselben Set-ID. Die neue Gold-Datei führte bei `top_k = 2` zu `mrr_status` und `recall_at_2_status` mit „nicht bewertbar“. Der frühere Lauf behielt seine gemessene Null und die ursprüngliche Zuordnung.
- **Wiederanlauf.** Der gesamte isolierte RAG-Pod war gestoppt. MLflow wurde unter demselben Loopback-Port mit dem bisherigen Testvolume neu erstellt. Der neu gestartete Container lieferte die ursprüngliche Lauf-ID und den Status `FINISHED` zurück. Die Folgeabfragen bestätigten Messwerte, Metrikstatus, Konfigurationsnamen und die unveränderte Benutzervorlage aus dem archivierten Konfigurationsartefakt.
- **Ollama-Grenzen.** Der Generierungsendpunkt im RAG-Container und der G-Eval-Adapter prüften echtes Ollama mit `phi3:mini` beziehungsweise `gemma4:e4b`. Die Tests setzten die kleinen Kontext- und Ausgabelimits ausschließlich im Transport der jeweiligen Testanfrage. Beide Adapter sendeten `truncate: false` und `shift: false`. Ollama lehnte die Überlänge ab und meldete für die gekürzte Ausgabe HTTP 200 mit `done_reason: length`. Der Generierungsendpunkt lieferte einen technischen Fehler und G-Eval übernahm keinen Score.
- **Trackingfehler über HTTP.** Ein lokaler Testproxy verwarf die Anlage- und Abschlussantwort nach erfolgreicher Verarbeitung durch MLflow und unterbrach einen Artefakt-Upload. Nach verlorener Anlageantwort war genau ein unvollständiger Lauf über `evaluate_attempt_id` auffindbar. Der Uploadfehler ließ den Lauf auf `RUNNING`. Nach verlorener Abschlussantwort bestätigte der Rückleseabgleich `FINISHED` unter derselben Lauf-ID. Der Browser-Test mit echten HTTP-Unterbrechungen bestand.
- **Browser.** Die Standardansicht zeigte nach der Auswahl zwei Läufe mit Grafik und zugehörigen Parametern. Der übrige abgeschlossene Lauf blieb aus dem Vergleich ausgeschlossen. Die Laufübersicht konnte den unvollständigen Lauf mit dem `FINISHED`-Filter ausblenden. Statuswerte und gemessene Werte erschienen in den vorgesehenen Bereichen. Ein zweiter Vergleich zeigte die gemessenen Werte für `recall_at_5` und `recall_at_15` als eigene Kennzahlen.


### EVAL-09 und EVAL-10 implementiert

`evaluate prepare-gold` erzeugt eine validierte, versionierte Gold-Chunk-Zuordnung aus den über die Vector-API verfügbaren Chunktexten. `evaluate run` bewertet die begrenzte Trefferliste, berücksichtigt `no_context` bei Answer Correctness und veröffentlicht vollständige Bewertungen mit ihrer Konfiguration in MLflow. Der Abschluss setzt den Rückleseabgleich für Parameter, Messwerte, Status und Konfigurationsdatei voraus. Die strikte Ollama-Kontextgrenze wird für die Generierungsanfrage der CLI über einen eigenen HTTP-Header aktiviert.

- **Containerfreie Tests.** 430 bestanden. Abgedeckt sind Wildcard- und Belegzuordnung, beide Ranglistenmodi, Gold-Treffer außerhalb von `top_k`, Antwortmittelung einschließlich `no_context`, die drei Metrikzustände, Rücklesefehler, verlorene Abschlussantwort sowie der Weitertransport der strikten Generierungsoptionen und die Abweisung von `done_reason: length`. Die neuen Tests verwenden kontrollierte Antwortdaten und Testdoubles für externe Dienste.
- **Podman.** Die Standardintegration ergab 10 bestandene und 22 übersprungene Tests. Der neue separate `prepare-gold`-Test mit echter Vector-API und pgvector bestand. Die gezielte RAG-API-Suite ergab 3 bestandene Tests und einen übersprungenen Ollama-Fall.
- **Echte Modellbewertung.** DeepEval 4.3.7 und lokales Ollama mit `gemma4:e4b` bestätigten EVAL-09-S4 und S5 anhand der vorbereiteten deutschen Antworten aus dem Eignungstest. Die vollständige Antwort erhielt 1,0, die unbelegte Ergänzung 0,8 und die belegte Kurzantwort 0,2. Die Begründungen identifizierten die unbelegte Zahl beziehungsweise die fehlenden Soll-Aussagen.
- **MLflow 3.19.0.** Zwei Läufe mit unterschiedlichen Recall-Grenzen, gemessener Null, fehlender Zusatzmetrik und nicht bewertbarer MRR wurden mit echtem MLflow gespeichert und samt Konfigurationsartefakten zurückgelesen. Im SQLite-Test waren beide Läufe nach erneutem Öffnen weiterhin verfügbar. Der HTTP-Test bestätigte Veröffentlichung und Rückleseabgleich. Der Neustartversuch des Windows-Testservers scheiterte beim Beenden des Serverprozesses.
- **Offene Laufzeitnachweise.** Die MLflow-Browserabnahme für EVAL-10-S1 bis S3, der isolierte Podman-Containerwechsel mit Wiederverwendung des Volumes, Wiederholungsimport mit anschließender Gegenüberstellung sowie unterbrochene Tracking-Antworten am echten Server fehlen. Offen sind zudem die durchgängige CLI-Kette mit realem Reranking und Modellen und die gezielte Überlängen- und Ausgabegrenzenprüfung an beiden realen Ollama-Aufrufen. Die optionalen Reranker- und Ollama-Integrationsgruppen wurden dafür nicht ausgeführt.


## 2026-12-26

### Zeilenverweise auf die Bausteinsicht aktualisiert

Im historischen Chatverlauf führen die Zeilenverweise auf die frühere Sammeldatei jetzt zu den zuständigen Teilkapiteln. Die Dateinamen und lokalen Kapitelverweise wurden statisch geprüft.

### Übersichtsdateien von Kapitel 5 einsortiert

Die Bausteinsicht und das Verzeichnis von Kapitel 5.3 verwenden das Präfix 0 innerhalb ihrer Gliederungsebene. Die Verweise auf beide Dateien wurden angepasst und statisch geprüft.

### Eingehende Verweise auf Kapitel 5 geprüft

Zwei veraltete Links im archivierten Chatverlauf führen jetzt zu MLflow und zum evaluate-Abschnitt für Fehler und Neustart. Die übrigen eingehenden Markdown-Verweise wurden statisch geprüft.

### Zentrale Bausteine in acht Teilkapitel aufgeteilt

Kapitel 5.3 enthält das Verzeichnis der separaten Bausteinbeschreibungen. Die Verweise auf die verschobenen Abschnitte wurden angepasst und statisch geprüft. Laufzeittests entfielen.

### Kapitelübersicht um Direktlinks zur Bausteinsicht ergänzt

Die Architekturübersicht verlinkt alle drei Teilkapitel von Kapitel 5. Die lokalen Linkziele wurden geprüft.

### Bausteinsicht in Teilkapitel aufgeteilt

Die Übersicht zu Kapitel 5 verlinkt die separaten Dateien für Gesamtsystem, Whitebox und zentrale Bausteine. Die Verweise auf die verschobenen Abschnitte wurden angepasst und statisch geprüft. Laufzeittests entfielen.

### Dokumentationsdiff abschließend abgeglichen

Die Prüffälle zum Laufabschluss benennen evaluate als Auslöser des Statuswechsels und MLflow als Speicher des Status. Ein interner Prüffallverweis wurde präzisiert. Die README beschreibt die Weitergabe leerer Texte beim Reranking wie die Bausteinsicht. Lokale Verweise und Dokumentdiff wurden statisch geprüft. Tests wurden nicht ausgeführt.

### README und Verteilungssicht auf die Bausteinzuständigkeiten abgestimmt

Die README erläutert lokale Gold-Zuordnung, Bewertung durch evaluate und Vergleich abgeschlossener Läufe in MLflow. Die Verteilungssicht verweist von API und Weboberfläche auf die zugehörigen Bausteine. Dokumentdiff und Verweisziele wurden statisch geprüft. Laufzeittests entfielen.

### Laufzeitsicht und ADRs mit den Bausteinzuständigkeiten abgeglichen

Die Laufzeitsicht benennt die CLI als Tracking-Client und verdeutlicht den Rückleseabgleich. ADR 9.12 übernimmt die Sonderregel für nicht ausgeführtes Reranking. Die ADRs verweisen auf die einschlägigen Abnahmeabschnitte. Der Dokumentdiff und die Verweise wurden statisch geprüft. Laufzeittests entfielen.

### Datenvertrag und Laufstatus MLflow zugeordnet

Die Bausteinsicht beschreibt gespeicherte Laufdaten, Rückleseabgleich und Tracking-Fehlerfälle bei MLflow. Bei evaluate stehen CLI-Steuerung, Fehlermeldungen und Neustart. Die Verweise wurden statisch geprüft. Laufzeittests entfielen.

### Technische Abnahme den zuständigen Bausteinen zugeordnet

Die Prüfabläufe für evaluate, MLflow und die zentrale Logsuche stehen bei den jeweiligen Bausteinen in Kapitel 5. Das Testkonzept verweist auf die neuen Abschnitte. Die separate Prüfanleitung entfällt. Dokumentdiff und Verweisziele wurden statisch geprüft. Laufzeittests entfielen.

### Prüfverweise nach der Reorganisation bereinigt

Acht Verweise aus den technischen Schulden führen zu den betreffenden Testdateien. Bausteinsicht und technische Prüfanleitung verweisen aufeinander. Die lokalen Linkziele und die vorhandene Prüfabdeckung der ergänzten Bausteinvorgaben wurden statisch geprüft. Laufzeittests wurden nicht ausgeführt.

### Bausteinverträge nach der Reorganisation des Testkonzepts ergänzt

Die Bausteinsicht hält Vorgaben für RAG und CLI, Vector-API, Wiederherstellung, Logsammlung und Image-Build aus dem früheren Prüffallkatalog fest. Der Dokumentdiff wurde statisch geprüft. Laufzeittests entfielen bei der reinen Dokumentationsänderung.

### Testkonzept auf Testorganisation ausgerichtet

Kapitel 8.1 behandelt Teststufen, Ausführung, Isolation und Nachweisführung. Technische Abnahmeverfahren für Referenzbewertung und Logsuche stehen unter tests. EVAL-09 enthält ein fachliches Abnahmebeispiel zur Mittelung von Answer Correctness. Der veraltete Prüffallverweis in der Laufzeitsicht wurde entfernt. Der Dokumentdiff wurde statisch geprüft. Laufzeittests wurden bei dieser Dokumentationsänderung nicht ausgeführt.

### Weitere Dokumentationsanker korrigiert

Die Verweise auf Qualitätsszenarien und Importabnahme führen zu Markdown-Überschriften. Drei Testverweise zeigen auf die Quelldateien. Die lokalen Anker unter docs und in der Projekt-README wurden statisch geprüft.

### Anker in Architekturentscheidungen und Changelog korrigiert

Zwei Verweise auf die Lösungsstrategie und der Verweis auf das Kostenszenario verwenden die aktuellen Abschnittsanker. Die lokalen Markdown-Linkziele beider Dateien wurden geprüft.

### Verweise auf Qualitätsszenarien in der Laufzeitsicht korrigiert

Die vier Verweise auf HTML-Anker in Tabellenzellen wurden durch Links auf die Markdown-Abschnitte Beobachtbarkeit und Funktionale Eignung ersetzt. Die Zielüberschriften wurden geprüft.

### Promptvorlagen für Referenzbewertungen festgelegt

Die Bausteinsicht definiert System- und Benutzervorlage als Pflichtfelder und legt ihre unveränderte Ablage im MLflow-Konfigurationsartefakt fest. Das Testkonzept prüft die Übergabe an Ollama, den späteren Abruf und die Grenzfälle. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Erwartete Reranking-Zeit beim MLflow-Abschluss präzisiert

Bausteinsicht und Testkonzept knüpfen den beim Rücklesen erwarteten Messwert an mindestens einen ausgeführten Reranking-Aufruf. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Answer Correctness und Vergleichsszenario an den MLflow-Statusvertrag angeglichen

ADR 9.14 beschreibt den gemessenen Answer-Correctness-Wert null als Zahlenwert. FUE-03 unterscheidet Messwert, fehlende Bewertbarkeit und fehlende Erhebung und verwendet dieselben Recall-Grenzen wie das Testkonzept. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Laufzeitmittel für leere Trefferlisten präzisiert

Bausteinsicht und Testkonzept legen fest, wie leere Trefferlisten, `no_context` und übersprungenes Reranking in die Laufzeitmittel eingehen. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Gold-Zuordnungen über lokale Dateinamen referenzieren

ADR 9.13 und die Bausteinsicht legen eindeutige Dateinamen und lokale Aufbewahrung fest. Der Digest des Gold-Artefakts entfällt im MLflow-Datenvertrag. Das Testkonzept ergänzt den späteren Abruf der beiden Zuordnungen nach einem Wiederholungsimport. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Vergleich abgeschlossener MLflow-Läufe präzisiert

ADR 9.12 und die Laufzeitsicht beschreiben die Auswahl über `FINISHED`, den Rückleseabgleich und die Behandlung unvollständiger Läufe. Das Testkonzept ergänzt den Browservergleich nach einem unterbrochenen Artefakt-Upload. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### Metrikschlüssel für durchschnittliche RAG-Laufzeiten ergänzt

ADR 9.12 und der MLflow-Datenvertrag definieren die Schlüssel für die mittleren Retrieval-, Reranking-, Generierungs- und RAG-Gesamtzeiten in Sekunden. Das Testkonzept legt die erwarteten Mittelwerte und den Fall ohne Reranking fest. Der Dokumentdiff wurde geprüft. Laufzeittests wurden nicht ausgeführt.

### MLflow-Metrikschlüssel und Speicherung fehlender Ergebnisse festgelegt

ADR 9.12 legt die Pflichtschlüssel und den Status für fehlende Bewertbarkeit fest. Ein fehlender Wert ohne Status kennzeichnet eine nicht erhobene Metrik. Der vorgesehene Statusnachtrag entfällt. Das Testkonzept beschreibt den Vergleich für `top_k = 5` und `top_k = 15`. Geprüft wurden Dokumentdiff und Verweise. Laufzeittests wurden für die Dokumentationsänderung nicht ausgeführt.

### Kontextfenster für EVAL-09 als Betriebseinstellung festgelegt

ADR 9.15 dokumentiert das Kontextfenster als Einstellung der Ollama-Betriebsumgebung sowie die erwogene Übergabe pro Modellaufruf und deren Folgen für die Anbieterbindung. Bausteinsicht und Testkonzept konkretisieren die Abnahme für vollständigen Quellenkontext, Überlänge und abgeschnittene Ausgaben. Geprüft wurden Dokumentdiff und Verweise. Laufzeittests waren für die Dokumentationsänderung nicht erforderlich.

## 2026-12-23

### Vollständige RAG-Kette live geprüft

Eine reguläre Anfrage an `POST /process` zur Rolle von Augustus im laufenden System lieferte `ok` und eine nichtleere Antwort von `gemma4:e4b`. Von fünf Retrievaltreffern aus `snowflake-arctic-embed2-v2` wählte der Reranker drei aus. Die ausgegebenen Chunk-IDs entsprachen den ausgewählten Treffern. Die serverseitige Pipeline dauerte 21,31 Sekunden. Request-ID `rollout-process-20261223`.


### RAG-API im laufenden Pod ausgerollt

Im Pod `vectorpod` läuft `rag-api` mit `localhost/rag-api:generate-2026-12-23` (Image-ID `f8d7a87fb9f6`). Der Health-Endpunkt meldete `UP`. Die Live-Anfrage an `POST /evaluate/generate` mit einem vorgegebenen Chunk und `gemma4:e4b` lieferte `ok`, eine Antwort und die erwartete Chunk-ID ohne das Feld `context`. Container-IDs und Startzeiten von PostgreSQL, Vector-API und Reranker blieben gleich. Der Vorgängercontainer `rag-api-before-update-20261223-145810` bleibt gestoppt für einen Rückwechsel erhalten.


### Podman-Nachprüfung nach der Testbereinigung

Die vier betroffenen Podman-Integrationstests bestanden im isolierten Teststack mit `--include-rag --include-reranker --include-ollama` (4 bestanden in 77,99 s). Geprüft wurden der Problem-Details-Vertrag, Retrievaldiagnostik mit gespeichertem Vektor, Embedding-Metriken und Vektorkompatibilität sowie die Evaluationskette bis zur Generierung.


### Assertions zu frueheren Antwortfeldern entfernt

Die Tests zu RAG-Antworten und Problem Details verzichten auf reine Ausschlussprüfungen für frühere Felder. Die Prüfungen für optionale Felder, Filterung und den Schutz interner Daten gelten weiter. Alle 420 Unit-Tests bestanden. Die Podman-Integration wurde nach dieser Testbereinigung nicht erneut ausgeführt.


### Assertions zum entfernten Kontextfeld gestrichen

Die ausdrücklichen Assertions auf das fehlende Generate-Antwortfeld `context` wurden aus Unit- und Podman-Tests entfernt. Alle 420 Unit-Tests bestanden. Der Podman-Test wurde nach dem Streichen der Assertion nicht erneut ausgeführt.

### Podman-Prüfung der Generate-Antwort

Der End-to-End-Test `test_evaluation_endpoints_chain` bestand mit isolierten Podman-Testressourcen und den Optionen `--include-rag --include-reranker --include-ollama` (1 bestanden in 127,14 s). Er prüft, dass die erfolgreiche Antwort von `POST /evaluate/generate` kein Feld `context` enthält.

### Kontextfeld aus der Generate-Antwort entfernt

`POST /evaluate/generate` liefert den Quellenblock nicht mehr als JSON-Feld `context`. Die Chunk-IDs stehen weiterhin in `chunks`. Die Kontextbildung und die Verwendung im Prompt bleiben unverändert.

Alle 420 Unit-Tests bestanden. Die HTTP-Tests prüfen das entfernte Feld bei erfolgreicher Generierung und bei `no_context`. Testdoubles belegen den an die Generierung übergebenen Kontext. Die Podman-Integration wurde für diese reine Antwortanpassung nicht ausgeführt.

## 2026-12-22

### Kontextplatzhalter für eigene Evaluationsprompts festgelegt

Kapitel 5 und 8.1 beschreiben die frühe Validierung eigener Promptvorlagen durch `evaluate run` und den Negativfall `{{context}}`.

### Vollständigkeitsprüfung vor MLflow-Abschluss festgelegt

Kapitel 5 und 8.1 beschreiben den Abgleich zurückgelesener Laufdaten und des Konfigurationsartefakts vor `FINISHED`. Bei verlorener Abschlussantwort wird der Status derselben Lauf-ID geprüft.

### Bedienung des MLflow-Statusnachtrags dokumentiert

Kapitel 5 beschreibt `evaluate backfill-metric-status` mit Metrikschlüssel und expliziter Laufauswahl. Die README zeigt den Aufruf mit wiederholtem `--run-id`.

### MLflow-Datenvertrag präzisiert

Kapitel 5 legt die im Vergleich sichtbaren Kennungen für Referenzstand, Gold-Zuordnung und wirksame Konfiguration fest. Die vollständige Konfiguration ist als Laufartefakt vorgesehen. Das Gold-Chunk-Artefakt bleibt lokal.

### Nicht bewertbare Fragen in der CLI-Ausgabe spezifiziert

Kapitel 5 und 8.1 beschreiben den Ausweis einzelner Fragen ohne Gold-Chunk mit Fragetext und Frage-ID für MRR und Recall@k. Der Nachweis erfolgt über die CLI-Abschlussübersicht.

### Kontextbildung für evaluate aus der Generierungsanfrage festgelegt

`evaluate` bildet den Quellenblock für G-Eval aus der an Generate übergebenen Rangliste. Das Antwortfeld `context` bleibt vorerst Teil des bestehenden HTTP-Vertrags. Der neue Client und neue Tests arbeiten ohne dieses Feld.

### Ollama-Ausgabegrenze mit gemma4:e4b lokal geprüft

Bei Ollama 0.40.25 enthielt der Prompt 583 Tokens. Das aktive Kontextfenster betrug 2048 Tokens, angefordert waren bis zu 2300 Ausgabetokens. `/api/generate` lieferte mit `shift: false`, ohne `shift` und mit `shift: true` jeweils HTTP 200, 1462 Ausgabetokens und `done_reason: length`. Der direkte Aufruf von `/api/chat` ergab mit und ohne `shift: false` dieselben Werte. Die Antwort endete mitten in der Ausgabe. Im Runner-Log war keine Kontextverschiebung sichtbar. Kapitel 5 und 8.1 legen den technischen Laufabbruch bei diesem Abbruchgrund auch für HTTP 200 fest.

### Ollama-Kontextgrenze für Antwortgenerierung und G-Eval lokal geprüft

Mit Ollama 0.40.25, DeepEval 4.3.7 und `gemma4:e4b` waren kurze Eingaben erfolgreich. Bei einem Testfenster von 2048 Tokens wurden mit `truncate: false` und `shift: false` die überlangen Anfragen an `/api/generate` mit 10.252 Tokens und an `/api/chat` mit 10.532 Tokens jeweils per HTTP 400 abgewiesen. Auch der lange Generierungsprompt ohne die beiden Felder erhielt auf diesem Runner HTTP 400. DeepEvals Standardadapter sendete die Felder im Mitschnitt nicht. Ein temporärer Loopback-Proxy ergänzte sie für den Grenztest. Ohne `num_ctx` im Request meldete das Modell ein aktives Fenster von 4096 Tokens. Ein expliziter `OLLAMA_CONTEXT_LENGTH`-Override war nicht feststellbar. Kontextverschiebung an der Ausgabegrenze wurde nicht separat geprüft.

### Auffindbarkeit unvollständiger MLflow-Läufe beschrieben

Kapitel 5 legt einen vor der Laufanlage ausgegebenen UTC-Zeitstempel als `evaluate_attempt_id` fest. Das Testkonzept beschreibt den Nachweis bei verlorener Antwort und die manuelle Bereinigung des isolierten Testlaufs.

### Direkte Einbindung von Zusatzmetriken in evaluate festgelegt

Kapitel 5 legt direkte Aufrufe im Code, die gemeinsame Veröffentlichung in MLflow und den expliziten Statusnachtrag für frühere Läufe fest. Die Versuchskonfiguration enthält kein Feld `additional_metrics`.

### Versuchskonfigurationen in MLflow benannt

Die Versuchskonfiguration erhält einen frei vergebenen Namen, den MLflow als `experiment_config_name` speichert. Das Gold-Chunk-Artefakt bleibt lokal. FUE-07 und das Testkonzept prüfen beim Wiederanlauf die gespeicherten Laufdaten einschließlich Konfigurationsname.

### Schema v1 für das Gold-Chunk-Artefakt präzisiert

Kapitel 5 zeigt die Mittelmeerfrage im erzeugten Artefakt und legt Pflichtfelder, Frage-ID-Bildung sowie die Regeln für Duplikate und unbekannte Formatversionen fest.

### Vorhandene Fragenlisten als direkte Eingabe für prepare-gold festgehalten

Kapitel 5 beschreibt das unveränderte Einlesen der Referenzdateien und die Meldung von JSON-Syntaxfehlern mit Datei, Zeile und Spalte. Schema v1 und Frage-IDs gelten für das erzeugte Artefakt.

### Answer Correctness über alle Referenzfragen gemittelt

Die Dokumentation legt für `no_context` den Fragewert 0 ohne G-Eval-Aufruf fest. MLflow weist die Zahl der betroffenen Fragen je Lauf aus. Das Testkonzept deckt gemischte Läufe und den Grenzfall ausschließlich leerer Quellenkontexte ab.

### Gemeinsame Rangliste für Metriken und Generierung festgelegt

EVAL-09-S1 berücksichtigt die Begrenzung von MRR auf `top_k`. Baustein- und Laufzeitsicht verwenden dieselbe begrenzte Rangliste für die Metriken und die Generierung. Das Testkonzept prüft die Übergabe in beiden Laufmodi.

### Diagramm zum technischen Kontext ergänzt

Kapitel 3.2 zeigt die Außenschnittstellen des RAG-Experimentiersystems mit Protokollen und Zugriffskanälen.

### Systemgrenze für evaluate und MLflow ergänzt

Kapitel 3 zeigt den fachlichen und technischen Kontext der Referenzbewertung. Es ordnet den lokalen Tracking-Dienst der Systemgrenze zu und beschreibt die Datenflüsse des CLI zu RAG-API, Vector-API, Ollama und MLflow.

### Abnahme von evaluate und MLflow im Testkonzept ergänzt

Kapitel 8.1 ordnet FUE-01 bis FUE-07 den Teststufen zu. Die Vorgaben umfassen die regulären CLI-Einstiege, isolierte Fehlerfälle, G-Eval mit lokalen Modellen, den Vergleich im Browser und den Wiederanlauf aus einem Testvolume.

### Evaluationsdokumentation den zuständigen Kapiteln zugeordnet

Kapitel 5 beschreibt Fehlerbehandlung und Neustart von `evaluate` sowie den Statusnachtrag für frühere MLflow-Läufe. Das CLI-Beispiel steht in der Projekt-README. Kapitel 6.4 zeigt die Laufzeitdiagramme und erläutert ergänzende Details zur Belegsuche und Bewertung.

### Lokalen MLflow-Betrieb mit SQLite und persistentem Volume festgelegt

ADR 9.12 und Kapitel 7 beschreiben den separaten Container `mlflow` und die gemeinsame persistente Ablage von Laufdaten und Artefakten. FUE-07 beschreibt den Wiederanlauf nach einem Containerwechsel bei gestopptem `vectorpod`. Das CLI-Beispiel verwendet den vorgesehenen Hostport 5001.

### Vollständigen Neustart bei technischen Evaluationsfehlern festgelegt

Kapitel 6.4 beschreibt den Abbruch bei Frage- oder Übergabefehlern, das manuelle Löschen unvollständiger MLflow-Läufe und die erneute Bewertung aller Fragen. Leere Trefferlisten und `no_context` bleiben fachliche Ergebnisse.

### Expliziten Statusnachtrag für frühere MLflow-Läufe festgelegt

ADR 9.12 und Kapitel 6.4 beschreiben den einmaligen Nachtrag bei Einführung einer Metrik. Ein isolierter SQLite-Test mit MLflow 3.19.0 ergänzte einen neuen Statusparameter an einem abgeschlossenen Lauf. Laufstatus, Abschlusszeit und gespeicherter MRR blieben erhalten. Die Vergleichsseite wurde für diesen Nachtrag nicht erneut geöffnet.

### Mittelmeer-Beleg als Beispiel für die Belegsuche ergänzt

Kapitel 6.4 zeigt das konkrete Muster für die Kandidatensuche über `GET /find` und die anschließende Prüfung der gespeicherten Chunktexte. Beide Auslassungszeichen sind als Wildcard festgelegt.

### Belegsuche auf vollständigem Chunktext festgelegt

`evaluate prepare-gold` bewertet den gespeicherten Chunktext einschließlich eventuell vorhandener Anreicherung. Die Laufzeitsicht beschreibt Groß- und Kleinschreibung, Leerraum, Wildcards und die Prüfung der Suchkandidaten.

### Evaluations-CLI als evaluate benannt

Lösungsstrategie, Baustein- und Laufzeitsicht sowie Architekturentscheidungen verwenden den Namen `evaluate`. Die CLI-Beispiele verwenden `python -m evaluate`.

### JSON-Versuchskonfiguration beschrieben

Kapitel 5 beschreibt Such- und Ranglistengrenzen, den Reranking-Schalter, Modellkennungen und Generierungsprompts. Kapitel 6 zeigt zwei CLI-Läufe mit demselben Artefakt und unterschiedlichem Reranking-Schalter.

### Bewertete Rangliste und Recall-Grenze festgelegt

Kapitel 5 und 6 beschreiben `top_k` als gemeinsame Grenze für die bewertete Rangliste und Recall@k. FUE-06 konkretisiert den Vergleich mit und ohne Reranking bei einer kürzeren Reranking-Ausgabe.

### Gemma-3-Ergebnisse im Eignungstest ergänzt

Der Prüfnachweis enthält die Einzelwerte des bereits ausgeführten Vergleichs mit `gemma3:4b` und stellt Rangfolgen, Begründungen und Aussagenzuordnungen denen von `gemma4:e4b` gegenüber. Die Werte wurden mit den lokalen Rohdaten abgeglichen.

### G-Eval für Answer Correctness festgelegt

Der lokale Eignungstest mit `gemma4:e4b` zeigte in S4 und S5 bei drei Wiederholungen die richtige Rangfolge und Begründung. ADR 9.14 legt G-Eval mit fester Bewertungsrubrik fest. Der [separate Prüfnachweis](docs/eignungstest-answer-correctness.md) enthält Eingaben, Einzelwerte und Prüfumfang. Die Projektintegration bleibt offen.

### CLI-Module und selbstständiges Gold-Chunk-Artefakt beschrieben

Kapitel 5 und ADR 9.13 legen die Modulgrenze zwischen Vorbereitung und Bewertung fest. Kapitel 6 zeigt die Übergabe der Referenzinhalte und der Gold-Chunk-Zuordnung in einer Datei sowie einen beispielhaften CLI-Ablauf bis zum MLflow-Lauf. Dokumentdiff und Verweise geprüft.

### Abnahme der Gold-Chunk-Zuordnung Kapitel 10 zugeordnet

FUE-04 und FUE-05 beschreiben die prüfbaren Kriterien für Wiederverwendung und Neuzuordnung. Kapitel 6.4 verweist aus den Laufzeitabläufen auf beide Qualitätsszenarien. Dokumentdiff und Verweise geprüft.

### Laufzeitdiagramme für Referenzbewertungen ergänzt

Kapitel 6.4 zeigt die Vorbereitung des Gold-Chunk-Artefakts und den Bewertungsdurchlauf bis zur Übergabe an MLflow in zwei Mermaid-Sequenzdiagrammen. Die Diagramme wurden gegen den beschriebenen Ablauf geprüft.

### Versioniertes JSON-Artefakt für Gold-Chunk-Zuordnung festgelegt

ADR 9.13 hält das separate Artefakt und die Verantwortung des Experimentators für seine Übereinstimmung mit dem Chunkbestand fest. Kapitel 5 und 6 beschreiben die explizite Auswahl. Das Abnahmebeispiel sieht nach einem Wiederholungsimport im selben Set eine angestoßene Neuzuordnung und die Auswahl des neuen Artefakts vor. Dokumentdiff und Verweise geprüft.

### Experimentclient und Gold-Chunk-Vorbereitung beschrieben

Kapitel 5 und 6 beschreiben ein eigenes CLI für Referenzbewertungen, die auf Anforderung erstellte Zuordnung je Referenzstand und Chunkbestand sowie die Übergabe von Messwerten, Bewertungsgrundlagen und Statusparametern an MLflow. Das Abnahmebeispiel deckt Wiederverwendung, geänderten Chunkbestand und die Unterscheidung zwischen gemessener Null und fehlender Bewertbarkeit ab. Dokumentdiff und Verweise geprüft.

### MLflow für EVAL-10 lokal erprobt

MLflow 3.19.0 wurde mit vorbereiteten Läufen in einer separaten SQLite-Datenbank geprüft. Nach dem Anlegen der Läufe wurde der lokale Server gestartet und die Standard-Vergleichsseite in Chrome über die Laufauswahl geöffnet.

- **S1** Die Seite zeigte die ausgewählten früheren und aktuellen Läufe mit ihren gespeicherten Werten und Suchkonfigurationen. Für die spätere Zusatzmetrik erschien beim früheren Lauf ohne Statusparameter `NaN`. Mit Statusparameter war „nicht erhoben“ sichtbar.
- **S2** MRR war gemeinsam grafisch sichtbar. Die Seite führte `Recall k5` und `Recall k10` als eigene Kennzahlen und zeigte je Lauf Chunk-Größe, Belegabdeckung und die Zahl der bewertbaren Fragen. Die Schreibweise mit `@` wurde beim Speichern als Metrikschlüssel abgelehnt.
- **S3** Die Metrikzeile unterschied gemessene `0` von `NaN`. Im Dreiervergleich zeigten die zusätzlichen Parameter „nicht erhoben“, „nicht bewertbar“ und „gemessen“ vollständig auf derselben Seite. Die zugehörigen Metrikzellen zeigten `NaN`, `NaN` und `0`.

Die getrennte Anzeige unter **Parameters** und **Metrics** wurde für die Soll-Architektur akzeptiert. Der Test belegt den Abruf und die Darstellung vorbereiteter Ergebnisse. Die Berechnung nach EVAL-09 und die Projektintegration waren außerhalb des Prüfumfangs. [ADR 9.12](docs/9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen)

### Vergleichbarkeit als Qualitätsziel verankert

Kapitel 1 priorisiert Vergleichbarkeit von Experimenten als funktionale Eignung. Kapitel 4 ordnet fachliche Bewertung, Experiment-Tracking mit Standardkomponenten und Grafana-Diagnose ihren jeweiligen Aufgaben zu. Kapitel 10 konkretisiert die Abnahme für Referenzbewertungen und den späteren Vergleich gespeicherter Läufe. Geprüft wurden Dokumentdiff und Verweise. Laufzeittests waren für die Dokumentationsänderung nicht erforderlich.

## 2026-12-21

### Fachliche Anforderungen für EVAL-10 bestätigt

Im grafischen Experimentvergleich bleiben Recall-Werte mit unterschiedlichem k als eigenständige Kennzahlen erkennbar. Die Abnahmebeispiele unterscheiden „nicht erhoben“, „nicht bewertbar“ und einen gemessenen Nullwert.

### Fachliche Anforderungen für EVAL-09 bestätigt

Die Regeln und Abnahmebeispiele für Gold-Chunks, Belegabdeckung, Retrieval-Metriken und Answer Correctness wurden gegen die fachlichen Entscheidungen geprüft. Die Abnahmebeispiele beschreiben die erwartete Rangfolge der Answer-Correctness-Werte bei unterschiedlicher Übereinstimmung oder fehlender Belegstützung.

## 2026-12-18

### Fachliche Anforderungen in Einzeldateien aufgeteilt

Jede Anforderungs-ID hat eine eigene Markdown-Datei im Verzeichnis `requirements`. Die bisherige Datei enthält die Übersicht, die Vorlage und die übergreifenden Regeln.

### Diagnose und Vergleich auf Chunk-IDs eingegrenzt

EVAL-02 und EVAL-06 verwenden die IDs der Retrieval-Treffer und der für die Generierung ausgewählten Chunks. Der isolierte Podman-Vergleich mit zwei und drei Treffern bestätigte die bestehenden Ausgabefelder, die Übergabe-IDs und die vier Zeitwerte. Der Wortlaut eventuell gekürzter Passagen ist kein Abnahmekriterium.

### Verarbeitungsschritt bei technischen Chatfehlern sichtbar gemacht

`interact.py` benennt den von der RAG-API gemeldeten Verarbeitungsschritt bei technischen Fehlern verständlich. Der isolierte Podman-Test prüfte den regulären CLI-Einstieg mit gestoppter Test-Vector-API, fehlendem Antwortmodell und einer erfolgreich verarbeiteten Hannibal-Frage ohne Quellenbeleg zur Truppenstärke. Alle 420 Unit-Tests waren erfolgreich.

### IMP-02 mit zwei Embedding-Modellen geprüft

Ein isolierter Podman-Lauf importierte denselben Hannibal-Text mit `snowflake-arctic-embed2` und `bge-m3`. Für beide Varianten bestätigte `/evaluate/retrieve` den passenden übergebenen Fragevektor mit 1.024 Dimensionen und lieferte den erwarteten Chunk aus dem jeweils gewählten Bestand. Die Testdaten lagen ausschließlich im eigenen Podman-Testbestand.

### Parallele Importvarianten und gezielte Suche für IMP-02 geprüft

Zwei isolierte Podman-Integrationstests mit echter Keyword-Anreicherung und echten Embeddings waren erfolgreich. Dieselbe Quelldatei wurde in drei Varianten importiert und im jeweils gewählten Bestand durchsucht. Der Quellcodeabgleich bestätigte die Auflösung wirksamer Standardparameter sowie die Ablage von Chunking und Anreicherung in Importartefakten. Die Zuordnung von Embedding-Konfiguration und Bestand erfolgt manuell. Ein Vergleich zweier Embedding-Modelle wurde nicht ausgeführt.

### Einzelimport und Importabbruch für IMP-01 geprüft

Zwei isolierte Podman-Prüfungen mit Ollama und der Vector-API bestätigten den vollständigen Dokumentimport mit drei durchsuchbaren Chunks sowie einen Embedding-Abbruch bei Chunk 3 mit zwei weiterhin durchsuchbaren Chunks. Die Fehlerphase und die Quellversion waren nachvollziehbar. Im ersten Prüflauf wich der tatsächliche Chunk-Zuschnitt von den erwarteten Testdaten ab. Der Wiederholungslauf verwendete drei eindeutig zugeschnittene Testchunks und bestand in beiden Fällen.

### IMP-01 auf den einzelnen Dokumentimport eingegrenzt

IMP-01 beschreibt das Importergebnis, die Fehlerphase und die bei einem Abbruch weiterhin abfragbaren Chunks eines Dokuments. Die experimentierende Person verantwortet die Dokumentbasis ihres Vergleichs.

### Versuchsläufe im Grafana-Dashboard API-Logs ergänzt

Das provisionierte Panel zeigt die Treffergrenze und den Ergebnisstatus. Bei Fehlern gibt es zusätzlich Verarbeitungsschritt und Problemtyp aus. Die aus dem Grafana-Container gelesene Panel-Abfrage lieferte über Loki die drei erwarteten formatierten Zeilen des EVAL-08-Live-Tests.

### EVAL-08 in der laufenden RAG-API geprüft

Im Pod `vectorpod` verwendet die RAG-API Image `823654e78082`. Die Live-Abschlusslogs zeigten für Treffergrenzen 2 und 3 jeweils HTTP 200 und `ok`. Ein fehlendes Antwortmodell lieferte HTTP 503 mit `error`, `generation` und `model-unavailable`. Die drei Einträge enthielten die wirksame Variante. Die Prüfung fand in den zugeordneten RAG-Logs weder Frage, Quelltext, Chunk-ID noch Antwort. Die provisionierte Abfrage des Grafana-Panels API-Logs lieferte über Loki alle drei Abschlusseinträge mit `variant` und `outcome`. Der angemeldete Browserzugriff wurde wegen HTTP 401 nicht geprüft. Der temporäre Testbestand wurde entfernt. Die Container-IDs und Startzeiten von PostgreSQL, Vector-API und Reranker stimmten vor und nach dem Wechsel überein.

### Einfaches Laufprotokoll für EVAL-08 umgesetzt

Die RAG-API ergänzt nach erfolgreicher Eingabevalidierung ihr bestehendes Abschlussereignis um die wirksame Versuchsvariante und den fachlichen Ergebnisstatus. Der isolierte Podman-Test prüfte zwei erfolgreiche Läufe mit Treffergrenzen 2 und 3 sowie einen Generierungsfehler durch ein fehlendes Modell. In den geprüften Logs erschienen weder Frage noch Quelltext oder Chunk-ID. Alle 420 Unit-Tests waren erfolgreich. Der Testnachweis basiert auf den Containerlogs.

### Vorhandenes Laufprotokoll für EVAL-08 geprüft

Zwei Live-Aufrufe von `/process` mit Treffergrenzen zwei und drei lieferten für einen leeren Bestand jeweils HTTP 200 mit `no_context`. Die Abschlusslogs ließen sich den Anfragen zuordnen, enthielten aber keine Treffergrenze und keinen fachlichen Antwortstatus. Ein Aufruf mit ungültiger Treffergrenze lieferte HTTP 400. Das Abschlusslog zeigte die Phase `validation` und den Problemtyp `invalid-request`.

### Live-Nachweise zu CHAT-01 und CHAT-02 zugeordnet

Die fachlichen Anforderungen verweisen auf die erfolgreichen Live-Aufrufe beim Prompt-Rollout, einschließlich der beiden geprüften Quellenreihenfolgen für CHAT-02.

### Standardprompt für CHAT-01 und CHAT-02 ausgerollt

Die laufende RAG-API in `vectorpod` verwendet Image `d78045031ed4`. Der Health-Endpunkt meldete `UP`. Sechs Live-Aufrufe über `/process` mit dem Standardmodell `gemma4:e4b` und temporären Hannibal-Beständen erfüllten die fachlichen Kriterien. CHAT-01 wurde für vollständige, teilweise und fehlende Beantwortbarkeit mit Reranking geprüft. CHAT-02 wurde mit kontrollierter Retrieval-Reihenfolge in beiden Richtungen bei deaktiviertem Reranking und zusätzlich mit aktiviertem Reranking geprüft. Der Test verwendete gezielt platzierte Vektoren für die erwartete Trefferreihenfolge. Alle Testbestände wurden anschließend gelöscht und auf Leerstand geprüft. Container-IDs und Startzeiten von PostgreSQL, Vector-API und Reranker stimmten vor und nach dem Wechsel überein.

### Standardprompt für Teilantworten und Quellenwidersprüche präzisiert

Der Standardprompt fordert belegbare Teilantworten und eine ausdrückliche Kennzeichnung von Quellenlücken und unauflösbaren Widersprüchen. Alle 420 Unit-Tests waren erfolgreich. Über den lokalen Generierungsendpunkt ohne Prompt-Override und mit echtem Ollama-Modell `gemma4:e4b` erfüllten fünf Hannibal-Aufrufe die inhaltlichen Kriterien für vollständige, teilweise und fehlende Beantwortbarkeit sowie widersprüchliche Quellen in beiden Reihenfolgen. Der Kontext war vorgegeben. Retrieval und Reranking waren nicht Teil dieser Prüfung.

### Antwortverhalten für CHAT-01 und CHAT-02 mit Hannibal-Beispielen geprüft

Die laufende RAG-API mit `gemma4:e4b` erhielt über `/evaluate/generate` die fest vorgegebenen Teststellen. Der Standardprompt beantwortete die vollständig belegbare Frage und meldete die reine Quellenlücke korrekt. Er verwarf jedoch die belegbare Teilantwort und gab widersprüchliche Zahlen nur als Alternativen aus. Ein pro Anfrage übergebener Prompt-Entwurf beantwortete die Teilfrage korrekt und kennzeichnete die beiden Zahlen in beiden Quellenreihenfolgen als Widerspruch. Bei umgekehrter Reihenfolge fehlte die ausdrückliche Aussage, dass sich nicht entscheiden lässt, welche Zahl zutrifft. Die Prüfung deckte die gemeinsame Generierung mit kontrolliertem Kontext ab. Eine Abnahme über die vollständige RAG-Kette steht aus.

### RAG-API mit vereinheitlichten Zeitfeldern ausgerollt

Im laufenden Pod `vectorpod` verwendet die RAG-API das Image `570e559b486b`. Fünf isolierte Ende-zu-Ende-Tests prüften vor dem Wechsel genau dieses Image. Die Live-Prüfung bestätigte den Health-Endpunkt und eine vollständige Antwort mit Reranking und allen fünf erwarteten Zeitfeldern. Container-IDs und Startzeiten von PostgreSQL, Vector-API und Reranker stimmten vor und nach dem Wechsel überein.

### Zeitfelder für Einzelevaluation und Pipeline vereinheitlicht

Die RAG-Endpunkte geben je Verarbeitungsschritt ein einheitliches Zeitfeld aus. Die Pipeline ergänzt die Gesamtdauer. Die separat ausgewiesene Embedding-Dauer ist in der Retrieval-Dauer enthalten. Eingabevalidierung und optionale Diagnostik liegen außerhalb der fachlichen Messung. Ein deterministischer Unit-Test gleicht die Zeiten der Einzelaufrufe und der Pipeline ab. Alle 420 Unit-Tests und fünf isolierten Podman-Ende-zu-Ende-Tests mit Ollama und Reranker waren erfolgreich.

### Retrieval- und Generierungsdauer im RAG-Dienst ergänzt

Die RAG-API misst das Retrieval einschließlich Frage-Embedding bis zur vollständigen Trefferliste und im vollständigen Lauf die Generierungsverarbeitung bis zur fertigen Antwort. `interact` zeigt beide Zeiten zusätzlich zu den bisherigen Einzelmetriken. Die 420 Unit-Tests und fünf isolierte Podman-Ende-zu-Ende-Tests mit RAG, Reranker und Ollama waren erfolgreich. Die neuen Zeitfelder und die CLI-Ausgabe wurden mit Testdoubles gezielt geprüft.

### Zeitmessung für Vergleiche im RAG-Dienst festgelegt

EVAL-03 bis EVAL-06 beziehen die Vergleichszeiten auf die Verarbeitung im RAG-Dienst bis zum vollständigen Ergebnis. Übertragung zum Client und Verarbeitung dort liegen außerhalb des Messzeitraums.

### Diagnose fehlgeschlagener Versuchsläufe vereinfacht

EVAL-07 verlangt die Zuordnung des Fehlers zum Lauf und den betroffenen Schritt mit bekanntem Fehlergrund. Nach der Fehlerbehebung startet die experimentierende Person den Versuch mit einer neuen Anfrage. Zwischenergebnisse und Zeitwerte sind beim fehlgeschlagenen Lauf entbehrlich.

## 2026-12-17

### Nachweis für die Reranking-Auswahl vereinfacht

EVAL-02, EVAL-05 und EVAL-06 verlangen die Reihenfolge der ausgewählten Chunks. Bei ausgeschiedenen Treffern genügt der Nachweis, dass sie gefunden wurden und außerhalb der Auswahl liegen.

### Verantwortung für die Versuchskonfiguration festgehalten

Die experimentierende Person verantwortet die Auswahl der Einstellungen und die fachliche Aussagekraft des Vergleichs.

### Abgrenzungen bei Versuchsdiagnose und Wiederholung präzisiert

EVAL-01 beschreibt den manuellen Neustart eines Vergleichs. EVAL-02 und EVAL-07 verweisen für den späteren Protokollabruf auf EVAL-08. EVAL-02 und EVAL-05 benennen die Rangfolge vor Anwendung der Auswahlgrenze ausdrücklich.

### Umgang mit mehrdeutigen Einzelfragen festgehalten

Für mehrdeutige Einzelfragen gelten die allgemeinen Antwortregeln aus CHAT-01. Die fragende Person beurteilt die Brauchbarkeit der angezeigten Antwort selbst.

### Einfache Protokolle für frühere Versuchsläufe festgelegt

EVAL-08 beschreibt den späteren Abruf von Laufstatus und Fehlern über ein einfaches Protokoll. Neue Versuche starten durch eine neu gestellte Anfrage.

### Diagnose fehlgeschlagener Versuchsläufe festgelegt

EVAL-07 verlangt, dass bei einem fehlgeschlagenen Lauf der betroffene Schritt, der bekannte Fehlergrund und die Ergebnisse und Dauern der erfolgreich abgeschlossenen Schritte nachvollziehbar sind.

### Fachliche Anforderungen auf Lücken und Überschneidungen geprüft

CHAT-01 enthält zusätzliche Abnahmekriterien für die vollständig beantwortbare Frage und präzisiert den Fall thematisch relevanter Texte ohne ausreichende Belege. Die Regeln zu gemeinsamer Kandidatenbasis, Laufbeobachtung und Importzuordnung verweisen auf die jeweils zuständige Anforderung.

### Auswählbare Importvarianten fachlich festgelegt

IMP-02 beschreibt die parallele Bereitstellung unterschiedlich aufbereiteter Dokumente, die Auswahl für das Retrieval und die eindeutige Zuordnung der entstandenen Daten zu den tatsächlich verwendeten Importparametern.

### Vergleich über die vollständige RAG-Kette festgelegt

EVAL-06 beschreibt den Vergleich zweier Retrieval-Trefferzahlen bis zur vollständigen Antwort. Je Lauf werden die drei Schrittdauern und die Gesamtdauer der RAG-Anfrage zugeordnet.

### Vorbereitung der Versuchsbasis fachlich festgelegt

IMP-01 verlangt für kontrollierte Vergleiche dieselbe vollständig importierte Dokumentmenge in beiden Varianten. Unvollständige Bestände werden deutlich gekennzeichnet und bleiben für Diagnoseläufe verwendbar.

### Einfache Bedienung für den Geschichts-Chat festgehalten

Die fachlichen Anforderungen dokumentieren eine einfache Oberfläche zur Frageeingabe und zur Anzeige der Antwort oder Fehlermeldung als Randbedingung.

### Retrieval- und Reranking-Dauer als Vergleichskriterien dokumentiert

EVAL-03 und EVAL-05 messen je Lauf vom Start der jeweiligen Anfrage bis zum Vorliegen der vollständigen Trefferliste beziehungsweise des vollständigen Reranking-Ergebnisses. Die Dauer wird der jeweils verwendeten Konfiguration zugeordnet.

### Vergleich verschiedener Reranker entworfen

EVAL-05 beschreibt den Vergleich zweier Reranker für eine einzelne Frage bei konstanter Kandidatenliste und Auswahlgrenze.

### Messgrenze für die Antwortzeit in EVAL-04 bestätigt

Die Messung beginnt mit dem Start der Generierungsanfrage und endet, sobald die vollständige Antwort vorliegt.

### Vergleich von Antwortmodellen bei festem Kontext beschrieben

EVAL-04 legt die manuelle Bewertung einzelner Antworten und die Antwortzeit pro Modelllauf als Vergleichskriterien fest. Der genaue Messzeitraum ist offen.

### Technische Ausfälle im Geschichts-Chat fachlich abgegrenzt

CHAT-03 beschreibt verständliche Meldungen bei Ausfällen der Quellensuche und der Antworterstellung. Die Abnahmebeispiele unterscheiden beide Fälle von einer Quellenlücke.

### Kontrollierte Retrieval-Vergleiche dokumentiert

EVAL-03 erfasst den Vergleich von Embedding-Modellen und einen eigenen Vergleich mit variabler Retrieval-Treffergrenze. In beiden Fällen wird der Rang eines vorab festgelegten relevanten Chunks anhand seiner ID nachvollzogen.

### Vier Diagnosefälle für misslungene RAG-Antworten dokumentiert

EVAL-02 beschreibt, wie der Weg eines erwarteten Belegs vom Retrieval über die Auswahl bis zum tatsächlich übergebenen Kontext anhand der Chunk-IDs nachvollziehbar sein soll. Eigene Abnahmebeispiele erfassen die vier möglichen Befunde.

### Fachlichen Umgang mit widersprüchlichen Quellen dokumentiert

CHAT-02 beschreibt den bestätigten Umgang mit einem unauflösbaren Quellenwiderspruch. Das Abnahmebeispiel verbindet einen belegten Heerführer mit zwei widersprüchlichen Angaben zur Truppenstärke.

### Grundfall und Wiederholbarkeit für EVAL-01 bestätigt

EVAL-01 beschreibt den Vergleich für eine einzelne Frage und die erneute Ausführung mit derselben gespeicherten Kandidatenliste und dokumentierter Reranker-Konfiguration. Der Ausbau um eine Evaluation mit Gold-Fragen, Gold-Antworten und Metriken ist als Vorhaben erfasst.

### Quellenangaben für Chat und Experimente geklärt

Für CHAT-01 genügt die quellengebundene Antwort ohne klassische Zitierstellen. EVAL-01 hält fest, dass die im Experiment verwendeten Chunks je Variante anhand ihrer IDs identifizierbar sein müssen.

### Antwortverhalten des Geschichts-Chats fachlich bestätigt

CHAT-01 legt fest, wie der Chat vollständig, teilweise oder gar nicht aus den verfügbaren Quellen beantwortbare Fragen behandelt. Zwei Abnahmebeispiele beschreiben die Fälle mit teilweiser und fehlender Antwort. Die Form der Quellenangabe ist offen.

### Vorlage für fachliche Anforderungen entworfen

Die Markdown-Vorlage enthält je einen Entwurf für den Geschichts-Chat bei lückenhafter Quellenlage und für einen kontrollierten Vergleich mit und ohne Reranking. Die vorgesehenen Abnahmeprüfungen stehen bei den Beispielen.

## 2026-12-16

### Korrigierten Fehlervertrag in vectorpod ausgerollt

Release `2026-12-16T16-37-53.127Z` läuft mit RAG-API `9158d564b7f0`, Vector-API `60e2cb7c3adf` und Reranker `f2ae129a4bcb`. In zwei isolierten Läufen brach der CLI-Ende-zu-Ende-Fall unmittelbar nach dem Neustart des Test-Vector-Containers ab. Der vollständige Wiederholungslauf mit denselben Image-IDs und dem Neustarttest am Ende bestand mit 27 Tests. Der Rollout nutzte diese geprüften Images.

Im laufenden Pod waren alle drei Dienste bereit. Eine RAG-Anfrage lieferte eine Antwort mit zwei ausgewählten Chunks. Eine ungültige Vector-Suche lieferte HTTP 400. Ein fehlendes Ollama-Modell lieferte HTTP 503 mit `model-unavailable`. Das korrelierte RAG-Log enthielt den Upstream-Status 404. Isolierte Container mit denselben Image-IDs bestätigten HTTP 504 nach zwei Retrieval-Timeouts, HTTP 503 beim Verbindungsfehler sowie den Vector-Vertrag bei nicht erreichbarer Datenbank einschließlich HTTP 200 für `/actuator/info`.

PostgreSQL behielt Container-ID, Startzeit und Volume `pgvector-data`. Die fünf Set-Zählungen und der Prüfabdruck aller 21.616 gespeicherten Zeilen stimmten vor und nach dem Rollout überein.

### Fehlervertrag der RAG- und Vector-API umgesetzt

Die RAG-API meldet endgültige HTTP-Provider-Timeouts als 504 und unterscheidet fehlende Modelle von allgemeinen Dienstausfällen. Das strukturierte Fehlerereignis erfasst den Upstream-HTTP-Status, eine gültige bestätigte Request-ID und den verfügbaren Problemtyp. Die Vector-API meldet Verbindungsverluste während SQL-Ausführung und Commit als 503. Bei fehlendem Vektorschema liefert `/actuator/info` die verfügbaren lokalen Informationen.

420 Unit-Tests waren erfolgreich. Der isolierte Vector-Test bestätigte den Info- und Health-Vertrag vor und nach Wiederherstellung des Schemas. Der isolierte RAG-Container meldete ein fehlendes Antwortmodell am lokalen Ollama mit HTTP 503 und `model-unavailable`. Alle drei separat ausgeführten Monitoring-Prüfungen bestanden. Sie belegten HTTP 504, zwei korrelierte Timeout-Versuche im Tempo-Trace, die Darstellung je Versuch in Grafana und die Bereinigung von Provider-Fehlern. Die HTTP-Upstreams des Monitoring-Tests waren kontrollierte Testdienste.

Der vollständige Podman-Lauf mit RAG, Reranker und lokalem Ollama bestand mit 26 Tests. Der zusätzlich aufgenommene Modellfehlerfall bestand im separaten Lauf.

### Testregeln in AGENTS.md verlinkt

Der Abschnitt Tests verweist auf die Regeln zu Testimporten, Testdoubles und Monkeypatch-Zielen. Linkziel und Diff wurden geprüft. Laufzeittests entfielen.

### Regeln für Testdoubles und Patchziele im Testkonzept präzisiert

Kapitel 8.1 beschreibt statisch auflösbare Importe und Patchpfade, den Umgang mit dynamisch geladenen Modulen, das Zurücksetzen von Testzustand und die Prüfung neuer Testdateien in IntelliJ. Die Änderung betrifft die Dokumentation. Laufzeittests entfielen.

### IntelliJ-Fehlmeldung im Rom-Ende-zu-Ende-Test behoben

Die unveränderte Typprüfung für Metrikwerte referenziert `int` ausdrücklich als `builtins.int`. IntelliJ meldet in `tests/podman/test_rag_e2e.py` keine Fehler mehr. `test_early_rome_question_end_to_end` bestand mit isolierten Podman-Ressourcen und lokalem Ollama in 63,59 Sekunden.

### IntelliJ-Referenzfehler in weiteren Unit-Tests behoben

Die IntelliJ-Dateianalyse meldete in sechs der elf weiteren Unit-Testdateien insgesamt 30 unaufgelöste Monkeypatch-Ziele. Importierte Namen werden mit vollqualifizierten Pfaden an ihrem Verwendungsort gepatcht. Dynamisch geladene Testmodule verwenden ihr Modulattribut-Wörterbuch. Nach der Anpassung meldete IntelliJ in allen geprüften Unit-Testdateien keine Fehler. Alle 406 Unit-Tests bestanden. Podman-Tests entfielen, da nur Test-Patchziele angepasst wurden.

### IntelliJ-Meldungen an HTTP-Fehlertests behoben

Zwei Patchziele in `tests/unit/test_http_errors.py` verwenden vollqualifizierte Pfade. Fünf Stellen patchen das dynamisch geladene Vector-Modul über sein Modulwörterbuch. Die IntelliJ-Dateianalyse meldete vor der Anpassung sieben Fehler und danach keinen. Alle 406 Unit-Tests bestanden. Podman-Tests entfielen, da nur Test-Patchziele angepasst wurden.

### API-Images im laufenden vectorpod aktualisiert

Der erste Ausrolllauf stoppte vor dem Containerwechsel, weil der Teststack im Monitoring-Netz Ollama nicht automatisch erreichte. Beim Wiederholungslauf mit `scripts/update-api-images.ps1 -Monitoring` wurde der aus dem Testnetz erreichbare Ollama-Endpunkt über `OLLAMA_CONTAINER_URL` angegeben. Alle 25 Podman-Tests bestanden mit den ausgerollten Images in 134,43 Sekunden.

Release `2026-12-16T10-01-55.406Z` läuft im `vectorpod`: Reranker `ebde05051d04`, Vector-API `fe8aea7fc988` und RAG-API `1492cf6b61a4`. Health-Abfragen bestanden. Die Live-Prüfung lieferte eine RAG-Antwort mit zwei ausgewählten Chunks und bestätigte den Einzelabruf. `/evaluate/rerank` bewertete sichtbaren, leeren und reinen Leerraumtext mit den erwarteten Indizes. Die Datenbankidentität, Startzeit und Mounts blieben gleich. Die Vector-API meldete vor und nach dem Wechsel 21.616 Chunks in fünf Sets. Der Monitoring-Pod lief weiter.

### Vollständige Podman-Testsuite mit Ollama bestanden

`python -m pytest -c tests/pytest.ini tests/podman --all -rs --tb=short` lief mit isolierten Podman-Testressourcen und lokalem Ollama. Alle 25 Tests bestanden in 138,99 Sekunden. Dazu gehörten beide optionalen Importtests mit Ollama: Keyword-Anreicherung und Embeddings mit echten Modellen sowie Speichern und Abrufen der Experimentvarianten unter ihren konfigurierten Set-IDs. Es gab keine fehlgeschlagenen oder übersprungenen Tests.

### Reranking-Vertrag, Modellkennungen und Importdiagnose präzisiert

Der Reranker bewertet auch leere Dokumenttexte. RAG prüft die von Reranking und Generierung gemeldeten Modellkennungen. Importfehler enthalten die Request-ID des betroffenen HTTP-Aufrufs. Die Bausteinsicht definiert Leerraum über Unicode-Codepunkte.

406 Unit-Tests waren erfolgreich. Im isolierten Podman-Test bestand der gemischte Reranking-Fall mit echtem Modell sowie der Import-Integrationstest ohne Ollama. Zwei Importvarianten mit Ollama waren in diesem Lauf deaktiviert. Ein separater Podman-Lauf mit lokalem Ollama bestand den CLI- und den Rom-Ende-zu-Ende-Fall. Die 29 dokumentierten Leerraumzeichen stimmen mit Python und dem SQL-Constraint überein. Fehlerhafte Modellkennungen und Importfehler mit Request-ID wurden an den regulären Einstiegen mit Testdoubles geprüft.

## 2026-12-13

### API-Logs und Endpunktstatistik in eigene Grafana-Dashboards gelegt

Das Dashboard **API-Logs** übernimmt die Logansicht samt standardmäßig ausgeblendeten Actuator-Aufrufen aus **RAG-Monitoring**. **API-Endpunktstatistik** bietet eine Detailansicht für jeden der 20 Endpunkte. Sie zeigt für den gewählten Zeitraum die Anzahl der Aufrufe und die mittlere, minimale sowie maximale serverseitige Laufzeit aus Tempo. Eine Übersicht zeigt die Anzahl je Endpunkt mit Messdaten.

Die drei provisionierten Dashboards wurden im laufenden Grafana geprüft. Beide Actuator-Filterstellungen, die Endpunktauswahl und die Übersicht wurden im Browser geprüft. Für alle 20 Endpunkte lieferte Tempo alle vier Kennzahlen für den vorhandenen Live-Prüflauf. Die JSON-Dateien und der Diff wurden geprüft.

### Actuator-Aufrufe in der Grafana-Logansicht umschaltbar gemacht

Das neue Panel **API-Logs** im Dashboard **RAG-Monitoring** blendet `/actuator` und seine Unterpfade standardmäßig aus. Über **Actuator-Aufrufe → Anzeigen** bleiben sie bei Bedarf sichtbar. Die Filterung erfolgt in der Dashboard-Abfrage, sodass Loki sämtliche Einträge weiterhin speichert. Beide Einstellungen wurden über Loki und im laufenden Grafana-Browser mit `GET /chunks` und `GET /actuator/health` geprüft. Die Prüf-IDs beginnen mit `actuator-toggle-877e87ea6570`.

### JSON-Logs der drei APIs in Grafana Explore verfügbar gemacht

Der Monitoring-Pod enthält Loki 3.7.0 und Grafana Alloy 1.22.1. Alloy liest das Podman-Journal der drei API-Container schreibgeschützt und übergibt die JSON-Zeilen an Loki. Loki speichert die Logs sieben Tage. Grafana provisioniert Loki als eigene Datenquelle neben Tempo. Architekturentscheidung, Bausteine, Verteilung und betriebliche Abnahme sind in arc42 dokumentiert.

Im laufenden Stack wurde für jede API ein eigener lesender Request ausgeführt. Die JSON-Abschlusszeilen aus `podman logs` stimmten mit denen der Loki-Datenquelle überein und erschienen in Grafana Explore nach Request-ID. Die beiden Prüfläufe vor und nach einem Alloy-Neustart verwendeten die Präfixe `loki-live-e063df6e64a0` und `loki-live-44132a44a53d` mit dem jeweiligen Dienstnamen als Suffix. Der wiederholte Start des Monitoring-Pods behielt Container-IDs und Startzeiten bei. Die Alloy-Konfiguration wurde mit `alloy validate` geprüft.

Der bestehende Tempo/Grafana-Regressionslauf bestand mit Google Chrome alle drei Tests. Der Wechsel zu Chrome folgte auf Timeouts beim Start der Dashboard-Testseite mit Edge. Ein Austausch der laufenden API-Container war für die Log-Abnahme nicht erforderlich.

### Abnahme von Querschnittsverträgen für Rekonstruktionen festgelegt

`AGENTS.md` und das arc42-Testkonzept verankern die Abnahme gemeinsamer Garantien an den betroffenen regulären Einstiegspunkten. Die Regeln gelten auch beim Zusammenführen, Ersetzen oder Entfernen von Implementierungen und verlangen einen Nachweis des belegten Geltungsbereichs. Diff, Verweis und Erhalt der dateispezifischen Agentenanweisungen wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Grafana-p95 mit exakten Tempo-Span-Dauern verglichen

Für dieselben 20 Live-Requests unter `live20-45bc99efaca0` wurden die exakten Tempo-Dauern aus den gespeicherten Start- und Endzeitpunkten berechnet und mit JSON-Log und Dashboard-p95 verglichen. Die HTTP-Server-Spans waren 0,168 bis 0,384 ms länger als die Logmessung. In allen 20 Fällen entsprach der p95 der oberen Grenze des jeweiligen Tempo-Histogrammintervalls. Bei `POST /process` lagen Log, exakter Span und p95 bei 2.278,603 ms, 2.278,912814 ms und 4.294,967296 ms.

### Alle 20 Endpunkte im laufenden Stack nachgewiesen

Für den Prüflauf `live20-45bc99efaca0` wurden alle 20 registrierten API-Endpunkte im laufenden `vectorpod` aufgerufen. Zu jedem Aufruf wurden Request-ID, Dienst, Methode, Routenvorlage und Status im JSON-Abschlusslog abgeglichen. Die Laufzeitabfrage des Grafana-Dashboards lieferte über die Tempo-Datenquelle für alle 20 Kombinationen einen positiven Messwert. Weitergereichte Request-IDs wurden anhand von Dienst und Route dem jeweiligen Aufruf zugeordnet.

18 Aufrufe lieferten HTTP 200. `POST /vectors` und `DELETE /chunks` lieferten bei leeren JSON-Objekten HTTP 400 in der Validierung vor dem Datenbankzugriff. Vor und nach der Prüfung waren insgesamt 21.616 Chunks in fünf Embedding-Sets vorhanden. Die Chunkzahlen je Set stimmten ebenfalls überein.

### JSON-Logging und Endpunktlaufzeiten im laufenden Podman-Stack verifiziert

Der erste Ausrolllauf brach vor dem Containerwechsel ab. Der Retry-Test suchte das alte Textformat, und der isolierte RAG-Container konnte Ollama über die automatische Suche nicht erreichen. Der Test prüft nun dieselben Retry-Felder im JSON-Format. Für den Wiederholungslauf wurde der im Testnetz geprüfte Ollama-Endpunkt über `OLLAMA_CONTAINER_URL` gesetzt.

Mit Freigabe `2026-12-13T09-11-24.390Z` bestanden alle 24 Podman-Integrationstests. Die drei APIs wurden in `vectorpod` aktualisiert und meldeten `healthy`. Die Live-Prüfung bestätigte 21.616 Chunks in fünf Embedding-Sets, zwei gültige Reranking-Scores und eine RAG-Antwort mit zwei ausgewählten Chunks. PostgreSQL-Container und Datenvolume blieben erhalten.

Sechs zusätzliche Live-Requests unter `rollout-3a08ae7d2cea` lieferten HTTP 200, korrelierte JSON-Abschlusslogs und Laufzeitwerte über Grafanas Tempo-Datenquelle. Geprüft wurden `GET /chunks`, `POST /evaluate/rerank`, `POST /rerank` und `GET /actuator/info` auf allen drei Diensten.

### Grafana-Laufzeiten auf alle API-Endpunkte ausgeweitet

Das Laufzeitpanel wertet die HTTP-Server-Spans aller drei APIs aus und zeigt das 95. Perzentil je Dienst, Methode und Routenvorlage. Die aktualisierte Abfrage wurde im laufenden Grafana-Dashboard geprüft. Der gemeinsame HTTP-Abschlusshook protokolliert jeden aufgerufenen Endpunkt mit Request-ID und Dauer.

Die drei Podman-HTTP-Integrationstests mit aktiviertem Monitoring und die drei Monitoring-Regressionstests waren erfolgreich. Für alle 20 Endpunkte wurden JSON-Abschlusslogs mit Request-ID und Dauer sowie positive Messwerte aus der TraceQL-Abfrage geprüft. Die 398 Unit-Tests waren ebenfalls erfolgreich.

### Logging der drei APIs vereinheitlicht

RAG-API, Vector-API und Reranker geben Anwendungs- und HTTP-Abschlussereignisse im gemeinsamen JSON-Format mit Request- oder Prozesslauf-ID aus. Bei fehlgeschlagener Ollama-Suche enthält die interne Warnung Kandidatenadressen und Probeursachen zusammen mit Request-ID und Verarbeitungsschritt. Die HTTP-Fehlerantwort bleibt allgemein.

Die 398 containerfreien Unit-Tests waren erfolgreich. Neue Prüfungen decken das Zugriffslog aller drei APIs und einen Ollama-Ausfall mit zwei unterschiedlich fehlgeschlagenen Kandidaten über `POST /process` ab.

Die beiden Podman-Integrationstests in `tests/podman/test_http_errors.py` waren mit aktiviertem RAG und Reranker erfolgreich. Sie prüften die HTTP-Fehlerverträge und Healthchecks der drei frisch gebauten API-Images.

## 2026-12-11

### Klärung offener Entscheidungen vor der Umsetzung festgelegt

`AGENTS.md` verlangt, offene Entscheidungen mit Auswirkungen auf Schema, Schnittstellen oder Bedienung anhand eines konkreten Ablaufs mit dem Nutzer zu klären. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Änderung der Arbeitsregeln.

### Changelog-Vorgabe für wesentliche Wiederholungen ergänzt

Bei wesentlichen Wiederholungen hält das Changelog künftig Auslöser, Korrektur und Prüfnachweis kurz fest. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Vorabprüfung für Integrationsläufe ergänzt

Das Testkonzept beschreibt je nach Testgruppe die Vorabprüfung von Podman-Erreichbarkeit, Dienstbereitschaft und Grafana-Zugang. Diff und Abgleich mit den Voraussetzungen im README wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Konkretes Abnahmebeispiel in die Architekturprüfung aufgenommen

Bei Änderungen an Zuständigkeiten, Schnittstellen oder persistenten Daten verlangt `AGENTS.md` vor der Umsetzung ein konkretes Abnahmebeispiel mit Soll-Vorgabe, Einstieg, Aufrufern, erwartetem Verhalten und vorgesehenem Nachweis. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Änderung der Arbeitsregeln.

### Monitoring nach dem Tempo-Austausch verifiziert

Alle drei Monitoring-Regressionstests bestanden in 43,64 Sekunden. Die Tests prüften die Zuordnung der Timeout-Versuche, ihre Anzeige im gerenderten Grafana-Dashboard und die bereinigte Provider-Fehlermeldung. Eine neue Live-Abfrage an die RAG-API lieferte HTTP 200 mit zwei Treffern nach dem Reranking. Ihr Trace `40354370ad4058d00aa430785fb4e060` war über Grafanas Tempo-Datenquelle mit neun Spans abrufbar, darunter die Aufrufe der Vector-API und des Rerankers.

### Healthchecks für Grafana und Tempo ausgerollt

Das Startskript setzt für Grafana einen Check auf `/api/health`. Tempo verwendet ein abgeleitetes Image mit BusyBox für den Check auf `/ready`. Das Tempo-Image wurde mit eigenem Testvolume geprüft. Im laufenden Monitoring-Pod wurde der Grafana-Check ohne Neustart aktiviert und der Tempo-Container mit dem vorhandenen Volume neu erstellt. `podman ps` zeigte beide Container als `(healthy)`, und Grafana erreichte Tempos Readiness-Endpunkt. Pod-ID, Erstellungszeiten und Speicherpfade der vorhandenen Volumes blieben gleich. PowerShell-Syntax und Diff wurden geprüft.

### API-Images mit Healthchecks ausgerollt

Die drei API-Images wurden neu gebaut und nach 23 bestandenen isolierten Podman-Integrationstests einschließlich Ollama als Freigabe `2026-12-11T08-10-10.021Z` ausgerollt. `podman ps` zeigte für `vector-api`, `rag-api` und `reranker` jeweils `(healthy)`. Container-ID, Startzeit und Volume-Einbindung von `vectordb` stimmten vor und nach dem Rollout überein. Die Vector-API meldete weiterhin 21.616 Chunks in fünf Embedding-Sets. Die Live-Prüfung der RAG-API lieferte eine Antwort mit zwei Treffern nach dem Reranking.

### Podman-Healthchecks für die API-Container ergänzt

Die drei API-Images prüfen ihren lokalen `/actuator/health`-Endpunkt. Das API-Buildskript verwendet das Docker-Imageformat, damit Podman die Healthcheck-Konfiguration aus dem Image übernimmt und den Status in `podman ps` anzeigt. Der Reranker erhält eine längere Startfrist für das Laden des Modells.

394 Unit-Tests und 15 isolierte Podman-Integrationstests bestanden. Der neue Test bestätigte `(healthy)` in `podman ps` für alle drei API-Container. Acht optionale Ollama-Tests blieben deaktiviert, da die Healthchecks ohne Ollama erfolgen.

### Actuator-Endpunkte an Spring Boot 4.2 angeglichen

Die drei APIs liefern Discovery-Links unter `/actuator`, den Gesamtstatus unter `/actuator/health` und den Buildzeitpunkt unter `/actuator/info`. Beide JSON-Medientypen werden über `Accept` ausgehandelt. Ist die Datenbank nicht erreichbar, liefert die Vector-API weiterhin die verfügbaren Info-Felder und lässt `embeddingSetIds` weg. Die Podman-Start-Fixture prüft den Buildzeitpunkt über `info`. Das Aktualisierungsskript fordert `application/json` an und erkennt fehlende Embedding-Set-IDs.

394 Unit-Tests und 14 isolierte Podman-Integrationstests mit RAG und Reranker bestanden. Der Vector-Test prüfte den verzögerten Datenbankstart, den Ausfall und den Wiederanlauf. Acht optionale Tests mit Ollama blieben deaktiviert, da der geänderte Actuator-Vertrag keine Ollama-Aufrufe umfasst. PowerShell-Syntax und Diff wurden geprüft.

## 2026-12-09

### Vollständigen Monitoring-Regressionstest bestätigt

Der Nutzer führte `python -m pytest -c tests/pytest.ini tests/podman/monitoring_regression.py` mit dem bestehenden Monitoring-Pod aus. Alle drei Prüfungen bestanden in 50,86 Sekunden. Damit ist auch die zuvor ausstehende Prüfung der Grafana-Tabelle bestätigt.

### Automatisierten Monitoring-Regressionstest ergänzt

Der separat aufrufbare Pytest-Lauf verwendet einen isolierten RAG-Container mit kontrollierten HTTP-Upstreams und den bestehenden Monitoring-Pod. Er prüft Versuchskennungen und Laufzeiten im Tempo-Trace, die gerenderte Grafana-Tabelle und bereinigte Provider-Fehler. Beide Trace-Prüfungen bestanden. Grafana wies den verfügbaren Zugang mit HTTP 401 zurück, sodass die Dashboard-Prüfung mit einem gültigen Zugang noch aussteht. Die reguläre Podman-Testsammlung enthält weiterhin 22 Tests.

### Versuche und Fehler gemäß ADR 9.10 ausgewertet

Grafana gruppiert HTTP-Spans nach Versuchskennung und verwendet bei Transportfehlern die Dauer aus Sicht der RAG-API. Verarbeitungsspans dokumentieren bereinigte Fehlermeldungen. Im isolierten Test mit dem bestehenden Monitoring-Pod zeigte Grafana drei Aufrufversuche aus fünf Spans. Die zwei Timeout-Zeilen zeigten 251,08 ms und 251,33 ms aus Aufrufersicht. Fehlgeschlagene JSON-Validierung lieferte eine bereinigte Beschreibung im Span. Der absichtlich enthaltene Provider-Rohtext erschien im Trace nicht. Alle 389 Unit-Tests und 22 Podman-Integrationstests bestanden.

Die drei geprüften API-Images wurden im lokalen Stack eingesetzt. Die Rollout-Prüfung bestätigte 21.616 Chunks in fünf Embedding-Sets und eine RAG-Antwort mit zwei Treffern nach dem Reranking. Die Datenbank blieb während des Rollouts in Betrieb.

### ADR 9.10 angenommen und Monitoring abgeglichen

BEO-01 bis BEO-03 wurden anhand der in Tempo gespeicherten Traces über Grafanas Datenquelle erneut geprüft. Ein zusätzlicher isolierter Lauf bestätigte, dass zwei clientseitige Timeouts ihren später erfolgreich abgeschlossenen Server-Spans über die Versuchskennungen zugeordnet werden können. Der Test nutzte den bestehenden Monitoring-Pod. Die Dashboard-Abfragen werten diese Zuordnung und die Dauer aus Aufrufersicht bei Timeouts noch nicht aus. Fachlich erkannte Fehler tragen am Verarbeitungsspan den Ausnahmetyp, jedoch keine bereinigte Fehlerbeschreibung. Diff und Podman-Topologie wurden geprüft. Die vollständigen Unit- und Integrationssuiten wurden für den Architekturabgleich nicht erneut ausgeführt.

### OpenTelemetry, Tempo und Grafana lokal bereitgestellt

Der Monitoring-Pod nutzt persistenten Speicher für Tempo und Grafana. Die drei API-Images erfassen HTTP-Spans, und die RAG-API ergänzt Spans für Verarbeitungsschritte, Ollama-Aufrufe und Fehlerereignisse je Versuch. Das README beschreibt Einrichtung, Trace-Suche und die Wiederverwendung des Monitoring-Pods bei Tests. Der fachliche Pod wurde an das gemeinsame Bridge-Netz angeschlossen und unter Wiederverwendung von `pgvector-data` neu erstellt. Der Bestand blieb bei 21.616 Chunks. Die Ollama-Adresse wurde für den Betrieb im Bridge-Netz explizit gesetzt.

Alle 389 Unit-Tests und nach Angabe der erreichbaren Ollama-Container-URL alle 22 Podman-Integrationstests mit RAG, Reranker und Ollama bestanden. Der isolierte Teststack nutzte den bestehenden Monitoring-Pod. Über Grafanas Tempo-Datenquelle wurden die Span-Hierarchie einer Hannibal-Anfrage mit Reranking, ein Trace ohne Kontext und zwei getrennte Timeout-Ereignisse geprüft. Alle vier Dashboard-Panels lieferten Daten über Grafanas Abfrageschnittstelle. PowerShell-Syntax, Dashboard-JSON und Diff wurden geprüft.

### Unabhängigen Span-Export im Timeout-Diagramm dargestellt

Kapitel 6.1 zeigt, dass die Vector-API für jeden erreichten Suchversuch ihren Server-Span beim Abschluss des Aufrufs exportiert. Der parallele Zweig verdeutlicht die Unabhängigkeit von Timeout und Wiederholung in der RAG-API. Der Diff wurde geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Export der Server-Spans im Erfolgsdiagramm zeitlich zugeordnet

Das Sequenzdiagramm in Kapitel 6.1 zeigt den Export durch Vector-API und Reranker jeweils beim Abschluss ihres HTTP-Aufrufs. Der Diff und die Reihenfolge der Exportpfeile wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Messverantwortung im Erfolgsdiagramm klargestellt

Das Sequenzdiagramm in Kapitel 6.1 weist die HTTP-Laufzeiten von Suche und Reranking den Server-Spans der Ziel-APIs zu und zeigt deren direkten Export nach Tempo. Diff und Abgleich mit ADR 9.10 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Laufzeitsicht um doppelte Ablaufbeschreibungen gekürzt

Kapitel 6 nutzt die Sequenzdiagramme für die Aufrufreihenfolge. Der Fließtext hält ergänzende Schnittstellenregeln, Messgrenzen und Sonderfälle fest. Diff und Abgleich mit den Diagrammen wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Sequenzdiagramm für die schrittweise Evaluation ergänzt

Kapitel 6.1 zeigt, wie der Aufrufer die Trefferliste aus Retrieval an das optionale Reranking oder direkt an Generate übergibt. Nach einem Reranking-Aufruf übernimmt er dessen Trefferliste für Generate. Diff und API-Felder wurden anhand des Quellcodes geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Sequenzdiagramme für Dokumentimport und Ollama-Ermittlung ergänzt

Kapitel 6.2 und 6.3 zeigen die Abfolge des Dokumentimports und der Auswahl des Ollama-Endpunkts. Diagramme und Diff wurden mit den dokumentierten Abläufen und dem Quellcode abgeglichen. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Sequenzdiagramm für erfolgreiche RAG-Traces ergänzt

Kapitel 6.1 zeigt für BEO-01, wann die Spans einer Anfrage mit Reranking entstehen und wie die Dienste sie nach Tempo exportieren. Das Diagramm zeigt auch die Trace-Abfrage in Grafana. Diff und Übereinstimmung mit BEO-01 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Sequenzdiagramm für Timeout-Traces ergänzt

Kapitel 6.1 zeigt im Sequenzdiagramm die zwei Suchversuche, ihre Timeout-Ereignisse und den Trace-Export nach Tempo mit anschließender Abfrage durch Grafana. Diff und Übereinstimmung mit BEO-03 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring-Trace in der Laufzeitsicht ergänzt

Kapitel 6.1 zeigt die Span-Hierarchie einer erfolgreichen RAG-Anfrage und beschreibt, wie Timeouts, Wiederholungen und die Messperspektiven in einem Trace sichtbar werden. Diff und Bezug zu ADR 9.10 und BEO-03 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Platzierung und Speicher des Monitorings in Kapitel 7.6 gebündelt

Kapitel 7.6 ordnet Tempo und Grafana ihrem Pod, ihren Volumes und ihren schreibgeschützten Dateieinbindungen zu. Kapitel 7.4 beschreibt den Datenerhalt bei einer Neuerstellung. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring-Beschreibung in Kapitel 7 auf die Verteilung gekürzt

Kapitel 7 konzentriert sich auf Pods, Container-Images, Netz und Ports sowie Volumes und Dateieinbindungen. Für Zuständigkeiten und Datenhaltung verweist es auf Kapitel 5.3.5. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Datenhaltung des Monitorings in der Bausteinsicht ergänzt

Kapitel 5.3.5 beschreibt die Zuständigkeiten für den Trace-Speicher, die Grafana-Datenbank und die Konfigurations- und Dashboard-Dateien. Der Abgleich mit Kapitel 7.4 und der Diff wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring-Speicher im Verteilungsdiagramm ergänzt

Das Diagramm in Kapitel 7.1 zeigt die Volumes für Tempo und Grafana sowie die schreibgeschützten Dateieinbindungen aus dem Projekt-Arbeitsverzeichnis. Der Diff und der Abgleich mit Kapitel 7.4 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Persistente Daten des Monitoring-Pods dokumentiert

Kapitel 7.4 beschreibt die separaten Podman-Volumes für Tempo-Traces und Grafana-Daten sowie die dateibasierte Konfiguration und Dashboard-Provisionierung. Speicherorte, Verhalten bei Container-Neuerstellung und Diff wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring-Netz und Ports in der Verteilungssicht konkretisiert

Kapitel 7.1 zeigt den Monitoring-Pod und seine Verbindungen. Kapitel 7.3 dokumentiert den Grafana-Hostport und die internen Tempo-Ports für Abfragen und OTLP/HTTP. Diagramm, Porttabelle und Diff wurden auf Konsistenz geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring-Container in der Verteilungssicht ergänzt

Kapitel 7.2 nennt die offiziellen Images für Tempo und Grafana und ordnet beide Container dem Monitoring-Pod zu. Kapitel 7.3 verweist für die Grafana-Anbindung auf Kapitel 7.6. Herstellerquellen, Querverweise und Diff wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Monitoring in Baustein- und Verteilungssicht ergänzt

Kapitel 5 ordnet Instrumentierung, Trace-Speicherung und Auswertung den APIs, Tempo und Grafana zu. Kapitel 7 und ADR 9.10 dokumentieren einen vom fachlichen Stack getrennten Podman-Pod für Grafana und Tempo. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

## 2026-12-08

### Monitoring-ADR auf die Architekturentscheidung gekürzt

ADR 9.10 begründet die Werkzeugwahl und den Einsatz von Decorators anhand der Anforderungen an die Diagnose und die Trennung der Verantwortlichkeiten. Diff und ADR-Struktur wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Projektvorgaben im Monitoring-ADR klargestellt

ADR 9.10 leitet Decorators aus der Trennung von Instrumentierung und fachlicher Verarbeitung ab. Standardwerkzeuge für Speicherung und Auswertung folgen aus dem Projektziel. Der Vergleich konzentriert sich auf Standardlösungen für Einzelanalysen und Statistiken über Versuchsreihen. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Einsatz von Decorators im Monitoring-ADR begründet

ADR 9.10 beschreibt, wie Decorators die Span-Verwaltung von der fachlichen Anwendungslogik trennen. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Instrumentierung im Monitoring-ADR konkretisiert

ADR 9.10 beschreibt Decorators für Verarbeitungsschritte und HTTP-Instrumentierung für die gesamte RAG-Anfrage und einzelne Aufrufversuche. Vector-API und Reranker messen ihre eingehenden Aufrufe selbst. Die RAG-API misst Aufrufe an Ziele ohne eigene Instrumentierung und erfasst Transportfehler pro Versuch. Der Diff und der Bezug zu BEO-03 wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### ADR zum Monitoring auf interaktive Trace-Analyse ausgerichtet

ADR 9.10 empfiehlt OpenTelemetry, Tempo und Grafana. Die Abwägung priorisiert die grafische Untersuchung einzelner Anfragen und vorbereitete Dashboards für Anwender mit wenig SQL-Erfahrung. DuckDB und Loki bleiben als erwogene Alternativen dokumentiert. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### ADR zum Monitoring auf Standardwerkzeuge ausgerichtet

ADR 9.10 empfiehlt die DuckDB CLI zur direkten SQL-Auswertung von JSON-Lines-Ereignissen und vergleicht den Ansatz mit Grafana und Loki für laufende Ansichten. Der Diff und die Werkzeugfunktionen anhand der Herstellerdokumentation wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### ADR zum Monitoring vorgeschlagen

Kapitel 9 vergleicht strukturierte Logs, verteiltes Tracing, direkte Datenbankspeicherung und aggregierte Zeitreihen. Der ADR empfiehlt einen eigenständigen JSON-Lines-Datenstrom mit separater Auswertung und begründet die Wahl anhand der drei Prüfszenarien, des lokalen Umsetzungsaufwands und der statistischen Auswertbarkeit. Diff, ADR-Struktur und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Bezeichnung der ID in den Prüfszenarien vereinheitlicht

Die Prüfszenarien zur Beobachtbarkeit in Kapitel 10 verwenden wie Kapitel 4 den Begriff ID. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser redaktionellen Änderung.

### Bezeichnung der ID in der Lösungsstrategie vereinfacht

Kapitel 4 verwendet für die Zuordnung der Monitoringdaten den Begriff ID. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser redaktionellen Änderung.

### Qualitätsziel Beobachtbarkeit gekürzt

Kapitel 1.2 formuliert das Ziel auf Ebene einzelner Anfragen und der unabhängigen Weiterentwicklung des Monitorings. Die konkreten Prüfkriterien stehen in Kapitel 10. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser redaktionellen Änderung.

### Unabhängige Weiterentwicklung von Monitoring und Fach-APIs präzisiert

Kapitel 1.2 und 4 beschreiben einen eigenständigen Datenweg für das Monitoring. Kapitel 10 prüft die Diagnose über diesen Datenweg unabhängig davon, welche Werte die fachlichen APIs ausgeben. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Zwischenergebnisse und getrennte Diagnose als Prüfkriterien ergänzt

Kapitel 1.2 und 4 verlangen die getrennte Erfassung und Auswertung der Diagnosedaten. Kapitel 10 ergänzt prüfbare Zwischenergebnisse für Erfolg, leere Suche und Abbruch sowie eine Prüfung der regulären API-Antwort auf Diagnosedaten. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Qualitätsziel und Lösungsstrategie zur Beobachtbarkeit geschärft

Kapitel 1.2 formuliert das Qualitätsziel ohne Festlegung auf eine Request-ID. Kapitel 4 begründet die vorhandene Request-ID mit der Zuordnung von Aufrufen, Laufzeiten und Fehlern zur jeweiligen RAG-Anfrage. Die Wahl der Protokollierung ist einem eigenen ADR vorbehalten. Diff und Querverweise wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Beobachtbarkeit pro RAG-Anfrage konkretisiert

Kapitel 1.2 fordert eine Aufrufübersicht mit Einzeldauern, Gesamtdauer und Fehlern. Kapitel 10 beschreibt drei Prüfszenarien für Erfolg, fehlenden Kontext und Timeouts mit Wiederholung. Kapitel 4 vergleicht strukturierte Logs auf Basis der bestehenden Request-ID mit verteiltem Tracing und empfiehlt strukturierte Logs für den lokalen Betrieb. Querverweise und Diff wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Beobachtbarkeit unabhängig von fachlichen Antworten beschrieben

Kapitel 1.2, 4 und 10 beziehen Beobachtbarkeit auf Betriebszustand und Fehlerdiagnose. Die Prüfszenarien verwenden den Health-Endpunkt der Vector-API und über die Request-ID zugeordnete Dienstlogs. Querverweise und Diff wurden geprüft. Für die Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Beobachtbarkeit als Qualitätsziel ergänzt

Kapitel 1.2 nennt Beobachtbarkeit als Qualitätsziel. Kapitel 10 ergänzt Prüfszenarien für die Trefferauswahl und die Laufzeiten der RAG-API und verweist für die Fehlerdiagnose auf TST-03. Kapitel 4 ordnet dem Ziel die dokumentierten Antwortdaten und Diagnoseinformationen zu.

Querverweise und Diff wurden geprüft. Da sich nur die Dokumentation geändert hat, wurden keine Unit- oder Integrationstests ausgeführt.

## 2026-12-06

### Offene Arbeiten in TS-17 mit den vorhandenen Tests abgeglichen

Die Suite enthält einen Ende-zu-Ende-Import mit Keyword-Anreicherung und Antwortprüfung, Chunking-Tests mit Mehrfachsplit und Overlap sowie Vector-Tests für Eingabegrenzen, parallele Upserts, Wiederanlauf und Backup-Wiederherstellung. Offen bleiben Suchlastprüfungen und die Qualitätsbewertung mit einem annotierten Referenzkorpus über mehrere Dokumente und Importvarianten. Der Link auf die Qualitätsprüfungen im Testkonzept wurde korrigiert.

Der Abgleich erfolgte anhand des Testquelltexts und der dokumentierten Suchplanprüfung. Für die reine Dokumentationsänderung wurden keine Unit-, Podman- oder Ollama-Tests ausgeführt.

### TS-40 behoben

Git ignoriert Python-Cacheverzeichnisse, `*.pyc`, `*.pyo` und die Standardausgabe `search_results.json` im Projektstamm. Die drei bereits erfassten Bytecode-Dateien wurden aus dem Index entfernt. Der Hashvergleich bestätigte, dass die lokalen Kopien und beide Dateien namens `search_results.json` unverändert sind.

Die drei JSON-Konfigurationen unter `Ingest/experiments/` werden in Anleitungen und Importtests verwendet und bleiben versioniert. `reranker/search_results.json` enthält eine gespeicherte Beispielabfrage mit Passagen und bleibt versioniert. Aktive Tests referenzieren diese Datei nicht. Der CLI-Integrationstest erzeugt seinen Export im eigenen temporären Verzeichnis.

Die Ignore-Regeln und die verbleibenden Indexeinträge wurden mit Git geprüft. Da sich das Programmverhalten nicht geändert hat, wurden keine Unit-, Podman- oder Ollama-Tests ausgeführt.

### TS-39 behoben

`interact.py` schreibt den Export in eine temporäre Datei im Zielverzeichnis und ersetzt `search_results.json` nach vollständigem Schreiben atomar.

Alle 389 Unit-Tests bestanden. Ein separater CLI-Prozess mit lokalem RAG-Testserver meldete nach einem simulierten Schreibfehler Exitcode 1. Die vorhandene Datei blieb bytegenau erhalten und die temporäre Datei wurde entfernt. Der anschließende erfolgreiche CLI-Aufruf ersetzte den Export durch gültiges JSON. Podman- und Ollama-Integrationstests waren für den lokalen Exportpfad nicht erforderlich.

### TS-38 behoben

Der Dokumentimport verwendet wie die RAG-API Ollamas `POST /api/embed` mit `truncate: false`. Die Importpipeline normiert den geprüften Vektor weiterhin vor dem Speichern. Ältere Konfigurationen mit `embedding.normalize: true` bleiben gültig. Rohvektorimporte mit `embedding.normalize: false` werden bei der Konfigurationsprüfung abgewiesen.

Mit Ollama 0.40.21 und `snowflake-arctic-embed2` lagen die gemessenen Unterschiede nach der Import-Normalisierung unter `8e-9` pro Komponente. Die Import-CLI lieferte mit einem lokalen Vector-API-Testserver einen Vektor mit 1.024 Dimensionen und einem euklidischen Abstand von `3,07e-8` zum normalisierten Ergebnis des alten Endpunkts. Ein überlanger Chunk brach beim Embedding ab. Der Testserver erhielt dabei weder einen Schreib- noch einen Bereinigungsaufruf. Die bestehende Kompatibilitätsprüfung für die RAG-API erzeugt ihren Referenzvektor weiterhin über den alten Endpunkt.

Alle 388 Unit-Tests und der containerfreie Ollama-Test bestanden. Die Podman-Integration blieb wegen fehlenden Zugriffs auf die Podman-Verbindung ungeprüft. Die Live-Prüfung verwendete den laufenden Ollama-Dienst und schrieb ausschließlich an den lokalen Testserver.

### TS-37 behoben

Die Import-CLI nennt beim Abbruch neben der nächsten Chunknummer ein neues Ziel für `--output-dir`. Ein vorhandenes Ziel erhält vor Dienstaufrufen eine eigene Fehlermeldung. Der Exitcode bleibt 1.

Alle 387 Unit-Tests bestanden. Ein Aufruf über `python -m Ingest.pipeline` mit einem lokalen HTTP-Testserver bestätigte den Hinweis nach einem Bereinigungsfehler, die Ablehnung des bisherigen Ausgabeverzeichnisses ohne Dienstaufruf und die erfolgreiche Wiederaufnahme mit einem neuen Verzeichnis. Der Folgeaufruf wiederholte ausschließlich die Bereinigung. Die Podman-Integration wurde wegen fehlenden Zugriffs auf die Podman-Verbindung in der Sitzung ausgelassen. Echte Ollama-Aufrufe waren für die Prüfung der CLI-Diagnose und Wiederaufnahme nicht erforderlich.

### Schuldenregister um vier Befunde ergänzt

TS-37 bis TS-40 dokumentieren den unvollständigen Wiederaufnahmehinweis des Imports, unterschiedliche Ollama-Schnittstellen für Dokument- und Fragevektoren, den Verlust des vorherigen CLI-Exports bei Schreibfehlern und fehlende Git-Ignore-Regeln für generierte Dateien.

Der Wiederaufnahme- und der Exportfehler wurden mit temporären Dateien und simulierten Fehlern nachvollzogen. Der Vergleich der Ollama-Aufrufe und die Prüfung der Ignore-Regeln erfolgten am Quelltext und am Git-Index. Für die reine Dokumentationsänderung wurden keine vollständige Unit-Suite und keine Podman- oder Ollama-Integrationstests ausgeführt.

### RAG-API mit korrigierter Modellanzeige ausgerollt

Im laufenden Pod `vectorpod` wurde `rag-api` durch das Image `localhost/rag-api:answer-model-2026-12-06T17-03-45.570Z` ersetzt. Das Image mit der ID `97d17c4497c3fa86ef24b3627c3abf07615501b5ccab4a1d5b3cd40bff5be1f4` hatte zuvor den gezielten CLI-Integrationstest im isolierten Podman-Stack bestanden. Die neue RAG-API meldete `UP`.

Der Live-Aufruf `python interact.py --query "Wer war Hannibal?"` gegen `http://127.0.0.1:5600` endete mit Exitcode 0, erzeugte eine Antwort mit fünf gefundenen Passagen und zeigte ohne `--answer-model` die Zeile `Modell: gemma4:e4b`. Die Anzeige stimmte mit dem im RAG-Container ermittelten Standardmodell überein. PostgreSQL, Vector-API und Reranker behielten ihre Container-Identitäten, Startzeiten und Mounts. Die Vector-API meldete weiterhin 21.616 Chunks in fünf Embedding-Sets.

### Modellanzeige in `interact.py` korrigiert

`/process` liefert die Kennung des verwendeten Antwortmodells in `answer_model`. `interact.py` zeigt den Wert aus der Dienstantwort an. Bei `no_context` ist das Feld `null` und die Modellzeile entfällt.

Alle 386 Unit-Tests und der gezielte CLI-Integrationstest im isolierten Podman-Teststack bestanden. Die Unit-Tests prüfen Dienststandard, explizite Modellwahl und `no_context`. Der Podman-Test bestätigt die Ausgabe `Modell: phi3:mini` nach einer Generierung mit Ollama.

### TS-32 im isolierten Podman-Teststack geprüft

Der gezielte Integrationstest bestand mit `--include-rag --include-ollama`. Er startete `interact.py` und `analyze.py` als separate Prozesse. Beide erreichten die RAG-API über dieselbe `RAG_API_BASE_URL` mit dynamischem Loopback-Port, fanden den Test-Chunk im dienstseitigen Standard-Set und erzeugten mit `phi3:mini` eine Antwort. Die Prozesse hatten eine abweichende lokale Set-ID und einen absichtlich unbrauchbaren Wert für die entfernte Variable `RAG_API_URL`. Der Test prüfte außerdem den JSON-Export von `interact.py` im temporären Verzeichnis.

### TS-32 behoben

`interact.py` und `analyze.py` beziehen ihre RAG-Adresse ausschließlich aus `RAG_API_BASE_URL` mit dem gemeinsamen Standard `http://127.0.0.1:5600`. Die frühere Einstellung `RAG_API_URL` entfällt. RAG-Aufrufe übernehmen ausgelassene Set- und Modellwerte vom Dienst. Direkte Vector-Aufrufe verwenden bei Bedarf den lokalen Set-Standard.

Alle 386 Unit-Tests bestanden. Die CLI-Schnittstellentests prüfen beide Einstiege über die regulären RAG-Routen mit simulierten Dienstabhängigkeiten. Sie decken Standardadresse, Pfadpräfix, dienstseitige Standards, explizite Optionen und die Set-Wahl für direkte Vector-Aufrufe ab.

### Beispiel für einen neuen Chunker dokumentiert

Das Importkonzept zeigt anhand fester Zeilengruppen, wie ein Chunker implementiert, registriert, per JSON ausgewählt und über die CLI verwendet wird.

### TS-33 umgesetzt

Die Import-Strategieregister bündeln Ausführung und Parameterauflösung einschließlich Defaults. Anreicherungsstrategien legen zusätzlich die Ergebnisprüfung fest, die sowohl nach der Ausführung als auch beim Wiedereinlesen eines Artefakts greift. Konfigurationen und Artefakte der Version 1 bleiben kompatibel.

Alle 382 Unit-Tests und die drei gezielten Podman-Integrationstests der Importpipeline mit aktiviertem Ollama bestanden. Der neue CLI-Test registriert einen Chunker und einen Anreicherer mit eigenen Parametern und prüft Einzelstufen, Komplettimport und Wiederaufnahme aus beiden Artefaktstufen. Ungültige Parameter, abweichende Artefaktkonfiguration und ungültige Anreicherungsergebnisse werden vor Embedding und Speicherung abgewiesen.

### TS-36 ausgerollt

Vector-API, RAG-API und Reranker laufen im Pod `vectorpod` mit dem Image-Tag `update-2026-12-06T15-41-51.107Z`. Beim ersten isolierten Testlauf schlug ein Ollama-Importtest beim Embedding fehl. Im Wiederholungslauf bestanden alle 21 Integrationstests mit denselben Image-IDs. Anschließend wurden diese Images über `-DeployTested` ausgerollt.

Alle drei APIs meldeten `UP`. Die Vector-API meldete 21.616 Chunks in fünf Embedding-Sets. Der Reranker lieferte zwei endliche Scores, und `/process` erzeugte eine Antwort mit zwei ausgewählten Chunks. Das Rollout-Skript bestätigte die unveränderte Identität, Startzeit und Mounts des PostgreSQL-Containers.

### TS-36 im isolierten Podman-Stack geprüft

Alle drei gezielten RAG-Integrationstests bestanden. Der neue Test stoppt die Vector-API des Testpods und prüft über `/evaluate/retrieve`, dass genau ein Retry und ein endgültiger Abhängigkeitsfehler mit derselben `request_id` wie die HTTP-503-Antwort im RAG-Containerlog stehen. Der Testlauf verwendet einen eigenen Pod, ein eigenes PostgreSQL-Volume und eigene Testimages.

### TS-36 umgesetzt

Der RAG-Transport protokolliert Wiederholungen mit der `request_id`. Die gemeinsame HTTP-Fehlerbehandlung protokolliert endgültige Abhängigkeitsfehler und ungültige Upstream-Antworten mit derselben Kennung. Die bisherige separate Warnung bei fehlgeschlagener Ollama-Auflösung entfällt.

Alle 381 Unit-Tests bestanden. Der neue Test löst über `/process` zwei Provider-Timeouts aus und prüft je einen Logeintrag für den Retry und den endgültigen Fehler sowie die gemeinsame Kennung in Provideraufrufen und HTTP-Problemantwort. Podman-Integrationstests konnten wegen fehlenden Zugriffs auf die Podman-Verbindung in der Sandbox nicht ausgeführt werden.

### TS-34 umgesetzt

Die Keyword-Promptfunktionen liefern Systemprompt und Nutzeranfrage. Bei aktivem Reranking gibt `/evaluate/rerank` weiterhin Scores und Eingabeindizes aus. `/process` reicht die sortierten, ausgewählten Treffer an die Generierung weiter. Die gemeinsame Validierung prüft in beiden Pfaden alle Scores vor der `top_k`-Auswahl.

Alle 380 Unit-Tests und sieben gezielte, isolierte Podman-Integrationstests für die Importpipeline und den RAG-Ablauf mit Ollama und Reranker bestanden.

### Lösungsvorschlag für TS-34 zur Trefferauswahl präzisiert

Der [Lösungsvorschlag](docs/11-2-technische-schulden.md#ts-34--ungenutzte-rückgabewerte-und-varianten-an-internen-schnittstellen) sieht Scores und Eingabeindizes weiterhin für die Antwort von `/evaluate/rerank` vor. In `/process` gehen nur die sortierten, ausgewählten Treffer an die Generierung. Beide Pfade sollen weiterhin alle gelieferten Scores vor der Trefferauswahl validieren. Aufrufer, Fehlerkonzept und Diff wurden statisch geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Vector-API und RAG-API mit den entkoppelten Evaluationsschnittstellen ausgerollt

Im Pod `vectorpod` laufen Vector-API und RAG-API mit dem Image-Tag `update-2026-12-06T15-02-37.924Z`. Mit diesen Images bestanden 16 isolierte Integrationstests. Vier Tests mit Reranker-Markierung waren für den auf Vector-API und RAG-API begrenzten Rollout abgewählt.

Alle drei APIs meldeten `UP`. PostgreSQL und Reranker behielten Container-ID, Image, Startzeit und Mounts. Die Vector-API meldete weiterhin 21.616 Chunks in fünf Embedding-Sets. Die Live-Prüfung bestätigte den Umgang mit dem früheren Vector-Parameter `embedding`, beide Evaluationsketten, den `/process`-Vertrag mit aktivem Reranking und einen regulären Aufruf von `analyze.py` mit `phi3:mini`.

### RAG-Evaluationsantworten gestrafft

Die Evaluationsendpunkte geben `query` nicht mehr aus. Rerank lässt `top_k` in der Antwort weg. Generate liefert Kontext und verwendete Chunk-IDs ohne die Trefferobjekte in `results`. Der `/process`-Vertrag für `interact.py` bleibt erhalten.

Alle 380 Unit-Tests und sechs gezielte Podman-Integrationstests für die RAG-API und die Evaluationsabläufe mit Ollama und Reranker bestanden.

### Feld `request` aus der Generate-Antwort entfernt

`/evaluate/generate` liefert die Modellkennung weiterhin in `answer_model`. Aufrufer speichern für Wiederholungen ihren eigenen Anfrage-Body. Das bisherige Antwortfeld `request` entfällt.

Alle 380 Unit-Tests und sechs gezielte Podman-Integrationstests für die RAG-API und die Evaluationsabläufe mit Ollama und Reranker bestanden.

### Folgeanfragen der RAG-Evaluation in den Aufrufer verlagert

Retrieve und Rerank liefern Schrittergebnisse ohne `next_request` und validieren ihre eigenen Eingaben. `analyze.py` erstellt die Generate-Anfrage aus der CLI-Frage, den Suchtreffern und der optionalen Modellwahl. Generate liefert weiterhin `request` zur Wiederholung desselben Schritts.

Alle 380 Unit-Tests und alle 20 isolierten Podman-Integrationstests mit RAG, Reranker und Ollama bestanden.

### Sonderbehandlung für früheren Vector-Parameter `embedding` entfernt

Die Vector-API ignoriert `embedding` in Query-Parametern und JSON. Eine fehlende verpflichtende Set-ID führt weiterhin zu HTTP 400 für `embedding_set_id`. `GET /chunks` zählt ohne Set-ID alle Datensätze.

Alle 382 Unit-Tests und alle 20 isolierten Podman-Integrationstests mit RAG, Reranker und Ollama bestanden.

### Sonderbehandlung für früheres RAG-Feld `filter` entfernt

Alle vier RAG-Endpunkte ignorieren `filter` wie andere zusätzliche Eingabefelder. Retrieve und `/process` wählen das Set anhand von `embedding_set_id` oder verwenden bei fehlender Angabe das konfigurierte Standard-Set.

Alle 380 Unit-Tests und die sieben ausgewählten Podman-Integrationstests für HTTP-Verträge, RAG und die Evaluationsabläufe mit Ollama und Reranker bestanden.

### TS-29 – Eingabevalidierung je RAG-Endpunkt

Die RAG-Endpunkte validieren die von ihnen verwendeten oder weitergegebenen Optionen. Die HTTP-Regressionstests prüfen das Ignorieren fachfremder Optionen, die frühe Ablehnung ungültiger Übergabeoptionen, beide Aufrufketten bis Generate und die Wiederholung der Generierung. Das frühere Feld `filter` wird weiterhin an allen RAG-Endpunkten mit HTTP 400 abgewiesen.

Alle 380 containerfreien Unit-Tests und alle 20 isolierten Podman-Integrationstests mit RAG, Reranker und Ollama bestanden.

### RAG-Fragevektoren über Ollama `/api/embed`

Der RAG-Embedding-Adapter sendet `truncate: false`, erwartet einen einzelnen Vektor mit 1024 Komponenten und normalisiert ihn weiterhin per L2-Norm. Der Import verwendet weiter `/api/embeddings`. Die vorhandenen Embeddings wurden unverändert weiterverwendet.

Alle 372 containerfreien Tests und 16 isolierten Podman-Integrationstests für Vector, RAG und Ollama bestanden. Vier Tests mit Reranker-Markierung waren für den RAG-Rollout abgewählt. Der neue Integrationstest bestätigt die Suche gegen einen mit dem bisherigen Ollama-Endpunkt erzeugten Vektor und die Ausgabe von Prompt-Tokens.

Im laufenden Pod wurde ausschließlich RAG-API auf `update-2026-12-06T13-10-54.859Z` aktualisiert. PostgreSQL behielt Container-ID, Startzeit und Mounts. Die Vector-API meldete weiterhin 21.616 Chunks in fünf Embedding-Sets. Retrieve meldete für „Wer war Hannibal?“ sechs Prompt-Tokens. Die fünf Treffer blieben in derselben Reihenfolge mit Distanzen innerhalb der Prüftoleranz von `1e-6`. Der gespeicherte Stichprobenvektor `pg3062-295` blieb identisch.

### TS-30 – Vector-API und RAG-API ausgerollt

Im laufenden Pod `vectorpod` verwenden Vector-API und RAG-API den Image-Tag `update-2026-12-06T12-40-55.779Z`. Mit diesen Images bestanden 15 isolierte Integrationstests. Vier Tests mit Reranker-Markierung waren für den auf Vector-API und RAG-API begrenzten Rollout abgewählt. PostgreSQL behielt Container-ID, Startzeit und Mounts. Die Vector-API meldete weiterhin 21.616 Chunks in fünf Embedding-Sets. Der laufende Reranker behielt sein Image.

Die Live-Prüfung mit `phi3:mini` bestätigte das Trefferformat, die Distanzdiagnostik sowie die direkte Verkettung von Retrieve mit Generate und die Verkettung über Rerank. Retrieve meldete 0,214 s Gesamtdauer (0,194 s Embedding und 0,019 s Retrieval). Der Embedding-Dienst lieferte keine Tokenzahl. Rerank wählte einen von drei Treffern in 0,120 s aus. Generate meldete nach Rerank 0,707 s und 309 Prompt- sowie 28 Antwort-Tokens. Direkt nach Retrieve meldete Generate 0,477 s und 498 Prompt- sowie 28 Antwort-Tokens.

### TS-30 – Suchtreffer an den API-Grenzen festgelegt

Die Vector-API serialisiert die Suchtreffer explizit. Die RAG-Evaluation übernimmt Set-ID, Chunk-ID, Text und validierte Rankingdistanz. Die interne Zeilen-ID bleibt in der Vector-API verfügbar. Der Rerank-Endpunkt meldet zusätzlich die Dauer der Reranking-Operation, wenn sie ausgeführt wurde.

Alle 368 containerfreien Unit-Tests und alle 19 isolierten Podman-Integrationstests mit `--all` bestanden. Die HTTP-Regressionstests prüfen das Trefferformat, beide Wege zu Generate sowie Laufzeiten und verfügbare Tokenzahlen.

## 2026-12-05

### Vector-API ausgerollt

Im laufenden Pod verwendet die Vector-API das Image `localhost/vectorapi:update-2026-12-05T16-49-55.610Z`. Neun isolierte Standardintegrationstests bestanden mit genau diesem Image. Die zehn optionalen Tests für RAG, Reranker und Ollama waren für den auf die Vector-API begrenzten Rollout abgewählt.

Die Live-Prüfung bestätigte 21.616 Chunks in fünf Embedding-Sets und den regulären Import aus `/app/vector_business.py`. Vector-API, RAG-API und Reranker meldeten `UP`. PostgreSQL behielt seine Container-ID, Startzeit und Mounts.

### Datenbankmodul der Vector-API regulär importiert

Das Datenbankmodul heißt `Vector/vector_business.py`. Flask lädt es per Python-Import. Dockerfile und Build-Eingaben verwenden denselben Dateinamen.

Alle 357 Unit-Tests und 9 isolierten Podman-Standardintegrationstests bestanden. Die 10 optionalen Tests für RAG, Reranker und Ollama waren im Standardlauf deaktiviert.

### Vector-API in Flask-Handler und Datenbankfunktionen aufgeteilt

`Vector/app.py` enthält die HTTP-Grenze. `Vector/vector_business.py` enthält CRUD, Ähnlichkeitssuche, Datenbankprüfungen, Verbindungspool und Transaktionen. Das Vector-API-Image übernimmt beide Dateien.

Alle 357 Unit-Tests und 9 isolierten Podman-Standardintegrationstests bestanden. Die 10 optionalen Tests für RAG, Reranker und Ollama waren im Standardlauf deaktiviert.

### TS-31 – Datenbankzugriffe der Vector-CRUD-Handler ausgelagert

Zählung, Upsert, Bereichslöschung und Textsuche laufen in eigenen Datenbankfunktionen. Die Flask-Handler validieren die Anfrage und erzeugen die HTTP-Antwort nach Abschluss der Transaktion. Damit sind alle fünf in TS-31 erfassten Datenbankzugriffe ausgelagert.

Alle 357 Unit-Tests und 9 isolierten Podman-Standardintegrationstests bestanden. Die 10 optionalen Tests für RAG, Reranker und Ollama waren im Standardlauf deaktiviert.

### TS-31 – Datenbankzugriff beim Chunk-Einzelabruf ausgelagert

`load_chunk()` führt die setgebundene Leseabfrage aus. Fehlt der Chunk, beantwortet `get_chunk()` die Anfrage nach dem Commit mit HTTP 404. Der neue HTTP-Regressionstest prüft Problemtyp, Commit und Rückgabe der Verbindung an den Pool.

Alle 357 Unit-Tests und 9 isolierten Podman-Standardintegrationstests bestanden. Die 10 optionalen Tests für RAG, Reranker und Ollama waren im Standardlauf deaktiviert.

## 2026-12-01

### TS-35 – Textfilterung als Teil des Retrievals

`retrieve_hits()` validiert die Treffer und entfernt leere Treffertexte. Damit enthält `retrieval_duration` bei `/process` und `/evaluate/retrieve` die Filterzeit. Trefferliste, Folgeaufruf und Distanzdiagnostik der Retrieval-Evaluation beziehen sich auf dieselben gefilterten Treffer.

`/evaluate/rerank` übergibt die gelieferten Texte unverändert an den konfigurierten Reranker. Bei deaktiviertem Reranking gibt der Endpunkt die Eingabeliste direkt zurück. Der mitgelieferte Reranker weist leere Dokumenttexte an seiner Schnittstelle zurück.

Alle 356 Unit-Tests bestanden. Die neuen HTTP-Regressionen prüfen die Messgrenze mit kontrollierter Uhr, ausschließlich leere und gemischte Treffer sowie Textübergabe und Indexzuordnung beim Reranking.

Alle 19 isolierten Podman-Integrationstests mit `--include-rag --include-reranker --include-ollama` bestanden.

### TS-28 – Bestandsdatenbank migriert und APIs ausgerollt

Vor der Migration ergab die wiederholte lesende Prüfung 0 leere Chunks unter 21.616 Chunks in fünf Embedding-Sets. PostgreSQL hat den neuen Constraint `vectors_chunktext_nonblank` validiert. Nach dem Rollout bestätigte eine weitere lesende Prüfung dieselben Bestandszahlen.

Vector-API und RAG-API laufen mit dem Image-Tag `update-2026-12-01T17-52-44.788Z`. Alle 15 ausgewählten isolierten Integrationstests einschließlich Ollama bestanden. Vier Reranker-abhängige Tests waren für den auf Vector-API und RAG-API begrenzten Rollout abgewählt.

Alle drei APIs meldeten live `UP`. Die Vector-API wies reine Tabs, gemischten Whitespace und Unicode-Leerzeichen jeweils mit HTTP 400 am Feld `chunktext` ab. Die RAG-Evaluation lieferte für diese Texte `no_context`. Eine reguläre RAG-Anfrage erzeugte eine Antwort mit fünf ausgewählten Chunks.

### TS-28 – Leertextprüfung vereinheitlicht

Import, Vector-API und RAG-Kontextbildung prüfen Chunktext gemeinsam mit `str.strip()`. PostgreSQL verwendet dieselbe Menge von Leerzeichen im Initialisierungsschema und in der transaktionalen Migration. Gültiger Chunktext bleibt beim Schreiben und beim Retrieval unverändert.

Die lesende Bestandsprüfung ergab 0 leere Chunks unter 21.616 Chunks in fünf Embedding-Sets. Die laufende Datenbank hat weiterhin den bisherigen Constraint. Migration und API-Ausrollung stehen aus.

Alle 350 Unit-Tests und 11 Podman-Integrationstests mit `--include-rag` bestanden. Der isolierte Leertexttest prüfte HTTP 400, die PostgreSQL-Regel für alle von Python entfernten Leerzeichen, die Migration des alten Constraints und den unveränderten Text bis zur Kontextbildung. Acht Ollama- oder Reranker-abhängige Tests waren in diesem Lauf deaktiviert.

### TS-27 – Vector-API und RAG-API ausgerollt

Im laufenden Pod verwenden Vector-API und RAG-API das Image-Tag `update-2026-12-01T17-36-40.225Z`. Nach einem Fehler im Ollama-gestützten Importtest bestanden beim Wiederholungslauf mit denselben Images alle 14 ausgewählten Integrationstests. Vier Reranker-Tests waren vom Lauf ausgenommen.

Die Live-Prüfung bestätigte 21.616 Chunks in fünf Embedding-Sets und eine RAG-Antwort mit fünf ausgewählten Chunks. `/search` wies einen float32-Überlauf und `/evaluate/retrieve` einen zu null gerundeten Cosinus-Vektor jeweils mit HTTP 400 am Feld `vector` zurück. Datenbankcontainer, Volume und Reranker blieben unverändert.

### TS-27 – pgvector-Integration nachgeholt

Der Podman-Socket war erreichbar. `test_storage_and_search_vector_limits` bestand in 18,38 Sekunden mit eigener Vector-API und eigenem PostgreSQL/pgvector-Bestand im Test-Pod. Geprüft wurden falsche Vektorlängen, float32-Überlauf, Nullvektoren beim Schreiben und bei der Cosinus-Suche sowie eine gültige Speicherung mit anschließender euklidischer Nullvektorsuche. Der laufende Stack und sein Datenbestand blieben unangetastet.

### TS-27 – Vektorlänge, float32-Darstellung und Nullvektoren validiert

Die gemeinsame Vektorprüfung erhält ihre erwartete Länge vom Aufrufer. Die heutige Tabelle verwendet weiterhin `VECTOR(1024)`. Vector-API und RAG-Retrieval prüfen eingereichte Vektoren auf endliche float32-Darstellung. Die Vector-API weist beim Schreiben und bei der Cosinus-Suche auch Vektoren zurück, deren Komponenten bei der Konvertierung sämtlich zu null werden. Der Import prüft die konfigurierte Länge der Modellausgabe und die Speicherregeln nach optionaler Normalisierung.

Alle 344 Unit-Tests und der separate Ollama-Embedding-Test bestanden. Die Podman-Integration scheiterte beim Aufbau der Testumgebung am nicht erreichbaren Podman-Socket. Der neue Test gegen pgvector blieb dadurch ungeprüft. Der Datenbestand wurde nicht geprüft oder geändert.

## 2026-11-30

### Qualitätsszenarien als Tabellen dargestellt

Kapitel 10 führt die acht Szenarien je Qualitätsziel in einer Tabelle mit Stimulus, Reaktion und Reaktionsmaß. Die bisherigen Linkziele wurden geprüft. Anwendungstests entfielen bei dieser Formatänderung.

### Qualitätsszenarien den vier Qualitätszielen zugeordnet

Kapitel 10 gruppiert alle acht Szenarien nach den Qualitätszielen aus Kapitel 1. Die Fehlerdiagnose wird als TST-03 geprüft. KOS-02 beschreibt den vermiedenen Rechenaufwand bei der Importwiederaufnahme. Verweise und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Qualitätsszenarien nach Qualitätszielen gegliedert

Kapitel 10 enthält acht Szenarien mit Stimulus, Reaktion und Reaktionsmaß. Die Kennungen werden je Qualitätsziel nummeriert. Die vier bisherigen Szenarien heißen ERW-01, TST-01, KOM-01 und KOS-01. Verweise, Szenarioformat und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Architekturentscheidungen mit Lösungsstrategien verknüpft

Alle neun Entscheidungen in Kapitel 9 verweisen auf eine Lösungsstrategie oder auf das geförderte Qualitätsziel. Vollständigkeit, Zielanker und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Pod-Entscheidung aus der lokalen Referenzumgebung verlinkt

Abschnitt 9.7 verweist auf Entscheidung 9.9. Die Begründung zur internen Erreichbarkeit im gemeinsamen Pod steht in 9.9. Zielanker und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Architekturentscheidung zur Pod-Topologie verlinkt

Abschnitt 7.1 der Verteilungssicht verweist auf Entscheidung 9.9. Zielanker und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Gemeinsamen Pod als Architekturentscheidung dokumentiert

[Entscheidung 9.9](docs/9-architekturentscheidungen.md#99-gemeinsamer-pod-für-den-lokalen-betrieb) begründet die lokale Topologie und hält die Abwägung zu Netzwerkisolation, Ports und Lebenszyklen fest. Verweise und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### README-Verweise auf Vector-API und pytest eingeordnet

Die doppelten Beschreibungen zu Vector-Upserts, Verbindungspool und pytest-Importen entfallen im CLI-Abschnitt. Die Start- und Testabschnitte verweisen auf die vorhandenen Fachabschnitte. Abschnittsanker und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### HTTP-Fehlervertrag in Kapitel 8.3 gebündelt

Die bisher im README verteilten Regeln zum HTTP-Fehlervertrag stehen in Kapitel 8.3. Die Betriebshinweise zu Image-Build, pytest-Tempbereich und Importwiederaufnahme stehen bei den jeweiligen Anleitungen. Abschnittsanker und Diff wurden geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Gespeicherten Gold-Chunk für die Analyse wählen

`analyze.py --compare-gold CHUNK_ID` lädt den Referenztext aus der Vector-API und verwendet für den Abruf dasselbe Embedding-Set wie für das Retrieval. Alle 334 Unit-Tests bestanden. Ein CLI-Live-Lauf mit `pg3060-479` im Set `snowflake-arctic-embed2-v2` lieferte Referenzdistanzen, einen Retrievaltreffer und eine Modellantwort. Die separate Podman-Suite wurde für diese CLI-Änderung nach Unit- und Live-Prüfung nicht zusätzlich ausgeführt.

### Textsuche in der interaktiven CLI

`interact.py --find` sucht über die Vector-API nach einem wörtlichen Teilstring und gibt bis zu zehn Chunk-IDs mit ihren Texten aus. `--query` und `--find` schließen sich aus. Alle 331 Unit-Tests bestanden, einschließlich der CLI-Prüfungen für Treffergrenze und Argumentvalidierung. Podman-Integrationstests entfielen, da der Zugriff auf die Podman-Identitätsdatei verweigert wurde.

### QS-04 im lokalen Betrieb geprüft

Der Ende-zu-Ende-Grundfall importierte den kleinen Rom-Korpus in einen isolierten Podman-Teststack. Der Prüflauf verglich euklidische Distanz und Kosinusdistanz jeweils mit Gemma 4 E4B und Phi-3 Mini. Alle vier Anfragen lieferten Treffer und Antworten. Ollama führte die vorhandenen Modelle lokal aus, sodass der Versuch keine kostenpflichtigen Inferenzdienste benötigte. Die Lizenzen der verwendeten Modelle und direkt eingebundenen Bibliotheken wurden anhand der Projektangaben, lokaler Modellmetadaten und Herstellerquellen geprüft. Gemma 3 für die Keyword-Anreicherung unterliegt den Gemma-Nutzungsbedingungen. Der Test bestand, Test-Pod und Testvolume wurden entfernt. Der optionale Reranker und die übrigen Testgruppen waren außerhalb dieses Prüflaufs.

### Kosteneffizienz als Qualitätsziel ergänzt

[Kapitel 1](docs/1-einfuehrung-und-ziele.md#12-qualitätsziele) nennt kosteneffiziente lokale Versuche als Qualitätsziel. [Kapitel 4](docs/4-loesungsstrategie.md#kosteneffizienz) beschreibt frei verfügbare Modelle, Open-Source-Bibliotheken und die Wiederverwendung von Zwischenergebnissen als Lösungsansatz. [QS-04 (heute KOS-01)](docs/10-qualitaetsanforderungen.md#kosteneffizienz) konkretisiert das Ziel anhand eines lokalen Variantenvergleichs. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Lösungsstrategie nach Qualitätszielen gegliedert

[Kapitel 4](docs/4-loesungsstrategie.md) erläutert die grundlegenden Ansätze für Erweiterbarkeit, Testbarkeit und Kompatibilität. Die Regel für optionale Schnittstellenmerkmale steht in der Bausteinsicht. Die technischen Festlegungen zur Evaluation und zur Referenzumgebung sind in Kapitel 9 dokumentiert. Überschriften, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

## 2026-11-29

### Befunde zur Retrievalzeit und Fehlerprotokollierung erfasst

Das [Schuldenregister](docs/11-2-technische-schulden.md) enthält TS-35 zur fehlenden Textfilterung in der Retrieval-Zeitmessung und TS-36 zur unvollständigen Korrelation von Fehler- und Retryereignissen. Soll-Vorgaben, Codepfade und Diff wurden statisch geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Veraltete Modul-, API- und Startverweise in der Dokumentation bereinigt

Die Vector-Kurzanleitung verweist für Build, Start und Update auf das [Projekt-README](README.md#lokalen-stack-starten). Das README verweist beim Containerwechsel auf das Update-Skript und beschreibt Importabschluss und Evaluation anhand der aktuellen Einstiegspunkte. Das Set-Verzeichnis unterscheidet die Versuchskonfiguration des Imports von den Defaults der RAG-Aufrufer. Das Schuldenregister kennzeichnet die ursprünglichen Befunde als damaligen Stand. Einstiegspunkte, Routen, Querverweise und Diff wurden statisch geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Defekte Links in der Dokumentation bereinigt

Drei Verweise auf die gemeinsamen Health- und Info-Endpunkte zeigen wieder auf die aktuelle Überschrift im [Fehlerkonzept](docs/8-3-error-handling.md#gemeinsame-health--und-info-endpunkte). Ein weiterer Verweis aus einem historischen Changelog-Eintrag und zwei Links auf entfernte Importmodule wurden in Text umgewandelt. Die lokalen Links wurden erneut geprüft. Alle 25 öffentlichen URLs waren über die Webprüfung erreichbar. Lokale Dienstadressen waren nicht Teil der Erreichbarkeitsprüfung. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Titel der Architekturentscheidung 9.1 präzisiert

Der neue Titel von [Abschnitt 9.1](docs/9-architekturentscheidungen.md#91-set-id-unabhängig-von-embeddingmodell-und-importlauf-vergeben) benennt die unabhängige Vergabe der Set-ID. Der Querverweis wurde angepasst und mit dem Diff geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Trennung von heutiger Bewertung und dauerhafter Entscheidung verankert

Die Bearbeitungshinweise in [Kapitel 9](docs/9-architekturentscheidungen.md) ordnen heutige Bewertungen dem Abschnitt Optionen zu. Der Abschnitt Entscheidung enthält die dauerhafte Festlegung und ihre belegte Begründung. Der Diff wurde geprüft. Anwendungstests entfielen bei dieser Dokumentationsänderung.

### Architekturentscheidungen gestrafft und heutige Bewertungen den Optionen zugeordnet

In [Kapitel 9](docs/9-architekturentscheidungen.md) wurden wiederholte Aussagen zu Anforderungen, Optionen und Auswirkungen gekürzt. Die heutigen Abwägungen zu Referenzumgebung und Vektorspeicher stehen jeweils unter Optionen. Abschnittsstruktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Wahl der lokalen Referenzumgebung aus heutiger Sicht begründet

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) begründet die Präferenz für Podman, PowerShell und Ollama auf dem Windows-Host gegenüber den aufgeführten Alternativen. Querverweis und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Vektorspeicher anhand von Chunk-Metadatenfiltern bewertet

[Abschnitt 9.8](docs/9-architekturentscheidungen.md#98-postgresql-mit-pgvector-als-vektorspeicher) ergänzt Metadatenfilter als Anforderung und begründet die Präferenz für PostgreSQL mit pgvector aus heutiger Sicht. Querverweis und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.8 auf Anforderungen und Speicheroptionen fokussiert

[Abschnitt 9.8](docs/9-architekturentscheidungen.md#98-postgresql-mit-pgvector-als-vektorspeicher) vergleicht PostgreSQL mit pgvector, Qdrant und SQLite mit sqlite-vec aus heutiger Sicht. Historische Details wurden aus dem Abschnitt entfernt. Tabellenstruktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Alternativen für den lokalen Modelldienst ergänzt

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) vergleicht Ollama, LM Studio und llama.cpp aus heutiger Sicht. Die Wahl des Modelldienstes und der Betriebsort von Ollama werden getrennt betrachtet. Tabellenstruktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Automationsoptionen nach Skriptaufwand und Einsatzfällen bewertet

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) bewertet PowerShell, Windows-CMD, Bash und Python für kurze Befehlsfolgen, Dateiimporte und Experimente. Maßgeblich ist der grundsätzliche Umsetzungsaufwand. Tabellenstruktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Windows-Editionsanforderungen in der Laufzeitabwägung ergänzt

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) unterscheidet die Angaben der Hersteller zu Windows Home, WSL2 und Windows-Containern. Querverweis und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Heutige Bewertung der Laufzeit- und Automationsoptionen ergänzt

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) vergleicht Podman und PowerShell in getrennten Tabellen mit Alternativen für den vorgegebenen Windows-Host. Tabellenstruktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.7 auf die lokale Referenzumgebung fokussiert

[Abschnitt 9.7](docs/9-architekturentscheidungen.md#97-lokale-referenzumgebung) beschreibt den Bedarf an einem einheitlichen lokalen Aufbau und die Rollen von Windows, PowerShell, Podman und Host-Ollama. Historische Details wurden aus dem Abschnitt entfernt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.6 auf Experimente mit einzelnen RAG-Schritten fokussiert

[Abschnitt 9.6](docs/9-architekturentscheidungen.md#96-zustandslose-evaluationsendpunkte) begründet zustandslose Evaluationsendpunkte mit isolierten Messungen und dem Aufwand vollständiger Pipelineläufe. Historische Details wurden aus dem Abschnitt entfernt. Struktur, Linkziel und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.5 auf den gemeinsamen RAG-Verarbeitungspfad fokussiert

[Abschnitt 9.5](docs/9-architekturentscheidungen.md#95-rag-orchestrierung-als-einziger-cli-verarbeitungspfad) begründet die gemeinsame Orchestrierung durch die RAG-API mit der Vergleichbarkeit von Aufrufen. Historische Details und TS-09-Verweise wurden aus dem Abschnitt entfernt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.4 auf das dauerhafte Chunk-ID-Format fokussiert

[Abschnitt 9.4](docs/9-architekturentscheidungen.md#94-herkunft-und-reihenfolge-in-der-chunk-id-abbilden) beschreibt, weshalb Dateistamm und Chunknummer direkt in der ID stehen. Historische Details und TS-23-Verweise wurden aus dem Abschnitt entfernt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.3 auf Wiederholungsimporte fokussiert

[Abschnitt 9.3](docs/9-architekturentscheidungen.md#93-eventual-consistency-beim-dokumentimport) beschreibt Einzelwrites, Wiederaufnahme und abschließende Bereinigung als dauerhafte Entscheidung. Historische Details und TS-05-Verweise wurden aus dem Abschnitt entfernt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.2 auf die manuelle Set-Zuordnung fokussiert

[Abschnitt 9.2](docs/9-architekturentscheidungen.md#92-set-konfiguration-manuell-dokumentieren) beschreibt die Zuordnung von Set-ID und tatsächlich verwendeten Verarbeitungsparametern als Voraussetzung für reproduzierbare Vergleiche. Der historische Anlass und die TS-04-Verweise entfallen im Abschnitt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Entscheidung 9.1 auf Modell, Set und Importlauf fokussiert

[Abschnitt 9.1](docs/9-architekturentscheidungen.md#91-set-id-unabhängig-von-embeddingmodell-und-importlauf-vergeben) beschreibt die Trennung anhand von Vergleichsversuchen und Wiederholungsimporten. Der historische Anlass und die Übergangsaliase entfallen im Abschnitt. Struktur, Links und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Chunktext-Entscheidung aus Kapitel 9 entfernt

Der bisherige Abschnitt 9.2 zur Benennung von `chunktext` wurde entfernt. Die bisherigen Abschnitte 9.3 bis 9.9 sind in [Kapitel 9](docs/9-architekturentscheidungen.md) jetzt als 9.2 bis 9.8 nummeriert. Die Querverweise wurden angepasst. Ältere Changelog-Einträge verwenden die Nummern zum Zeitpunkt des jeweiligen Eintrags. Überschriften, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Format der Architekturentscheidungen in den Bearbeitungshinweisen verankert

Der HTML-Kommentar in [Kapitel 9](docs/9-architekturentscheidungen.md) legt Überschriftenformat, Abschnittsfolge, Statuswerte und den Umgang mit historischen Belegen fest. Die neun vorhandenen Einträge wurden gegen das Format geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Kontext und Entscheidung in Kapitel 9 präzisiert

- **9.1 bis 9.3.** `c97242e` belegt die abweichenden Set-Standardwerte und die gemeinsame Kennung für Importe mit unterschiedlichen Keyword-Providern und Prompts. `6547f36` dokumentiert abgestimmte Standardwerte bei unabhängig konfigurierbarem Modell und Set sowie die durchgängige Benennung als `chunktext`. `3b0566d` grenzt die tatsächlichen Importparameter von den Parametern eines Evaluationsversuchs ab. [Historische Belege](#historische-belege-zu-kapitel-9)
- **9.4 und 9.5.** `1ab3498` belegt den Abschluss nach Bereinigung des betroffenen Dokuments im Zielset und die Abwägung zu automatischen Sicherungen. `4fa2f85` dokumentiert die Abhängigkeit der Löschabfrage vom ID-Format und den Ausschlag zugunsten direkt lesbarer Chunk-IDs in Abfragen und Berichten. [Importabbrüche](#importabbrüche-als-akzeptiertes-risiko-dokumentiert) · [Chunk-ID-Format](#chunk-id-format-als-architekturentscheidung-dokumentiert)
- **9.6 und 9.7.** `c97242e` belegt die mehrfach implementierten Verarbeitungsschritte und die auseinanderlaufenden Standardwerte. `2b348bf` und `3df8885` dokumentieren die Delegation, `6c68ccc` die historische Referenz, einheitliche Chunkobjekte und explizite Folgeanfragen. [TS-09-Umstellung](#ts-09-rag-orchestrierung-zentralisiert-und-cli-umgestellt) · [Schrittweise Evaluation](#schrittweise-evaluation-ueber-drei-rag-endpunkte)
- **9.8 und 9.9.** `281a878` und `8bf4d79` belegen den lokalen Windows-/Podman-Aufbau und den vorgesehenen Betrieb mit lokaler Ollama-Installation. `cf2aca6` belegt die gemeinsame Ablage und die ursprüngliche Vektordimension und Distanzmetrik. Die ursprünglichen Auswahlgründe für Windows, PowerShell, Podman und PostgreSQL mit pgvector bleiben unbekannt. [Referenzumgebung](#referenzumgebung-in-kapitel-9-dokumentiert) · [Vektorspeicher](#randbedingungen-und-wahl-des-vektorspeichers-zugeordnet)

Struktur, Querverweise, Git-Belege und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Konsequenzen aller neun Architekturentscheidungen präzisiert

- **9.1 und 9.2.** `6547f36` belegt die koordinierte Schema- und API-Umstellung und die reine Spaltenumbenennung ohne erneute Embedding-Berechnung. Die späteren Schnittstellenänderungen belegen den verpflichtenden Set-Bezug und das Ende der Übergangsaliase. [Set-ID-Pflicht](#set-id-für-einzelabruf-und-suche-verpflichtend) · [Vector-Alias entfernt](#alten-set-id-alias-entfernt) · [RAG-Alias entfernt](#rag-set-id-alias-entfernt)
- **9.3 bis 9.5.** `3b0566d` und das in `bf23f64` dokumentierte R-01 belegen den manuellen Herkunftsnachweis und die Folgen falscher Zuordnungen. `1ab3498` und R-03 belegen den sichtbaren Zwischenstand und die Wiederaufnahme. Die Dateistamm-Regel belegt Kollisionsbehandlung und den Umgang mit alten IDs. [Wiederaufnahme](#import-nach-abbruch-mit---start-fortsetzen) · [Dateistamm-Kollisionen](#dateistamm-regel-und-akzeptiertes-kollisionsrisiko-dokumentiert) · [Frühere ID-Umstellung](#ts-05-teilweise-umgesetzt-import3-verwendet-pathstem)
- **9.6 und 9.7.** `2b348bf`, `6c68ccc` und `3df8885` belegen die Abhängigkeit der CLI von der RAG-API und die Verantwortung der Evaluationsaufrufer für die Abfolge und die Übergabe von Zwischenergebnissen. [TS-09-Umstellung](#ts-09-rag-orchestrierung-zentralisiert-und-cli-umgestellt) · [Schrittweise Evaluation](#schrittweise-evaluation-ueber-drei-rag-endpunkte)
- **9.8 und 9.9.** `281a878` und die Verteilungssicht in `bf23f64` belegen die Voraussetzungen für Podman und den Zugriff auf Host-Ollama. Die Bausteinsicht in `bf23f64` beschreibt die Auswirkungen eines Dimensionswechsels. `47909ca` belegt die Versionsbindung für reproduzierbare Builds und Backup-Kompatibilität. [Laufzeit und Verteilung](#laufzeit--und-verteilungssicht-auf-den-aktuellen-stand-konsolidiert) · [Festgelegte Datenbankversionen](#ts-15--vorgefertigtes-postgresql-image-mit-pgvector)

Struktur, Querverweise, Git-Belege und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Optionen in Kapitel 9.3 bis 9.5 präzisiert

- **9.3.** Der ursprüngliche TS-04-Vorschlag in `c97242e` nennt die zu speichernden Parameter, neue Identitäten bei Konfigurationsänderungen und deren Referenzierung in Versuchsergebnissen. `3b0566d` dokumentiert den Beschluss zur manuellen Pflege.
- **9.4.** Das Importkonzept in `5b84dec` nennt Staging mit aktiver Sicht als möglichen Freigabemechanismus. Der Changelog dokumentiert außerdem die atomare Freigabe eines vollständigen Chunk-Satzes und den späteren Wechsel zu Einzelwrites mit abschließender Bereinigung. `1ab3498` dokumentiert die Gründe gegen automatische Sicherungen. [Atomare Freigabe](#ts-05-für-die-importpipeline-abgeschlossen) · [Wechsel zu Einzelwrites](#ts-05-auf-einzelwrites-und-wiederaufnahme-am-chunk-umgestellt)
- **9.5.** `5b84dec` dokumentiert die frühere Regel zum ersten Punkt und die Festlegung auf den Dateinamen ohne letzte Erweiterung. `4fa2f85` dokumentiert die Abwägung zur künstlichen ID. Der dort erhaltene TS-23-Vorschlag nennt getrennte Felder im Speicher- und Löschvertrag sowie die nötige Absicherung der Bestandsbereinigung. [Dateistamm-Regel](#dateistamm-regel-und-akzeptiertes-kollisionsrisiko-dokumentiert) · [Entscheidung zum Chunk-ID-Format](#chunk-id-format-als-architekturentscheidung-dokumentiert)

Struktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Historische Belege zu Kapitel 9

Entscheidungsdaten, Auswahlgründe und Optionen in [Kapitel 9](docs/9-architekturentscheidungen.md) mit Git-Historie und Changelog abgeglichen.

- **9.1 und 9.2.** Commit `6547f36` dokumentiert die unabhängige Set-Kennung mit API-Aliasen für den Übergang sowie die direkte Umbenennung von `metadata` in `chunktext`. Weitere Entwürfe zur Set-Identität und eine Abwägung zum Chunktext-Alias sind unbekannt. [Frühere Änderungen aus der README](#frühere-änderungen-ohne-datumsangabe-in-der-readme)
- **9.6 und 9.7.** Die Beschlüsse sind erstmals am 22.11.2026 in den Commits `2b348bf` und `6c68ccc` dokumentiert. Der frühere TS-09-Vorschlag in `c97242e` beschreibt gemeinsame Funktionen und Konfigurationsobjekte mit CLI und HTTP als Adaptern. `6c68ccc` begründet einheitliche Chunkobjekte gegenüber reinen Textlisten und beschreibt die historische SQL- und LangChain-Orchestrierung als fachliche Referenz. `analyze.py` wechselte am 26.11.2026 mit `3df8885` auf die Evaluationsendpunkte. [TS-09-Umstellung](#ts-09-rag-orchestrierung-zentralisiert-und-cli-umgestellt) · [Schrittweise Evaluation](#schrittweise-evaluation-ueber-drei-rag-endpunkte) · [Umstellung der Analyse](#analyse-auf-die-rag-evaluationsendpunkte-umgestellt)
- **9.8.** Die README in `281a878` beschreibt am 12.11.2026 lokale Startbefehle für Windows, PowerShell und Podman und führt Ollama als Teil des Stacks. Der Commit `8bf4d79` vom 14.11.2026 nennt die lokale Ollama-Installation als ausreichend. Der Betriebsnachweis vom 15.11.2026 bestätigt die Nutzung der Windows-Ollama-Hintergrund-App. Das ursprüngliche Entscheidungsdatum und die Auswahlgründe für Windows, PowerShell und Podman bleiben unbekannt. [Historischer Betriebsnachweis](#2026-11-15)
- **9.9.** Der Initialcommit `cf2aca6` vom 18.08.2025 enthält PostgreSQL mit pgvector in `Vector/Dockerfile` und `Vector/init.sql`. Das Schema enthält HNSW und eine auskommentierte IVFFlat-Indexdefinition. Entscheidungsdatum, Auswahlgründe und Alternativen zur Speichertechnologie bleiben unbekannt.

Struktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Kapitel 9 in ein einheitliches Entscheidungsformat überführt

Alle neun Architekturentscheidungen haben die Abschnitte Status, Kontext, Optionen, Entscheidung und Konsequenzen. Unbekannte Angaben sind gekennzeichnet. Struktur, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen bei dieser Dokumentationsänderung.

### Architekturentscheidungen auf Beschlüsse und Folgen konzentriert

Kapitel 9 führt Entscheidungsstatus, Begründungen und Konsequenzen. Implementierungsdetails und Hinweise auf spätere Anwendungen wurden aus den Entscheidungsbeschreibungen entfernt. Überschriften, Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Risikoregister auf Risiken und Behandlung konzentriert

Kapitel 11.1 führt die Risiken R-01 bis R-05 mit ihrer Behandlung und den Risikoentscheidungen. Angaben zum Umsetzungsstand und zum historischen Modelllauf wurden aus dem Register entfernt. Der Prüfnachweis zum Standardmodell bleibt beim [historischen TS-19-Modelllauf](#ts-19-mit-dem-standardmodell-geprüft) dokumentiert. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Qualitätsanforderungen als Soll-Beschreibung bereinigt

Kapitel 10 beschreibt die Erfolgskriterien für Erweiterbarkeit, Testbarkeit und Plattformkompatibilität als Soll. Der Hinweis auf die offene Plattformmatrix entfällt. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Verteilungssicht als Soll-Beschreibung bereinigt

Kapitel 7 legt die Referenztopologie, Netzwerkgrenzen, Persistenz und isolierte Testverteilung fest. Für Endpunktauswahl, Aufbau und Wiederherstellung verweist die Sicht auf die zuständigen Dokumente. Historische Betriebs- und Prüfnachweise bleiben in den jeweiligen Changelog-Einträgen. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Laufzeitsicht als Soll-Beschreibung bereinigt

Kapitel 6 beschreibt die Abläufe für Fragebeantwortung, Evaluation, Dokumentimport und die Ermittlung des Ollama-Endpunkts. Die README enthält die Diagnosebefehle. Für die Prüffälle verweist Kapitel 6 auf das Testkonzept. Frühere Beobachtungen zur Gateway-Ermittlung bleiben im [historischen Eintrag zur Laufzeit- und Verteilungssicht](#laufzeit--und-verteilungssicht-auf-den-aktuellen-stand-konsolidiert) dokumentiert. Querverweise und Diff wurden geprüft. Für diese Textänderung wurden keine Unit- oder Podman-Integrationstests ausgeführt.

### Bausteinsicht als Soll-Beschreibung bereinigt

Kapitel 5 beschreibt Zuständigkeiten und Schnittstellen als Vorgaben. Offene Umstellungshinweise wurden entfernt. Für Angaben zur Bereitstellung verweist die Bausteinsicht auf Kapitel 7. Querverweise und Diff wurden geprüft. Für diese Textänderung wurden keine Unit- oder Podman-Integrationstests ausgeführt.

### Testkonzept als Soll-Beschreibung bereinigt

Kapitel 8.1 formuliert die erforderliche Testabdeckung und die Prüfkriterien als Vorgaben. Die Liste offener Testziele entfällt. Kriterien für Qualitätsläufe mit Referenzkorpus stehen als eigene Prüfvorgaben im Konzept. Querverweise und Diff wurden geprüft. Für die Textänderung wurden keine Unit- oder Podman-Integrationstests ausgeführt.

### Importkonzept als Soll-Beschreibung bereinigt

Kapitel 8.4 enthält die Vorgaben für Strategien, Artefakte und den Importablauf sowie die Abnahmekriterien. Der datierte Lieferstand, offene Arbeitspakete und der zurückgestellte Entwurf zur getrennten Textauswahl wurden entfernt. Der bisherige Abschnitt zur Dateistammregel berichtete über Prüfungen mit mehrteiligen und erweiterungslosen Dateinamen. Ein historischer Testlauf zu diesen Fällen ist für [Import3](#ts-05-teilweise-umgesetzt-import3-verwendet-pathstem) dokumentiert. Querverweise und Diff wurden geprüft. Für die Textänderung wurden keine Unit- oder Podman-Integrationstests ausgeführt.

### Fehlerkonzept als Soll-Beschreibung bereinigt

Kapitel 8.3 bündelt die Vorgaben zu Providerantworten, fachlichen Ergebnissen und CLI-Fehlerausgaben in den zuständigen Abschnitten. Umsetzungsberichte und offene Arbeitspakete wurden entfernt. Die Prüfkriterien bleiben im Konzept. Die bereits dokumentierten Nachweise zur Transaktionsbereinigung und zu Upserts stehen bei der [TS-06-Abnahme](#ts-06-podman-abnahme-erfolgreich). Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Begriffe für Schnittstellenvorgaben in der Architekturdokumentation vereinheitlicht

Die arc42-Kapitel und ihre HTML-Bearbeitungshinweise benennen Schnittstellenvorgaben, Validierung und Schnittstellentests nach ihrem jeweiligen Gegenstand. Querverweise auf umbenannte Überschriften und der Diff wurden geprüft. Unit- und Podman-Integrationstests entfielen für diese Textänderung.

### Arbeitsregeln für Architekturänderungen und Tests überarbeitet

`AGENTS.md` beschreibt die Prüfung und Weiterentwicklung der Soll-Architektur und verlangt eine ausdrückliche Bestätigung vor ihrer Änderung. Die Testregeln erlauben neue Testfälle und legen fest, wann Änderungen an bestehenden Tests bestätigt werden müssen. Diff und Linkziel wurden geprüft. Unit- und Podman-Integrationstests entfielen für diese Textänderung.

### Soll-Ist-Analyse als Projektskill hinterlegt

Der Skill liegt unter `.agents/skills/arc42-soll-ist-analyse` und bleibt ausdrücklich aufrufbar. Skill-Format und Diff wurden geprüft. Anwendungstests entfielen, da kein Anwendungscode geändert wurde.

### Soll-Ist-Analyse auf ausdrücklichen Auftrag festgelegt

Die Kapitelübersicht beschreibt die Architektur als Soll-Vorgabe und verweist für das Erfassen von Umsetzungsabweichungen auf einen ausdrücklich beauftragten Analyselauf. Querverweis und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Randbedingungen und Wahl des Vektorspeichers zugeordnet

Kapitel 2 führt die verbindlichen Randbedingungen. Die Wahl von PostgreSQL mit pgvector ist in Kapitel 9 dokumentiert. Kapitel 5 beschreibt den Vertrag über 1024 Vektordimensionen und die betroffenen Stellen bei einem Dimensionswechsel. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Referenzumgebung in Kapitel 9 dokumentiert

Die konkrete Technologiewahl für den lokalen Betrieb steht in Kapitel 9. Kapitel 4 beschreibt den allgemeinen Ansatz zur Plattformkompatibilität. Der direkte Link von Kapitel 4 auf Kapitel 9 und der entsprechende Verweishinweis in der Kapitelübersicht wurden entfernt. Linkziele und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Technologieentscheidungen Kapitel 9 zugeordnet

Die Kapitelübersicht und die Bearbeitungshinweise der Lösungsstrategie ordnen Technologieentscheidungen Kapitel 9 zu. Die betroffenen Texte und der Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### arc42-Kapitelübersicht in den Arbeitsregeln verlinkt

`AGENTS.md` verweist unter „Dokumentation“ auf `docs/README.md` zur Zuordnung von Architekturänderungen. Linkziel und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Einstieg in die arc42-Architekturdokumentation ergänzt

`docs/README.md` erläutert die Zuständigkeiten der zwölf arc42-Kapitel, verlinkt die zugehörigen Projektdateien und zeigt, wie Architekturaussagen eingeordnet werden. Dateilinks und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Nutzung optionaler Schnittstellenvarianten in Kapitel 4 verankert

Kapitel 4 bindet optionale Modi und Rückgabewerte an konkrete Aufrufer. Der Prüfauftrag für neue Abstraktionen in `AGENTS.md` verweist auf die Lösungsstrategie, den Strategievertrag in Kapitel 8.4.3 und die Prüffälle in Kapitel 8.1. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Zuständigkeiten an Schnittstellen in der Lösungsstrategie verankert

Kapitel 4 beschreibt die Zuständigkeiten von HTTP-Handlern sowie Persistenz- und Provideradaptern. Der Prüfauftrag in `AGENTS.md` verweist auf die Lösungsstrategie und die Bausteinverträge. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

## 2026-11-28

### Importvorgaben aus dem Schuldenregister verlinkt

Die TS-Einträge verweisen auf die einschlägigen Abschnitte des Importkonzepts. Kapitel 8.4 führt seine Vorgaben ohne Rückverweise auf TS-Einträge. Linkziele und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Soll-Vorgaben aus dem Schuldenregister verlinkt

Die TS-Einträge verweisen auf die passenden Architektur- und Prüfvorgaben. Bausteinsicht und Testkonzept führen ihre Anforderungen ohne Rückverweise auf TS-Einträge. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für diese Textänderung nicht ausgeführt.

### Bausteinsicht und Testkonzept als Soll-Vorgaben gefasst

Kapitel 5 führt die Schnittstellenverträge bei den zuständigen Bausteinen. Kapitel 8.1 ordnet die Grenzfälle den jeweiligen Prüfabschnitten zu. Bekannte Abweichungen bleiben im Schuldenregister nachvollziehbar. Querverweise und Diff wurden geprüft. Unit- und Podman-Integrationstests wurden für die Textänderung nicht ausgeführt.

### Architektur- und Vertragsprüfung für Änderungen festgelegt

`AGENTS.md` verlangt die Prüfung von Zuständigkeiten, Schnittstellen, tatsächlichen Aufrufern und betroffenen Grenzfällen. Kapitel 5, 8.1 und 8.4 konkretisieren die offenen Zielverträge und Abnahmekriterien für TS-27 bis TS-34. Die Einträge bleiben offen. Die Prüfung dieser Dokumentationsänderung umfasst Markdown-Querverweise und Diff. Unit- und Podman-Integrationstests waren dafür nicht erforderlich.

### Technische Schulden an API- und Verantwortungsgrenzen erfasst

Kapitel 11.2 ergänzt die offenen Befunde TS-27 bis TS-34 zu Vektor- und Chunkvalidierung, Evaluations- und Trefferverträgen, Persistenz, CLI-Konfiguration und Importabstraktionen.

328 containerfreie Unit-Tests bestanden. Lokale Prüfaufrufe bestätigten die HTTP-400-Antworten für fachfremde Generierungsoptionen, die unterschiedliche Leertextbehandlung und die Annahme von Nullvektoren sowie einer außerhalb von Float32 liegenden Komponente durch die Python-Validierung. Podman-Integrationstests wurden für die Dokumentationsänderung nicht ausgeführt.

### API-Images mit UTC-Zeitstempel ausgerollt

Vector-API, RAG-API und Reranker laufen in `vectorpod` mit dem Tag `update-2026-11-28T16-52-10.222Z`. Alle 17 Podman-Integrationstests bestanden. Der erste Live-Wechsel wurde zurückgerollt, weil PowerShell die Standardfehlerausgabe einer frühen Health-Abfrage als Abbruch behandelte. Nach Korrektur der Wiederholungsprüfung wurden dieselben getesteten Images mit `-DeployTested` erfolgreich ausgerollt.

Im Live-Pod bestanden die Health-Prüfungen, der Chunk-Einzelabruf, `/process` mit Reranking, die Evaluationskette mit Cosinus-Suche und der CUDA-Verfügbarkeitstest. PostgreSQL-Container und Mounts blieben beim erfolgreichen Rollout erhalten. Die Vektortabelle enthielt vor und nach dem Update 11.243 Chunks in vier Embedding-Sets mit identischem SHA-256-Inhaltsfingerabdruck.

### UTC-Zeitstempel für API-Update-Läufe

Neue API-Image-Tags und Freigabe-IDs enthalten den UTC-Zeitstempel des Laufbeginns mit Millisekunden. `-DeployTested` akzeptiert auch die bisherigen zwölfstelligen hexadezimalen IDs. Die PowerShell-Prüfung bestätigte die Zeitstempelerzeugung, beide ID-Formate und die Ablehnung ungültiger IDs. Alle 328 Unit-Tests bestanden. Für die Änderung der Kennung wurden keine Podman-Integrationstests und kein Live-Rollout ausgeführt.

### Lokalen Stack in `vectorpod` zusammengeführt

Der lokale Stack läuft im einzigen Pod `vectorpod`. Die bestehenden Images und Dienstoptionen wurden übernommen. Alle vier veröffentlichten Ports (`5432`, `5500`, `5600`, `5000`) sind an `127.0.0.1` gebunden. Die Vorgänger-Pods einschließlich ihrer gestoppten API-Container wurden entfernt. Das Update-Skript prüft die Pod-Zugehörigkeit und entfernt Vorgängercontainer nach erfolgreicher Live-Prüfung, damit `podman pod start vectorpod` nur die aktuellen Dienste startet.

Vor dem Wechsel wurde `backups/vectorpod-20261128-173713.dump` erzeugt und mit `pg_restore --list` geprüft. Das Volume `pgvector-data` wurde wieder eingebunden. Die 11.243 Chunks in vier Embedding-Sets hatten denselben SHA-256-Inhaltsfingerabdruck. Nach dem Start bestanden die Health-Prüfungen, `/process` mit Reranking, die Evaluationskette mit Cosinus-Suche und die CUDA-Prüfung. Die PowerShell-Syntaxprüfung und alle 328 Unit-Tests bestanden. Der isolierte Podman-Testlauf und ein API-Image-Rollout wurden für diese Betriebsänderung nicht wiederholt.

### Vector-API und RAG-API im laufenden Pod aktualisiert

Die Images `localhost/vectorapi:update-d0318e7a59db` und `localhost/rag-api:update-d0318e7a59db` laufen im Pod `vectorpod-loopback`. Alle 17 Podman-Integrationstests bestanden im isolierten Teststack. Der erste Live-Wechsel wurde nach HTTP 400 im PowerShell-Prüfaufruf zurückgerollt. Mit expliziter UTF-8-JSON-Kodierung bestanden beim erneuten Ausrollen die Health-Prüfungen, der Chunk-Einzelabruf, `/process` mit Reranking und die Evaluationskette aus Cosinus-Suche mit Distanzdiagnostik, Reranking und Antwortgenerierung.

Die Live-Prüfungen lasen den Bestand. Die Vektortabelle enthielt vor und nach dem Wechsel 11.243 Chunks in vier Embedding-Sets mit identischem SHA-256-Inhaltsfingerabdruck. PostgreSQL lief mit demselben Container und denselben Mounts weiter. Der Reranker-Container blieb in Betrieb. Die vorherigen API-Container sind gestoppt unter `vector-api-before-update-3e38ef0e2d2d` und `rag-api-before-update-3e38ef0e2d2d` verfügbar.

### TS-26 · SQL-Suche aus dem Vector-HTTP-Handler ausgelagert

`search_vector_hits()` wählt den pgvector-Operator und liest die Treffer innerhalb der bestehenden Transaktion. `search_vectors()` validiert die Anfrage und erstellt die JSON-Antwort. Der Vertrag von `POST /search` bleibt erhalten.

328 Unit-Tests und fünf Podman-Integrationstests der Vector-API bestanden. Ein neuer Unit-Test prüft HTTP 200 mit leerer Trefferliste. Der dienstübergreifende HTTP-Fehlertest wurde übersprungen, weil RAG und Reranker für den gezielten Vector-Testlauf deaktiviert waren. Die übrigen Podman-Tests lagen außerhalb des Änderungsumfangs.

### TS-25 geschlossen

Der vorgeschlagene Umbau des Importablaufs ist abgelehnt. Die Bausteinsicht beschreibt Speicherbestätigung und Wiederaufnahme. R-03 erfasst auch den Fall einer inkompatiblen Speicherbestätigung.

### TS-25 auf P3 herabgestuft

TS-25 bleibt offen. Das geringe Betriebsrisiko im Einzelplatzbetrieb rechtfertigt die niedrigere Priorität. Die Begründung steht im Schuldenregister.

### Lokale Embedding-Datei aus dem Import entfernt

Die Importpipeline speichert Vektoren direkt in der Vector-API. Die Integrationstests verwenden die Anreicherungsdatei und die an die echte Vector-API gesendeten Vektoren fuer ihre Suchabfragen.

327 Unit-Tests und vier gezielte Podman-Integrationstests bestanden. Die restlichen Integrationstests lagen ausserhalb des geaenderten Importpfads.

### Gemeinsamen Retrieval-Schritt vereinfacht

`/process` und `/evaluate/retrieve` rufen `retrieve_hits` direkt auf. Die Funktion führt die Vektorsuche aus und prüft die Providerantwort einmal. Die HTTP-Grenze gibt die Request-ID an den Providertransport weiter und validiert separat eingereichte Treffer weiterhin als Requestdaten.

327 Unit-Tests und fünf gezielte Podman-Integrationstests bestanden. Die Unit-Tests prüfen die Parität der Abläufe und HTTP 502 bei ungültigen Providerantworten über beide Retrieval-Einstiege. Die übrigen Podman-Tests lagen außerhalb des Änderungsumfangs.

### RAG-Schritte in eigene Module verschoben

Die Flask-Grenze in `rag/app.py` orchestriert dieselben Fachfunktionen für `/process` und `/evaluate/*`. Embedding, Retrieval, Reranking und Generierung liegen mit ihren Hilfsfunktionen in eigenen Modulen. Der gemeinsame Providertransport erhält die Request-ID aus der Flask-Grenze. Das RAG-Image startet den Paket-Einstieg `python -m rag.app`.

321 Unit-Tests und fünf Podman-Integrationstests mit frisch gebautem RAG-Image bestanden. Sie decken unter anderem die Parität zwischen `/process` und der Evaluationskette, die Weitergabe der Request-ID und die Ende-zu-Ende-Abläufe mit Ollama und Reranker ab. Die übrigen Podman-Tests wurden wegen des auf die RAG-API begrenzten Änderungsumfangs nicht ausgeführt.

### TS-24 · Gemeinsame Business-Funktionen für RAG und Evaluation

`/process` und die Evaluationsendpunkte verwenden dieselben Funktionen für Frageembedding, Retrieval, Trefferauswahl und Generierung. Die HTTP-Verträge bleiben erhalten. Der Paritätstest prüft die Aufrufreihenfolge, die Übergaben an Reranker und Generator sowie die Ergebnisse mit aktivem und deaktiviertem Reranking und bei fehlendem Kontext.

321 Unit-Tests und fünf Podman-Integrationstests für die RAG-API und die Ende-zu-Ende-Abläufe mit Ollama und Reranker bestanden. Die übrigen Podman-Tests wurden wegen des auf die RAG-API begrenzten Änderungsumfangs nicht ausgeführt.

### TS-21 · Zielgröße ohne Zeichen-Fallback festgelegt

TS-21 ist abgelehnt. In der v2-Beispielkonfiguration gelten 1.000 Zeichen ohne Zeichen-Fallback bewusst als Zielgröße. Der zugehörige offene Testpunkt entfällt in TS-17 und im Testkonzept. Für diese reine Dokumentationsänderung wurden keine Unit- oder Podman-Tests ausgeführt.

### TS-18 · Technische Randbedingung verlinkt

Der Lösungsvorschlag verweist auf „Lokaler Betrieb“ in Abschnitt 2.1. Für die reine Verlinkung wurden keine Laufzeittests ausgeführt.

### Lokalen Betrieb als technische Randbedingung ergänzt

Abschnitt 2.1 nennt den lokalen Einzelplatzbetrieb und legt fest, dass vor einer Bereitstellung als Netzwerkdienst Konzepte für Authentifizierung und Autorisierung entwickelt und umgesetzt werden müssen. Für die reine Dokumentationsänderung wurden keine Laufzeittests ausgeführt.

### TS-18 · Systemgrenze klargestellt

Der Einzelplatzbetrieb und seine LAN-Prüfung beziehen sich auf den Podman-Projektstack. Ollama ist ein externer Modelldienst. Die Dokumentation beschreibt den benötigten Zugriff, seine Netzwerkfreigaben liegen beim Betreiber. Für diese redaktionelle Änderung wurden die Laufzeittests nicht erneut ausgeführt.

### TS-18 · Laufenden Stack auf Loopback umgestellt

PostgreSQL, Vector-API, RAG-API und Reranker laufen mit denselben Images im neuen Pod `vectorpod-loopback`. Die Container wurden unter ihren bisherigen Dienstnamen neu gestartet. Der Reranker behält seine GPU-Startoptionen. Das bestehende Volume `pgvector-data` ist wieder eingebunden. Vor der Umstellung wurde `backups/ts18-20261128-135016.dump` erstellt und mit `pg_restore --list` geprüft. Der bisherige Pod und die bisherigen Container mit der Rückwechselkennung `20261128-135300` bleiben gestoppt verfügbar.

Windows-TCP-Verbindungen zu 5432, 5500, 5600 und 5000 waren über IPv4-Loopback erfolgreich und über die LAN-Adresse des Hosts erfolglos. Ein separater LAN-Client wurde nicht verwendet. Der Import über die laufende Vector-API erzeugte mit echten Ollama-Modellen drei Chunks in einem temporären Embedding-Set. RAG lieferte daraus mit aktivem Reranking die erwartete Antwort samt Quellchunk. Das Testset wurde entfernt. Der Bestand umfasst weiterhin 11.243 Chunks in vier Embedding-Sets. Ollama-Firewall-Regeln wurden bei diesem Podman-Wechsel nicht geändert.

### TS-18 · Lokalen Einzelplatzbetrieb festgelegt

Die Podman-Startbefehle binden Hostports an IPv4-Loopback. RAG-API und optionaler Reranker laufen im selben Pod. Die Startanleitung beschreibt die Windows-Firewall-Begrenzung für Ollama und den Wechsel bestehender Portzuordnungen unter Erhalt des Datenvolumes. Der isolierte Teststack prüft seine Loopback-Bindungen. 318 Unit-Tests und drei Podman-Ende-zu-Ende-Tests mit den lokalen API-Images bestanden. Geprüft wurden der Import mit echten Ollama-Modellen, RAG mit Reranking und die Evaluationskette. Die übrigen Podman-Tests und eine Erreichbarkeitsprüfung von einem zweiten LAN-Gerät wurden nicht ausgeführt. Bestehende Container, Volumes und Firewall-Regeln wurden nicht geändert.

### Bausteinsicht und Verteilungssicht abgeglichen

Abschnitt 5.4 entfernt. Kapitel 7 dokumentiert Image-Builds, Podman-Topologie, Volumes und Testverteilung. Aufruf und Konfiguration der Vector-Suche sowie die Definition des Datenbankschemas stehen bei den betreffenden Bausteinen in Kapitel 5. Die Zugriffswege der lokalen Import-, Abfrage- und Analysewerkzeuge wurden mit dem Code abgeglichen. Unit- und Podman-Tests wurden für diese Dokumentationsänderung nicht ausgeführt.

### Bausteinsicht mit der Implementierung abgeglichen

Die Bausteinsicht beschreibt die konfigurierbaren RAG-Defaults, die Zuständigkeit der Importpipeline, den Datenbankzugriff der Health-Endpunkte und den Datenbank-Image-Build. Der Abschnitt „Offene Punkte“ entfällt. Die dort genannten Arbeiten stehen bereits in TS-17 und TS-18. Veränderliche Abhängigkeiten sind als R-05 erfasst. Geprüft wurden Quellcode, Startanleitung und Testaufbau. Unit- und Podman-Tests wurden für die Dokumentationsänderung nicht ausgeführt.

### TS-17 · Offene Evaluations- und Testarbeiten präzisiert

Schuldenregister, Testkonzept und Bausteinsicht mit Quellcode, vorhandenen Tests und dokumentierten Schema- und Suchplanprüfungen abgeglichen. TS-17 beschreibt jetzt die fehlenden Referenzfälle, Passagenzuordnungen, Antwortkriterien und Laufparameter sowie die verbleibenden Last- und Chunking-Prüfungen. Bei TS-18 ist die Portbindung dokumentiert, bei TS-26 der entfallene Suchalias berücksichtigt. Die Änderung betrifft nur Markdown. Unit- und Podman-Tests wurden dafür nicht erneut ausgeführt.

### TS-16 · Schema des neuesten Backups abgeglichen

Das Schema aus `backups/ts15-20261128-085240.dump` wurde mit `pg_restore --schema-only --exit-on-error` in einer isolierten Testdatenbank wiederhergestellt. Die drei Schema-Dumps aus dem Backup-Restore, der laufenden Datenbank und der frischen Initialisierung mit `Vector/init.sql` waren bytegleich (PostgreSQL 17.6, pgvector 0.8.0). Der Testcontainer und sein temporäres Volume wurden entfernt. Die Prüfung umfasste das Schema. Tabellendaten wurden nicht wiederhergestellt, und die Anwendungstests wurden für diesen Vergleich nicht wiederholt.

### TS-16 · Initialisierungsschema an laufende Datenbank angeglichen

`Vector/init.sql` legt den vorhandenen HNSW-Index `vectors_cosine_idx` mit `vector_cosine_ops` an und verwendet für den bestehenden Unique-Constraint auf `(chunk_id, embedding_set_id)` den Namen `vectors_chunk_id_embedding_key`. Der Schema-Dump einer mit dieser Datei neu initialisierten Testdatenbank war bytegleich mit dem Schema-Dump der laufenden Datenbank (PostgreSQL 17.6, pgvector 0.8.0). Die laufende Datenbank wurde nur lesend geprüft. Der Testcontainer und sein temporäres Volume wurden entfernt.

Die Standard-Podman-Integration bestand mit 7 Tests einschließlich Backup-Restore. Die 10 optionalen Tests für RAG, Reranker und Ollama sowie die Unit-Tests wurden für den Schemaabgleich nicht ausgeführt.

### TS-16 · Cosinus-HNSW gegen exakte Top-k-Suche gemessen

In einer isolierten Kopie der 11.243 Vektoren liefen 24 Fragen zur römischen Geschichte mit normierten Ollama-Embeddings (`snowflake-arctic-embed2`) über alle vier Sets. PostgreSQL 17.6 mit pgvector 0.8.0 führte jede Kombination aus Set, Frage, Metrik und `k` (5, 20, 100) je Messvariante dreimal mit `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)` aus. Die exakte Referenz wurde ohne HNSW-Indexscans berechnet. Die Übereinstimmung erlaubt Treffer mit gleicher Distanz an der Top-k-Grenze. In den beiden kleinen Sets wurde dasselbe Modell als Quelle für die Suchvektoren verwendet. Ihre Vektornormen liegen bei etwa 18 bis 19, die beiden Snowflake-Sets sind auf Norm 1 normalisiert.

Bei Standard-Planereinstellungen verwendete keine der gemessenen Abfragen einen HNSW-Index. In allen Sets und für beide Metriken entsprach die Treffermenge der exakten Referenz. Auch `hnsw.iterative_scan = strict_order` änderte die Planauswahl nicht. Der zusätzliche Cosinus-Index belegte 86 MB.

| Embedding-Set | Zeilen | Cosinus p50 ohne / mit Cosinus-Index (ms) | Euklidisch p50 ohne / mit Cosinus-Index (ms) |
| --- | ---: | ---: | ---: |
| `embedding1` | 3 | 0,203 / 0,203 | 0,200 / 0,200 |
| `embedding2` | 2 | 0,203 / 0,198 | 0,195 / 0,200 |
| `snowflake-arctic-embed-v1` | 865 | 2,423 / 2,187 | 2,339 / 2,310 |
| `snowflake-arctic-embed2-v2` | 10.373 | 22,264 / 22,519 | 21,775 / 22,176 |

Die Tabelle zeigt `k = 5`. Die Vergleichsbasis enthält den euklidischen HNSW-Index aus `Vector/init.sql`.

In einer zweiten Testkopie bevorzugte der Planer HNSW mittels `enable_seqscan = off` und `enable_sort = off`. Im größten Set lagen bei `k = 5` Cosinus bei 0,52 ms und 97,5 % mittlerer Top-k-Übereinstimmung, L2 bei 0,47 ms und 96,7 %. Im schlechtesten Fall erreichten beide 60 %. Bei `k = 100` lieferten beide mit `hnsw.ef_search = 40` nur 31 bis 40 Treffer. Iterative Scans lieferten alle 100 Treffer bei 93,6 % mittlerer Übereinstimmung für Cosinus und 93,4 % für L2. Im Set mit 865 Vektoren lieferten beide nichtiterativen HNSW-Pfade bei `k = 5` in 21 von 24 Abfragen zu wenige Treffer. In den beiden kleinsten Sets lieferten beide null Treffer. Iterative Scans stellten dort die Trefferzahl wieder her, benötigten aber rund 23 ms im Median gegenüber rund 0,2 ms bei exakter Suche.

Cosinus-HNSW lohnt sich für das Initialisierungsschema beim gemessenen Bestand und Standardplaner nicht. Die laufende Datenbank enthält bereits `vectors_cosine_idx` und wurde für beide Kopien nur lesend angesprochen. Beide Testcontainer samt temporären Volumes wurden entfernt. Anwendungstests wurden wegen des reinen Mess- und Dokumentationsumfangs nicht erneut ausgeführt.

### TS-15 · Abgeschlossen und frühere SQL-Migrationen entfernt

Das vorhandene Volume und das aktuelle Backup verwenden das gültige Schema. TS-15 ist behoben. Die automatische Versionserkennung und Migrationsreihenfolge entfallen als offene Arbeiten. Die früheren SQL-Migrationsdateien, das zugehörige Skript und die Aufrufanleitungen wurden entfernt. Der Ersatztest stellt einen Dump des aktuellen Schemas in einer separaten Testdatenbank wieder her und prüft Daten und Constraints.

`python -B -m pytest -c tests/pytest.ini tests --all -ra --tb=short` bestand mit 318 Unit- und 17 Integrationstests in 116,37 Sekunden. Kein Test wurde übersprungen. Der laufende Stack, sein Volume und die vorhandenen Backups wurden nicht verändert.

### TS-15 · Testinstallation in frischer Python-Umgebung geprüft

In einer neuen Windows-venv mit Python 3.13.1 ließ sich die Testumgebung mit `pip install -r tests/podman/requirements.txt` gemäß README installieren. `pip check` meldete keine Konflikte. `python -B -m pytest -c tests/pytest.ini tests --all -ra --tb=short` bestand mit 322 Unit- und 19 Integrationstests in 162,25 Sekunden. Kein Test wurde übersprungen. Der Integrationstestlauf verwendete eigene Podman-Ressourcen. Der laufende Stack und sein Bestandsvolume wurden nicht verändert.

### TS-15 · Nicht fixierte Python-Abhängigkeiten als Risiko akzeptiert

R-05 erfasst jetzt auch nicht fixierte Python-Abhängigkeiten. Bestandene Integrationstests im isolierten Stack genügen als Freigabekriterium beim Neubau der API-Images. Die Prüfung der Testinstallation in einer frischen Umgebung bleibt in TS-15 offen. Die Änderung betrifft nur die Dokumentation.

### TS-15 · Modelländerungen als Risiko akzeptiert

R-05 erfasst Änderungen von Modellrevisionen unter derselben Modellkennung. Die Untersuchung von Modelldrift ist ein Projektziel. TS-15 führt die Fixierung der Modellrevisionen nicht mehr als offene Arbeit. Die Änderung betrifft die Dokumentation. Ein spezifischer Modelldrift-Test wurde nicht hinzugefügt.

### TS-15 · Geprüfte API-Images später ausrollen

Das Aktualisierungsskript speichert nach erfolgreichen Integrationstests die vollständigen Image-IDs. `-DeployTested` verwendet diese lokal gespeicherten Freigaben direkt. Beide Rollout-Wege prüfen Gesundheitsstatus, Vector-Bestand, Reranking und RAG-Antwort je nach aktiven Diensten und wechseln bei einem Fehler auf die bisherigen API-Container zurück.

Die lesenden Funktionsprüfungen bestanden gegen den laufenden Stack. Der verzögerte Rollout und ein Rückwechsel nach fehlgeschlagener RAG-Prüfung wurden simuliert. Die bereits vollständig geprüfte Freigabe `5a6286c7e62e` wurde lokal erfasst. Bei dieser Änderung wurden keine Container ausgetauscht und keine Integrationstests neu gestartet.

### TS-15 · Drei geprüfte API-Images ausgerollt

Vector-API (`9b12a28bec62`), RAG-API (`ab53469ae575`) und Reranker (`21850829ee6a`) laufen mit den zuvor isoliert geprüften Images und melden `UP`. Die Vector-API meldete vor und nach dem Wechsel 11.243 Chunks in vier Embedding-Sets und lieferte den Chunk `pg3062-315`. Ein direkter Reranking-Aufruf lieferte zwei endliche Scores. RAG beantwortete die Frage nach Hannibal mit `phi3:mini` und zwei per Reranker ausgewählten Chunks.

Container-ID, Image, Startzeitpunkt und Volume-Mount von `vectordb` blieben gleich. Die vorherigen API-Container bleiben gestoppt unter ihren Namen mit dem Zusatz `-before-update-20261128-115022`. Ein erster Ausrollversuch wurde wegen eines Fehlers bei der Auswertung der Chunk-IDs durch den Prüflauf zurückgerollt. Der Wiederholungslauf mit korrigierter Prüfung war erfolgreich.

### TS-15 · API-Aktualisierung mit allen Diensten geprüft

`scripts/update-api-images.ps1 -TestOnly` baute Vector-API (`9b12a28bec62`), RAG-API (`ab53469ae575`) und Reranker (`21850829ee6a`) mit dem aktuellen Basisimage neu. Im isolierten Podman-Stack bestanden alle 19 Integrationstests einschließlich PostgreSQL/pgvector, Import, Ollama, RAG-Ende-zu-Ende und Reranking in 143,54 Sekunden. Es gab keine übersprungenen Tests. Der Lauf endete vor dem Rollout.

### TS-15 · Regelmäßige Aktualisierung der API-Images

Bewegliche Basisimage-Tags der API-Dienste sind als R-05 akzeptiert. `scripts/update-api-images.ps1` baut die Images der laufenden API-Dienste mit aktuellen Basisimages. Ein isolierter Podman-Teststack verwendet deren Image-IDs. Nach erfolgreicher Prüfung übernimmt das Skript dieselben Images in den laufenden Stack und hält die bisherigen Container für einen Rückwechsel vor.

322 Unit-Tests und 9 isolierte Integrationstests mit neu gebauter Vector-API bestanden. Rollout und Rückwechsel bei einem Startfehler wurden mit simulierten Podman-Kommandos geprüft. Die optionalen Dienste RAG und Reranker liefen zum Prüfzeitpunkt nicht und wurden im Aktualisierungslauf nicht einbezogen. Der laufende Stack wurde bei dieser Prüfung nicht ausgetauscht.

### TS-15 · PostgreSQL und Vector-API im laufenden Pod ausgetauscht

`vectordb` läuft im bestehenden Pod mit Image `649b1453ea95`, PostgreSQL 17.6, pgvector 0.8.0 und dem bisherigen Volume `pgvector-data`. `vector-api` bedient Port 5500 mit Image `928edc882b2a`. Die Vorgänger `vectordb-before-ts15-20261128-085240` und `vector-api-before-actuator-20261127-185135` bleiben gestoppt für einen Rückwechsel verfügbar.

Das Backup `backups/ts15-20261128-085240.dump` wurde mit `pg_restore` vollständig gelesen. Vor und nach dem Wechsel stimmten der SHA-256-Wert des nach ID sortierten Exports aller Spalten von `public.vectors` und die Anzahlen aller vier Embedding-Sets überein. Die API meldete `UP`, dieselben vier Sets und insgesamt 11.243 Chunks. Die API-Zählungen der einzelnen Sets entsprachen der Datenbank.

### TS-15 · Vorgefertigtes PostgreSQL-Image mit pgvector

`Vector/Dockerfile` verwendet das per Manifest-Index-Digest fixierte Image `pgvector/pgvector:0.8.0-pg17-trixie`. Es enthält PostgreSQL 17 und pgvector 0.8.0. Der bisherige Build von pgvector aus dem Git-Repository entfällt.

Die Standard-Podman-Integration bestand mit 9 Tests im isolierten Teststack. Die 10 optionalen Tests für RAG, Reranker und Ollama blieben deaktiviert. Der laufende Datenbankcontainer und sein Volume wurden nicht verändert.

## 2026-11-27

### Actuator-Schnittstelle im laufenden Podman-Stack geprüft

Die drei APIs wurden mit ihren bisherigen Startparametern aus den neu gebauten Images `928edc882b2a` (Vector), `2efedb0bb2d2` (RAG) und `1b1004ab82da` (Reranker) neu gestartet. `/actuator/health` lieferte überall HTTP 200 mit `UP` und UTC-Buildzeitpunkt, `/actuator/info` überall HTTP 200. Der Reranker meldete `cross-encoder/ms-marco-MiniLM-L6-v2` als aktives Modell.

Die Vector-API lieferte `embedding1`, `embedding2`, `snowflake-arctic-embed2-v2` und `snowflake-arctic-embed-v1`. Eine lesende PostgreSQL-Abfrage über 11.243 Chunks ergab dieselben vier IDs in derselben Reihenfolge. Der PostgreSQL-Container blieb in Betrieb. Die drei bisherigen API-Container stehen gestoppt unter ihren Namen mit dem Zusatz `-before-actuator-20261127-185135` für den Rückwechsel bereit.

### Vector-API meldet vorhandene Embedding-Set-IDs

`GET /actuator/info` liefert `embeddingSetIds` mit den eindeutigen Set-Kennungen aus PostgreSQL. Eine leere Tabelle ergibt `[]`. Bei einem Datenbankausfall meldet der Endpunkt HTTP 503 mit Problem Details.

Prüfung: 322 Unit-Tests und 5 isolierte Vector-Podman-Tests bestanden. Der Integrationstest prüft leere, eindeutige und sortierte Ergebnisse sowie HTTP 503 bei fehlender Datenbank.

### TS-13: Health und Laufzeitinformationen vereinfacht

Die drei APIs liefern Status und UTC-Buildzeitpunkt unter `/actuator/health` sowie Laufzeitinformationen unter `/actuator/info`. Der Reranker meldet das tatsächlich aktive Modell. Die Liveness- und Readiness-Unterpfade sowie die RAG-Providerprüfung aus dem Gesamtstatus entfallen.

Prüfung: 321 Unit-Tests und 7 isolierte Podman-Tests bestanden. Die Tests prüfen den Buildzeitpunkt in den gebauten Images, den Modellwechsel und Reranker-Neustart sowie den PostgreSQL-Wiederanlauf.

### TS-13: Gemeinsamer Actuator-Health-Vertrag

RAG-API, Vector-API und Reranker verwenden `/actuator/health`, `/actuator/health/liveness` und `/actuator/health/readiness`. Die bisherigen Health-Routen entfallen. Der Reranker initialisiert das Defaultmodell beim Prozessstart. Vector prüft Datenbank und Schema. RAG prüft die Provider für den Gesamtstatus, seine Readiness bleibt lokal. Die damalige Fassung des Fehlerkonzepts beschreibt Statusformat, Komponentenausgabe und Zeitbudget.

Prüfung: 321 Unit-Tests und 7 isolierte Podman-Tests bestanden. Die Podman-Prüfung umfasste den Reranker-Neustart, den PostgreSQL-Wiederanlauf, die Readiness aller drei APIs und den fachlichen HTTP-Fehlervertrag. Ollama- und vollständige RAG-Ende-zu-Ende-Tests wurden für diese Änderung nicht aktiviert.

### RAG-API mit TS-12 im laufenden System aktualisiert

`rag-api` läuft mit Image `384928724033` im bisherigen eigenständigen `pasta`-Netzwerk auf Port 5600. Der lesende Retrieval-Aufruf lieferte wie vor dem Wechsel einen Treffer. Eine leere Anfrage wurde mit HTTP 400 abgewiesen. Der vorherige Container steht gestoppt als `rag-api-before-ts12-20261127-175802` für den Rückwechsel bereit.

### TS-12 abgeschlossen

Eine erfolglose automatische Ollama-Suche ergibt bei Embedding und Generierung HTTP 503 mit neutralem Fehlertext. Kandidatenadressen und Probeursachen bleiben im internen Log. Der Unit-Test zur Podman-Testfixture verwendet jetzt einen Mock für die HTTP-Bereitschaftsprüfung.

319 Unit-Tests, zwei RAG-API-Tests und der Ollama-End-to-End-Grundfall im isolierten Podman-Test-Pod bestanden. Zwei optionale Reranker-End-to-End-Tests waren nicht aktiviert.

### Zeitlimits und Wiederholungsregeln zentral dokumentiert

Kapitel 8.3 bündelt Zeitlimits, Wiederholungsregeln und die zugehörigen Umgebungsvariablen. README-Dateien und Architektursichten verweisen auf den zentralen Abschnitt.

### Keyword-Gateway und RAG-Gesamtzeitbudget entfernt

Die Importpipeline übernimmt den Ollama-Chat-Aufruf für die Keyword-Anreicherung. Das frühere Gateway und der Import3-Vergleichstest wurden entfernt. Die RAG-Komponententests prüfen die URLs anhand einer eigenen Resolver-Testadresse. Die RAG-API verwendet für jeden Dienstaufruf ihre konfigurierten Verbindungs- und Lesezeitlimits. Die Podman-Testfixture wartet auf eine HTTP-Antwort der RAG-API.

313 Unit-Tests, drei Podman-Importtests sowie zwei RAG-API-Tests und der RAG-End-to-End-Grundfall bestanden. Zwei optionale End-to-End-Tests mit Reranker waren nicht aktiviert.

### Aktualisierte API-Images im laufenden Podman-Stack ausgerollt

`vector-api` läuft mit Image `d10ad8f4b7c8`, `rag-api` mit `3dc5d7706e34` und `reranker` mit `d6f6e70618b1`. Beim Reranker enthält das neue Image die aktualisierten gemeinsamen HTTP-Helfer. Die Container verwenden ihre bisherigen Startparameter. Für den Rückwechsel stehen die gestoppten Container `vector-api-before-20261127-130649`, `rag-api-before-20261127-130651` und `reranker-before-20261127-130650` zur Verfügung.

Vector-Readiness, Reranker-Health und RAG-Retrieval mit Distanzdiagnostik waren erfolgreich. Die Suche lieferte Vektoren als Zahlenlisten. Die Vector-API wies einen Listenstring und die RAG-API den entfernten Parameter `filter` mit HTTP 400 ab. PostgreSQL lief ohne Neustart weiter. Die lesende Zählung ergab 11.243 Datensätze.

### Vektoreingaben auf JSON-Zahlenlisten beschränkt

`POST /vectors`, `POST /search` und `POST /evaluate/retrieve` verlangen im Eingabefeld `vector` eine JSON-Zahlenliste. Listenstrings ergeben HTTP 400 vor Datenbank- oder Providerzugriff. Die RAG-Distanzdiagnostik erwartet auch die gespeicherten Treffervektoren als JSON-Zahlenlisten.

325 Unit-Tests und alle 21 Podman-Integrationstests mit eigenen Testdatenbanken und -volumes bestanden.

### Vektorausgabe als JSON-Zahlenliste vereinheitlicht

Die Vector-API gibt angeforderte gespeicherte Vektoren bei Einzelabruf und Suche als JSON-Zahlenlisten aus. Das entspricht dem Ausgabeformat des RAG-Fragevektors. Die Opt-ins gelten weiter. Als Eingabe bleiben JSON-Zahlenlisten und JSON-Listenstrings zulässig. TS-11 ist behoben.

323 Unit-Tests und alle 21 Podman-Integrationstests mit isolierten Testdatenbanken und Testvolumes bestanden.

### Vektorausgabe an getrennte Opt-ins gebunden

Die Vector-API liefert gespeicherte Vektoren nur mit `include_vector`. RAG fordert sie zur Distanzdiagnostik an und gibt nur die berechneten Werte weiter. `include_query_vector` schaltet separat den Fragevektor in `/evaluate/retrieve` frei. Beide Vektorausgabeformate bleiben erhalten. RAG und Import3 prüfen Ollama-Vektoren vor der Weiterverarbeitung auf Dimension, endliche Komponenten und positive, endliche Norm. TS-11 bleibt wegen des zurückgestellten gemeinsamen Ausgabeformats teilweise behoben. Die umgesetzten Regressionstests sind aus den offenen Punkten von TS-17 entfernt.

323 Unit-Tests und alle 21 Podman-Integrationstests bestanden. Die Integration verwendete eigene Pods, Datenbanken und Volumes sowie Host-Ollama zur Inferenz.

### RAG-Set-ID-Alias entfernt

`/process` und die Evaluationsendpunkte verwenden `embedding_set_id`. Der frühere Parameter `filter` führt vor Providerzugriff zu HTTP 400. Bei fehlender Set-ID greift das konfigurierte Standard-Set. Dokumentationsbeispiele und Vertragstests verwenden die aktuelle Benennung.

313 Unit-Tests und alle 21 Podman-Integrationstests einschließlich RAG, Reranker und Ollama bestanden.

### Alten Set-ID-Alias entfernt

Die Vector-API nimmt `embedding_set_id` entgegen und gibt diese Kennung in Einzelchunk- und Suchantworten aus. Der frühere Set-Parameter `embedding` führt auch bei Zählabfragen vor dem Datenbankzugriff zu HTTP 400. Die CLI verwendet `--embedding-set-id`. Interne Aufrufe und Tests verwenden den aktuellen Namen.

306 Unit-Tests und alle 21 Podman-Integrationstests einschließlich RAG, Reranker und Ollama bestanden. Das manuelle PowerShell-Skript wurde nicht gegen den laufenden Stack ausgeführt.

### Set-ID für Einzelabruf und Suche verpflichtend

TS-10 ist behoben. Die Vector-API verlangt bei Einzelabruf, `/find` und `/search` eine Set-ID und meldet bei fehlender Angabe HTTP 400 vor dem Datenbankzugriff. `GET /chunks` zählt weiterhin mit oder ohne Set-ID. Der Alias `embedding` bleibt gültig. Regressionstests prüfen dieselbe Chunk-ID in zwei Sets.

306 Unit-Tests und neun Standard-Podman-Integrationstests bestanden. Beim ergänzenden RAG-Lauf bestand der Ende-zu-Ende-Test. Zwei früh gestartete API-Tests meldeten Verbindungsabbrüche. Im Wiederholungslauf mit dem Ende-zu-Ende-Test zuerst bestanden alle drei RAG-Tests. Die übrigen optionalen Integrationsfälle wurden für diese Änderung nicht ausgeführt.

### RAG-Importpfad und Persistenz bei Container-Neuerstellung getestet

Der RAG-Ende-zu-Ende-Test importiert den Korpus über `Ingest.pipeline` mit Keyword-Anreicherung. Der PostgreSQL-Wiederanlauftest erstellt den Datenbankcontainer mit demselben eigenen Testvolume neu und prüft Abruf und Suche des zuvor gespeicherten Chunks. Beide Tests verwenden isolierte Podman-Ressourcen. TS-17 und das Testkonzept führen die verbleibenden Testlücken.

303 Unit-Tests und beide gezielt ausgeführten Podman-Integrationstests bestanden. Die übrigen Integrationsfälle wurden für diese beiden Teständerungen nicht erneut ausgeführt.

### Unterstützte Analyse- und Import-Einstiegspunkte festgelegt

TS-14 ist behoben. `analyze.py` bleibt die unterstützte Analyse-CLI. `Ingest/import3.py` bleibt bis zum persönlichen Test der Pipeline durch den Projektverantwortlichen als Fallback verfügbar. Die lokale Reranker-Demo und die explorative Vektoranalyse wurden nach `archive/` verschoben. Die Bausteinsicht zeigt die unterstützten Aufrufpfade.

303 Unit-Tests bestanden. Podman- und Modellintegrationstests wurden ausgelassen, da die Verschiebung keine aktiven Dienst- oder Importpfade ändert.

### Chunk-ID-Format als Architekturentscheidung dokumentiert

Kapitel 9.5 hält fest, warum Dateistamm und Chunknummer Teil der ID sind. TS-23 ist als abgelehnt vermerkt. Die Änderungen betreffen ausschließlich die Dokumentation.

### Leere Chunker-Ausgaben vor der Nummerierung entfernt

`make_chunks` filtert `None`, leere Strings und Texte aus ausschließlich Leerzeichen, LF oder CR. Gültige Chunks werden unverändert und lückenlos nummeriert. Bleibt kein Chunk übrig, bricht die Verarbeitung mit dem bestehenden Eingabefehler ab. Die Prüfung gespeicherter Chunk-Artefakte verwendet dieselbe Definition.

303 Unit-Tests und im gemeinsamen Podman-Lauf 7 Integrationsprüfungen für Migrationen und Importpipeline einschließlich Ollama bestanden. Zwei frühere Läufe mit der Importpipeline als erstem Testmodul meldeten beim ersten Schreibzugriff einen Verbindungsfehler. RAG- und Reranker-Tests wurden für diese Importänderung nicht ausgeführt.

### Gültigen Chunktext an der laufenden Vector-API geprüft

`POST /vectors` lieferte HTTP 201. Das Zurücklesen per Chunk-ID und Set-Kennung bestätigte den exakten Text einschließlich Umlaut, Leerzeichen, LF und CR. `DELETE /chunks` meldete genau einen gelöschten Testeintrag. Der anschließende Abruf lieferte HTTP 404.

### Vector-API mit Chunktext-Validierung ausgerollt

Der Container `vector-api` läuft im bestehenden Pod mit Image `14c79543895a`. `GET /health/ready` lieferte HTTP 200. `POST /vectors` lieferte für fehlenden Chunktext, `null`, einen leeren String, reine Leerzeichen und eine Mischung aus Leerzeichen, LF und CR jeweils HTTP 400 mit Problem Details für `/chunktext`. Der vorherige Container bleibt gestoppt unter `vector-api-before-ts20-20261127-103748` verfügbar.

### Pflichtfeldregel auf der laufenden Datenbank angewendet

PostgreSQL hat die Schemaänderung auf `vectordb/vector_db` mit `COMMIT` abgeschlossen. `NOT NULL` und der validierte Check-Constraint `vectors_chunktext_nonblank` sind aktiv. Alle 11.243 Zeilen erfüllen die Regel. Direkte Inserts und Updates mit `NULL`, leerem String, reinen Leerzeichen und einer Kombination aus Leerzeichen, LF und CR wurden jeweils abgewiesen. Die Prüftransaktion wurde zurückgerollt.

Backup vor der Migration: `backups/20261127-103511-000482.dump`. Nach einer Podman-Transportmeldung beim Migrationslauf wurde das Archiv erneut mit `pg_restore --list` geprüft. Es enthält den Tabellendateneintrag für `public.vectors`.

### Pflichtregel für Chunktext implementiert

TS-20. PostgreSQL weist bei Inserts und Updates `NULL`, leere Strings und reine Kombinationen aus Leerzeichen, LF und CR ab. Die Vector-API meldet ungültigen oder fehlenden Chunktext mit HTTP 400 vor dem Datenbankzugriff. Die damalige Schemaänderung prüfte den Bestand transaktional und brach bei ungültigen Werten ab. Die laufende Datenbank wurde für diese Änderung nicht migriert.

302 Unit-Tests und 9 Standard-Podman-Integrationstests bestanden. Die Migrationstests prüften auch das Zurückrollen bei leeren Bestandswerten, das Ablehnen ungültiger Inserts und Updates sowie die Backup-Wiederherstellung. Die 12 optionalen Tests für RAG, Reranker und Ollama wurden für diese Schreibvalidierung nicht aktiviert.

### Datenbestand auf leere Chunktexte geprüft

Eine lesende PostgreSQL-Abfrage über alle 11.243 Zeilen in `vector_db.public.vectors` fand keine `NULL`-Werte, leeren Strings oder Texte, die ausschließlich aus Leerzeichen, LF oder CR bestehen.

### Vector-API in der vollständigen Podman-Suite geprüft

`python -B -m pytest -c tests/pytest.ini tests/podman --all -ra --tb=short` ergab 20 bestandene Tests ohne Überspringen in 284,81 Sekunden. Enthalten waren direkte Vector-API-Aufrufe, Migrationen, Import3 und Importpipeline, Ollama, die RAG-API und alle drei RAG-Ende-zu-Ende-Fälle. Der isolierte Teststack verwendete für die Vector-API dieselbe Image-ID `d69ad515b1424` wie der laufende Dienst und eigene Testdaten.

### Aktuelle Vector-API im laufenden Podman-System gestartet

Der ältere Container `vector-api-before-ts06` belegte im gemeinsamen Pod Port 5500. Nach seinem Stopp startete `vector-api` mit dem aktuellen lokalen Image `d69ad515b1424`. `/health/ready` meldete Bereitschaft. Die Hannibal-Anfrage lieferte über `/evaluate/retrieve` dieselben fünf Chunk-IDs in derselben Reihenfolge. Der alte Container bleibt gestoppt verfügbar.

### Treffer der Hannibal-Anfrage geprüft

Eine Wiederholung mit denselben Suchparametern lieferte fünf Treffer und dieselbe Reranking-Auswahl wie der vorherige Lauf. `pg3062-659` blieb auf Rang 1 und enthielt einen indirekten Hinweis auf den für Rom günstigen Friedensschluss. Die fünf Treffer enthielten weder die Entscheidungsschlacht noch die konkreten Friedensbedingungen. Die erste generierte Antwort ließ den im Kontext vorhandenen Hinweis auf den Friedensschluss aus, die Wiederholung griff ihn auf.

### /process im laufenden Podman-System geprüft

Die Frage „Welche Rolle spielte Hannibal im Zweiten Punischen Krieg, und wie endete der Krieg?“ ergab `status=ok`. Die Cosine-Suche lieferte fünf Treffer, der Reranker `cross-encoder/ms-marco-MiniLM-L6-v2` wählte drei Chunks für die Antwortgenerierung aus (`pg3062-659`, `pg3062-487`, `pg3062-505`). Die Pipeline dauerte 22,79 Sekunden, davon 0,11 Sekunden für Reranking und 20,36 Sekunden für Generierung. Die Antwort beschrieb Hannibals Rolle, beantwortete den Ausgang des Krieges jedoch nur unvollständig.

### Score-Validierung im laufenden Podman-System ausgerollt

RAG-API und Reranker laufen mit den Images `54509badc90a` und `0a163e95549a`. Beim Standardbuild des Rerankers blieb der Modell-Download hängen. Das ausgerollte Image übernimmt Modellgewichte und Abhängigkeiten aus dem bisherigen Image und enthält den aktuellen Anwendungscode. Ports, Netzwerk und GPU-Konfiguration wurden übernommen. Die vorherigen Container sind gestoppt und unter Namen mit dem Suffix `before-ts19-20261127-100919` für eine Rückkehr verfügbar.

Der Reranker meldete über `/health` das geladene Standardmodell. Ein Aufruf von `/evaluate/rerank` auf der laufenden RAG-API bewertete zwei Passagen und lieferte bei `top_k=1` einen Treffer mit endlichem Score. Vector-API und Datenbank wurden bei der Umschaltung nicht angefasst.

### Podman-Integration für RAG und Reranker nachgeholt

Mit erweiterten Berechtigungen konnte Podman den lokalen Verbindungsschlüssel verwenden. Der isolierte Lauf mit `--include-rag --include-reranker` ergab 12 bestandene Tests und acht übersprungene Ollama-Fälle. Die drei RAG-Ende-zu-Ende-Fälle wurden mit zusätzlichem `--include-ollama` gezielt nachgeholt und bestanden. Die übrigen fünf Ollama-Fälle für Import und Embeddings waren außerhalb dieses Prüfumfangs.

### Score-Validierung beim Reranking umgesetzt

Der Reranker prüft Modellscores vor der Sortierung. Beide RAG-Pfade prüfen die Scores aller zurückgegebenen Treffer vor `top_k` und melden ungültige Scores mit HTTP 502 im Schritt `reranking`. TS-19 ist behoben. Die akzeptierte Abweichung der Score-Anzahl nach R-04 gilt weiter.

296 Unit-Tests bestanden. Die Regressionstests decken unter anderem `NaN` hinter der `top_k`-Grenze in beiden RAG-Pfaden, abweichende Score-Anzahlen und leere Eingaben ab. Die Podman-Integration entfiel wegen verweigerten Zugriffs auf den Verbindungsschlüssel. `git diff --check` geprüft.

### R-04 um überzählige Scores erweitert

R-04 umfasst für das Standardmodell auch überzählige Scores. TS-19 führt die bereits vorhandene Prüfung ungültiger und doppelter Indizes im gemeinsamen RAG-Adapter auf. Offen bleiben die Prüfung nicht endlicher Scores und der separate Test leerer Eingaben.

Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Offene Validierungsarbeiten zu TS-19 präzisiert

Die Prüfung auf fehlende Scores entfällt wegen des akzeptierten Risikos R-04. TS-19 bleibt für überzählige Scores, ungültige oder doppelte Indizes und nicht endliche Scores offen. Der separate Test leerer Eingaben bleibt vorgesehen.

`git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Fehlende Reranker-Scores als Risiko akzeptiert

Kapitel 11.1 erfasst den möglichen stillen Trefferverlust beim Betrieb mit dem Standardmodell als R-04. R-04 und TS-19 sind wechselseitig verlinkt.

Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### TS-19 mit dem Standardmodell geprüft

Der lokale Flask-Testclient prüfte `cross-encoder/ms-marco-MiniLM-L6-v2` mit Sentence Transformers 4.1.0 und Transformers 4.53.0 auf CUDA. Bei 1, 5, 31, 32, 33, 65 und 129 Dokumenten sowie bei parallelen Anfragen waren alle Indizes vorhanden und alle Scores endlich. Die Eingaben umfassten Duplikate, mehrere Schriftsysteme und Texte oberhalb des Tokenlimits. Auch eine lange Anfrage mit langem Dokument lieferte einen Score. Leere Eingaben lieferten die erwartete leere Liste.

Gezieltes Kürzen der echten Modellausgabe auf drei bzw. null Scores für fünf Dokumente bestätigte den stillen Trefferverlust mit HTTP 200. Ein simulierter Speichermangel im zweiten Batch ergab HTTP 500 ohne Teilergebnis. Der Podman-Lauf entfiel wegen verweigerten Zugriffs auf den Verbindungsschlüssel.

### Restarbeiten im Schuldenregister präzisiert

TS-05 bleibt für den regulären Import über die Pipeline behoben. Import3 bleibt bis zum persönlichen Test der Pipeline durch den Projektverantwortlichen als Fallback verfügbar. Das Importkonzept hält diese Rolle fest. Bei TS-11, TS-12 und TS-15 sind die Anpassung des Analyseclients, `NUM_RESULTS` und die Ergänzung von SciPy aus den Restarbeiten gestrichen.

Geänderte Abschnitte und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Stand der technischen Schulden geprüft

TS-01 bis TS-26 mit Quellcode, Konfiguration und Testbestand abgeglichen. TS-05 ist für die Importpipeline umgesetzt. Der eigenständige Import3-Einstieg bereinigt kürzere Neuimporte weiterhin nicht und meldet Chunkfehler nicht im Rückgabestatus. Bei TS-11 entfällt die Anpassung des Analyseclients, bei TS-12 ist NUM_RESULTS in Verwendung und bei TS-15 besteht für die aktuelle Testsuite kein erkennbarer SciPy-Bedarf. Die übrigen Restarbeiten dieser Einträge bestehen fort.

273 containerfreie Unit-Tests bestanden. Ein isolierter Import3-Aufruf mit Testdoubles bestätigte das Weiterlaufen nach einem Chunkfehler ohne Fehlerstatus. Ein Chunking-Aufruf ohne Zeichen-Fallback erzeugte bei einer Zielgröße von 1000 einen Chunk mit 1500 Zeichen. Podman- und Ollama-Integrationstests wurden für diesen Abgleich nicht erneut ausgeführt. Das Schuldenregister wurde bei dieser Bestandsaufnahme nicht geändert.


### Pflegevorgaben für die arc42-Kapitel 1 bis 11 vereinheitlicht

Die Architekturdateien haben ausgeblendete Zweckbeschreibungen und kapitelbezogene Pflegevorgaben. Maßstab sind die [arc42-Dokumentation](https://docs.arc42.org/home/) und das Praxisbeispiel [DokChess](https://www.dokchess.de/). Das neue [Kapitel 10](docs/10-qualitaetsanforderungen.md) bündelt die bisherigen Prüfszenarien aus Kapitel 1. Kapitel 1 behält die Qualitätszielübersicht und verlinkt die Szenarien.

Pflegeblöcke, lokale Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Pflegevorgaben für Kapitel 4 ergänzt

Ein ausgeblendeter Anweisungsblock begrenzt die Lösungsstrategie auf grundlegende Entscheidungen nach arc42, verlangt kurze Begründungen und verweist für Details auf die Fachkapitel. Änderungshistorie sowie Prüf- und Ausrollnachweise gehören in das Changelog. `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Schuldenregister um Befunde zu Verantwortlichkeiten ergänzt

TS-23 bis TS-26 erfassen in absteigender Priorität für die Erweiterbarkeit die Kopplung der Dokumentzugehörigkeit an Chunk-IDs, verteilte RAG-Kontextregeln, die Verflechtung der Importorchestrierung und den SQL-nahen Vector-Suchhandler. Der datenbanknahe Vektorvertrag und der Modelllade- und Health-Lebenszyklus sind bereits in TS-11 und TS-13 erfasst.

Quellstellen, Statusfelder, lokale Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Separation of Concerns als Entwurfsprinzip präzisiert

Kapitel 4 beschreibt die Trennung unabhängig änderbarer Belange zwischen Diensten und innerhalb von Bausteinen. Die Bausteinsicht erläutert die konkreten Zuständigkeiten, das Import- und das Fehlerkonzept zeigen Anwendungen des Prinzips. Lokale Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Entwurfsprinzipien in der Lösungsstrategie benannt

Kapitel 4 beschreibt den DDD-orientierten Dienstschnitt, Single Responsibility und Separation of Concerns im bestehenden Abschnitt zu Verantwortlichkeiten. `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Lösungsstrategie an den Qualitätszielen ausgerichtet

Kapitel 4 fasst Dienstschnitt, vergleichbare Experimente, Testbarkeit und Plattformkompatibilität zusammen und verweist auf die zugehörigen Details. Kapitel 1 und 3 beschreiben die optionale Einbindung des Rerankers in die RAG-API.

Der Reranking-Standardwert und die Aufrufbedingung wurden mit der Implementierung abgeglichen. Lokale Linkziele und `git diff --check` wurden geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Lösungsstrategie aus Bausteinsicht und Fehlerkonzept verlinkt

Beide Kapitel verweisen auf den Abschnitt „Verantwortlichkeiten und Abhängigkeiten“. Die Linkziele und `git diff --check` wurden geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Lösungsstrategie zu Architekturgrenzen ergänzt

Kapitel 4 beschreibt die fachlichen Zuständigkeiten, die Trennung von Verarbeitung und Transport sowie die Voraussetzungen für gemeinsam genutzten Code. Es verweist auf Bausteinsicht und Fehlerkonzept.

Lokale Links und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

## 2026-11-26

### Gold-Vergleich nach vollständigem Stack-Update wiederholt

`analyze.py --compare-gold` lief mit derselben Frage gegen die aktualisierten Dienste erfolgreich durch. Trefferreihenfolge und alle ausgegebenen Distanzwerte stimmten mit dem vorherigen Live-Test überein. Die generierte Antwort enthielt dieselben Kernaussagen zu Vesta und Italus mit abweichendem Wortlaut.

### Vector-API und Reranker im laufenden Stack aktualisiert

`vector-api` läuft mit Image `d69ad515b142` im bestehenden `vectorpod`. `reranker` läuft mit Image `28a1464324b5` auf Port 5000 mit den bisherigen WSL-Bind-Mounts und der Geräteoption. Die vorher aktiven Container bleiben gestoppt unter `vector-api-before-ts06` und `reranker-before-rollout-20261126` verfügbar. Der bereits gestoppte frühere `vector-api` wurde als `vector-api-inactive-before-rollout-20261126` erhalten.

Vector-Liveness und -Readiness, Reranker-Health und ein direkter Reranking-Aufruf waren erfolgreich. Eine Anfrage an `/process` lieferte fünf Retrievaltreffer, zwei durch den Reranker ausgewählte Chunks und eine generierte Antwort. PostgreSQL läuft weiter mit demselben Container und `pgvector-data`. Alle vier Volumes sowie 11.243 Chunks mit identischen Anzahlen je Embedding-Set waren nach dem Austausch vorhanden.

### RAG-Image ausgerollt und Gold-Vergleich im laufenden Stack geprüft

Die API-Images `rag-api:local` (`e298e575d464`), `vectorapi:local` (`d69ad515b142`) und `reranker:local` (`28a1464324b5`) wurden neu gebaut. Der eigenständige RAG-Container auf Port 5600 wurde ersetzt. Der bisherige RAG-Container bleibt gestoppt unter `rag-api-before-analysis-20261126` verfügbar. Die laufenden Vector- und Reranker-Container verwenden ihre bisherigen Images.

`analyze.py --compare-gold` lief gegen den bestehenden Stack erfolgreich durch. Der Aufruf lieferte fünf Treffer, eine generierte Antwort und für den Gold-Chunk eine Cosinus-Ähnlichkeit von 0,620555 sowie einen euklidischen Abstand von 0,871143. PostgreSQL blieb am Volume `pgvector-data`. Die 11.243 Chunks und ihre Verteilung auf vier Embedding-Sets stimmten vor und nach dem Austausch überein.

### Analyse auf die RAG-Evaluationsendpunkte umgestellt

`analyze.py` ruft Retrieval und Generierung über HTTP auf. Die RAG-API liefert auf Anforderung Cosinus-Ähnlichkeit und euklidischen Abstand je Treffer zusätzlich zur Rankingdistanz. `--compare-gold` sendet den vollständigen Gold-Chunk als Referenztext. Die CLI-Aufrufe verwenden denselben HTTP-Transport.

273 Unit-Tests, 12 isolierte Podman-Integrationstests und der gezielte Evaluations-E2E-Test mit echtem Ollama-Referenzembedding bestanden. Die übrigen optionalen Ollama-Tests wurden für diese Änderung ausgelassen.

### Dienstfehler an der HTTP-Grenze übersetzt

Ergebnisvalidierung, Provideraufrufe, Datenbanktransaktionen und Modellladen melden Fehler durch ursachenspezifische Python-Ausnahmen. Die Flask-Apps ordnen ihnen die bestehenden HTTP-Statuscodes und Problemtypen zu. Dieselbe Ergebnisprüfung wird für Evaluationsanfragen, Retrievalantworten und die CLI verwendet.

262 Unit-Tests und 11 isolierte Podman-Integrationstests mit Vector, RAG und Reranker bestanden. Acht optionale Tests mit echtem Host-Ollama wurden ausgelassen. Die Providerfehler wurden mit Testdoubles geprüft.

### Eingabevalidierung an die HTTP-Endpunkte verlegt

RAG, Vector und Reranker prüfen ihre Eingaben am jeweiligen Endpunkt. Die gemeinsamen Flask-Handler erzeugen weiterhin Problem Details und korrelieren Requests. RAG und Vector nutzen gemeinsame, Flask-freie Prüfungen für den Vector-Suchvertrag. Die Vector-API initialisiert den Pool erst beim Transaktionsbeginn. Ungültige Abfragen werden auch mit `HEAD` vor der Poolinitialisierung mit HTTP 400 abgewiesen.

258 Unit-Tests und 11 isolierte Podman-Integrationstests mit Vector, RAG und Reranker bestanden. Acht optionale Tests mit echtem Host-Ollama wurden ausgelassen, da der Refactor die HTTP-Validierung vor dem Providerzugriff betrifft.

## 2026-11-25

### Fachkapitel mit ausgeblendeten Pflegevorgaben versehen

Bausteinsicht, Laufzeitsicht, Verteilungssicht und Testkonzept verlangen in ausgeblendeten Pflegevorgaben, gültige Änderungen in die Fachabschnitte einzuarbeiten und Historie ausschließlich im Changelog zu führen.

### Laufzeit- und Verteilungssicht auf den aktuellen Stand konsolidiert

Reranking, Laufzeitmessung und schrittweise Evaluation sind in die Fragebeantwortung integriert. Die Laufzeitsicht beschreibt die Pipeline mit Teilimport und Bereinigung. Die Verteilungssicht beschreibt gemeinsamen und separaten Podman-Betrieb sowie die bedarfsgesteuerte Datenbankverbindung. Datierte Betriebs- und Diagnoseangaben entfallen in den Fachkapiteln.

Die frühere Laufzeitsicht dokumentierte eine Diagnose, bei der `host.containers.internal` im Container auf `169.254.1.2` zeigte und Windows-Ollama über den WSL-Gateway `172.24.64.1` erreichbar war. Diese Adressen waren damalige Beobachtungen.

Lokale Dokumentlinks und `git diff --check` geprüft. Für die reine Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Testkonzept und Bausteinsicht auf den aktuellen Stand konsolidiert

Gültige Nachträge sind in die Abschnitte zu Import, RAG, Vector-API, Teststufen und Prüfungen integriert. Datierte Nachträge und historische Prüfvermerke entfallen in den Fachkapiteln. Die Bausteinsicht beschreibt den aktuellen Set-Default, Upserts sowie Pool und Readiness. TS-22 ist behoben.

Lokale Dokumentlinks und `git diff --check` geprüft. Für die reine Dokumentationsänderung wurden keine Anwendungstests ausgeführt.

### Ausgeblendete Pflegevorgaben in AGENTS.md verankert

Agenten prüfen vor Änderungen an Markdown-Dateien den Quelltext auf ausgeblendete Pflegevorgaben und beachten diese bei der Bearbeitung.

### Pflegevorgaben in der Markdown-Vorschau ausgeblendet

Die YAML-Pflegevorgaben im Changelog und im Schuldenregister stehen in HTML-Kommentaren. Die Blöcke bleiben im Quelltext lesbar und sind weiterhin als YAML parsebar.

### Schuldenregister auf den aktuellen Status umgestellt

Kapitel 11.2 verwendet vier verbindliche Statuswerte. Teilweise behobene Einträge führen die verbleibende Arbeit unter „Noch offen“. Die ursprünglichen Befunde bleiben erhalten. Pflegevorgaben stehen im Frontmatter. Änderungs-, Prüf- und Ausrollhistorie gehören in dieses Changelog.

YAML-Frontmatter, Statusstruktur aller 22 Einträge, lokale Linkziele und `git diff --check` geprüft. Anwendungstests entfallen bei dieser Dokumentationsänderung.

### Neue Vector-API im lokalen Podman-Stack ausgerollt

`vector-api` läuft im bestehenden `vectorpod` mit dem neu gebauten Image `localhost/vectorapi:local` (`1b4b486a630a`). PostgreSQL und das bestehende Volume wurden für den Austausch weiterverwendet. Der zuvor laufende API-Container `vector-api-before-ts08-20261122` bleibt gestoppt für einen Rückwechsel erhalten.

Live-Prüfung erfolgreich. `GET /health/ready` meldet `ready`, `DELETE /chunks` weist eine ungültige Bereichsgrenze mit HTTP 400 zurück und `GET /chunks` meldet vor und nach dem Austausch 11.243 Chunks. Die Prüfung hat keine Chunks gelöscht. Eine Datenbankmigration war nicht erforderlich.

### Risiko und Architekturentscheidung im Importkonzept verlinkt

Kapitel 8.4.7 verweist beim Datenstand nach einem Importabbruch direkt auf R-03 und Architekturentscheidung 9.4. Reine Dokumentationsänderung.

### Importabbrüche als akzeptiertes Risiko dokumentiert

R-03 beschreibt den gemischten Chunkbestand bis zur erfolgreichen Fortsetzung und Bereinigung. Architekturentscheidung 9.4 hält Eventual Consistency als implementiertes Verhalten fest und begründet den Verzicht auf automatische Sicherungen vor Wiederholungsimporten. Reine Dokumentationsänderung.

### Handler der Bereichslöschung umbenannt

Der Flask-Handler für `DELETE /chunks` heißt `delete_chunks`. Die Eingabevalidierung verwendet denselben Endpunktnamen.

252 Unit-Tests und acht Podman-Standardintegrationstests bestanden. Nach Verbindungsabbrüchen beim Start des gezielten Vector-API-Tests lief die Standardintegration erfolgreich. Die optionalen Ollama-, RAG- und Reranker-Tests wurden für die interne Umbenennung ausgelassen.

### Löschroute auf `DELETE /chunks` umbenannt

Die Pipeline und die Testaufrufer verwenden den Pluralpfad für die Bereichslöschung. `GET /chunks` zählt weiterhin die Chunks im gewählten Set. Die Schnittstellendokumentation zeigt den neuen Pfad.

252 Unit-Tests und alle 19 Podman-Integrationstests bestanden.

### Chunks über einen Nummernbereich löschen

`DELETE /chunk` löscht Chunks eines Dokuments im Zielset mit einer inklusiven Untergrenze `from` und optionaler inklusiver Obergrenze `to`. Die Pipeline übergibt für die abschließende Bereinigung die Gesamtzahl plus eins als Untergrenze. Der bisherige Aufruf mit `chunk_id` und der Endpunkt `POST /vectors/trim` entfallen. Projektaufrufer und Schnittstellendokumentation sind angepasst.

252 Unit-Tests und alle 19 Podman-Integrationstests einschließlich Ollama, RAG und Reranker bestanden.

### Import nach Abbruch mit `--start` fortsetzen

`Ingest.pipeline` erzeugt keinen Laufbericht mehr. Die Fehlerausgabe nennt die erste unbestätigte Chunknummer und den passenden `--start`-Wert. Nach einem Fehler bei der Bereinigung gibt sie die Nummer nach dem letzten Chunk aus. Einzelwrites und die abschließende Bereinigung bleiben Teil des Imports.

242 Unit-Tests und 12 isolierte Podman-Integrationstests einschließlich Ollama bestanden. Im ersten, auf die Importdatei begrenzten Integrationslauf scheiterte der erste API-Zugriff mit einem Verbindungsfehler. Im anschließenden vollständigen Podman-Lauf mit Ollama bestand derselbe Test. Die sechs optionalen RAG- und Reranker-Tests lagen außerhalb des Änderungsumfangs.

### TS-05 auf Einzelwrites und Wiederaufnahme am Chunk umgestellt

`Ingest.pipeline` schreibt jeden Chunk direkt und hält nach der Bestätigung die nächste Nummer im Laufbericht fest. `--resume` verwendet diese Nummer. `--start` startet einen neuen Lauf mit einem vorhandenen Präfix. Nach dem letzten bestätigten Chunk löscht die Vector-API überzählige IDs desselben Dokuments im Zielset. Der Zwischenstand nach einem Fehler ist im Sinne von Eventual Consistency akzeptiert. Der vorherige atomare Entwurf mit einer eigenen Schemaänderung wurde durch diesen Ablauf ersetzt.

Prüfung mit 243 Unit-Tests und 12 isolierten Podman-Integrationstests einschließlich Ollama. Der Integrationstest prüft den sichtbaren Datenstand nach einem Abbruch, die Wiederaufnahme, den unveränderten Präfix und die Bereinigung. Sechs optionale RAG- und Reranker-Tests wurden ausgelassen, da sich die Änderung auf Import und Vector-API beschränkt.

### TS-05 für die Importpipeline abgeschlossen

`Ingest.pipeline` veröffentlicht einen vollständigen Chunk-Satz pro Dokument und Set in einer Datenbanktransaktion. Die Transaktion entfernt überzählige kanonische Chunks und speichert einen Freigabebeleg. Nach einer verlorenen Antwort bestätigt derselbe Batch mit derselben Lauf-ID den ursprünglichen Commit. Der Laufbericht im Format 2 unterstützt `--resume` mit geprüften Zwischenartefakten und `--continue-on-error` bei isolierten Chunkfehlern. Die damalige Anleitung beschrieb die Schemaänderung mit Backup und die manuelle Zuordnung alter Erste-Punkt-IDs.

Prüfung mit 243 Unit-Tests und 13 Podman-Integrationstests einschließlich Ollama, kürzerem Neuimport, Transaktionsrollback, wiederholter Freigabe und Backup-Restore. Sechs optionale RAG- und Reranker-Tests wurden ausgelassen, da die Änderung den Import und die Vector-API betrifft. Migration und Bereinigung wurden ausschließlich in Testressourcen geprüft.

### Zweckkommentare im Importmodul ergaenzt

Acht Python-Dateien in Ingest und 23 Funktionen mit mehr als fuenf Quellzeilen erhielten Zweckkommentare. Die Python-Syntaxbaeume blieben identisch und **238 Unit-Tests** bestanden. Integrationstests wurden fuer die reine Kommentaraenderung nicht erneut ausgefuehrt.

### Alte Keyword-Experimente entfernt

Keyword-Experimente laufen ueber `Ingest.enrich`. Die zwei alten manuellen Skripte und ihre Verweise wurden entfernt.

Pruefung: **238 Unit-Tests** und git diff --check erfolgreich. Integrationstests wurden fuer die Entfernung der ungenutzten Skripte nicht erneut ausgefuehrt.

### Keyword-Anreicherung separat ausfuehrbar

`Ingest.enrich` verarbeitet vorhandene Chunk-Artefakte mit waehlbaren Ollama-Modellen und eingebauten oder eigenen versionierten Systemprompts. Das Ergebnis enthaelt Keywords, den gemeinsamen Chunktext und Anfrage-, Providerzeit- und Tokenmetriken. Embedding und Speicherung erfolgen erst bei einem gesonderten Import aus `enriched.json`.

Pruefung: **238 Unit-Tests** und **3 Import-Pipeline-Integrationstests** mit Ollama und isoliertem Podman-Stack bestanden. Der erste Integrationsversuch erreichte die gestoppte Podman-Machine nicht. Nach deren Start war der gezielte Lauf erfolgreich. Weitere Integrationstests wurden fuer den auf Ingest begrenzten Umfang nicht erneut ausgefuehrt.

## 2026-11-24

### Alle Podman-Integrations- und Ende-zu-Ende-Tests ausgefuehrt

`python -m pytest -c tests/pytest.ini tests/podman --all -v`: **16 passed, 1 failed in 138.44s**. Alle drei RAG-E2E-Tests bestanden. Im separaten Import3-Test beendete sich der Ollama-Embeddingprozess bei der CUDA-Initialisierung (Exitstatus 0xc0000409). Der isolierte Wiederholungslauf dieses Tests mit `--include-ollama` bestand (**1 passed in 46.94s**). Kein erneuter Gesamtlauf.

Die Unit-Suite war nicht Teil des Auftrags. Die Teststaende nutzten isolierte Podman-Ressourcen.

### PostgreSQL per SQL vom Windows-Host geprueft

Ein temporaerer psycopg-Client erreichte vector_db direkt auf 127.0.0.1:5432. Eine SELECT-Abfrage bestaetigte transaction_read_only=on sowie 11243 Zeilen in vectors. Die Transaktion wurde zurueckgerollt und der temporaere Client anschliessend entfernt. Keine Daten geaendert.

### Windows-Zugriff auf PostgreSQL ueber IPv4 dokumentiert

Host-Aufrufe mit psql verwenden 127.0.0.1:5432. Verteilungssicht und Anleitungen benennen dieselbe Adresse. Die bestehenden Migrations- und Testaufrufe laufen im DB-Container beziehungsweise ueber dessen lokale Verbindung.

Pruefung: TCP zu 127.0.0.1:5432 sofort erfolgreich, Verbindungsversuch zu ::1 nach rund 2 Sekunden abgelehnt. Windows-psql war nicht im PATH. Unit- und Podman-Suite wurden fuer die reine Dokumentationsaenderung nicht erneut ausgefuehrt.

### Windows- und Testaufrufe der lokalen APIs auf IPv4 umgestellt

Die Windows-Aufrufe fuer Vector-API, RAG und Reranker sowie die HTTP-Aufrufe an dynamische Podman-Testports verwenden 127.0.0.1. Die Dokumentation und die Fixture-Erwartungen sind angepasst. Ollama-Adressen und Import3 blieben unveraendert.

Pruefung: Gesamtsuite mit --all **253 passed in 142.28s**, einschliesslich der isolierten Podman- und Ollama-Tests. CLI-Standardadresse, PowerShell-Syntax und git diff --check ebenfalls geprueft.

### Pipeline nutzt IPv4 fuer die lokale Vector-API

Der Standard fuer IMPORT_VECTOR_URL lautet http://127.0.0.1:5500/vectors. Die Ingest-Anleitung dokumentiert die lokal gemessene Wartezeit beim IPv6-Verbindungsversuch ueber localhost. Import3 behaelt seine bisherige Adresse.

Pruefung: **236 Unit-Tests** bestanden, einschliesslich der Standardadresse ohne Umgebungsvariable. Podman-Integration nicht erneut ausgefuehrt, da ihre Testfaelle die Vector-Adresse explizit setzen.

### Fehlerhaften Altimport entfernt

Der fehlerhafte Altimport und seine Verweise wurden entfernt. Der Regressionstest fuer snowflake-arctic-embed-v1 vergleicht die Chunkgrenzen direkt mit dem LangChain-Splitter. Die Versuchskonfiguration bleibt erhalten.

Pruefung: **236 Unit-Tests** und git diff --check erfolgreich. Podman- und Ollama-Integration wurden nicht erneut ausgefuehrt, da die aktiven Importpfade unveraendert blieben.

### Import-Helfer nach Ingest/utils verschoben

Chunking, Keyword-Aufbereitung und Gateway liegen in Ingest/utils. Pipeline, Import3, Tests und Dokumentationslinks verwenden die neuen Modulpfade.

Pruefung: **236 Unit-Tests** und **7 betroffene Podman-Integrationstests** fuer Import, Ollama und RAG bestanden. CLI-Hilfen fuer Import3 als Skript und Modul sowie Pipeline erfolgreich. Weitere Integrationstests wurden fuer die Modulverschiebung nicht erneut ausgefuehrt.

### Pipeline-Anleitung nach Ingest verschoben

Ingest/README.md beschreibt den Dokumentimport, die Beispielkonfigurationen, die Wiederverwendung von Artefakten und die Diensteinstellungen. Das Projekt-README verweist auf die Anleitung.

Pruefung: Lokale Links, der dokumentierte Chunking-Aufruf, die Pipeline-CLI-Hilfe und git diff --check erfolgreich. Unit- und Integrationstests wurden fuer die reine Dokumentationsaenderung nicht erneut ausgefuehrt.

### Neue Set-IDs im isolierten Teststack geprueft

Die drei unveraenderten Experimentdateien importierten early_rome.txt mit echten Ollama-Modellen in test-recursive-1000, snowflake-arctic-embed-v1 und snowflake-arctic-embed-v2. Einzelabruf und Vektorsuche ueber die Vector-API lieferten den Chunk jeweils mit der angefragten Set-ID. Die drei frueheren Kennungen waren im Testvolume leer.

Gezielter Podman-/Ollama-Lauf: **1 passed, 2 deselected in 48.47s**. Der Stack verwendete ein eigenes Testvolume. Bestandsdaten und import3.py blieben unveraendert. Weitere Tests wurden fuer die gezielte Integrationspruefung nicht erneut ausgefuehrt.

### Set-IDs an Experimentnamen angeglichen

Die drei Pipeline-Beispiele verwenden jetzt test-recursive-1000, snowflake-arctic-embed-v1 und snowflake-arctic-embed-v2 als Set-IDs. Die Set-Zuordnung und die Retrieval-Anleitung sind aktualisiert. Bestehende Daten und der Import3-Standard wurden nicht migriert.

Pruefung: Alle drei Konfigurationen geladen und Set-IDs mit den Dateinamen abgeglichen; **11 Pipeline-Unit-Tests** bestanden. Weitere Tests wurden fuer die reine Kennungsaenderung nicht erneut ausgefuehrt.

### Importexperimente umbenannt

Die Konfigurationsdateien und ihre Namensfelder heissen jetzt test-recursive-1000, snowflake-arctic-embed-v2 (Import3) und snowflake-arctic-embed-v1 (LangChain-Standardchunking). Embedding-Set-IDs und Verarbeitungseinstellungen bleiben erhalten. Tests und aktuelle Dokumentation verwenden die neuen Dateinamen.

Pruefung: **236 Unit-Tests** und der gezielte Ollama-/Podman-Kompatibilitaetstest (**1 passed, 1 deselected**) bestanden. Weitere Integrationstests wurden bei der Umbenennung nicht erneut ausgefuehrt.

### Import3-Kompatibilitaet mit echten Ollama-Modellen geprueft

Der neue Vergleichstest importiert early_rome.txt mit import3.py und der Pipeline-Konfiguration import3-compatible.json in getrennte Sets desselben isolierten Podman-Teststacks. Die Keyword-Praefixe aus gemma3:4b waren exakt gleich und die maximale Komponentenabweichung der gespeicherten, normalisierten 1024-dimensionalen snowflake-arctic-embed2-Vektoren war 0.

Gezielter Vergleich: **1 passed, 1 deselected in 41.58s**. Testressourcen wurden ueber die Testfixture bereinigt. Weitere Tests wurden nicht erneut ausgefuehrt, da lediglich der Vergleichstest und die Dokumentation ergaenzt wurden. Bestandsdaten und import3.py blieben unveraendert.

### Import3-Verarbeitung als Pipeline-Versuch

Der Zeichen-Fallback bleibt Standard und kann in der Trennzeichenliste entfallen. Die Beispielkonfiguration import3-compatible.json verwendet die Chunking-, Keyword- und Embedding-Defaults von import3.py mit einem eigenen Embedding-Set. import3.py ist unveraendert.

Pruefung: **236 Unit-Tests** erfolgreich. Ein Vergleich mit simulierten HTTP-Antworten bestaetigt die gleichen Keyword- und Embedding-Anfragen und numerisch uebereinstimmende normalisierte Vektoren. Alle sechs Beispieldateien lieferten dieselben Chunktexte in derselben Reihenfolge. Podman- und Ollama-Integration nicht erneut ausgefuehrt, da sich die Provideradapter und die Speicherung nicht aendern.

### Konfigurierbare Trennzeichen fuer den Import

Die Pipeline akzeptiert eine geordnete Trennzeichenliste und kann bestehende Zwischenartefakte ohne dieses Feld weiterverwenden. Eine Beispielkonfiguration bildet die LangChain-Standardtrennzeichen mit 1000 Zeichen und 100 Zeichen Ueberlappung ab.

Pruefung: **235 Unit-Tests** erfolgreich. Die vollstaendigen Chunkfolgen aller sechs Beispieldateien stimmten mit der damaligen LangChain-Referenzzerlegung ueberein. Podman- und Modellintegration nicht erneut ausgefuehrt, da die Aenderung die lokale Chunkzerlegung und Artefaktpruefung betrifft.

### Gemeinsamer Import nach Kapitel 8.4

`Ingest.pipeline` importiert mit rekursivem Chunking und optionalen Keywords. Der neue Zeichen-Fallback begrenzt ueberlange ungetrennte Passagen. Derselbe Chunktext geht an Ollama und die Vector-API. Versionierte Artefakte erlauben den Einstieg nach Chunking oder Anreicherung. `Ingest.chunk` erzeugt Chunks ohne Dienstzugriff. `archive/import3.py` bleibt erhalten. TS-05 bleibt fuer dokumentweite Freigabe, Altlastenbereinigung und Wiederaufnahme anhand des Laufberichts offen.

Pruefung: **231 Unit-Tests** erfolgreich. Beide Import-Integrationstests mit echten Ollama-Modellen, isoliertem Podman-Teststack und Ruecksuche erfolgreich (**2 passed**). Beide CLI-Hilfen und `git diff --check` erfolgreich. Die uebrigen Integrationstests wurden nicht erneut ausgefuehrt, da die Aenderung die Importpfade betrifft.

## 2026-11-22
### Neue Befunde im Schuldenregister priorisiert

TS-19 und TS-20 erfassen stillen Trefferverlust beim Reranking und den widersprüchlichen Vertrag für fehlenden Chunktext als P1. TS-21 und TS-22 erfassen überlange Chunks und veraltete Angaben in der Bausteinsicht als P2. Bestehende Einträge wurden um die Nachweise zum Wiederholungsimport, die Fehlerzuordnung bei falscher Vektordimension, die fehlende SciPy-Testabhängigkeit, die exakte Referenzsuche für Metrikvergleiche und die zugehörigen Testlücken ergänzt. Die Abbaureihenfolge priorisiert Importintegrität, Trefferverträge und Messkorrektheit.

Grundlage waren die vorangegangenen Prüfungen mit Testdoubles im Speicher und die lesende Chunkgrößenmessung im Beispielkorpus. Für die reine Dokumentationsänderung wurden Register, Verweise und `git diff --check` geprüft. Unit- und Podman-Suiten wurden nicht erneut ausgeführt.

### Gruener gemeinsamer Testlauf nach IDE-Referenzbereinigung

`python -m pytest -c tests/pytest.ini tests --all`: **239 passed in 259.41s (0:04:19)**, Exitcode 0, keine Fehler oder ausgelassenen Tests. Alle 225 Unit-Tests und 14 Integrationstests einschliesslich Import3 mit echten Keywords/Embeddings, RAG, Reranking, Evaluationskette, Migrationen und Vector-Wiederanlauf gemeinsam erfolgreich. Der zuvor durch externen Ollama-CUDA-Absturz fehlgeschlagene Importtest besteht jetzt auch innerhalb des gemeinsamen Laufs. Damit liegt nach der IDE-Referenzbereinigung ein vollstaendig gruener Gesamtnachweis vor; der vorherige Fehlschlag bleibt als historischer Nachweis erhalten.

Isolierte Testressourcen automatisch bereinigt. Keine Code-, Bestandsdaten- oder regulaeren Containeraenderungen. git diff --check erfolgreich.

### IDE-Referenzfehler im gesamten Testbestand bereinigt

Alle 23 Python-Dateien unter tests einschliesslich conftest und Hilfsmodulen mit der IDE-Referenzanalyse geprueft. Sieben weitere Dateien mit Referenzfehlern korrigiert: test_http_errors, test_vector_api_unit, test_chunking, test_rag_components, test_podman_stack_config, test_interact und die Import3-Integration. Statische Paketimporte und vollqualifizierte Patchziele fuer normale Module verwenden; bewusst dynamisch geladene isolierte Testmodule behalten ihre Stubs und werden ueber monkeypatch.setitem in ihrem Modulnamensraum gepatcht. Keine Inspektionen deaktiviert, keine Suppressionen eingefuegt. Testkonzept dokumentiert das Muster.

Abschliessende erneute IDE-Pruefung aller 23 Dateien: keine ERROR-Eintraege. Unit-Suite nach erster Bereinigung: **225 passed in 8.41s**. Vollstaendiger finaler Lauf `python -m pytest -c tests/pytest.ini tests --all`: **238 passed, 1 failed in 276.59s**. Einziger Fehler: externer Ollama-Embeddingprozess in Import3-Integration mit CUDA shared object initialization failed / Exitstatus 0xc0000409 abgestuerzt; kein Import-/Patchziel-Referenzfehler. Gezielte Wiederholung `python -m pytest -c tests/pytest.ini tests/podman/test_import3_integration.py --include-ollama -q`: **1 passed in 43.09s**. Damit alle Tests erfolgreich ausgefuehrt, jedoch kein vollstaendig gruener gemeinsamer Lauf in dieser Pruefung; Fehler und Wiederholung bewusst getrennt dokumentiert. Keine weitere Wiederholung der gesamten Suite nach erfolgreicher gezielter Pruefung.

Isolierte Testressourcen automatisch bereinigt. Keine regulaeren Container-/Datenaenderungen. git diff --check erfolgreich. Historische und schwache Stilhinweise bleiben von den geprueften Referenzfehlern getrennt.

### IDE-Referenzfehler in Importtests beseitigt

Dynamischen importlib-Import in tests/unit/test_import3.py durch statisch aufloesbaren Import von Ingest.import3 ersetzt. Nicht statisch erkannte reexportierte Patchziele verwenden pytest-konforme vollqualifizierte Strings (requests.post, Ingest.import3.get_keywords_ollama). Import3/keywords unterscheiden Paket- und direkte Skriptimporte, sodass Tests ohne temporaere sys.path-Erweiterung auskommen. Keine Inspektion deaktiviert und keine Suppression hinzugefuegt.

Pruefung: IDE-Analyse der Testdatei meldet keine ERROR-Eintraege mehr (zuvor unresolved references an Patchzielen); bestehende schwache Hinweise auf ungenutzte Parameter in einem Testdouble nicht unterdrueckt. `python -m pytest -c tests/pytest.ini tests/unit -q`: **225 passed in 8.17s**. `python Ingest/import3.py --help` und `python -m Ingest.import3 --help` erfolgreich. git diff --check erfolgreich. Keine erneute Podman-/Modellintegration, da ausschliesslich Importaufloesung und Test-Patchziele geaendert; keine Daten-/Containeraktualisierung.

### TS-05 teilweise umgesetzt: Import3 verwendet Path.stem

Chunk-ID- und Logdateistamm in Ingest/import3.py auf Path(file_path).stem umgestellt. Mehrere Punkte bleiben bis auf die letzte Erweiterung erhalten; erweiterungslose Namen bleiben unveraendert. Parametrisierte Tests durchlaufen echtes Chunking fuer rom.band1.txt, rom.band2.txt, rom und rom.txt, pruefen drei gespeicherte Chunk-IDs und den Logdateistamm mit gemockten externen Abhaengigkeiten. Risiko R-02 bleibt akzeptiert. TS-05 bleibt fuer kuerzere Neuimporte, Freigabe, Fehlerabschluss, Resume und Bestandsbereinigung offen. Konzept, Register, Risikoeintrag und README aktualisiert.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit -q`: **225 passed in 8.36s**. `git diff --check` erfolgreich. Keine Integration mit Podman/Ollama erneut ausgefuehrt, da ausschliesslich lokale Dateistamm-Ermittlung geaendert und ueber den echten Importablauf containerfrei geprueft. Keine Imports auf Bestandsdaten, Migrationen oder Containeraktualisierungen ausgefuehrt. Alte IDs mehrteiliger Namen werden nicht automatisch geloescht; vor Wiederholungsimport Altbestand pruefen und Bereinigung planen.

### Dateistamm-Regel und akzeptiertes Kollisionsrisiko dokumentiert

Kapitel 8.4 und TS-05 legen Chunk-IDs als Dateinamen ohne letzte Erweiterung (Path.stem) plus Chunknummer ab 1 fest. Eindeutigkeit des Stamms gilt innerhalb eines Embedding-Sets; keine Versions-/Pfadkomponenten im Chunkschluessel. R-02 akzeptiert Kollisionen etwa zwischen rom.txt und rom.md sowie gleichen Namen aus verschiedenen Verzeichnissen; manuell umbenennen oder getrennte Sets verwenden. Keine technische Kollisionsregistrierung vorgesehen. Abbauplan auf diese Entscheidung angepasst. Codekorrektur, Bestandsbereinigung, kuerzere Neuimporte und Fehlerabschluss bleiben offen.

Pruefung: Dokumentverweise und Konsistenz der ID-Regel kontrolliert; git diff --check erfolgreich. Keine Code-/Daten-/Containeraenderung; Unit-/Integrationstests fuer diese Dokumentationsentscheidung nicht ausgefuehrt.

### Importkonzept auf gemeinsamen Chunktext vereinfacht

Kapitel 8.4 verwendet vorerst denselben chunktext fuer Embedding, Reranking und Antwortkontext. texts aus der Versuchskonfiguration entfernt; Ablauf, Datenvertrag und Baselinebeschreibung angepasst. Original und Anreicherung bleiben als lokale Zwischeninformationen erhalten, ohne getrennte Embedding-/Kontextfelder einzufuehren. Abschnitt 8.4.10 bewahrt Erklaerung, Beispiel und Versuchsfragestellung der spaeteren Trennung, markiert aber ausdruecklich: derzeit nicht implementieren, auch keine Schalter oder Schemavorbereitung.

Pruefung: JSON-Beispiele geparst, texts-Schluessel ausgeschlossen und lokale Kapitelverweise kontrolliert; git diff --check erfolgreich. Keine Code-/Container-/Datenaenderung. Unit- und Integrationstests wegen ausschliesslicher Konzeptaenderung nicht erneut ausgefuehrt.

### Kapitel 8.4: Variantenfaehiges Importkonzept

Neues docs/8-4-importkonzept.md beschreibt gemeinsamen Importablauf, austauschbare Python-Strategien und JSON-Versuchskonfigurationen statt vollstaendiger Importskripte pro Idee. Enthalten sind Schnittstellen-/CLI-Entwuerfe, getrennte Quell-/Anreicherungs-/Embedding-/Kontexttexte, versionierte Zwischenartefakte, explizite Wiederverwendung, Dokument-/Versions-/Laufidentitaet sowie Zielregeln fuer Freigabe, Altlasten, Resume und Metriken. R-01 bleibt unveraendert: keine automatische Set-Konfigurationsregistrierung oder -pruefung. Zielkonzept klar von aktuellem Import3 und noch umzusetzenden TS-05/12/14/17 abgegrenzt; in Bausteinsicht und Schuldenregister verlinkt.

Pruefung: beide JSON-Beispiele geparst, lokale Kapitelverweise und neun nummerierte Unterabschnitte kontrolliert; git diff --check erfolgreich. Keine Code-/Container-/Datenaenderung und kein Schuldenabschluss. Unit-/Integrationstests nicht ausgefuehrt, da ausschliesslich Konzeptdokumentation geaendert. Neue Konzeptdatei gezielt fuer Git vorgemerkt; kein Commit.

### Schuldenregister gegen Code und Testbestand abgeglichen

Alle TS-01 bis TS-18 anhand aktueller Implementierung, Tests, Dockerfiles und Migrationsskripte geprueft; k8s-Verzeichnisse ausgeschlossen. TS-01/02/03/06/07/09 bleiben abgeschlossen, TS-08 jetzt konsistent als abgeschlossen ausgewiesen. R-01 unveraendert akzeptiertes Risiko. TS-05 und TS-10 bis TS-18 bleiben mit praezisiertem Restumfang offen.

Ueberholte Befunde entfernt: Vektoreingangsvalidierung, echte Chunking-Grenz-/Overlaptests, Import3-Integration inklusive Keywords, Parallelitaet/Rollback/DB-Erholung sowie versionierte SQL-Migrationen mit Backup-/Restoretests existieren bereits. TS-11 auf Ausgabevertrag, Providerdimension und Importvektoren begrenzt; TS-15 auf Build-/Modellrevisionen und Fortschreibung vorhandener Migrationen. TS-12 grenzt vorhandene RAG-Adapter von Keyword-/Resolver-/Budget-/Logresten ab. TS-17 benennt konkrete Resttests statt pauschal fehlender Import-/Chunkingabdeckung. tmpfs-Erholungstest nicht als Volume-Persistenznachweis gewertet.

AST-Pruefung bestaetigt weiterhin fehlerhaften GOLDCHUNK in analyze.py: 46 Zeichen, 14 eigenstaendige Textliterale. Importidentitaet/Fehlerabschluss, mehrdeutige Chunkabfragen, Reranker-Health und ungepinnte Builds bleiben im Code offen. Abbauplan auf Restarbeiten umgestellt: TS-14, TS-05, Health, Identitaets-/Vektorvertraege, Adapterreste; Build-Reproduzierbarkeit parallel, Suchplaene/erweiterter Betrieb nach Bedarf. Bereits umgesetzte Infrastruktur nicht erneut eingeplant. Goldvergleich bleibt trotz /evaluate ein noch zu definierender fachlicher Schritt.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit -q`: **221 passed in 8.22s**; `git diff --check` erfolgreich. Keine Produktionscode-/Container-/Datenaenderungen. Podman-, Modell-, Last- und Persistenztests bei dieser Dokumentationspruefung nicht erneut ausgefuehrt; vorhandene Tests gelesen und historische Nachweise getrennt von der aktuellen Codepruefung behandelt.

### Evaluationsendpunkte ausgerollt und live verkettet

RAG-Image mit `python scripts/build_image.py rag-api --tag localhost/rag-api:evaluate-20261122` gebaut, Image-ID `e5c5e1d44286f0107b3442de9934e9e7c7296d6bc67b50abe1783d6e9a6fbf2e`, ebenfalls als localhost/rag-api:local markiert. Container rag-api mit bisheriger Konfiguration (Port 5600:5600, keine zusaetzlichen Umgebungsvariablen) ersetzt. Vorheriger Container bleibt gestoppt als rag-api-before-evaluate erhalten. Quellhash app.py im Container entspricht Workspace: `7a70f9a93405927425f57ec76191e5db49badf85be3b0ef941b486c1e6327ab2`. Datenbank, Vector-API, Reranker und Volumes unveraendert.

Live-Kette gegen localhost:5600: POST /evaluate/retrieve mit Frage "Wer beherrschte das westliche Mittelmeer?", num_results=3, top_k=1 und answer_model=gemma4:e4b; dessen next_request unveraendert an /evaluate/rerank, dessen next_request unveraendert an /evaluate/generate. Alle drei HTTP 200. Retrieval liefert drei Chunks (pg3060-552, pg3061-301, pg3065-1770), 1024-dimensionalen Query-Vektor und Distanzen. Reranking waehlt pg3060-552, Score 2,9705081. Chunk-ID, Text und Distanz entsprechen dem ueber original_index referenzierten Retrievaltreffer. Generierung liefert status ok, nichtleere Antwort, passenden Kontext und Chunk-ID, Modell gemma4:e4b sowie wiederverwendbare request identisch zur vorherigen next_request.

Laufzeiten: Embedding 0,09257 s, Retrieval 0,04543 s, Retrieve gesamt 0,13802 s, Rerank 0,11598 s, Generate-Aufruf 17,89520 s. Ollama-Generierungsdauer 17,89191 s, Ladezeit 17,23282 s, 136 Prompt- und 23 Antworttoken. Zeitfelder automatisch auf endliche nichtnegative Werte geprueft, Score und Generierungsmetriken ebenfalls validiert. Antwort: "Die vereinigte Macht der Italiker und Phoeniker behauptete die westliche Haelfte des Mittelmeeres."

Keine Schreibzugriffe auf Datenbank oder Exportdateien fuer die Live-Kette. Vorheriger Gesamttestnachweis (235 bestanden) bleibt erhalten; keine Codeaenderung oder erneute Gesamtsuite beim reinen Ausrollen.

### Schrittweise Evaluation ueber drei RAG-Endpunkte

Die extern gelesene historische rag-configmap.yaml aus dem knowledge-experimental-ki/rag-setup dient als fachliche Referenz fuer /evaluate/retrieve, /evaluate/rerank und /evaluate/generate. Implementierung verwendet aktuelle RAG-Providerfunktionen, Chunkfelder und Problem Details statt historischer SQL-/LangChain-Verarbeitung. Retrieve und Rerank liefern next_request mit Frage, Ergebnissen und Folgeparametern, direkt als Eingabe fuer den naechsten Schritt. Generate liefert eine wiederverwendbare request-Eingabe. Trefferidentitaet und Metadaten/Distanzen bleiben erhalten; Reranking ergaenzt Score und Index. Modelle, Laufzeiten und verfuegbare Provider-Metriken werden ausgegeben; fehlende Metriken null. Retrieve kann gespeicherte Vektoren verwenden, Generate eigene System-/Userpromptvorlagen. Kein serverseitiger Sitzungszustand oder impliziter Folgeaufruf. Goldvergleich und aggregierte Qualitaetsmessung bleiben spaetere Schritte.

Pruefung: Unit-Suite **221 passed in 8.08s**. Abschliessend `python -m pytest -c tests/pytest.ini tests --all`: **235 passed in 255.85s (0:04:15)**, Exitcode 0, keine ausgelassenen Tests. Vertragstests pruefen Verkettbarkeit und Isolation der Schritte, erhaltene Chunk-ID/Distanz/Score, gespeicherte Vektoren, leere Eingaben und Eingangs-/Promptvalidierung. Neue isolierte Integration durchlaeuft Retrieve/Rerank/Generate mit echtem Testchunk, Reranker und Antwortmodell; Testchunk und isolierte Ressourcen anschliessend entfernt. Vorhandene Datenbestaende und regulaere Container unveraendert. `git diff --check` erfolgreich.

README mit Vertragsbeschreibung und PowerShell-Beispiel, Baustein-/Laufzeitsicht, Architekturentscheidung, Fehler- und Testkonzept aktualisiert. Keine Gold-Antworten bewertet und keine regulaeren Images/Container aktualisiert; fuer Live-Nutzung RAG-Image neu bauen und Container ersetzen.

### Neue RAG-Laufzeiten ausgerollt und live geprueft

`python scripts/build_image.py rag-api --tag localhost/rag-api:timings-20261122` erfolgreich; Image-ID `32b7fe95e32f675c5b1a35beb0275a37587d69e8b5023b4f7645d95c37c0e45f`, auch localhost/rag-api:local. Container rag-api mit unveraenderter Startkonfiguration (Port 5600:5600, keine zusaetzlichen Umgebungsvariablen) ersetzt. Vorheriger Container bleibt gestoppt als rag-api-before-timings erhalten. Quellhash app.py im Container entspricht Workspace: `d9249f9836bb8afcfbffbcd594c9f0c7230c20262dd700edf1d3aabecbe0399b`. Datenbank, Vector-API, Reranker und Volumes unveraendert.

Live-CLI ueber interact.main mit Argumenten `--query "Wer beherrschte das westliche Mittelmeer?" --num_results 3 --top_k 0` und anschliessend `--top_k 1`: beide HTTP 200, status ok, Exitcode 0, Modell gemma4:e4b, drei Retrieval-/Exportpassagen. Ohne Reranking: Embedding 0,14 s, Retrieval 0,03 s, Pipeline 14,09 s, Generierung 13,92 s. Mit Reranking: Embedding 2,74 s, Retrieval 0,03 s, Reranking 3,94 s, Pipeline 12,56 s, Generierung 5,85 s; ein ausgewaehlter Kontexttreffer pg3060-552.

Automatisch geprueft: neue API-Zeitfelder endlich und nichtnegativ; Pipelinezeit mindestens Summe der gemessenen Teilzeiten einschliesslich Reranking; generation_duration identisch zum kompatiblen total_duration-Alias. CLI-Ausgabe mit Sekunden und zwei Nachkommastellen sowie getrennten Abschnitten bestaetigt. Bestehende search_results.json bytegetreu wiederhergestellt. Keine Datenbankschreibpruefung. Vorheriger Gesamtnachweis (216 bestanden) bleibt gueltig; keine erneute Gesamtsuite beim reinen Ausrollen ohne Codeaenderung.

### Embedding-, Retrieval- und Pipeline-Laufzeiten ergaenzt

RAG-API liefert timings.embedding_duration, timings.retrieval_duration und timings.pipeline_duration in ungerundeten Sekunden mit monotoner Uhr. Messbeginn am Eintritt in process_request nach Eingangsvalidierung; Pipelineende unmittelbar vor JSON-Antwortaufbau. Enthalten sind Aufloesung, Provideraufrufe, Validierung/Normalisierung, Retries, optionales Reranking und Generierung; Antwortserialisierung, Clienttransport und CLI-Export nicht enthalten. no_context enthaelt ebenfalls timings, metrics bleibt null; Fehlerantworten liefern keine Teillaufzeiten.

Ollamas bisherige total_duration heisst nun metrics.generation_duration; metrics.total_duration bleibt kompatibler Alias. CLI benennt den Wert Generierungsdauer und zeigt zusaetzlich Embedding-/Retrieval-Laufzeiten im Retrievalabschnitt sowie RAG-Pipeline-Gesamtdauer. Einheitlich Sekunden mit zwei Nachkommastellen. Fehlende Felder aelterer APIs werden als nicht verfuegbar angezeigt. README, Bausteinsicht, Laufzeitsicht und Testkonzept aktualisiert.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit -q`: **203 passed in 8.05s**. Abschliessend `python -m pytest -c tests/pytest.ini tests --all`: **216 passed in 260.42s (0:04:20)**, Exitcode 0, keine ausgelassenen Tests. Kontrollierte Uhr prueft exakte Messgrenzen mit/ohne Reranking und no_context vor/nach Reranking; CLI-Test prueft Rundung und Bezeichnungen. Echte RAG-Integration prueft neue Zeitfelder und kompatiblen Generierungsalias. Isolierte Testressourcen automatisch bereinigt; regulaere Container und Daten nicht geaendert. `git diff --check` erfolgreich. Fuer Live-Nutzung der neuen Servermessungen RAG-Image neu bauen und Container ersetzen.

### Gruppierte CLI-Ausgabe am laufenden System geprueft

Live-Aufrufe: `python interact.py --query "Wer beherrschte das westliche Mittelmeer?" --num_results 3 --top_k 0` und derselbe Aufruf mit `--top_k 1`. Beide erfolgreich (Exitcode 0), Antwortmodell gemma4:e4b, je drei Retrieval- und Exportpassagen. Ohne Reranking: Abschnitt meldet Deaktiviert; Generierungs-Gesamtdauer 13,53 s, Modell-Ladezeit 10,18 s, Prompt-Verarbeitung 0,40 s, Antwortgenerierung 2,94 s. Mit Reranking: cross-encoder/ms-marco-MiniLM-L6-v2, 0,28 s, ein ausgewaehlter Chunk pg3060-552; Generierungs-Gesamtdauer 0,86 s, Modell-Ladezeit 0,01 s, Prompt-Verarbeitung 0,09 s, Antwortgenerierung 0,25 s.

Abschnitte Retrieval, Reranking und Antwortgenerierung sowie Leerzeilen und Sekundenformat mit zwei Nachkommastellen in beiden echten CLI-Ausgaben bestaetigt. Tokenzahlen und Antwort-Rate ausgegeben. Die Gesamtdauer stammt aus den Generierungsmetriken und umfasst nicht die gesamte RAG-Pipeline. Bestehende search_results.json nach den Tests bytegetreu wiederhergestellt. Keine Datenbank-Schreibpruefung, Code- oder Containeraenderung; vorheriger CLI-Unit-Nachweis bleibt erhalten, Gesamtsuite nicht erneut ausgefuehrt.

### CLI-Ausgabe nach Verarbeitungsschritten gruppiert

interact.py trennt Retrieval, Reranking und Antwortgenerierung durch Leerzeilen. Treffer/Export, Rerankermodell/ausgewaehlte Chunks sowie Antwort/Generierungsmetriken stehen jeweils im passenden Abschnitt. Saemtliche ausgegebenen Laufzeiten verwenden Sekunden mit zwei Nachkommastellen (auch Modell-Ladezeit); fehlende Werte bleiben nicht verfuegbar. Tokenzahlen bleiben unveraendert, Antwort-Rate mit zwei Nachkommastellen. Ausgelassene Schritte und no_context werden explizit angezeigt. README aktualisiert.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit/test_interact.py -q`: **31 passed in 0.19s**. Ausgabepruefung sichert Abschnittsreihenfolge, Leerzeilen, Rundung, Einheiten und fehlende Messwerte. `git diff --check` erfolgreich. Keine Podman-/Modelltests oder erneute Gesamtsuite fuer die reine CLI-Darstellung; keine Containeraktualisierung erforderlich.

### Antwortmodellstandard im laufenden RAG-System aktualisiert

RAG-Image mit `python scripts/build_image.py rag-api --tag localhost/rag-api:gemma4-20261122` neu gebaut, Image-ID `68d7c0495b2cdca8fd6d2b0c762e974154a795594841adc09ee2f58c91aae4ac`; ebenfalls als localhost/rag-api:local markiert. Container rag-api mit unveraenderter Startkonfiguration (Port 5600:5600, keine weiteren Umgebungsvariablen) ersetzt. Bisheriger Container bleibt gestoppt als rag-api-before-gemma4 erhalten. Datenbank, Vector-API, Reranker und Volumes nicht ersetzt.

Laufender API-Standard gemma4:e4b bestaetigt. SHA256 von app.py (`97ba723df545d40630168e525c64a4aa7e5a121838d150772caff636e402a7d1`) und embedding_config.py (`ceb0eb9a9b74617537284471a2589a5f3a5988b431f32feb2850895b8515c9f1`) stimmen mit dem Workspace ueberein.

CLI-Livepruefung ueber interact.main mit Argumenten `--query "Wer beherrschte das westliche Mittelmeer?" --num_results 3 --top_k 1`: ohne Modelloption wird nachweislich answer_model=gemma4:e4b an die laufende RAG-API gesendet; mit `--answer-model phi3:mini` nachweislich phi3:mini. Beide Laeufe Exitcode 0, HTTP 200, status ok, Antwort und Generierungsmetriken. Reranking mit cross-encoder/ms-marco-MiniLM-L6-v2 erfolgreich: drei Retrievaltreffer, ein ausgewaehlter Kontexttreffer (pg3060-552), Export jeweils drei Passagen. Rerankingdauer rund 0,0121 s beziehungsweise 0,2740 s. Vorhandene search_results.json nach den Tests bytegetreu wiederhergestellt. Keine Datenbankschreibtests auf regulaeren Daten.

Vorheriger Unit-Nachweis (197 bestanden) bleibt erhalten; reine Bereitstellung ohne Codeaenderung, deshalb keine erneute Gesamtsuite. Neuer Default und explizite Modellwahl sind jetzt im laufenden System geprueft.

### Gemeinsames Antwortmodell gemma4:e4b

CLI und RAG-API lesen den gemeinsamen Antwortmodellstandard aus rag/embedding_config.py: ohne Konfiguration gemma4:e4b, mit ANSWER_MODEL der konfigurierte Wert. Die vorhandene CLI-Option --answer-model und das API-Feld answer_model ueberschreiben diesen Standard pro Anfrage. Ungueltige Modellangaben ergeben weiterhin frueh HTTP 400 beziehungsweise CLI-Exitcode 2. Dokumentation und CLI-Beispiel aktualisiert; E2E-Tests behalten ihre explizite Modellwahl phi3:mini.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit -q`: **197 passed in 9.83s**. Tests sichern Standard, Umgebungsueberschreibung, CLI-Weitergabe, explizite Modellwahl und API-Eingangsvalidierung ab. `git diff --check` erfolgreich. Keine erneuten Modell-/Podman-Integrationstests fuer diese reine Standardkonfigurationsaenderung; keine laufenden Container ersetzt. Fuer den neuen serverseitigen Default muss das RAG-Image neu gebaut und der Container neu erstellt werden.

### TS-09: RAG-Image ausgerollt und CLI am laufenden System geprueft

`python scripts/build_image.py rag-api --tag localhost/rag-api:ts09-20261122` erfolgreich. Image-ID `5b8f07e93e665b01d2a2639d94e987e7f6bf89ac4124bed44740ee5b20079d4b`, ebenfalls als `localhost/rag-api:local` markiert. Laufenden Container `rag-api` mit bisheriger Konfiguration (Port 5600:5600, eigenstaendiges Netzwerk, keine zusaetzlichen Umgebungsvariablen) ersetzt. Vorheriger Container bleibt gestoppt als `rag-api-before-ts09` fuer einen Rueckweg erhalten. Datenbank, Vector-API, Reranker und Volumes unveraendert.

Quellhash von rag/app.py im Container entspricht dem Workspace: `90ae159e67d8e145cec9d0cd418bbf8c6a96d1d80fcdc2c88202a1552364ae25`. Ollama aus dem Container unter `http://172.24.64.1:11434` aufgeloest; Reranker-Health ueber host.containers.internal:5000 erfolgreich (HTTP 200).

Live-Pruefung: `python interact.py --query "Wer beherrschte das westliche Mittelmeer?" --num_results 3 --top_k 0` und derselbe Aufruf mit `--top_k 1`: beide Exitcode 0, generierte Antwort und Metriken, je drei urspruengliche Exportpassagen. Ohne Reranking drei ausgewaehlte Chunks; mit Reranking genau ein ausgewaehlter Chunk (`pg3060-552`), Modell `cross-encoder/ms-marco-MiniLM-L6-v2`, Rerankingdauer 0,01765 s. Beide `/process`-Aufrufe HTTP 200; Rerankerlog bestaetigt POST /rerank HTTP 200 mit drei Dokumenten. Bestehende search_results.json nach den Pruefungen bytegetreu wiederhergestellt. Keine Datenbank-Schreibpruefungen auf regulaeren Daten.

Vorheriger vollstaendiger Testnachweis (204 bestanden) bleibt gueltig; bei diesem reinen Ausrollen keine Codeaenderungen und keine erneute Gesamtsuite. CLI und Reranking nutzen jetzt die neue Logik im laufenden System.

### TS-09: RAG-Orchestrierung zentralisiert und CLI umgestellt

`interact.py` nutzt ausschliesslich `POST /process`; lokale Argumentpruefung, Anzeige und JSON-Export bleiben erhalten. Die API unterstuetzt optionales Reranking (top_k, reranker), Antwortmodellwahl (answer_model), urspruengliche und ausgewaehlte Treffer sowie Rerankinglaufzeit. API-Default bleibt ohne Reranking; CLI sendet top_k=6 explizit. Gemeinsamer Antwortmodellstandard ist phi3:mini; bisheriger CLI-Standard gemma4:e4b kann explizit gewaehlt werden. Fortschrittsmeldungen und Export bei spaeteren Providerfehlern entfallen wie beauftragt.

Analyse verwendet Providerfunktionen und Prompt aus rag/app.py. RAG-Transport kapselt sichere Fehler, konfigurierbare Verbindungs-/Lesezeitlimits, Restbudget und Request-ID-Weitergabe. Maximal ein Retry mit Zufallswartezeit fuer Transportfehler bei Embedding, Retrieval und Reranking; Generierung und Writes nie automatisch wiederholen. Kein harter Abbruch blockierender Socket-Aufrufe; Budgetpruefung vor/nach Aufrufen. Import3 hat jetzt konfigurierte Verbindungs-/Lesezeitlimits. TS-09 im Register abgeschlossen; gesonderte Importabschluss-, Provider- und historische Variantenaufgaben bleiben ihren Registereintraegen zugeordnet.

Pruefung auf finalem Stand: `python -m pytest -c tests/pytest.ini tests --all`: **204 passed in 250.73s (0:04:10)**, Exitcode 0, keine ausgelassenen Tests. Enthalten: 191 Unit-Tests und 13 isolierte Integrationstests einschliesslich echter RAG-Verarbeitung mit und ohne Reranking sowie verz?gertem DB-Start. Unit-Suite separat: **191 passed in 7.76s**. Vertragstests pruefen CLI-Delegation, Modellwahl, Ergebnisidentitaet, leeres Reranking, ungueltige Providerantworten und Retry-/Budgetgrenzen. Der vorherige Gesamtlauf (192 passed, 2 failed) verwendete noch alte Importtest-Erwartungen ohne die ergaenzten Timeouts; diese Erwartungen korrigiert und finalen Gesamtlauf erfolgreich wiederholt. Testressourcen automatisch bereinigt, regulaere Volumes unveraendert.

README, Baustein-/Laufzeitsicht, Architekturentscheidung, Fehler- und Testkonzept aktualisiert. Keine regulaeren Container im Rahmen dieses Umbaus ersetzt; das RAG-Image muss fuer die neue CLI vor Verwendung neu gebaut und der RAG-Container neu erstellt werden.

### TS-07: Initialisierung, Readiness und Datenbankerholung

Vector-API um `/health/live` (Prozesspruefung ohne Datenbankzugriff) und `/health/ready` (Schema-Pruefung; 503 Problem Details bei Nichtbereitschaft) ergaenzt. Poolinitialisierung bleibt bedarfsgesteuert und wiederholbar; parallele Anfragen warten nicht auf den Initialisierungslock. Verbindungsaufbau, Statements und Lock-Wartezeit sind jeweils auf drei Sekunden begrenzt. Initialisierungswarnungen enthalten keine rohen DB-Fehlertexte. Kein gemeinsames Request-Gesamtbudget und keine automatischen Schreib-Retries.

Pruefung: `python -m pytest -c tests/pytest.ini tests/unit -q`: **174 passed in 7.92s**. `python -m pytest -c tests/pytest.ini tests/podman/test_vector_api.py -q`: **4 passed in 98.60s**. Neuer isolierter Test startet API vor PostgreSQL, prueft Liveness und 503-Readiness, startet die Datenbank und prueft selbststaendige Bereitschaft; danach Datenbank-Stopp und Wiederanlauf mit erneuter Erholung. API-ID unveraendert, RestartCount 0. Eigener Test-Pod mit tmpfs-Datenbank automatisch entfernt; keine regulaeren Volumes angefasst. Erster Testversuch scheiterte an Portermittlung vor Containerstart (3 passed, 1 failed); Reihenfolge korrigiert und obigen Lauf erfolgreich wiederholt.

TS-07 abgeschlossen; README, Bausteinsicht, Fehlerkonzept, Testkonzept und Schuldenregister aktualisiert. Optionale RAG-/Reranker-/Ollama-Tests und gemeinsamer Gesamtlauf nicht erneut ausgefuehrt, da nur Vector-Lebenszyklus betroffen. Kein Ausrollen der TS-07-Aenderung in regulaere Container im Rahmen dieser Aufgabe.

### Gemeinsamer vollstaendiger Testlauf erfolgreich

`python -m pytest -c tests/pytest.ini tests --all`: **182 passed in 229.61s (0:03:49)**, Exitcode 0; keine Fehler oder uebersprungenen Tests. Der gemeinsame Lauf bestaetigt die korrigierte pytest-Konfiguration mit importlib und Helper-Suchpfaden sowie das Zusammenspiel der 171 Unit-Tests und elf Integrationstests in einer Sitzung. Alle optionalen Gruppen (RAG, Reranker, Ollama einschliesslich Ingestion und Ende-zu-Ende-Antwortgenerierung) sowie TS-06 enthalten. Ausfuehrung mit genehmigtem Podman-Zugriff ausserhalb der Sandbox; isolierte Testressourcen automatisch bereinigt. Die zuvor noch ausstehende gemeinsame Ausfuehrungspruefung ist damit abgeschlossen. Keine weiteren Code- oder Containeraenderungen erforderlich.

### Optionale Integration und TS-06 im laufenden System

Alle optionalen Tests ausgefuehrt: `python -m pytest -c tests/pytest.ini tests/podman --all -q`: **11 passed** in 224,12 s, ohne uebersprungene Tests. Enthalten sind RAG, echte Ingestion/Keywords, Ollama-Embeddings, Ende-zu-Ende-Antwortgenerierung, Reranker und TS-06. Isolierte Testressourcen anschliessend automatisch entfernt.

Der zunaechst versuchte gemeinsame Aufruf `tests --all` scheiterte beim Einsammeln an gleichnamigen Testmodulen. `tests/pytest.ini` verwendet jetzt importlib und explizite Suchpfade fuer vorhandene Helper-Imports. Anschliessend alle **182 Tests erfolgreich eingesammelt**, **171 Unit-Tests bestanden** in 7,50 s. Vollstaendiger gemeinsamer Ausfuehrungslauf nach der Konfigurationskorrektur nicht wiederholt; Unit- und Integrationstests wurden separat erfolgreich ausgefuehrt.

Laufende Vector-API enthielt zuvor weder atomare Upserts noch ThreadedConnectionPool. Neues Image `localhost/vectorapi:ts06-20261122` gebaut (ID `4d6774060f5e`), auch als `localhost/vectorapi:local` markiert und Container `vector-api` mit bisheriger Pod-/DB-Konfiguration neu erstellt. Alter Container bleibt gestoppt als `vector-api-before-ts06` erhalten. Datenbank, Volumes, RAG-API und Reranker nicht ersetzt. Quellhash von Vector/app.py im neuen Container entspricht dem Workspace (`012a94aca8ec95e22731cbf8650cd1838866bbdce927e1f7aabe10b6cbe031b0`). ThreadedConnectionPool und ON CONFLICT bestaetigt; GET /chunks innerhalb des Containers und ueber localhost:5500 erfolgreich (HTTP 200; 10378 Chunks). Keine Schreibpruefung auf regulaeren Daten vorgenommen.

### TS-06: Podman-Abnahme erfolgreich

Exitcode 125 auf fehlenden Sandbox-Zugriff auf Podmans SSH-Identitaet unter dem Benutzerprofil zurueckgefuehrt (`podman info`: Access is denied). Isolierte Tests mit genehmigter Ausfuehrung ausserhalb der Sandbox erfolgreich; keine Aenderung an Dockerfiles, Schluesseln oder Dateirechten erforderlich. README um die Diagnose ergaenzt.

Pruefung: `python -m pytest -c tests/pytest.ini tests/podman -q`: **4 passed, 6 skipped** in 79,92 s. Anschliessend `python -m pytest -c tests/pytest.ini tests/podman/test_vector_api.py -q`: **3 passed** in 64,50 s, einschliesslich neuem echtem SQL-Fehlerpfad: Rollback einer vorherigen Einfuegung, dieselbe Verbindung wiederverwendbar und im Idle-Zustand, danach erfolgreicher API-Request. Parallele Upserts auf einen neuen Schluessel und stabile IDs bestanden. Testressourcen automatisch bereinigt; regulaere Volumes unveraendert. TS-06 abgeschlossen. Optionale RAG-, Reranker- und Ollama-Gruppen nicht aktiviert, da nicht betroffen; Unit-Tests nicht erneut ausgefuehrt, da nur Integrationstest und Dokumentation geaendert.

### TS-06: atomare Upserts und Transaktionsbereinigung

Vector-API auf ThreadedConnectionPool und INSERT ON CONFLICT DO UPDATE umgestellt. Zentraler Transaktionskontext behandelt Commit, Rollback, defekte Verbindungen und Poolr?ckgabefehler. Unit-Tests erg?nzt; 171 Unit-Tests bestanden. Podman-Suite versucht: vier Setupfehler beim isolierten Image-Build (Exitcode 125), sechs optionale Tests ?bersprungen. Parallelit?tspr?fung daher noch nicht abgenommen; optionale RAG-, Reranker- und Ollama-Tests nicht aktiviert, da nicht betroffen.

### Gemeinsame GPU-Nutzung untersucht; stabile Aufteilung vorgeschlagen

Reranker-Startlog bestätigt cuda:0; Ollama-Logs bestätigen GPU-Offloading auf dieselbe RTX 4060 mit 8 GB. Hostmessung: rund 2454 MiB GPU-Belegung, pro Prozess unter Windows/WDDM keine verlässliche Speicherzuordnung verfügbar. Der frühere lange Batch und Ollamas CUDA-Initialisierungsfehler sind belegt, ihre Kausalität durch GPU-Konkurrenz jedoch nicht. Separate Torch-GPU-Abfragen beschreiben nicht den damaligen Speicherzustand des aktiven Rerankermodells.

Isolierter CPU-Prozess mit gecachten MiniLM-L6-Gewichten, vier Torch-Threads und Batchgröße 8 bewertete 100 aus vorhandenen Exportpassagen wiederholte Beispiele in 2,444 Sekunden; Modellladen 0,238 Sekunden. Der Dienst blieb unverändert auf GPU. Dies ist kein identischer A/B-Vergleich zum früheren 100-Treffer-Lauf. Die Messwerte wurden erfolgreich ausgegeben; die äußere Diagnoseausgabe endete danach beim Ausgeben von Unicode-Ladefortschritt mit einem Windows-Encodingfehler.

Vorschlag, noch nicht ausgerollt: Reranker explizit auf CPU (CrossEncoder device=cpu), Batchgröße 8 und zunächst vier Torch-Threads; Ollama allein auf GPU mit OLLAMA_NUM_PARALLEL=1 und OLLAMA_MAX_LOADED_MODELS=1. Letzteres kann häufigere Modellwechsel zwischen Embedding und Generierung verursachen. Kontext zunächst explizit 4096, bei größeren Retrievalkontexten Tokenbudget prüfen statt still kürzen. Zusätzlich begrenztes Warten auf MODEL_LOCK und getrennte Healthzustände wie zuvor vorgeschlagen. Neue Reranker-Optionen benötigen explizite Codeverdrahtung, keine bloß gesetzten ungenutzten Umgebungsvariablen. Quellen: [Ollama-Konfiguration](https://github.com/ollama/ollama/blob/main/envconfig/config.go), [CrossEncoder](https://sbert.net/docs/package_reference/cross_encoder/model.html). Keine produktive Konfiguration verändert.

### Ollama-Embeddingfehler eingegrenzt und CLI-Meldung ergänzt

Ollama-Log vom 22.11.2026, 10:34:32: Embedding-Runner nach CUDA-Fehler „shared object initialization failed“ mit Status 0xc0000409 beendet; /api/embeddings antwortete mit HTTP 500. Erneute Diagnoseanfrage erhielt HTTP 200 und ein Embedding, ohne Dienstneustart. Ein Zusammenhang mit der früheren langen Reranker-Inferenz oder GPU-Speicherkonkurrenz ist damit nicht bewiesen.

interact.py zeigt nun neben RFC-9457-Problemfeldern auch Ollamas textuelles JSON-error-Feld, falls keine title/detail-Meldung vorliegt. Keine rohen HTML- oder nichttextuellen Fehlerbodys. 36 CLI-Unit-Tests bestanden; kein erneuter Podman-Lauf erforderlich, da ausschließlich lokale CLI-Fehlerdarstellung geändert wurde. Keine GPU-/Modellkonfiguration verändert.


### Architektur- und Verhaltensbeschreibungen abgeglichen

README und docs mit dem aktuellen API-/CLI-Code zu TS-03 und TS-08 abgeglichen: Validierung, leerer Kontext, robuste Metriken, Poolinitialisierung und Fehlerstatus korrigiert. Das Sequenzdiagramm enthält den no_context-Pfad. Implementierte Verträge sind von offenen Budgets, Retries, Adapterklassifikation und Readiness abgegrenzt. Keine Tests erneut ausgeführt (nur Dokumentation); Format- und lokale Linkprüfung erfolgreich.


### Dokumentationsverweise bereinigt

Lokale Dateilinks und Abschnittsanker in README, docs und Changelog geprueft; Verweise auf das ehemalige kombinierte Kapitel 11 und den verschobenen TS-08-Ausrollnachweis korrigiert. Verweise auf historische Pruefergebnisse zeigen auf das Changelog. Datumsgruppen stehen absteigend; explizit datierte Detailnachweise wurden aus dem undatierten Bereich einsortiert. Beschaedigten Umlaut in der README korrigiert. Keine Code-Tests erforderlich (nur Dokumentation).


### Deutsche CLI-Validierung

Validierungsfehler in `interact.py` werden auf Deutsch ausgegeben: fehlende Pflichtparameter und Werte, unbekannte Optionen, ungültige Ganzzahlen und Wertebereiche. Die Metrikmeldung nennt den Eingabewert und die erlaubten Werte `cosine` und `euclidean`; `L2` wird nicht akzeptiert. Parameterabkürzungen wurden deaktiviert. Fehlerhafte Aufrufe enden vor Dienstzugriffen mit Exitcode 2.

### Gemeinsames RAG-Modul ausgerollt

Die regulären API-Container wurden mit neu gebauten Images einschließlich `rag_common/rag_results.py` aktualisiert. Modulimport, API-Verträge, leerer Kontext, Reranker-Inferenz und RAG-Generierung wurden erfolgreich geprüft. Datenbestand: weiterhin 10.378 Zeilen. Ausführliche historische Nachweise folgen in diesem Changelog.

### CLI-Fehlerbehandlung und TS-08 vereinheitlicht

CLI und RAG-API teilen Retrievalvalidierung und Metrikaufbereitung aus `rag_common/rag_results.py`. Die CLI zeigt verständliche Problem-Details-Meldungen, verwendet Fehler-Exitcodes und HTTP-Zeitlimits und bricht bei Exportfehlern ab. Leerer Kontext beendet den Lauf ohne Reranking oder Generierung; ungültige Metriken verhindern die vorhandene Antwort nicht mehr.

### TS-08 implementiert und ausgerollt

Retrievalantworten werden validiert; verletzte Antwortverträge liefern HTTP 502 Problem Details. Leerer Kontext liefert `no_context` ohne Generierung und mit `metrics: null`. Ungültige oder fehlende Einzelmetriken werden null; bei fehlender oder nullwertiger Dauer wird keine Antwortgeschwindigkeit berechnet.

TS-08 wurde auf die regulären API-Container ausgerollt. API-Verträge, leeres Retrieval, Reranker-Inferenz und vollständige RAG-Generierung wurden erfolgreich geprüft. Datenbestand unverändert: 10.378 Zeilen. Nachweise und Rückwegcontainer stehen in Kapitel 8.3.

### pytest-Cache- und Tempverzeichnisse abgesichert

Die gemeinsame pytest-Konfiguration schützt auch Aufrufe aus `tests`, `tests/unit` und `tests/podman`. Ein ausdrücklich aktivierter Cache-Provider wird selbst bei überschriebenen Optionen in den externen Tempbereich umgeleitet. Projektinterne Tempbasispfade werden zurückgewiesen; eingeschränkt zugängliche pytest-Artefakte wurden entfernt.

Podman-Integration unter der geänderten pytest-Konfiguration: 6 Tests bestanden, 3 optionale Ollama-Tests übersprungen. Die anschließende Projektprüfung fand keine Cache-/Tempverzeichnisse oder Verzeichnisse mit abgeschalteter ACL-Vererbung; Prüfumfang im Testkonzept.

### Historische Nachweise aus docs

#### Quelle: `docs/11-2-technische-schulden.md`

Ausrollnachweis gemeinsames RAG-Modul (22.11.2026, TS-08/TS-09): Alle drei regulären API-Images einschließlich rag_common/rag_results.py neu gebaut und laufende API-Container aktualisiert. Modulimport, aktuelle Image-IDs und Konfigurationserhalt geprüft. RFC-9457-Verträge, leeres Retrieval (no_context), Reranker-Inferenz und vollständige RAG-Generierung bestanden. Datenbank/Volume erhalten, weiterhin 10.378 Datensätze. Vorgängercontainer bleiben gestoppt mit Suffix -before-shared-module-20261122 als Rückweg erhalten. Ausführlicher Nachweis in Kapitel 8.3.

#### Quelle: `docs/11-2-technische-schulden.md`

CLI-Fortschreibung (22.11.2026, TS-08/TS-09/TS-12): interact.py verwendet dieselbe Retrievalvalidierung und Metrikaufbereitung wie die RAG-API (rag_common/rag_results.py). Verständliche Problemantworten, Fehler-Exitcodes und getrennte HTTP-Zeitlimits sind im CLI umgesetzt; leere Kontexte lösen keine Generierung aus. 146 Unit-Tests bestanden. TS-09/TS-12 bleiben für die übrige Verarbeitung, Konfiguration und Provideradapter offen. Details und Grenzen im Error-Handling-Konzept und README.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Ausrollen und Betriebsprüfung (22.11.2026):** Alle drei regulären API-Images neu gebaut und die laufenden API-Container mit ihren bisherigen Startparametern ersetzt. Aktuelle Image-IDs sowie Erhalt von Ports, Pod-Zuordnung, Startkonfiguration, Umgebungsvariablen (außer HOSTNAME), GPU-Geräten und Mounts verifiziert. RFC-9457-Antworten aller APIs, Reranker-Health/Inferenz und vollständige RAG-Generierung mit zwei Quellchunks erfolgreich geprüft. Eine RAG-Anfrage mit zufälliger unbenutzter Set-ID lieferte HTTP 200 mit `status: no_context`, leeren Chunks und `metrics: null`, ohne Bestandsdaten zu verändern. Datenbankcontainer und Volume `pgvector-data` blieben erhalten; SQL- und API-Zählung ergaben weiterhin 10.378 Zeilen. Vorgängercontainer bleiben gestoppt mit Suffix `-before-ts08-20261122` als Rückweg erhalten. Details: [TS-08-Ausrollnachweis](#ts-08-implementiert-und-ausgerollt).

#### Quelle: `docs/8-1-testkonzept.md`

Deutsche CLI-Validierung (22.11.2026): 33 CLI-Tests bestanden, einschließlich zehn zusätzlicher Fälle für fehlende query, fehlende Werte aller Textoptionen, ungültige Metrik/Ganzzahlen und unbekannte Argumente. Die bereits vorhandenen Tests prüfen Wertebereiche und leere Texte für die übrigen Parameter. Alle Fehler werden vor HTTP-Zugriff mit Exitcode 2 ausgegeben. Podman-Tests nicht erneut ausgeführt, da nur lokale Argumentvalidierung geändert wurde.

#### Quelle: `docs/8-1-testkonzept.md`

CLI-Validierung (22.11.2026): 23 Tests in tests/unit/test_interact.py bestanden, einschließlich sechs Regressionstests für konkrete Parameterfehlermeldungen vor HTTP-Zugriff. Der direkte Aufruf mit --metric L2 nennt L2 sowie cosine/euclidean und endet mit Exitcode 2. Podman-Integration nicht wiederholt, da ausschließlich CLI-Argumentvalidierung und deren Tests geändert wurden.

#### Quelle: `docs/8-1-testkonzept.md`

##### Ausrollen des gemeinsamen RAG-Moduls (22.11.2026)

#### Quelle: `docs/8-1-testkonzept.md`

CLI-Integrationsnachweis (22.11.2026): Isolierte Podman-Regression mit --include-rag --include-reranker: 6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert (137 Sekunden), da keine vollständige Ingestion oder Modellqualitätsprüfung erforderlich war. Zusätzlich bestand der direkte Aufruf von interact.py mit echtem Ollama-Embedding und einer unbenutzten Set-ID: kontrollierte no_context-Antwort, Exitcode 0, keine Generierung und kein Export. Die regulären API-Container wurden für die gemeinsame Codeextraktion nicht neu ausgerollt; geprüft wurden neu gebaute isolierte API-Images.

#### Quelle: `docs/8-1-testkonzept.md`

CLI-Prüfnachweis (22.11.2026): 146 Unit-Tests bestanden, darunter 17 neue Prüfungen in tests/unit/test_interact.py zu verständlichen Problemantworten, HTTP-Fallback, Netzwerkfehlern, Timeouts, Exitcodes, Exportabbruch, leerem Kontext ohne Modellarbeit und ungültigen Metriken. Retrievalvalidierung und Metrikaufbereitung sind zwischen CLI und API geteilt; scripts/build_image.py nimmt das neue gemeinsame Modul explizit in die Kontexte auf.

#### Quelle: `docs/8-1-testkonzept.md`

##### TS-08: Ausrollen und Betriebsprüfung (22.11.2026)

#### Quelle: `docs/8-1-testkonzept.md`

TS-08-Prüfnachweis (22.11.2026): Isolierte Podman-Regression mit python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker --tb=short erfolgreich: 6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert (128,99 Sekunden). Die TS-08-Sonderfälle sind durch deterministische Unit-Tests abgesichert; ein echter Modelltest für eine fachlich nicht beantwortbare Frage wurde nicht ausgeführt. Reguläre API-Container wurden für diese Änderung nicht aktualisiert.

#### Quelle: `docs/8-1-testkonzept.md`

TS-08 (22.11.2026): 129 Unit-Tests bestanden. 18 zusätzliche Prüfungen in test_rag_components.py sichern ungültige Retrievalantworten/JSON, leeren Kontext ohne Generierung, getrennte technische Retrievalfehler und ungültige beziehungsweise fehlende Metriken ab.

#### Quelle: `docs/8-1-testkonzept.md`

##### Podman-Nachprüfung der pytest-Schutzmaßnahmen (22.11.2026)

#### Quelle: `docs/8-1-testkonzept.md`

##### Schutz bei Aufrufen aus Unterverzeichnissen (22.11.2026)

#### Quelle: `docs/8-3-error-handling.md`

##### Ausrollen des gemeinsamen RAG-Moduls (22.11.2026)

#### Quelle: `docs/8-3-error-handling.md`

CLI-Integrationsnachweis (22.11.2026): Isolierte Podman-Regression mit --include-rag --include-reranker: 6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert (137 Sekunden), da keine vollständige Ingestion oder Modellqualitätsprüfung erforderlich war. Zusätzlich bestand der direkte Aufruf von interact.py mit echtem Ollama-Embedding und einer unbenutzten Set-ID: kontrollierte no_context-Antwort, Exitcode 0, keine Generierung und kein Export. Die regulären API-Container wurden für die gemeinsame Codeextraktion nicht neu ausgerollt; geprüft wurden neu gebaute isolierte API-Images.

#### Quelle: `docs/8-3-error-handling.md`

##### CLI-Fehlerbehandlung und TS-08 (22.11.2026)

#### Quelle: `docs/8-3-error-handling.md`

##### TS-08: Ausrollen und Betriebsprüfung (22.11.2026)

#### Quelle: `docs/8-3-error-handling.md`

TS-08-Prüfnachweis (22.11.2026): Isolierte Podman-Regression mit python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker --tb=short erfolgreich: 6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert (128,99 Sekunden). Die TS-08-Sonderfälle sind durch deterministische Unit-Tests abgesichert; ein echter Modelltest für eine fachlich nicht beantwortbare Frage wurde nicht ausgeführt. Reguläre API-Container wurden für diese Änderung nicht aktualisiert.

## 2026-11-21

### Historische Nachweise aus docs

#### Quelle: `docs/9-architekturentscheidungen.md`

Nachweis am 21.11.2026: 45 Unit-Tests und 7 Podman-Integrationstests mit `--include-rag --include-ollama` bestanden, einschließlich Backup-Wiederherstellung, Migration, echtem Keyword-/Embedding-Import und RAG-E2E. Die optionale Reranker-Integration wurde nicht aktiviert; die Umstellung der CLI-Rerankingdaten auf `chunktext` ist durch einen Unit-Test abgesichert. Die Bestandsmigration erhielt alle 10.378 Zeilen mit identischen Prüfsummen über IDs, Set-Kennungen, Vektoren und Text. Backup vor der Migration: `backups/20261121-145838-030786.dump`.

##### Umsetzungsstand TS-08 (22.11.2026)

#### Quelle: `docs/11-2-technische-schulden.md`

- **Ausrollen und Betriebsprüfung (21.11.2026):** Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` neu gebaut und die laufenden Container `vector-api`, `rag-api` und `reranker` daraus neu erstellt. Anschließend wurden HTTP 400 mit `application/problem+json`, Typ-URI, übereinstimmendem HTTP-/Bodystatus und Request-ID an allen drei APIs erfolgreich geprüft. `GET /chunks` lieferte 10.378 Datensätze; `/health` bestätigte das geladene Rerankermodell `cross-encoder/ms-marco-MiniLM-L6-v2`, und eine echte `/rerank`-Anfrage bewertete zwei Dokumente. Eine vollständige `/process`-Anfrage durchlief Embedding, Retrieval und Generierung erfolgreich und lieferte eine Antwort mit zwei Quellchunks (`pg3060-552`, `pg3061-301`). Diese Betriebsprüfungen ergänzen die isolierte Testsuite; sie sind kein erneuter vollständiger E2E-/Importtest.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Nachweis (21.11.2026):** 99 containerfreie Unit-Tests bestanden, einschließlich vier Prüfungen für Dateiauswahl und Bereinigung temporärer Build-Kontexte. Isolierte Podman-Integration mit `python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker --tb=short`: 6 Tests bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert. Nachgewiesen sind API-Image-Builds, Datenbankmigrationen, Vector-CRUD/Suche, RAG-Validierung, echter Reranker-Modellwechsel und RFC-9457-Vertrag aller drei APIs einschließlich Medientyp, Typ-URI, HTTP-/Bodystatus, Request-ID und Allow-Header. Das bisherige Buildhindernis ist durch explizite temporäre Kontexte in `scripts/build_image.py` behoben; gesperrte Workspace-Verzeichnisse werden nicht durchsucht. Bestehende manuell genutzte Daten und Volumes bleiben unberührt.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Nachweis:** Unit-Tests pruefen explizite Auswahl, Default, Wiederverwendung, Wechsel, Ladefehler und Wiederholung. Der Podman-Test prueft zwei echte Modelle und den Wechsel zurueck ohne Containerneustart. Verifikation am 21.11.2026: 57 Unit-Tests bestanden, einschliesslich paralleler Modellwahl und Health-Verhalten; isolierter Podman-Rerankertest mit zwei echten Modellen bestanden (1 Test). Andere Integrationsgruppen wurden fuer diese Aenderung nicht ausgefuehrt, da Import, Vector-API und RAG unveraendert sind. Einmaliges Ausrollen der geaenderten App ist erforderlich; danach sind Modellwechsel reine Requestparameter.

#### Quelle: `docs/8-1-testkonzept.md`

Prüfnachweis Tempverzeichnisse (21.11.2026): tests/.pytest-tmp wurde gezielt gelöscht. 105 Unit-Tests bestanden, darunter sechs Regressionstests für externe Tempverzeichnisse, eindeutige Basispfade, Zurückweisung projektinterner Pfade und eine echte tmp_path-Fixture. Podman-Integration nicht erneut ausgeführt, da ausschließlich lokale Testpfade geändert wurden.

#### Quelle: `docs/8-1-testkonzept.md`

Prüfnachweis vom 21.11.2026: 99 Unit-Tests bestanden. Podman-Lauf mit --include-rag --include-reranker: 6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert. Die API-Builds und der RFC-9457-Vertrag sind damit integriert geprüft; für TS-03 ist keine echte Generierung oder Ingestion erforderlich.

#### Quelle: `docs/8-3-error-handling.md`

##### Ausrollen und anschließende API-Prüfungen (21.11.2026)

## 2026-11-15

### Historische Nachweise aus docs

#### Quelle: `docs/7-verteilungssicht.md`

Diese Sicht beschreibt Repository-Konfiguration und die im bisherigen Arbeitsverlauf geprüfte Windows-/WSL-Umgebung. Der E2E-Test mit Ollama-Hintergrund-App und automatischer Gateway-Ermittlung war am 15.11.2026 erfolgreich. Für die Ergänzung dieser Dokumentation wurden keine Container verändert, keine Volumes entfernt und keine erneuten GPU-, Neustart- oder Lasttests ausgeführt.

##### Umsetzungsstand TS-03 (21.11.2026)

#### Quelle: `docs/5-0-bausteinsicht.md`

Beschrieben sind aktuelle Repository-Implementierung und dokumentierte Podman-Konfiguration. Der E2E-Test wurde am 15.11.2026 erfolgreich mit Windows-Ollama als Hintergrund-App und automatischer Gateway-Ermittlung ausgeführt. Diese Dokumentationsbereinigung umfasst keine erneute Deployment- oder Lastprüfung. Historische Dateien und das separate Structurizr-Modell können vom aktuellen Podman-Aufbau abweichen.

#### Quelle: `docs/8-3-error-handling.md`

Quelle: `docs/8-1-testkonzept.md`

Der vorhandene E2E-Test wurde am 15.11.2026 mit der Ollama-Hintergrund-App und automatischer Gateway-Ermittlung erfolgreich ausgeführt. Das ist kein Nachweis für die noch geplanten Betriebs-/Lastfälle oder die fachliche Qualität auf dem gesamten historischen Korpus.

## Frühere Änderungen ohne Datumsangabe in der README

Die bisherige README nennt hierfür kein belastbares Änderungsdatum; die folgende Reihenfolge behauptet keine genauere zeitliche Zuordnung.

- Gemeinsame Import-/Retrievaldefaults und unabhängige Konfiguration von Embeddingmodell und Set-ID eingeführt. `embedding_set_id` ersetzt den bisherigen Namen bei kompatiblen API-Aliasen; Migrationswerkzeug mit vorab geprüftem Backup ergänzt.
- Chunkquelltext von `metadata` auf `chunktext` umbenannt; transaktionale, wiederholbare Migration ohne neue Embeddingberechnung bereitgestellt. Kein API-Alias für `metadata`.
- Rerankermodell pro Anfrage auswählbar gemacht, mit synchronisiertem Laden und Inferenz sowie Modellkennung ohne stillen Fallback.
- Frühe Requestvalidierung und RFC-9457-Fehlerantworten für die drei APIs eingeführt (TS-03).
- API-Builds auf temporäre Kontexte aus expliziten Quelldateien umgestellt, um gesperrte lokale Verzeichnisse beim Windows-Podman-Build nicht zu durchsuchen.
- NVIDIA-GPU-Konfiguration mit WSL-Treiberbibliotheken auf einer GeForce RTX 4060 mit CUDA-Berechnung geprüft.

## Undatierte Nachweise aus docs

#### Quelle: `docs/8-3-error-handling.md`

Frühe Requestvalidierung und zentrale RFC-9457-Fehlerantworten der drei APIs sind in rag_common/http_errors.py umgesetzt. Eingangsregeln und Build-Umstellung beschreibt das README. 99 Unit-Tests und 6 isolierte Podman-Integrationstests mit RAG/Reranker bestehen. Drei optionale Ollama-/Import-/RAG-E2E-Tests wurden nicht aktiviert, da TS-03 keine echte Generierung oder Ingestion ändert. scripts/build_image.py erstellt temporäre Kontexte aus expliziten Quelldateien und umgeht den zuvor bestätigten Windows-Podman-Zugriffsfehler auf tests/.pytest-tmp. Der HTTP-Vertrag aller drei APIs in der isolierten Testumgebung ist durch tests/podman/test_http_errors.py nachgewiesen. Die übrigen Maßnahmen dieses Kapitels bleiben Zielzustände; insbesondere erfolgt noch keine vollständige Adapterfehlerklassifikation oder Readiness-Trennung. Details siehe TS-03 in Kapitel 11.2.

#### Quelle: `docs/8-3-error-handling.md`

Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` neu gebaut. Die Container `vector-api`, `rag-api` und `reranker` laufen seit dem Update mit diesen Images. An den regulären Ports 5500, 5600 und 5000 wurden anschließend ungültige Requests erfolgreich mit HTTP 400 und RFC-9457-Problemantworten beantwortet; geprüft wurden Medientyp, Typ-URI, HTTP-/Bodystatus und Request-Korrelation.

#### Quelle: `docs/8-3-error-handling.md`

Zusätzlich bestanden folgende Betriebsprüfungen: Vector-Zählung über `GET /chunks` (10.378 Datensätze), Reranker-Health mit geladenem `cross-encoder/ms-marco-MiniLM-L6-v2`, echte Bewertung zweier Dokumente sowie eine vollständige RAG-Abfrage mit Embedding, Retrieval und Generierung. Die RAG-Antwort enthielt zwei Quellchunks (`pg3060-552`, `pg3061-301`). Diese lesenden Prüfungen im regulären Betrieb ergänzen die isolierten Integrationstests und ersetzen keinen vollständigen Import-/E2E-Testlauf.

#### Quelle: `docs/8-3-error-handling.md`

Der Datenbankcontainer wurde weder ersetzt noch neu gestartet; das Volume `pgvector-data` blieb unverändert eingebunden. Vorherige und anschließende SQL-Zählung ergaben jeweils 10.378 Zeilen. Ports, Pod-Zuordnung, Geräte einschließlich GPU, Mounts und Startkonfiguration der APIs wurden erhalten und abgeglichen; lediglich automatisch vergebene Container-Hostnamen änderten sich. Die bisherigen API-Container bleiben gestoppt mit dem Suffix `-before-ts03-20261121` als Rückweg erhalten. Den aktuellen Status führt [TS-03 in Kapitel 11.2](docs/11-2-technische-schulden.md#ts-03--requestvalidierung-und-regeln-für-fehlerantworten). Die weiteren Zielmaßnahmen dieses Konzepts bleiben davon unberührt.

#### Quelle: `docs/8-3-error-handling.md`

Retrievalvalidierung, kontrollierte Antworten ohne Kontext und robuste Metriken sind in `rag/app.py` umgesetzt. Jeder Treffer benötigt eine nichtleere String-`chunk_id` und String-`chunktext`; ungültige Antworten einschließlich ungültigem JSON liefern 502 Problem Details. Leere Texte werden nach vollständiger Vertragsprüfung aus Kontext und Quellliste entfernt. Bleibt kein Text, erfolgt HTTP 200 mit `status: no_context`, `chunks: []`, `metrics: null` und Ablehnungsantwort ohne Generierung. Retrievalausfälle lösen diesen Erfolgspfad nicht aus.

#### Quelle: `docs/8-3-error-handling.md`

Bei vorhandener Modellantwort bleiben die Metrikfelder erhalten: nicht verfügbare oder ungültige Einzelwerte sind null, gemessene Nullwerte bleiben 0. Tokenzahlen sind nichtnegative Integer ohne Booleans. `answer_rate` ist nur bei gültiger positiver Generierungsdauer und gültiger Tokenzahl definiert; nicht endliche Raten sind null. 129 Unit-Tests bestanden, einschließlich 18 zusätzlicher TS-08-Prüfungen. Die übrigen offenen Maßnahmen dieses Konzepts und die fehlende Garantie fachlicher Beantwortbarkeit bleiben bestehen.

#### Quelle: `docs/8-3-error-handling.md`

Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` neu gebaut. Die laufenden API-Container wurden mit ihren zuvor ausgelesenen Startparametern ersetzt und ihre Image-IDs gegen die aktuellen regulären Tags geprüft. Ports, Pod-Zuordnung, Startkommando, Benutzer, Arbeitsverzeichnis, Restart-Policy, Umgebungsvariablen (außer automatisch vergebenem HOSTNAME), GPU-Geräte und Mounts stimmen mit den Vorgängern überein. Die vorherigen API-Container bleiben gestoppt mit dem Suffix `-before-ts08-20261122` als Rückweg erhalten.

#### Quelle: `docs/8-3-error-handling.md`

Die anschließenden lesenden Betriebsprüfungen bestanden: RFC-9457-Fehlerantworten aller drei APIs; Reranker-Health mit geladenem Modell und echte Bewertung zweier Dokumente; vollständige RAG-Abfrage mit Embedding, Retrieval und Generierung sowie zwei Quellchunks (`pg3060-552`, `pg3061-301`). Eine zusätzliche echte RAG-Anfrage mit einer zufälligen, unbenutzten Set-ID prüfte leeres Retrieval ohne Datenänderung: HTTP 200, `status: no_context`, `chunks: []`, `metrics: null` und kontrollierte Ablehnungsantwort. Das Überspringen der Generierung ist zusätzlich durch die Unit-Tests mit nicht aufgerufenem Generierungs-Mock abgesichert.

#### Quelle: `docs/8-3-error-handling.md`

Datenbankcontainer `vectordb` und Volume `pgvector-data` wurden bei diesem Ausrollen weder ersetzt noch neu gestartet oder verändert. Die SQL-Zählung und Vector-API ergaben weiterhin 10.378 Datensätze. Der reguläre Betrieb verwendet damit TS-08; frühere Hinweise zum noch ausstehenden Ausrollen beschreiben den Stand vor diesem Schritt. Ein echter Modelltest zur fachlichen Nichtbeantwortbarkeit bei nichtleerem Kontext ist weiterhin kein Bestandteil dieses Nachweises.

#### Quelle: `docs/8-3-error-handling.md`

`interact.py` verwendet gemeinsame Retrievalvalidierung und Metrikaufbereitung aus `rag_common/rag_results.py`, die auch die RAG-API nutzt. Fehlerhafte Treffer werden nicht als leerer Kontext behandelt. Bei leeren Treffern oder ausschließlich leeren Texten endet die CLI mit kontrollierter Ablehnungsantwort (`no_context`), ohne Export, Reranking oder Generierung. Wenn Reranking keine verwertbaren Dokumente liefert, entfällt ebenfalls die Generierung.

#### Quelle: `docs/8-3-error-handling.md`

HTTP-Fehler erscheinen verständlich mit Verarbeitungsschritt, tatsächlichem HTTP-Status, `title`/`detail` und vorhandener Typ-URI/Request-ID; rohe Fehlerbodys werden nicht ausgegeben. Timeout und Nichterreichbarkeit erhalten eigene Meldungen. Fehler gehen auf stderr. Exitcode 0 bedeutet Erfolg (auch ohne Kontext), 1 einen Verarbeitungs-/Exportabbruch und 2 ungültige CLI-Argumente. Exportfehler führen zum Abbruch statt zum stillen Fortsetzen. Es gibt keine automatischen Wiederholungen.

#### Quelle: `docs/8-3-error-handling.md`

Alle HTTP-Aufrufe verwenden getrennte Verbindungs-/Antwortzeitlimits: 5 Sekunden Verbindung, 300 Sekunden Embedding, 60 Sekunden Retrieval sowie 600 Sekunden Generierung und Reranking. Dies sind Requests-Verbindungs-/Lesezeitlimits, kein Gesamtbudget des gesamten Laufs. Fehlende oder ungültige Metriken werden als „nicht verfügbar“ dargestellt; Nullzeiten verursachen keine Division durch null. Der CLI ruft Ollama, Vector-API und Reranker weiterhin direkt auf; seine Modellwahl bleibt unabhängig von der RAG-API.

#### Quelle: `docs/8-3-error-handling.md`

Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` einschließlich `rag_common/rag_results.py` neu gebaut und die drei laufenden API-Container mit den bisherigen Startparametern ersetzt. Aktuelle Image-IDs wurden mit den regulären Tags abgeglichen; das gemeinsame Modul wurde in jedem Container erfolgreich vom Paketpfad `/rag_common/rag_results.py` importiert. Die Apps nehmen den übergeordneten Paketpfad wie bisher beim Start in den Python-Suchpfad auf.

#### Quelle: `docs/8-3-error-handling.md`

Die anschließenden lesenden Betriebsprüfungen bestanden: RFC-9457-Fehlerantworten aller drei APIs einschließlich Medientyp, Status und Request-ID; Reranker-Health und echte Bewertung zweier Dokumente; vollständige RAG-Abfrage mit Antwort und zwei Quellchunks (`pg3060-552`, `pg3061-301`). Eine zusätzliche RAG-Abfrage mit zufälliger unbenutzter Set-ID lieferte HTTP 200 mit `status: no_context`, `chunks: []` und `metrics: null`.

#### Quelle: `docs/8-3-error-handling.md`

Datenbankcontainer `vectordb` wurde weder ersetzt noch neu gestartet; Volume `pgvector-data` blieb eingebunden. SQL- und API-Zählung bestätigten weiterhin 10.378 Datensätze. Ports, Pod-Zuordnung, Mounts, GPU-Geräte, Restart-Policy, Startkommando, Benutzer, Arbeitsverzeichnis und Umgebungsvariablen (außer automatisch vergebenem HOSTNAME) der APIs wurden gegen die Vorgänger abgeglichen und erhalten. Die vorherigen API-Container bleiben gestoppt mit Suffix `-before-shared-module-20261122` als Rückweg erhalten. Die zuvor dokumentierte noch ausstehende Ausrollung der gemeinsamen Codeextraktion ist damit erfolgt; der Nachweis mit 146 Unit-Tests und 6 isolierten Podman-Integrationstests wird durch diese Betriebsprüfung ergänzt.

#### Quelle: `docs/8-1-testkonzept.md`

Die gemeinsame Konfiguration in `tests/conftest.py` greift auch bei pytest-Aufrufen aus `tests`, `tests/unit` und `tests/podman`. Sechs Subprozess-Regressionstests prüfen die normale Konfigurationssuche ohne `-c` sowie Aufrufe mit überschriebenem `addopts`, explizit aktiviertem `cacheprovider` und projektintern angefordertem `cache_dir`. Der Cache wird vor der Initialisierung des Providers nach `<System-/Benutzer-Temp>/rag-pytest-cache` umgeleitet. Der Temp-Fixture-Basispfad bleibt pro Lauf eindeutig außerhalb des Projekts; eine projektinterne Umleitung durch `PYTEST_DEBUG_TEMPROOT` bleibt wirkungslos. Insgesamt bestanden 111 Unit-Tests.

#### Quelle: `docs/8-1-testkonzept.md`

Die Absicherung gilt, wenn die gemeinsame Testkonfiguration geladen wird. Aufrufe mit `--noconftest`, einer ausschließenden `--confcutdir`-Grenze oder fremden Test-/Plugin-Skripten können diese Regeln bewusst umgehen. Reguläre Testbefehle daher wie dokumentiert verwenden. Private Rechte externer Tempverzeichnisse sind weiterhin zulässig; im Checkout werden dafür keine Verzeichnisse erzeugt. Podman-Tests wurden nicht wiederholt, da nur lokale pytest-Konfiguration und deren Regressionstests geändert wurden.

#### Quelle: `docs/8-1-testkonzept.md`

Nach Start der zuvor ausgeschalteten vorhandenen Podman-Maschine wurde `python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker --tb=short` mit der geänderten pytest-Konfiguration erfolgreich ausgeführt: **6 bestanden, 3 übersprungen** (136,39 Sekunden). Enthalten waren Datenbankmigrationen, RFC-9457-Verträge aller APIs, RAG-Validierung, Reranker einschließlich Modellwechsel und Vector-CRUD/Suche. Die drei optionalen Host-Ollama-/Import-/RAG-E2E-Tests waren nicht aktiviert, da die Änderung nur die Testkonfiguration betrifft. Der erste Versuch vor dem Maschinenstart scheiterte am nicht erreichbaren Podman-Dienst; der Wiederholungslauf bestand vollständig für die aktivierten Gruppen.

#### Quelle: `docs/8-1-testkonzept.md`

Nach abgeschlossenem Lauf und automatischer Bereinigung der isolierten Testressourcen wurde der Projektbaum erneut geprüft: keine pytest-Cache-/Tempverzeichnisse, sonstigen erkannten Cache-/Tempverzeichnisse oder Verzeichnisse mit abgeschalteter ACL-Vererbung gefunden. Insbesondere blieben `tests/.pytest-tmp`, `tests/.pytest_cache`, `tests/unit/.pytest_cache` und `tests/podman/.pytest_cache` abwesend. Historische `k8s`-Verzeichnisse, Git-/IDE-/Agentenmetadaten und Reparse Points waren von der Prüfung ausgeschlossen. Der vorherige Nachweis mit 111 erfolgreichen Unit-Tests bleibt gültig; die Aussage zur damals nicht wiederholten Podman-Integration ist durch diese Nachprüfung ergänzt.

#### Quelle: `docs/8-1-testkonzept.md`

Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` neu gebaut. Die laufenden API-Container wurden mit ihren zuvor ausgelesenen Startparametern ersetzt und ihre Image-IDs gegen die aktuellen regulären Tags geprüft. Ports, Pod-Zuordnung, Startkommando, Benutzer, Arbeitsverzeichnis, Restart-Policy, Umgebungsvariablen (außer automatisch vergebenem HOSTNAME), GPU-Geräte und Mounts stimmen mit den Vorgängern überein. Die vorherigen API-Container bleiben gestoppt mit dem Suffix `-before-ts08-20261122` als Rückweg erhalten.

#### Quelle: `docs/8-1-testkonzept.md`

Die anschließenden lesenden Betriebsprüfungen bestanden: RFC-9457-Fehlerantworten aller drei APIs; Reranker-Health mit geladenem Modell und echte Bewertung zweier Dokumente; vollständige RAG-Abfrage mit Embedding, Retrieval und Generierung sowie zwei Quellchunks (`pg3060-552`, `pg3061-301`). Eine zusätzliche echte RAG-Anfrage mit einer zufälligen, unbenutzten Set-ID prüfte leeres Retrieval ohne Datenänderung: HTTP 200, `status: no_context`, `chunks: []`, `metrics: null` und kontrollierte Ablehnungsantwort. Das Überspringen der Generierung ist zusätzlich durch die Unit-Tests mit nicht aufgerufenem Generierungs-Mock abgesichert.

#### Quelle: `docs/8-1-testkonzept.md`

Datenbankcontainer `vectordb` und Volume `pgvector-data` wurden bei diesem Ausrollen weder ersetzt noch neu gestartet oder verändert. Die SQL-Zählung und Vector-API ergaben weiterhin 10.378 Datensätze. Der reguläre Betrieb verwendet damit TS-08; frühere Hinweise zum noch ausstehenden Ausrollen beschreiben den Stand vor diesem Schritt. Ein echter Modelltest zur fachlichen Nichtbeantwortbarkeit bei nichtleerem Kontext ist weiterhin kein Bestandteil dieses Nachweises.

#### Quelle: `docs/8-1-testkonzept.md`

Die regulären Images `localhost/vectorapi:local`, `localhost/rag-api:local` und `localhost/reranker:local` wurden mit `scripts/build_image.py` einschließlich `rag_common/rag_results.py` neu gebaut und die drei laufenden API-Container mit den bisherigen Startparametern ersetzt. Aktuelle Image-IDs wurden mit den regulären Tags abgeglichen; das gemeinsame Modul wurde in jedem Container erfolgreich vom Paketpfad `/rag_common/rag_results.py` importiert. Die Apps nehmen den übergeordneten Paketpfad wie bisher beim Start in den Python-Suchpfad auf.

#### Quelle: `docs/8-1-testkonzept.md`

Die anschließenden lesenden Betriebsprüfungen bestanden: RFC-9457-Fehlerantworten aller drei APIs einschließlich Medientyp, Status und Request-ID; Reranker-Health und echte Bewertung zweier Dokumente; vollständige RAG-Abfrage mit Antwort und zwei Quellchunks (`pg3060-552`, `pg3061-301`). Eine zusätzliche RAG-Abfrage mit zufälliger unbenutzter Set-ID lieferte HTTP 200 mit `status: no_context`, `chunks: []` und `metrics: null`.

#### Quelle: `docs/8-1-testkonzept.md`

Datenbankcontainer `vectordb` wurde weder ersetzt noch neu gestartet; Volume `pgvector-data` blieb eingebunden. SQL- und API-Zählung bestätigten weiterhin 10.378 Datensätze. Ports, Pod-Zuordnung, Mounts, GPU-Geräte, Restart-Policy, Startkommando, Benutzer, Arbeitsverzeichnis und Umgebungsvariablen (außer automatisch vergebenem HOSTNAME) der APIs wurden gegen die Vorgänger abgeglichen und erhalten. Die vorherigen API-Container bleiben gestoppt mit Suffix `-before-shared-module-20261122` als Rückweg erhalten. Die zuvor dokumentierte noch ausstehende Ausrollung der gemeinsamen Codeextraktion ist damit erfolgt; der Nachweis mit 146 Unit-Tests und 6 isolierten Podman-Integrationstests wird durch diese Betriebsprüfung ergänzt.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Nachweis:** 129 containerfreie Unit-Tests und die isolierte Podman-Regression mit RAG/Reranker (6 bestanden, 3 optionale Ollama-/Import-/RAG-E2E-Tests nicht aktiviert) bestanden. Darunter sind 18 zusätzliche TS-08-Prüfungen für Treffer-/JSON-Verträge, leeren Kontext, Retrievalausfall und robuste Metriken. Die Umsetzung folgt [8.3.3](docs/8-3-error-handling.md#833-problemtypregister-und-statuszuordnung) und [8.3.6](docs/8-3-error-handling.md#836-fachliche-ergebnisse-und-importabschluss). Der deterministische Fehlerpfadnachweis erfolgt mit gemockten Abhängigkeiten; ein echter Modelltest für eine fachlich nicht beantwortbare Frage bleibt ein gesonderter Qualitätsnachweis, da nichtleerer Kontext keine Beantwortbarkeit garantiert.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Nachweis:** Unit-Vertragstest importiert mit Modell-Mocks und findet die Chunks per Standardanfrage. Podman-Test prueft unveraenderte Daten, Unique Constraint, wiederholte Migration und echte Backup-Wiederherstellung. Verifikation: 42 Unit-Tests bestanden; 6 Podman-Tests mit `--include-rag --include-ollama` bestanden, einschliesslich echtem Import mit Keywords und RAG-E2E. Reranker-Gruppe nicht aktiviert, da unabhaengig von TS-01. Architekturentscheidung: [9.1](docs/9-architekturentscheidungen.md). Bestandsmigration: 10.378 Zeilen vor/nach Migration mit identischem SHA-256 ueber geordnete Zeilenpruefsummen; Backup `backups/20261121-143748-053410.dump`. Beide API-Aliase liefern 10.373 Zeilen des Standardsets; Standard-RAG-Anfrage ohne Filter liefert 5 Quellchunks.

#### Quelle: `docs/11-2-technische-schulden.md`

- **Daten- und Konfigurationserhalt:** Der Datenbankcontainer `vectordb` blieb mit derselben Container-ID und Startzeit unverändert in Betrieb; das Volume `pgvector-data` blieb eingebunden. Die SQL-Zählung ergab vor und nach dem Update jeweils 10.378 Zeilen. API-Ports, Pod-Zuordnung, Startkommando, Benutzer, Arbeitsverzeichnis, Restart-Policy, Geräte und Mounts wurden gegen die bisherigen Container abgeglichen; insbesondere blieb die GPU-Einbindung des Rerankers erhalten. Umgebungsvariablen stimmen bis auf automatisch neu vergebene `HOSTNAME`-Werte der eigenständigen Container überein. Die bisherigen API-Container bleiben gestoppt unter den Namen `vector-api-before-ts03-20261121`, `rag-api-before-ts03-20261121` und `reranker-before-ts03-20261121` als Rückweg erhalten.

#### Quelle: `docs/11-2-technische-schulden.md`

Die Analyse umfasst Python-Code, SQL, Dockerfiles und Tests. Die 24 containerfreien Unit-Tests bestanden bei der Analyse. Ergänzende lokale Prüfungen mit gemockten HTTP-, Datenbank- und Modellabhängigkeiten bestätigten die unter TS-03, TS-08 und TS-14 beschriebenen Fehler. Podman-, Modell-, Parallelitäts- und Lasttests wurden dafür nicht ausgeführt. Aus Code abgeleitete Auswirkungen sind daher keine gemessenen Ausfälle oder Performancebefunde. Ein im Testkonzept dokumentierter früherer E2E-Lauf ersetzt diese Prüfungen nicht.
