#!/usr/bin/env python3
"""
Square Payout Report Generator
Main application with command-line interface
"""

import argparse
import logging
import sys
from datetime import datetime, timedelta
from typing import List, Dict

from square_api_client import SquareAPIClient
from payout_processor import PayoutProcessor
from report_generator import ReportGenerator
from error_logger import ErrorLogger, ErrorType

class SquarePayoutReporter:
    def __init__(self, access_token: str, environment: str = "production", ignore_errors: bool = False):
        """
        Initialize the Square Payout Reporter with comprehensive error handling
        
        Args:
            access_token: Square API access token
            environment: 'production' or 'sandbox'
            ignore_errors: If True, continue processing despite errors
        """
        # Initialize error logger first
        self.error_logger = ErrorLogger()
        self.ignore_errors = ignore_errors
        
        # Initialize components with error logger
        self.api_client = SquareAPIClient(access_token, environment, error_logger=self.error_logger)
        self.processor = PayoutProcessor(error_logger=self.error_logger)
        self.report_generator = ReportGenerator()
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def generate_report(self, location_ids: List[str], begin_time: str, end_time: str, 
                       output_csv: str = None, output_summary: str = None) -> Dict:
        """
        Generate complete payout report for specified locations and date range
        
        Args:
            location_ids: List of Square location IDs
            begin_time: Start time in RFC 3339 format
            end_time: End time in RFC 3339 format
            output_csv: Optional CSV output file path
            output_summary: Optional summary output file path
            
        Returns:
            Dictionary with report results and file paths
        """
        self.logger.info("Starting payout report generation")
        self.logger.info(f"Locations: {location_ids}")
        self.logger.info(f"Date range: {begin_time} to {end_time}")
        
        # Test connection first
        if not self.api_client.test_connection():
            raise Exception("Failed to connect to Square API")
        
        all_payout_data = []
        location_names = {}
        
        # Process each location
        for location_id in location_ids:
            self.logger.info(f"\nProcessing location: {location_id}")
            
            try:
                # Get location info
                location_info = self.api_client.get_location_info(location_id)
                location_name = location_info.get('name', f'Location_{location_id}')
                location_names[location_id] = location_name
                self.logger.info(f"Location name: {location_name}")
                
                # Get payouts for the location
                payouts = self.api_client.list_payouts(location_id, begin_time, end_time)
                self.logger.info(f"Found {len(payouts)} payouts")
                
                # Process each payout
                for payout in payouts:
                    payout_id = payout['id']
                    payout_date = self.processor.parse_date_from_payout(payout)
                    
                    self.logger.info(f"Processing payout {payout_id} for {payout_date}")
                    
                    # Get payout entries with pagination (limit=40 as requested)
                    entries = self.api_client.list_payout_entries(payout_id, limit=40)
                    
                    if entries:
                        # Process entries to calculate metrics
                        metrics = self.processor.process_payout_entries(entries)
                        
                        # Validate metrics
                        warnings = self.processor.validate_metrics(metrics)
                        if warnings:
                            for warning in warnings:
                                self.logger.warning(f"Payout {payout_id}: {warning}")
                        
                        # Store processed data
                        payout_data = {
                            'location_id': location_id,
                            'location_name': location_name,
                            'payout_id': payout_id,
                            'date': payout_date,
                            'metrics': metrics
                        }
                        all_payout_data.append(payout_data)
                    else:
                        self.logger.warning(f"No entries found for payout {payout_id}")
                
            except Exception as e:
                self.logger.error(f"Error processing location {location_id}: {str(e)}")
                continue
        
        if not all_payout_data:
            self.logger.warning("No payout data found for the specified criteria")
            return {
                'success': False,
                'message': 'No payout data found',
                'csv_file': None,
                'summary_file': None
            }
        
        # Prepare individual payout data (NEW BEHAVIOR: One row per payout)
        self.logger.info(f"\nPreparing {len(all_payout_data)} individual payout records")
        individual_payout_data = self.processor.prepare_individual_payout_data(all_payout_data)
        
        # Generate CSV report with individual payouts
        csv_file = self.report_generator.generate_csv_report_individual_payouts(
            individual_payout_data, output_csv
        )
        
        # Generate summary report for individual payouts
        summary = self.report_generator.generate_summary_report_individual_payouts(individual_payout_data)
        summary_file = self.report_generator.save_summary_report(summary, output_summary)
        
        # Print summary to console
        print("\n" + summary)
        
        self.logger.info(f"\nReport generation completed successfully")
        self.logger.info(f"CSV report: {csv_file}")
        self.logger.info(f"Summary report: {summary_file}")
        
        return {
            'success': True,
            'csv_file': csv_file,
            'summary_file': summary_file,
            'individual_payout_data': individual_payout_data,
            'payout_count': len(individual_payout_data)
        }
    
    def generate_all_locations_report(self, days: int = 7, max_locations: int = None,
                                     output_csv: str = None, output_summary: str = None) -> Dict:
        """
        Generate report for all locations for the past N days
        
        Args:
            days: Number of past days to include (default: 7)
            max_locations: Maximum number of locations to process (None for all)
            output_csv: Optional CSV output file path
            output_summary: Optional summary output file path
            
        Returns:
            Dictionary with report results
        """
        self.logger.info(f"Starting all-locations report for past {days} days")
        
        # Get all locations
        try:
            locations = self.api_client.list_locations()
            if not locations:
                return {
                    'success': False,
                    'message': 'No active locations found',
                    'csv_file': None,
                    'summary_file': None
                }
            
            # Apply max_locations limit if specified
            if max_locations and max_locations < len(locations):
                locations = locations[:max_locations]
                print(f"\n⚠️  Limiting to first {max_locations} locations for testing")
            
            location_ids = [loc['id'] for loc in locations]
            self.logger.info(f"Found {len(locations)} active locations")
            
            # Print progress info
            print(f"\n🔍 Processing {len(locations)} locations for the past {days} days...")
            for i, location in enumerate(locations, 1):
                print(f"  {i}. {location['name']} ({location['id']})")
            
        except Exception as e:
            self.logger.error(f"Failed to fetch locations: {str(e)}")
            return {
                'success': False,
                'message': f'Failed to fetch locations: {str(e)}',
                'csv_file': None,
                'summary_file': None
            }
        
        # Get date range
        begin_time, end_time = self.api_client.get_date_range_for_days(days)
        
        # Generate report for all locations
        return self.generate_report_with_progress(
            location_ids, begin_time, end_time, output_csv, output_summary
        )
    
    def generate_report_with_progress(self, location_ids: List[str], begin_time: str, end_time: str, 
                                    output_csv: str = None, output_summary: str = None) -> Dict:
        """
        Generate complete payout report with progress indicators
        
        Args:
            location_ids: List of Square location IDs
            begin_time: Start time in RFC 3339 format
            end_time: End time in RFC 3339 format
            output_csv: Optional CSV output file path
            output_summary: Optional summary output file path
            
        Returns:
            Dictionary with report results and file paths
        """
        self.logger.info("Starting payout report generation with progress tracking")
        self.logger.info(f"Locations: {location_ids}")
        self.logger.info(f"Date range: {begin_time} to {end_time}")
        
        # Test connection first
        if not self.api_client.test_connection():
            raise Exception("Failed to connect to Square API")
        
        all_payout_data = []
        location_names = {}
        successful_locations = 0
        failed_locations = 0
        locations_with_no_payouts = 0
        
        print(f"\n📊 Processing locations...")
        
        # Process each location with progress tracking
        for i, location_id in enumerate(location_ids, 1):
            print(f"\n[{i}/{len(location_ids)}] Processing location: {location_id}")
            
            # Check if we should continue processing based on error patterns
            if not self.error_logger.should_continue_processing(ignore_errors=self.ignore_errors):
                print(f"  ⏹️  Stopping processing due to critical errors")
                break
            
            location_name = f'Location_{location_id}'  # Default name
            
            try:
                # Get location info
                location_info = self.api_client.get_location_info(location_id)
                location_name = location_info.get('name', f'Location_{location_id}')
                location_names[location_id] = location_name
                print(f"  📍 Location name: {location_name}")
                
                # Get payouts for the location
                payouts = self.api_client.list_payouts(location_id, begin_time, end_time, location_name=location_name)
                print(f"  💰 Found {len(payouts)} payouts")
                
                if not payouts:
                    locations_with_no_payouts += 1
                    self.logger.info(f"No payouts found for location {location_name}")
                    continue
                
                # Process each payout
                location_payout_count = 0
                for payout in payouts:
                    try:
                        payout_id = payout.get('id')
                        if not payout_id:
                            self.error_logger.log_validation_error(
                                error_message="Payout missing ID field",
                                location_id=location_id,
                                location_name=location_name,
                                details=f"Payout data: {payout}"
                            )
                            continue
                        
                        payout_date = self.processor.parse_date_from_payout(payout)
                        
                        print(f"    🔄 Processing payout {payout_id[:8]}... for {payout_date}")
                        
                        # Get payout entries with pagination (limit=40 as requested)
                        entries = self.api_client.list_payout_entries(
                            payout_id, limit=40, location_id=location_id, location_name=location_name
                        )
                        
                        if entries:
                            # Process entries to calculate metrics
                            metrics = self.processor.process_payout_entries(
                                entries, location_id=location_id, location_name=location_name, payout_id=payout_id
                            )
                            
                            # Validate metrics
                            warnings = self.processor.validate_metrics(metrics)
                            if warnings:
                                for warning in warnings:
                                    self.logger.warning(f"Payout {payout_id}: {warning}")
                                    self.error_logger.log_validation_error(
                                        error_message=f"Metrics validation warning: {warning}",
                                        location_id=location_id,
                                        location_name=location_name,
                                        payout_id=payout_id
                                    )
                            
                            # Store processed data
                            payout_data = {
                                'location_id': location_id,
                                'location_name': location_name,
                                'payout_id': payout_id,
                                'date': payout_date,
                                'metrics': metrics
                            }
                            all_payout_data.append(payout_data)
                            location_payout_count += 1
                        else:
                            self.logger.warning(f"No entries found for payout {payout_id}")
                            self.error_logger.log_validation_error(
                                error_message="No payout entries found",
                                location_id=location_id,
                                location_name=location_name,
                                payout_id=payout_id,
                                details="Payout exists but has no entries"
                            )
                    
                    except Exception as e:
                        self.error_logger.log_processing_error(
                            error_message=f"Error processing payout {payout.get('id', 'unknown')}: {str(e)}",
                            location_id=location_id,
                            location_name=location_name,
                            payout_id=payout.get('id'),
                            exception=e
                        )
                        self.logger.error(f"Error processing payout {payout.get('id', 'unknown')}: {str(e)}")
                        continue
                
                print(f"  ✅ Processed {location_payout_count} payouts for {location_name}")
                successful_locations += 1
                
            except Exception as e:
                self.error_logger.log_error(
                    error_type=ErrorType.LOCATION_ERROR,
                    error_message=f"Failed to process location: {str(e)}",
                    location_id=location_id,
                    location_name=location_name,
                    exception=e
                )
                self.logger.error(f"Error processing location {location_id}: {str(e)}")
                print(f"  ❌ Error processing {location_id}: {str(e)}")
                failed_locations += 1
                continue
        
        # Print processing summary
        print(f"\n📈 Processing Summary:")
        print(f"  ✅ Successful locations: {successful_locations}")
        print(f"  ❌ Failed locations: {failed_locations}")
        print(f"  📭 Locations with no payouts: {locations_with_no_payouts}")
        print(f"  💰 Total payouts processed: {len(all_payout_data)}")
        
        if not all_payout_data:
            self.logger.warning("No payout data found for the specified criteria")
            return {
                'success': False,
                'message': 'No payout data found',
                'csv_file': None,
                'summary_file': None,
                'processing_summary': {
                    'successful_locations': successful_locations,
                    'failed_locations': failed_locations,
                    'locations_with_no_payouts': locations_with_no_payouts,
                    'total_payouts': 0
                }
            }
        
        # Prepare individual payout data (NEW BEHAVIOR: One row per payout)
        self.logger.info(f"\nPreparing {len(all_payout_data)} individual payout records")
        individual_payout_data = self.processor.prepare_individual_payout_data(all_payout_data)
        
        # Generate CSV report with individual payouts
        csv_file = self.report_generator.generate_csv_report_individual_payouts(
            individual_payout_data, output_csv
        )
        
        # Generate summary report for individual payouts
        summary = self.report_generator.generate_summary_report_individual_payouts(individual_payout_data)
        summary_file = self.report_generator.save_summary_report(summary, output_summary)
        
        # Print summary to console
        print("\n" + summary)
        
        self.logger.info(f"\nReport generation completed successfully")
        self.logger.info(f"CSV report: {csv_file}")
        self.logger.info(f"Summary report: {summary_file}")
        
        return {
            'success': True,
            'csv_file': csv_file,
            'summary_file': summary_file,
            'individual_payout_data': individual_payout_data,
            'payout_count': len(individual_payout_data),
            'processing_summary': {
                'successful_locations': successful_locations,
                'failed_locations': failed_locations,
                'locations_with_no_payouts': locations_with_no_payouts,
                'total_payouts': len(all_payout_data)
            }
        }

    def generate_previous_day_report(self, location_ids: List[str], 
                                   output_csv: str = None, output_summary: str = None) -> Dict:
        """
        Generate report for previous day
        
        Args:
            location_ids: List of Square location IDs
            output_csv: Optional CSV output file path
            output_summary: Optional summary output file path
            
        Returns:
            Dictionary with report results
        """
        begin_time, end_time = self.api_client.get_date_range_for_previous_day()
        
        return self.generate_report(
            location_ids, begin_time, end_time, output_csv, output_summary
        )

def main():
    """Main command-line interface"""
    parser = argparse.ArgumentParser(
        description="Generate Square payout reports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate report for all locations for past 7 days (NEW!)
  python main.py --token YOUR_TOKEN --all-locations --days 7
  
  # Test with limited locations (for performance testing)
  python main.py --token YOUR_TOKEN --all-locations --days 7 --max-locations 5
  
  # Generate report for all locations for past 14 days (NEW!)
  python main.py --token YOUR_TOKEN --all-locations --days 14
  
  # Generate report for previous day (single location)
  python main.py --token YOUR_TOKEN --location YOUR_LOCATION_ID --previous-day
  
  # Generate report for specific date range (single location)
  python main.py --token YOUR_TOKEN --location YOUR_LOCATION_ID \\
    --begin-time "2024-12-08T00:00:00Z" --end-time "2024-12-08T23:59:59Z"
  
  # Multiple locations with custom output files
  python main.py --token YOUR_TOKEN \\
    --location YOUR_LOCATION_ID --location ANOTHER_LOCATION_ID \\
    --previous-day --csv-output my_report.csv --summary-output my_summary.txt
        """
    )
    
    parser.add_argument(
        '--token', 
        required=True,
        help='Square API access token'
    )
    
    parser.add_argument(
        '--environment',
        choices=['production', 'sandbox'],
        default='production',
        help='Square API environment (default: production)'
    )
    
    # Location options - mutually exclusive
    location_group = parser.add_mutually_exclusive_group(required=True)
    location_group.add_argument(
        '--location', 
        action='append',
        help='Square location ID (can be specified multiple times for specific locations)'
    )
    location_group.add_argument(
        '--all-locations',
        action='store_true',
        help='Process all active locations for the account'
    )
    
    # Date range options
    date_group = parser.add_mutually_exclusive_group(required=True)
    date_group.add_argument(
        '--previous-day',
        action='store_true',
        help='Generate report for previous day'
    )
    date_group.add_argument(
        '--days',
        type=int,
        help='Number of past days to include (use with --all-locations, default: 7)'
    )
    date_group.add_argument(
        '--begin-time',
        help='Start time in RFC 3339 format (e.g., "2024-12-08T00:00:00Z")'
    )
    
    parser.add_argument(
        '--end-time',
        help='End time in RFC 3339 format (required with --begin-time)'
    )
    
    # Output options
    parser.add_argument(
        '--csv-output',
        help='CSV output file path (default: auto-generated)'
    )
    
    parser.add_argument(
        '--summary-output',
        help='Summary output file path (default: auto-generated)'
    )
    
    parser.add_argument(
        '--max-locations',
        type=int,
        help='Maximum number of locations to process (for testing with --all-locations)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--ignore-errors',
        action='store_true',
        help='Continue processing despite errors (default: stop on critical errors)'
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.begin_time and not args.end_time:
        parser.error("--end-time is required when using --begin-time")
    
    if args.all_locations and args.days is None:
        # Default to 7 days for --all-locations
        args.days = 7
    
    if args.days and not args.all_locations:
        parser.error("--days can only be used with --all-locations")
    
    if args.max_locations and not args.all_locations:
        parser.error("--max-locations can only be used with --all-locations")
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # Initialize reporter with error handling options
        reporter = SquarePayoutReporter(args.token, args.environment, ignore_errors=args.ignore_errors)
        
        # Generate report based on options
        if args.all_locations:
            # Multi-location report for past N days
            result = reporter.generate_all_locations_report(
                args.days, args.max_locations, args.csv_output, args.summary_output
            )
        elif args.previous_day:
            # Single/multiple location report for previous day
            result = reporter.generate_previous_day_report(
                args.location, args.csv_output, args.summary_output
            )
        else:
            # Single/multiple location report for specific date range
            result = reporter.generate_report(
                args.location, args.begin_time, args.end_time,
                args.csv_output, args.summary_output
            )
        
        # Get error summary and finalize error report
        error_summary = reporter.error_logger.get_error_summary()
        error_csv_file = reporter.error_logger.finalize_error_report()
        
        if result['success']:
            print(f"\n✅ Report generated successfully!")
            print(f"📊 CSV Report: {result['csv_file']}")
            print(f"📋 Summary Report: {result['summary_file']}")
            
            # Show error summary
            if error_summary['has_errors']:
                print(f"⚠️  Error Report: {error_csv_file}")
                print(reporter.error_logger.get_console_error_summary())
            
            # Show processing summary if available
            if 'processing_summary' in result:
                summary = result['processing_summary']
                print(f"\n📈 Final Summary:")
                print(f"  ✅ Successful locations: {summary['successful_locations']}")
                print(f"  ❌ Failed locations: {summary['failed_locations']}")
                print(f"  📭 Locations with no payouts: {summary['locations_with_no_payouts']}")
                print(f"  💰 Total payouts processed: {summary['total_payouts']}")
            
            # Add error information to result
            result['error_summary'] = error_summary
            result['error_csv_file'] = error_csv_file
            
            sys.exit(0)
        else:
            print(f"\n❌ Report generation failed: {result['message']}")
            
            # Show error summary even on failure
            if error_summary['has_errors']:
                print(f"⚠️  Error Report: {error_csv_file}")
                print(reporter.error_logger.get_console_error_summary())
            
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⏹️  Report generation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
