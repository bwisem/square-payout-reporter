# Square Payout Reporter

A comprehensive Python application for generating detailed payout reports from the Square API. This tool extracts payout data, processes transaction entries, and generates CSV reports with key financial metrics for single or multiple locations.

[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## Features

- **🔗 Complete API Integration**: Connects to Square API with proper authentication and error handling
- **📊 Comprehensive Data Processing**: Handles charges, refunds, fees, and other transaction types
- **📅 Flexible Date Ranges**: Generate reports for specific dates, previous day, or past N days
- **🏢 Multi-Location Support**: Process all locations or specific location IDs
- **📄 Multiple Output Formats**: CSV reports and detailed summary reports
- **⚡ Pagination Support**: Handles large datasets with automatic pagination
- **✅ Data Validation**: Built-in validation to ensure data accuracy
- **🖥️ Command-Line Interface**: Easy-to-use CLI with comprehensive options
- **🔧 Error Handling**: Comprehensive error logging and recovery options

## Installation

### Prerequisites
- Python 3.7 or higher
- Square API access token
- Valid Square location ID(s)

### Setup

1. **Clone or download the project**:
   ```bash
   git clone https://github.com/yourusername/square-payout-reporter.git
   cd square-payout-reporter
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify installation**:
   ```bash
   python main.py --help
   ```

## Configuration

### Square API Setup

1. **Get your Square API access token**:
   - Visit [Square Developer Dashboard](https://developer.squareup.com/)
   - Create an application or use an existing one
   - Copy your access token from the credentials page

2. **Find your location ID(s)**:
   - Use the Square Dashboard or API to find your location IDs
   - Location IDs typically look like: `L1234567890ABCDEF`

### Environment Variables (Optional)

Create a `.env` file in the project root:
```bash
SQUARE_ACCESS_TOKEN=your_access_token_here
SQUARE_ENVIRONMENT=production  # or sandbox
SQUARE_LOCATION_ID=your_location_id_here
```

## Usage

### Command Line Interface

#### Generate Report for All Locations (Recommended)
```bash
# Past 7 days for all locations
python main.py --token YOUR_ACCESS_TOKEN --all-locations --days 7

# Past 14 days for all locations
python main.py --token YOUR_ACCESS_TOKEN --all-locations --days 14

# Test with limited locations
python main.py --token YOUR_ACCESS_TOKEN --all-locations --days 7 --max-locations 5
```

#### Generate Report for Specific Locations
```bash
# Previous day for single location
python main.py --token YOUR_ACCESS_TOKEN --location YOUR_LOCATION_ID --previous-day

# Specific date range for single location
python main.py --token YOUR_ACCESS_TOKEN --location YOUR_LOCATION_ID \
  --begin-time "2024-12-08T00:00:00Z" --end-time "2024-12-08T23:59:59Z"

# Multiple locations with custom output
python main.py --token YOUR_ACCESS_TOKEN \
  --location YOUR_LOCATION_ID --location ANOTHER_LOCATION_ID \
  --previous-day --csv-output my_report.csv --summary-output my_summary.txt
```

#### Advanced Options
```bash
# Enable verbose logging
python main.py --token YOUR_ACCESS_TOKEN --all-locations --days 7 --verbose

# Continue processing despite errors
python main.py --token YOUR_ACCESS_TOKEN --all-locations --days 7 --ignore-errors

# View all available options
python main.py --help
```

### Programmatic Usage

```python
from main import SquarePayoutReporter

# Initialize reporter
reporter = SquarePayoutReporter(
    access_token="YOUR_ACCESS_TOKEN",
    environment="production"
)

# Generate report for all locations (past 7 days)
result = reporter.generate_all_locations_report(
    days=7,
    output_csv="all_locations_report.csv",
    output_summary="all_locations_summary.txt"
)

# Generate report for specific locations (previous day)
result = reporter.generate_previous_day_report(
    location_ids=["YOUR_LOCATION_ID"],
    output_csv="payout_report.csv",
    output_summary="payout_summary.txt"
)

if result['success']:
    print(f"✅ CSV Report: {result['csv_file']}")
    print(f"📋 Summary Report: {result['summary_file']}")
    print(f"💰 Total payouts processed: {result['payout_count']}")
else:
    print(f"❌ Report failed: {result['message']}")
```

## Output Format

### CSV Report Structure

The generated CSV report includes these columns:

| Column | Description | Source |
|--------|-------------|---------|
| `location_id` | Square location identifier | API location data |
| `location_name` | Human-readable location name | API location data |
| `payout_id` | Unique payout identifier | API payout data |
| `date` | Payout date (YYYY-MM-DD) | API payout data |
| `gross_sales` | Total sales before refunds ($) | `gross_amount_money` |
| `refunds` | Total refunds ($) | `gross_amount_money` for refunds |
| `net_sales` | Gross sales minus refunds ($) | Calculated |
| `total_collected` | Net amount collected ($) | `net_amount_money` |
| `fees` | Processing fees ($) | `fee_amount_money` |
| `deposit` | Final deposit amount ($) | Calculated |

### Example CSV Output
```csv
location_id,location_name,payout_id,date,gross_sales,refunds,net_sales,total_collected,fees,deposit
L123ABC,Main Street Store,po_abc123,2024-12-08,1250.75,25.50,1225.25,1198.50,26.75,1198.50
L123ABC,Main Street Store,po_def456,2024-12-09,980.25,0.00,980.25,958.75,21.50,958.75
```

### Summary Report

The text summary includes:
- **Processing Summary**: Successful/failed locations, total payouts
- **Location Breakdown**: Per-location totals and metrics
- **Financial Summary**: Grand totals across all locations and dates
- **Fee Analysis**: Average fee percentage and trends
- **Error Summary**: Any issues encountered during processing

### File Organization

All reports are saved to the `reports/` directory:
```
reports/
├── square_payout_report_20241209_143022.csv      # Main CSV data
├── square_payout_summary_20241209_143022.txt     # Human-readable summary
└── square_payout_errors_20241209_143022.csv      # Error log (if applicable)
```

## API Integration Details

### Authentication
- **Bearer Token**: Uses Square API access token for authentication
- **Environment Support**: Works with both production and sandbox environments
- **Connection Testing**: Automatic validation of API connectivity

### Data Processing
- **Amount Conversion**: Automatically converts from cents to dollars
- **Transaction Types**: Properly handles CHARGE, REFUND, FEE, and ADJUSTMENT entries
- **Pagination**: Efficiently processes large datasets (40 entries per page)
- **Date Handling**: Flexible parsing from various Square API date formats
- **Error Recovery**: Continues processing when possible, logs errors for review

### Rate Limiting
- **Built-in Delays**: Automatic delays between API requests
- **Retry Logic**: Intelligent retry for temporary failures
- **Progress Tracking**: Real-time progress updates for long-running operations

## Error Handling

### Error Types
- **Connection Errors**: Network or authentication issues
- **Location Errors**: Invalid or inaccessible locations
- **Processing Errors**: Data parsing or calculation issues
- **Validation Errors**: Inconsistent or unexpected data

### Error Recovery Options
```bash
# Continue processing despite errors (default: stop on critical errors)
python main.py --token YOUR_TOKEN --all-locations --days 7 --ignore-errors

# Enable detailed error logging
python main.py --token YOUR_TOKEN --all-locations --days 7 --verbose
```

### Error Reports
When errors occur, a detailed CSV error log is generated with:
- Error timestamp and type
- Location and payout information
- Detailed error messages
- Suggested resolution steps

## Project Structure

```
square-payout-reporter/
├── main.py                     # Main application with CLI
├── square_api_client.py        # Square API client class
├── payout_processor.py         # Data processing logic
├── report_generator.py         # CSV and summary report generation
├── error_logger.py             # Comprehensive error handling
├── example_usage.py            # Usage examples
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
├── reports/                    # Generated reports directory
│   ├── README.md              # Reports directory documentation
│   └── [generated files]      # Timestamped CSV and TXT files
└── README.md                  # This documentation
```

## Key Components

### SquareAPIClient
- Manages all Square API communication
- Handles authentication and rate limiting
- Provides methods for locations, payouts, and payout entries
- Includes connection testing and error recovery

### PayoutProcessor
- Processes raw payout entry data into structured metrics
- Calculates financial summaries and validates data consistency
- Handles different transaction types and edge cases
- Provides data validation and warning systems

### ReportGenerator
- Creates CSV reports with standardized column structure
- Generates human-readable summary reports
- Handles file output, formatting, and timestamping
- Supports both individual and aggregated reporting modes

### ErrorLogger
- Comprehensive error tracking and logging
- CSV-based error reports for easy analysis
- Console summaries for immediate feedback
- Categorized error types for targeted troubleshooting

## Troubleshooting

### Common Issues

#### 1. Authentication Errors
```
❌ Error: Unauthorized (401)
```
**Solutions**:
- Verify your access token is correct and active
- Check if you're using the right environment (production vs sandbox)
- Ensure the token has the necessary permissions (PAYMENTS_READ, MERCHANT_PROFILE_READ)

#### 2. No Data Found
```
⚠️  No payout data found for the specified criteria
```
**Solutions**:
- Verify the location ID is correct and active
- Check the date range - payouts may not exist for all dates
- Ensure the location had transactions during the specified period
- Try expanding the date range or using `--all-locations`

#### 3. Rate Limiting
```
❌ Error: Rate limit exceeded (429)
```
**Solutions**:
- Wait a few minutes before retrying
- The application includes automatic delays, but heavy usage may still hit limits
- Consider processing fewer locations at once using `--max-locations`

#### 4. Processing Errors
```
⚠️  Error processing location: [details]
```
**Solutions**:
- Use `--ignore-errors` to continue processing other locations
- Check the error report CSV for detailed information
- Use `--verbose` for additional debugging information

### Debugging Commands

```bash
# Test connection only
python -c "from square_api_client import SquareAPIClient; print('✅ Connected' if SquareAPIClient('YOUR_TOKEN').test_connection() else '❌ Failed')"

# Verbose logging for detailed troubleshooting
python main.py --token YOUR_TOKEN --location YOUR_LOCATION_ID --previous-day --verbose

# Process with error tolerance
python main.py --token YOUR_TOKEN --all-locations --days 7 --ignore-errors --verbose
```

## Contributing

### Development Setup
1. Fork the repository
2. Create a virtual environment: `python -m venv venv`
3. Activate it: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
4. Install dependencies: `pip install -r requirements.txt`
5. Run tests: `python -m pytest` (if test suite is available)

### Code Style
- Follow PEP 8 Python style guidelines
- Use meaningful variable and function names
- Include docstrings for all public methods
- Add type hints where appropriate

### Submitting Changes
1. Create a feature branch: `git checkout -b feature-name`
2. Make your changes and test thoroughly
3. Update documentation as needed
4. Submit a pull request with a clear description

## Security Notes

### Data Protection
- **No Sensitive Data**: This repository contains no access tokens, location IDs, or business data
- **Local Processing**: All data processing occurs locally on your machine
- **Secure Storage**: Generated reports are stored locally in the `reports/` directory
- **API Security**: Uses secure HTTPS connections to Square API endpoints

### Best Practices
- Store access tokens securely (environment variables, secure credential management)
- Regularly rotate API access tokens
- Review generated reports before sharing
- Use sandbox environment for testing

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

### Documentation
- **Square API Docs**: [https://developer.squareup.com/docs](https://developer.squareup.com/docs)
- **Square API Reference**: [https://developer.squareup.com/reference/square](https://developer.squareup.com/reference/square)

### Issues and Questions
For issues related to:
- **Square API**: Check Square's official documentation and support channels
- **This Application**: Create an issue in this repository with:
  - Error messages and logs
  - Steps to reproduce the issue
  - Your environment details (Python version, OS)
  - Sample command (with sensitive data removed)

### Feature Requests
We welcome feature requests! Please create an issue describing:
- The desired functionality
- Use case and business value
- Suggested implementation approach

---

**Note**: This tool is provided as-is for Square API integration purposes. Always verify the accuracy of generated reports against your Square Dashboard before making business decisions.
