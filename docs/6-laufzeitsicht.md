<!--

purpose: "Architekturrelevante Szenarien und Interaktionen der Bausteine zur Laufzeit."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Wenige repräsentative fachliche, externe, betriebliche oder Fehlerabläufe auswählen. Beteiligte Bausteine und die wesentliche Reihenfolge und Wirkung ihrer Interaktionen zeigen."
  - "Bausteinnamen aus Kapitel 5 verwenden. Für statische Zuständigkeiten auf Kapitel 5, für Topologie auf Kapitel 7 und für Setup oder Diagnosebefehle auf die README verweisen."
  - "Laufzeitszenarien als Soll beschreiben. Die beteiligten Bausteine, Bedingungen für Ablaufvarianten und die erwarteten Ergebnisse festlegen."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 6 Laufzeitsicht – Römer-RAG

Diese Sicht legt die Laufzeitabläufe für Fragebeantwortung, Evaluation, Dokumentimport und die Ermittlung des Modelldienstes fest. Zuständigkeiten stehen in der [Bausteinsicht](5-bausteinsicht.md), Einrichtung und Diagnose in der [Projekt-README](../README.md).

## 6.1 Fragebeantwortung

```mermaid
sequenceDiagram
    participant Client
    participant RAG as RAG-API
    participant Ollama
    participant Vector as Vector-API
    participant DB as PostgreSQL / pgvector
    participant Reranker
    Client->>RAG: POST /process (query, embedding_set_id, metric, num_results, top_k)
    Note over RAG,Ollama: Ollama-Adresse explizit konfigurieren oder automatisch ermitteln
    RAG->>Ollama: POST /api/embed (snowflake-arctic-embed2, truncate false)
    Ollama-->>RAG: Fragevektor
    Note over RAG: Vektor normalisieren
    RAG->>Vector: POST /search (Vektor, Variantenfilter)
    Vector->>DB: Ähnlichkeitssuche
    DB-->>Vector: Treffer
    Vector-->>RAG: Texte und Chunk-IDs
    Note over RAG: Im Retrieval Treffer validieren und leere Texte entfernen
    opt Treffer vorhanden und top_k > 0
        RAG->>Reranker: POST /rerank (Frage, Treffertexte, Modell)
        Reranker-->>RAG: Bewertete Treffer
    end
    alt Kontext nach Trefferauswahl vorhanden
        RAG->>Ollama: POST /api/generate (answer_model, Standard gemma4:e4b, Kontext und Frage)
        Ollama-->>RAG: Antwort und Generierungsmetriken
        RAG-->>Client: response, chunks, metrics (fehlende Einzelwerte null)
    else Kein Kontext
        RAG-->>Client: HTTP 200, no_context, chunks [], metrics null
    end
```

Die CLI muss pro Anfrage genau einmal `/process` aufrufen. Anzeige und lokaler Export liegen bei der CLI. Die API verwendet standardmäßig das Set `snowflake-arctic-embed2-v2`. Die Set-ID kann pro Anfrage mit `embedding_set_id` gesetzt werden. RAG validiert Treffer-IDs und `chunktext` vor der Kontextbildung. Leere Texte werden vor dem optionalen Reranking ausgesondert. Die Antwort enthält die ursprünglichen und ausgewählten Treffer in `retrieved_results` und `selected_results`. Bei leerem Kontext vor oder nach Reranking antwortet die API mit HTTP 200, `status: no_context`, leeren `chunks` und `metrics: null`. Bei späteren Fehlern erfolgt kein CLI-Export.

Die API arbeitet synchron. Fehlerantworten nennen den Verarbeitungsschritt und verwenden [Problem Details](8-3-error-handling.md). [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen)

### Laufzeitmessung

Die API muss mit `time.monotonic()` die Embeddingzeit einschließlich Adressauflösung, Normalisierung und Retries sowie die Retrievalzeit einschließlich Validierung und Textfilterung messen. `timings.pipeline_duration` umfasst die Verarbeitung nach der Eingangsvalidierung bis vor den Aufbau der JSON-Antwort, einschließlich Reranking, Kontextbildung und Generierung. Serialisierung, Übertragung und CLI-Export liegen außerhalb dieser Messung. `timings` steht auch bei `no_context` bereit. Fehlerantworten enthalten keine Teillaufzeiten.

Die Werte stehen in ungerundeten Sekunden. `metrics.generation_duration` stammt aus Ollamas `total_duration` und kann von der serverseitigen Wartezeit abweichen. `metrics.total_duration` ist ein Alias. Fehlende oder ungültige Einzelmetriken werden als `null` ausgegeben.

### Schrittweise Evaluation

`POST /evaluate/retrieve` erzeugt ein Embedding oder verwendet einen übergebenen Fragevektor. Die gemessene Retrievalzeit umfasst Suche, Validierung und Textfilterung. Die gefilterten Treffer stehen in `results`. Bei `include_distances: true` lädt RAG die gespeicherten Vektoren und berechnet Distanzdiagnosen für die ausgegebenen Treffer nach der Retrievalmessung. `include_query_vector: true` gibt den Fragevektor für Wiederholungsversuche separat aus.

Aufrufer erstellen die Rerank-Anfrage aus der Frage, den Suchtreffern und ihren Rerankingoptionen. `POST /evaluate/rerank` validiert die Trefferstruktur und sendet bei aktiver Sortierung die übergebenen Texte unverändert in Eingabereihenfolge an den Reranker. `original_index` bezieht sich auf diese Eingabeliste. Die Antwort erhält die Trefferfelder und ergänzt Scores. Eine leere Trefferliste oder `top_k: 0` überspringt den Reranker.

Für die Generierungsanfrage verwenden Aufrufer die Frage, die Treffer aus Retrieve oder Rerank und ihre Generierungsoptionen. `POST /evaluate/generate` verwendet die übergebene Frage, Modellwahl und Promptvorlagen und entfernt leere Treffertexte bei der Kontextbildung. Bei leerem Kontext überspringt der Schritt den Modelldienst. Jeder Schritt kann unabhängig wiederholt werden. Zeiten werden je Aufruf gemessen.

## 6.2 Dokumentimport

`Ingest.pipeline` liest eine UTF-8-Quelle oder ein vorbereitetes Artefakt. Pro Chunk führt sie die konfigurierte Anreicherung aus, berechnet ein Embedding und schreibt Vektor und `chunktext` über `POST /vectors`. Nach erfolgreicher Verarbeitung entfernt `DELETE /chunks` die überzähligen Nummern desselben Dokuments und Sets. Bei einem Abbruch bleiben bestätigte Chunks abrufbar. Die Ausgabe nennt die Nummer für die Fortsetzung mit `--start`. Das [Importkonzept](8-4-importkonzept.md) beschreibt Zwischenartefakte, Teilstände und Bereinigung.

Das [Testkonzept](8-1-testkonzept.md#rag-api-cli-und-evaluation) legt die Prüffälle für das Zusammenspiel von Import und Fragebeantwortung fest.

## 6.3 Ollama-Endpunkt ermitteln

Die RAG-API muss Ollama aus ihrer eigenen Netzwerkumgebung erreichen. Im Windows-/WSL-Aufbau führen Host-Aufrufe an `localhost` zum Windows-Host, Aufrufe aus dem RAG-Container dagegen in dessen Netzwerkumgebung. Für einen Ollama-Dienst außerhalb des Pods muss der Container eine aus seinem Netz erreichbare Hostadresse verwenden. Die [Verteilungssicht](7-verteilungssicht.md) beschreibt die Topologie.

Unter WSL-NAT kann der Windows-Gateway eine aus dem Container erreichbare Adresse des Windows-Hosts bereitstellen. Der [Ollama-Resolver](../rag/ollama_endpoint.py) muss für den RAG-Betrieb und die Vorabprüfung der Ende-zu-Ende-Tests dieselben Auswahlregeln anwenden.

1. Eine ausdrücklich gesetzte `OLLAMA_BASE_URL` hat Vorrang. Dann findet keine automatische Auswahl statt.
2. Andernfalls prüft der Resolver `http://host.containers.internal:11434/api/tags`.
3. Unter WSL prüft er zusätzlich die IPv4-Default-Gateways aus der Linux-Routingtabelle `/proc/net/route`. Die Routing-Metrik bestimmt die Reihenfolge; kleinere Werte kommen zuerst.
4. Der erste Endpunkt, der eine Ollama-Modellliste liefert, wird übernommen. Embeddings und Antwortgenerierung verwenden diese gemeinsame Basisadresse.

Die erfolgreiche Auswahl wird für die Lebensdauer des Python-Prozesses gespeichert. Scheitert die gesamte Auswahl, versucht der nächste Request es erneut. Ein Neustart des RAG-Prozesses verwirft die gespeicherte Auswahl.

Die Automatik funktioniert nur mit den im Container sichtbaren Routen. Bei einer eigenen Container-Bridge kann deren Gateway statt des Windows-Gateways sichtbar sein. Für solche Netze oder einen entfernten Ollama-Server lässt sich das Ziel über `OLLAMA_BASE_URL` vorgeben. Der Resolver ändert weder Firewallregeln noch Ollamas Netzwerkbindung.
