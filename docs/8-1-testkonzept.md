<!--

purpose: "Systemübergreifende Teststrategie mit Teststufen, Isolation und Abdeckung wichtiger Schnittstellenvorgaben."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Je Teststufe erläutern, was sie prüft, welche Abhängigkeiten sie braucht und wie Testdaten und Betriebsdaten getrennt werden. Stabile Aufrufoptionen und Testdateien dürfen als Referenz zu den Prüfvorgaben stehen."
  - "Qualitätsanforderungen und ihre Erfolgskriterien in Kapitel 10 pflegen. Testtopologie steht in Kapitel 7, konkrete Prüfergebnisse im Changelog."
  - "Dieses Kapitel als Soll-Definition für Teststufen, Prüffälle und Abnahmekriterien pflegen. Prüfumfang und erwartete Ergebnisse als Vorgaben formulieren."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# Testkonzept für den Podman-Betrieb

Dieses Kapitel legt fest, welche Prüfungen Import, Datenhaltung, Schnittstellen und das Zusammenspiel der Dienste absichern müssen. Die [Bausteinsicht](5-bausteinsicht.md) beschreibt die Komponenten, die [Laufzeitsicht](6-laufzeitsicht.md) ihre Aufrufe und Ollama-Netzwerkgrenzen.

## Teststufen und Ausführung

| Stufe | Prüfumfang | Voraussetzungen |
|---|---|---|
| Unit- und Schnittstellentests | Chunking, Ein- und Ausgaben der Adapter, Fehlerpfade und Ablauf mit Testdoubles | Python |
| Podman-Standardintegration | Image-Build, PostgreSQL/pgvector, Vector-API, Importfehler und Backup-Wiederherstellung | Gestartete Podman-Machine |
| Optionale Integration | RAG-HTTP, Reranker-Modellwahl und echte Ollama-Embeddings beziehungsweise Keyword-Anreicherung | Dienste und Modelle gemäß gewählter Testgruppe |
| Ende zu Ende | Kleinkorpus, Retrieval, Generierung und Evaluation mit echten Modellen | RAG-Testcontainer und Host-Ollama, für Reranking zusätzlich der Reranker |
| Monitoring-Regression | Eindeutige Grafana-Zeilen je Versuch, Timeout-Dauer aus Sicht der RAG-API und bereinigte Fehlerbeschreibungen im Trace | Vorhandener Monitoring-Pod, Chromium-Browser und Grafana-Zugang. [Expliziter Testaufruf](../README.md#monitoring-regressionstest-ausführen) |

### Vorabprüfung für Integrationsläufe

Vor dem Lauf die Voraussetzungen der ausgewählten Testgruppen prüfen.

- **Containerbasierte Gruppen:** Mit `podman info` aus derselben Ausführungsumgebung prüfen, ob Podman erreichbar ist. Die Test-Fixture startet die isolierten Testdienste und wartet auf deren Bereitschaft.
- **Gruppen mit Host-Ollama:** Prüfen, ob der konfigurierte Ollama-Endpunkt antwortet und die benötigten Modelle verfügbar sind. Für RAG-Ende-zu-Ende-Läufe zusätzlich die Erreichbarkeit aus dem Container prüfen.
- **Monitoring-Regression:** Prüfen, ob Grafana und die Tempo-Datenquelle im vorhandenen Monitoring-Pod bereit sind und sich das Dashboard mit dem vorgesehenen Grafana-Zugang öffnen lässt.

Ausführung aus dem Projektstamm:

```powershell
python -m pip install -r tests/podman/requirements.txt
# Nur Unit-Tests
python -m pytest -c tests/pytest.ini tests/unit
# Standard-Integration
python -m pytest -c tests/pytest.ini tests/podman
# Optionale Dienste
python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker
python -m pytest -c tests/pytest.ini tests/podman --include-ollama
# Unit- und alle Integrationstests
python -m pytest -c tests/pytest.ini tests --all
# Nur containerfreie Tests
python -m pytest -c tests/pytest.ini tests --no-podman
# Ressourcen zur Fehlersuche behalten
python -m pytest -c tests/pytest.ini tests --all --keep-podman
```

`--include-rag --include-ollama` aktiviert den RAG-Ende-zu-Ende-Test ohne Reranking. Für die E2E-Pfade mit Reranking ist zusätzlich `--include-reranker` erforderlich. E2E verwendet `snowflake-arctic-embed2` und `phi3:mini`. Für die Keyword-Anreicherung im Grundfall und in den Keyword-Importtests benötigt Host-Ollama zusätzlich `gemma3:4b`. `--all` aktiviert alle optionalen Gruppen. `--no-podman` überspringt Container-Tests. Ein gleichzeitig ausdrücklich aktivierter Host-Ollama-Test kann weiterhin laufen. Setup und Modellbereitstellung beschreibt das [README](../README.md).

## Isolierter Testbetrieb

Containerbasierte Tests verwenden pro Sitzung einen isolierten Pod mit eigener Datenbank und eigenem Volume. Container-, Image- und Datenkennungen enthalten eine eindeutige Test-ID. Die Fixture entfernt ihre Ressourcen am Ende, außer bei `--keep-podman`. Manuell genutzte Volumes und Bestandsdaten bleiben dem Testlauf entzogen. Die [Verteilungssicht](7-verteilungssicht.md) beschreibt die Testtopologie.

Podman vergibt dynamische Hostports für die APIs. Die Fixture liest sie am Infrastrukturcontainer aus. PostgreSQL benötigt keinen Hostport. Die RAG-API verwendet innerhalb des Test-Pods `VECTOR_API_URL=http://127.0.0.1:5500/search`. `tests/unit/test_podman_stack_config.py` prüft diese Konfiguration containerfrei. Die Fixture gibt bei Startproblemen Containerstatus und Logs aus.

Ollama ist ein externer, mit dem regulären Betrieb geteilter Host-Dienst. Der eigenständige Embedding-Test benötigt weder Pod noch Testvolume. Für RAG-E2E muss der Modellserver vom Host und aus dem Container erreichbar sein. Die Fixture prüft die benötigten Modelle und berücksichtigt `OLLAMA_HOST_URL` und `OLLAMA_CONTAINER_URL`. Die automatische Ermittlung und ihre WSL-Gateway-, Cache- und Fehlerpfade prüft `tests/unit/test_ollama_endpoint.py`.

Der separat aufgerufene Monitoring-Regressionstest verwendet einen eigenen RAG-Testcontainer mit kontrollierten HTTP-Upstreams und ein temporäres Browserprofil. Er liest Dashboard und Traces über den vorhandenen Monitoring-Pod. Seine eigenen Traces bleiben nach dem Test gemäß der konfigurierten Aufbewahrungsdauer verfügbar.

## Abnahme von Querschnittsverträgen

Bei Änderungen an einer bausteinübergreifenden Vorgabe und bei der Rekonstruktion betroffener Bausteine ist der Prüfumfang vor der Umsetzung aus dem zuständigen Soll-Kapitel abzuleiten. Für jede Vorgabe muss der Abnahmenachweis erkennen lassen, **welcher Baustein über welchen regulären Einstieg** geprüft wird, welche Konfiguration oder Betriebsvariante gilt und welche Wirkung an der zuständigen Grenze zu beobachten ist. Dazu gehören die betroffenen Aufrufer und Ausgaben sowie vereinbarte Seiteneffekte oder deren Ausbleiben.

- **Geltungsbereich abdecken.** Jeder betroffene Baustein und jeder Einstieg, für den der Vertrag eine eigene beobachtbare Garantie zusichert, muss im Nachweis enthalten sein. Gemeinsame Fälle können parametrisiert werden. Relevante Varianten und Ausnahmen, etwa unterschiedliche Startpfade, Konfigurationen oder Abhängigkeiten, sind durch passende Fälle abzudecken. Bei einer systemweiten Zusicherung müssen auch Nebenpfade wie Verwaltungsendpunkte oder direkte Aufrufe einbezogen werden, soweit sie zum Vertrag gehören.
- **Garantien bei Umbauten erhalten.** Für zusammengeführte, ersetzte oder entfernte Implementierungen ist jede weiterhin geltende Garantie am künftig zuständigen Einstieg zu prüfen. Erfolgsfälle, kontrollierte Fehler und Grenzfälle müssen die jeweils zugesicherte Wirkung auslösen. Wenn der Vertrag den Umgang mit unterschiedlichen Ursachen festlegt, ist jede relevante Ursache gezielt auszulösen.
- **Die wirksame Grenze prüfen.** Unit-Tests sichern gemeinsame Regeln und kontrollierbare Fehlerursachen ab. Hängt eine Garantie von Startkonfiguration, Image-Build oder dem Zusammenspiel von Diensten ab, ist sie zusätzlich über den regulären Einstieg im isolierten Podman-Betrieb zu prüfen. Maßgeblich ist die Ausgabe oder Wirkung an der tatsächlich vorgesehenen Grenze, etwa die HTTP-Antwort beim Aufrufer, der gespeicherte Zustand, das Ereignis im Containerlog oder der Messwert an der vorgesehenen Abfrage.
- **Abdeckung nachweisen.** Der Prüfnachweis muss die ausgeführten Fälle mit ihrem Geltungsbereich und ihrer Teststufe nennen. Offene Fälle und fehlende Laufzeitnachweise sind auszuweisen. Historische Ergebnisse stehen im Changelog.

## Automatisierte Prüffälle

Die folgenden Prüffälle legen die erforderliche Abdeckung fest. Grenzfälle für Änderungen an Schnittstellen sind über die regulären HTTP- oder CLI-Einstiege abzusichern. Genannte Testdateien helfen bei der Zuordnung.

### PostgreSQL und Vector-API

Unit-Tests sichern SQL-Parameter, Commit, Rollback und Poolfehler mit Testdoubles für PostgreSQL-Pool und Cursor ab (`tests/unit/test_vector_api_unit.py`). In der Podman-Integration sind HTTP-Schreiben und -Lesen, stabile IDs bei parallelen Upserts, Variantenisolation, setgebundene Suche mit L2 und Cosinus sowie `ILIKE` auf `chunktext` zu prüfen (`tests/podman/test_vector_api.py`). Dieselbe Chunk-ID in zwei Sets sichert die Trennung bei Einzelabruf und Suche ab. Unit-Tests sichern HTTP 400 bei Listenstrings im Feld `vector` und bei fehlender verpflichtender Set-ID vor dem Datenbankzugriff ab. Sie prüfen außerdem, dass `embedding` in Query-Parametern und JSON ignoriert wird und eine verpflichtende Set-ID weiterhin angegeben werden muss. Die Tests verwenden Vektoren mit 1024 Komponenten und prüfen beim Einzelabruf und bei der Suche, dass `include_vector` den Vektor als JSON-Zahlenliste liefert. `DELETE /chunks` wird mit gleichen Grenzen und einem inklusiven Bereich geprüft, der die Dezimalgrenze zwischen 9 und 10 überschreitet.

Der Wiederanlauftest startet die API in einem zusätzlichen isolierten Pod vor PostgreSQL. Er prüft Laufzeitinformationen ohne Datenbank und den Health-Status HTTP 503. Nach dem Datenbankstart speichert er einen Chunk, erstellt den PostgreSQL-Container mit demselben eigenen Testvolume neu und prüft, dass der Chunk ohne Neustart der API abrufbar und per Vektorsuche auffindbar bleibt. Der Test räumt Pod und Volume auch bei Fehlern auf.

Für die Backup-Prüfung ist ein Schema-Dump in einer separaten Testdatenbank wiederherzustellen. Die Prüfung muss die wiederhergestellte Zeile einschließlich Vektor sowie die Constraints für Chunktext und eindeutige Chunk-IDs je Set abdecken (`tests/podman/test_vector_backup.py`).

#### Grenzfälle für Speicherung und Suche

- **Vektorlänge, Werte und Norm (Schnittstellentest und Podman-Standardintegration).** Eine falsche Länge oder eine Komponente von `1e100` ergibt beim Schreiben und Suchen HTTP 400 vor dem Datenbankzugriff. Ein Nullvektor und ein Vektor, der nach `float32`-Konvertierung nur Nullen enthält, ergeben beim Schreiben und bei der Cosinus-Suche HTTP 400. Eine gültige Liste lässt sich in pgvector speichern und mit einem euklidischen Nullvektor suchen.
- **Leertext und Kontext (Schnittstellentest und Podman-Standardintegration mit Prüfung der RAG-Kontextaufbereitung).** Reine Tabulatoren und gemischter Whitespace werden an den Schreibgrenzen zurückgewiesen. Text mit sichtbaren Zeichen und umgebendem Whitespace bleibt nach Schreiben und Retrieval als Kontext nutzbar. Ein direkter Schreibversuch in einer isolierten Datenbank prüft das Schema.
- **Einzelabruf und Transaktion (Vector-Schnittstellentest und bei SQL-Änderungen Podman-Standardintegration).** Einzelabruf mit und ohne vorhandenen Datensatz liefert über HTTP das vereinbarte Trefferformat beziehungsweise HTTP 404. Die Persistenzoperation liefert das fachliche Ergebnis und schließt die Transaktion wie vereinbart ab.

### Dokumentimport

Unit-Tests müssen UTF-8, Reihenfolge, Splitter-Konfiguration, Chunkgrenzen und Overlap absichern (`tests/unit/test_chunking.py`). Für die Importpipeline sind der CLI-Einstieg, lange ungetrennte Passagen, die Wiederverwendung von Artefakten, Modell- und Promptvarianten und derselbe angereicherte Text beim Embedding und Speichern zu prüfen (`tests/unit/test_import_pipeline.py`). Bei Fehlern im Embedding, Einzelwrite oder Bereinigung prüft der Test die ausgegebene Chunknummer und den erneuten Aufruf mit `--start`. Ungültige Providervektoren werden vor Speicherung abgefangen.

Die Standardintegration in `tests/podman/test_import_pipeline_integration.py` prüft den sichtbaren Teilstand nach Abbruch, die Fortsetzung mit `--start` und die nachfolgende Löschung oberhalb der letzten Chunknummer. Andere Sets und Dokumente dienen als Kontrollfälle. Mit `--include-ollama` prüft dieselbe Datei Keyword-Anreicherung aus einem Chunk-Artefakt, Provider-Metriken, Import aus dem Anreicherungsartefakt, Speicherung und Rücksuche in den konfigurierten Sets. 

#### Grenzfälle für Importstrategien

- **Strategieauswahl und Rückgabewerte (Import-Schnittstellentest und Aufrufersuche).** Eine registrierte Strategie mit eigenen Parametern läuft über die Einzelstufe und den vollständigen Import. Passende Artefakte lassen sich wiederverwenden. Ungültige Parameter werden vor Providerzugriff abgewiesen. Bei Änderungen an Rückgabeformen prüft eine Aufrufersuche, welche Werte der aktive Pfad benötigt.

### RAG-API, CLI und Evaluation

Embedding, Retrieval, Kontextbildung und Generierung sind mit Testdoubles abzusichern (`tests/unit/test_rag_components.py`). Die Fälle umfassen die Set-Auswahl, ungültige Providerantworten, Fehler beim Retrieval, leeren Kontext, Metrikgrenzen, Reranking-Zuordnung und Grenzen für Wiederholungen. Tests mit kontrollierter monotoner Uhr prüfen Teil- und Gesamtzeiten einschließlich `no_context` und den Alias `generation_duration`/`total_duration`.

Die HTTP-Tests müssen für `/process` und `/evaluate/retrieve` prüfen, dass die Retrievalzeit die Textfilterung bei gemischten und ausschließlich leeren Treffern umfasst. Reranking liegt außerhalb dieser Messung. Ein direkter Aufruf von `/evaluate/rerank` muss die übergebenen Texte einschließlich leerer Texte in Eingabereihenfolge an den Provider weitergeben. Die Zuordnung der Scores zu den ursprünglichen Indizes ist auch mit dem regulären Reranker zu prüfen. Bei `top_k: 0` gibt der Endpunkt die Treffer direkt zurück. Fehlende oder abweichende Modellkennungen ergeben an den betroffenen RAG-Einstiegen HTTP 502. Fehler an der Schreib- und Bereinigungsgrenze des Imports sind anhand der Request-ID zu korrelieren.

CLI-Tests müssen die Delegation in einem API-Aufruf, Modell- und Reranking-Parameter, getrennte ursprüngliche und ausgewählte Treffer, Export und Anzeige, CLI-Fehler und Zeitlimits abdecken (`tests/unit/test_interact.py`). Die Eingabevalidierung ist am HTTP-Endpunkt zu prüfen (`tests/podman/test_rag_api.py`).

Im RAG-Ende-zu-Ende-Grundfall ist `tests/podman/fixtures/early_rome.txt` über `Ingest.pipeline` mit Keyword-Anreicherung und echten Ollama-Embeddings zu importieren (`tests/podman/test_rag_e2e.py`). Zu prüfen sind der gespeicherte angereicherte Chunktext, der erwartete Quellabschnitt, Karthago als Antwortinhalt und die Laufzeit- und Generierungsmetriken. Der Import schreibt über die Vector-API des Test-Pods in ein eigenes Embedding-Set. Ausgewählte E2E-Pfade nutzen den Reranker, während der Grundfall ohne ihn läuft.

Evaluations-Schnittstellentests prüfen die Verkettung über vom Aufrufer zusammengestellte Folgeanfragen, erhaltene Trefferidentität, Distanzen und Scores, unabhängige Dienstaufrufe, übergebene Vektoren, getrennte Opt-ins für Diagnostik und Fragevektor sowie frühe Eingabe- und Promptvalidierung. Tests sichern HTTP 502 bei falscher Providerdimension vor Retrieval und bei ungültigen gespeicherten Diagnosevektoren ab. Tests für `analyze.py` prüfen seine beiden HTTP-Aufrufe, die aus Treffern und CLI-Optionen erstellte Generierungsanfrage, die Ausgabe, Fehler und die Übergabe des vollständigen Gold-Chunks. Ein Integrationstest vergleicht Distanzwerte für bekannte, in pgvector gespeicherte Vektoren. Der E2E-Test verkettet Retrieve, Rerank und Generate mit echten Modellen und prüft den optionalen Referenzvergleich.

HTTP-Tests prüfen, dass Retrieve Optionen für Reranking und Generierung sowie Rerank Such- und Generierungsoptionen ignoriert. Generate ignoriert Such- und Rerankingoptionen. Das gilt auch bei ungültigen Werten. Ungültige Optionen des aufgerufenen Schritts führen vor dem ersten Dienstaufruf zu HTTP 400 mit Angabe des Feldes. Die Tests prüfen, dass Generate die Modellkennung ausgibt und sich mit der ursprünglichen Eingabe wiederholen lässt. Alle vier RAG-Endpunkte ignorieren das frühere Feld `filter`. Retrieve und `/process` verwenden dabei die explizite Set-ID oder das konfigurierte Standard-Set.

Die HTTP-Tests sichern ab, dass Generate die verwendeten Chunk-IDs liefert. Sie prüfen außerdem `retrieved_results` und `selected_results` in der `/process`-Antwort für die Ausgabe und den Export der CLI. `answer_model` muss bei erfolgreicher Generierung das verwendete Antwortmodell angeben und bei `no_context` den Wert `null` haben. Die CLI muss bei erfolgreicher Generierung das Modell aus der Antwort anzeigen. Bei `no_context` entfällt die Modellzeile.

#### Grenzfälle für RAG und CLI

- **Eingaben und Folgeaufrufe (RAG-Schnittstellentest).** Eine fachfremde Suchoption bei Generate folgt der dokumentierten Regel für zusätzliche Felder. Ungültige eigene Generierungsoptionen ergeben HTTP 400 vor Providerzugriff. Der Test stellt die Anfragen für Retrieve → Rerank → Generate und Retrieve → Generate selbst zusammen.
- **Trefferformat und Diagnostik (RAG-Schnittstellentest mit kontrollierter Vector-Antwort).** Ein zusätzliches internes Feld im Vector-Treffer ändert die öffentliche RAG-Ausgabe nicht. Fehlende oder typfalsche erforderliche Diagnosewerte ergeben HTTP 502. Identität und vereinbarte Diagnosefelder bleiben in der Evaluationskette erhalten.
- **Evaluationsmetriken (RAG-Schnittstellentest mit kontrollierter Uhr und Provider-Antworten).** Retrieve, Rerank und Generate melden ihre Schrittlaufzeiten in Sekunden. Gemeldete Ollama-Tokenzahlen einschließlich null Token bleiben erhalten. Fehlende Tokenzahlen und übersprungene Provideraufrufe werden über die vereinbarten `null`-Werte abgebildet. Die Metriken bleiben bei direkter Verkettung von Retrieve mit Generate sowie bei Verkettung über Rerank verfügbar.
- **Embedding-Kompatibilität (Podman mit RAG und Ollama).** Ein mit `/api/embeddings` erzeugter Testvektor wird im isolierten Index gesucht. Der mit `/api/embed` erzeugte Fragevektor muss numerisch mit dem bisherigen Vektor übereinstimmen, den gespeicherten Chunk finden und Prompt-Tokens in Retrieve liefern.
- **Dienstadresse und Standardwerte (CLI-Schnittstellentest).** Beide CLI-Einstiege verwenden `RAG_API_BASE_URL` und ergänzen ihre Endpunktpfade auch bei einem Pfadpräfix korrekt. Bei fehlender Basisadresse gilt der gemeinsame lokale Standard. Abweichende Dienststandards greifen bei weggelassenen Set- und Modelloptionen. Explizite Optionen werden an die zuständigen Endpunkte übergeben. Direkte Vector-Aufrufe verwenden das explizit gewählte Set oder den lokalen Set-Standard.

### Referenzbewertung mit evaluate und MLflow

Die Abnahme verwendet die regulären CLI-Einstiege `python -m evaluate prepare-gold` und `python -m evaluate run`. Für den Langzeitabruf werden die MLflow-Tracking-Schnittstelle und die Standard-Vergleichsansicht im Browser verwendet. Die Tabelle ordnet die [Qualitätsszenarien](10-qualitaetsanforderungen.md#funktionale-eignung) den Teststufen zu.

| Szenario | Teststufe | Prüfumfang und Abhängigkeiten |
|---|---|---|
| FUE-01 · Referenzdatensatz bewerten | Unit- und Schnittstellentests, optionale Modellintegration | Mit festen Ranglisten Gold-Chunk-IDs, MRR, Recall@k, Belegabdeckung und den Ausschluss einzelner oder aller Fragen ohne Gold-Chunk prüfen. Der Schnittstellentest verfolgt den Quellenkontext vom Generierungsaufruf bis zum Bewerter. Für EVAL-09-S4 und S5 prüft die optionale Modellintegration mit lokalem Ollama, `gemma4:e4b` und der festgelegten G-Eval-Rubrik die Rangfolgen und deren Begründung anhand fester Ist-Antworten. [ADR 9.14](9-architekturentscheidungen.md#914-answer-correctness-mit-g-eval-bewerten) |
| FUE-02 · Gespeicherte Läufe vergleichen | Optionale MLflow-Integration mit Browser | Über `evaluate run` veröffentlichte Läufe nach einem Neustart in der Standardansicht auswählen. Nur die ausgewählten Läufe erscheinen mit den gespeicherten Werten und ihren Bewertungsgrundlagen. Dafür ist kein Monitoring-Dienst erforderlich. |
| FUE-03 · Metriken eindeutig darstellen | Optionale MLflow-Integration mit Browser | Die beiden Läufe aus dem folgenden Abnahmebeispiel auswählen und die drei Zustände je Metrikschlüssel prüfen. |
| FUE-04 · Gold-Chunk-Zuordnung wiederverwenden | Podman-Standardintegration für `prepare-gold`, Schnittstellentest für `run` | Zwei Referenzdateien und einen isolierten pgvector-Bestand verwenden. `prepare-gold` führt Kandidatensuche und Chunk-Abruf über die reale Vector-API aus. Die JSON-Datei je Beleg und Frage prüfen. Zwei `run`-Aufrufe verwenden dasselbe Artefakt ohne Zugriff auf die ursprünglichen Referenzdateien und ohne Belegsuche. Für den Schnittstellentest genügen kontrollierte RAG- und Tracking-Antworten. |
| FUE-05 · Gold-Chunks nach Wiederholungsimport neu zuordnen | Podman-Integration mit Vector-API und MLflow | Den Wiederholungsimport und den späteren Abruf beider Zuordnungen anhand der Dateinamen mit dem folgenden Abnahmebeispiel prüfen. |
| FUE-06 · Ranglisten mit und ohne Reranking bewerten | Unit- und CLI-Schnittstellentests, optionale RAG-Integration | Geordnete Antwortlisten kontrolliert vorgeben und beide CLI-Modi einschließlich kürzerer Listen prüfen. Der Schnittstellentest prüft die Weitergabe von `num_results`, `top_k` und Modellparametern. In beiden Modi muss die Trefferliste der Generierungsanfrage in Inhalt und Reihenfolge der bewerteten Liste entsprechen. EVAL-09-S1 prüft, dass ein Gold-Treffer auf Rang 2 bei `top_k = 1` auch für MRR außerhalb der Liste liegt. Die optionale RAG-Integration prüft beide Aufrufketten mit realer RAG-API und aktiviertem beziehungsweise deaktiviertem Reranker. |
| FUE-07 · Nach Containerwechsel wiederanlaufen | Optionale MLflow-Integration unter Podman | Einen abgeschlossenen Lauf mit Konfigurationsname und Bewertungsgrundlagen speichern, den isolierten Tracking-Container mit demselben Testvolume neu erstellen und den Test-RAG-Stack stoppen. Lauf-ID, `experiment_config_name`, Bewertungsgrundlagen, Status und ursprüngliche Messwerte über denselben Tracking-Zugang prüfen. |

**Abnahmebeispiel für `top_k = 5` und `top_k = 15`.** Über `evaluate run` zwei Läufe mit kontrollierten Eingaben abschließen. Lauf A verwendet `top_k = 5` und hat eine bewertbare Frage ohne Gold-Treffer. Lauf B verwendet `top_k = 15` und hat keine bewertbare Retrieval-Frage. Eine Zusatzmetrik wird erst in Lauf B erhoben. In der MLflow-Standardansicht beide Läufe auswählen und Folgendes prüfen:

- `top_k` ist je Lauf sichtbar. In A stehen `mrr = 0` und `recall_at_5 = 0` unter **Metrics**. In B stehen `mrr_status` und `recall_at_15_status` mit „nicht bewertbar“ unter **Parameters**, jeweils ohne Messwert.
- Für `recall_at_15` in A und `recall_at_5` in B fehlen jeweils Messwert und Status. Die unterschiedlichen Recall-Grenzen erscheinen als eigenständige Kennzahlen. Die Zusatzmetrik hat nur in B einen Eintrag. Der fehlende Eintrag ist jeweils eindeutig als fehlende Erhebung erkennbar.
- `answer_correctness` und `no_context_count` sind für beide Läufe unter denselben jeweiligen Schlüsseln sichtbar.

#### Fehlerfälle und isolierter Prüfbetrieb

- **Gold-Zuordnung nach Wiederholungsimport nachvollziehen.** Im isolierten Testbestand mit `prepare-gold` die Datei `mommsen-rom-chunks-1000-2026-12-26-a.gold.json` erzeugen und über `evaluate run` Lauf A mit gemessenem MRR von `0` veröffentlichen. Nach einem Wiederholungsimport unter derselben Set-ID enthält der Testbestand keinen Gold-Chunk mehr. Für den neuen Dokumentstand eine zweite Datei `mommsen-rom-chunks-1000-2026-12-26-b.gold.json` erzeugen und sie für Lauf B verwenden. Beide Dateien lokal aufbewahren. Beim späteren Vergleich in MLflow anhand von `gold_artifact_name` die jeweilige Datei öffnen und die ursprünglichen Gold-Chunk-IDs in A sowie die fehlenden Gold-Chunk-IDs in B prüfen. A zeigt weiterhin seine ursprüngliche Belegabdeckung und den gemessenen MRR von `0`. B zeigt seinen neuen Dokumentstand, seine Belegabdeckung und MRR als „nicht bewertbar“.

- **Vergleich nach unterbrochener Veröffentlichung.** In einem isolierten MLflow-Experiment über `evaluate run` Lauf A mit `top_k = 5` und Lauf B mit `top_k = 15` abschließen. Beim dritten Lauf den Upload des Konfigurationsartefakts unterbrechen, nachdem MLflow bereits Metriken gespeichert hat. Die CLI meldet den Uploadfehler und die Lauf-ID von C. C hat keinen Status `FINISHED`. Im Browser die Laufübersicht auf `FINISHED` eingrenzen und A und B markieren. C fehlt in dieser Auswahl. **Compare** zeigt genau A und B mit ihren ursprünglichen Werten, beiden `top_k`-Parametern und getrennten Recall-Kennzahlen.

- **Mittlere RAG-Laufzeiten.** Im CLI-Schnittstellentest Retrieval-Zeiten von 1 und 3 Sekunden für zwei Fragen vorgeben. Bei aktiviertem Reranking liefert nur die erste Frage Treffer und wird in 2 Sekunden neu sortiert. Bei der zweiten Frage überspringt der Client Rerank und ruft Generate mit leerer Liste auf. Generate liefert nach 4 beziehungsweise 0,1 Sekunden eine Antwort beziehungsweise `no_context`. Die kontrollierte Client-Uhr misst je Frage 8 und 4 Sekunden bis zur Generate-Antwort. MLflow erhält für `avg_retrieval_duration_seconds`, `avg_reranking_duration_seconds`, `avg_generation_duration_seconds` und `avg_total_duration_seconds` die Werte 2, 2, 2,05 und 6. In zwei separaten Läufen mit deaktiviertem Reranking beziehungsweise aktiviertem Reranking und durchgehend leeren Trefferlisten bleiben Messwert und Status der Reranking-Kennzahl unbelegt. `reranking_enabled` zeigt den jeweiligen Konfigurationswert.

- **Bewertbarkeit je Frage.** Über `evaluate run` einen Referenzdatensatz mit einer Frage ohne Gold-Chunk und einer bewertbaren Frage ohne Gold-Treffer auswerten. In der CLI-Abschlussübersicht muss die erste Frage mit Fragetext und `question_id` als „nicht bewertbar für MRR und Recall@k“ erkennbar sein. Sie bleibt aus beiden Mittelungen ausgeschlossen. Die zweite Frage geht mit gemessener Null in beide Mittelungen ein. Für den Nachweis genügt die CLI-Ausgabe.

- **Quellenblock für G-Eval.** Im CLI-Schnittstellentest die Generierungsantwort ohne `context` vorgeben. Mit verschiedenen markierten Chunktexten prüfen, dass der von `evaluate` gebildete G-Eval-Quellenblock dem im tatsächlich gesendeten Ollama-Prompt eingesetzten Quellenblock in Inhalt und Reihenfolge entspricht. Der Nachweis verwendet die Generierungsanfrage und den Aufruf des Bewerters.
- **Pflichtvorlagen und Archivierung in MLflow.** Über `evaluate run` zwei mehrzeilige Promptvorlagen mit unterschiedlichen Markern übergeben. Am Ollama-Aufruf den exakten Systemprompt und den Benutzerprompt nach Einsetzen von Frage und Quellenblock prüfen. Nach `FINISHED` die lokale Versuchskonfiguration ändern und das Konfigurationsartefakt aus MLflow herunterladen. Beide ursprünglichen Vorlagen müssen mit Markern, Zeilenumbrüchen und Platzhaltern erhalten und als angewendet ausgewiesen sein. Im Artefakt dürfen keine pro Frage ausgefüllten Prompts stehen. In einem Lauf mit ausschließlich `no_context` muss der Lauf regulär abschließen und beide Vorlagen unverändert als „nicht angewendet“ ausweisen.
- **Ungültige Promptvorlagen.** Jeweils eines der beiden Pflichtfelder weglassen, leer lassen oder nur mit Leerraum belegen. Zusätzlich eine Benutzervorlage ohne Kontextplatzhalter und eine mit ausschließlich maskiertem `{{context}}` als Kontextangabe prüfen. `evaluate run` lehnt jede dieser Konfigurationen vor dem ersten Modellaufruf ab.

- **Ollama-Kontextgrenze.** Über `python -m evaluate run` dieselbe Versuchskonfiguration und dasselbe Gold-Artefakt mit unterschiedlichen Kontextfenstern in der isolierten Ollama-Betriebsumgebung prüfen. Bei ausreichendem Fenster erhalten Antwortmodell und G-Eval denselben vollständigen Quellenblock und MLflow speichert den Lauf als `FINISHED`. Am Transport für beide Aufrufe `truncate: false` und `shift: false` auf oberster Ebene prüfen. Das Betriebsfenster so verkleinern, dass der Aufruf einmal bei der Generierung und in einem separaten Lauf erst bei G-Eval wegen Überlänge scheitert. In beiden Fällen nennt die CLI Frage und Schritt und legt keinen MLflow-Lauf an. Zusätzlich an der Ausgabegrenze prüfen, dass kein Kontext verschoben wird. [ADR 9.15](9-architekturentscheidungen.md#915-kontextfenster-für-evaluation-im-modellbetrieb-festlegen)

- **Answer-Correctness-Aggregation.** Im CLI-Schnittstellentest feste G-Eval-Werte von 0,8 und 0,6 sowie eine dritte Frage mit `no_context` vorgeben. Der Laufwert beträgt `1,4 / 3`, der Bewerter wird zweimal aufgerufen, und MLflow erhält `no_context_count = 1`. Eine generierte Antwort ohne Gold-Chunk bleibt in der Mittelung. Bei ausschließlich `no_context` sind `answer_correctness = 0` als Messwert und die Gesamtzahl der Fragen als `no_context_count` zu prüfen.
- **Ollama-Ausgabegrenze.** Für Antwortgenerierung und G-Eval getrennt eine Ollama-Antwort mit HTTP 200 und `done_reason: length` vorgeben. Bei der Generierung darf auch ein plausibler Antworttext nicht an G-Eval weitergegeben werden. Bei G-Eval muss auch ein syntaktisch gültiges Bewertungs-JSON mit diesem Abbruchgrund zum technischen Laufabbruch führen. In beiden Fällen nennt `evaluate run` Frage und Schritt und legt keinen MLflow-Lauf an.

- **Belegsuche und Artefakt.** Im Unit-Test beide Wildcards, Leerraumnormalisierung, wörtliche SQL-Musterzeichen und unveränderte Umlautschreibweisen prüfen. Die Vector-Integration verwendet Chunks mit und ohne Anreicherung, Zeilenumbrüche sowie einen Kandidaten, der nur wegen eines zusätzlichen Worts im Suchmuster auftaucht. Ein Beleg über Chunk-Grenzen zählt nur bei einem vollständigen Treffer im selben Chunk. Bei einem Fehler beim Suchen oder Laden steht kein verwendbares Artefakt bereit.
- **Technischer Laufabbruch.** Im CLI-Schnittstellentest einen Fehler bei der zweiten Frage sowie einen Fehler nach einem ersten erfolgreichen MLflow-Schreibvorgang auslösen. Im ersten Fall erfolgt keine Veröffentlichung. Im zweiten Fall wird der Lauf als fehlgeschlagen gemeldet und die bekannte Lauf-ID ausgegeben. In der MLflow-Integration löscht der Experimentator den unvollständigen Testlauf manuell. Ein erneuter CLI-Aufruf wertet alle Fragen aus und veröffentlicht unter einer neuen Lauf-ID. Erfolgreiche leere Trefferlisten und `no_context` werden als fachliche Ergebnisse geprüft.
- **Verlorene Antwort bei der MLflow-Laufanlage.** Im CLI-Schnittstellentest prüfen, dass die `evaluate_attempt_id` als UTC-Zeitstempel mit Mikrosekunden vor dem Anlageaufruf ausgegeben und im selben Aufruf als Tag übergeben wird. In der isolierten MLflow-Integration die Antwort mit der Lauf-ID erst nach erfolgreicher Anlage unterdrücken. Das CLI meldet den Fehler ohne erneuten Anlageaufruf. Der Experimentator findet den unvollständigen Testlauf im vorgesehenen Experiment anhand des ausgegebenen Tags und löscht ihn manuell. Ein neuer CLI-Aufruf verwendet einen neuen Zeitstempel und eine neue Lauf-ID.
- **Vollständiger MLflow-Abschluss.** Im CLI-Schnittstellentest prüfen, dass Run-Parameter, Metrikstatus und Messwerte zurückgelesen und abgeglichen werden. Eine gemessene Null muss als Zahlenwert vorliegen. Für eine nicht bewertbare Kennzahl muss der Zahlenwert fehlen. Das heruntergeladene Konfigurationsartefakt muss bytegleich mit der hochgeladenen Datei sein. Fehlende oder abweichende Daten sowie ein fehlgeschlagener Abruf verhindern den Aufruf zur Markierung als `FINISHED`. In der isolierten MLflow-Integration den erfolgreichen Abgleich und den anschließenden Statuswechsel prüfen.
- **Verlorene Antwort beim MLflow-Abschluss.** In der isolierten Integration die Antwort erst unterdrücken, nachdem MLflow den Lauf auf `FINISHED` gesetzt hat. Das CLI muss dieselbe Lauf-ID abfragen und nach bestätigtem Status Erfolg melden. Im Schnittstellentest zusätzlich eine gescheiterte Statusabfrage vorgeben. Das CLI muss den Abschluss als unbestätigt melden und Lauf-ID sowie `evaluate_attempt_id` ausgeben. Beide Fälle dürfen keinen weiteren Lauf anlegen.
- **Reranking-Zeit beim MLflow-Abschluss.** Über `evaluate run` im CLI-Schnittstellentest einen Lauf mit mindestens einem ausgeführten Reranking-Aufruf prüfen. Der Rückleseabgleich verlangt den erwarteten numerischen Wert für `avg_reranking_duration_seconds`. Ein fehlender oder abweichender Wert verhindert `FINISHED`. In Läufen mit deaktiviertem Reranking sowie mit aktiviertem Reranking und durchgehend leeren Trefferlisten gelingt der Abgleich bei fehlendem Messwert und fehlendem Statusparameter. Ein unerwarteter Wert oder Statusparameter verhindert in beiden Fällen `FINISHED`.
- **Durchgängige Abnahme.** Einen Kleinkorpus in ein isoliertes Set importieren, über `prepare-gold` zuordnen, mit `run` über die RAG-API und lokale Modelle bewerten und in MLflow veröffentlichen. Die Standardansicht prüft die Übergabe aus einem tatsächlich ausgeführten CLI-Lauf. Die deterministischen Metrikwerte und die zwei G-Eval-Rangfolgen werden zusätzlich in ihren fokussierten Prüfungen abgesichert.
- **Isolation.** Referenzdateien und Ausgaben liegen im temporären Testbereich. Vector-API, RAG-Dienste und MLflow verwenden eigene Testcontainer und Loopback-Ports. MLflow erhält eine eigene SQLite-Datei und Artefaktablage im Testvolume. Containerwechsel und manuelles Löschen betreffen ausschließlich diese Testressourcen. Der lokale Ollama-Dienst wird mit den für die jeweilige Testgruppe vorhandenen Modellen genutzt.

### Reranker

Unit-Tests müssen mit einem Fake-Modell Eingabevalidierung, leere Dokumentlisten, Rangfolge, Modellwahl und Default, Wiederverwendung, Wechsel, parallele Anfragen sowie Lade- und Inferenzfehler abdecken (`tests/unit/test_reranker_unit.py`). Health und HTTP-Modellwechsel sind mit MiniLM-L6 und TinyBERT-L2 im selben Container zu prüfen (`tests/podman/test_reranker.py`). Die Gewichte des Standardmodells werden beim Image-Build bereitgestellt. Der Dienst lädt das Modell beim Prozessstart im Hintergrund. Der Download des Zusatzmodells benötigt Netzwerkzugriff.

### Gemeinsame Health-Schnittstelle

Containerfreie Tests prüfen Discovery-Links, die Aushandlung des JSON-Medientyps, Health-Status und HTTP-Zuordnung sowie Buildmetadaten in `info`. Sie prüfen die Laufzeitinformationen bei Modellstart, Ladefehler und belegter Inferenzsperre. Die Podman-Fixture wartet bei allen drei APIs auf `UP` unter `/actuator/health`. Ein Integrationstest führt die im Image definierten Healthchecks aus und prüft `(healthy)` in `podman ps`. Der Vector-Integrationstest prüft `info` bei verzögertem Datenbankstart, Datenbankausfall und Wiederanlauf.

### HTTP-Fehlerantworten und Image-Build

Unit-Tests sichern frühe Validierung vor Modell- und Poolzugriff, RFC-9457-Medientyp und -Felder, Request-Korrelation, sichere interne Fehler, HTTP-Status und den `Allow`-Header ab (`tests/unit/test_http_errors.py`). Die Vorgaben der drei HTTP-Schnittstellen sind zusätzlich im isolierten Stack zu prüfen (`tests/podman/test_http_errors.py`). Build-Tests müssen die explizite Dateiauswahl und die Bereinigung temporärer Build-Kontexte bei Erfolg und Fehler abdecken (`tests/unit/test_build_image.py`).

### Zentrale API-Logsuche

Die Betriebsabnahme der Logsammlung verwendet je API einen lesenden HTTP-Aufruf mit eindeutiger Request-ID am regulären Container. In `podman logs` und in Grafana Explore über die provisionierte Loki-Datenquelle muss dasselbe JSON-Abschlussereignis mit Dienst, Route, Status und Dauer auffindbar sein. Nach einem Neustart von Alloy prüft ein neuer Aufruf je API die Fortsetzung der Sammlung. Die Auswahl nach stabilem Containernamen muss auch nach dem Austausch eines API-Containers im regulären Update-Ablauf greifen.

## Pytest-Konfiguration und temporäre Dateien

`tests/pytest.ini` verwendet `--import-mode=importlib`, damit gleichnamige Unit- und Integrationstestmodule getrennt geladen werden. Die Testverzeichnisse stehen für Helper-Imports im Suchpfad. Der Cache-Provider ist standardmäßig deaktiviert. Bei expliziter Aktivierung leitet die Konfiguration seinen Cache nach `<System-/Benutzer-Temp>/rag-pytest-cache` um.

Fixture-Tempbasispfade sind pro Lauf eindeutig und liegen außerhalb des Projekts. Die gemeinsame Konfiguration weist projektinterne `--basetemp`-Pfade und projektinterne System- oder Benutzer-Tempbereiche ab. `PYTEST_DEBUG_TEMPROOT` kann Fixtures nicht ins Projekt umleiten. `test_temporary_paths.py` prüft die Regeln auch mit Subprozessaufrufen aus Testunterverzeichnissen. Der Schutz setzt voraus, dass die Projekt-Konfiguration geladen wird. Chunking-Tests verwalten ihre eigenen temporären UTF-8-Dateien und räumen sie nach dem Test auf.

### Testimporte, Testdoubles und Patchziele

- **Statische Importe verwenden.** Testcode importiert Projektmodule über ihren regulären Paketpfad. Dynamisches Laden bleibt auf Fälle beschränkt, in denen eine Fixture ein Modul mit vorbereiteten Stubs isolieren muss. Statische Importe lassen sich in IntelliJ zur Definition verfolgen und verwenden dieselbe Modulidentität wie der reguläre Aufruf.
- **Am Verwendungsort patchen.** Entscheidend ist, wo der getestete Code den Namen nachschlägt. Bindet `rag.embedding` den Resolver über einen direkten Funktionsimport, lautet das Patchziel `monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", resolver)`. Für einen Aufruf über `requests.post` lautet es `monkeypatch.setattr("requests.post", fake_post)`. Für importierte Namen, Re-Exporte und Providerfunktionen verwenden neue Tests vollqualifizierte, ausgeschriebene Pfade. Bei mehreren solchen Zielen steht jeder Pfad als eigenes Literal im Test. IntelliJ kann diese Pfade ohne Auswertung von Variablen oder f-Strings prüfen. Pytest überprüft mit dem Standard `raising=True`, ob das Ziel existiert.
- **Dynamisch geladene Module über ihr Wörterbuch patchen.** Bei einem absichtlich isoliert geladenen Modul verwendet die Fixture etwa `monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)`. Die Fixture erhält dadurch genau die Modulinstanz, mit der der Test arbeitet. Der Schlüssel muss ein bekanntes Attribut dieses Moduls sein. `setitem()` kann auch neue Schlüssel anlegen und eignet sich deshalb nur für bewusst gewählte Ziele.
- **Änderungen an Testzustand begrenzen.** Pytest stellt Änderungen mit `monkeypatch` beim Fixture-Abbau wieder her. Wenn ein bekanntes Objektattribut direkt gesetzt wird, etwa `logger.handlers`, sichert die Fixture den ursprünglichen Wert und stellt ihn nach `yield` in `finally` wieder her. So bleiben Tests auch bei einem Fehlschlag unabhängig voneinander.
- **Nachweis an der betroffenen Grenze führen.** Das Testdouble soll den Aufruf am vorgesehenen Einstieg beobachtbar machen. Bei einer Validierungsprüfung lässt sich beispielsweise mit `assert_not_called()` zeigen, dass der Provider oder die Datenbank vor der Ablehnung unberührt bleibt. Bei Änderungen an Patchzielen wird der betroffene Test ausgeführt, damit ein korrekt auflösbarer Pfad auch nachweislich an der wirksamen Stelle greift.

Für neue und geänderte Testdateien prüft die IntelliJ-Dateianalyse die Referenzen. Bei einem Fehlalarm zuerst die Namensbindung am Aufruf nachvollziehen und den Import, Patchpfad oder Attributzugriff eindeutig formulieren. Bei einer Fehlmeldung zu einem eingebauten Typ kann etwa `builtins.int` die Referenz explizit machen und dieselbe Typprüfung erhalten. Referenzinspektionen bleiben aktiv. Eine Korrektur der statischen Auflösung erhält Testdaten, Assertions und die geprüfte Grenze.

<a id="offene-testziele"></a>

## Qualitätsprüfungen mit Referenzkorpus

Qualitätsläufe mit echten Modellen verwenden einen versionierten, fachlich annotierten Referenzkorpus zur römischen Geschichte. Sie bewerten Retrieval und Reranking anhand der referenzierten Passagen und Antworten anhand fachlicher Kriterien. Dazu gehört eine unbeantwortbare Frage bei vorhandenem, thematisch ähnlichem Kontext. Für jeden Lauf sind Korpusversion und Versuchsparameter nachvollziehbar festzuhalten.

GPU-Prüfungen benötigen passende Hardware und laufen in einer eigenen Testgruppe.
