# EVAL-06 – Retrieval-Trefferzahlen über die gesamte RAG-Kette vergleichen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte nachvollziehen, wie die angeforderte Retrieval-Trefferzahl den Weg eines relevanten Belegs, die Antwort und die Dauer der vollständigen RAG-Anfrage beeinflusst.

## Fachliche Regeln

- **EVAL-06-R1** Zwischen den Varianten ändert sich die angeforderte Retrieval-Trefferzahl. Frage, vollständig importierter Korpusstand, Chunking, Embedding-Modell, Suchmetrik, Filter, Reranker-Konfiguration und Auswahlgrenze, Regeln zur Kontextbildung, Antwortanweisung und Antwortmodell bleiben gleich.
- **EVAL-06-R2** Pro Lauf sind die Konfiguration, die angeforderte und die gelieferte Trefferzahl nach EVAL-03 sowie die Verarbeitungsschritte bis zur vollständigen Antwort nach EVAL-02 gemeinsam nachvollziehbar. Dazu gehören die IDs der Retrieval-Treffer und die geordnete Auswahl nach dem Reranking. Anhand der IDs lässt sich feststellen, welche Chunks an die Generierung übergeben wurden und welche gefundenen Chunks außerhalb der Auswahl lagen. Die Person beurteilt die Antwort anhand der Quellen.
- **EVAL-06-R3** Jedem Lauf sind die Retrieval-, Reranking- und Generierungsdauer nach EVAL-03-R4, EVAL-05-R3 und EVAL-04-R3 sowie die Gesamtdauer zugeordnet. Der RAG-Dienst misst die Gesamtdauer vom Beginn der Verarbeitung der vollständigen RAG-Anfrage bis zum Vorliegen der vollständigen Antwort im Dienst. Alle vier Zeiten enden vor der Übertragung zum Client.

Für EVAL-03 bis EVAL-06 misst der RAG-Dienst für jeden Schritt dieselbe fachliche Verarbeitung, unabhängig vom Einstieg über die Einzelevaluation oder die Pipeline. Eingabevalidierung an der Schnittstelle, optionale Evaluationsdiagnostik, Antwortserialisierung und Client-Verarbeitung liegen außerhalb der Schrittmessung. Bei gleicher Konfiguration und Eingabe sind die Zeiten bis auf Laufzeitschwankungen vergleichbar. Die separat ausgewiesene Dauer des Frage-Embeddings ist Teil der Retrieval-Dauer.

Die Einzelevaluation gibt die Dauer des jeweiligen Schritts aus. Der vollständige Lauf gibt die Gesamtdauer und die Dauern aller drei Schritte aus. Die Embedding-Dauer wird in beiden Retrieval-Pfaden zusätzlich ausgewiesen.

## Abnahmebeispiele

### EVAL-06-S1 – Zwei und drei Retrieval-Treffer über die gesamte Kette vergleichen (R1–R3)

- **Gegeben** ist die Frage „Wer überquerte mit seinem Heer die Alpen?“ Nur Chunk `C17` enthält den vorab als relevant festgelegten Beleg zu Hannibal. Die Retrieval-Reihenfolge im Beispiel beginnt mit `C42, C08, C17`. Die Auswahlgrenze nach dem Reranking beträgt zwei.
- **Wenn** die Person die vollständige RAG-Anfrage einmal mit bis zu zwei und einmal mit bis zu drei Retrieval-Treffern ausführt,
- **Dann** zeigen die Retrieval-Ergebnisse `C42, C08` beziehungsweise `C42, C08, C17`. Anhand der ausgewählten und übergebenen Chunk-IDs lässt sich erkennen, ob `C17` das Antwortmodell erreicht oder außerhalb der Auswahl liegt. Die Person kann die Antwort auf dieser Grundlage beurteilen.
- **Und** für beide Läufe lassen sich Konfiguration, Antwort, die drei Schrittdauern und die jeweils gemessene Gesamtdauer einander zuordnen.

## Prüfnachweis

- **Vorgesehen** Am regulären Einstieg für die vollständige RAG-Anfrage beide Läufe mit kontrolliertem Korpus ausführen. Die konstanten Einstellungen abgleichen und die ID von `C17` in den Retrieval-Treffern und der Auswahl für die Generierung prüfen. Die vollständige Antwort sowie die Zuordnung und Messgrenzen der vier Zeitwerte je Lauf prüfen.
- **Belegt** Ein isolierter Podman-Vergleich am 18.12.2026 führte `/process` mit Treffergrenzen 2 und 3 bei gleichbleibender Reranking-Auswahlgrenze 2 aus. Der Hannibal-Chunk erschien erst bei drei Treffern. Beide Läufe lieferten eine Antwort und wiesen die ausgewählten und an die Generierung übergebenen IDs sowie die drei Schrittdauern und die Gesamtdauer aus. Der Test prüfte die Zuordnung der Zeiten. Die Messgrenzen wurden bereits bei der Vereinheitlichung der Zeitfelder mit kontrollierter Uhr geprüft.
