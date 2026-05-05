# LCMS — Leaving Certificate Management System

A desktop application built with Python and Tkinter for managing and generating School Leaving Certificates.

## Features

- Add, save, and search student records
- Auto-generate LC numbers (format: `LC-YYYY-XXXX`)
- Auto-fill Date of Birth in words
- Generate official-format PDF certificates (matching Pioneer School format)
- Offline — uses SQLite database, no internet required

## Requirements

```
Python 3.10+
reportlab
```

## Installation

```bash
pip install reportlab
```

## Run

```bash
python main.py
```

## Project Structure

```
LCMS/
├── main.py              # Entry point
├── database.py          # SQLite database layer
├── pdf_generator.py     # PDF generation (ReportLab)
├── date_utils.py        # Date → words conversion
├── check_db.py          # Database diagnostic tool
├── templates/
│   └── lc_template.html # HTML template (for weasyprint)
├── generated/           # Generated PDF certificates
└── ui/
    ├── student_form.py  # Main form UI
    └── search_window.py # Search window UI
```

## Usage

1. Fill in student details in the form
2. Click **Save Record** to store in database
3. Click **Generate LC** to create the PDF certificate
4. Click **Search Record** to find and reprint existing records

## PDF Format

Matches the official Pioneer Semi English Medium School leaving certificate format:
- Letterhead space at top (for pre-printed letterhead paper)
- General Reg.No. with LC number
- Student ID / PEN No. / UID character boxes
- All standard fields with underlines
- Signature section
- Legal notice

## License

MIT
