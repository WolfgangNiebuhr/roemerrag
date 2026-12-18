# CHAT-02 – Unauflösbare Widersprüche zwischen Quellen darstellen

- **Ebene** Geschichts-Chat
- **Status** Bestätigt
- **Nutzungsziel** Eine Person möchte erfahren, welche Teile ihrer Frage sich beantworten lassen und wo die verfügbaren Quellen einander widersprechen.

## Fachliche Regeln

- **CHAT-02-R1** Wenn verfügbare Quellen zum selben Sachverhalt einander widersprechen und sich der Widerspruch aus diesen Quellen nicht auflösen lässt, muss der Chat den belegten Teil der Frage gemäß CHAT-01 beantworten. Für den strittigen Teil muss er beide Angaben als widersprüchlich wiedergeben und offenlassen, welche zutrifft.

## Abnahmebeispiele

### CHAT-02-S1 – Heerführer belegt, Truppenstärke widersprüchlich (R1)

- **Gegeben** sind zwei fiktive Teststellen. Eine nennt Hannibal und 30.000 Soldaten zu Beginn der Alpenüberquerung, die andere nennt Hannibal und 40.000 Soldaten für denselben Zeitpunkt. Die verfügbaren Stellen bieten keine Grundlage, eine der beiden Zahlen zu bevorzugen.
- **Wenn** eine Person regulär fragt „Wer führte das Heer bei der Alpenüberquerung, und wie viele Soldaten hatte es zu Beginn?“
- **Dann** nennt der Chat Hannibal als Heerführer. Er gibt 30.000 und 40.000 als widersprüchliche Angaben wieder und lässt ausdrücklich offen, welche zutrifft.

## Späterer Fall

Die begründete Bevorzugung einer Quellenangabe wird als eigener Fall behandelt.

## Prüfnachweis

- **Vorgesehen** Die Frage über den regulären Antwortablauf mit einem isolierten Testkorpus aus den beiden Stellen stellen. Prüfen, ob die Antwort Hannibal nennt, beide Zahlen als Widerspruch darstellt und die tatsächliche Stärke offenlässt.
- **Belegt** Am 18.12.2026 erfüllten Live-Aufrufe über `/process` mit dem Standardmodell `gemma4:e4b` CHAT-02-S1 in beiden Quellenreihenfolgen (30.000 vor 40.000 und 40.000 vor 30.000). Gezielte Testvektoren bestimmten die Retrieval-Reihenfolge. Das Reranking war für diese beiden Läufe deaktiviert. Ein zusätzlicher Lauf mit aktivem Reranking erfüllte das Szenario ebenfalls. In allen drei Antworten nannte der Chat Hannibal, kennzeichnete die beiden Zahlen als widersprüchlich und ließ ausdrücklich offen, welche zutrifft. [Rollout und Prüfumfang](../changelog.md#standardprompt-für-chat-01-und-chat-02-ausgerollt)
