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
        def __init__(self, dialog, titles):
            self.dialog = dialog
            self.getControl = dialog.getControl
            self.dispose = dialog.dispose
            self.accepted = False
            self.titles = titles

        def execute(self):
            if self.accepted:
                return 0  # Cancel after a rejected import instead of retrying forever.
            self.accepted = True
            self.getControl("frequency_formula").setText("=A1/1E9")
            self.getControl("magnitude_formula").setText("=10^(B1/20)")
            if self.titles is not None:
                for name, value in self.titles.items():
                    self.getControl(name).setText(value)
            return 1

    ui_locale = module.Importer(context).locale()
    print("UI locale:", ui_locale)

    class TriggerTest(module.Importer):
        titles = None

        def locale(self):
            return "en-US"

        def pick_file(self):
            return str(sample)

        def create_preview_dialog(self, path, text):
            return AcceptedDialog(super().create_preview_dialog(path, text), self.titles)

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
    assert not embedded.HasLegend
    assert embedded.getTitle().String == "S-Parameter"
    assert embedded.getDiagram().HasXAxisTitle and embedded.getDiagram().getXAxisTitle().String == "Frequency"
    assert embedded.getDiagram().HasYAxisTitle and embedded.getDiagram().getYAxisTitle().String == "Magnitude"
    x_axis = embedded.getDiagram().getXAxis()
    assert x_axis.CrossoverPosition.value == "START", "x-axis is not at the bottom"
    assert x_axis.LabelPosition.value == "OUTSIDE_START"
    shape = sheet.DrawPage.getByIndex(0)
    assert abs(shape.Position.X - sheet.getCellByPosition(3, 5).Position.X) < 100
    print("UNO import OK: 3001 rows and line chart")

    class CustomChartTest(TriggerTest):
        titles = {"chart_title": "Reflection", "x_axis_title": "Frequency (GHz)",
                  "y_axis_title": "Magnitude (linear)"}

    CustomChartTest(context).trigger("import_s1p")
    assert charts.getCount() == 2
    custom = charts.getByName("S1PChart2").getEmbeddedObject()
    assert not custom.HasLegend
    assert custom.getTitle().String == "Reflection"
    assert custom.getDiagram().getXAxisTitle().String == "Frequency (GHz)"
    assert custom.getDiagram().getYAxisTitle().String == "Magnitude (linear)"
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
    assert newest.getTitle().String == "S-Parametresi"
    assert newest.getDiagram().getXAxisTitle().String == "Frekans"
    assert newest.getDiagram().getYAxisTitle().String == "Genlik"
    assert not newest.HasLegend
    print("UNO Turkish import OK")

    class Sample2Dialog(AcceptedDialog):
        def execute(self):
            if self.accepted:
                return 0
            self.accepted = True
            return 1

    class Sample2Test(TriggerTest):
        def pick_file(self):
            return str(sample.with_name("sample2.s1p"))

        def create_preview_dialog(self, path, text):
            dialog = module.Importer.create_preview_dialog(self, path, text)
            return Sample2Dialog(dialog, None)

    sample2_document = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
    try:
        sample2_document.CurrentController.Frame.activate()
        messages.clear()
        Sample2Test(context).trigger("import_s1p")
        assert messages == [("INFOBOX", "Imported 1601 data rows.")], messages
        sample2_sheet = sample2_document.CurrentController.ActiveSheet
        sample2_charts = sample2_sheet.getCharts()
        assert sample2_charts.getCount() == 1
        sample2_range = sample2_charts.getByIndex(0).getRanges()[0]
        assert (sample2_range.StartRow, sample2_range.EndRow, sample2_range.EndColumn) == (5, 1606, 1)
        assert sample2_sheet.getCellByPosition(0, 6).Value == 2000000000
        assert sample2_sheet.getCellByPosition(0, 1606).Value == 18000000000
        sample2_document.Sheets.insertNewByName("Second", 1)
        second_sheet = sample2_document.Sheets.getByName("Second")
        sample2_document.CurrentController.setActiveSheet(second_sheet)
        messages.clear()
        Sample2Test(context).trigger("import_s1p")
        assert messages == [("INFOBOX", "Imported 1601 data rows.")], messages
        assert second_sheet.getCharts().getCount() == 1
        assert sample2_sheet.getCharts().getCount() == 1
        assert sample2_sheet.getCharts().hasByName("S1PChart1")
        assert second_sheet.getCharts().hasByName("S1PChart2")
        print("UNO sample2 import and chart OK")
    finally:
        sample2_document.close(True)

    class ChartFailureTest(TriggerTest):
        def add_chart(self, document, sheet, header_row, row_count, column_count, titles):
            raise RuntimeError()

    document.CurrentController.Frame.activate()
    messages.clear()
    ChartFailureTest(context).trigger("import_s1p")
    assert len(messages) == 1 and messages[0][0] == "ERRORBOX", messages
    assert "Import failed: RuntimeError" in messages[0][1], messages
    assert "integration_uno.py:" in messages[0][1] and "(add_chart)" in messages[0][1], messages
    print("UNO empty error includes exception type and location")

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
