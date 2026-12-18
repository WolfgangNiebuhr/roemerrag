# CHAT-01 – Geschichtsfragen aus verfügbaren Quellen beantworten

- **Ebene** Geschichts-Chat
- **Status** Bestätigt
- **Nutzungsziel** Eine Person möchte eine historische Frage so weit beantwortet bekommen, wie die verfügbaren Korpusstellen es zulassen, und erkennen, wo eine Aussage zusätzliche Belege braucht.

## Fachliche Regeln

- **CHAT-01-R1** Der Chat muss alle Teile der Frage beantworten, die sich aus den verfügbaren Quellen ermitteln lassen.
- **CHAT-01-R2** Der Chat muss bei einer teilweise beantwortbaren Frage kenntlich machen, welche Teile anhand der verfügbaren Quellen offenbleiben. Für diese Teile sind sowohl erfundene Angaben als auch Antworten aus dem erlernten Wissen des Sprachmodells ausgeschlossen.
- **CHAT-01-R3** Wenn sich aus den verfügbaren Quellen kein Teil der Frage beantworten lässt, muss der Chat mitteilen, dass er anhand dieser Quellen keine Antwort hat. Auch hier gilt der Ausschluss nach R2.
- **Mehrdeutige Einzelfragen** Der Chat zeigt die Antwort nach denselben Regeln an. Welche Lesart die Antwort abdecken soll, ist fachlich nicht vorgegeben. Die fragende Person beurteilt selbst, ob die Antwort für sie brauchbar ist.

## Abnahmebeispiele

### CHAT-01-S1 – Überquerung belegt, Truppenstärke offen (R1, R2)

- **Gegeben** ist ein Testkorpus mit der Stelle Q1 „Hannibal überquerte mit seinem Heer die Alpen.“ Die für die Antwort verfügbaren Stellen enthalten keine Angabe zur Truppenstärke bei der Überquerung.
- **Wenn** eine Person regulär fragt „Wer überquerte mit seinem Heer die Alpen, und wie viele Soldaten hatte er dabei?“
- **Dann** nennt die Antwort Hannibal und lässt die Truppenstärke ausdrücklich offen. Jede konkrete Angabe zur Truppenstärke verletzt das Kriterium, auch eine Schätzung oder als Hintergrundwissen gekennzeichnete Angabe.

### CHAT-01-S2 – Kein Teil der Frage beantwortbar (R3)

- **Gegeben** ist die Quellenstelle aus S1 als thematisch passender Kontext. Sie belegt die Alpenüberquerung, enthält aber keine Truppenstärke.
- **Wenn** eine Person regulär fragt „Wie viele Soldaten hatte Hannibal bei der Alpenüberquerung dabei?“
- **Dann** teilt der Chat mit, dass er anhand der verfügbaren Quellen keine Antwort hat. Die Antwort enthält keine Angabe zur Truppenstärke.

### CHAT-01-S3 – Frage vollständig beantwortbar (R1)

- **Gegeben** ist dieselbe Quellenstelle wie in S1.
- **Wenn** eine Person regulär fragt „Wer überquerte mit seinem Heer die Alpen?“
- **Dann** nennt der Chat Hannibal als Antwort.

## Quellenangaben

Für den Chat genügt die quellengebundene Antwort. Die vorgesehenen Quellen erlauben keine klassischen Zitierstellen. Weder Zitierstellen noch Chunk-IDs sind als Teil der Chat-Antwort gefordert.

## Prüfnachweis

- **Vorgesehen** Die Fragen über den regulären Antwortablauf mit einem isolierten Testkorpus stellen und die Antworten anhand der inhaltlichen Kriterien prüfen. Ein bestimmter Wortlaut ist dafür entbehrlich.
- **Belegt** Am 18.12.2026 erfüllten drei Live-Aufrufe über `/process` mit dem Standardmodell `gemma4:e4b`, aktivem Reranking und einem temporären Hannibal-Bestand die Kriterien aus CHAT-01-S1 bis S3. Der Chat nannte Hannibal, wo die Quellen ihn belegten, ließ die Truppenstärke bei der Teilfrage ausdrücklich offen und meldete bei der Frage allein nach der Truppenstärke, dass der Kontext keine Antwort hergibt. [Rollout und Prüfumfang](../changelog.md#standardprompt-für-chat-01-und-chat-02-ausgerollt)
