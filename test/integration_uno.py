"""Run with LibreOffice's Python against an isolated LibreOffice that has the extension installed.

soffice -env:UserInstallation=<temp profile> --headless --accept="pipe,name=touchstone_test;urp;"
"""
import importlib.util
import sys
from pathlib import Path

import uno

sample = Path(__file__).resolve().parent / "sample.s1p"
extension = sample.parents[1] / "calc-touchstone-import"
sys.path.append(str(extension / "pythonpath"))
spec = importlib.util.spec_from_file_location("touchstone_import", extension / "touchstone_import.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
local = uno.getComponentContext()
resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
context = resolver.resolve("uno:pipe,name=touchstone_test;urp;StarOffice.ComponentContext")
manager = context.ServiceManager

assert manager.createInstanceWithContext("org.yigithsyn.calc.touchstone.Import", context), \
    "Extension service is not registered"

desktop = manager.createInstanceWithContext("com.sun.star.frame.Desktop", context)
document = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
try:
    layout = document.CurrentController.Frame.LayoutManager
    toolbar = "private:resource/toolbar/addon_org.yigithsyn.calc.touchstone.toolbar"
    assert layout.getElement(toolbar) is not None, "Toolbar was not created"
    assert layout.getElement(toolbar).getRealInterface() is not None
    states = manager.createInstanceWithContext(
        "com.sun.star.ui.WindowStateConfiguration", context
    ).getByName("com.sun.star.sheet.SpreadsheetDocument")
    ui_name = {p.Name: p.Value for p in states.getByName(toolbar)}["UIName"]
    assert ui_name == "Touchstone", ui_name
    print("UNO toolbar OK")

    messages = []

    class AcceptedDialog:
        def __init__(self, dialog):
            self.dialog = dialog
            self.getControl = dialog.getControl
            self.dispose = dialog.dispose
            self.accepted = False

        def execute(self):
            if self.accepted:
                return 0  # Cancel after a rejected import instead of retrying forever.
            self.accepted = True
            self.getControl("frequency_formula").setText("=A1/1E9")
            self.getControl("magnitude_formula").setText("=10^(B1/20)")
            return 1

    ui_locale = module.Importer(context).locale()
    print("UI locale:", ui_locale)

    class TriggerTest(module.Importer):
        def locale(self):
            return "en-US"

        def pick_file(self):
            return str(sample)

        def create_preview_dialog(self, path, text):
            return AcceptedDialog(super().create_preview_dialog(path, text))

        def message(self, message, box_type="ERRORBOX"):
            messages.append((box_type, message))

    document.CurrentController.Frame.activate()
    TriggerTest(context).trigger("import_s1p")
    assert messages == [("INFOBOX", "Imported 3001 data rows.")], messages

    sheet = document.Sheets.getByIndex(0)
    assert sheet.getCellByPosition(0, 0).String.startswith("!Keysight")
    assert sheet.getCellByPosition(0, 4).String.startswith("# Hz")
    assert [sheet.getCellByPosition(c, 5).String for c in range(3)] == ["Frequency", "Magnitude", "Phase"]
    assert sheet.getCellByPosition(0, 6).Value == 0.5
    assert abs(sheet.getCellByPosition(0, 7).Value - 0.50616666666667) < 1e-12
    assert abs(sheet.getCellByPosition(1, 6).Value - 10 ** (-0.10939854 / 20)) < 1e-12
    assert sheet.getCellByPosition(2, 6).Value == -172.09897
    assert sheet.getCellByPosition(0, 3006).Value > 0 and not sheet.getCellByPosition(0, 3007).String

    charts = sheet.getCharts()
    assert charts.getCount() == 1
    chart = charts.getByIndex(0)
    ranges = chart.getRanges()
    assert (ranges[0].StartRow, ranges[0].EndRow, ranges[0].EndColumn) == (5, 3006, 1)
    embedded = chart.getEmbeddedObject()
    assert embedded.getDiagram().getDiagramType() == "com.sun.star.chart.XYDiagram"
    x_axis = embedded.getDiagram().getXAxis()
    assert x_axis.CrossoverPosition.value == "START", "x-axis is not at the bottom"
    assert x_axis.LabelPosition.value == "OUTSIDE_START"
    shape = sheet.DrawPage.getByIndex(0)
    assert abs(shape.Position.X - sheet.getCellByPosition(3, 5).Position.X) < 100
    print("UNO import OK: 3001 rows and line chart")

    TriggerTest(context).trigger("import_s1p")
    assert charts.getCount() == 2
    # The first block ends on row index 3006; the next one starts after a blank row.
    assert document.CurrentController.getFirstVisibleRow() == 3008, "New import is off screen"
    print("UNO second import is scrolled into view")

    class TurkishTest(TriggerTest):
        def locale(self):
            return "tr"

    messages.clear()
    TurkishTest(context).trigger("import_s1p")
    assert messages == [("INFOBOX", "3001 veri satırı içe aktarıldı.")], messages
    header_row = document.CurrentController.getFirstVisibleRow() + 5
    headers = [sheet.getCellByPosition(c, header_row).String for c in range(3)]
    assert headers == ["Frekans", "Genlik", "Faz"], headers
    newest = charts.getByName("S1PChart3").getEmbeddedObject()
    assert newest.getTitle().String == "S1P Ölçümü"
    print("UNO Turkish import OK")

    importer = module.Importer(context)
    rows = [[1.0, -3.0], [2.0, -5.0], [3.0, -4.0]]
    # References follow Calc rules: relative per row, "$" fixed, ranges allowed.
    results = importer.evaluate_formulas(rows, {"magnitude": "=B1-$B$1", "phase": "=A1*A$3"})
    assert results == {"magnitude": [0.0, -2.0, -1.0], "phase": [3.0, 6.0, 9.0]}, results
    for bad in ("A1/2", "=NOSUCHFUNCTION(A1)", "=A1/0", "=D1", '="text"', "=A1+"):
        try:
            importer.evaluate_formulas(rows, {"frequency": bad})
        except ValueError:
            continue
        raise AssertionError("Formula was accepted: " + bad)
    print("UNO formulas OK")
finally:
    document.close(True)
