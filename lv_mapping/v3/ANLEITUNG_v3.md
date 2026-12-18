# Anleitung: LV-Zuordnung v3 (ohne KI)

Das Skript sucht für jedes Bauteil die LV-Nummer in deiner Datenbank-CSV und schreibt sie in den Parameter `LV_Nummer`.
Die älteren Fassungen (`lv_mapping/` und `lv_mapping/v2/`) bleiben unverändert.

> **Stand:** Das Skript wurde nur mit simulierten Daten getestet. Der Test in echtem Revit steht noch aus. Mach deshalb immer zuerst den Testlauf.

## Das Startfenster

Nach „Ausführen“ öffnet sich ein Fenster mit drei Knöpfen:

| Knopf | Was passiert |
|---|---|
| **Testlauf (nichts schreiben)** | Das Skript sucht alles, schreibt aber nichts. Du bekommst nur die Ergebnisdateien. |
| **LV-Nummern zuweisen** | Das Skript schreibt die gefundenen LV-Nummern ins Modell. |
| **Vom Skript eingetragene LV-Nummern löschen (Zahl)** | Löscht nur die Werte, die das Skript selbst eingetragen hat. Fragt vorher nach der PIN. Die Zahl in Klammern zeigt, wie viele Werte im Protokoll stehen. Bei 0 ist der Knopf grau. |

Die PIN steht absichtlich nicht in dieser Anleitung, weil das Repository öffentlich ist. Auch im Skript steht sie nur verschlüsselt. Die PIN schützt vor einem versehentlichen Klick, nicht vor Absicht: Wer das Skript ändern kann, kann die Abfrage auch entfernen.

## Was das Skript beim Zuweisen macht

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
- Bauteile, die gerade ein Kollege belegt hat, und Bauteile in Modellgruppen (siehe unten) werden **vorher** erkannt und übersprungen. So kann ein einzelnes gesperrtes Bauteil nicht den ganzen Lauf scheitern lassen.
- Jeder geschriebene Wert wird in einem **Protokoll** vermerkt: Desktop → Ordner `LV_Zuordnung_v3_Protokoll` → Datei `<Projektname>_eingetragen.csv`. Nur so weiß das Skript später, was es löschen darf. Diese Datei bitte nicht ändern oder löschen.

## Was das Skript beim Löschen macht

- Es liest das Protokoll.
- Es löscht einen Wert nur, wenn im Bauteil **noch genau der Wert** steht, den das Skript eingetragen hat.
- Von Hand eingetragene Werte bleiben stehen. Auch Werte, die nach dem Zuweisen von Hand geändert wurden, bleiben stehen.
- Vorher: PIN-Abfrage, dann eine Rückfrage mit der Anzahl („Jetzt löschen? Ja / Nein“). „Nein“ ist vorausgewählt.
- Die gelöschten Werte werden als Sicherung gespeichert: Desktop → Ordner `LV_Loeschen_v3_<Datum>_<Uhrzeit>` → `Geloeschte_LV_Nummern.csv`.
- Rückgängig: direkt danach Strg + Z in Revit. Oder einfach wieder „LV-Nummern zuweisen“ – dann kommen dieselben Werte wieder.
- Das Protokoll gehört zu diesem Rechner. Öffnest du das Projekt auf einem anderen Rechner, kennt das Skript dort die eingetragenen Werte nicht und kann sie nicht löschen.

## Bauteile in Modellgruppen

Eine **Modellgruppe** fasst in Revit mehrere Bauteile zusammen, die mehrfach gleich vorkommen, z. B. ein Standard-Büro mit Raumbediengerät, Präsenzmelder und Fühler, das 30-mal im Gebäude steht. Du erkennst sie daran, dass beim Anklicken eines Bauteils die ganze Gruppe markiert wird.

Revit sorgt dafür, dass alle Kopien einer Gruppe gleich bleiben. Deshalb darf man einen **Exemplarparameter** eines Bauteils in einer Gruppe normalerweise nur im Modus „Gruppe bearbeiten“ ändern, und dann gilt die Änderung für alle Kopien. Ausnahme: Der Parameter ist so angelegt, dass er je Gruppe verschieden sein darf (Häkchen „Werte können je nach Gruppeninstanz variieren“ beim Projektparameter).

Was das Skript macht:
- Ist `LV_Nummer` ein **Typparameter**: Gruppen sind egal, es wird normal geschrieben.
- Ist `LV_Nummer` ein **Exemplarparameter** mit dem Häkchen: Es wird normal geschrieben.
- Ist `LV_Nummer` ein **Exemplarparameter ohne** Häkchen: Das Bauteil wird übersprungen und mit dem Status „in Modellgruppe“ gemeldet.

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
| von anderem Nutzer belegt | ein Kollege bearbeitet das Bauteil gerade (Zentralmodell) | Kollegen bitten, zu synchronisieren und freizugeben; dann neu laufen lassen |
| in Modellgruppe | Bauteil steckt in einer Modellgruppe (siehe oben) | Häkchen „Werte können je nach Gruppeninstanz variieren“ beim Parameter setzen, oder von Hand im Modus „Gruppe bearbeiten“ eintragen |
| Schreibfehler | Revit hat das Schreiben abgelehnt | Hinweis lesen |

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
13. Prüfe, dass im Block „2 Parameter Gerätebezeichnung“ `GERÄTEBEZEICHNUNG` steht.
14. Prüfe, dass im Block „3 Zielparameter“ `LV_Nummer` steht.
15. Stelle unten links „Manuell“ ein.
16. Klicke auf „Ausführen“.
17. Klicke im Startfenster auf „Testlauf (nichts schreiben)“.
18. Hake im nächsten Fenster die Kategorien an (z. B. „HLS-Bauteile“, „Elektrische Ausstattung“).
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
| von anderem Nutzer belegt | **Revit** | Kollegen bitten, zu synchronisieren und das Bauteil freizugeben |
| in Modellgruppe | **Revit** | siehe Abschnitt „Bauteile in Modellgruppen“ oben |
| schreibgeschuetzt, Schreibfehler | **Revit** | Hinweis lesen, siehe „Wenn etwas nicht klappt“ |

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

D1. Schließe in Dynamo die Datei `LV_Zuordnung_v3.dyn` und öffne sie neu (sonst rechnet Dynamo nicht neu).
D2. Klicke auf „Ausführen“.
D3. Klicke im Startfenster auf „LV-Nummern zuweisen“.
D4. Hake im Fenster dieselben Kategorien an.
D5. Prüfe, dass der Fenstertitel „SCHREIBEN“ zeigt.
D6. Klicke auf „OK“.
D7. Warte, bis im Block „Ergebnis“ Text erscheint.
D8. Lies die erste Zeile. Dort muss „es wurde geschrieben“ stehen.
D9. Wähle in Revit ein Bauteil aus der Ergebnisliste aus (wie in C.7, Schritte C37–C40).
D10. Prüfe in den Eigenschaften, dass `LV_Nummer` gefüllt ist.
D11. Gefällt dir das Ergebnis nicht: Drücke in Revit **Strg + Z** oder nutze Teil E.
D12. Gefällt es dir: Speichere das Revit-Projekt.

## Teil E – Vom Skript eingetragene LV-Nummern löschen

E1. Schließe in Dynamo die Datei `LV_Zuordnung_v3.dyn` und öffne sie neu.
E2. Klicke auf „Ausführen“.
E3. Klicke im Startfenster auf „Vom Skript eingetragene LV-Nummern loeschen (…)“.
E4. Tippe im Fenster „PIN erforderlich“ die PIN ein.
E5. Klicke auf „OK“.
E6. Lies die Rückfrage. Dort steht, wie viele Werte gelöscht werden.
E7. Klicke auf „Ja“.
E8. Warte, bis im Block „Ergebnis“ Text erscheint.
E9. Lies die erste Zeile. Dort muss „FERTIG - LOESCHEN“ stehen.
E10. Lies die Zahlen. „geloescht“ ist die Zahl der gelöschten Werte.

Was die anderen Zahlen bedeuten:

| Status | Bedeutung |
|---|---|
| geloescht | gelöscht |
| bereits leer | stand schon nichts mehr drin (z. B. nach Strg + Z) |
| inzwischen geaendert (nicht geloescht) | jemand hat den Wert nach dem Zuweisen von Hand geändert – bleibt stehen |
| Element nicht mehr vorhanden | Bauteil wurde gelöscht |
| von anderem Nutzer belegt, in Modellgruppe, schreibgeschuetzt | konnte nicht gelöscht werden – bleibt im Protokoll, beim nächsten Löschen wird es erneut versucht |

Falsche PIN: Es kommt „Falsche PIN. Es wurde nichts geloescht.“ Starte dann neu ab E1.

## Teil F – Vorführung (z. B. in der Verteidigung)

Vorbereitung (einmalig):

F1. Öffne eine **Kopie** des Projekts, nie das echte Zentralmodell. Hake beim Öffnen „Vom Zentralmodell lösen“ an.
F2. Lege eine Bauteilliste an mit den Spalten Modell, GERÄTEBEZEICHNUNG und `LV_Nummer`. Darin sieht man die Werte sofort.
F3. Trage bei einem Bauteil von Hand eine falsche LV-Nummer ein. Das zeigt später „abweichend (nicht ueberschrieben)“ – und dass das Skript nichts überschreibt.
F4. Mach einmal den ganzen Ablauf durch (Testlauf, Zuweisen, Löschen) und speichere die Kopie danach im leeren Zustand.
F5. Nimm den Ablauf zusätzlich als Bildschirmvideo auf. Das ist deine Sicherheit, falls Revit am Tag selbst streikt.

Ablauf vor Publikum:

F6. Testlauf → Prüfliste zeigen.
F7. LV-Nummern zuweisen → Bauteilliste zeigen: Die Werte sind da, der von Hand eingetragene Wert ist unverändert.
F8. Löschen mit PIN → Bauteilliste zeigen: Die Werte sind wieder weg, der von Hand eingetragene Wert steht noch.
F9. Noch einmal zuweisen → dasselbe Ergebnis wie in F7.

Tipp **Dynamo Player** (Registerkarte „Verwalten“ → „Dynamo Player“): Dort sieht das Publikum keine Blöcke, nur das Skript und einen Abspielen-Knopf. Den Ordner mit `LV_Zuordnung_v3.dyn` wählst du dort über das Ordner-Symbol. Ob der Player bei jedem Klick auf „Abspielen“ neu rechnet, ohne dass du die Datei neu öffnest, muss in echtem Revit noch getestet werden. Probier das vor der Verteidigung aus.

## Wenn etwas nicht klappt

- **Nach „Ausführen“ passiert nichts / das Startfenster kommt nicht:** Dynamo rechnet einen Block nur neu, wenn sich ein Eingang geändert hat. Schließe die .dyn-Datei und öffne sie neu.
- **Löschen-Knopf ist grau (0):** Im Protokoll steht nichts. Entweder hat das Skript auf diesem Rechner für dieses Projekt noch nichts eingetragen, oder alles wurde schon gelöscht. Prüfe, ob der Projektname derselbe ist wie beim Zuweisen (eine umbenannte Kopie hat ein eigenes Protokoll).
- **„FEHLER: Datenbank-CSV nicht gefunden“:** Wähle die CSV in Block 1 neu aus.
- **Viele „kein Treffer“:** Öffne `1_Ergebnis_alle_Bauteile.csv` und schau, was in „Modell“ und „GERÄTEBEZEICHNUNG“ steht. Genau dieser Text (ohne Leerzeichen, Groß/Klein egal) muss in Spalte 1 der Datenbank stehen.
- **Umlaute in Excel kaputt:** Öffne die CSV über Excel → „Daten“ → „Aus Text/CSV“ und wähle „65001: Unicode (UTF-8)“.
