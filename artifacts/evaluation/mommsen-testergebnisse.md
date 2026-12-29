# Mommsen-Gold-Auswertung und Reranker-Tests

## Datengrundlage und Metriken

`prepare-gold` erzeugte [mommsen-neu.json](mommsen-neu.json) aus den sechs `fragen_*.json`-Dateien unter [golddata](../../golddata). Alle 225 Fragen haben mindestens einen Gold-Chunk und sind bewertbar. Die Dokumentversion lautet `mommsen-gesamt`. Eine Frage aus Buch 5 ist `pg3064` zugeordnet. Ihre Gold-Chunks aus `pg3063` und `pg3064` gehen beide in die Bewertung ein.

Die RAG-API lieferte pro Frage bis zu 20 Cosinus-Kandidaten für `snowflake-arctic-embed-v2` mit dem Modell `snowflake-arctic-embed2`. Die Reranker sortierten diese Kandidaten neu. Die Metriken beziehen sich jeweils auf die ersten zehn Plätze. Alle Läufe erfolgten ohne Antwortgenerierung.

- **MRR@10** ist der Mittelwert des Kehrwerts des Rangs des ersten Gold-Treffers unter den ersten zehn Plätzen. Fragen ohne Treffer tragen null bei.
- **Recall@10** ist der Mittelwert des Anteils der Gold-Chunks pro Frage, die unter den ersten zehn Treffern liegen.
- **Fragen mit Gold-Treffer** zählt Fragen mit mindestens einem Gold-Chunk unter den ersten zehn Treffern.

## Herkunft der Fragen

Generiert per KI aus den 6 Büchern, mit verschiedenen Modellen.

Prompt:

Generiere drei inhaltliche Fragen zu jedem Kapitel in der Datei pg3065.txt, die aus diesem kapitel beantwortbar sind. Lese jedes kapitel komplett. Gib zu jeder Frage ein bis drei Belegstellen in Form von wörtlichen textstellen aus dem jeweiligen kapitel , die belegstellen sollen wörtlich aus der quelle stammen, wobei unwichtige worte durch ... ersetzt werden dürfen, damit der beleg nicht länger als 100 zeichen wird. der ursprüngliche belegtext selber darf nicht länger als 200 zeichen sein. Formuliere zu jeder Frage eine Antwort. Die erstellten Antworten sollten nicht zu knapp sein.

Die Ausgabe soll eine Liste im JSON-Format sein, ein Beispiel für einen Eintrag soll so aussehen:

```code
  {
    "kapitel": "Kapitel I. Einleitung",
    "frage": "Wie beeinflusste die geographische Beschaffenheit des Mittelmeerraums die Herausbildung der frühen Hochkulturen der Alten Welt?",
    "antwort": "Das Mittelmeer verband als großes Binnenmeer Afrika, Asien und Europa und schuf durch Küstenformen und Inseln einen gemeinsamen Kulturraum. So konnten verschiedene Völker trotz unterschiedlicher Herkunft historisch ein Ganzes bilden.",
    "beleg": [
      "Rings um das mannigfaltig gegliederte Binnenmeer ... siedelten ... Voelkerstaemme sich an",
      "die drei Teile der Alten Welt scheidet und verbindet"
    ]
  }
```

Verwendete Modelle:

3060 - gpt sol 6.2 medium

3061 - claude

3062 - claude

3063 - mistral

3064 - ms copilot

3065 - gpt sol 6.2 medium


## Cosinus-Suche ohne Reranking

| Quelldatei | Fragen | Fragen mit Gold-Treffer | MRR@10 | Recall@10 |
|---|---:|---:|---:|---:|
| `pg3060` (Buch 1) | 45 | 33 | 0,5134 | 46,85 % |
| `pg3061` (Buch 2) | 27 | 20 | 0,5813 | 72,22 % |
| `pg3062` (Buch 3) | 42 | 30 | 0,4082 | 59,13 % |
| `pg3063` (Buch 4) | 39 | 17 | 0,2968 | 32,48 % |
| `pg3064` (Buch 5) | 36 | 22 | 0,3733 | 57,50 % |
| `pg3065` (Buch 8) | 36 | 29 | 0,5142 | 66,67 % |

## MiniLM gegenüber Cosinus-Suche

| Quelldatei | Fragen | Fragen mit Gold-Treffer mit MiniLM | MRR@10 ohne | MRR@10 MiniLM | Recall@10 ohne | Recall@10 MiniLM | Recall-Änderung |
|---|---:|---:|---:|---:|---:|---:|---:|
| `pg3060` | 45 | 34 | 0,5134 | 0,4054 | 46,85 % | 48,33 % | +1,48 PP |
| `pg3061` | 27 | 20 | 0,5813 | 0,4071 | 72,22 % | 70,37 % | −1,85 PP |
| `pg3062` | 42 | 28 | 0,4082 | 0,3127 | 59,13 % | 58,53 % | −0,60 PP |
| `pg3063` | 39 | 18 | 0,2968 | 0,2306 | 32,48 % | 35,47 % | +2,99 PP |
| `pg3064` | 36 | 21 | 0,3733 | 0,3311 | 57,50 % | 53,33 % | −4,17 PP |
| `pg3065` | 36 | 26 | 0,5142 | 0,4621 | 66,67 % | 62,04 % | −4,63 PP |

`cross-encoder/ms-marco-MiniLM-L6-v2` senkte den MRR@10 bei allen sechs Quellen. Der Recall@10 stieg bei `pg3060` und `pg3063` und sank bei den übrigen vier. PP steht für Prozentpunkte. Die neu berechneten Cosinus-Werte bestätigten den ersten Lauf.

## Jina im separaten Image

| Quelldatei | Fragen | Fragen mit Gold-Treffer mit Jina | MRR@10 ohne | MRR@10 MiniLM | MRR@10 Jina | Recall@10 ohne | Recall@10 MiniLM | Recall@10 Jina |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `pg3060` | 45 | 36 | **0,5134** | 0,4054 | 0,4696 | 46,85 % | 48,33 % | **50,56 %** |
| `pg3061` | 27 | 20 | 0,5813 | 0,4071 | **0,6914** | **72,22 %** | 70,37 % | **72,22 %** |
| `pg3062` | 42 | 31 | 0,4082 | 0,3127 | **0,5609** | 59,13 % | 58,53 % | **63,89 %** |
| `pg3063` | 39 | 17 | 0,2968 | 0,2306 | **0,3419** | 32,48 % | **35,47 %** | 34,19 % |
| `pg3064` | 36 | 22 | 0,3733 | 0,3311 | **0,5295** | **57,50 %** | 53,33 % | **57,50 %** |
| `pg3065` | 36 | 30 | 0,5142 | 0,4621 | **0,6525** | 66,67 % | 62,04 % | **67,59 %** |

Das separate Image `localhost/jina-rerank:latest` verarbeitete alle 225 Fragen mit `jinaai/jina-reranker-v2-base-multilingual` auf der CPU. Jina erzielte bei fünf Quellen den höchsten MRR@10. Gegenüber der Cosinus-Suche stieg der Recall@10 bei vier Quellen und blieb bei zwei gleich.

