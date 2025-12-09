# Reports Directory

This directory contains generated payout reports from the Square Payout Reporter application.

## Generated Files

When you run the application, it will automatically create files in this directory:

### CSV Reports
- **Filename Format**: `square_payout_report_YYYYMMDD_HHMMSS.csv`
- **Content**: Detailed payout data with columns for location, date, sales, refunds, fees, and deposits
- **Example**: `square_payout_report_20241209_143022.csv`

### Summary Reports
- **Filename Format**: `square_payout_summary_YYYYMMDD_HHMMSS.txt`
- **Content**: Human-readable summary with totals, breakdowns, and analysis
- **Example**: `square_payout_summary_20241209_143022.txt`

### Error Reports (if applicable)
- **Filename Format**: `square_payout_errors_YYYYMMDD_HHMMSS.csv`
- **Content**: Detailed error logs for troubleshooting API or processing issues

## File Management

- Files are automatically timestamped to prevent overwrites
- The directory is automatically created if it doesn't exist
- Generated files are ignored by Git (see `.gitignore`)
- You can safely delete old reports to manage disk space

## Sample Output Structure

```
reports/
├── square_payout_report_20241209_143022.csv
├── square_payout_summary_20241209_143022.txt
└── square_payout_errors_20241209_143022.csv (if errors occurred)
```

## Usage Notes

- Reports are generated each time you run the application
- Use custom output paths with `--csv-output` and `--summary-output` flags if needed
- Check the summary report first for a quick overview before diving into the CSV data
