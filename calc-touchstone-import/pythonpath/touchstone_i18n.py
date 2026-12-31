"""User-facing texts. To add a language, add a dictionary with the same keys to MESSAGES."""

DEFAULT_LANGUAGE = "en"

MESSAGES = {
    "en": {
        "title": "Touchstone Import",
        "dialog_title": "Import Touchstone S1P",
        "picker_title": "Select a Touchstone S1P file",
        "picker_s1p": "Touchstone S1P (*.s1p)",
        "picker_all": "All files",
        "file_content": "File content",
        "delimiter": "Delimiter:",
        "formula_hint": "Optional Calc formula per column. A1, B1, C1 are the file's columns "
                        "1, 2, 3 on the current row. Examples: =A1/1E9 or =10^(B1/20)",
        "file_column": "File column",
        "formula": "Formula",
        "frequency": "Frequency",
        "magnitude": "Magnitude",
        "phase": "Phase",
        "cancel": "Cancel",
        "import": "Import",
        "chart_title_label": "Chart title",
        "x_axis_title_label": "X-axis label",
        "y_axis_title_label": "Y-axis label",
        "chart_title": "S-Parameter",
        "open_spreadsheet": "Please open a Calc spreadsheet first.",
        "imported": "Imported {count} data rows.",
        "failed": "Import failed: {error}\nLocation: {location}",
        "formula_no_equals": "The {column} formula must start with '='.",
        "formula_missing_column": "The {column} formula refers to a column that is not in the "
                                  "file. The file has {count} columns.",
        "formula_not_number": "The {column} formula '{formula}' does not give a number on "
                              "data row {row}.",
        "column_range": "The {column} column must be between 1 and {count}.",
        "parse_columns": "Line {line} does not contain at least two data columns.",
        "parse_number": "Line {line} contains a non-numeric value.",
        "parse_empty": "The file contains no numeric data rows.",
        "parse_uneven": "All data rows must have the same number of columns.",
    },
    "tr": {
        "title": "Touchstone İçe Aktarma",
        "dialog_title": "Touchstone S1P İçe Aktar",
        "picker_title": "Bir Touchstone S1P dosyası seçin",
        "picker_s1p": "Touchstone S1P (*.s1p)",
        "picker_all": "Tüm dosyalar",
        "file_content": "Dosya içeriği",
        "delimiter": "Ayraç:",
        "formula_hint": "Her sütun için isteğe bağlı Calc formülü. A1, B1, C1 dosyanın geçerli "
                        "satırdaki 1, 2, 3. sütunlarıdır. Örnek: =A1/1E9 veya =10^(B1/20)",
        "file_column": "Dosya sütunu",
        "formula": "Formül",
        "frequency": "Frekans",
        "magnitude": "Genlik",
        "phase": "Faz",
        "cancel": "İptal",
        "import": "İçe Aktar",
        "chart_title_label": "Grafik başlığı",
        "x_axis_title_label": "X ekseni etiketi",
        "y_axis_title_label": "Y ekseni etiketi",
        "chart_title": "S-Parametresi",
        "open_spreadsheet": "Lütfen önce bir Calc çalışma sayfası açın.",
        "imported": "{count} veri satırı içe aktarıldı.",
        "failed": "İçe aktarma başarısız: {error}\nKonum: {location}",
        "formula_no_equals": "{column} formülü '=' ile başlamalıdır.",
        "formula_missing_column": "{column} formülü dosyada olmayan bir sütuna başvuruyor. "
                                  "Dosyadaki sütun sayısı: {count}.",
        "formula_not_number": "{column} formülü '{formula}', {row}. veri satırında sayı "
                              "üretmiyor.",
        "column_range": "{column} sütunu 1 ile {count} arasında olmalıdır.",
        "parse_columns": "{line}. satırda en az iki veri sütunu yok.",
        "parse_number": "{line}. satırda sayısal olmayan bir değer var.",
        "parse_empty": "Dosyada sayısal veri satırı yok.",
        "parse_uneven": "Tüm veri satırlarında aynı sayıda sütun olmalıdır.",
    },
}


def translate(locale, key, **values):
    """Return the text for a locale such as "tr" or "en-US", falling back to English."""
    language = locale.replace("_", "-").split("-")[0].lower()
    return MESSAGES.get(language, MESSAGES[DEFAULT_LANGUAGE])[key].format(**values)
