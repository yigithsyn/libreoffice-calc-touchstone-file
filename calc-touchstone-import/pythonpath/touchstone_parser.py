from touchstone_i18n import DEFAULT_LANGUAGE, translate


class TouchstoneParseError(ValueError):
    def __init__(self, key, **values):
        super().__init__(translate(DEFAULT_LANGUAGE, key, **values))
        self.key, self.values = key, values


def parse_touchstone_text(text, delimiter=None):
    comments = []
    header = None
    data_lines = []

    for line_number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(("!", "#")):
            comments.append(raw_line.strip())
            if line.startswith("#") and header is None:
                header = line[1:].strip()
            continue

        if delimiter is None:
            fields = line.split()
        else:
            fields = [field.strip() for field in line.split(delimiter)]

        if len(fields) < 2:
            raise TouchstoneParseError("parse_columns", line=line_number)

        try:
            values = [float(field) for field in fields]
        except ValueError as exc:
            raise TouchstoneParseError("parse_number", line=line_number) from exc

        data_lines.append(values)

    if not data_lines:
        raise TouchstoneParseError("parse_empty")

    column_count = len(data_lines[0])
    if any(len(row) != column_count for row in data_lines):
        raise TouchstoneParseError("parse_uneven")

    return {
        "comments": comments,
        "header": header,
        "columns": column_count,
        "rows": data_lines,
    }
