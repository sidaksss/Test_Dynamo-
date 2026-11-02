# -*- coding: utf-8 -*-
"""Dynamo Python Script node (eigenstaendig, keine weiteren Nodes noetig):
exportiert alle Kombinationen aus GERAETEBEZEICHNUNG und Modell als CSV.

Ablauf:
  1. Sammelt alle Bauteile des Projekts, bei denen GERAETEBEZEICHNUNG oder
     Modell befuellt ist (Instanz- oder Typparameter).
  2. Fenster mit Haekchen-Liste: nur Kategorien, die solche Bauteile
     enthalten, werden angeboten.
  3. 'Speichern unter'-Dialog fuer die CSV-Datei.
  4. Schreibt jede Kombination (GERAETEBEZEICHNUNG, Modell) genau einmal,
     sortiert, Semikolon-getrennt, UTF-8 mit BOM (Umlaute in Excel korrekt).

Compatible with IronPython2 and CPython3 (no f-strings, no walrus)."""

import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitServices')
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
from RevitServices.Persistence import DocumentManager
from Autodesk.Revit.DB import FilteredElementCollector, ElementId
from System.Windows.Forms import (
	Form, CheckedListBox, Button, Label, DialogResult, SaveFileDialog,
	MessageBox, FormStartPosition, FormBorderStyle)
from System.Drawing import Size, Point
from System.IO import File
from System.Text import UTF8Encoding

doc = DocumentManager.Instance.CurrentDBDocument

# Beide Schreibweisen werden akzeptiert, je nachdem wie der Parameter angelegt ist.
GERAET_PARAMS = [u'GERÄTEBEZEICHNUNG', u'GERAETEBEZEICHNUNG']
MODELL_PARAMS = [u'Modell']
CSV_HEADER = [u'GERÄTEBEZEICHNUNG', u'Modell']


def param_value(param):
	if param is None or not param.HasValue:
		return u''
	val = param.AsString()
	if not val:
		val = param.AsValueString()
	return val.strip() if val else u''


def lookup_value(element, element_type, names):
	"""Instanzwert hat Vorrang, sonst Wert am Elementtyp."""
	for owner in (element, element_type):
		if owner is None:
			continue
		for name in names:
			val = param_value(owner.LookupParameter(name))
			if val:
				return val
	return u''


def get_type(element):
	type_id = element.GetTypeId()
	if type_id is None or type_id == ElementId.InvalidElementId:
		return None
	return doc.GetElement(type_id)


def csv_field(text):
	if any(c in text for c in (u';', u'"', u'\n', u'\r')):
		return u'"' + text.replace(u'"', u'""') + u'"'
	return text


def ask_categories(category_names, counts):
	form = Form()
	form.Text = u'Kategorien auswählen'
	form.ClientSize = Size(420, 470)
	form.StartPosition = FormStartPosition.CenterScreen
	form.FormBorderStyle = FormBorderStyle.FixedDialog
	form.MinimizeBox = False
	form.MaximizeBox = False
	form.TopMost = True

	label = Label()
	label.Text = u'Für welche Kategorien soll die CSV-Liste erstellt werden?'
	label.Location = Point(12, 12)
	label.Size = Size(396, 20)

	listbox = CheckedListBox()
	listbox.Location = Point(12, 38)
	listbox.Size = Size(396, 370)
	listbox.CheckOnClick = True
	for name in category_names:
		listbox.Items.Add(u'{0}  ({1} Bauteile)'.format(name, counts[name]))

	def select_all(sender, args):
		for i in range(listbox.Items.Count):
			listbox.SetItemChecked(i, True)

	btn_all = Button()
	btn_all.Text = u'Alle auswählen'
	btn_all.Location = Point(12, 425)
	btn_all.Size = Size(110, 30)
	btn_all.Click += select_all

	btn_ok = Button()
	btn_ok.Text = u'OK'
	btn_ok.DialogResult = DialogResult.OK
	btn_ok.Location = Point(232, 425)
	btn_ok.Size = Size(85, 30)

	btn_cancel = Button()
	btn_cancel.Text = u'Abbrechen'
	btn_cancel.DialogResult = DialogResult.Cancel
	btn_cancel.Location = Point(323, 425)
	btn_cancel.Size = Size(85, 30)

	for control in (label, listbox, btn_all, btn_ok, btn_cancel):
		form.Controls.Add(control)
	form.AcceptButton = btn_ok
	form.CancelButton = btn_cancel

	if form.ShowDialog() != DialogResult.OK:
		return None
	return [category_names[int(i)] for i in listbox.CheckedIndices]


def ask_save_path():
	dialog = SaveFileDialog()
	dialog.Title = u'CSV-Datei speichern'
	dialog.Filter = u'CSV-Datei (*.csv)|*.csv'
	dialog.FileName = u'Geraeteliste.csv'
	dialog.OverwritePrompt = True
	if dialog.ShowDialog() != DialogResult.OK:
		return None
	return dialog.FileName


# 1. Werte je Bauteil einsammeln, gruppiert nach Kategorie
combos_by_category = {}
counts = {}
type_cache = {}

for el in FilteredElementCollector(doc).WhereElementIsNotElementType():
	category = el.Category
	if category is None:
		continue

	type_id = el.GetTypeId()
	key = str(type_id)
	if key not in type_cache:
		type_cache[key] = get_type(el)
	el_type = type_cache[key]

	geraet = lookup_value(el, el_type, GERAET_PARAMS)
	modell = lookup_value(el, el_type, MODELL_PARAMS)
	if not geraet and not modell:
		continue

	name = category.Name
	combos_by_category.setdefault(name, set()).add((geraet, modell))
	counts[name] = counts.get(name, 0) + 1

category_names = sorted(combos_by_category.keys(), key=lambda n: n.lower())

if not category_names:
	MessageBox.Show(u'Im Projekt wurden keine Bauteile mit GERÄTEBEZEICHNUNG oder Modell gefunden.', u'Keine Daten')
	OUT = [u'Keine Bauteile mit GERÄTEBEZEICHNUNG oder Modell gefunden.', []]
else:
	selected = ask_categories(category_names, counts)
	if not selected:
		OUT = [u'Abgebrochen: keine Kategorie ausgewählt.', []]
	else:
		combos = set()
		for name in selected:
			combos.update(combos_by_category[name])
		rows = sorted(combos, key=lambda r: (r[0].lower(), r[1].lower()))

		path = ask_save_path()
		if not path:
			OUT = [u'Abgebrochen: kein Speicherort gewählt.', [list(r) for r in rows]]
		else:
			lines = [u';'.join(csv_field(v) for v in CSV_HEADER)]
			for geraet, modell in rows:
				lines.append(u';'.join([csv_field(geraet), csv_field(modell)]))
			File.WriteAllText(path, u'\r\n'.join(lines) + u'\r\n', UTF8Encoding(True))

			msg = u'CSV gespeichert: {0}\n{1} Zeilen (ohne Überschrift) aus {2} Kategorie(n).'.format(
				path, len(rows), len(selected))
			MessageBox.Show(msg, u'Export fertig')
			OUT = [msg, [list(r) for r in rows]]
