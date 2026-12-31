# LibreOffice Calc Touchstone File Importer

## General Information

- Extension is constructed with Python UNO (Universal Network Objects) for integration with LibreOffice.
- Use LibreOffice embedded Python interpreter for implementing the import and visualization functionalities. Request from user if any external libraries are needed. Also generate requirements file.
- Ensure compatibility with LibreOffice Calc versions available at the time of implementation.
- Handle errors gracefully and provide meaningful feedback to the user in case of issues during import or visualization.

## Properties

- See *test/sample.md*
- Lines starting with *!* and *#* will be comment lines. Those informative lines will be also stored.
- Data columns usually separated with spaces. First column is usually *frequency* unit.
- While importing data, a window will appear allowing the user to select the Touchstone file then again in window user examines the file content before confirming the import. Also user can change delimiter and columns mapping if necessary. Additionally within this window, user can apply normalization by built-in calc functions.
- Normalization can be arbitrary and may applied preferred column. For example while importing user may divide first column values to 1E9 by entering =A1/1E9.
- After confirming the import, the data will be inserted into the Calc sheet according to the specified mapping and any applied normalization.

### Line Chart Generation

- After importing, immediately generate a line graph and attach it right after the last column of the imported data.
- x-axis will placed always at the bottom of the chart.
- Chart title and axis labels can be customized inside import dialog. Default values are S-Parameter(Title), Frequency (x-axis), Magnitude (y-axis).

### Toolbar Integration

- This extension will be available as a toolbar group. First, button will be for current .s1p file. In future, additional buttons may be added for other Touchstone file types or common actions related to importing and visualizing the data.

### i8n (Internationalization)

- Ensure that the extension supports multiple languages and regional settings.
- All user-facing messages, labels, and prompts should be translatable.
- Consider locale-specific formatting for numbers, dates, and other data representations.
- By default extension match Libreoffice Calc locale settings for language and regional formats.
- At first include English and Turkish translations.

## Documentation

- Public documentation is placed under the `docs` directory in the project root.
- It is in HTML format ready for GitHub Pages or any other static site hosting.
- It is a single-page HTML document that provides visually simple aesthetic guidance on using the extension and its features.
- Also some screenshots and examples are included to illustrate the usage and features of the extension.

## Coding Strategy

- Extension should be modular and maintainable, separating concerns such as file import, data processing, and chart generation.
- Follow Python best practices and LibreOffice UNO API conventions.
- Ensure that the code is well-documented and includes meaningful comments for maintainability.
- Implement error handling and validation at each stage of the import and visualization process.

## Fixes

- Remove legend in the generated line chart by default. [DONE]
