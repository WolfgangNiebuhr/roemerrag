# EVAL-03 – Retrieval-Varianten kontrolliert vergleichen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte für eine Frage untersuchen, wie ein geänderter Retrieval-Faktor die Dauer des Retrievals beeinflusst und ob und auf welchem Rang ein relevanter Chunk zurückgegeben wird.

## Fachliche Regeln

- **EVAL-03-R1** Pro Vergleich variiert die Person einen Retrieval-Faktor. Frage, Korpusstand, Chunk-Zuschnitt, Suchfilter und die übrigen Retrieval-Einstellungen bleiben gleich. Beim Vergleich von Embedding-Modellen werden die Frage und dieselben Chunks je Variante mit dem jeweiligen Modell verarbeitet.
- **EVAL-03-R2** Die Person kann pro Lauf die gewünschte maximale Anzahl von Retrieval-Treffern festlegen. Das Retrieval liefert entsprechend viele Treffer, sofern genügend passende Kandidaten verfügbar sind. Die angeforderte Grenze und die tatsächlich gelieferte Anzahl sind je Lauf nachvollziehbar.
- **EVAL-03-R3** Für jede Variante sind die geordneten Chunk-IDs direkt nach dem Retrieval nachvollziehbar und über die Varianten hinweg denselben fachlichen Chunks zuordenbar. Anhand der vorab festgelegten Relevanz lässt sich feststellen, ob und auf welchem Rang der erste relevante Treffer zurückgegeben wurde.
- **EVAL-03-R4** Der RAG-Dienst misst die Retrieval-Dauer pro Lauf vom Beginn der Retrieval-Verarbeitung einschließlich eines benötigten Frage-Embeddings bis zum Vorliegen der vollständigen Trefferliste im Dienst. Er ordnet die Dauer der jeweiligen Retrieval-Konfiguration zu.

## Abnahmebeispiele

Für beide Beispiele lautet die Frage „Wer überquerte mit seinem Heer die Alpen?“. `C17` enthält den vorab als relevant festgelegten Beleg zu Hannibal. `C42`, `C08` und `C31` beantworten die Frage nicht. In beiden Beispielen kann die Person zusätzlich die gemessene Retrieval-Dauer je Variante nachvollziehen (R4).

### EVAL-03-S1 – Embedding-Modell bei gleicher Treffergrenze vergleichen (R1, R3)

- **Gegeben** sind derselbe Korpus und dieselben fachlichen Chunks in zwei Varianten, die mit unterschiedlichen Embedding-Modellen verarbeitet wurden. Die Treffergrenze ist in beiden Varianten drei.
- **Wenn** die Person die Frage mit beiden Varianten abfragt,
- **Dann** kann sie für jede Variante anhand der geordneten Chunk-IDs den Rang von `C17` bestimmen. Liefern die Varianten etwa `C42, C08, C17` und `C17, C42, C31`, liegt der Beleg auf Rang 3 beziehungsweise Rang 1. Eine Verbesserung durch ein bestimmtes Modell ist keine Abnahmebedingung.

### EVAL-03-S2 – Treffergrenze bei gleichem Embedding-Modell vergleichen (R1–R3)

- **Gegeben** ist ein Lauf mit ausreichend verfügbaren Kandidaten und der relevanten Passage in `C17`. Die Retrieval-Reihenfolge im Beispiel beginnt mit `C42, C08, C17`.
- **Wenn** die Person dieselbe Frage mit derselben Retrieval-Konfiguration einmal mit einer Grenze von zwei und einmal mit einer Grenze von drei Treffern abfragt,
- **Dann** liefern die Läufe im Beispiel `C42, C08` beziehungsweise `C42, C08, C17`. Die Person erkennt anhand der IDs, dass bei zwei Treffern kein relevanter Chunk enthalten ist und bei drei Treffern `C17` auf Rang 3 liegt. Sind für dieselbe Abfrage weniger Kandidaten verfügbar als angefordert, darf das Retrieval entsprechend weniger Treffer liefern.

## Prüfnachweis

- **Vorgesehen** Am regulären Retrieval-Einstieg beide Vergleiche mit kontrolliertem Korpus durchführen. Die gewählte Variation und die konstanten Einstellungen abgleichen. Je Lauf die angeforderte und gelieferte Trefferzahl, die Rangfolge anhand der Chunk-IDs und die zugeordnete im RAG-Dienst gemessene Dauer nach EVAL-03-R4 prüfen. Den Fall mit weniger verfügbaren Kandidaten als angeforderten Treffern gesondert prüfen.
- **Belegt** Ausstehend.
