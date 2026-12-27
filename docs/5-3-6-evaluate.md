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

# 5.3.6 evaluate

[Übersicht der zentralen Bausteine](5-3-0-zentrale-bausteine.md)

Das eigenständige CLI `python -m evaluate` stellt zwei getrennte Module über die Unterbefehle `prepare-gold` und `run` bereit. `analyze.py` dient weiterhin der Diagnose einzelner Fragen.

| Modul | Eingaben und Zuständigkeit | Ergebnis |
|---|---|---|
| `prepare-gold` | Liest eine oder mehrere JSON-Fragenlisten mit `kapitel`, `frage`, `antwort` und `beleg`. Ermittelt die Zuordnung für das angegebene Set und den angegebenen Dokumentstand anhand der vollständigen, über die Vector-API verfügbaren Chunktexte einschließlich eventueller Anreicherung. | Selbstständiges JSON-Artefakt mit Referenzinhalten und Gold-Chunk-Zuordnung. |
| `run` | Liest das explizit gewählte Artefakt und die Versuchskonfiguration. Steuert die RAG-Evaluationsendpunkte, berechnet Kennzahlen und übergibt den Lauf an MLflow. | MLflow-Lauf mit Bewertungsgrundlagen, Metriken und Statusparametern. |

`prepare-gold` liest die vorhandenen JSON-Fragenlisten in ihrem bestehenden Format ein. Die Quelldateien bleiben unverändert. Bei einem JSON-Syntaxfehler meldet das CLI die betroffene Datei sowie Zeile und Spalte und bricht die Vorbereitung ab.

Schema v1 und eindeutige Frage-IDs gelten ausschließlich für das erzeugte Gold-Chunk-Artefakt. `prepare-gold` und `run` verwenden dafür dasselbe Modell und dieselben Format- und Konsistenzprüfungen. Der Experimentator verantwortet die Übereinstimmung des gewählten Artefakts mit dem aktuellen Chunkbestand. [ADR 9.13](9-architekturentscheidungen.md#913-gold-chunk-zuordnung-als-versioniertes-json-artefakt-speichern)

## Schema v1 des Gold-Chunk-Artefakts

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

## Kontextgrenze bei Generierung und Bewertung

Die CLI aktiviert die strikte Kontextgrenze bei der Generierungsanfrage mit dem Header `X-RAG-Evaluation-Strict-Context: true`.

Für `evaluate run` senden der Generierungsschritt der RAG-API und die Ollama-Anbindung von G-Eval bei ihren Modellaufrufen jeweils `truncate: false` und `shift: false` als Felder auf oberster Ebene des JSON-Requests. G-Eval erhält den Quellenblock der Antwortgenerierung. Meldet Ollama bei einem der beiden Aufrufe einen zu langen Prompt, bricht der Client den gesamten Lauf als technischen Fehler ab. Ein solcher Abbruch zählt weder als `no_context` noch als gemessene Null.

Meldet Ollama bei der Antwortgenerierung oder bei G-Eval `done_reason: length`, bricht `evaluate` den gesamten Lauf auch bei HTTP 200 als technischen Fehler ab. Der jeweilige Ollama-Adapter prüft den Abbruchgrund, bevor er den Antworttext oder das Bewertungsurteil weitergibt.

Der Betreiber stellt das wirksame Kontextfenster für Antwortmodell und G-Eval-Bewerter in der Ollama-Betriebsumgebung ein. Die JSON-Versuchskonfiguration enthält kein Feld `num_ctx`. Das Tokenbudget muss auch bei größerem `top_k` in beiden Aufrufen für Eingabe und Ausgabe ausreichen. Für G-Eval zählen zusätzlich Soll-Antwort, Ist-Antwort und Bewertungsrubrik. [ADR 9.15](9-architekturentscheidungen.md#915-kontextfenster-für-evaluation-im-modellbetrieb-festlegen)

## JSON-Versuchskonfiguration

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

## Zusatzmetriken

`evaluate run` ruft zusätzliche Metrikberechnungen direkt im Code auf. Eine neue Zusatzmetrik wird durch ihre Berechnung und einen Aufruf an der passenden Stelle ergänzt. Die JSON-Versuchskonfiguration enthält kein Feld `additional_metrics`.

## Technische Fehler und Neustart

Scheitert ein Verarbeitungsschritt für eine einzelne Frage technisch, bricht `evaluate run` die Bewertung ab und meldet die betroffene Frage und den Schritt. Aus den bis dahin bewerteten Fragen werden keine Versuchsergebnisse an MLflow veröffentlicht. Ein erfolgreicher Retrieval-Aufruf ohne Treffer und `no_context` mit Ersatzantwort sind reguläre Ergebnisse. Der Client führt die Bewertung nach den fachlichen Regeln fort.

Für einen vollständig bewerteten Versuch übergibt die CLI die Daten gemäß dem [MLflow-Datenvertrag](5-3-7-mlflow.md#mlflow-datenvertrag) und steuert den [Rückleseabgleich und Laufabschluss](5-3-7-mlflow.md#mlflow-lauf-abschließen) als Tracking-Client.

Scheitert die Übergabe, meldet die CLI den fehlgeschlagenen Lauf mit der Lauf-ID, sofern sie bekannt ist. Kann sie nach einem Abschlussaufruf den Status nicht feststellen, meldet sie den Abschluss als unbestätigt und gibt Lauf-ID und `evaluate_attempt_id` aus. Bei einem erneuten Aufruf mit der gewählten Konfiguration und demselben Artefakt bewertet sie alle Fragen neu und veröffentlicht unter einer neuen Lauf-ID.

Vor der MLflow-Laufanlage gibt `evaluate` die `evaluate_attempt_id` als menschenlesbaren UTC-Zeitstempel mit Mikrosekunden aus, zum Beispiel `2026-12-22T14:26:24.123456Z`. Bei unklarem Ausgang wiederholt die CLI die Laufanlage nicht automatisch. Ein neuer Aufruf erhält einen neuen Zeitstempel. Die Kennung dient der [Klärung unvollständiger Tracking-Läufe](5-3-7-mlflow.md#unklare-laufanlage-und-unvollständige-läufe).

## Technische Abnahme von evaluate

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
