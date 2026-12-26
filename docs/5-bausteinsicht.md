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

## 5.1 Gesamtsystem als Blackbox

Das System erschließt Texte zur römischen Geschichte und beantwortet Fragen anhand abgerufener Textabschnitte. Es dient der experimentellen Bewertung von Import-, Retrieval- und Modellstrategien. Ein eigenes Webfrontend ist nicht enthalten.

| Nachbar / Rolle | Eingabe | Ausgabe / Nutzung |
|---|---|---|
| Fragesteller über HTTP | Frage, Set, Metrik, Trefferanzahl und optionale Reranking-Parameter | Antwort, Treffer und Laufzeitmetriken |
| Importierender | UTF-8-Dateien, optional Start-Chunk | gespeicherte Chunks und Embeddings, Zwischenartefakte und Startnummer bei Fehlern |
| Experimentierender | Fragen, Texte und Trefferlisten | Retrievaldiagnose, Modell- und Reranking-Ergebnisse |
| Experimentierender mit Referenzdatensatz | JSON-Fragenlisten, Embedding-Set und Versuchskonfiguration | Gold-Chunk-Zuordnung, fachliche Bewertung und Vergleich gespeicherter Läufe in MLflow |
| Beobachter | Anfrage-ID, Zeitbereich und Filter | Anwendungslogs, Trace-Zeitachse und Statistiken in Grafana |
| Image-, Modell- und Paketquellen | Downloads beim Build bzw. Modellbereitstellen | Basisimages, Python-Pakete und Modellgewichte |

Die zentrale Außenschnittstelle ist `POST /process` der RAG-API. Der Dokumentimport greift direkt auf Ollama und die Vector-API zu. Die [Verteilungssicht](7-verteilungssicht.md) beschreibt die Bereitstellung und die Dienstports.

## 5.2 Ebene 1 – Whitebox

```mermaid
flowchart LR
    client[HTTP-Client] --> rag[RAG-API]
    files[UTF-8-Dateien] --> ingest[Dokumentimport]
    ingest --> ollama[Ollama]
    ingest --> vector[Vector-API]
    rag --> ollama
    rag --> vector
    rag --> rerank[Reranker]
    vector --> db[(PostgreSQL mit pgvector)]
    tools[Lokale Abfrage- und Analysewerkzeuge] --> rag
    references[Referenzfragen als JSON] --> experiment[evaluate]
    experiment -->|Gold-Chunk-Zuordnung vorbereiten| vector
    experiment -->|Evaluationsschritte ausführen| rag
    experiment -->|Laufdaten und Ergebnisse speichern| mlflow[MLflow]
    rag -. Traces .-> tempo[Tempo]
    vector -. Traces .-> tempo
    rerank -. Traces .-> tempo
    rag -. JSON-Logs .-> journal[Podman-Journal]
    vector -. JSON-Logs .-> journal
    rerank -. JSON-Logs .-> journal
    journal --> alloy[Alloy]
    alloy --> loki[Loki]
    grafana[Grafana] -->|Trace-Abfragen| tempo
    grafana -->|Log-Abfragen| loki
    observer[Beobachter] --> grafana
```

| Baustein | Verantwortung | Maßgebliche Implementierung |
|---|---|---|
| Dokumentimport | Chunking, optionale Keyword-Anreicherung, konfigurierbare Embeddings und Speicherung | [pipeline.py](../Ingest/pipeline.py), [chunking.py](../Ingest/utils/chunking.py) |
| RAG-API | Embedding, Retrieval, optionales Reranking, Kontext und Generierung orchestrieren | [app.py](../rag/app.py), [ollama_endpoint.py](../rag/ollama_endpoint.py), [Dockerfile](../rag/Dockerfile) |
| Vector-API | CRUD und Ähnlichkeitssuche über PostgreSQL | [app.py](../Vector/app.py), [Dockerfile.api](../Vector/Dockerfile.api) |
| Vektorspeicher | Chunks, Varianten und Vektoren persistent speichern | [init.sql](../Vector/init.sql), [Dockerfile](../Vector/Dockerfile) |
| Ollama | Embedding-, Antwort- und Keyword-Modelle ausführen | Externer Modelldienst, siehe [Verteilungssicht](7-verteilungssicht.md) |
| Reranker | Frage-Dokument-Paare bewerten und sortieren | [app.py](../reranker/app.py), [Dockerfile](../reranker/Dockerfile) |
| Lokale Werkzeuge | Abfragen und Analysen über die RAG-API, Textsuche über die Vector-API | [interact.py](../interact.py), [analyze.py](../analyze.py) |
| evaluate | Referenzfragen einlesen, Gold-Chunk-Zuordnung vorbereiten und wiederverwenden, Bewertungsdurchläufe steuern und Ergebnisse veröffentlichen | [evaluate-CLI](#536-evaluate) |
| MLflow | Versuchsläufe dauerhaft speichern und in der Standardoberfläche vergleichen | [MLflow](#537-mlflow) |
| Tempo | Traces der instrumentierten APIs entgegennehmen, speichern und zur Abfrage bereitstellen | [Monitoring](#535-monitoring) |
| Alloy | JSON-Anwendungslogs der API-Container aus dem Podman-Journal lesen und an Loki weiterleiten | [Alloy-Konfiguration](../monitoring/api-logs.alloy) |
| Loki | Anwendungslogs speichern und für LogQL-Abfragen bereitstellen | [Loki-Konfiguration](../monitoring/loki.yaml) |
| Grafana | Einzelne Anfragen interaktiv untersuchen und Statistiken in Dashboards darstellen | [Monitoring](#535-monitoring) |

Die Endpunkte validieren und dekodieren ihre Eingaben vor Datenbank- oder Modellzugriffen. Die Vector-API und der RAG-Retrievalschritt verwenden gemeinsame Prüfungen für die [Vorgaben der Vector-Suche](../rag_common/vector_contract.py). Die Ergebnisvalidierung und die Zugriffe auf Provider, Datenbank und Modelle melden Fehler über Python-Ausnahmen ihrer jeweiligen Schicht. Die Flask-Apps ordnen ihnen an der HTTP-Grenze Problemtypen zu. [rag_common/http_errors.py](../rag_common/http_errors.py) erzeugt daraus RFC-9457-Problemantworten mit stabiler Typ-URI und Request-ID. Das [Fehlerkonzept](8-3-error-handling.md) beschreibt die Regeln für Fehlerantworten im Detail.

## 5.3 Ebene 2 – zentrale Bausteine

### 5.3.1 Dokumentimport

`Ingest.pipeline` liest die Versuchskonfiguration und verwendet rekursives Chunking, optionale Keyword-Anreicherung und normalisierbare Embeddings. Versionierte Zwischenartefakte erlauben die Wiederverwendung bereits erzeugter Chunks oder Anreicherungen. Chunks haben IDs aus Dateistamm und Nummer ab 1. Die Pipeline schreibt jeden Chunk über `POST /vectors` und bereinigt nach erfolgreichem Abschluss überzählige Chunks mit `DELETE /chunks`. Bei Abbruch bleiben bestätigte Chunks abrufbar und die Pipeline gibt den Wert für `--start` aus. Dienstadressen werden über `OLLAMA_HOST_URL` und `IMPORT_VECTOR_URL` konfiguriert. Aufrufe und Artefakte beschreibt das [Importkonzept](8-4-importkonzept.md).

Ein Chunk gilt nach `POST /vectors` als bestätigt, sobald die Vector-API mit HTTP 201 und dem JSON-Feld `"message": "Vector stored"` antwortet. Bei einer fehlenden oder unerwarteten Bestätigung bricht der Import ab und gibt den ersten unbestätigten Chunk für `--start` aus. Wer den Import startet, setzt ihn im Einzelplatzbetrieb mit derselben Eingabe und Konfiguration fort. War der Chunk bereits gespeichert, aktualisiert der Upsert denselben Eintrag im Embedding-Set.

Bis zum erfolgreichen Importabschluss darf der Chunkbestand unvollständig oder gemischt sein. Das akzeptierte Restrisiko beschreibt [R-03](11-1-risiken.md#r-03--vorübergehend-inkonsistenter-chunkbestand-bei-importabbrüchen).

### 5.3.2 RAG-API

| Teil | Verantwortung / Konfiguration |
|---|---|
| [HTTP-Einstieg](../rag/app.py) | `POST /process` liest `query`, `embedding_set_id`, `metric`, `num_results` und optionale Modell- und Reranking-Parameter. Der Set-Default ist über `EMBEDDING_SET_ID` konfigurierbar und steht auf `snowflake-arctic-embed2-v2`. Standard sind Metrik `euclidean` und fünf Treffer. |
| Ollama-Resolver | `OLLAMA_BASE_URL` hat Vorrang. Sonst Prüfung des Podman-Hostnamens und unter WSL der sichtbaren IPv4-Default-Gateways über `/api/tags`. Erfolgreiche Auswahl wird pro Prozess gespeichert. |
| [Embedding](../rag/embedding.py) | Ruft `/api/embed` mit der Frage als `input`, `truncate: false` und dem über `EMBEDDING_MODEL` konfigurierten Modell (Standard `snowflake-arctic-embed2`) auf. Prüft und normalisiert den Fragevektor und übernimmt verfügbare Prompt-Tokens. |
| [Retrieval](../rag/retrieval.py) | Ruft `POST /search` der Vector-API auf, validiert Treffer, entfernt Treffer mit leeren oder ausschließlich aus Whitespace bestehenden Texten und berechnet bei Bedarf Distanzdiagnosen für die verbleibenden Treffer. `VECTOR_API_URL` verwendet standardmäßig `http://host.containers.internal:5500/search`. |
| [Reranking](../rag/reranking.py) | Übergibt bei vorhandenen Treffern und `top_k > 0` die Texte unverändert in Eingabereihenfolge an den über `RERANKER_URL` konfigurierten Dienst. Standardmäßig ist Reranking für `/process` deaktiviert. |
| [Generierung](../rag/generation.py) | Bildet den Kontext und ruft `/api/generate` für Antwort, Laufzeit- und Tokenmetriken ohne Streaming auf. Das Antwortmodell lässt sich je Anfrage wählen. `ANSWER_MODEL` konfiguriert den Standard (`gemma4:e4b`). |
| [Providertransport](../rag/transport.py) | Führt ausgehende HTTP-Aufrufe mit Zeitlimits und schrittabhängigen Wiederholungen aus. Die Flask-Grenze übergibt die Request-ID. |

Die Antwort enthält `response`, `chunks`, `metrics` sowie getrennte `retrieved_results` und `selected_results`. Leerer Kontext führt zu HTTP 200 mit `status: no_context`, leeren `chunks` und `metrics: null`. Ungültige Retrievalantworten ergeben HTTP 502. Die Serverzeiten `embedding_duration`, `retrieval_duration`, `reranking_duration`, `generation_duration` und `pipeline_duration` stehen in `timings`, auch bei `no_context`. `metrics` enthält Tokenzahlen und die Antwortrate. Ungültige optionale Metriken werden als `null` ausgegeben. Der Prompt begrenzt die Antwort auf den Kontext. Ein erfolgreicher API-Aufruf garantiert keine Faktentreue.

`POST /process` ruft die Business-Funktionen für Frageembedding, Retrieval, Trefferauswahl und Generierung in dieser Reihenfolge auf. Die Evaluationsendpunkte `POST /evaluate/retrieve`, `POST /evaluate/rerank` und `POST /evaluate/generate` rufen dieselben Funktionen für ihre jeweiligen Schritte auf. Retrieval und Kontextbildung verwenden dieselbe Regel für leere Texte. Reranking übernimmt die vom Aufrufer vorgegebene Treffermenge, damit Experimente unterschiedliche Filterregeln abbilden können. Der Generierungsschritt liefert bei fehlendem Kontext die Ersatzantwort. Die HTTP-Handler validieren Eingaben und formatieren die jeweilige Antwort.

Der Standardprompt fordert eine Antwort auf jeden belegbaren Teil der Frage und einen ausdrücklichen Hinweis zu fehlenden Angaben. Bei einem aus dem Kontext unauflösbaren Widerspruch soll die Antwort beide Quellenangaben nennen und offenlassen, welche zutrifft.

Aufrufer setzen Folgeanfragen aus den Schrittergebnissen und den Parametern ihres Versuchs zusammen. Trefferidentität und die vereinbarten Trefferfelder bleiben erhalten. `/evaluate/retrieve` fordert Treffervektoren nur für `include_distances: true` an und liefert daraus berechnete Diagnosen. Der Fragevektor ist mit `include_query_vector: true` abrufbar. Die Trefferobjekte enthalten keine Vektoren. Die Endpunkte speichern weder Vektoren noch Sitzungszustand.

`interact.py` validiert CLI-Argumente, ruft `/process` auf und übernimmt Ausgabe und lokalen Export. `analyze.py` ruft `/evaluate/retrieve` mit Distanzdiagnostik auf und sendet Frage, gefundene Treffer und optional die in der CLI gewählte Modellkennung an `/evaluate/generate`. RAG berechnet Cosinus-Ähnlichkeit und euklidischen Abstand für die Treffer und optional für den vom Analysewerkzeug übergebenen Gold-Chunk. Die [Laufzeitsicht](6-laufzeitsicht.md) beschreibt Aufrufreihenfolge und Netzwerk. [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen)

#### Eingaben und Ausgaben der RAG-Endpunkte

Jeder RAG-Endpunkt validiert die Frage und die Optionen seines Schritts. Ungültige eigene Optionen ergeben vor dem ersten Dienstaufruf HTTP 400 mit Angabe des betroffenen Feldes.

| Endpunkt | Eigene Eingaben zusätzlich zu `query` |
|---|---|
| `/evaluate/retrieve` | Set, Suchmetrik, Treffergrenze, optional Fragevektor und Diagnostikoptionen |
| `/evaluate/rerank` | Treffer, Reranker-Modell und `top_k` |
| `/evaluate/generate` | Treffer, Antwortmodell und Promptvorlagen |
| `/process` | Set, Suchmetrik, Treffergrenze, Reranker-Modell, `top_k` und Antwortmodell |

Die Endpunkte ignorieren zusätzliche Eingabefelder auf oberster Ebene. Das gilt bei beliebigen Feldwerten auch für das frühere Feld `filter`. Retrieve und `/process` wählen das explizit angegebene Set oder den Dienststandard. Frage und Reranking-Grenze gehören ausschließlich zur Eingabe. Generate meldet bei ausgeführter Generierung das vom Provider bestätigte Antwortmodell in `answer_model`, bei `no_context` die ausgewählte Modellkennung. Die verwendeten Chunk-IDs stehen in `chunks` in Kontextreihenfolge. `/process` meldet das für die Generierung verwendete Modell ebenfalls in `answer_model`. Bei `no_context` liefert `/process` für dieses Feld `null`. Vollständige Trefferobjekte gibt die Evaluation in Retrieve und Rerank aus. Aufrufer verwalten die Eingaben für Wiederholungen.

Der Retrieval-Adapter übersetzt Vector-Suchtreffer in RAG-Treffer. Für Treffer mit nutzbarem Text prüft er, ob die Set-ID zur Anfrage passt und die Rankingdistanz eine endliche Zahl ist. Ungültige Providerwerte führen zu HTTP 502. `/evaluate/retrieve` gibt in `results` ausschließlich `embedding_set_id`, `chunk_id`, `chunktext` und `distance` aus. `/process` liefert die gefundenen Treffer in `retrieved_results` und die zur Kontextbildung verwendeten Treffer in `selected_results`, jeweils mit `chunk_id` und `chunktext`. Rerank und Generate akzeptieren Treffer mit `chunk_id` und `chunktext`. Rerank ergänzt bei aktivem Reranking `rerank_score` und `original_index`. Der Index bezieht sich auf die vom Aufrufer übergebene Reihenfolge. Bei `top_k: 0` reicht der Endpunkt die Treffer ohne Provideraufruf in dieser Reihenfolge weiter.

Der Embedding-Adapter prüft die Dimension des Fragevektors vor der Suche. Für angeforderte Distanzdiagnosen prüft der Retrieval-Adapter auch die gespeicherten Vektoren der verwendeten Treffer. Ungültige Vektoren aus Providerantworten ergeben HTTP 502. Derselbe Status gilt bei fehlender oder von der angeforderten Kennung abweichender Modellangabe in der Antwort des Generierungs- oder Reranking-Providers. Bei der Ollama-Generierung gelten Modellkennungen ohne Tag und mit dem Tag `:latest` als gleichwertig.

Der normalisierte Fragevektor aus `/api/embed` bleibt für dasselbe Modell und dieselbe Eingabe mit normalisierten Bestandsvektoren aus `/api/embeddings` für die Suche kompatibel.

Die Evaluationsantworten melden die jeweilige Schrittdauer in Sekunden unter `timings`. Retrieve weist zusätzlich die in der Retrieval-Dauer enthaltene Embedding-Dauer aus. `metrics` enthält die verfügbaren Tokenzahlen und bei der Generierung die Antwortrate. Fehlende Providerwerte sind `null`. Der aktuelle Reranker meldet keine Tokenzahlen. Die Retrievalzeit enthält die Textfilterung auch dann, wenn dabei alle Treffer entfallen. Reranking wird separat gemessen. In den Generierungsmetriken ist `total_duration` ein Alias für `generation_duration`. Gemeldete Nullwerte bleiben erhalten.

#### Konfiguration der CLI-Werkzeuge

Mit `--find` verwendet `interact.py` die Textsuche `GET /find` der Vector-API und lädt die Texte der ersten zehn gelieferten Chunk-IDs mit `GET /chunks/<chunk_id>`. Beide Aufrufe verwenden dieselbe Embedding-Set-ID. Ohne explizite Set-ID gilt der lokale `EMBEDDING_SET_ID`-Standard. Die Basisadresse für diese Aufrufe lässt sich über `VECTOR_API_BASE_URL` konfigurieren.

Mit `--compare-gold CHUNK_ID` lädt `analyze.py` den Referenztext über denselben Chunk-Endpunkt und dieselbe Vector-API-Basisadresse. Für den Abruf und `/evaluate/retrieve` übergibt es dieselbe Set-ID. Wenn keine Set-ID angegeben ist, verwendet dieser Modus den lokalen `EMBEDDING_SET_ID`-Standard.

Beide CLI-Werkzeuge beziehen die Adresse des RAG-Dienstes ausschließlich aus `RAG_API_BASE_URL` mit dem Standard `http://127.0.0.1:5600`. Sie ergänzen die jeweiligen Endpunktpfade unter Erhalt eines konfigurierten Pfadpräfixes. `interact.py` zeigt nach erfolgreicher Generierung das von der API gelieferte Antwortmodell an. Bei `no_context` entfällt die Modellzeile. Ohne explizite Set- oder Modellwahl bestimmt der RAG-Dienst die Werte für RAG-Aufrufe. Die Ausnahme für den Vergleich mit einem gespeicherten Gold-Chunk ist oben beschrieben. Beide CLI-Werkzeuge senden standardmäßig die Metrik `cosine` und fünf Suchtreffer. `interact.py` sendet für `/process` zusätzlich eine Reranking-Tiefe von sechs.

### 5.3.3 Vector-API und Datenhaltung

Die Vector-API initialisiert den `ThreadedConnectionPool` beim ersten Datenbankzugriff. Bei fachlichen Anfragen erfolgt dieser Zugriff nach der Eingabevalidierung. Der Pool umfasst eine bis zehn Verbindungen. Der Transaktionskontext führt Commit oder Rollback aus und verwirft defekte Verbindungen. Einstellungen sind `POSTGRES_DB`, `DB_HOST`, `DB_PORT`, `DB_USER` und `DB_PASSWORD`. [Zeitlimits und Initialisierungsversuche](8-3-error-handling.md#834-timeouts-und-wiederholungen)

`GET /actuator/health` prüft den lesenden Zugriff auf die benötigten Spalten in `vectors` und liefert bei fehlender Bereitschaft oder Poolerschöpfung HTTP 503. `GET /actuator/info` meldet, ob der Verbindungspool initialisiert ist, und listet bei erfolgreicher Abfrage die in `vectors` vorhandenen Embedding-Set-IDs. Bei nicht erreichbarer Datenbank bleiben die verfügbaren Laufzeitinformationen mit HTTP 200 abrufbar. Nach einem Datenbankwiederanlauf kann sich die API ohne Neustart erholen.

| Methode / Pfad | Aufgabe |
|---|---|
| `GET /chunks?embedding_set_id=...` | Zeilen zählen; Antwortfeld `chunks`, Filter optional |
| `GET /chunks/<chunk_id>?embedding_set_id=...` | Einzelnen Chunk aus dem angegebenen Set lesen. Fehlt er in diesem Set, antwortet der Handler mit HTTP 404. `include_vector=true` liefert den gespeicherten Vektor mit. |
| `POST /vectors` | Datensatz anhand von `chunk_id` und `embedding_set_id` per Upsert speichern und interne ID auch bei konkurrierenden Upserts für dasselbe Schlüsselpaar erhalten. HTTP 201 |
| `GET /find?query=...&embedding_set_id=...` | Chunk-IDs im angegebenen Set anhand eines case-insensitiven Musters in `chunktext` (`ILIKE`) finden |
| `DELETE /chunks` | Kanonische Chunknummern in einem Dokument und Set im inklusiven Bereich `from` bis `to` löschen |
| `POST /search` | Suche mit `vector`, `embedding_set_id`, optional `metric`, `num_results` und boolesches `include_vector`; `euclidean` (`<->`) und `cosine` (`<=>`) werden unterstützt, ungültige Metriken liefern HTTP 400 |

Nur die Zählabfrage erlaubt das Weglassen von `embedding_set_id` und zählt dann alle Datensätze. `embedding` wird als zusätzlicher Query-Parameter oder zusätzliches JSON-Feld ignoriert.

Die Flask-Handler validieren die Anfragen und erstellen die HTTP-Antworten. Die Datenbankfunktionen verwalten den Verbindungspool und führen die Abfragen in Transaktionen aus. Bei `POST /search` wählt `search_vector_hits()` den pgvector-Operator und liefert die Treffer als Python-Daten an den Handler. Der Handler gibt pro Treffer `id`, `chunk_id`, `embedding_set_id`, `chunktext` und `distance` aus. Bei `include_vector: true` kommt `vector` hinzu. [Flask-Handler](../Vector/app.py) · [Datenbankfunktionen](../Vector/vector_business.py)

Der JSON-Body für `DELETE /chunks` enthält `document_id` (Dateistamm), `embedding_set_id` und die positive Ganzzahl `from`. `to` ist optional und muss als Ganzzahl mindestens so groß wie `from` sein. Gleiche Grenzen löschen einen einzelnen Chunk. Ohne `to` reicht der Bereich bis zum Ende. IDs im Format `<Dateistamm>-<Nummer ab 1>` werden exakt dem Dokument zugeordnet. HTTP 200 gibt mit `{"deleted": 2}` die Anzahl gelöschter Zeilen an. Ungültige Angaben ergeben HTTP 400.

Die Tabelle `vectors` enthält `id SERIAL PRIMARY KEY`, `chunk_id TEXT NOT NULL`, `embedding_set_id TEXT NOT NULL`, `vector VECTOR(1024)` und `chunktext TEXT NOT NULL`. `embedding_set_id` ist die Variantenkennung, kein numerischer Vektor. `UNIQUE(chunk_id, embedding_set_id)` trennt Importvarianten. Einzelwrites verwenden Upserts und sind nach der jeweiligen Transaktion abrufbar. Die abschließende Bereinigung verwendet eine eigene Transaktion. HNSW-Indizes mit `vector_l2_ops` und `vector_cosine_ops` unterstützen die euklidische Suche und die Cosinus-Suche. Die Vector-API verwendet `embedding_set_id` als Set-Kennung in Anfragen und Antworten. Angeforderte Vektoren werden wie der RAG-Fragevektor als JSON-Zahlenlisten ausgegeben.

Das [Initialisierungsschema](../Vector/init.sql) definiert die Tabelle, ihre Constraints und Indizes für neue Datenbanken. Jede Vektortabelle hat eine feste Dimension. Für eine künftig unterstützte Dimension wird eine eigene Tabelle mit passenden Suchindizes eingerichtet. Die gemeinsame Vektorvalidierung erhält die erwartete Länge vom jeweiligen Aufrufer.

#### Regeln für Speicherung und Suche

- **Vektoren.** Die Vector-API prüft beim Schreiben und Suchen vor dem Datenbankzugriff, dass die JSON-Zahlenliste für die aktuelle Tabelle genau 1024 Komponenten enthält und jede Komponente in `float32` endlich darstellbar ist. Beim Schreiben und bei der Cosinus-Suche muss nach der Konvertierung mindestens eine Komponente ungleich null sein. Bei euklidischen Abfragen ist der Nullvektor zulässig. Ungültige Vektoren ergeben HTTP 400 mit einem Fehler am Feld `vector`.
- **Chunktext.** Import, Vector-API, Schema und RAG-Kontextaufbereitung verwenden dieselbe Leertextregel. Ein Chunktext muss mindestens ein Zeichen außerhalb der folgenden Unicode-Codepunkte enthalten: U+0009–U+000D, U+001C–U+0020, U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028–U+2029, U+202F, U+205F und U+3000. Die Vector-API prüft dies vor dem Datenbankzugriff. Ein Datenbank-Constraint erzwingt dieselbe Regel. Nutzbarer Chunktext bleibt einschließlich umgebenden Leerraums für Abruf und Kontextbildung erhalten.
- **HTTP und Persistenz.** In den CRUD- und Textsuchpfaden übersetzt der Handler HTTP-Eingaben und Ausgaben. Die Persistenzoperation kapselt SQL und Transaktion und liefert ein fachliches Ergebnis, etwa einen fehlenden Datensatz. Der Handler bildet daraus die zugesicherte öffentliche Antwort.

Backup und Wiederherstellung erhalten Chunktexte, Vektoren und die Schema-Constraints für zulässige Texte und eindeutige Chunk-IDs je Set. Die Bedienung beschreibt die [Projekt-README](../README.md#datenbankschema-und-wiederherstellung).

### 5.3.4 Ollama und Reranker

Für den RAG-Standardbetrieb muss Ollama `snowflake-arctic-embed2` für Embeddings und `gemma4:e4b` für Antworten bereitstellen. Die Importpipeline wählt Embedding- und gegebenenfalls Keyword-Modell aus der Versuchskonfiguration.

Das Reranker-Image installiert Flask, sentence-transformers und torch und laedt beim Build `cross-encoder/ms-marco-MiniLM-L6-v2` vor. `POST /rerank` akzeptiert optional `model`; ohne Angabe gilt `RERANK_MODEL`. Ein aktiver CrossEncoder wird bei gleicher Auswahl wiederverwendet und bei Modellwechsel ersetzt. Laden und Inferenz sind gemeinsam synchronisiert. Neue Gewichte werden bei Bedarf geladen; Modelle mit erforderlichem Remote-Code werden nicht unterstuetzt (`trust_remote_code=False`). Ladefehler liefern HTTP 503 ohne Fallback. Antworten enthalten das verwendete `model` und `ranked_documents` mit `original_index`, `score` und `text`, absteigend sortiert. Leere und ausschließlich aus Leerraum bestehende Dokumenttexte werden unverändert bewertet. Leere Dokumentlisten laden kein Modell. Der Prozess lädt das Defaultmodell beim Start im Hintergrund. Die Health-Endpunkte lesen den Modellzustand unabhängig von der Inferenzsperre.

Alle drei APIs verwenden die [gemeinsamen Health- und Info-Endpunkte](8-3-error-handling.md#gemeinsame-health--und-info-endpunkte).

### 5.3.5 Monitoring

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

#### Betriebsabnahme der Logsuche

Die Betriebsabnahme der Logsammlung verwendet je API einen lesenden HTTP-Aufruf mit eindeutiger Request-ID am regulären Container. In `podman logs` und in Grafana Explore über die provisionierte Loki-Datenquelle muss dasselbe JSON-Abschlussereignis mit Dienst, Route, Status und Dauer auffindbar sein. Nach einem Neustart von Alloy prüft ein neuer Aufruf je API die Fortsetzung der Sammlung. Die Auswahl nach stabilem Containernamen muss auch nach dem Austausch eines API-Containers im regulären Update-Ablauf greifen.

#### Datenhaltung des Monitorings

| Datenbestand | Zuständigkeit und Nutzung |
|---|---|
| Trace-Speicher | Tempo speichert die von den APIs gelieferten Traces in seinem lokalen Speicher. Grafana liest Einzeltraces und aggregierte Daten über die Tempo-Abfrageschnittstelle. |
| Logspeicher und Lesepositionen | Loki speichert JSON-Logs mit TSDB auf dem lokalen Dateisystem und verwaltet deren Aufbewahrung. Alloy speichert die Lesepositionen gesondert. |
| Grafana-Datenbank | Grafana verwaltet in seiner SQLite-Datenbank die in der Oberfläche angelegten Dashboards, Datenquellen und Benutzerkonten. |
| Konfigurations- und Dashboard-Dateien | Tempo, Loki und Alloy lesen ihre jeweilige Konfiguration aus Dateien. Grafana liest die Provisionierungsdateien für beide Datenquellen und die Dashboard-Definitionen. |

Die Zuordnung dieser Datenbestände zu Volumes und Dateieinbindungen beschreibt die [Verteilungssicht](7-verteilungssicht.md#74-persistente-daten-und-lebensdauer).

### 5.3.6 evaluate

Das eigenständige CLI `python -m evaluate` stellt zwei getrennte Module über die Unterbefehle `prepare-gold` und `run` bereit. `analyze.py` dient weiterhin der Diagnose einzelner Fragen.

| Modul | Eingaben und Zuständigkeit | Ergebnis |
|---|---|---|
| `prepare-gold` | Liest eine oder mehrere JSON-Fragenlisten mit `kapitel`, `frage`, `antwort` und `beleg`. Ermittelt die Zuordnung für das angegebene Set und den angegebenen Dokumentstand anhand der vollständigen, über die Vector-API verfügbaren Chunktexte einschließlich eventueller Anreicherung. | Selbstständiges JSON-Artefakt mit Referenzinhalten und Gold-Chunk-Zuordnung. |
| `run` | Liest das explizit gewählte Artefakt und die Versuchskonfiguration. Steuert die RAG-Evaluationsendpunkte, berechnet Kennzahlen und übergibt den Lauf an MLflow. | MLflow-Lauf mit Bewertungsgrundlagen, Metriken und Statusparametern. |

`prepare-gold` liest die vorhandenen JSON-Fragenlisten in ihrem bestehenden Format ein. Die Quelldateien bleiben unverändert. Bei einem JSON-Syntaxfehler meldet das CLI die betroffene Datei sowie Zeile und Spalte und bricht die Vorbereitung ab.

Schema v1 und eindeutige Frage-IDs gelten ausschließlich für das erzeugte Gold-Chunk-Artefakt. `prepare-gold` und `run` verwenden dafür dasselbe Modell und dieselben Format- und Konsistenzprüfungen. Der Experimentator verantwortet die Übereinstimmung des gewählten Artefakts mit dem aktuellen Chunkbestand. [ADR 9.13](9-architekturentscheidungen.md#913-gold-chunk-zuordnung-als-versioniertes-json-artefakt-speichern)

#### Schema v1 des Gold-Chunk-Artefakts

Das Beispiel zeigt die Mittelmeerfrage mit ihren vollständigen Referenzinhalten. Digest, Dokumentstand und Chunk-Zuordnung sind Beispielwerte.

```json
{
  "format_version": 1,
  "created_at": "2026-12-22T10:30:00Z",
  "embedding_set_id": "rom-chunks-1000",
  "document_version": "mommsen-2026-12-22-a",
  "references": [
    {
      "file": "mommsen_rag_gold_pg3060.json",
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }
  ],
  "questions": [
    {
      "question_id": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef:0",
      "reference_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
      "question_index": 0,
      "kapitel": "Kapitel I. Einleitung",
      "frage": "Wie beeinflusste die geographische Beschaffenheit des Mittelmeerraums die Herausbildung der frühen Hochkulturen der Alten Welt?",
      "antwort": "Das Mittelmeer verband als großes Binnenmeer Afrika, Asien und Europa und schuf durch Küstenformen und Inseln einen gemeinsamen Kulturraum. So konnten verschiedene Völker trotz unterschiedlicher Herkunft historisch ein Ganzes bilden.",
      "belege": [
        {
          "text": "Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an",
          "chunk_ids": []
        },
        {
          "text": "die drei Teile der Alten Welt scheidet und verbindet",
          "chunk_ids": ["pg3060-12"]
        }
      ],
      "gold_chunk_ids": ["pg3060-12"]
    }
  ]
}
```

| Ebene | Pflichtfelder und Typen |
|---|---|
| Artefakt | `format_version` ist die Ganzzahl `1`. `created_at` ist ein UTC-Zeitstempel. `embedding_set_id` und `document_version` sind nichtleere Zeichenketten. `references` und `questions` sind nichtleere Listen. |
| Referenz | `file` ist der nichtleere Dateiname zur Herkunftsangabe. `sha256` enthält den SHA-256-Digest der ursprünglichen Dateibytes als 64 kleingeschriebene Hexzeichen. |
| Frage | `reference_sha256` verweist auf einen Eintrag in `references`. `question_index` ist eine nichtnegative Ganzzahl. `question_id`, `kapitel`, `frage` und `antwort` sind nichtleere Zeichenketten. `belege` ist eine nichtleere Liste. `gold_chunk_ids` ist eine Liste eindeutiger, nichtleerer Chunk-IDs. |
| Beleg | `text` ist der nichtleere Belegtext. `chunk_ids` ist eine Liste eindeutiger, nichtleerer Chunk-IDs. Eine leere Liste steht für einen geprüften Beleg ohne vollständigen Treffer. |

`prepare-gold` bildet die Frage-ID als `<reference_sha256>:<question_index>`. Der Index ist die nullbasierte Position in der ursprünglichen Fragenliste. Dieselben Dateibytes und dieselbe Position ergeben dieselbe ID über mehrere Vorbereitungen hinweg, unabhängig vom Dateipfad, der Reihenfolge der ausgewählten Dateien oder der Embedding-Set-ID. Nach einer Änderung der Dateibytes bezeichnet der neue Digest einen neuen Referenzstand.

- Doppelt ausgewählte Referenzdateien mit demselben Digest, doppelte Frage-IDs und identische Frageeinträge aus Kapitel, Frage, Antwort und Belegliste führen zu einem Eingabefehler. Gleicher Fragetext mit abweichender Antwort oder Belegliste bleibt zulässig.
- Doppelte Belege innerhalb derselben Frage führen zu einem Eingabefehler. Für diesen Vergleich gelten die Normalisierung von Großschreibung und Leerraum sowie die Gleichwertigkeit von `...` und `…`. Derselbe Beleg darf bei unterschiedlichen Fragen vorkommen.
- Dieselbe Chunk-ID darf in den Trefferlisten mehrerer Belege stehen. In jeder einzelnen ID-Liste steht sie höchstens einmal. `gold_chunk_ids` muss der eindeutigen Vereinigung aller Trefferlisten der Frage entsprechen. Belegabdeckung und Bewertbarkeit werden daraus und aus den Belegtreffern abgeleitet.

`prepare-gold` prüft das Artefakt vor dem Schreiben. `run` weist eine fehlende oder unbekannte Formatversion sowie fehlende, unbekannte, typfalsche oder widersprüchliche Felder vor RAG-Aufrufen und vor der MLflow-Laufanlage zurück. Die Meldung nennt Artefaktdatei und betroffenes Feld. [EVAL-09](../requirements/EVAL-09.md)

`evaluate` verwendet die Evaluationsendpunkte der RAG-API und berechnet die fachlichen Kennzahlen. Für G-Eval baut `evaluate run` den Quellenblock selbst aus der geordneten, bis `top_k` begrenzten Trefferliste der Generierungsanfrage. Client und RAG-API verwenden dieselben Regeln zur Auswahl nutzbarer Chunktexte und verbinden diese in Eingabereihenfolge mit einem Zeilenumbruch. Die Benutzervorlage bindet diesen Block über `{context}` ein. Der Client hält die wirksame Konfiguration einschließlich der Eingabeparameter und der Bewertungsmethode fest.

`generation.system_prompt` und `generation.user_prompt` sind Pflichtfelder. `evaluate run` lehnt fehlende, leere oder ausschließlich aus Leerraum bestehende Vorlagen vor dem ersten Modellaufruf als Konfigurationsfehler ab. Die Benutzervorlage muss einen wirksamen Formatplatzhalter `{context}` enthalten. `{{context}}` wird beim Formatieren zu wörtlichem Text und erfüllt die Vorgabe nicht.

Der Quellenblock geht in den Generierungsprompt ein. Die HTTP-Antwort von `/evaluate/generate` liefert die verwendeten Chunk-IDs in `chunks`.

Für MRR und Recall@k begrenzt `top_k` die bewertete Rangliste und bestimmt zugleich das `k` der Recall-Metrik. Bei aktivem Reranking übergibt `evaluate` denselben Wert an den Reranking-Schritt und bewertet dessen sortierte Ausgabe. Ohne Reranking bewertet er die Retrieval-Liste in ihrer ursprünglichen Reihenfolge bis `top_k`. Kürzere Listen bleiben gültig und werden mit allen vorhandenen Treffern unter dem konfigurierten `k` bewertet. In beiden Laufmodi übergibt `evaluate` dieselbe begrenzte Rangliste in dieser Reihenfolge an den Generierungsschritt. `num_results` bestimmt die Zahl der angeforderten Retrieval-Kandidaten.

In der Abschlussübersicht kennzeichnet `evaluate run` jede Frage ohne Gold-Chunk mit Fragetext und `question_id` als „nicht bewertbar für MRR und Recall@k“. Diese Fragen bleiben aus beiden Retrieval-Mittelwerten ausgeschlossen. Der Ausweis erfolgt in der CLI-Ausgabe. Ein separater Ergebnisbericht ist dafür nicht vorgesehen. [EVAL-09-R6](../requirements/EVAL-09.md#fachliche-regeln)

#### Kontextgrenze bei Generierung und Bewertung

Für `evaluate run` senden der Generierungsschritt der RAG-API und die Ollama-Anbindung von G-Eval bei ihren Modellaufrufen jeweils `truncate: false` und `shift: false` als Felder auf oberster Ebene des JSON-Requests. G-Eval erhält den Quellenblock der Antwortgenerierung. Meldet Ollama bei einem der beiden Aufrufe einen zu langen Prompt, bricht der Client den gesamten Lauf als technischen Fehler ab. Ein solcher Abbruch zählt weder als `no_context` noch als gemessene Null.

Meldet Ollama bei der Antwortgenerierung oder bei G-Eval `done_reason: length`, bricht `evaluate` den gesamten Lauf auch bei HTTP 200 als technischen Fehler ab. Der jeweilige Ollama-Adapter prüft den Abbruchgrund, bevor er den Antworttext oder das Bewertungsurteil weitergibt.

Der Betreiber stellt das wirksame Kontextfenster für Antwortmodell und G-Eval-Bewerter in der Ollama-Betriebsumgebung ein. Die JSON-Versuchskonfiguration enthält kein Feld `num_ctx`. Das Tokenbudget muss auch bei größerem `top_k` in beiden Aufrufen für Eingabe und Ausgabe ausreichen. Für G-Eval zählen zusätzlich Soll-Antwort, Ist-Antwort und Bewertungsrubrik. [ADR 9.15](9-architekturentscheidungen.md#915-kontextfenster-für-evaluation-im-modellbetrieb-festlegen)

#### JSON-Versuchskonfiguration

`run --config` liest eine JSON-Datei je Versuch. Das folgende Beispiel aktiviert Reranking.

```json
{
  "name": "rom-mit-reranking",
  "embedding_set_id": "rom-chunks-1000",
  "embedding_model": "snowflake-arctic-embed2",
  "metric": "cosine",
  "num_results": 20,
  "top_k": 5,
  "reranking": {
    "enabled": true,
    "model": "cross-encoder/ms-marco-MiniLM-L6-v2"
  },
  "generation": {
    "model": "gemma4:e4b",
    "system_prompt": "Beantworte die Frage anhand des Quellenkontexts. Benenne fehlende Angaben.",
    "user_prompt": "Quellenkontext:\n{context}\n\nFrage: {question}"
  }
}
```

| Feld | Bedeutung und Übergabe |
|---|---|
| `name` | Frei vergebener, nichtleerer Name der Versuchskonfiguration. `evaluate` speichert ihn in MLflow als `experiment_config_name`. Bei fachlichen Änderungen vergibt der Experimentator für neue Läufe einen neuen Namen und verantwortet die Zuordnung. |
| `embedding_set_id` | Set für die Vektorsuche. Die ID muss derjenigen im Gold-Chunk-Artefakt entsprechen. |
| `embedding_model` | Erwartetes Modell für das Set und das Frageembedding. Der Experimentator übernimmt es aus der dokumentierten Set-Zuordnung. Der Client gleicht es vor dem Lauf mit dem von der RAG-API unter `/actuator/info` gemeldeten Embedding-Modell ab. Das Feld schaltet das Dienstmodell nicht um. Bei Abweichung startet die Bewertung nicht. |
| `metric`, `num_results` | Suchmetrik und angeforderte Kandidatenzahl für `/evaluate/retrieve`. |
| `top_k` | Positive ganzzahlige Grenze der bewerteten Rangliste und zugleich Recall-Grenze. Bei aktivem Reranking geht derselbe Wert an `/evaluate/rerank`. |
| `reranking.enabled`, `reranking.model` | Der boolesche Schalter entscheidet über den Reranking-Aufruf. Bei `true` ist die Modellkennung erforderlich und wird als `reranker` übergeben. Bei `false` bleibt eine vorhandene Modellkennung inaktiv. |
| `generation.model`, `generation.system_prompt`, `generation.user_prompt` | Antwortmodell und beide verpflichtenden Promptvorlagen für `/evaluate/generate`. Der Client übergibt das Modell als `answer_model` und beide Vorlagen unverändert unter ihren Feldnamen. Die RAG-API setzt Quellenkontext und Frage in die entsprechenden Platzhalter ein. |

#### Zusatzmetriken

`evaluate run` ruft zusätzliche Metrikberechnungen direkt im Code auf. Eine neue Zusatzmetrik wird durch ihre Berechnung und einen Aufruf an der passenden Stelle ergänzt. Die JSON-Versuchskonfiguration enthält kein Feld `additional_metrics`.

#### Technische Fehler und Neustart

Scheitert ein Verarbeitungsschritt für eine einzelne Frage technisch, bricht `evaluate run` die Bewertung ab und meldet die betroffene Frage und den Schritt. Aus den bis dahin bewerteten Fragen werden keine Versuchsergebnisse an MLflow veröffentlicht. Ein erfolgreicher Retrieval-Aufruf ohne Treffer und `no_context` mit Ersatzantwort sind reguläre Ergebnisse. Der Client führt die Bewertung nach den fachlichen Regeln fort.

Für einen vollständig bewerteten Versuch übergibt die CLI die Daten gemäß dem [MLflow-Datenvertrag](#mlflow-datenvertrag) und steuert den [Rückleseabgleich und Laufabschluss](#mlflow-lauf-abschließen) als Tracking-Client.

Scheitert die Übergabe, meldet die CLI den fehlgeschlagenen Lauf mit der Lauf-ID, sofern sie bekannt ist. Kann sie nach einem Abschlussaufruf den Status nicht feststellen, meldet sie den Abschluss als unbestätigt und gibt Lauf-ID und `evaluate_attempt_id` aus. Bei einem erneuten Aufruf mit der gewählten Konfiguration und demselben Artefakt bewertet sie alle Fragen neu und veröffentlicht unter einer neuen Lauf-ID.

Vor der MLflow-Laufanlage gibt `evaluate` die `evaluate_attempt_id` als menschenlesbaren UTC-Zeitstempel mit Mikrosekunden aus, zum Beispiel `2026-12-22T14:26:24.123456Z`. Bei unklarem Ausgang wiederholt die CLI die Laufanlage nicht automatisch. Ein neuer Aufruf erhält einen neuen Zeitstempel. Die Kennung dient der [Klärung unvollständiger Tracking-Läufe](#unklare-laufanlage-und-unvollständige-läufe).

#### Technische Abnahme von evaluate

Die Prüfungen verwenden `python -m evaluate prepare-gold` und `python -m evaluate run`. Fachliche Sollwerte stehen in [EVAL-09](../requirements/EVAL-09.md#abnahmebeispiele). Referenzdateien und Ausgaben liegen im temporären Testbereich. RAG und Vector-API verwenden isolierte Testressourcen. Modellprüfungen nutzen den lokalen Ollama-Dienst mit den vorgesehenen Modellen.

| Szenario | Teststufe | Prüfumfang und Abhängigkeiten |
|---|---|---|
| FUE-01 · Referenzdatensatz bewerten | Unit- und Schnittstellentests, optionale Modellintegration | Mit festen Ranglisten Gold-Chunk-IDs, MRR, Recall@k, Belegabdeckung und den Ausschluss einzelner oder aller Fragen ohne Gold-Chunk prüfen. Der Schnittstellentest verfolgt den Quellenkontext vom Generierungsaufruf bis zum Bewerter. Für EVAL-09-S4 und S5 prüft die optionale Modellintegration mit lokalem Ollama, `gemma4:e4b` und der festgelegten G-Eval-Rubrik die Rangfolgen und deren Begründung anhand fester Ist-Antworten. [ADR 9.14](9-architekturentscheidungen.md#914-answer-correctness-mit-g-eval-bewerten) |
| FUE-04 · Gold-Chunk-Zuordnung wiederverwenden | Podman-Standardintegration für `prepare-gold`, Schnittstellentest für `run` | Zwei Referenzdateien und einen isolierten pgvector-Bestand verwenden. `prepare-gold` führt Kandidatensuche und Chunk-Abruf über die reale Vector-API aus. Die JSON-Datei je Beleg und Frage prüfen. Zwei `run`-Aufrufe verwenden dasselbe Artefakt ohne Zugriff auf die ursprünglichen Referenzdateien und ohne Belegsuche. Für den Schnittstellentest genügen kontrollierte RAG- und Tracking-Antworten. |
| FUE-06 · Ranglisten mit und ohne Reranking bewerten | Unit- und CLI-Schnittstellentests, optionale RAG-Integration | Geordnete Antwortlisten kontrolliert vorgeben und beide CLI-Modi einschließlich kürzerer Listen prüfen. Der Schnittstellentest prüft die Weitergabe von `num_results`, `top_k` und Modellparametern. In beiden Modi muss die Trefferliste der Generierungsanfrage in Inhalt und Reihenfolge der bewerteten Liste entsprechen. EVAL-09-S1 prüft, dass ein Gold-Treffer auf Rang 2 bei `top_k = 1` auch für MRR außerhalb der Liste liegt. Die optionale RAG-Integration prüft beide Aufrufketten mit realer RAG-API und aktiviertem beziehungsweise deaktiviertem Reranker. |

- **Bewertbarkeit je Frage.** Über `evaluate run` einen Referenzdatensatz mit einer Frage ohne Gold-Chunk und einer bewertbaren Frage ohne Gold-Treffer auswerten. In der CLI-Abschlussübersicht muss die erste Frage mit Fragetext und `question_id` als „nicht bewertbar für MRR und Recall@k“ erkennbar sein. Sie bleibt aus beiden Mittelungen ausgeschlossen. Die zweite Frage geht mit gemessener Null in beide Mittelungen ein. Für den Nachweis genügt die CLI-Ausgabe.
- **Quellenblock für G-Eval.** Im CLI-Schnittstellentest die Generierungsantwort ohne `context` vorgeben. Mit verschiedenen markierten Chunktexten prüfen, dass der von `evaluate` gebildete G-Eval-Quellenblock dem im tatsächlich gesendeten Ollama-Prompt eingesetzten Quellenblock in Inhalt und Reihenfolge entspricht. Der Nachweis verwendet die Generierungsanfrage und den Aufruf des Bewerters.
- **Ungültige Promptvorlagen.** Jeweils eines der beiden Pflichtfelder weglassen, leer lassen oder nur mit Leerraum belegen. Zusätzlich eine Benutzervorlage ohne Kontextplatzhalter und eine mit ausschließlich maskiertem `{{context}}` als Kontextangabe prüfen. `evaluate run` lehnt jede dieser Konfigurationen vor dem ersten Modellaufruf ab.
- **Ollama-Kontextgrenze.** Über `python -m evaluate run` dieselbe Versuchskonfiguration und dasselbe Gold-Artefakt mit unterschiedlichen Kontextfenstern in der isolierten Ollama-Betriebsumgebung prüfen. Bei ausreichendem Fenster erhalten Antwortmodell und G-Eval denselben vollständigen Quellenblock. Am Transport für beide Aufrufe `truncate: false` und `shift: false` auf oberster Ebene prüfen. Das Betriebsfenster so verkleinern, dass der Aufruf einmal bei der Generierung und in einem separaten Lauf erst bei G-Eval wegen Überlänge scheitert. In beiden Fällen nennt die CLI Frage und Schritt. Zusätzlich an der Ausgabegrenze prüfen, dass kein Kontext verschoben wird. [ADR 9.15](9-architekturentscheidungen.md#915-kontextfenster-für-evaluation-im-modellbetrieb-festlegen)
- **Answer-Correctness-Aggregation.** Im CLI-Schnittstellentest feste G-Eval-Werte von 0,8 und 0,6 sowie eine dritte Frage mit `no_context` vorgeben. Der Laufwert beträgt `1,4 / 3`, der Bewerter wird zweimal aufgerufen, und das Laufergebnis enthält `no_context_count = 1`. Eine generierte Antwort ohne Gold-Chunk bleibt in der Mittelung. Bei ausschließlich `no_context` sind `answer_correctness = 0` als Messwert und die Gesamtzahl der Fragen als `no_context_count` zu prüfen.
- **Ollama-Ausgabegrenze.** Für Antwortgenerierung und G-Eval getrennt eine Ollama-Antwort mit HTTP 200 und `done_reason: length` vorgeben. Bei der Generierung darf auch ein plausibler Antworttext nicht an G-Eval weitergegeben werden. Bei G-Eval muss auch ein syntaktisch gültiges Bewertungs-JSON mit diesem Abbruchgrund zum technischen Laufabbruch führen. In beiden Fällen nennt `evaluate run` Frage und Schritt.
- **Belegsuche und Artefakt.** Im Unit-Test beide Wildcards, Leerraumnormalisierung, wörtliche SQL-Musterzeichen und unveränderte Umlautschreibweisen prüfen. Die Vector-Integration verwendet Chunks mit und ohne Anreicherung, Zeilenumbrüche sowie einen Kandidaten, der nur wegen eines zusätzlichen Worts im Suchmuster auftaucht. Ein Beleg über Chunk-Grenzen zählt nur bei einem vollständigen Treffer im selben Chunk. Bei einem Fehler beim Suchen oder Laden steht kein verwendbares Artefakt bereit.
- **Technischer Fehler vor der Veröffentlichung.** Einen Fehler bei der zweiten Frage auslösen und prüfen, dass die CLI Frage und Schritt meldet. Erfolgreiche leere Trefferlisten und `no_context` bleiben fachliche Ergebnisse.
- **Übergabe der Promptvorlagen.** Zwei mehrzeilige Vorlagen mit Markern übergeben und am Ollama-Aufruf Systemprompt und Benutzerprompt mit Frage und Quellenblock prüfen.

### 5.3.7 MLflow

MLflow speichert die Versuchsläufe samt Bewertungsgrundlagen und stellt die Standard-Vergleichsseite bereit. Statusparameter für nicht bewertbare Metriken erscheinen unter **Parameters**, gemessene Werte einschließlich `0` unter **Metrics**. [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen) · [Verteilungssicht](7-verteilungssicht.md#77-mlflow-tracking)

#### MLflow-Datenvertrag

MLflow speichert je veröffentlichter Ausführung einer Versuchskonfiguration einen Lauf. Die Standard-Vergleichsansicht zeigt die für die Einordnung erforderlichen Angaben unter **Parameters** und **Metrics**.

| Bereich | Felder und Bedeutung |
|---|---|
| Referenzstand | `reference_dataset_id` ist der SHA-256-Digest der lexikografisch sortierten Referenzdatei-Digests aus dem Gold-Chunk-Artefakt. Für die Berechnung werden die kleingeschriebenen Hexwerte mit jeweils einem Zeilenumbruch dazwischen und ohne abschließenden Zeilenumbruch als UTF-8 kodiert. Die Kennung ist unabhängig von Dateipfad, Auswahlreihenfolge und Embedding-Set. |
| Verwendete Gold-Zuordnung | `gold_artifact_name` ist der eindeutige Dateiname des ausgewählten lokalen Artefakts. `document_version` und `embedding_set_id` ordnen die Datei fachlich ein. Der Experimentator vergibt bei einer neuen Zuordnung einen neuen Namen und bewahrt zuvor verwendete Dateien unverändert lokal auf. |
| Wirksame RAG-Parameter | `experiment_config_name`, `embedding_model`, `metric`, `num_results`, `top_k`, `reranking_enabled`, `reranker_model` und `answer_model`. Modellkennungen stammen aus den Rückmeldungen der Dienste, soweit diese vorliegen. Ein im gesamten Lauf übersprungenes Reranking- oder Antwortmodell erscheint als „nicht angewendet“. Seine konfigurierte Kennung bleibt im Konfigurationsartefakt erhalten. |
| Bewertungsgrundlagen | Gesamtzahl der Referenzfragen, Anzahl der für Retrieval bewertbaren Fragen, Anzahl abgedeckter und Anzahl aller Referenzbelege sowie Bewertermodell, Rubrikversion und DeepEval-Version. |
| Ergebnisse | Unter **Metrics** stehen gemessene Werte einschließlich `0` für `mrr`, `recall_at_<k>` mit `k = top_k`, `answer_correctness`, `no_context_count`, Laufzeitmetriken und Zusatzmetriken. Bei fehlender Bewertbarkeit steht unter **Parameters** der zugehörige `<Metrikschlüssel>_status` mit „nicht bewertbar“. Fehlen beide Einträge in einem abgeschlossenen Lauf, wurde die Kennzahl nicht erhoben. |

Die Laufzeitmetriken sind arithmetische Mittel in Sekunden. Für jedes Schrittmittel zählen die serverseitigen Zeiten der Fragen, für die der jeweilige Evaluationsaufruf ausgeführt wurde. Das Gesamtmittel umfasst alle Referenzfragen eines abgeschlossenen Laufs.

| Metrikschlüssel | Messgröße |
|---|---|
| `avg_retrieval_duration_seconds` | `timings.retrieval_duration` aus Retrieve, auch bei leerer Trefferliste. |
| `avg_reranking_duration_seconds` | `timings.reranking_duration` aus Rerank. Bei leerer Trefferliste überspringt `evaluate run` den Reranking-Aufruf. |
| `avg_generation_duration_seconds` | `timings.generation_duration` aus Generate. Bei `no_context` zählt die gemessene Zeit für Kontextprüfung und Ersatzantwort. |
| `avg_total_duration_seconds` | Vom Client gemessene Zeit je Frage vom Start des Retrieval-Aufrufs bis zum Empfang der Generierungsantwort. Sie umfasst HTTP-Übertragung und Verarbeitung zwischen den RAG-Aufrufen. G-Eval und MLflow-Veröffentlichung liegen außerhalb dieses Intervalls. |

Bei leerer Trefferliste ruft `evaluate run` Generate mit der leeren Liste auf. Die gemessene Gesamtzeit bis zur `no_context`-Antwort geht in das Gesamtmittel ein. Findet in einem Lauf kein Reranking statt, bleiben Messwert und Status für `avg_reranking_duration_seconds` unbelegt. Das gilt bei deaktiviertem Reranking ebenso wie bei aktiviertem Reranking mit durchgehend leeren Trefferlisten. `reranking_enabled` hält fest, ob Reranking konfiguriert war.

Das MLflow-Konfigurationsartefakt enthält die Eingabekonfiguration, die wirksamen Werte einschließlich des Einsatzes der jeweiligen Modelle und die Bewertungsgrundlagen des Bewerters einschließlich Rubriktext und Version. Es speichert die System- und Benutzervorlage unverändert im konfigurierten Wortlaut einschließlich Zeilenumbrüchen und Platzhaltern. Es hält fest, ob die Vorlagen im Lauf angewendet wurden. Bei ausschließlich `no_context` bleiben beide Vorlagen als „nicht angewendet“ abrufbar. Damit bleibt die verwendete Konfiguration nach späteren Änderungen der lokalen Datei nachvollziehbar. Das Gold-Chunk-Artefakt verbleibt lokal. Ausgefüllte Prompts je Frage, Fragen, Soll-Antworten, Belege und Gold-Chunk-IDs werden im Konfigurationsartefakt nicht gespeichert. [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen) · [ADR 9.13](9-architekturentscheidungen.md#913-gold-chunk-zuordnung-als-versioniertes-json-artefakt-speichern)

Pflicht- und Zusatzmetriken verwenden denselben Veröffentlichungsweg. Jede vorgesehene Berechnung liefert einen stabilen Metrikschlüssel und entweder einen numerischen Messwert oder den Zustand „nicht bewertbar“. [EVAL-09-R4](../requirements/EVAL-09.md#fachliche-regeln) · [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen)

#### MLflow-Lauf abschließen

Die Tracking-Schnittstelle stellt Laufanlage mit Status `RUNNING`, synchrone Schreib- und Leseaufrufe, Artefaktzugriff und Statuswechsel bereit. Nach vollständiger Bewertung legt `evaluate run` darüber den Lauf an. Der Client schreibt die Laufdaten synchron und lädt das vollständige Konfigurationsartefakt hoch. Vor dem Abschluss liest er dieselbe Lauf-ID zurück und gleicht die gespeicherten Parameter, Metrikstatus und Messwerte mit den erwarteten Daten ab. Bei gemessener Null muss der Zahlenwert vorhanden sein. Bei einer nicht bewertbaren Kennzahl darf kein Zahlenwert vorliegen. Der Client lädt das Konfigurationsartefakt über MLflow herunter und gleicht den Inhalt bytegenau mit der hochgeladenen Datei ab.

Der Rückleseabgleich erwartet für `avg_reranking_duration_seconds` genau dann einen numerischen Messwert, wenn im Lauf mindestens ein Reranking-Aufruf ausgeführt wurde. Ohne einen solchen Aufruf müssen Messwert und Statusparameter fehlen. Das gilt auch bei `reranking_enabled = true` und durchgehend leeren Trefferlisten.

Erst nach erfolgreichem Abgleich setzt der Client den Lauf auf `FINISHED`. Geht die Antwort auf den Abschlussaufruf verloren, liest er den Status derselben Lauf-ID zurück. Ein bestätigter Status `FINISHED` gilt als erfolgreicher Abschluss. Ein Fehler oder eine Abweichung vor dem Abschluss verhindert die Markierung als `FINISHED`.

#### Unklare Laufanlage und unvollständige Läufe

Der Anlageaufruf übergibt die von der CLI ausgegebene Kennung als MLflow-Tag `evaluate_attempt_id`. Geht die Antwort mit der Lauf-ID verloren, kann der Experimentator im betreffenden Experiment nach `tags.evaluate_attempt_id = '2026-12-22T14:26:24.123456Z'` filtern und einen eindeutig gefundenen unvollständigen Lauf manuell löschen. MLflow erzwingt die Eindeutigkeit des Tags nicht. Mehrere Treffer gelten als Konflikt und müssen vor dem Löschen geklärt werden. Nach einem Timeout kann eine sofortige Suche noch leer sein. Der Experimentator prüft erneut, sobald der Tracking-Dienst erreichbar und die ursprüngliche Anfrage abgearbeitet ist.

Hat MLflow bereits Teilergebnisse gespeichert, prüft der Experimentator den Status und löscht den eindeutig identifizierten unvollständigen Lauf manuell. Abgeschlossene Läufe bleiben für den Vergleich verfügbar.

#### Technische Abnahme der MLflow-Anbindung

Für Veröffentlichung und Rückleseabgleich dient `evaluate run` als Aufrufer. Langzeitabruf und Vergleich werden über die Tracking-Schnittstelle und die Standardansicht im Browser geprüft. Die fachlichen Abnahmebeispiele stehen in [EVAL-10](../requirements/EVAL-10.md#abnahmebeispiele).

| Szenario | Teststufe | Prüfumfang und Abhängigkeiten |
|---|---|---|
| FUE-02 · Gespeicherte Läufe vergleichen | Optionale MLflow-Integration mit Browser | Über `evaluate run` veröffentlichte Läufe nach einem Neustart in der Standardansicht auswählen. Nur die ausgewählten Läufe erscheinen mit den gespeicherten Werten und ihren Bewertungsgrundlagen. Dafür ist kein Monitoring-Dienst erforderlich. |
| FUE-03 · Metriken eindeutig darstellen | Optionale MLflow-Integration mit Browser | Die beiden Läufe aus dem folgenden Abnahmebeispiel auswählen und die drei Zustände je Metrikschlüssel prüfen. |
| FUE-05 · Gold-Chunks nach Wiederholungsimport neu zuordnen | Podman-Integration mit Vector-API und MLflow | Den Wiederholungsimport und den späteren Abruf beider Zuordnungen anhand der Dateinamen im Prüffall **Gold-Zuordnung nach Wiederholungsimport nachvollziehen** prüfen. |
| FUE-07 · Nach Containerwechsel wiederanlaufen | Optionale MLflow-Integration unter Podman | Einen abgeschlossenen Lauf mit Konfigurationsname und Bewertungsgrundlagen speichern, den isolierten Tracking-Container mit demselben Testvolume neu erstellen und den Test-RAG-Stack stoppen. Lauf-ID, `experiment_config_name`, Bewertungsgrundlagen, Status und ursprüngliche Messwerte über denselben Tracking-Zugang prüfen. |

**Abnahmebeispiel für `top_k = 5` und `top_k = 15`.** Über `evaluate run` zwei Läufe mit kontrollierten Eingaben abschließen. Lauf A verwendet `top_k = 5` und hat eine bewertbare Frage ohne Gold-Treffer. Lauf B verwendet `top_k = 15` und hat keine bewertbare Retrieval-Frage. Eine Zusatzmetrik wird erst in Lauf B erhoben. In der MLflow-Standardansicht beide Läufe auswählen und Folgendes prüfen:

- `top_k` ist je Lauf sichtbar. In A stehen `mrr = 0` und `recall_at_5 = 0` unter **Metrics**. In B stehen `mrr_status` und `recall_at_15_status` mit „nicht bewertbar“ unter **Parameters**, jeweils ohne Messwert.
- Für `recall_at_15` in A und `recall_at_5` in B fehlen jeweils Messwert und Status. Die unterschiedlichen Recall-Grenzen erscheinen als eigenständige Kennzahlen. Die Zusatzmetrik hat nur in B einen Eintrag. Der fehlende Eintrag ist jeweils eindeutig als fehlende Erhebung erkennbar.
- `answer_correctness` und `no_context_count` sind für beide Läufe unter denselben jeweiligen Schlüsseln sichtbar.

- **Gold-Zuordnung nach Wiederholungsimport nachvollziehen.** Im isolierten Testbestand mit `prepare-gold` die Datei `mommsen-rom-chunks-1000-2026-12-26-a.gold.json` erzeugen und über `evaluate run` Lauf A mit gemessenem MRR von `0` veröffentlichen. Nach einem Wiederholungsimport unter derselben Set-ID enthält der Testbestand keinen Gold-Chunk mehr. Für den neuen Dokumentstand eine zweite Datei `mommsen-rom-chunks-1000-2026-12-26-b.gold.json` erzeugen und sie für Lauf B verwenden. Beide Dateien lokal aufbewahren. Beim späteren Vergleich in MLflow anhand von `gold_artifact_name` die jeweilige Datei öffnen und die ursprünglichen Gold-Chunk-IDs in A sowie die fehlenden Gold-Chunk-IDs in B prüfen. A zeigt weiterhin seine ursprüngliche Belegabdeckung und den gemessenen MRR von `0`. B zeigt seinen neuen Dokumentstand, seine Belegabdeckung und MRR als „nicht bewertbar“.
- **Vergleich nach unterbrochener Veröffentlichung.** In einem isolierten MLflow-Experiment über `evaluate run` Lauf A mit `top_k = 5` und Lauf B mit `top_k = 15` abschließen. Beim dritten Lauf den Upload des Konfigurationsartefakts unterbrechen, nachdem MLflow bereits Metriken gespeichert hat. Die CLI meldet den Uploadfehler und die Lauf-ID von C. C hat keinen Status `FINISHED`. Im Browser die Laufübersicht auf `FINISHED` eingrenzen und A und B markieren. C fehlt in dieser Auswahl. **Compare** zeigt genau A und B mit ihren ursprünglichen Werten, beiden `top_k`-Parametern und getrennten Recall-Kennzahlen.
- **Mittlere RAG-Laufzeiten.** Im CLI-Schnittstellentest Retrieval-Zeiten von 1 und 3 Sekunden für zwei Fragen vorgeben. Bei aktiviertem Reranking liefert nur die erste Frage Treffer und wird in 2 Sekunden neu sortiert. Bei der zweiten Frage überspringt der Client Rerank und ruft Generate mit leerer Liste auf. Generate liefert nach 4 beziehungsweise 0,1 Sekunden eine Antwort beziehungsweise `no_context`. Die kontrollierte Client-Uhr misst je Frage 8 und 4 Sekunden bis zur Generate-Antwort. MLflow erhält für `avg_retrieval_duration_seconds`, `avg_reranking_duration_seconds`, `avg_generation_duration_seconds` und `avg_total_duration_seconds` die Werte 2, 2, 2,05 und 6. In zwei separaten Läufen mit deaktiviertem Reranking beziehungsweise aktiviertem Reranking und durchgehend leeren Trefferlisten bleiben Messwert und Status der Reranking-Kennzahl unbelegt. `reranking_enabled` zeigt den jeweiligen Konfigurationswert.
- **Pflichtvorlagen und Archivierung in MLflow.** Zwei mehrzeilige Promptvorlagen mit unterschiedlichen Markern verwenden. Nach `FINISHED` die lokale Versuchskonfiguration ändern und das Konfigurationsartefakt aus MLflow herunterladen. Beide ursprünglichen Vorlagen müssen mit Markern, Zeilenumbrüchen und Platzhaltern erhalten und als angewendet ausgewiesen sein. Im Artefakt dürfen keine pro Frage ausgefüllten Prompts stehen. In einem Lauf mit ausschließlich `no_context` muss der Lauf regulär abschließen und beide Vorlagen unverändert als „nicht angewendet“ ausweisen.
- **Technischer Laufabbruch.** Einen Fehler nach dem ersten erfolgreichen MLflow-Schreibvorgang auslösen. Der Lauf wird als fehlgeschlagen gemeldet und die bekannte Lauf-ID ausgegeben. In der Integration löscht der Experimentator den unvollständigen Testlauf manuell. Ein erneuter CLI-Aufruf wertet alle Fragen aus und veröffentlicht unter einer neuen Lauf-ID.
- **Verlorene Antwort bei der MLflow-Laufanlage.** Im CLI-Schnittstellentest prüfen, dass die `evaluate_attempt_id` als UTC-Zeitstempel mit Mikrosekunden vor dem Anlageaufruf ausgegeben und im selben Aufruf als Tag übergeben wird. In der isolierten MLflow-Integration die Antwort mit der Lauf-ID erst nach erfolgreicher Anlage unterdrücken. Das CLI meldet den Fehler ohne erneuten Anlageaufruf. Der Experimentator findet den unvollständigen Testlauf im vorgesehenen Experiment anhand des ausgegebenen Tags und löscht ihn manuell. Ein neuer CLI-Aufruf verwendet einen neuen Zeitstempel und eine neue Lauf-ID.
- **Vollständiger MLflow-Abschluss.** Im CLI-Schnittstellentest prüfen, dass Run-Parameter, Metrikstatus und Messwerte zurückgelesen und abgeglichen werden. Eine gemessene Null muss als Zahlenwert vorliegen. Für eine nicht bewertbare Kennzahl muss der Zahlenwert fehlen. Das heruntergeladene Konfigurationsartefakt muss bytegleich mit der hochgeladenen Datei sein. Fehlende oder abweichende Daten sowie ein fehlgeschlagener Abruf verhindern den Aufruf zur Markierung als `FINISHED`. In der isolierten MLflow-Integration den erfolgreichen Abgleich und den anschließenden Statuswechsel prüfen.
- **Verlorene Antwort beim MLflow-Abschluss.** In der isolierten Integration die Antwort erst unterdrücken, nachdem MLflow den von der CLI angeforderten Status `FINISHED` gespeichert hat. Das CLI muss dieselbe Lauf-ID abfragen und nach bestätigtem Status Erfolg melden. Im Schnittstellentest zusätzlich eine gescheiterte Statusabfrage vorgeben. Das CLI muss den Abschluss als unbestätigt melden und Lauf-ID sowie `evaluate_attempt_id` ausgeben. Beide Fälle dürfen keinen weiteren Lauf anlegen.
- **Reranking-Zeit beim MLflow-Abschluss.** Über `evaluate run` im CLI-Schnittstellentest einen Lauf mit mindestens einem ausgeführten Reranking-Aufruf prüfen. Der Rückleseabgleich verlangt den erwarteten numerischen Wert für `avg_reranking_duration_seconds`. Ein fehlender oder abweichender Wert verhindert `FINISHED`. In Läufen mit deaktiviertem Reranking sowie mit aktiviertem Reranking und durchgehend leeren Trefferlisten gelingt der Abgleich bei fehlendem Messwert und fehlendem Statusparameter. Ein unerwarteter Wert oder Statusparameter verhindert in beiden Fällen `FINISHED`.
- **Durchgängige Abnahme.** Einen Kleinkorpus in ein isoliertes Set importieren, über `prepare-gold` zuordnen, mit `run` über die RAG-API und lokale Modelle bewerten und in MLflow veröffentlichen. Die Standardansicht prüft die Übergabe aus einem tatsächlich ausgeführten CLI-Lauf. Die deterministischen Metrikwerte und die zwei G-Eval-Rangfolgen werden zusätzlich in ihren fokussierten Prüfungen abgesichert.
- **Isolation.** MLflow verwendet einen eigenen Testcontainer mit Loopback-Port sowie eine eigene SQLite-Datei und Artefaktablage im Testvolume. Containerwechsel und manuelles Löschen betreffen ausschließlich diese Testressourcen.
- **Veröffentlichung an der Modellgrenze.** Bei ausreichendem Kontextfenster veröffentlicht `evaluate` den Lauf, gleicht die gespeicherten Daten ab und fordert den Status `FINISHED` an. MLflow speichert den bestätigten Status. Scheitert die Antwortgenerierung oder G-Eval an der Kontext- oder Ausgabegrenze, wird kein MLflow-Lauf angelegt.

### 5.3.8 Image-Build

Das [gemeinsame Buildskript](../scripts/build_image.py) baut die Images der Vector-API, der RAG-API und des Rerankers aus einem temporären Kontext. Der Kontext enthält ausschließlich die für den jeweiligen Dienst deklarierten Dateien und die deklarierten gemeinsamen Dateien. Das Skript entfernt den Kontext nach erfolgreichem und nach fehlgeschlagenem Build.
