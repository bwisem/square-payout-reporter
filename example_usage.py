#!/usr/bin/env python3
"""
Example usage of Square Payout Reporter
Demonstrates programmatic usage of the reporter
"""

from main import SquarePayoutReporter
from datetime import datetime, timedelta

def example_previous_day_report():
    """Example: Generate report for previous day"""
    print("Example 1: Previous Day Report")
    print("-" * 40)
    
    # Your Square API access token
    ACCESS_TOKEN = "YOUR_SQUARE_ACCESS_TOKEN"
    
    # Location ID to report on
    LOCATION_ID = "YOUR_LOCATION_ID"
    
    try:
        # Initialize reporter
        reporter = SquarePayoutReporter(ACCESS_TOKEN, environment="production")
        
        # Generate report for previous day
        result = reporter.generate_previous_day_report(
            location_ids=[LOCATION_ID],
            output_csv="example_previous_day.csv",
            output_summary="example_previous_day_summary.txt"
        )
        
        if result['success']:
            print(f"✅ Report generated successfully!")
            print(f"📊 CSV Report: {result['csv_file']}")
            print(f"📋 Summary Report: {result['summary_file']}")
            
            # Access the data programmatically
            aggregated_data = result['aggregated_data']
            location_names = result['location_names']
            
            print(f"\n📈 Data Summary:")
            for location_id, date_data in aggregated_data.items():
                location_name = location_names[location_id]
                print(f"Location: {location_name}")
                for date, metrics in date_data.items():
                    print(f"  {date}: ${metrics['gross_sales']:.2f} gross, ${metrics['deposit']:.2f} deposit")
        else:
            print(f"❌ Report failed: {result['message']}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def example_custom_date_range():
    """Example: Generate report for custom date range"""
    print("\n\nExample 2: Custom Date Range Report")
    print("-" * 40)
    
    ACCESS_TOKEN = "YOUR_SQUARE_ACCESS_TOKEN"
    LOCATION_ID = "YOUR_LOCATION_ID"
    
    try:
        reporter = SquarePayoutReporter(ACCESS_TOKEN, environment="production")
        
        # Generate report for specific date range (last 3 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=3)
        
        begin_time = start_date.strftime('%Y-%m-%dT00:00:00Z')
        end_time = end_date.strftime('%Y-%m-%dT23:59:59Z')
        
        print(f"Generating report from {begin_time} to {end_time}")
        
        result = reporter.generate_report(
            location_ids=[LOCATION_ID],
            begin_time=begin_time,
            end_time=end_time,
            output_csv="example_custom_range.csv",
            output_summary="example_custom_range_summary.txt"
        )
        
        if result['success']:
            print(f"✅ Custom range report generated!")
            print(f"📊 CSV Report: {result['csv_file']}")
        else:
            print(f"❌ Report failed: {result['message']}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def example_multiple_locations():
    """Example: Generate report for multiple locations"""
    print("\n\nExample 3: Multiple Locations Report")
    print("-" * 40)
    
    ACCESS_TOKEN = "YOUR_SQUARE_ACCESS_TOKEN"
    
    # Multiple location IDs (add your actual location IDs here)
    LOCATION_IDS = [
        "YOUR_LOCATION_ID",
        # "ANOTHER_LOCATION_ID",  # Add more as needed
    ]
    
    try:
        reporter = SquarePayoutReporter(ACCESS_TOKEN, environment="production")
        
        result = reporter.generate_previous_day_report(
            location_ids=LOCATION_IDS,
            output_csv="example_multiple_locations.csv",
            output_summary="example_multiple_locations_summary.txt"
        )
        
        if result['success']:
            print(f"✅ Multiple locations report generated!")
            print(f"📊 CSV Report: {result['csv_file']}")
            
            # Show breakdown by location
            aggregated_data = result['aggregated_data']
            location_names = result['location_names']
            
            print(f"\n📍 Location Breakdown:")
            total_gross = 0
            for location_id, date_data in aggregated_data.items():
                location_name = location_names[location_id]
                location_total = sum(metrics['gross_sales'] for metrics in date_data.values())
                total_gross += location_total
                print(f"  {location_name}: ${location_total:.2f}")
            
            print(f"  Total Gross Sales: ${total_gross:.2f}")
        else:
            print(f"❌ Report failed: {result['message']}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("Square Payout Reporter - Usage Examples")
    print("=" * 50)
    
    # Run examples
    example_previous_day_report()
    example_custom_date_range()
    example_multiple_locations()
    
    print("\n" + "=" * 50)
    print("Examples completed! Check the generated CSV files.")
    print("\nFor command-line usage, run:")
    print("python main.py --help")
