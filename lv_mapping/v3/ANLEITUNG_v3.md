# Anleitung: LV-Zuordnung v3 (ohne KI)

Das Skript sucht für jedes Bauteil die LV-Nummer in deiner Datenbank-CSV und schreibt sie in den Parameter `LV_Nummer`.
Die älteren Fassungen (`lv_mapping/` und `lv_mapping/v2/`) bleiben unverändert.

> **Stand:** Das Skript wurde nur mit simulierten Daten getestet. Der Test in echtem Revit steht noch aus. Mach deshalb immer zuerst den Testlauf.

## Was das Skript macht

Für jedes Bauteil der Kategorien, die du im Fenster anhakst:

| Schritt | Was passiert |
|---|---|
| 1 | Der Wert von **„Modell“** wird in Spalte 1 der Datenbank gesucht. |
| 2 | Kein Treffer? Dann wird der Wert von **„GERÄTEBEZEICHNUNG“** in Spalte 1 gesucht. |
| 3 | Treffer gefunden → die LV-Nummer aus Spalte 2 wird in `LV_Nummer` geschrieben. |

Regeln:
- **Leerzeichen und Groß-/Kleinschreibung werden ignoriert.** `qam 2112.040` findet `QAM2112.040`.
- Ob „Modell“ und „GERÄTEBEZEICHNUNG“ Typ- oder Exemplarparameter sind, ist egal. Das Skript schaut zuerst am Exemplar, dann am Typ.
- Beim Parameternamen ist die Schreibweise egal (`GERÄTEBEZEICHNUNG`, `Geraetebezeichnung`, `Geräte Bezeichnung`).
- Eine schon eingetragene LV-Nummer wird **nie überschrieben**. Weicht sie von der Datenbank ab, steht das in der Prüfliste.
- Zeigen Modell und Gerätebezeichnung auf **verschiedene** LV-Nummern, wird **nichts** geschrieben („Widerspruch“).
- Steht ein Wert in der Datenbank mehrfach mit verschiedenen LV-Nummern, wird **nichts** geschrieben („Datenbank-Konflikt“).
- Ist `LV_Nummer` ein **Typparameter**, wird nur geschrieben, wenn alle Bauteile dieses Typs dieselbe LV-Nummer bekommen. Sonst: „Typ uneinheitlich“.

## Aufbau der Datenbank-CSV

- Spalte 1: Typ / Modell / Gerätebezeichnung
- Spalte 2: LV-Nummer
- Trennzeichen `;`, `,` oder Tabulator – das Skript erkennt es selbst.
- Eine Überschriftenzeile (z. B. `Typ;LV Nummer`) darf da sein, muss aber nicht.

Beispiel:

```
Typ;LV Nummer
QAM2112.040;05.01.20
Frostschutzthermostat;05.01.30
```

## Ergebnis

Im Block „Ergebnis“ steht eine Zusammenfassung mit Zahlen je Status.
Auf dem Desktop entsteht ein Ordner `LV_Zuordnung_v3_<Datum>_<Uhrzeit>` mit:

| Datei | Inhalt |
|---|---|
| `1_Ergebnis_alle_Bauteile.csv` | jedes Bauteil: Element-ID, Kategorie, Familie, Typ, Modell, Gerätebezeichnung, Treffer über, LV-Nummer Datenbank, LV-Nummer vorhanden, Status, Hinweis |
| `2_Pruefliste.csv` | nur die Bauteile, um die du dich kümmern musst |

Bedeutung der Status (so geschrieben wie in der Datei, ohne Umlaute):

| Status | Bedeutung | Was du tust |
|---|---|---|
| wuerde geschrieben (Testlauf) | Treffer, im Testlauf noch nicht geschrieben | nichts – kommt im echten Lauf |
| geschrieben | LV-Nummer eingetragen | nichts |
| bereits richtig | LV-Nummer war schon da und stimmt | nichts |
| kein Treffer | weder Modell noch Gerätebezeichnung in der Datenbank | Zeile in der Datenbank ergänzen |
| abweichend (nicht ueberschrieben) | im Modell steht eine andere LV-Nummer als in der Datenbank | prüfen, welche stimmt |
| Widerspruch | Modell und Gerätebezeichnung zeigen auf verschiedene LV-Nummern | Datenbank oder Modell korrigieren |
| Datenbank-Konflikt | ein Wert steht mehrfach mit verschiedenen LV-Nummern in der Datenbank | doppelte Zeile in der Datenbank löschen |
| Typ uneinheitlich | Typparameter, aber Bauteile des Typs brauchen verschiedene LV-Nummern | Typ aufteilen oder Parameter als Exemplarparameter anlegen |
| Zielparameter fehlt | `LV_Nummer` gibt es an diesem Bauteil nicht, oder er ist kein Textparameter | Parameter (Typ „Text“) der Kategorie zuweisen |
| schreibgeschuetzt | Parameter kann nicht beschrieben werden | prüfen (z. B. Formel im Parameter) |
| Schreibfehler | Revit hat das Schreiben abgelehnt | Hinweis lesen, oft: Element von jemand anderem ausgeliehen |

---

## Teil A – Dateien bereitlegen

1. Öffne im Browser `https://github.com/sidaksss/Test_Dynamo-/tree/claude/lucid-mendel-kri0pj/lv_mapping/v3`.
2. Klicke auf `LV_Zuordnung_v3.dyn`.
3. Klicke oben rechts auf den Pfeil nach unten („Download raw file“).
4. Verschiebe die Datei aus „Downloads“ auf den Desktop.
5. Lege deine Datenbank-CSV auf den Desktop.

## Teil B – Testlauf (schreibt nichts)

6. Öffne in Revit dein Projekt.
7. Klicke auf die Registerkarte „Verwalten“.
8. Klicke auf „Dynamo“.
9. Klicke auf „Öffnen“.
10. Wähle `LV_Zuordnung_v3.dyn` auf dem Desktop.
11. Klicke im Block „1 Datenbank-CSV“ auf „Durchsuchen…“.
12. Wähle deine Datenbank-CSV.
13. Prüfe, dass im Block „2 Testlauf“ **True** ausgewählt ist.
14. Prüfe, dass im Block „3 Parameter Gerätebezeichnung“ `GERÄTEBEZEICHNUNG` steht.
15. Prüfe, dass im Block „4 Zielparameter“ `LV_Nummer` steht.
16. Stelle unten links „Manuell“ ein.
17. Klicke auf „Ausführen“.
18. Hake im Fenster die Kategorien an (z. B. „HLS-Bauteile“, „Elektrische Ausstattung“).
19. Klicke auf „OK“.
20. Warte, bis im Block „Ergebnis“ Text erscheint.
21. Lies die erste Zeile. Dort muss „TESTLAUF: es wurde nichts geschrieben“ stehen.
22. Lies die Zahlen je Status.

## Teil C – Prüfliste abarbeiten (nach dem Testlauf)

**Kurz gesagt:** Ja, nach dem Testlauf änderst du in der Regel deine **Datenbank-CSV**. Manche Fälle korrigierst du aber in **Revit**. Welcher Fall welcher ist, steht in der Tabelle in Abschnitt C.3.

Wichtig vorab:
- Das Skript liest nur deine **Datenbank-CSV**. Änderungen in `1_Ergebnis_alle_Bauteile.csv` oder `2_Pruefliste.csv` bewirken **nichts**. Diese beiden Dateien sind nur Berichte.
- Die Prüfliste muss **nicht leer** sein, bevor du den echten Lauf (Teil D) machst. Der echte Lauf schreibt nur die Treffer. Alles auf der Prüfliste bleibt unverändert. Du kannst das Skript später beliebig oft wiederholen. Schon richtige Werte erscheinen dann als „bereits richtig“.
- Bearbeite die Datenbank-CSV mit dem **Editor**, nicht mit Excel. Excel macht aus einer LV-Nummer wie `05.01.20` oft ein Datum (`05.01.2020`) und speichert das so.

### C.1 – Prüfliste öffnen

C1. Öffne auf dem Desktop den neuen Ordner `LV_Zuordnung_v3_…`.
C2. Doppelklicke auf `2_Pruefliste.csv`. Die Datei öffnet sich in Excel.
C3. Klicke in die Zelle A1.
C4. Klicke auf die Registerkarte „Daten“.
C5. Klicke auf „Filtern“.
C6. Klicke in der Spalte „Status“ auf den kleinen Pfeil.
C7. Hake nur einen Status an, z. B. „kein Treffer“. Dann siehst du nur diese Zeilen.
C8. Schließe Excel später **ohne zu speichern**. Die Prüfliste ist nur zum Lesen.

### C.2 – Datenbank-CSV im Editor öffnen

C9. Klicke mit der rechten Maustaste auf deine Datenbank-CSV.
C10. Klicke auf „Öffnen mit“.
C11. Klicke auf „Editor“.
C12. Lass den Editor offen. Du brauchst ihn in den nächsten Abschnitten.

### C.3 – Je Status das Richtige tun

| Status | Wo änderst du? | Was tust du? |
|---|---|---|
| kein Treffer | **Datenbank** | neue Zeile ergänzen (siehe C.4) |
| Datenbank-Konflikt | **Datenbank** | doppelte Zeile löschen (siehe C.5) |
| Widerspruch | **Datenbank** oder **Revit** | entscheiden, welche LV-Nummer stimmt (siehe C.6) |
| abweichend (nicht ueberschrieben) | **Revit** oder **Datenbank** | entscheiden, welche LV-Nummer stimmt (siehe C.7) |
| Typ uneinheitlich | **Revit** | siehe C.8 |
| Zielparameter fehlt | **Revit** | siehe C.9 |
| schreibgeschuetzt, Schreibfehler | **Revit** | kommen erst im echten Lauf vor, siehe „Wenn etwas nicht klappt“ |

### C.4 – „kein Treffer“: Zeile in der Datenbank ergänzen

C13. Schau in der Prüfliste in die Spalte „Modell“.
C14. Ist „Modell“ gefüllt: Markiere den Wert und kopiere ihn (Strg + C).
C15. Ist „Modell“ leer: Kopiere stattdessen den Wert aus der Spalte „GERÄTEBEZEICHNUNG“.
C16. Suche die passende LV-Nummer heraus (aus deinem LV bzw. SAP).
C17. Wechsle zum Editor.
C18. Drücke Strg + Ende. Der Cursor steht jetzt am Ende der Datei.
C19. Steht der Cursor hinter Text, drücke Enter.
C20. Füge den kopierten Wert ein (Strg + V).
C21. Tippe ein Semikolon `;`.
C22. Tippe die LV-Nummer. Beispiel: `QAM2112.040;05.01.20`
C23. Kommt derselbe Wert in der Prüfliste mehrmals vor, reicht **eine** Zeile in der Datenbank für alle.

Hinweis zu „GERÄTEBEZEICHNUNG“: Eine Zeile mit einer Gerätebezeichnung gilt für **alle** Bauteile mit dieser Bezeichnung, auch wenn es verschiedene Produkte sind. Nimm sie nur, wenn die Bezeichnung eindeutig zu **einer** LV-Position gehört. Sonst lieber das Modell eintragen.

Hinweis: Weißt du die LV-Nummer nicht, lass die Zeile weg. Das Bauteil bleibt dann einfach auf der Prüfliste.

### C.5 – „Datenbank-Konflikt“: doppelte Zeile löschen

C24. Lies in der Prüfliste die Spalte „Hinweis“. Dort steht z. B. `Datenbank: QAM2112.040 mehrfach mit 05.01.20, 05.01.30`.
C25. Wechsle zum Editor.
C26. Drücke Strg + F.
C27. Tippe den Wert aus dem Hinweis (z. B. `QAM2112.040`) und drücke Enter.
C28. Lösche die Zeile mit der **falschen** LV-Nummer.
C29. Drücke noch einmal Enter im Suchfenster. Gibt es weitere Zeilen mit dem Wert, prüfe sie auch.

Achtung: Weil Leerzeichen und Groß/Klein egal sind, zählen auch `QAM 2112.040` und `qam2112.040` als derselbe Wert. Such notfalls nur nach einem Teil, z. B. `2112.040`.

### C.6 – „Widerspruch“: Modell und Gerätebezeichnung passen nicht zusammen

C30. Lies in der Prüfliste die Spalte „Hinweis“. Dort steht z. B. `Modell -> 05.03.20, Geraetebezeichnung -> 05.01.20`.
C31. Entscheide, welche LV-Nummer für dieses Bauteil richtig ist.
C32. Ist die Zeile für das **Modell** in der Datenbank falsch: Korrigiere die LV-Nummer in dieser Zeile.
C33. Ist die Zeile für die **Gerätebezeichnung** zu allgemein (passt auf mehrere Produkte): Lösche diese Zeile in der Datenbank.
C34. Ist die Gerätebezeichnung **im Revit-Modell** falsch eingetragen: Korrigiere sie in Revit (Bauteil auswählen wie in C.7, Schritte C37–C42).

### C.7 – „abweichend (nicht ueberschrieben)“: im Modell steht schon eine andere LV-Nummer

C35. Vergleiche in der Prüfliste die Spalten „LV-Nummer vorhanden“ (steht im Modell) und „LV-Nummer Datenbank“.
C36. Ist die Nummer **in der Datenbank** falsch: Korrigiere die Zeile in der Datenbank. Fertig.

Ist die Nummer **im Modell** falsch, löschst du sie in Revit. Der nächste Lauf trägt dann die richtige ein:

C37. Kopiere aus der Prüfliste die „Element-ID“.
C38. Klicke in Revit auf die Registerkarte „Verwalten“.
C39. Klicke in der Gruppe „Abfrage“ auf „Nach ID auswählen“.
C40. Füge die Element-ID ein und klicke auf „OK“.
C41. Lösche in der Eigenschaftenpalette den Wert von `LV_Nummer`. (Ist `LV_Nummer` ein Typparameter: Klicke auf „Typ bearbeiten“. Achtung, das gilt dann für alle Bauteile dieses Typs.)
C42. Drücke Enter.

### C.8 – „Typ uneinheitlich“

`LV_Nummer` ist ein **Typparameter**, aber Bauteile desselben Typs brauchen verschiedene LV-Nummern. Das Skript schreibt dann nichts, weil ein Typ nur einen Wert haben kann.

C43. Schau im Hinweis, welche LV-Nummern vorkommen.
C44. Entscheide eine der beiden Lösungen:
    - Typ in Revit duplizieren, sodass jeder Typ nur eine LV-Nummer braucht.
    - Oder `LV_Nummer` als **Exemplarparameter** anlegen (dann bekommt jedes Bauteil seinen eigenen Wert). Das betrifft das ganze Projekt – kläre das vorher im Team.

### C.9 – „Zielparameter fehlt“

Das Bauteil hat keinen Parameter `LV_Nummer`, oder er ist kein Textparameter.

C45. Klicke in Revit auf „Verwalten“.
C46. Klicke auf „Projektparameter“.
C47. Wähle `LV_Nummer` und klicke auf „Bearbeiten…“.
C48. Hake rechts die Kategorie des Bauteils an (steht in der Prüfliste in Spalte „Kategorie“).
C49. Klicke auf „OK“.

### C.10 – Speichern und Testlauf wiederholen

C50. Drücke im Editor Strg + S.
C51. Schließe den Editor.
C52. Schließe in Dynamo die Datei `LV_Zuordnung_v3.dyn` und öffne sie neu. (Sonst rechnet Dynamo nicht neu, weil sich der Dateipfad nicht geändert hat.)
C53. Mach den Testlauf noch einmal (Teil B, ab Schritt 11).
C54. Wiederhole Teil C, bis auf der Prüfliste nur noch Bauteile stehen, die du bewusst so lässt.

## Teil D – Echter Lauf (schreibt ins Modell)

D1. Wechsle zurück zu Dynamo.
D2. Stelle im Block „2 Testlauf“ **False** ein.
D3. Klicke auf „Ausführen“.
D4. Hake im Fenster dieselben Kategorien an.
D5. Prüfe, dass der Fenstertitel „SCHREIBEN“ zeigt.
D6. Klicke auf „OK“.
D7. Warte, bis im Block „Ergebnis“ Text erscheint.
D8. Lies die erste Zeile. Dort muss „es wurde geschrieben“ stehen.
D9. Wähle in Revit ein Bauteil aus der Ergebnisliste aus (wie in C.7, Schritte C37–C40).
D10. Prüfe in den Eigenschaften, dass `LV_Nummer` gefüllt ist.
D11. Gefällt dir das Ergebnis nicht: Drücke in Revit **Strg + Z**. Das macht den ganzen Lauf auf einmal rückgängig.
D12. Gefällt es dir: Speichere das Revit-Projekt.

## Wenn etwas nicht klappt

- **Nach „Ausführen“ passiert nichts:** Dynamo rechnet einen Block nur neu, wenn sich ein Eingang geändert hat. Schließe die .dyn-Datei und öffne sie neu. Oder stelle den Schalter „2 Testlauf“ einmal um und wieder zurück.
- **„FEHLER: Datenbank-CSV nicht gefunden“:** Wähle die CSV in Block 1 neu aus.
- **Viele „kein Treffer“:** Öffne `1_Ergebnis_alle_Bauteile.csv` und schau, was in „Modell“ und „GERÄTEBEZEICHNUNG“ steht. Genau dieser Text (ohne Leerzeichen, Groß/Klein egal) muss in Spalte 1 der Datenbank stehen.
- **Umlaute in Excel kaputt:** Öffne die CSV über Excel → „Daten“ → „Aus Text/CSV“ und wähle „65001: Unicode (UTF-8)“.
