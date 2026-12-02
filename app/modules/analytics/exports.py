
import csv
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


def build_export_file(
    title: str,
    headers: list[str],
    rows: list[list[Any]],
    file_format: str,
) -> tuple[bytes, str, str]:

    output = BytesIO()

    if file_format == "csv":
        text_output = BytesIO()

        import io

        csv_text = io.StringIO()
        writer = csv.writer(csv_text)

        writer.writerow(headers)
        writer.writerows(rows)

        output.write(csv_text.getvalue().encode("utf-8-sig"))

        media_type = "text/csv"
        filename = f"{title}.csv"

    elif file_format == "xlsx":
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = title[:31]

        worksheet.append(headers)

        for row in rows:
            worksheet.append(row)

        header_fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )

        for cell in worksheet[1]:
            cell.font = Font(
                bold=True,
                color="FFFFFF",
            )
            cell.fill = header_fill
            cell.alignment = Alignment(
                horizontal="center",
            )

        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        for column in worksheet.columns:
            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )
            column_letter = column[0].column_letter
            worksheet.column_dimensions[column_letter].width = min(
                max(max_length + 2, 12),
                35,
            )

        workbook.save(output)

        media_type = (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
        filename = f"{title}.xlsx"

    else:
        raise ValueError("Unsupported export format")

    return output.getvalue(), media_type, filename
