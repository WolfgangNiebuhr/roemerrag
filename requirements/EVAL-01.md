# EVAL-01 – Kontrollierter Vergleich mit und ohne Reranking

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte untersuchen, wie sich Reranking bei derselben Frage und demselben Retrieval-Ergebnis auf die Auswahl des obersten Belegs auswirkt.

## Fachliche Regeln

- **EVAL-01-R1** Beide Varianten müssen von derselben gespeicherten, geordneten Kandidatenliste ausgehen. Die Basisvariante übernimmt deren Reihenfolge, die Versuchsvariante wendet Reranking an. Die Auswahlgrenze muss für beide gleich sein.
- **EVAL-01-R2** Pro Variante müssen Kandidatenbasis, angewandte Strategie und die resultierende Auswahl in ihrer Reihenfolge nachvollziehbar sein. Mit einer vorab festgelegten Relevanzbewertung muss die Person feststellen können, ob der oberste Beleg die Frage beantwortet.
- **EVAL-01-R3** Die im Experiment je Variante verwendeten Chunks müssen anhand ihrer IDs identifizierbar sein.
- **EVAL-01-R4** Der Grundfall wertet eine einzelne Frage aus. Die Person kann den Vergleich manuell neu starten, indem sie dieselbe Frage stellt und dieselbe gespeicherte Kandidatenliste sowie die dokumentierte Reranker-Konfiguration verwendet. Identische Ergebnisse sind keine Abnahmebedingung.

## Abnahmebeispiele

### EVAL-01-S1 – Rang 1 bei fester Kandidatenbasis vergleichen (R1, R2, R3)

- **Gegeben** ist die Frage „Welcher Feldherr überquerte mit seinem Heer die Alpen?“ und die gespeicherte Liste A, B. A erwähnt einen Feldzug in Italien ohne Bezug zur Alpenüberquerung. B nennt Hannibal und die Überquerung. Für dieses Beispiel ist vorab A als irrelevant und B als relevant bewertet. Beide Varianten wählen genau einen Beleg aus.
- **Wenn** die Person die gespeicherte Liste einmal in Retrieval-Reihenfolge und einmal mit einem festgehaltenen Reranker auswertet,
- **Dann** ist für beide Auswertungen dieselbe Eingabe A, B nachvollziehbar. Während des Vergleichs wird sie nicht durch ein erneutes Retrieval ersetzt. Die Basisvariante wählt A. Für die Reranking-Variante ist der tatsächlich gewählte Beleg sichtbar. Bei B hat sich die Relevanz auf Rang 1 in diesem Versuch verbessert. Bei A ist sie gleich geblieben. Beide Ergebnisse erfüllen den Vergleichsablauf.
- **Und** anhand der Chunk-IDs lässt sich je Variante nachvollziehen, welche Kandidaten eingingen und welcher Chunk ausgewählt wurde.

### EVAL-01-S2 – Vergleich mit dokumentierter Konfiguration wiederholen (R1, R3, R4)

- **Gegeben** ist ein abgeschlossener Vergleich für die Hannibal-Frage aus S1. Die Kandidatenliste A, B ist gespeichert. Modell und wirksame Einstellungen des Rerankers sind dokumentiert.
- **Wenn** die Person den Vergleich mit diesen Eingaben und Einstellungen manuell neu startet,
- **Dann** verwenden beide Varianten erneut dieselbe gespeicherte Liste mit denselben Chunk-IDs in derselben Eingabereihenfolge. Für die Reranking-Variante wird die dokumentierte Konfiguration verwendet. Die ausgewählte Chunk-ID des neuen Laufs ist nachvollziehbar und darf von der früheren abweichen.

## Prüfnachweis

- **Vorgesehen** Den regulären Evaluationsablauf mit derselben gespeicherten Liste in beiden Varianten ausführen. Die IDs und Reihenfolge der Eingabe, die Auswahlgrenze, die Strategie und die ID des ausgewählten Chunks je Variante prüfen. Die Bewertung für Rang 1 aus der vorab festgelegten Relevanz ableiten.
- **Vorgesehen für S2** Den Vergleich aus den gespeicherten Eingaben und der dokumentierten Konfiguration erneut ausführen. Die verwendeten Eingaben und Einstellungen abgleichen und die neue Auswahl über ihre Chunk-ID zuordnen.
- **Belegt** Ausstehend.
- **Hinweis aus dem Bestand** [Der Podman-Kettentest](../tests/podman/test_rag_e2e.py#L184) zeigt die Weitergabe von Retrieval-Ergebnissen an das Reranking. Er verwendet einen Kandidaten und führt keinen Variantenvergleich durch.
