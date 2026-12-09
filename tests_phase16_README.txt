PHASE 16 TESTS
Run: python python_engine/phase16_engine.py --file sample.csv --out-dir storage/phase16/test --title "Sample report"
Expected: summary.json, executive_report.pdf, executive_report.docx, executive_report.xlsx.
Run PHP lint on phase16.php and phase16_download.php. Test downloads only while authenticated. Verify other users cannot download a report by changing session/account.
