import os
import traceback

import uno
import unohelper
from com.sun.star.task import XJobExecutor

from touchstone_i18n import DEFAULT_LANGUAGE, translate
from touchstone_parser import TouchstoneParseError, parse_touchstone_text


SERVICE = "org.yigithsyn.calc.touchstone.Import"
CHART_WIDTH, CHART_HEIGHT = 16000, 10000
COLUMNS = ("frequency", "magnitude", "phase")
# Scratch sheet column where formulas are evaluated, far to the right of the file data.
FORMULA_COLUMN = 500


class Importer(unohelper.Base, XJobExecutor):
    def __init__(self, context):
        self.context = context

    def service(self, name):
        return self.context.ServiceManager.createInstanceWithContext(name, self.context)

    def locale(self):
        """The language of the LibreOffice user interface, for example "tr" or "en-US"."""
        try:
            path = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
            path.Name, path.Value = "nodepath", "/org.openoffice.Setup/L10N"
            settings = self.service(
                "com.sun.star.configuration.ConfigurationProvider"
            ).createInstanceWithArguments(
                "com.sun.star.configuration.ConfigurationAccess", (path,)
            )
            return settings.getByName("ooLocale") or DEFAULT_LANGUAGE
        except Exception:
            return DEFAULT_LANGUAGE

    def tr(self, key, **values):
        return translate(self.locale(), key, **values)

    def message(self, message, box_type="ERRORBOX"):
        desktop = self.service("com.sun.star.frame.Desktop")
        frame = desktop.getCurrentFrame()
        parent = frame.getContainerWindow() if frame else None
        toolkit = self.service("com.sun.star.awt.Toolkit")
        box = toolkit.createMessageBox(
            parent, uno.Enum("com.sun.star.awt.MessageBoxType", box_type), 1,
            self.tr("title"), message
        )
        box.execute()

    def pick_file(self):
        picker = self.service("com.sun.star.ui.dialogs.FilePicker")
        picker.initialize(
            (uno.getConstantByName("com.sun.star.ui.dialogs.TemplateDescription.FILEOPEN_SIMPLE"),)
        )
        picker.setTitle(self.tr("picker_title"))
        picker.appendFilter(self.tr("picker_s1p"), "*.s1p")
        picker.appendFilter(self.tr("picker_all"), "*.*")
        if not picker.execute():
            return None
        return uno.fileUrlToSystemPath(picker.getFiles()[0])

    def create_preview_dialog(self, path, text):
        model = self.service("com.sun.star.awt.UnoControlDialogModel")
        model.PositionX, model.PositionY = 100, 60
        model.Width, model.Height, model.Title = 300, 320, self.tr("dialog_title")

        def add(name, kind, x, y, width, height, **properties):
            control = model.createInstance("com.sun.star.awt.UnoControl{}Model".format(kind))
            control.PositionX, control.PositionY = x, y
            control.Width, control.Height = width, height
            for key, value in properties.items():
                setattr(control, key, value)
            model.insertByName(name, control)

        add("lbl_file", "FixedText", 8, 6, 284, 12, Label=path)
        add("lbl_preview", "FixedText", 8, 22, 284, 10, Label=self.tr("file_content"))
        add("preview", "Edit", 8, 34, 284, 96, ReadOnly=True, MultiLine=True,
            VScroll=True, HScroll=True, Text=text[:20000])
        add("lbl_delimiter", "FixedText", 8, 138, 60, 10, Label=self.tr("delimiter"))
        add("delimiter", "Edit", 72, 136, 50, 14, Text=" ")
        add("lbl_hint", "FixedText", 8, 154, 284, 22, MultiLine=True,
            Label=self.tr("formula_hint"))
        add("lbl_column", "FixedText", 62, 176, 48, 10, Label=self.tr("file_column"))
        add("lbl_formula", "FixedText", 112, 176, 180, 10, Label=self.tr("formula"))
        for position, name in enumerate(COLUMNS):
            y = 188 + 16 * position
            add("lbl_" + name, "FixedText", 8, y + 2, 50, 10, Label=self.tr(name))
            add(name, "NumericField", 62, y, 44, 14, Value=float(position + 1),
                ValueMin=1.0, ValueMax=100.0, DecimalAccuracy=0, Spin=True)
            add(name + "_formula", "Edit", 112, y, 180, 14)
        for position, (name, label, default) in enumerate((
            ("chart_title", "chart_title_label", "chart_title"),
            ("x_axis_title", "x_axis_title_label", "frequency"),
            ("y_axis_title", "y_axis_title_label", "magnitude"),
        )):
            y = 240 + 18 * position
            add("lbl_" + name, "FixedText", 8, y + 2, 100, 10, Label=self.tr(label))
            add(name, "Edit", 112, y, 180, 14, Text=self.tr(default))
        add("cancel", "Button", 164, 298, 60, 16, Label=self.tr("cancel"), PushButtonType=2)
        add("import", "Button", 232, 298, 60, 16, Label=self.tr("import"), PushButtonType=1,
            DefaultButton=True)

        dialog = self.service("com.sun.star.awt.UnoControlDialog")
        dialog.setModel(model)
        dialog.createPeer(self.service("com.sun.star.awt.Toolkit"), None)
        return dialog

    def evaluate_formulas(self, rows, formulas):
        """Let Calc apply each formula to every file row and return the results by column."""
        if not formulas:
            return {}
        for name, formula in formulas.items():
            if not formula.startswith("="):
                raise ValueError(self.tr("formula_no_equals", column=self.tr(name)))

        hidden = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
        hidden.Name, hidden.Value = "Hidden", True
        scratch = self.service("com.sun.star.frame.Desktop").loadComponentFromURL(
            "private:factory/scalc", "_blank", 0, (hidden,)
        )
        try:
            sheet = scratch.getSheets().getByIndex(0)
            column_count, last_row = len(rows[0]), len(rows) - 1
            sheet.getCellRangeByPosition(0, 0, column_count - 1, last_row).setDataArray(
                tuple(tuple(row) for row in rows)
            )

            ranges = {}
            for column, (name, formula) in enumerate(formulas.items(), FORMULA_COLUMN):
                first = sheet.getCellByPosition(column, 0)
                first.FormulaLocal = formula
                # The result includes the formula cell itself.
                for used in first.queryPrecedents(False).getRangeAddresses():
                    if used.StartColumn != column and used.EndColumn >= column_count:
                        raise ValueError(self.tr(
                            "formula_missing_column", column=self.tr(name), count=column_count
                        ))
                ranges[name] = sheet.getCellRangeByPosition(column, 0, column, last_row)
                if last_row:
                    ranges[name].fillAuto(
                        uno.Enum("com.sun.star.sheet.FillDirection", "TO_BOTTOM"), 1
                    )
            scratch.calculateAll()

            not_numbers = uno.getConstantByName(
                "com.sun.star.sheet.FormulaResult.STRING"
            ) | uno.getConstantByName("com.sun.star.sheet.FormulaResult.ERROR")
            results = {}
            for name, cells in ranges.items():
                invalid = cells.queryFormulaCells(not_numbers).getRangeAddresses()
                if invalid:
                    raise ValueError(self.tr(
                        "formula_not_number", column=self.tr(name), formula=formulas[name],
                        row=invalid[0].StartRow + 1,
                    ))
                results[name] = [row[0] for row in cells.getDataArray()]
            return results
        finally:
            scratch.close(True)

    def build_columns(self, rows, mapping, formulas):
        column_count = len(rows[0])
        formulas = {name: text.strip() for name, text in formulas.items() if text.strip()}
        selected = []
        for name in COLUMNS:
            in_file = 0 <= mapping[name] < column_count
            if not in_file and name not in formulas:
                if name == "phase":
                    continue
                raise ValueError(
                    self.tr("column_range", column=self.tr(name), count=column_count)
                )
            selected.append(name)
        results = self.evaluate_formulas(rows, formulas)
        return [
            (
                self.tr(name),
                results[name] if name in results else [row[mapping[name]] for row in rows],
            )
            for name in selected
        ]

    def write_to_sheet(self, sheet, comments, columns):
        cursor = sheet.createCursor()
        cursor.gotoEndOfUsedArea(False)
        used = cursor.getRangeAddress()
        is_empty = used.EndRow == 0 and used.EndColumn == 0 \
            and not sheet.getCellByPosition(0, 0).getFormula()
        start_row = 0 if is_empty else used.EndRow + 2

        for offset, line in enumerate(comments):
            sheet.getCellByPosition(0, start_row + offset).setString(line)

        header_row = start_row + len(comments)
        table = [tuple(title for title, _ in columns)]
        table.extend(zip(*(values for _, values in columns)))
        sheet.getCellRangeByPosition(
            0, header_row, len(columns) - 1, header_row + len(table) - 1
        ).setDataArray(tuple(table))
        return header_row

    def add_chart(self, document, sheet, header_row, row_count, column_count, titles):
        charts = sheet.getCharts()
        sheets = document.getSheets()
        suffix = 1
        while any(
            sheets.getByIndex(index).getCharts().hasByName("S1PChart{}".format(suffix))
            for index in range(sheets.getCount())
        ):
            suffix += 1
        name = "S1PChart{}".format(suffix)

        position = sheet.getCellByPosition(column_count, header_row).Position
        rectangle = uno.createUnoStruct("com.sun.star.awt.Rectangle")
        rectangle.X, rectangle.Y = position.X, position.Y
        rectangle.Width, rectangle.Height = CHART_WIDTH, CHART_HEIGHT
        data = sheet.getCellRangeByPosition(0, header_row, 1, header_row + row_count)
        charts.addNewByName(name, rectangle, (data.getRangeAddress(),), True, True)

        chart = charts.getByName(name).getEmbeddedObject()
        diagram = chart.createInstance("com.sun.star.chart.XYDiagram")
        chart.setDiagram(diagram)
        diagram.SymbolType = uno.getConstantByName("com.sun.star.chart.ChartSymbolType.NONE")
        diagram.Lines = True
        # By default the x-axis crosses at y=0, which is the top for negative dB values.
        x_axis = diagram.getXAxis()
        x_axis.CrossoverPosition = uno.Enum("com.sun.star.chart.ChartAxisPosition", "START")
        x_axis.LabelPosition = uno.Enum(
            "com.sun.star.chart.ChartAxisLabelPosition", "OUTSIDE_START"
        )
        chart.HasMainTitle = True
        chart.getTitle().String = titles["chart_title"]
        diagram.HasXAxisTitle = True
        diagram.getXAxisTitle().String = titles["x_axis_title"]
        diagram.HasYAxisTitle = True
        diagram.getYAxisTitle().String = titles["y_axis_title"]
        chart.HasLegend = False

    def import_text(self, document, text, delimiter, mapping, formulas, titles):
        parsed = parse_touchstone_text(text, delimiter if delimiter.strip(" ") else None)
        rows = parsed["rows"]
        sheet = document.getCurrentController().getActiveSheet()
        columns = self.build_columns(rows, mapping, formulas)
        header_row = self.write_to_sheet(sheet, parsed["comments"], columns)
        self.add_chart(document, sheet, header_row, len(rows), len(columns), titles)
        # An import appended below older data would otherwise stay off screen.
        controller = document.getCurrentController()
        controller.setFirstVisibleColumn(0)
        controller.setFirstVisibleRow(header_row - len(parsed["comments"]))
        return len(rows)

    def trigger(self, args):
        try:
            document = self.service("com.sun.star.frame.Desktop").getCurrentComponent()
            if document is None or not document.supportsService(
                "com.sun.star.sheet.SpreadsheetDocument"
            ):
                self.message(self.tr("open_spreadsheet"))
                return
            path = self.pick_file()
            if not path:
                return
            with open(path, "r", encoding="utf-8-sig", errors="replace") as source:
                text = source.read()

            dialog = self.create_preview_dialog(path, text)
            try:
                # Keep the dialog open after an error so the settings can be corrected.
                while dialog.execute() == 1:
                    mapping = {
                        name: int(dialog.getControl(name).getValue()) - 1 for name in COLUMNS
                    }
                    formulas = {
                        name: dialog.getControl(name + "_formula").getText() for name in COLUMNS
                    }
                    titles = {
                        name: dialog.getControl(name).getText()
                        for name in ("chart_title", "x_axis_title", "y_axis_title")
                    }
                    try:
                        count = self.import_text(
                            document,
                            text,
                            dialog.getControl("delimiter").getText(),
                            mapping,
                            formulas,
                            titles,
                        )
                    except TouchstoneParseError as exc:
                        self.message(self.tr(exc.key, **exc.values))
                        continue
                    except ValueError as exc:
                        self.message(str(exc))
                        continue
                    self.message(self.tr("imported", count=count), "INFOBOX")
                    break
            finally:
                dialog.dispose()
        except Exception as exc:
            frame = traceback.extract_tb(exc.__traceback__)[-1]
            location = "{}:{} ({})".format(os.path.basename(frame.filename), frame.lineno, frame.name)
            detail = "{}: {}".format(type(exc).__name__, exc) if str(exc) else type(exc).__name__
            self.message(self.tr("failed", error=detail, location=location))


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Importer, SERVICE, (SERVICE,))
