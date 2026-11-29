# Product and memory PDF

This produces the three-page independent review credited to DevChiniwala. It uses
only the published sanitized audit, with its findings frozen to the recorded source
commit. It performs no vendor requests or authenticated browser actions.

Editable content: `docs/reports/elip_memory_review.json`.
Output: `output/pdf/Elip_AI_Product_and_Memory_Review.pdf` and its verification JSON.
The report distinguishes observed boundaries, unknown internals and original design.

Use an isolated Python 3.12+ environment, separate from application dependencies:

```powershell
. D:\OpenSource\Enter-OpenSource.ps1
Set-Location D:\OpenSource\repositories\elip-intelligence-lab
uv venv D:\OpenSource\reviews\elip-report-tools\.venv --python .venv\Scripts\python.exe
uv pip install --python D:\OpenSource\reviews\elip-report-tools\.venv\Scripts\python.exe -r scripts\reports\requirements.txt
D:\OpenSource\reviews\elip-report-tools\.venv\Scripts\python.exe scripts\reports\build_product_memory_report.py
D:\OpenSource\reviews\elip-report-tools\.venv\Scripts\python.exe scripts\reports\build_product_memory_report.py --check
```

Windows uses installed Segoe UI fonts, embedded in the PDF; no font files are copied
into this repository. On Linux set `REPORT_FONT_DIR` to a directory containing the
four standard DejaVu Sans TTF faces. Different fonts can alter line wrapping; review
the output again. PDF metadata uses the review's as-of date for reproducibility.

Render with Poppler and inspect every page before delivery:

```powershell
New-Item -ItemType Directory -Path tmp\pdfs -Force | Out-Null
wsl -d Ubuntu-24.04 --exec pdftoppm -r 140 -png /mnt/d/OpenSource/repositories/elip-intelligence-lab/output/pdf/Elip_AI_Product_and_Memory_Review.pdf /mnt/d/OpenSource/repositories/elip-intelligence-lab/tmp/pdfs/elip-memory-review
wsl -d Ubuntu-24.04 --exec pdfinfo /mnt/d/OpenSource/repositories/elip-intelligence-lab/output/pdf/Elip_AI_Product_and_Memory_Review.pdf
```

The automated checks verify page count, source facts/hashes, screenshot provenance,
searchable text, embedded fonts, citation targets, metadata and layout bounds for
flowed text. They do not prove prose accuracy or visual quality. The author must
also review all substantive statements against the sources, inspect all rendered
pages for clipping/overlap, and inspect screenshots for unintended disclosure.
