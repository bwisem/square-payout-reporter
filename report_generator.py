"""
CSV Report Generator for Square Payout Data
Generates CSV reports with the exact required columns
"""

import csv
import logging
from datetime import datetime
from typing import List, Dict
import os

class ReportGenerator:
    def __init__(self):
        """Initialize the report generator"""
        self.logger = logging.getLogger(__name__)
    
    def format_money(self, amount: float, is_fee: bool = False) -> str:
        """
        Format money amount with dollar sign and proper formatting
        
        Args:
            amount: Amount to format
            is_fee: If True, format as negative for fees
            
        Returns:
            Formatted money string (e.g., "$1,234.56" or "-$25.50")
        """
        if is_fee and amount > 0:
            # Make fees negative to represent them as costs/deductions
            formatted = f"-${amount:,.2f}"
        else:
            formatted = f"${amount:,.2f}"
        
        return formatted
    
    def generate_csv_report_individual_payouts(self, individual_payout_data: List[Dict], output_file: str = None) -> str:
        """
        Generate CSV report with individual payouts (one row per payout)
        
        Args:
            individual_payout_data: List of individual payout records
            output_file: Optional output file path
            
        Returns:
            Path to generated CSV file
        """
        if not output_file:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"reports/square_payout_report_{timestamp}.csv"
        
        # Ensure reports directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        # Required columns as specified
        fieldnames = [
            'location_name',
            'date', 
            'gross_sales',
            'refunds',
            'net_sales',
            'total_collected',
            'fees',
            'deposit'
        ]
        
        rows = []
        
        # Convert individual payout data to CSV rows
        for payout in individual_payout_data:
            row = {
                'location_name': payout['location_name'],
                'date': payout['date'],
                'gross_sales': self.format_money(payout['gross_sales']),
                'refunds': self.format_money(payout['refunds']),
                'net_sales': self.format_money(payout['net_sales']),
                'total_collected': self.format_money(payout['total_collected']),
                'fees': self.format_money(payout['fees'], is_fee=True),
                'deposit': self.format_money(payout['deposit'])
            }
            rows.append(row)
        
        # Write CSV file
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        self.logger.info(f"Generated CSV report: {output_file} with {len(rows)} rows (individual payouts)")
        
        return output_file

    def generate_csv_report(self, aggregated_data: Dict, location_names: Dict, output_file: str = None) -> str:
        """
        Generate CSV report with exact required columns
        
        Args:
            aggregated_data: Data aggregated by location and date
            location_names: Mapping of location_id to location_name
            output_file: Optional output file path
            
        Returns:
            Path to generated CSV file
        """
        if not output_file:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"reports/square_payout_report_{timestamp}.csv"
        
        # Ensure reports directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        # Required columns as specified
        fieldnames = [
            'location_name',
            'date', 
            'gross_sales',
            'refunds',
            'net_sales',
            'total_collected',
            'fees',
            'deposit'
        ]
        
        rows = []
        
        # Convert aggregated data to rows
        for location_id, date_data in aggregated_data.items():
            location_name = location_names.get(location_id, f"Location_{location_id}")
            
            for date, metrics in date_data.items():
                row = {
                    'location_name': location_name,
                    'date': date,
                    'gross_sales': self.format_money(metrics['gross_sales']),
                    'refunds': self.format_money(metrics['refunds']),
                    'net_sales': self.format_money(metrics['net_sales']),
                    'total_collected': self.format_money(metrics['total_collected']),
                    'fees': self.format_money(metrics['fees'], is_fee=True),
                    'deposit': self.format_money(metrics['deposit'])
                }
                rows.append(row)
        
        # Sort rows by location_name and date
        rows.sort(key=lambda x: (x['location_name'], x['date']))
        
        # Write CSV file
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        self.logger.info(f"Generated CSV report: {output_file} with {len(rows)} rows")
        
        return output_file
    
    def generate_summary_report_individual_payouts(self, individual_payout_data: List[Dict], error_summary: Dict = None) -> str:
        """
        Generate a text summary report for individual payouts
        
        Args:
            individual_payout_data: List of individual payout records
            
        Returns:
            Summary report as string
        """
        report_lines = []
        report_lines.append("SQUARE PAYOUT SUMMARY REPORT (Individual Payouts)")
        report_lines.append("=" * 60)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        if not individual_payout_data:
            report_lines.append("No payout data available.")
            return "\n".join(report_lines)
        
        # Group by location for summary
        location_data = {}
        total_gross = 0.0
        total_refunds = 0.0
        total_fees = 0.0
        total_deposit = 0.0
        total_payouts = len(individual_payout_data)
        
        for payout in individual_payout_data:
            location_name = payout['location_name']
            if location_name not in location_data:
                location_data[location_name] = {
                    'payouts': [],
                    'gross_sales': 0.0,
                    'refunds': 0.0,
                    'fees': 0.0,
                    'deposit': 0.0
                }
            
            location_data[location_name]['payouts'].append(payout)
            location_data[location_name]['gross_sales'] += payout['gross_sales']
            location_data[location_name]['refunds'] += payout['refunds']
            location_data[location_name]['fees'] += payout['fees']
            location_data[location_name]['deposit'] += payout['deposit']
            
            total_gross += payout['gross_sales']
            total_refunds += payout['refunds']
            total_fees += payout['fees']
            total_deposit += payout['deposit']
        
        # Report by location
        for location_name, data in sorted(location_data.items()):
            report_lines.append(f"Location: {location_name}")
            report_lines.append("-" * 50)
            report_lines.append(f"Individual Payouts ({len(data['payouts'])} payouts):")
            report_lines.append("")
            
            for payout in data['payouts']:
                report_lines.append(f"  Date: {payout['date']} | Payout ID: {payout['payout_id']}")
                report_lines.append(f"    Gross Sales: {self.format_money(payout['gross_sales']):>15}")
                report_lines.append(f"    Refunds:     {self.format_money(payout['refunds']):>15}")
                report_lines.append(f"    Net Sales:   {self.format_money(payout['net_sales']):>15}")
                report_lines.append(f"    Fees:        {self.format_money(payout['fees'], is_fee=True):>15}")
                report_lines.append(f"    Deposit:     {self.format_money(payout['deposit']):>15}")
                report_lines.append("")
            
            report_lines.append(f"  Location Totals ({len(data['payouts'])} payouts):")
            report_lines.append(f"    Gross Sales: {self.format_money(data['gross_sales']):>15}")
            report_lines.append(f"    Refunds:     {self.format_money(data['refunds']):>15}")
            report_lines.append(f"    Net Sales:   {self.format_money(data['gross_sales'] - data['refunds']):>15}")
            report_lines.append(f"    Fees:        {self.format_money(data['fees'], is_fee=True):>15}")
            report_lines.append(f"    Deposit:     {self.format_money(data['deposit']):>15}")
            report_lines.append("")
        
        # Grand totals
        report_lines.append("GRAND TOTALS")
        report_lines.append("=" * 20)
        report_lines.append(f"Total Payouts: {total_payouts}")
        report_lines.append(f"Gross Sales: {self.format_money(total_gross):>15}")
        report_lines.append(f"Refunds:     {self.format_money(total_refunds):>15}")
        report_lines.append(f"Net Sales:   {self.format_money(total_gross - total_refunds):>15}")
        report_lines.append(f"Fees:        {self.format_money(total_fees, is_fee=True):>15}")
        report_lines.append(f"Deposit:     {self.format_money(total_deposit):>15}")
        
        # Calculate fee percentage
        if total_gross > 0:
            fee_percentage = (total_fees / total_gross) * 100
            report_lines.append(f"Fee Rate:    {fee_percentage:>9.2f}%")
        
        # Add error information if provided
        if error_summary and error_summary.get('has_errors'):
            report_lines.append("")
            report_lines.append("ERROR SUMMARY")
            report_lines.append("=" * 20)
            report_lines.append(f"Total Errors: {error_summary['total_errors']}")
            report_lines.append(f"Error CSV File: {error_summary['error_csv_file']}")
            report_lines.append("")
            
            # Error breakdown by type
            report_lines.append("Error Breakdown by Type:")
            for error_type, count in error_summary['error_counts_by_type'].items():
                if count > 0:
                    report_lines.append(f"  {error_type}: {count}")
            
            # Location error summary
            if error_summary['locations_with_errors'] > 0:
                report_lines.append("")
                report_lines.append(f"Locations with Errors ({error_summary['locations_with_errors']}):")
                for location_id, details in error_summary['location_error_details'].items():
                    report_lines.append(f"  {details['location_name']}: {details['error_count']} errors")
        
        return "\n".join(report_lines)
    
    def generate_summary_report(self, aggregated_data: Dict, location_names: Dict) -> str:
        """
        Generate a text summary report
        
        Args:
            aggregated_data: Data aggregated by location and date
            location_names: Mapping of location_id to location_name
            
        Returns:
            Summary report as string
        """
        report_lines = []
        report_lines.append("SQUARE PAYOUT SUMMARY REPORT")
        report_lines.append("=" * 50)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        total_gross = 0.0
        total_refunds = 0.0
        total_fees = 0.0
        total_deposit = 0.0
        
        for location_id, date_data in aggregated_data.items():
            location_name = location_names.get(location_id, f"Location_{location_id}")
            report_lines.append(f"Location: {location_name} ({location_id})")
            report_lines.append("-" * 40)
            
            location_gross = 0.0
            location_refunds = 0.0
            location_fees = 0.0
            location_deposit = 0.0
            
            for date, metrics in sorted(date_data.items()):
                report_lines.append(f"  {date}:")
                report_lines.append(f"    Gross Sales: {self.format_money(metrics['gross_sales']):>15}")
                report_lines.append(f"    Refunds:     {self.format_money(metrics['refunds']):>15}")
                report_lines.append(f"    Net Sales:   {self.format_money(metrics['net_sales']):>15}")
                report_lines.append(f"    Fees:        {self.format_money(metrics['fees'], is_fee=True):>15}")
                report_lines.append(f"    Deposit:     {self.format_money(metrics['deposit']):>15}")
                report_lines.append("")
                
                location_gross += metrics['gross_sales']
                location_refunds += metrics['refunds']
                location_fees += metrics['fees']
                location_deposit += metrics['deposit']
            
            report_lines.append(f"  Location Totals:")
            report_lines.append(f"    Gross Sales: {self.format_money(location_gross):>15}")
            report_lines.append(f"    Refunds:     {self.format_money(location_refunds):>15}")
            report_lines.append(f"    Net Sales:   {self.format_money(location_gross - location_refunds):>15}")
            report_lines.append(f"    Fees:        {self.format_money(location_fees, is_fee=True):>15}")
            report_lines.append(f"    Deposit:     {self.format_money(location_deposit):>15}")
            report_lines.append("")
            
            total_gross += location_gross
            total_refunds += location_refunds
            total_fees += location_fees
            total_deposit += location_deposit
        
        # Grand totals
        report_lines.append("GRAND TOTALS")
        report_lines.append("=" * 20)
        report_lines.append(f"Gross Sales: {self.format_money(total_gross):>15}")
        report_lines.append(f"Refunds:     {self.format_money(total_refunds):>15}")
        report_lines.append(f"Net Sales:   {self.format_money(total_gross - total_refunds):>15}")
        report_lines.append(f"Fees:        {self.format_money(total_fees, is_fee=True):>15}")
        report_lines.append(f"Deposit:     {self.format_money(total_deposit):>15}")
        
        # Calculate fee percentage
        if total_gross > 0:
            fee_percentage = (total_fees / total_gross) * 100
            report_lines.append(f"Fee Rate:    {fee_percentage:>9.2f}%")
        
        return "\n".join(report_lines)
    
    def save_summary_report(self, summary: str, output_file: str = None) -> str:
        """
        Save summary report to file
        
        Args:
            summary: Summary report text
            output_file: Optional output file path
            
        Returns:
            Path to saved file
        """
        if not output_file:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"reports/square_payout_summary_{timestamp}.txt"
        
        # Ensure reports directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(summary)
        
        self.logger.info(f"Saved summary report: {output_file}")
        return output_file
