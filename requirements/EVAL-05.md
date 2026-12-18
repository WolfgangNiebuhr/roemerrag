# EVAL-05 – Verschiedene Reranker vergleichen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte für eine Frage vergleichen, wie unterschiedliche Reranker dieselben Kandidaten ordnen, ob relevante Chunks in die Auswahl gelangen und wie lange das Reranking dauert.

## Fachliche Regeln

- **EVAL-05-R1** Beide Läufe wenden unterschiedliche Reranker an. Für die Gleichheit von Frage, Kandidatenliste und Auswahlgrenze gelten dieselben Bedingungen wie beim Vergleich nach EVAL-01.
- **EVAL-05-R2** Je Lauf müssen die Reranker-Konfiguration und die Reihenfolge der ausgewählten Chunks anhand ihrer IDs nachvollziehbar sein. Mit vorab festgelegten Relevanzurteilen kann die Person je Reranker feststellen, ob relevante Chunks ausgewählt wurden und auf welcher Position der erste relevante Chunk in der Auswahl steht. Für ausgeschiedene Chunks genügt die Feststellung, dass sie außerhalb der Auswahl liegen.
- **EVAL-05-R3** Der RAG-Dienst misst die Reranking-Dauer pro Lauf vom Beginn der Reranking-Verarbeitung bis zum Vorliegen des vollständigen Reranking-Ergebnisses im Dienst. Er ordnet die Dauer der jeweiligen Reranker-Konfiguration zu.

## Abnahmebeispiele

### EVAL-05-S1 – Zwei Reranker bei gleicher Auswahlgrenze vergleichen (R1–R3)

- **Gegeben** ist die Frage „Wer überquerte mit seinem Heer die Alpen?“ und die gespeicherte Kandidatenliste `C42, C17, C08`. Nur `C17` enthält den vorab als relevant festgelegten Beleg zu Hannibal. Die Auswahlgrenze ist zwei.
- **Wenn** die Person dieselbe Frage und Kandidatenliste einmal mit Reranker A und einmal mit Reranker B auswertet,
- **Dann** kann sie die Eingabe und die geordnete Auswahl beiden Konfigurationen zuordnen. Wählt A etwa `C17, C42` und B `C42, C08`, steht der Beleg bei A an erster Stelle der Auswahl und liegt bei B außerhalb der Auswahl. Die tatsächliche Auswahl und ihre Reihenfolge sind Ergebnisse des Versuchs.

- **Und** die Person kann die gemessene Dauer der jeweiligen Reranker-Konfiguration zuordnen und die beiden Dauern vergleichen.

## Prüfnachweis

- **Vorgesehen** Beide Varianten über den regulären Reranking-Einstieg mit derselben gespeicherten Liste ausführen. Je Lauf die Zuordnung zwischen Konfiguration, geordneter Eingabe, geordneter Auswahl und der im RAG-Dienst gemessenen Dauer nach EVAL-05-R3 prüfen. Anhand der Chunk-IDs feststellen, ob der relevante Chunk ausgewählt wurde und gegebenenfalls an welcher Position.
- **Belegt** Ausstehend.
