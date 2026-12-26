<!--

purpose: "Systemgrenze, externe Kommunikationspartner und fachliche sowie technische Außenschnittstellen."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Das System als Blackbox zeigen. Im fachlichen Kontext für jeden relevanten externen Partner die ausgetauschten Informationen und ihre Richtung benennen."
  - "Im technischen Kontext die fachlichen Ein- und Ausgaben den Schnittstellen, Kanälen oder Protokollen zuordnen. Interne Bausteine in Kapitel 5, Betriebsinfrastruktur und Netzwerkzuordnung in Kapitel 7 beschreiben."
  - "Gültige Änderungen direkt einarbeiten. Datierte Nachträge sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md pflegen."

-->

# 3 Kontextabgrenzung (draft)

## 3.1 Fachlicher Kontext

Zur Systemgrenze gehören die lokalen Import- und Analysewerkzeuge, das Evaluations-CLI `evaluate`, die RAG-API, die Vector-API, der Vektorspeicher und der optionale Reranker. Der lokal betriebene Standarddienst MLflow gehört für Laufverwaltung, persistente Ablage und Vergleich ebenfalls zum System. Der Experimentator und der Modelldienst Ollama liegen außerhalb der Systemgrenze. Der Experimentator bedient das System über CLI, HTTP und die MLflow-Standardoberfläche.

```mermaid
flowchart LR
    person[Experimentator] -->|Import- und Versuchskonfiguration, Auswahl gespeicherter Läufe| system[RAG-Experimentiersystem]
    system -->|Antworten, Gold-Chunk-Artefakt, Metriken, Laufvergleich| person
    corpus[UTF-8-Textkorpus] -->|Texte zur römischen Geschichte| system
    references[Referenzdatensatz] -->|Fragen, Soll-Antworten, Belege| system
    system -->|Texte, Generierungs- und Bewertungsanfragen, Modellauswahl| ollama[Ollama]
    ollama -->|Embeddings, Keywords, Antworten und Bewertungsurteile| system
```

| Kommunikationspartner / Quelle | Eingang in das System | Ausgang / Zweck |
|---|---|---|
| Experimentator | Fragen, Importaufträge, Modell- und Set-Auswahl, Versuchskonfiguration, Auswahl des Gold-Chunk-Artefakts und der Vergleichsläufe | Antworten mit Quell-Chunk-IDs, Gold-Chunk-Artefakt, Lauf-ID und grafischer Vergleich gespeicherter Kennzahlen und Bewertungsgrundlagen |
| Textkorpus | UTF-8-Dateien mit historischen Texten | Grundlage für Chunking, Anreicherung, Embeddings und Retrieval |
| Referenzdatensatz | JSON-Listen mit Fragen, Soll-Antworten und Belegen | Grundlage für Gold-Chunk-Zuordnung und fachliche Bewertung |
| Ollama | Embeddingvektoren, Anreicherung, generierte Antworten und Bewertungen | Erhält Texte, Prompts und Modellkennungen für Import, Fragebeantwortung und Answer Correctness |

Das System berechnet und speichert die Qualitätskennzahlen je Lauf. Der Experimentator entscheidet, welche Läufe er vergleicht und welche Schlüsse der Vergleich zulässt. [EVAL-09](../requirements/EVAL-09.md) · [EVAL-10](../requirements/EVAL-10.md)

## 3.2 Technischer Kontext

```mermaid
flowchart LR
    operator["Experimentator"]
    client["HTTP-Client"]
    corpus["Textkorpus"]
    references["Referenzdatensatz"]
    system["RAG-Experimentiersystem"]
    ollama["Ollama"]
    sources["Paket-, Image- und Modellquellen"]

    operator <-->|"Python-CLI · Import, Analyse, evaluate"| system
    operator <-->|"Browser über Windows-Loopback · MLflow"| system
    client <-->|"HTTP/JSON · RAG-API, Vector-API und optionaler Reranker"| system
    corpus -->|"Lokale UTF-8-Textdateien"| system
    references -->|"Lokale JSON-Dateien"| system
    system <-->|"HTTP/JSON · Embedding, Anreicherung und Antwortgenerierung"| ollama
    system <-->|"HTTP/JSON über G-Eval · Answer Correctness"| ollama
    sources -->|"Downloads für Build und Modellbereitstellung"| system
```

| Verbindung | Schnittstelle / Übertragung | Einordnung |
|---|---|---|
| Experimentator → lokale Werkzeuge | Python-Aufrufe im Projektstamm; Dateizugriff auf UTF-8-Texte | Import, direkte Abfragen und Analyse auf dem Host |
| HTTP-Client → RAG-API | HTTP/JSON, `POST /process`, Containerport 5600 | Frage, Set-Filter und Suchparameter; optionales Reranking bei vorhandenen Treffern und `top_k > 0` (Standardwert `0`); Antwort mit `response`, `chunks` und `metrics` |
| Lokale Werkzeuge → Vector-API | HTTP/JSON, Port 5500 | Speicherung, Suche und Inspektion von Chunks und Embeddings |
| HTTP-Client → Reranker | HTTP/JSON, `POST /rerank`, Port 5000 | Direkter Zugriff zum Bewerten und Sortieren von Frage-Dokument-Paaren. Die RAG-API nutzt dieselbe Schnittstelle beim optionalen Reranking. |
| Experimentator ↔ `evaluate` | Python-CLI und lokale JSON-Dateien | `prepare-gold` liest Fragenlisten und schreibt das versionierte Gold-Chunk-Artefakt. `run` liest das gewählte Artefakt und die Versuchskonfiguration und meldet die MLflow-Lauf-ID. |
| Experimentator ↔ MLflow | Browser über Windows-Loopback | Auswahl von Läufen, Anzeige gespeicherter Werte und Statusparameter sowie Abruf der Laufartefakte. |
| Dokumentimport ↔ Ollama | HTTP/JSON, `/api/chat` und `/api/embed` | Chunktexte, Anreicherungsanweisungen und Modellkennungen gehen an Ollama. Anreicherungstexte und Dokumentvektoren kommen zurück. |
| RAG-API ↔ Ollama | HTTP/JSON, `/api/embed` und `/api/generate` | Frage und Embedding-Modell für den Fragevektor. Frage, ausgewählter Quellenkontext, Prompt und Antwortmodell für die generierte Antwort und Provider-Metriken. |
| `evaluate run` ↔ Ollama | HTTP/JSON über DeepEval G-Eval | Frage, Soll- und Ist-Antwort, Bewertungsrubrik und der tatsächlich für die Generierung verwendete Quellenkontext gehen an das lokale Bewertermodell. Dessen Urteil fließt in den Answer-Correctness-Wert ein. [ADR 9.14](9-architekturentscheidungen.md#914-answer-correctness-mit-g-eval-bewerten) |
| Build und Modellbereitstellung → externe Quellen | Paket-, Quellcode-, Basisimage- und Modelldownloads | Bereitstellung der Abhängigkeiten; keine weiteren menschlichen Stakeholder |

PostgreSQL/pgvector liegt innerhalb der Systemgrenze und wird von der Vector-API angesprochen. Seine Daten verbleiben in einem persistenten Volume. Interne Komponenten und Verbindungen beschreibt die [Bausteinsicht](5-0-bausteinsicht.md).

### Interne Datenflüsse der Referenzbewertung

| Verbindung | Daten und Schnittstelle |
|---|---|
| `evaluate prepare-gold` ↔ Vector-API | `GET /find` erhält Set-ID und Suchmuster und liefert Kandidaten-IDs. `GET /chunks/<chunk_id>` liefert den gespeicherten Chunktext desselben Sets für die abschließende Belegprüfung. |
| `evaluate run` ↔ RAG-API | `/actuator/info` liefert die konfigurierte Modellkennung für den Abgleich. `/evaluate/retrieve` tauscht Frage, Set und Suchparameter gegen geordnete Treffer mit IDs und Texten. Optional erhält `/evaluate/rerank` Treffer, Modell und `top_k` und liefert die sortierte Auswahl. `/evaluate/generate` erhält Frage, ausgewählte Treffer, Antwortmodell und Promptvorlagen und liefert die Antwort und die verwendeten Chunk-IDs. |
| RAG-API ↔ Vector-API | `POST /search` erhält Fragevektor, Set-ID und Suchparameter. Die Vector-API liefert die Treffer mit Chunk-IDs, Texten und Distanzen. |
| `evaluate run` ↔ MLflow | Die Tracking-API erhält Konfigurationsname, wirksame Laufparameter, Bewertungsgrundlagen, Metrikwerte und Statusparameter. MLflow liefert die Lauf-ID und bestätigt die Speicherung. |

Die Aufrufreihenfolge steht in [Kapitel 6.4](6-laufzeitsicht.md#64-referenzdatensatz-auswerten). Den lokalen Tracking-Container mit SQLite und persistentem Artefaktspeicher beschreibt [Kapitel 7.7](7-verteilungssicht.md#77-mlflow-tracking).

Im Referenzbetrieb liegen Host, Podman-Machine und Linux-Container in unterschiedlichen Netzwerkbereichen. Ein `localhost` im Container bezeichnet nicht den Windows-Host. Die Ollama-Adresse wird explizit konfiguriert oder durch den vorhandenen Resolver ermittelt. Netzwerkverhalten und Grenzen stehen in der [Laufzeitsicht](6-laufzeitsicht.md), Container, Ports und Speicher in der [Verteilungssicht](7-verteilungssicht.md).

Die Portangaben beschreiben die üblichen Dienstports. Hostmappings können abweichen; der isolierte Teststack verwendet dynamische API-Hostports. Plattformabhängige Pfade, Netzwerkauflösung und optionale GPU-Anbindung sind bei einem Plattformwechsel gesondert zu prüfen.
