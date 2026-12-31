# LibreOffice Calc Touchstone File Importer

Phase 1 imports `.s1p` Touchstone files into the active Calc sheet. It stores the
`!` and `#` lines, previews the file, lets you set the delimiter and column
mapping, optionally normalizes columns with Calc formulas, and adds a native line
chart.

The user guide is [docs/index.html](docs/index.html). To publish it with GitHub
Pages, choose `Settings > Pages > Deploy from a branch`, then your branch and the
`/docs` folder.

The import dialog lets you customize the chart title and axis labels. Their
English defaults are **S-Parameter**, **Frequency**, and **Magnitude**;
defaults follow the interface language. The chart has no legend by default.
Imports can be repeated on the same sheet or on different sheets.

## Features

### Normalization

Each column (Frequency, Magnitude, Phase) has an optional formula box. `A1`, `B1`,
`C1` mean columns 1, 2, 3 **of the file** on the current row. Calc evaluates the
formula for every data row and the sheet receives the resulting values.

| Formula         | Effect                                |
| --------------- | ------------------------------------- |
| `=A1/1E9`     | Hz to GHz                             |
| `=10^(B1/20)` | dB to linear magnitude                |
| `=B1-$B$1`    | Magnitude relative to the first point |

Type formulas as you would in a Calc cell, including your locale's decimal and
argument separators and function names (for example, Turkish Calc uses `MAK`
for `MAX`). An empty box keeps the file values.

### Chart Customization

The import dialog allows you to set the chart title and axis labels. English defaults are **S-Parameter**, **Frequency**, and **Magnitude**. The chart has no legend by default.

### Internationalization

The extension follows the LibreOffice user interface language
(`Tools > Options > Languages and Locales > General`). English and Turkish are
included; other languages fall back to English. Imported values are stored as
numbers, so Calc displays them with your regional settings. Data files always use `.` as the decimal mark, as in the Touchstone format.

To add a language, add its texts to
`calc-touchstone-import/pythonpath/touchstone_i18n.py`, and its titles to
`Addons.xcu`, `CalcWindowState.xcu` and `description.xml`.

## Layout

| Path                                   | Content                                                    |
| -------------------------------------- | ---------------------------------------------------------- |
| `calc-touchstone-import/`            | Extension sources (Python UNO component)                   |
| `calc-touchstone-import/pythonpath/` | Modules imported by the component                          |
| `test/`                              | Parser tests, LibreOffice integration test and sample file |
| `build.ps1`                          | Builds `dist/calc-touchstone-import.oxt`                 |
| `docs/`                              | User guide for GitHub Pages                                |

The UNO component handles the import dialog and worksheet updates; the parser,
chart generation, and translations live in separate modules under `pythonpath`.
Invalid input is reported in the import dialog, while unexpected import or chart
errors include the exception type and location.

No third-party Python packages are required.

## Build

```powershell
.\build.ps1 -Force
```

## Install

1. If `Touchstone File Importer for Calc` (an earlier build) is installed, remove
   it in `Tools > Extension Manager`.
2. Click `Add` and select `dist\calc-touchstone-import.oxt`.
3. Close every LibreOffice window, including the Quickstarter, then reopen Calc.

The **Touchstone** toolbar with the **Import S1P** button appears in spreadsheets.
If it is hidden, enable it in `View > Toolbars > Touchstone`.

## Test

Parser tests:

```powershell
python -m unittest discover -s test -p "test_*.py"
```

The integration test needs the built extension installed in a separate, temporary
LibreOffice profile:

```powershell
$lo = "C:\Program Files\LibreOffice\program"
$testProfile = "-env:UserInstallation=" + ([uri]"$env:TEMP\touchstone-test-profile").AbsoluteUri

& "$lo\unopkg.com" add --suppress-license $testProfile "$PWD\dist\calc-touchstone-import.oxt"
& "$lo\soffice.exe" $testProfile --headless --norestore "--accept=pipe,name=touchstone_test;urp;"
Start-Sleep 10
& "$lo\python.exe" test\integration_uno.py
```

Stop the headless LibreOffice process and delete the temporary profile afterwards.
