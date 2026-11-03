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

## Teil C – Prüfliste ansehen

23. Öffne auf dem Desktop den neuen Ordner `LV_Zuordnung_v3_…`.
24. Doppelklicke auf `2_Pruefliste.csv`.
25. Lies in jeder Zeile die Spalten „Status“ und „Hinweis“.
26. Korrigiere, was nötig ist (siehe Tabelle „Bedeutung der Status“ oben).
27. Hast du die Datenbank geändert: Speichere sie als CSV.

## Teil D – Echter Lauf (schreibt ins Modell)

28. Wechsle zurück zu Dynamo.
29. Stelle im Block „2 Testlauf“ **False** ein.
30. Klicke auf „Ausführen“.
31. Hake im Fenster dieselben Kategorien an.
32. Prüfe, dass der Fenstertitel „SCHREIBEN“ zeigt.
33. Klicke auf „OK“.
34. Warte, bis im Block „Ergebnis“ Text erscheint.
35. Lies die erste Zeile. Dort muss „es wurde geschrieben“ stehen.
36. Wähle in Revit ein Bauteil aus der Ergebnisliste aus.
37. Prüfe in den Eigenschaften, dass `LV_Nummer` gefüllt ist.
38. Gefällt dir das Ergebnis nicht: Drücke in Revit **Strg + Z**. Das macht den ganzen Lauf auf einmal rückgängig.
39. Gefällt es dir: Speichere das Revit-Projekt.

## Wenn etwas nicht klappt

- **Nach „Ausführen“ passiert nichts:** Dynamo rechnet einen Block nur neu, wenn sich ein Eingang geändert hat. Schließe die .dyn-Datei und öffne sie neu. Oder stelle den Schalter „2 Testlauf“ einmal um und wieder zurück.
- **„FEHLER: Datenbank-CSV nicht gefunden“:** Wähle die CSV in Block 1 neu aus.
- **Viele „kein Treffer“:** Öffne `1_Ergebnis_alle_Bauteile.csv` und schau, was in „Modell“ und „GERÄTEBEZEICHNUNG“ steht. Genau dieser Text (ohne Leerzeichen, Groß/Klein egal) muss in Spalte 1 der Datenbank stehen.
- **Umlaute in Excel kaputt:** Öffne die CSV über Excel → „Daten“ → „Aus Text/CSV“ und wähle „65001: Unicode (UTF-8)“.
