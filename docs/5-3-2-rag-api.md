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

# 5.3.2 RAG-API

[Übersicht der zentralen Bausteine](5-3-0-zentrale-bausteine.md)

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

## Eingaben und Ausgaben der RAG-Endpunkte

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

## Konfiguration der CLI-Werkzeuge

Mit `--find` verwendet `interact.py` die Textsuche `GET /find` der Vector-API und lädt die Texte der ersten zehn gelieferten Chunk-IDs mit `GET /chunks/<chunk_id>`. Beide Aufrufe verwenden dieselbe Embedding-Set-ID. Ohne explizite Set-ID gilt der lokale `EMBEDDING_SET_ID`-Standard. Die Basisadresse für diese Aufrufe lässt sich über `VECTOR_API_BASE_URL` konfigurieren.

Mit `--compare-gold CHUNK_ID` lädt `analyze.py` den Referenztext über denselben Chunk-Endpunkt und dieselbe Vector-API-Basisadresse. Für den Abruf und `/evaluate/retrieve` übergibt es dieselbe Set-ID. Wenn keine Set-ID angegeben ist, verwendet dieser Modus den lokalen `EMBEDDING_SET_ID`-Standard.

Beide CLI-Werkzeuge beziehen die Adresse des RAG-Dienstes ausschließlich aus `RAG_API_BASE_URL` mit dem Standard `http://127.0.0.1:5600`. Sie ergänzen die jeweiligen Endpunktpfade unter Erhalt eines konfigurierten Pfadpräfixes. `interact.py` zeigt nach erfolgreicher Generierung das von der API gelieferte Antwortmodell an. Bei `no_context` entfällt die Modellzeile. Ohne explizite Set- oder Modellwahl bestimmt der RAG-Dienst die Werte für RAG-Aufrufe. Die Ausnahme für den Vergleich mit einem gespeicherten Gold-Chunk ist oben beschrieben. Beide CLI-Werkzeuge senden standardmäßig die Metrik `cosine` und fünf Suchtreffer. `interact.py` sendet für `/process` zusätzlich eine Reranking-Tiefe von sechs.
