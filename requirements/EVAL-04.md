# EVAL-04 – Antwortmodelle bei gleichem Quellenkontext vergleichen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte Antwortqualität und Antwortzeit verschiedener Modelle für dieselbe Frage und denselben Quellenkontext vergleichen.

## Fachliche Regeln

- **EVAL-04-R1** Für den Vergleich variiert die Person das Antwortmodell. Frage, Antwortanweisung und tatsächlich übergebener Quellenkontext bleiben gleich, einschließlich Chunk-IDs, Textausschnitten und Reihenfolge.
- **EVAL-04-R2** Die Person bewertet die Qualität jeder einzelnen Antwort selbst anhand der Frage und des übergebenen Kontexts. Die Antwort muss ihrer Modellkonfiguration und ihrem Kontext zugeordnet werden können. Eine Qualitätskennzahl ist für diesen Vergleich entbehrlich.
- **EVAL-04-R3** Der RAG-Dienst misst die Antwortzeit pro Modelllauf vom Beginn der Generierungsverarbeitung bis zum Vorliegen der vollständigen Antwort im Dienst. Er ordnet die Dauer der jeweiligen Modellkonfiguration zu.

## Abnahmebeispiele

### EVAL-04-S1 – Zwei Modelle mit denselben Belegen vergleichen (R1–R3)

- **Gegeben** ist die Frage „Wer überquerte mit seinem Heer die Alpen, und wie viele Soldaten hatte er dabei?“ Der feste Kontext nennt in Chunk `C17` Hannibal und enthält keine Angabe zur Truppenstärke.
- **Wenn** die Person dieselbe Frage mit derselben Antwortanweisung und demselben Kontext von Modell A und Modell B beantworten lässt,
- **Dann** kann sie jede vollständige Antwort samt gemessener Antwortzeit der jeweiligen Modellkonfiguration zuordnen. Sie kann selbst beurteilen, ob die Antwort Hannibal nennt, die Truppenstärke offenlässt oder eine unbelegte Zahl ergänzt. Eine gute Antwort oder eine bestimmte Dauer sind keine Abnahmebedingungen für den Vergleichsablauf.

## Prüfnachweis

- **Vorgesehen** Zwei Läufe am regulären Generierungseinstieg mit festem Kontext und unterschiedlichen Antwortmodellen ausführen. Die Übereinstimmung der Eingaben und die Zuordnung von Modellkonfiguration und vollständiger Antwort prüfen. Je Lauf abgleichen, dass die Dauer im RAG-Dienst nach EVAL-04-R3 gemessen wird.
- **Belegt** Ausstehend.
