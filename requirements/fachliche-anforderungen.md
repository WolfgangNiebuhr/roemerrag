# Fachliche Anforderungen

Der Status „Bestätigt“ setzt eine fachliche Entscheidung voraus. Teilentscheidungen stehen bei der jeweiligen Anforderung. Vorhandene Tests können auf Abläufe hinweisen. Als Nachweis werden sie einem Szenario zugeordnet, sobald geprüft wurde, welche seiner Erwartungen sie tatsächlich abdecken.

## Kopiervorlage

```markdown
# <ID – Titel des Ablaufs>

- **Ebene** <Geschichts-Chat | Experimentier- und Lernsystem>
- **Status** <Entwurf | Bestätigt>
- **Nutzungsziel** <Wer möchte was erreichen und wozu?>

## Fachliche Regeln

- **<ID>-R1** <Akteur oder System muss beobachtbares Verhalten zeigen.>

## Abnahmebeispiele

### <ID>-S1 – <Name des Szenarios> (<zugehörige Regel-IDs>)

- **Gegeben** <konkrete Ausgangslage und relevante Eingaben>
- **Wenn** <fachliche Aktion am regulären Einstieg>
- **Dann** <beobachtbares Ergebnis und Entscheidungskriterium>

## Offene Entscheidungen

- <Konkrete Frage und die Auswirkung der Antwort auf die Abnahme>

## Prüfnachweis

- **Vorgesehen** <Einstieg, Prüfung und erwarteter Beleg>
- **Belegt** <Ausgeführte Prüfung und belegte Szenarien oder „Ausstehend“>
```

Bei Experimenten gehört in die Ausgangslage, was konstant bleibt. Die Aktion benennt die Variation. Das Ergebnis nennt die Beobachtungen, die den Vergleich ermöglichen.

## Randbedingung für die Oberfläche des Geschichts-Chats

Für den Geschichts-Chat genügt eine einfache Bedienung zur Eingabe einer Frage und zur Anzeige der Antwort oder einer verständlichen Fehlermeldung. Eine ausgeklügelte Oberfläche ist ausdrücklich nicht gewünscht.

## Verantwortung für die Versuchskonfiguration

Die experimentierende Person wählt und verantwortet die Versuchskonfiguration. Sie entscheidet, welche Parameter sie konstant hält, welche sie variiert und welche Schlussfolgerungen der Vergleich zulässt. Das System macht die tatsächlich verwendete Konfiguration im Rahmen der jeweiligen Versuchsanforderung nachvollziehbar.

## Einzelanforderungen

### Geschichts-Chat

- [CHAT-01 – Geschichtsfragen aus verfügbaren Quellen beantworten](CHAT-01.md)
- [CHAT-02 – Unauflösbare Widersprüche zwischen Quellen darstellen](CHAT-02.md)
- [CHAT-03 – Technische Ausfälle verständlich melden](CHAT-03.md)

### Evaluation

- [EVAL-01 – Kontrollierter Vergleich mit und ohne Reranking](EVAL-01.md)
- [EVAL-02 – Eine misslungene Antwort anhand der Chunk-IDs untersuchen](EVAL-02.md)
- [EVAL-03 – Retrieval-Varianten kontrolliert vergleichen](EVAL-03.md)
- [EVAL-04 – Antwortmodelle bei gleichem Quellenkontext vergleichen](EVAL-04.md)
- [EVAL-05 – Verschiedene Reranker vergleichen](EVAL-05.md)
- [EVAL-06 – Retrieval-Trefferzahlen über die gesamte RAG-Kette vergleichen](EVAL-06.md)
- [EVAL-07 – Fehlgeschlagene Versuchsläufe untersuchen](EVAL-07.md)
- [EVAL-08 – Frühere Versuchsläufe und Fehler im Protokoll nachsehen](EVAL-08.md)
- [EVAL-09 – RAG-Experimente anhand eines Referenzdatensatzes bewerten](EVAL-09.md)
- [EVAL-10 – Versuchsergebnisse langfristig abrufen und grafisch vergleichen](EVAL-10.md)

### Import

- [IMP-01 – Ergebnis eines Dokumentimports nachvollziehen](IMP-01.md)
- [IMP-02 – Importvarianten erzeugen und zur Verwendung auswählen](IMP-02.md)
