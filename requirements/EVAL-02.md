# EVAL-02 – Eine misslungene Antwort anhand der Chunk-IDs untersuchen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte für eine misslungene Antwort feststellen, bis zu welchem Verarbeitungsschritt ein erwarteter Beleg gelangt ist.

## Fachliche Regeln

- **EVAL-02-R1** Bei der Untersuchung eines Laufs müssen die Frage, die Antwort, die geordneten Retrieval-Treffer, die Eingabe des Rerankings, die Auswahlgrenze, die geordnete Auswahl und die tatsächlich an die Generierung übergebenen Chunks einsehbar sein. Anhand der Chunk-IDs muss erkennbar sein, welche gefundenen Chunks außerhalb der Auswahl liegen. Für diese Chunks ist ihr Rang nach dem Reranking entbehrlich. Für den späteren Abruf des Laufprotokolls gilt EVAL-08.
- **EVAL-02-R2** Für die Diagnose genügen die Chunk-IDs der Retrieval-Treffer, der Reranking-Auswahl und der an die Generierung übergebenen Chunks. Bei übereinstimmenden Listen genügt es, die gemeinsame Liste auszuweisen. Den Wortlaut eventuell gekürzter Texte prüft die experimentierende Person bei Bedarf im Einzelfall.

## Abnahmebeispiele

Für alle vier Fälle fragt die Person „Wer überquerte mit seinem Heer die Alpen?“. Chunk `C17` enthält den vorab als relevant festgelegten Beleg „Hannibal überquerte mit seinem Heer die Alpen.“ `C42` und `C08` behandeln verwandte Themen. Die untersuchte Antwort nennt Hannibal nicht.

| Fall | Gegeben | Wenn | Dann |
|---|---|---|---|
| **EVAL-02-S1 – Beleg fehlt im Retrieval** | Das Retrieval gibt `C42` und `C08` zurück. | Die Person prüft die Trefferliste des Laufs. | Sie kann feststellen, dass `C17` bereits unter den zurückgegebenen Treffern fehlt. |
| **EVAL-02-S2 – Gefundener Beleg fehlt in der Auswahl** | Das Retrieval liefert `C42, C17, C08`. Bei einer Grenze von zwei Chunks lautet die geordnete Auswahl `C42, C08`. | Die Person vergleicht die Reranking-Eingabe mit der Auswahl. | Sie kann anhand der IDs feststellen, dass `C17` gefunden wurde und außerhalb der Auswahl liegt. |
| **EVAL-02-S3 – Chunk fehlt bei der Generierung** | Die Auswahl enthält `C17`. Bei der Generierung ist nur `C42` als übergebener Chunk ausgewiesen. | Die Person gleicht die Chunk-IDs der Auswahl und der Übergabe ab. | Sie kann feststellen, dass `C17` zwischen Auswahl und Generierung verloren ging. |
| **EVAL-02-S4 – Erwarteter Chunk übergeben, Antwort unvollständig** | `C17` gehört zu den übergebenen Chunks. Die Antwort nennt Hannibal nicht. | Die Person vergleicht die übergebenen Chunk-IDs mit der Antwort. | Sie kann feststellen, dass `C17` übergeben wurde und die erwartete Information in der Antwort fehlt. |

Der Befund grenzt den Verarbeitungsschritt ein. Die Chunk-ID belegt die Übergabe des Chunks. Ob eine bestimmte Passage bei einer Kürzung erhalten blieb, ist bei Bedarf gesondert zu prüfen.

## Prüfnachweis

- **Vorgesehen** Die vier Konstellationen am regulären Evaluationsablauf mit kontrollierten Eingaben prüfen. Je Lauf die Chunk-IDs an den Übergängen zwischen den Schritten und die Antwort gegen den erwarteten Befund abgleichen.
- **Teilweise belegt** Ein isolierter Podman-Test am 18.12.2026 bestätigte über `/process` die Retrieval-IDs, die geordnete Auswahl und die damit übereinstimmenden IDs der an die Generierung übergebenen Chunks. Die übrigen Diagnosekonstellationen wurden in diesem Lauf nicht gezielt ausgelöst.
- **Hinweis aus dem Bestand** [Der Podman-Kettentest](../tests/podman/test_rag_e2e.py#L184) zeigt die Weitergabe eines Chunks durch die drei Evaluationsschritte. Er dient als Hinweis auf die Übergänge im Ablauf.
