# EVAL-09 – RAG-Experimente anhand eines Referenzdatensatzes bewerten

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte anhand einer Sammlung von Referenzfragen bewerten, wie sich unterschiedliche RAG-Einstellungen auf die gefundenen Belege und die erzeugten Antworten auswirken.

## Fachliche Regeln

- **EVAL-09-R1** Ein Referenzdatensatz umfasst mehrere Fragen mit je einer Soll-Antwort und einer oder mehreren Belegtextstellen aus den hinterlegten Dokumenten. Eine Belegtextstelle kann wesentliche Passagen und Wildcards für ausgelassene Textteile enthalten. Abweichungen innerhalb einer Wildcard dürfen die Zuordnung zum Beleg nicht verhindern. Die wesentlichen Passagen müssen für die Zuordnung enthalten sein.
- **EVAL-09-R2** Die Person kann denselben Referenzdatensatz mit unterschiedlichen RAG-Konfigurationen auswerten. Zu jeder Bewertung sind der verwendete Stand des Referenzdatensatzes und der Dokumentbasis sowie die wirksame Versuchskonfiguration nachvollziehbar.
- **EVAL-09-R3** Die Bewertung weist MRR, Recall@k und Answer Correctness je Experiment aus. MRR und Recall@k verwenden dieselbe Rangliste, begrenzt auf die ersten `top_k` Treffer. `top_k` ist zugleich k für Recall. Für MRR zählt pro bewertbarer Frage der Kehrwert des Rangs des ersten Gold-Chunks innerhalb dieser Rangliste. Für Recall@k zählt pro bewertbarer Frage der Anteil ihrer Gold-Chunk-IDs unter den ersten k Treffern. Der verwendete Wert für k ist beim Ergebnis erkennbar. Beide Werte werden über die bewertbaren Fragen gemittelt. Bei einer bewertbaren Frage ohne Gold-Chunk in der jeweils betrachteten Trefferliste geht null in die Mittelung ein. Answer Correctness bewertet die erzeugten Antworten fachlich anhand der jeweiligen Soll-Antworten. Der Laufwert ist das arithmetische Mittel über alle Fragen des Referenzdatensatzes. Eine Ersatzantwort mit Status `no_context` zählt als gemessene 0. Die Zahl der `no_context`-Fälle wird je Lauf ausgewiesen.
- **EVAL-09-R4** Weitere Metriken können für die Bewertung ergänzt werden. Ihre Ergebnisse können wie die anfänglichen Metriken gespeichert und verglichen werden.
- **EVAL-09-R5** Für jede Frage und jedes verwendete Embedding-Set zählt eine Chunk-ID einmal als Gold-Chunk-ID, wenn der Chunk mindestens einen Beleg vollständig enthält. Dazu müssen alle festen Passagen dieses Belegs in der vorgegebenen Reihenfolge im selben Chunk vorkommen. Wildcards erlauben ausgelassenen Text zwischen diesen Passagen.
- **EVAL-09-R6** Die Belegabdeckung wird je Embedding-Set separat als Anteil der Referenzbelege ausgewiesen, die jeweils in mindestens einem Chunk vollständig enthalten sind. Fragen ohne Gold-Chunk gelten für MRR und Recall@k als nicht bewertbar. Sie werden entsprechend ausgewiesen und gehen in keine der beiden Mittelungen ein. Sind alle Fragen nicht bewertbar, werden auch die beiden Metriken als nicht bewertbar ausgewiesen.

- **EVAL-09-R7** Answer Correctness bewertet die inhaltliche Übereinstimmung der erzeugten Ist-Antwort mit der Soll-Antwort sowie ihre Belegstützung. Bei gleicher Belegstützung ergibt eine bessere inhaltliche Übereinstimmung einen höheren Wert. Bei gleicher Übereinstimmung senkt fehlende Belegstützung den Wert, auch bei zusätzlichen Tatsachenbehauptungen. Maßgeblich für die Belegstützung ist der Quellenkontext, der dem Antwortmodell tatsächlich übergeben wurde.

## Abnahmebeispiele

### EVAL-09-S1 – Zwei Retrieval-Konfigurationen mit derselben Fragensammlung bewerten (R1–R3)

- **Gegeben** sind zwei Referenzfragen mit je einer Soll-Antwort und je einem erwarteten Beleg. Für beide Fragen gibt es im verwendeten Embedding-Set je einen Gold-Chunk. Für die Hannibal-Frage verbindet eine Wildcard die wesentlichen Passagen „Hannibal überquerte“ und „die Alpen“. Die Dokumentbasis und die übrigen RAG-Einstellungen sind für beide Experimente gleich. Für beide Auswertungen gilt `top_k = 1`.
- **Wenn** die Person zwei Retrieval-Einstellungen auswertet und der erwartete Beleg bei der ersten Frage vor der Begrenzung auf Rang 2 beziehungsweise Rang 1 erscheint und bei der zweiten Frage in beiden Experimenten fehlt,
- **Dann** zählt die Hannibal-Textstelle mit einem beliebigen Einschub an der Wildcard-Position als Beleg. Rang 2 liegt außerhalb der bewerteten Liste. MRR und Recall@1 betragen jeweils 0 im ersten und 0,5 im zweiten Experiment. Für beide Experimente wird die fachliche Korrektheit der erzeugten Antworten anhand der jeweiligen Soll-Antworten bewertet.

### EVAL-09-S2 – Eine weitere Metrik verwenden (R4)

- **Gegeben** ist eine zur Bewertung ergänzte Metrik.
- **Wenn** die Person zwei Experimente mit dieser Metrik bewertet und die Ergebnisse für einen Vergleich auswählt,
- **Dann** stehen die Werte der ergänzten Metrik für beide Experimente auch im späteren Vergleich zur Verfügung.

### EVAL-09-S3 – Geteilte Belege und nicht bewertbare Fragen ausweisen (R3, R5, R6)

- **Gegeben** sind eine Mittelmeerfrage mit zwei Referenzbelegen und eine zweite Frage mit einem Referenzbeleg. Im verwendeten Embedding-Set ist der Beleg „Rings um das mannigfaltig gegliederte Binnenmeer … siedelten … Voelkerstaemme sich an“ auf zwei Chunks verteilt. Der Beleg „die drei Teile der Alten Welt scheidet und verbindet“ steht vollständig in Chunk B. Für die zweite Frage gibt es keinen vollständigen Belegtreffer.
- **Wenn** die Person das Experiment auswertet und das Retrieval für die Mittelmeerfrage zuerst Chunk B liefert,
- **Dann** ist B der einzige Gold-Chunk für die Mittelmeerfrage. Die Belegabdeckung des Referenzdatensatzes beträgt 1 von 3. Die zweite Frage wird für die Retrieval-Metriken als nicht bewertbar ausgewiesen. MRR und Recall@1 betragen jeweils 1, da nur die Mittelmeerfrage in die Mittelung eingeht.

### EVAL-09-S4 – Fehlende Belegstützung in der Antwortbewertung berücksichtigen (R7)

- **Gegeben** sind zwei Antworten auf die Mittelmeerfrage, die alle Soll-Aussagen sinngemäß richtig wiedergeben. Der übergebene Quellenkontext stützt diese Aussagen. Die zweite Antwort behauptet zusätzlich, es habe mehr als hundert regelmäßig befahrene Handelsrouten gegeben. Der Quellenkontext stützt diese Zahl nicht.
- **Wenn** die Person beide Antworten bewertet,
- **Dann** erhält die zweite Antwort einen niedrigeren Answer-Correctness-Wert als die erste.

### EVAL-09-S5 – Inhaltliche Übereinstimmung bewerten (R7)

- **Gegeben** sind zwei Antworten auf die Mittelmeerfrage mit demselben übergebenen Quellenkontext. Die erste nennt nur die Verbindung zwischen Afrika, Asien und Europa. Die zweite erklärt zusätzlich die Rolle der Küsten und Inseln für den Austausch und die Entstehung eines gemeinsamen Kulturraums. Der Quellenkontext stützt alle Aussagen beider Antworten.
- **Wenn** die Person beide Antworten bewertet,
- **Dann** erhält die zweite Antwort einen höheren Answer-Correctness-Wert.

### EVAL-09-S6 – Answer Correctness über alle Fragen mitteln (R3)

- **Gegeben** sind drei Referenzfragen. Zwei erzeugte Antworten erhalten die Answer-Correctness-Werte 0,8 und 0,6. Zu einer davon gibt es keinen Gold-Chunk. Für die dritte Frage fehlt verwendbarer Kontext und das System gibt eine Ersatzantwort aus.
- **Wenn** die Person die Fragensammlung auswertet,
- **Dann** beträgt Answer Correctness `1,4 / 3`. Die Antwort ohne Gold-Chunk geht mit ihrer Bewertung ein. Die Ersatzantwort zählt als gemessene Null und wird in der Anzahl der Fragen ohne Kontext ausgewiesen. Fehlt bei allen drei Fragen verwendbarer Kontext, beträgt Answer Correctness 0 und die ausgewiesene Anzahl beträgt 3.

## Prüfnachweis

- **Vorgesehen** Die Belegzuordnung, die separat ausgewiesene Belegabdeckung, den Ausschluss nicht bewertbarer Fragen aus der Mittelung und die erwarteten Retrieval-Metrikwerte anhand der Abnahmebeispiele prüfen. Auch den Fall prüfen, dass keine Frage für die Retrieval-Metriken bewertbar ist. Die Rangfolge der Answer-Correctness-Werte in S4 und S5, die Mittelung in S6 sowie die spätere Verwendung einer ergänzten Metrik prüfen.
- **Belegt** Ausstehend.
