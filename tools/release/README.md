# Release tooling

Run from the Git root except where indicated. The integrated application does not import these scripts. Regenerate documents only in a separate working copy. Keep the original academic files as the published reference.

- From backend, run .\.venv312\Scripts\python.exe ../tools/release/catalog.py to extract gateway and core routes and ORM metadata without opening a local database.
- On a Windows workstation with Calibri, Python, Pillow and python-docx, run python tools/release/books.py to compile three manuscripts from docs, the catalogue and measured artifacts. Intermediate Word files and diagram assets go to ../release-work outside the repository.
- With Word desktop and pywin32, run python tools/release/render.py Complete_Project_Report Complete_Architecture_Handbook Friend_Document to update indexes, create the editable report and export all three PDFs. Pagination depends on installed fonts and Word version.
- With PyMuPDF and python-docx available, run python tools/release/check.py for layout diagnostics. Review the reported page, table, image and warning counts. Examine the rendered documents before submission.
- python tools/release/verify_index.py checks staged object bytes against the archived research manifests, lists size statistics and scans for common sensitive patterns. An optional argument names the directory of the protected original database backup for a read-only byte comparison. No backup belongs in this repository.

The release deliberately keeps the frozen raw data, including failed observations. The previously ignored Phase 8 checkpoints are tracked so a fresh clone has the complete Phase 17 freeze. The 125 catalogue entries include aliases and framework routes.
