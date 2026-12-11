<!--

purpose: "Bestehende technische Schulden, ihre Auswirkungen, Schweregrade und verbleibenden Arbeiten im Römer-RAG-Projekt."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Einträge anhand der bestehenden Schweregrade nach ihrer Auswirkung priorisieren. Konkrete betroffene Schnittstellen, Bausteine oder Qualitätsziele benennen und bei Bedarf verlinken. Ausdrücklich erfasste Risiken gehören in Kapitel 11.1."
  - "Jeder Eintrag hat eine stabile TS-ID und genau einen Status: offen, teilweise behoben, behoben oder abgelehnt."
  - "Neben Titel und Status sind die ursprüngliche Problembeschreibung, eine Bewertung nach Schweregrad und ein Lösungsvorschlag zulässig."
  - "Bei Statusänderungen die ursprüngliche Problembeschreibung unverändert erhalten."
  - "Bei Status teilweise behoben einen eigenen Abschnitt Noch offen mit den verbleibenden Arbeiten führen."
  - "Bei jeder weiteren Teilbehebung den bestehenden Abschnitt Noch offen aktualisieren. Abgearbeitete Punkte daraus entfernen und keinen weiteren Abschnitt anlegen."
  - "Sobald ein Eintrag behoben oder abgelehnt ist, den Abschnitt Noch offen entfernen."
  - "Hier nur den aktuellen Status führen. Änderungshistorie, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md pflegen."

-->

# 11.2 Technische Schulden

Das Register enthält den aktuellen Status. Die ursprünglichen Problembeschreibungen geben den Stand zum Zeitpunkt des Befunds wieder. Die regulären Einstiegspunkte und Schnittstellen stehen in der [Bausteinsicht](5-bausteinsicht.md), die Startbefehle im [README](../README.md). Historische Änderungen und Prüfnachweise stehen im [Changelog](../changelog.md). Akzeptierte Risiken stehen in [Kapitel 11.1](11-1-risiken.md).

## 11.2.1 Schweregrade

| Schweregrad | Bedeutung |
|---|---|
| P1 | Datenintegrität, verfälschte Experimente oder Fehler im regulären Verarbeitungspfad |
| P2 | Strukturelle Inkonsistenzen, Betriebsstabilität oder fehlende Reproduzierbarkeit |
| P3 | Nach Stabilisierung oder bei entsprechendem Betriebsbedarf zu bearbeiten |

Für die Erweiterbarkeit sind die Befunde TS-23 bis TS-26 nach abnehmender Auswirkung geordnet. Vorrang haben Änderungen, die mehrere Dienste und Bestandsdaten berühren, gefolgt von Änderungen an mehreren RAG-Verarbeitungspfaden und Kopplungen innerhalb eines Bausteins.

## 11.2.2 Schuldenregister

### TS-01 – Abweichende Import- und Retrievaldefaults

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Import3, CLI und RAG verwendeten unterschiedliche Defaults für Embeddingmodell und Variantenkennung. Beim Retrieval konnte dadurch ein anderes Set als beim Import ausgewählt werden.

### TS-02 – Wirkungslose Reranker-Modellwahl

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Die Wahl des Reranker-Modells in der CLI hatte keine Wirkung auf das tatsächlich im Reranker-Dienst verwendete Modell.

### TS-03 – Requestvalidierung und Regeln für Fehlerantworten

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

RAG-, Vector- und Reranker-API validierten JSON-Struktur, Feldtypen und Wertebereiche uneinheitlich. Ungültige Anfragen konnten HTML-Fehler mit HTTP 500 und vermeidbare Modellarbeit auslösen. Clients erhielten keine einheitlich auswertbaren Fehlerantworten.

### TS-04 – Manuelle Zuordnung von Importvarianten

**Status** · abgelehnt

**Problembeschreibung**

Eine frei vergebene `embedding_set_id` belegt weder die Chunking- und Anreicherungsparameter noch Prompt, Modell oder Normalisierung. Ohne technische Prüfung können unterschiedliche Verarbeitungen im selben Set landen und Chunks überschreiben. Das verbleibende Risiko wird als [R-01](11-1-risiken.md#r-01--manuelle-zuordnung-von-importvarianten--akzeptiertes-risiko) geführt. Die Set-Zuordnung erfolgt manuell gemäß [Architekturentscheidung 9.2](9-architekturentscheidungen.md#92-set-konfiguration-manuell-dokumentieren).

### TS-05 – Chunk-Identität und Importabschluss

**Status** · behoben


**Schweregrad** · P1

**Problembeschreibung**

Die Funktion `process_file` im damaligen Import3 erzeugt IDs aus `basename.split('.')[0]` und laufender Nummer. `rom.band1.txt` und `rom.band2.txt` kollidieren innerhalb derselben Variante. Kürzere Wiederholungsimporte entfernen keine alten überzähligen Chunks. Chunkfehler werden protokolliert; ein zusammenfassender Fehlerstatus fehlt. Quellen werden vermischt; veraltete und neue Inhalte bleiben gemeinsam abrufbar. Ein Teilimport kann als erfolgreicher Lauf erscheinen.

[Importidentität und Abschluss](8-4-importkonzept.md#847-identitaet-wiederholung-und-abschluss) · [Wiederaufnahme](8-4-importkonzept.md#848-fehler-wiederaufnahme-und-metriken)

### TS-06 – Nebenläufigkeit und Schreibsemantik der Vector-API

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Die Vector-API verwendete einen für parallele Zugriffe ungeeigneten `SimpleConnectionPool` und ersetzte Datensätze per `DELETE` und `INSERT`. Konkurrierende Schreibzugriffe konnten am Unique Constraint scheitern. Updates änderten die interne ID.

### TS-07 – Datenbankinitialisierung und Readiness

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

[Vector](../Vector/app.py) erstellt den Pool beim Modulimport. Scheitert dies, bleibt `db_pool` ohne weiteren Initialisierungsversuch `None`. Ein vorübergehender Startreihenfolgefehler erfordert einen Prozessneustart, obwohl PostgreSQL später bereit ist.

### TS-08 – Kontext- und Metrikverarbeitung

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Die RAG-API prüfte Suchantworten nur auf den äußeren Listentyp und generierte auch bei leerer Trefferliste. Eine `eval_duration` von null konnte zur Division durch null führen. Fehlerhafte Treffer oder optionale Metriken konnten die Ausgabe einer vorhandenen Antwort verhindern.

### TS-09 – Duplizierte Verarbeitung und Konfiguration

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

[RAG](../rag/app.py), [CLI](../interact.py) und [Analyse](../analyze.py) implementieren Embedding, Suche, Prompt und Generierung mehrfach. Defaults für Modell, Metrik, Filter, Timeouts und Metrikdarstellung unterscheiden sich. Das CLI nutzt aktuell `gemma4:e4b`, die RAG-API `phi3:mini`. Import- und Analysewerkzeuge haben eigene feste Dienstadressen und teilweise keine HTTP-Timeouts. Fehlerbehebungen erreichen nur einzelne Pfade; Vergleiche ändern unbemerkt mehrere Parameter. Dienststörungen können Werkzeuge unbegrenzt blockieren.

### TS-10 – Inkonsistentes Ressourcen- und Begriffsmodell

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Die Vector-API verteilt Schreiben, Einzelabruf, Zählen und Löschen auf unterschiedliche Ressourcenpfade. Feldbegriffe und Set-Identität sind nicht durchgängig einheitlich. Eine Chunk-ID kann in mehreren Sets vorkommen, während Einzelabruf und ID-Suche ohne eindeutige Set-Zuordnung mehrdeutig sein können.

**Umsetzung**

Einzelabruf, Text- und Vektorsuche verlangen eine Set-ID. Fehlt sie, melden diese Endpunkte HTTP 400. `GET /chunks` zählt wahlweise ein Set oder alle Datensätze. Tests verwenden dieselbe Chunk-ID in zwei Sets.

### TS-11 – Widersprüchliche und datenbanknahe Vorgaben für Vektoreingaben und Suchtreffer

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

[Vector-Docstrings](../Vector/app.py) erwarten pgvector-Strings; aktuelle Clients senden Zahlenlisten. Dimension, endliche Zahlenwerte und Metadatentypen sind nicht vollständig abgesichert. Suchantworten enthalten auch die gespeicherten Vektoren; [analyze.py](../analyze.py) verarbeitet diese als JSON-Strings. Das [Schema](../Vector/init.sql) bindet alle Varianten an 1024 Dimensionen. Clientkopplung an Datenbankdarstellung, späte SQL-Fehler und unnötige Nutzlasten. Weitere Embeddingmodelle sind nicht allein durch eine neue Variantenkennung anschließbar.

### TS-12 – Unvollständige Adapter und ungenutzte Konfiguration

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Das damalige `gateway.py` gibt rohe `requests.Response`-Objekte zurück; [keywords.py](../Ingest/utils/keywords.py) kennt weiterhin die jeweiligen Providerformate. Der Gatewayparameter `chunk` wird nicht genutzt. Import3 verwirft die gelieferten Metriken und die Frage. In [RAG](../rag/app.py) definierte Ollama-Endpunktkonstanten steuern die echten Aufrufe nicht; diese verwenden den Resolver. Tests orientieren sich teilweise an den Konstanten. Auch `QUERY` und `NUM_RESULTS` sind dort ungenutzt. Die scheinbar gemeinsame Abstraktion kapselt Providerdetails nicht; Änderungen und Tests können sich auf wirkungslose Konfiguration beziehen.

**Lösungsvorschlag**

Eine erfolglose automatische Ollama-Suche wird bei Embedding und Generierung als `dependency-unavailable` (HTTP 503) mit neutralem Fehlertext ausgegeben. Die Zuordnung steht im [Fehlerkonzept](8-3-error-handling.md#833-problemtypregister-und-statuszuordnung).

[Ein- und Ausgaben der Importverarbeitungsschritte](8-4-importkonzept.md#842-verarbeitungsschritte) · [Vorgaben für Promptfunktionen](8-4-importkonzept.md#vorgaben-für-importstrategien)

### TS-13 – Uneinheitliche Health-Endpunkte und Modelllade-Lebenszyklus

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Der Reranker kann über `/health` das Defaultmodell laden oder auf laufende Modelloperationen warten. Prozesslebendigkeit und Modellbereitschaft lassen sich dadurch nicht unabhängig abfragen.

**Lösungsvorschlag**

RAG-API, Vector-API und Reranker verwenden die gemeinsamen [Actuator-Endpunkte für Health und Info](8-3-error-handling.md#gemeinsame-health--und-info-endpunkte) mit `/actuator/health` für den Status sowie `/actuator/info` für Buildstand und Laufzeitinformationen. Der Reranker lädt das Defaultmodell beim Dienststart und veröffentlicht das aktive Modell unabhängig von der Inferenzsperre.

### TS-14 – Fehlerhafte Analyse und unklare Alt-Einstiegspunkte

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

In [analyze.py](../analyze.py) umfasst `GOLDCHUNK` nur die Keyword-Zeile; die folgenden Stringliterale sind eigenständige Ausdrücke. Dies wurde per AST-Auswertung bestätigt. `Ingest/import.py` verwendet `np` ohne Import und übergibt ein nicht unterstütztes Argument `metadata` an die Speicherfunktion. Der [lokale Reranker](../archive/reranker-local.py) dupliziert Serverlogik mit anderem Standardmodell. Irreführende Ähnlichkeitsmessungen und erst im Fehlerpfad sichtbare Defekte; unklarer Wartungsumfang.

**Unterstützte Einstiegspunkte**

[`analyze.py`](../analyze.py) ist die unterstützte Analyse-CLI und übergibt den vollständigen Gold-Chunk an die RAG-API. 

[Import-CLI](8-4-importkonzept.md#846-cli) · [Ablösung alter Importeinstiege](8-4-importkonzept.md#849-einfuehrung-und-abnahme)

### TS-15 – Nicht reproduzierbare Builds und Testumgebungen

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Die Dockerfiles für [Vector](../Vector/Dockerfile), [RAG](../rag/Dockerfile) und [Reranker](../reranker/Dockerfile) fixieren Abhängigkeiten nicht vollständig. pgvector wird vom aktuellen Repositorystand gebaut. Modellrevisionen werden nicht durchgängig erfasst. `init.sql` wirkt nur bei leerem Datenverzeichnis; ein versionierter Migrationspfad fehlt. Gleicher Projektcode erzeugt unterschiedliche Laufzeitstände; bestehende Volumes bleiben bei Schemaänderungen zurück.

Bewegliche Basisimage-Tags der API-Dienste, nicht fixierte Python-Abhängigkeiten und Änderungen der Modellrevisionen sind als [R-05](11-1-risiken.md#r-05--veränderliche-basisimages-python-abhängigkeiten-und-modellrevisionen) akzeptiert. Das vorhandene Volume und das aktuelle Backup verwenden das gültige Schema aus [`init.sql`](../Vector/init.sql). Für den Betrieb mit diesem Stand ist keine automatische Versionserkennung oder Migrationsreihenfolge erforderlich.

### TS-16 – Indexstrategie passt nicht zu allen Suchmetriken

**Status** · behoben

**Schweregrad** · P3

**Problembeschreibung**

Das Datenbankschema legt einen HNSW-Index für euklidische Distanz an, während die CLI standardmäßig Cosinus nutzt. Die Suchmetriken können dadurch unterschiedliche Zugriffspfade verwenden. Bei normierten Vektoren entspricht die exakte Rangfolge beider Metriken einander.

**Entscheidung**

Das [Initialisierungsschema](../Vector/init.sql) bildet die HNSW-Indizes für euklidische Distanz und Cosinus aus der laufenden Datenbank ab. PostgreSQL kann für beide Metriken je nach Abfrage einen exakten Suchpfad oder den jeweiligen HNSW-Index wählen. Die Messung für den aktuellen Bestand steht im [Changelog](../changelog.md#ts-16--cosinus-hnsw-gegen-exakte-top-k-suche-gemessen).

### TS-17 – Testabdeckung umgeht relevante Verarbeitungspfade

**Status** · teilweise behoben

**Schweregrad** · P1, begleitend

**Problembeschreibung**

Der [E2E-Test](../tests/podman/test_rag_e2e.py) importiert selbst und umgeht Import3 samt Keywords. [Chunking-Tests](../tests/unit/test_chunking.py) prüfen keinen echten Mehrfachsplit mit Grenzen und Overlap. [Vector-Unit-Tests](../tests/unit/test_vector_api_unit.py) decken konkurrierendes Schreiben und die bestätigten fehlerhaften Eingaben nicht ab. Persistenz-, Wiederanlauf- und Lastnachweise fehlen teilweise. Eine grüne Suite erkennt Fehler im tatsächlich benutzten Pfad nicht zuverlässig.

#### Noch offen

- Repräsentative Lastprofile für parallele Suchanfragen auf größeren Beständen festlegen und damit das Suchverhalten prüfen. Vorhanden sind der Suchplanvergleich für den damaligen Bestand und ein Integrationstest mit sechs parallelen Upserts auf denselben Schlüssel. [TS-16](#ts-16--indexstrategie-passt-nicht-zu-allen-suchmetriken) · [Vector-Integrationstests](../tests/podman/test_vector_api.py#L173)
- Den Ende-zu-Ende-Fall zu einem versionierten, fachlich annotierten Referenzkorpus mit mehreren Dokumenten zur römischen Geschichte ausbauen. Der bestehende Test importiert ein Dokument mit Keyword-Anreicherung und prüft für eine beantwortbare Frage einen erwarteten Chunk und die Nennung Karthagos. Offen sind weitere annotierte Fragen mit einem eindeutigen Beleg, Fragen mit Belegen aus mehreren Passagen und unbeantwortbare Fragen bei vorhandenem, thematisch ähnlichem Kontext. [RAG-Ende-zu-Ende-Test](../tests/podman/test_rag_e2e.py#L90)
- Relevante Passagen je Frage über Dokument und Textstelle referenzieren und pro Importvariante den erzeugten Chunks zuordnen. Darauf aufbauend die Abdeckung der Referenzpassagen unter den ersten k Treffern vor und nach Reranking auswerten. Erwartete Kernaussagen und Belege hinterlegen und prüfen, ob Antworten auf unbeantwortbare Fragen die fehlende Grundlage benennen. Der vorhandene verkettete Evaluationstest prüft unter anderem die Erzeugung von Referenzdistanzen für einen einzelnen gespeicherten Chunk. [Evaluationstest](../tests/podman/test_rag_e2e.py#L183)

**Lösungsvorschlag**

Deterministische Schnittstellentests und Qualitätsläufe mit echten Modellen getrennt halten. Für jeden Qualitätslauf Korpusversion, Importkonfiguration und Set-ID, Suchmetrik und Treffergrenze sowie Modell- und Promptkonfiguration erfassen. Den Anteil gefundener Referenzpassagen unter den ersten k Treffern vor und nach optionalem Reranking ausweisen. Antworten anhand der belegten Kernaussagen, unbelegter Behauptungen und des Verhaltens bei unbeantwortbaren Fragen bewerten. Ergebnisse pro Frage und zusammengefasst über den Korpus ausgeben.

[Qualitätsprüfungen mit Referenzkorpus](8-1-testkonzept.md#qualitätsprüfungen-mit-referenzkorpus)

[Abnahmekriterien für den Import](8-4-importkonzept.md#849-einfuehrung-und-abnahme)

### TS-18 – Experimenteller Betriebsrahmen

**Status** · behoben

**Schweregrad** · P3 im lokalen Betrieb, P1 vor einer Exposition

**Problembeschreibung**

Die APIs starten Flask-Entwicklungsserver; Authentifizierung fehlt, Beispiel-DB-Zugangsdaten sind fest vorbelegt. Siehe [Startanleitung](../README.md), [Vector](../Vector/app.py), [RAG](../rag/app.py) und [Reranker](../reranker/app.py). Der dokumentierte lokale Experimentbetrieb ist nicht ohne weitere Maßnahmen auf Mehrbenutzer- oder exponierten Dauerbetrieb übertragbar.

**Lösungsvorschlag**

Die Randbedingung [Lokaler Betrieb](2-randbedingungen.md#21-technische-randbedingungen) legt den Einzelplatzbetrieb für Römer-RAG fest. Die [Startanleitung](../README.md#lokalen-stack-starten) bindet veröffentlichte Podman-Ports an IPv4-Loopback. RAG-API und Reranker kommunizieren innerhalb desselben Pods. Ollama ist gemäß [Kontextabgrenzung](3-kontextabgrenzung.md) ein externer Modelldienst. Für TS-18 zählt seine Erreichbarkeit durch die Projektkomponenten. Geeigneten Serverbetrieb, Zugangskontrolle und externe Geheimnisse erst bei konkretem Bedarf an Mehrbenutzerbetrieb oder Netzwerkfreigabe umsetzen und prüfen.

### TS-19 – Stiller Trefferverlust beim Reranking

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Der Reranker koppelt Dokumente und Modell-Scores per `zip`. Bei zu wenigen Scores fallen Dokumente still aus der Antwort. Die RAG-API prüft die vorhandenen Indizes, aber keine vollständige Zuordnung. Leere oder unvollständige Modellergebnisse können daher als reguläres Ergebnis erscheinen. Die Prüfung nicht endlicher Scores unterscheidet sich zwischen den RAG-Pfaden.

Der [Reranker](../reranker/app.py) prüft Modellscores vor der Sortierung. Der gemeinsame [RAG-Adapter](../rag/app.py) prüft alle zurückgegebenen Scores und Indizes vor der `top_k`-Auswahl. Ungültige Scores führen zu HTTP 502 im Schritt `reranking`. Leere Eingaben werden separat behandelt und getestet. Fehlende und überzählige Scores sind für den Betrieb mit dem Standardmodell als [Risiko R-04](11-1-risiken.md#r-04--fehlende-oder-überzählige-scores-beim-reranking) akzeptiert.

### TS-20 – Widersprüchliche Regeln für fehlenden Chunktext

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Die Vector-API akzeptiert fehlenden oder nullwertigen `chunktext` und kann `null` in Suchtreffern zurückgeben. Der RAG-Adapter verlangt pro Treffer einen String. Dadurch kann ein Treffer ohne Text im Schritt `retrieval` die gesamte Antwort mit HTTP 502 abbrechen, obwohl gültige Nachbartreffer vorliegen.

**Lösungsvorschlag**

Die Vector-API verlangt beim Schreiben einen nichtleeren String. Die Datenbank erzwingt dieselbe Regel mit `NOT NULL` und einem Check-Constraint für leere Strings und reine Kombinationen aus Leerzeichen, LF und CR. Das [Initialisierungsschema](../Vector/init.sql) enthält beide Constraints.

### TS-21 – Überschrittene Chunkgröße bei langen Passagen

**Status** · abgelehnt

**Schweregrad** · P2

**Problembeschreibung**

Absatz- und Satztrennung ohne Zeichen-Fallback kann bei langen, ungetrennten Passagen die konfigurierte Chunkgröße überschreiten. Die tatsächlichen Eingabelängen können dadurch von den Versuchsparametern abweichen. Betroffen ist die [Pipeline-Beispielkonfiguration ohne Fallback](../Ingest/experiments/snowflake-arctic-embed-v2.json).

**Entscheidung**

In der verlinkten Beispielkonfiguration gelten die 1.000 Zeichen ohne Zeichen-Fallback bewusst als Zielgröße. Lange Passagen ohne passende Absatz- oder Satzgrenze bleiben zusammen und dürfen die Zielgröße überschreiten.

### TS-22 – Veraltete Angaben in der Bausteinsicht

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Die Bausteinsicht nennt noch `snowflake-arctic-embed2` als RAG-Standardfilter und beschreibt das Schreiben als Löschen und Einfügen. Der Code verwendet standardmäßig das Set `snowflake-arctic-embed2-v2` und einen atomaren Upsert. Die Übersicht führt die alte Abweichung der Defaults noch als offenen Punkt. Die Ergänzung zu TS-03 bezeichnet die Transaktions- und Poolnebenläufigkeit weiterhin als offen, obwohl TS-06 abgeschlossen ist. [Bausteinsicht](5-bausteinsicht.md)

### TS-23 – Dokumentzugehörigkeit an das Format der Chunk-ID gekoppelt

**Status** · abgelehnt

**Schweregrad** · P2

**Problembeschreibung**

`make_chunks()` im [Import](../Ingest/pipeline.py) erzeugt IDs aus Dateistamm und laufender Nummer. `delete_chunks()` in der [Vector-API](../Vector/app.py) leitet Dokumentzugehörigkeit und Chunknummer aus dem Präfix und dem kanonischen numerischen Suffix dieser IDs ab. Neue Importstrategien mit einem anderen ID-Format erfordern dadurch Anpassungen am Import, an der Löschabfrage und gegebenenfalls am Umgang mit Bestandsdaten. [TS-05](#ts-05--chunk-identität-und-importabschluss) erfasst den bereits umgesetzten Importabschluss, [R-02](11-1-risiken.md#r-02-dateistamm-als-dokumentidentitaet) das akzeptierte Kollisionsrisiko bei gleichen Dateistämmen.

**Lösungsvorschlag**

Dokumentzugehörigkeit und Chunkreihenfolge als explizite Merkmale im Regelwerk für Speicherung und Löschung modellieren. Bei einer Umstellung vorhandene IDs und Set-Zuordnungen berücksichtigen und die Bereinigung für beide Datenstände absichern.

Das bestehende Format ist eine bewusste [Architekturentscheidung](9-architekturentscheidungen.md#94-herkunft-und-reihenfolge-in-der-chunk-id-abbilden).

### TS-24 – Treffer- und Kontextregeln in mehreren RAG-HTTP-Handlern

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

In der [RAG-API](../rag/app.py) filtern `process_request()`, `evaluate_rerank()` und `evaluate_generate()` leere Treffertexte separat. `process_request()` und `evaluate_generate()` bilden jeweils den Kontext und behandeln fehlenden Kontext im HTTP-Handler. Die Providerfunktionen werden bereits gemeinsam genutzt. Eine neue Auswahl- oder Kontextstrategie muss trotzdem in mehreren Endpunkten eingearbeitet werden. Das erschwert konsistente Vergleiche zwischen dem regulären Ablauf und der schrittweisen Evaluation.

**Lösungsvorschlag**

Gemeinsame Trefferaufbereitung und Kontextbildung unabhängig von Flask ausführen. HTTP-Handler übernehmen Eingabe und Ausgabe entsprechend den Vorgaben ihrer jeweiligen HTTP-Schnittstelle.

### TS-25 – Importablauf mit Transport, Artefakten und CLI-Ausgabe verflochten

**Status** · abgelehnt

**Schweregrad** · P3

**Problembeschreibung**

`run()` in der [Importpipeline](../Ingest/pipeline.py) steuert Anreicherung, Embedding, Speicherung und Wiederaufnahme. Dieselbe Funktion liest Zeitlimits aus der Umgebung, schreibt lokale Artefakte, sendet Vector-HTTP-Anfragen, prüft deren konkrete Antwortfelder und formatiert die Wiederaufnahmeanweisung für `stderr`. Änderungen an den Vorgaben für die Speicherung, am Artefaktziel oder an der Bedienung greifen damit direkt in die Orchestrierung ein. [TS-12](#ts-12--unvollständige-adapter-und-ungenutzte-konfiguration) erfasst Provideradapter und deren Ergebnistypen.

**Bewertung**

Im [lokalen Einzelplatzbetrieb](2-randbedingungen.md#21-technische-randbedingungen) ist das Betriebsrisiko gering. Wer den Import startet, setzt ihn mit derselben Eingabe und unveränderter Importkonfiguration beim ersten unbestätigten Chunk fort. Bei verlorener Speicherbestätigung kann der Chunk per Upsert erneut gespeichert werden. Die Kopplung erhöht vor allem den Wartungsaufwand bei späteren Änderungen am Speicherzugriff, an der Artefaktausgabe oder an der CLI. Dieser Aufwand wird akzeptiert, daher ist der vorgeschlagene Umbau verworfen. Die Speicherregeln und das Restrisiko beschreibt der [Baustein Dokumentimport](5-bausteinsicht.md#531-dokumentimport).

**Lösungsvorschlag**

Speicherzugriff, Artefaktausgabe und CLI-Darstellung über eigene Schnittstellen anbinden. Der Importablauf bestimmt die Reihenfolge und liefert die Wiederaufnahmeinformationen als Ergebnis.

### TS-26 – Vector-Suchhandler vermischt HTTP-Verarbeitung und Persistenz

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

`search_vectors()` in der [Vector-API](../Vector/app.py) verarbeitet HTTP-Eingaben, wählt den pgvector-Operator, führt SQL aus und serialisiert die Treffer als JSON-Antwort. Die Transaktion ist bereits gekapselt. Weitere Suchstrategien oder Änderungen am Rückgabeformat betreffen trotzdem dieselbe Funktion. Die öffentlich sichtbaren Vorgaben für Vektoreingaben und Suchtreffer sind bereits in [TS-11](#ts-11--widersprüchliche-und-datenbanknahe-vorgaben-für-vektoreingaben-und-suchtreffer) erfasst.

**Lösungsvorschlag**

`search_vector_hits()` bündelt die Wahl des pgvector-Operators, die SQL-Abfrage und die Aufbereitung der Datenbanktreffer. `search_vectors()` validiert die HTTP-Anfrage und gibt die Treffer nach Abschluss der Transaktion als JSON aus.

### TS-27 – Schreibregeln lassen für die Suche ungeeignete Vektoren zu

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

`POST /vectors` akzeptiert Nullvektoren, solange das für Schreibanfragen undokumentierte Feld `metric` fehlt. Ein solcher gespeicherter Vektor hat keine definierte Cosinus-Ähnlichkeit und beeinträchtigt Vergleiche mit euklidischen Versuchen. Außerdem prüft `parse_vector()` Endlichkeit in Python, aber keinen Wertebereich des Speicherformats. Eine Komponente wie `1e100` passiert die Prüfung, obwohl sie im binären 32-Bit-Gleitkommaformat nicht endlich darstellbar ist. Der Fehler verschiebt sich in den Datenbankzugriff. Betroffen sind [Vector-API](../Vector/app.py), [gemeinsame Vektorvalidierung](../rag_common/vector_contract.py) und [Schema](../Vector/init.sql).

**Lösungsvorschlag**

Die gemeinsame Validierung erhält die erwartete Länge als Parameter und prüft Schreib- und Suchvektoren vor dem Datenbankzugriff auf endliche `float32`-Darstellung. Die aktuelle Tabelle verwendet `VECTOR(1024)`. Beim Schreiben und bei der Cosinus-Suche muss nach der Konvertierung mindestens eine Komponente ungleich null sein. Euklidische Suchanfragen dürfen Nullvektoren verwenden. Die Regel greift bei neuen API-Anfragen.

[Regeln für Speicherung und Suche](5-bausteinsicht.md#regeln-für-speicherung-und-suche) · [Grenzfallprüfungen für Speicherung und Suche](8-1-testkonzept.md#grenzfälle-für-speicherung-und-suche)

### TS-28 – Unterschiedliche Leertextregeln beim Schreiben und bei der Kontextbildung

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Import, Vector-Schreibendpunkt und Datenbank akzeptieren reine Tabulatoren als Chunktext. `usable_hits()` filtert denselben Text mit `str.strip()` als leer. Solche gespeicherten Chunks können Trefferplätze belegen und vor dem Reranking oder der Generierung entfallen. Bei ausschließlich solchen Treffern liefert RAG `no_context`. TS-20 erfasst die inzwischen korrigierte Regel für Nullwerte. [Import](../Ingest/pipeline.py), [Vector-API](../Vector/app.py), [Schema](../Vector/init.sql), [Trefferregeln](../rag_common/rag_results.py)

**Lösungsvorschlag**

Die Zeichenmenge für Leertext verbindlich definieren, die Prüfung an Import-, Speicher- und Kontextgrenze darauf abstimmen und betroffene Bestandsdaten vor einer Schemaänderung ermitteln.

[Regeln für Speicherung und Suche](5-bausteinsicht.md#regeln-für-speicherung-und-suche) · [Grenzfallprüfungen für Speicherung und Suche](8-1-testkonzept.md#grenzfälle-für-speicherung-und-suche)

### TS-29 – Evaluationsschritte validieren fachfremde Optionen

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

`parse_rag_options()` validiert an allen RAG-Endpunkten dieselbe Mischung aus Such-, Reranking- und Generierungsoptionen. Dadurch liefert `/evaluate/generate` etwa für eine ungültige `metric`, `top_k` oder `reranker` HTTP 400, obwohl der Schritt diese Felder für die Generierung nicht liest. `/evaluate/retrieve` reicht Generierungs- und Rerankingoptionen für `next_request` durch. `/process` ignoriert benutzerdefinierte Promptfelder, die die Evaluation verarbeitet. Eine Änderung an den Vorgaben für die Suche kann so unabhängige Generierungsaufrufe beeinflussen. [HTTP-Handler](../rag/app.py), [dokumentierte Evaluationsschnittstelle](../README.md#einzelne-rag-schritte-evaluieren)

**Lösungsvorschlag**

Je Verarbeitungsschritt die eigenen Eingaben festlegen und zusätzliche Felder ignorieren. Aufrufer stellen Folgeanfragen aus Schrittergebnissen und Versuchsoptionen zusammen.

[Eingaben und Ausgaben der RAG-Endpunkte](5-bausteinsicht.md#eingaben-und-ausgaben-der-rag-endpunkte) · [Grenzfallprüfungen für RAG und CLI](8-1-testkonzept.md#grenzfälle-für-rag-und-cli)

### TS-30 – Trefferformat überschreitet die Grenze zwischen Vektorsuche und RAG

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Die Vector-Suche liefert aus der Cursorbeschreibung abgeleitete Objekte mit interner Zeilen-ID `id`. `retrieve_hits()` prüft nur `chunk_id` und `chunktext`. Die Evaluation übernimmt die übrigen Felder in `results` und `next_request`, während `/process` Treffer auf zwei Felder reduziert. Zusätzliche SQL-Spalten können damit die öffentliche Evaluationsschnittstelle verändern, und ein fehlendes oder typfalsches `distance`-Feld bleibt unbemerkt. [Vector-API](../Vector/app.py), [Retrieval-Adapter](../rag/retrieval.py), [RAG-HTTP-Schnittstelle](../rag/app.py)

**Lösungsvorschlag**

Ein explizites Suchtrefferformat an der Vector-Grenze serialisieren. Im RAG-Adapter die benötigten Felder einschließlich Diagnostik prüfen und in das RAG-Treffermodell übersetzen. Bestehende Ausgabefelder bei der Umstellung berücksichtigen.

[Eingaben und Ausgaben der RAG-Endpunkte](5-bausteinsicht.md#eingaben-und-ausgaben-der-rag-endpunkte) · [Grenzfallprüfungen für RAG und CLI](8-1-testkonzept.md#grenzfälle-für-rag-und-cli)

### TS-31 – Vector-CRUD-Handler koppeln HTTP und PostgreSQL

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

`count_chunks()`, `get_chunk()`, `upsert_chunk()`, `delete_chunks()` und `find_chunks()` verbinden Requestvalidierung, SQL und JSON-Ausgabe in den Route-Funktionen. Beim Einzelabruf wird auch der HTTP-404-Fall im Transaktionsblock entschieden. Eine Änderung an Datenbankabfragen oder Ergebnistypen berührt damit die HTTP-Schicht. Die in TS-26 erledigte Trennung betrifft den Vektorsuchhandler. [Vector-API](../Vector/app.py)

**Lösungsvorschlag**

Separate Funktionen führen die Datenbankoperationen für Zählung, Einzelabruf, Upsert, Löschung und Textsuche aus. Die HTTP-Handler validieren die Eingaben und erzeugen die öffentlichen Antworten nach Abschluss der Transaktion.

[Regeln für Speicherung und Suche](5-bausteinsicht.md#regeln-für-speicherung-und-suche) · [Grenzfallprüfungen für Speicherung und Suche](8-1-testkonzept.md#grenzfälle-für-speicherung-und-suche)

### TS-32 – CLI-Konfiguration hat mehrere Stellen für Dienstadressen und Defaults

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

`interact.py` nutzt `RAG_API_URL` einschließlich Endpunkt und sendet Set-ID, Antwortmodell und Rerankermodell auch ohne explizite CLI-Option. `analyze.py` nutzt `RAG_API_BASE_URL` und überlässt nicht angegebene Set- und Antwortmodellwerte dem Server. Eine gemeinsame Zielumgebung muss zweimal konfiguriert werden. Bei getrennten Client- und Serverumgebungen können Abfrage und Analyse trotz gleicher Frage unterschiedliche Sets oder Modelle nutzen. Die dokumentierten CLI-Vorgaben für Metrik und Reranking-Tiefe sind davon unabhängig. [Abfrage-CLI](../interact.py), [Analyse-CLI](../analyze.py), [Dienstkonfiguration](../rag/embedding_config.py)

**Lösungsvorschlag**

Beide CLI-Werkzeuge verwenden ausschließlich `RAG_API_BASE_URL` für die Adresse des RAG-Dienstes. Der Dienst übernimmt ausgelassene Set- und Modellwerte bei RAG-Aufrufen. Die CLI sendet ihre Versuchsparameter für Metrik, Trefferzahl und gegebenenfalls Reranking-Tiefe. Für direkte Vector-Aufrufe gilt bei fehlender expliziter Set-ID der lokale Set-Standard.

[Konfiguration der CLI-Werkzeuge](5-bausteinsicht.md#konfiguration-der-cli-werkzeuge) · [Grenzfallprüfungen für RAG und CLI](8-1-testkonzept.md#grenzfälle-für-rag-und-cli)

### TS-33 – Import-Strategieregister erfüllt die Vorgaben für neue Strategien nur teilweise

**Status** · behoben

**Schweregrad** · P3

**Problembeschreibung**

`CHUNKERS` dient beim Import als Dispatch, während `resolve_config()` Namen, Parameter und Defaults direkt auf `recursive` festlegt. Ein zusätzlicher Registry-Eintrag bleibt über die normalen Einstiegspunkte unerreichbar. `ENRICHERS` wird zur Auswahl und Namensprüfung genutzt, doch die Konfiguration und Artefaktvalidierung unterscheiden fest zwischen `keywords` und dem Pfad für leere Anreicherung. Neue Strategien mit eigenen Parametern oder nichtleeren Ergebnissen benötigen Änderungen an mehreren Stellen. [Importpipeline](../Ingest/pipeline.py)

**Lösungsvorschlag**

Die Registereinträge bündeln Ausführung und Parameterauflösung einschließlich Defaults. Anreicherungsstrategien legen zusätzlich fest, welche Ergebnisse zulässig sind. Einzelstufen und Komplettimport verwenden diese Einträge für Konfiguration, Ausführung und Artefaktprüfung.

[Vorgaben für Importstrategien](8-4-importkonzept.md#vorgaben-für-importstrategien) · [Grenzfallprüfungen für Importstrategien](8-1-testkonzept.md#grenzfälle-für-importstrategien)

### TS-34 – Ungenutzte Rückgabewerte und Varianten an internen Schnittstellen

**Status** · behoben

**Schweregrad** · P3

**Problembeschreibung**

Die Keyword-Promptfunktionen liefern einen dritten Tupelwert, den `keywords()` verwirft. Die Eingabefrage von `keywords-v1` ist bereits im zweiten Wert enthalten. `rerank_results()` bietet über `with_scores` einen optionalen Rückgabemodus, obwohl der einzige Aufrufer im Produktivcode immer Scores anfordert. Beide Schnittstellen versprechen Varianten ohne belegten Verbraucher im aktiven Verarbeitungspfad. [Keyword-Prompt](../Ingest/utils/keywords.py), [Importpipeline](../Ingest/pipeline.py), [Reranking-Adapter](../rag/reranking.py)

**Lösungsvorschlag**

Die Keyword-Promptfunktionen auf Systemprompt und Nutzeranfrage als Rückgabewerte beschränken und `keywords()` entsprechend anpassen.

Den Rückgabemodus `with_scores` über `select_hits()` für beide Aufrufer zugänglich machen. Bei aktivem Reranking gibt `/evaluate/rerank` weiterhin `rerank_score` und `original_index` zu jedem ausgewählten Treffer zurück. `/process` gibt nur die sortierten, ausgewählten Treffer an die Generierung weiter. Die gemeinsame Validierung prüft in beiden Pfaden die Eingabeindizes und die Endlichkeit aller gelieferten Scores vor der `top_k`-Auswahl. Ungültige Indizes oder Scores führen weiterhin zu HTTP 502. Beide Pfade über ihre HTTP-Endpunkte prüfen. [Fehlerkonzept](8-3-error-handling.md)

[Vorgaben für Importstrategien](8-4-importkonzept.md#vorgaben-für-importstrategien) · [Grenzfallprüfungen für Importstrategien](8-1-testkonzept.md#grenzfälle-für-importstrategien) · [Eingaben und Ausgaben der RAG-Endpunkte](5-bausteinsicht.md#eingaben-und-ausgaben-der-rag-endpunkte)

### TS-35 – Retrieval-Zeitmessung endet vor der Textfilterung

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

`POST /process` erfasst `timings.retrieval_duration` direkt nach `retrieve_hits()`. Erst danach entfernt `select_hits()` leere Treffertexte. Die Laufzeitsicht zählt diese Filterung zur Retrievalzeit. Bei Laufzeitvergleichen fehlt damit ein Teil der vorgesehenen Messstrecke. [Laufzeitmessung](6-laufzeitsicht.md#laufzeitmessung) · [RAG-Handler](../rag/app.py) · [Trefferauswahl](../rag/reranking.py)

**Lösungsvorschlag**

Die Retrievalzeit bis zum Abschluss der Textfilterung messen. Die Messgrenze über `/process` für leere und nutzbare Treffer prüfen. Optionales Reranking bleibt außerhalb der Retrievalzeit.

### TS-36 – Fehler und Wiederholungen sind in Dienstlogs nur teilweise korrelierbar

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Der RAG-Providertransport erhält die Request-ID für den ausgehenden Aufruf, protokolliert beim Retry aber nur den Verarbeitungsschritt und die Versuchsnummer. Der gemeinsame HTTP-Fehlerhandler erzeugt für erwartete Problemantworten kein entsprechendes Diagnoseereignis. Bei parallelen Anfragen lassen sich Wiederholungen und erwartete Abhängigkeitsfehler daher nur teilweise einem konkreten Aufruf zuordnen. [Diagnosevorgaben](8-3-error-handling.md#837-diagnose-und-betriebszustand) · [Providertransport](../rag/transport.py) · [HTTP-Fehlerhandler](../rag_common/http_errors.py)

**Lösungsvorschlag**

Retry- und Fehlerereignisse an der jeweils verantwortlichen Grenze mit den vorgesehenen Diagnosefeldern protokollieren. Die Korrelation eines Retries und eines erwarteten Abhängigkeitsfehlers über die Request-ID prüfen und doppelte Protokollierung vermeiden.

### TS-37 – Wiederaufnahmehinweis des Imports lässt das Ausgabeverzeichnis aus

**Status** · behoben

**Schweregrad** · P1

**Problembeschreibung**

Nach einem Fehler in der Anreicherung, beim Embedding, beim Speichern oder bei der Bereinigung nennt die Pipeline nur die nächste Chunknummer und `--start`. Das Ausgabeverzeichnis wurde zu diesem Zeitpunkt bereits angelegt. Wer den ursprünglichen Befehl nur um `--start` ergänzt, erhält im Setup einen `FileExistsError` und erneut denselben Fortsetzungshinweis. Das betrifft auch die Wiederaufnahme nach einem reinen Bereinigungsfehler. [Importpipeline](../Ingest/pipeline.py) · [Wiederaufnahme](8-4-importkonzept.md#848-fehler-wiederaufnahme-und-metriken)

**Lösungsvorschlag**

Den Fortsetzungshinweis um die erforderliche Wahl eines neuen `--output-dir` ergänzen. Ein bereits vorhandenes Ziel im Setup mit einer eigenen Meldung erklären. Den Hinweis und den erfolgreichen Folgeaufruf nach einem simulierten Fehler über den CLI-Einstieg prüfen.

### TS-38 – Unterschiedliche Ollama-Schnittstellen für Dokument- und Fragevektoren

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

Der Dokumentimport sendet `prompt` an `/api/embeddings` und erwartet `embedding`. RAG sendet `input` und `truncate: false` an `/api/embed` und liest `embeddings`. Der reguläre Betrieb hängt damit von zwei Anfrage- und Antwortformaten ab. Die Ablehnung überlanger Eingaben wird nur für Fragen explizit angefordert. Das Verhalten für überlange Dokument-Chunks muss separat abgesichert werden, damit gespeicherter Text und tatsächlich eingebetteter Text bei Experimenten nachvollziehbar bleiben. [Dokumentembedding](../Ingest/pipeline.py) · [Frageembedding](../rag/embedding.py) · [Ollama-API für Embeddings](https://docs.ollama.com/api/embed)

**Lösungsvorschlag**

Das Verhalten bei Eingaben am Kontextlimit mit dem im Projekt eingesetzten Ollama und den verwendeten Embeddingmodellen prüfen. Die Nutzung von `/api/embed` für den Import bewerten und dabei das Verhalten für Überlänge, die Vergleichbarkeit mit bestehenden Vektoren und die Behandlung vorhandener Sets klären.

### TS-39 – Ein abgebrochener CLI-Export kann das letzte Ergebnis beschädigen

**Status** · behoben

**Schweregrad** · P2

**Problembeschreibung**

`interact.py` öffnet `search_results.json` direkt im Schreibmodus. Das kürzt eine vorhandene Datei vor der Serialisierung. Ein Schreibfehler nach dem Öffnen kann das vorherige Ergebnis durch unvollständiges JSON ersetzen. Die CLI meldet den Exportfehler, das vorherige Ergebnis ist zu diesem Zeitpunkt bereits verloren. [Abfrage-CLI](../interact.py) · [Verhalten des Exports](../README.md)

**Lösungsvorschlag**

Den Export zunächst in eine temporäre Datei im Zielverzeichnis schreiben und das Ziel nach erfolgreichem Abschluss atomar ersetzen. Die atomare Artefaktablage des Imports zeigt das entsprechende Verfahren. Im CLI-Test bei einem Schreibfehler den vorherigen Dateiinhalt und den Fehler-Exitcode prüfen. [Artefaktablage](../Ingest/pipeline.py)

### TS-40 – Generierte Python-Dateien und lokale Ausgaben verschmutzen den Arbeitsbaum

**Status** · behoben

**Schweregrad** · P3

**Problembeschreibung**

Die projektweite `.gitignore` enthält keine Regeln für `__pycache__`, `*.pyc` oder den standardmäßig erzeugten CLI-Export im Projektstamm. Ein Import von Python-Modulen oder eine reguläre CLI-Abfrage kann dadurch generierte Dateien im Git-Status hinterlassen. Python-Bytecode steht bereits im Git-Index. Das erschwert es, tatsächliche Quellcodeänderungen von lokalen Laufzeitausgaben zu unterscheiden. [Ignore-Regeln](../.gitignore) · [Abfrage-CLI](../interact.py)

**Lösungsvorschlag**

Gezielte Ignore-Regeln für Python-Bytecode und den lokalen Standardexport ergänzen. Bereits erfassten Bytecode gezielt aus der Versionsverwaltung entfernen. Bei JSON-Dateien zunächst prüfen, welche als Testdaten oder Beispiel zum Projekt gehören.
