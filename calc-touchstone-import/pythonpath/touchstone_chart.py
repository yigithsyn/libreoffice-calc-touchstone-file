"""Create native Calc charts for imported Touchstone measurements."""

import uno


CHART_WIDTH, CHART_HEIGHT = 16000, 10000


def add_chart(document, sheet, header_row, row_count, column_count, titles):
    """Plot frequency against magnitude alongside the imported table."""
    charts = sheet.getCharts()
    sheets = document.getSheets()
    suffix = 1
    # Calc chart names must be unique across sheets, not just within this sheet.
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
