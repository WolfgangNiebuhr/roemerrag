# EVAL-10 – Versuchsergebnisse langfristig abrufen und grafisch vergleichen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte frühere und aktuelle RAG-Experimente gemeinsam auswerten und Unterschiede ihrer Metrikwerte grafisch erkennen.

## Fachliche Regeln

- **EVAL-10-R1** Die Ergebnisse bewerteter Experimente werden gespeichert und stehen langfristig für Vergleiche zur Verfügung. Beim späteren Abruf sind die ursprünglich ermittelten Metrikwerte, die Zuordnung zum Experiment und dessen Bewertungsgrundlagen nach EVAL-09 nachvollziehbar.
- **EVAL-10-R2** Die Person entscheidet, welche gespeicherten Experimente sie gemeinsam auswertet und welche Schlüsse der Vergleich zulässt. In der grafischen Darstellung sind je Experiment die verwendeten Parameter, Bewertungsgrundlagen und erhobenen Metriken mit ihren Werten nachvollziehbar. Recall-Werte mit unterschiedlichem k werden als eigenständige Kennzahlen dargestellt. Eine direkte Gegenüberstellung von Recall-Werten erfolgt jeweils für dasselbe k.
- **EVAL-10-R3** Die Auswertung weist je Experiment und Metrik die Fälle „nicht erhoben“, „nicht bewertbar“ nach EVAL-09 und einen gemessenen Wert von null eindeutig unterscheidbar aus.

## Abnahmebeispiele

### EVAL-10-S1 – Frühere und aktuelle Experimente gemeinsam auswerten (R1–R3)

- **Gegeben** sind zwei frühere und ein aktuelles Experiment mit demselben Referenzdatensatz und derselben Dokumentbasis. Die RAG-Einstellungen unterscheiden sich. Eine ergänzte Metrik wurde nur beim aktuellen Experiment erhoben.
- **Wenn** die Person zu einem späteren Zeitpunkt ein früheres und das aktuelle Experiment zur Auswertung auswählt,
- **Dann** zeigt die Grafik die gespeicherten Werte dieser beiden Experimente für MRR, Recall@k und Answer Correctness mit eindeutiger Zuordnung. Für die ergänzte Metrik ist der Wert des aktuellen Experiments sichtbar. Beim früheren Experiment steht für diese Metrik „nicht erhoben“. Die verwendeten RAG-Konfigurationen sind den Ergebnissen zugeordnet.

### EVAL-10-S2 – Experimente mit unterschiedlichem k und unterschiedlicher Belegabdeckung auswählen (R1, R2)

- **Gegeben** sind zwei Experimente mit demselben Referenzdatensatz und unterschiedlichem Chunk-Zuschnitt. Im ersten sind 100 Fragen für MRR bewertbar und es wurde Recall@5 erhoben. Im zweiten sind 60 Fragen für MRR bewertbar und es wurde Recall@10 erhoben.
- **Wenn** die Person beide Experimente gemeinsam auswertet,
- **Dann** sind die verwendeten Parameter und die jeweilige Bewertungsgrundlage einschließlich Belegabdeckung und Zahl der für MRR bewertbaren Fragen nachvollziehbar. Die MRR-Werte können gemeinsam betrachtet werden. Recall@5 und Recall@10 erscheinen als eigenständige Kennzahlen.

### EVAL-10-S3 – Nicht bewertbare MRR und gemessenen Nullwert unterscheiden (R3)

- **Gegeben** sind zwei Experimente. Im ersten hat keine Frage einen Gold-Chunk. Im zweiten gibt es bewertbare Fragen, für die das Retrieval jeweils keinen Gold-Chunk liefert.
- **Wenn** die Person beide Experimente gemeinsam auswertet,
- **Dann** ist MRR im ersten Experiment als „nicht bewertbar“ ausgewiesen. Für das zweite zeigt die Auswertung den gemessenen Wert 0.

## Prüfnachweis

- **Vorgesehen** Gespeicherte Resultate zu einem späteren Zeitpunkt abrufen und anhand der Abnahmebeispiele die Auswahl, die grafische Zuordnung, die sichtbaren Bewertungsgrundlagen und die Darstellung von Recall bei unterschiedlichem k prüfen. Prüfen, ob „nicht erhoben“, „nicht bewertbar“ und der gemessene Nullwert eindeutig unterscheidbar sind.
- **Belegt** Ausstehend.
