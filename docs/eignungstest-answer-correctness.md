# Eignungstest für Answer Correctness

Am 22.12.2026 wurden DeepEval G-Eval und eine aussagenbasierte Bewertung anhand von EVAL-09-S4 und S5 lokal verglichen. Beide Verfahren verwendeten dieselben vorbereiteten Eingaben und innerhalb eines Vergleichs dasselbe Ollama-Modell bei Temperatur 0. Der Wiederholungstest mit `gemma4:e4b` verwendete DeepEval 4.3.7 und Ollama 0.40.25. Jede Antwort wurde je Verfahren dreimal bewertet. [EVAL-09](../requirements/EVAL-09.md) · [ADR 9.14](9-architekturentscheidungen.md#914-answer-correctness-mit-g-eval-bewerten)

## Eingaben und Bewertung

**Frage:** Wie beeinflusste die geographische Beschaffenheit des Mittelmeerraums die Herausbildung der frühen Hochkulturen der Alten Welt?

**Quellenkontext:** Das Mittelmeer verband als Binnenmeer Afrika, Asien und Europa. Die Gliederung der Küsten und die vielen Inseln erleichterten den Austausch zwischen den Völkern. Durch diesen Austausch entwickelte sich trotz unterschiedlicher Herkunft der Völker ein gemeinsamer Kulturraum.

**Soll-Antwort und vollständige Ist-Antwort:** Das Mittelmeer verband Afrika, Asien und Europa. Gegliederte Küsten und Inseln erleichterten den Austausch. Dadurch entstand trotz unterschiedlicher Herkunft der Völker ein gemeinsamer Kulturraum.

- **S4:** Die zweite Ist-Antwort ergänzt die vollständige Antwort um „Es gab mehr als hundert regelmäßig befahrene Handelsrouten.“
- **S5:** Die kürzere Ist-Antwort lautet „Das Mittelmeer verband Afrika, Asien und Europa.“

G-Eval erhielt Frage, Soll-Antwort, Ist-Antwort und Quellenkontext mit diesen festen Bewertungsschritten:

1. Prüfe, welche eigenständigen Aussagen der Soll-Antwort die Ist-Antwort sinngemäß richtig wiedergibt. Berücksichtige fehlende oder widersprochene Soll-Aussagen.
2. Prüfe jede Tatsachenbehauptung der Ist-Antwort einschließlich Zusätzen allein gegen den übergebenen Quellenkontext. Eine im Kontext unbelegte Aussage gilt als ungestützt, auch wenn sie dem Kontext nicht widerspricht.
3. Gewichte Soll-Abdeckung und Quellenstützung gleich. Bei gleicher Soll-Abdeckung muss geringere Quellenstützung zu einer streng niedrigeren Note führen. Bei gleicher Quellenstützung muss geringere Soll-Abdeckung zu einer streng niedrigeren Note führen.

Das aussagenbasierte Verfahren verwendete nummerierte Quellensätze. Das Modell klassifizierte die Soll-Aussagen und die Stützung der Ist-Behauptungen getrennt. Das Testskript berechnete das arithmetische Mittel aus dem Anteil richtig wiedergegebener Soll-Aussagen und dem Anteil gestützter Ist-Behauptungen.

## Ergebnisse mit gemma4:e4b

| Ist-Antwort | G-Eval, Durchgänge 1 bis 3 | Aussagenbasiert, Durchgänge 1 bis 3 |
|---|---|---|
| Vollständig | 1,00 / 1,00 / 1,00 | 1,00 / 1,00 / 1,00 |
| Mit unbelegter Zusatzbehauptung (S4) | 0,80 / 0,60 / 0,60 | 0,875 / 0,875 / 0,875 |
| Verkürzt und vollständig belegt (S5) | 0,20 / 0,20 / 0,20 | 1,00 / 0,667 / 0,667 |

G-Eval lieferte in allen drei Durchgängen die erwartete Rangfolge mit der fachlich richtigen Begründung. Bei S4 erkannte es die unbelegte Zahl bei vollständiger Soll-Abdeckung. Bei S5 erkannte es die fehlenden Soll-Aussagen und bestätigte die Belegstützung der vorhandenen Aussage. Die Stärke des Abzugs für S4 schwankte trotz Temperatur 0.

Das aussagenbasierte Verfahren erfüllte S4 dreimal und S5 zweimal. Bei S4 sank die Belegstützung auf drei Viertel, während die Soll-Abdeckung vollständig blieb. Im ersten S5-Durchgang ließ das Modell die beiden fehlenden Soll-Aussagen aus seiner Liste weg. Die Berechnung ergab deshalb fälschlich volle Soll-Abdeckung.

## Ergebnisse mit gemma3:4b

Der erste Versuch mit `gemma4:e4b` scheiterte beim Laden im CUDA-Runner. Der Vergleich wurde zunächst mit `gemma3:4b` durchgeführt. Die aussagenbasierten Werte in der Tabelle stammen aus der Variante mit nummerierten Fundstellen, die auch für den Modellvergleich mit `gemma4:e4b` verwendet wurde.

| Ist-Antwort | G-Eval, Durchgänge 1 bis 3 | Aussagenbasiert, Durchgänge 1 bis 3 |
|---|---|---|
| Vollständig | 1,00 / 1,00 / 1,00 | 1,00 / 1,00 / 1,00 |
| Mit unbelegter Zusatzbehauptung (S4) | 0,70 / 0,70 / 0,70 | 0,875 / 0,875 / 0,875 |
| Verkürzt und vollständig belegt (S5) | 0,40 / 0,30 / 0,30 | 1,00 / 1,00 / 1,00 |

G-Eval lieferte in allen drei Durchgängen die erwartete Rangfolge. Bei S4 erkannte es die unbelegte Handelsroutenzahl. Bei S5 erkannte es die fehlenden Soll-Aussagen, wertete deren Fehlen aber zugleich als fehlende Belegstützung. Die einzige tatsächlich gemachte Aussage war vollständig belegt.

Beim aussagenbasierten Verfahren nahm das Modell die Handelsroutenzahl fälschlich in die Liste der Soll-Aussagen auf und ließ sie bei den Ist-Behauptungen aus. Der S4-Wert von 0,875 entstand dadurch aus einer Soll-Abdeckung von 0,75 und einer Belegstützung von 1,00. Bei S5 ließ das Modell die zwei fehlenden Soll-Aussagen aus seiner Liste weg. Die Berechnung ergab in allen drei Durchgängen fälschlich volle Soll-Abdeckung und damit einen Gleichstand.

Beim erneuten Test mit `gemma4:e4b` war ein einzelner lokaler Modellaufruf erfolgreich. Die Bewertungsverfahren wurden anschließend nacheinander ausgeführt. Die Ursache des ursprünglichen CUDA-Fehlers wurde nicht weiter untersucht.

## Einfluss der Modellwahl

Bei G-Eval erreichten beide Modelle die erwarteten Rangfolgen. `gemma4:e4b` trennte bei S5 in allen drei Begründungen die unvollständige Soll-Abdeckung von der vollständigen Belegstützung. Dafür schwankte sein S4-Abzug stärker als bei `gemma3:4b`. Im aussagenbasierten Verfahren erreichten beide Modelle bei S4 denselben Zahlenwert von 0,875. `gemma4:e4b` leitete ihn aus der fehlenden Stützung der Zusatzbehauptung ab. Das Ergebnis von `gemma3:4b` beruhte auf einer fehlerhaften Zuordnung zur Soll-Liste. Bei S5 führte die vollständigere Erfassung der Soll-Aussagen mit `gemma4:e4b` in zwei von drei Durchgängen zum erwarteten Ergebnis.

## Prüfumfang

Der Test belegt die qualitative Rangfolge und Begründung in den beiden vorbereiteten Fällen. Er prüft weder die Kontextübergabe aus einem RAG-Lauf noch die Aggregation und Veröffentlichung durch das Experiment-CLI. Die beobachteten Einzelwerte sind Messwerte dieses Tests. Sie sind keine festgelegten Soll-Werte für spätere Läufe.
