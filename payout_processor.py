"""
Payout Processor for Square Payout Data
Processes payout entries and calculates metrics for reporting
Enhanced with comprehensive error handling and validation
"""

import logging
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from error_logger import ErrorLogger, ErrorType

class PayoutProcessor:
    def __init__(self, error_logger: Optional[ErrorLogger] = None):
        """
        Initialize the payout processor
        
        Args:
            error_logger: Optional ErrorLogger instance for error tracking
        """
        self.logger = logging.getLogger(__name__)
        self.error_logger = error_logger
    
    def cents_to_dollars(self, amount_cents: int) -> float:
        """
        Convert amount from cents to dollars
        
        Args:
            amount_cents: Amount in cents
            
        Returns:
            Amount in dollars as float
        """
        return amount_cents / 100.0 if amount_cents else 0.0
    
    def parse_date_from_payout(self, payout: Dict) -> str:
        """
        Extract date from payout object
        
        Args:
            payout: Payout object from Square API
            
        Returns:
            Date string in YYYY-MM-DD format
        """
        # Try different date fields that might be available
        date_fields = ['created_at', 'updated_at', 'arrival_date']
        
        for field in date_fields:
            if field in payout:
                try:
                    # Parse ISO 8601 date and extract date part
                    dt = datetime.fromisoformat(payout[field].replace('Z', '+00:00'))
                    return dt.strftime('%Y-%m-%d')
                except:
                    continue
        
        # Fallback to current date if no valid date found
        self.logger.warning(f"No valid date found in payout {payout.get('id', 'unknown')}")
        return datetime.now().strftime('%Y-%m-%d')
    
    def categorize_entry(self, entry: Dict) -> Tuple[str, float, float, float]:
        """
        Categorize a payout entry and extract amounts
        
        Args:
            entry: Payout entry from Square API
            
        Returns:
            Tuple of (category, gross_amount, net_amount, fee_amount) in dollars
        """
        entry_type = entry.get('type', '').upper()
        entry_id = entry.get('id', 'unknown')
        
        # Extract amounts from the correct fields in payout entries
        gross_amount_cents = entry.get('gross_amount_money', {}).get('amount', 0)
        net_amount_cents = entry.get('net_amount_money', {}).get('amount', 0)
        fee_amount_cents = entry.get('fee_amount_money', {}).get('amount', 0)
        
        # Convert to dollars
        gross_amount = self.cents_to_dollars(gross_amount_cents)
        net_amount = self.cents_to_dollars(net_amount_cents)
        fee_amount = self.cents_to_dollars(fee_amount_cents)
        
        # Enhanced debug logging to show raw API values
        self.logger.debug(f"Entry {entry_id}: type={entry_type}")
        self.logger.debug(f"  Raw amounts (cents): gross={gross_amount_cents}, net={net_amount_cents}, fee={fee_amount_cents}")
        self.logger.debug(f"  Converted amounts ($): gross=${gross_amount:.2f}, net=${net_amount:.2f}, fee=${fee_amount:.2f}")
        
        # Check if gross and net are identical (this is the bug we're investigating)
        if gross_amount == net_amount and gross_amount != 0:
            self.logger.warning(f"Entry {entry_id}: gross_amount equals net_amount (${gross_amount:.2f}) - this may indicate an issue")
        
        # Categorize based on type and amount
        if entry_type == 'CHARGE':
            if gross_amount >= 0:
                return 'charge', gross_amount, net_amount, fee_amount
            else:
                return 'refund', abs(gross_amount), abs(net_amount), fee_amount
        elif entry_type == 'REFUND':
            return 'refund', abs(gross_amount), abs(net_amount), fee_amount
        elif entry_type in ['FEE', 'ADJUSTMENT']:
            return 'fee', gross_amount, net_amount, fee_amount
        else:
            # Log unknown types for debugging
            self.logger.warning(f"Unknown entry type: {entry_type} for entry {entry_id}")
            return 'other', gross_amount, net_amount, fee_amount
    
    def process_payout_entries(self, entries: List[Dict], location_id: str = None, 
                              location_name: str = None, payout_id: str = None) -> Dict:
        """
        Process all payout entries and calculate metrics with comprehensive error handling
        
        Args:
            entries: List of payout entries from Square API
            location_id: Location ID for error context (optional)
            location_name: Location name for error context (optional)
            payout_id: Payout ID for error context (optional)
            
        Returns:
            Dictionary with calculated metrics
        """
        metrics = {
            'gross_sales': 0.0,
            'refunds': 0.0,
            'net_sales': 0.0,
            'total_collected': 0.0,
            'fees': 0.0,
            'deposit': 0.0,
            'entry_count': len(entries),
            'entry_breakdown': defaultdict(int),
            'processing_errors': 0
        }
        
        # Track net sales separately using actual net_amount_money values
        net_sales_from_api = 0.0
        
        self.logger.info(f"Processing {len(entries)} payout entries")
        
        for i, entry in enumerate(entries):
            try:
                # Validate entry structure
                if not isinstance(entry, dict):
                    error_msg = f"Invalid entry structure at index {i}: expected dict, got {type(entry)}"
                    if self.error_logger:
                        self.error_logger.log_validation_error(
                            error_message=error_msg,
                            location_id=location_id,
                            location_name=location_name,
                            payout_id=payout_id,
                            details=f"Entry index: {i}"
                        )
                    metrics['processing_errors'] += 1
                    continue
                
                # Check for required fields
                required_fields = ['type', 'gross_amount_money', 'net_amount_money']
                missing_fields = [field for field in required_fields if field not in entry]
                if missing_fields:
                    error_msg = f"Missing required fields in entry {i}: {missing_fields}"
                    if self.error_logger:
                        self.error_logger.log_validation_error(
                            error_message=error_msg,
                            location_id=location_id,
                            location_name=location_name,
                            payout_id=payout_id,
                            details=f"Entry ID: {entry.get('id', 'unknown')}"
                        )
                    metrics['processing_errors'] += 1
                    continue
                
                category, gross_amount, net_amount, fee_amount = self.categorize_entry(entry)
                
                # Validate amounts
                if any(amount is None or not isinstance(amount, (int, float)) for amount in [gross_amount, net_amount, fee_amount]):
                    error_msg = f"Invalid amount values in entry {i}"
                    if self.error_logger:
                        self.error_logger.log_validation_error(
                            error_message=error_msg,
                            location_id=location_id,
                            location_name=location_name,
                            payout_id=payout_id,
                            details=f"Entry ID: {entry.get('id', 'unknown')}, amounts: gross={gross_amount}, net={net_amount}, fee={fee_amount}"
                        )
                    metrics['processing_errors'] += 1
                    continue
                
                # Debug logging for first few entries
                if i < 5:  # Log first 5 entries for debugging
                    self.logger.info(f"DEBUG Entry {i+1}: category={category}, "
                                   f"gross=${gross_amount:.2f}, net=${net_amount:.2f}, fee=${fee_amount:.2f}")
                
                # Track entry types for debugging
                metrics['entry_breakdown'][category] += 1
                
                if category == 'charge':
                    metrics['gross_sales'] += gross_amount
                    net_sales_from_api += net_amount  # Sum actual net amounts from API
                    metrics['total_collected'] += net_amount  # Use net_amount for what actually gets collected
                elif category == 'refund':
                    metrics['refunds'] += gross_amount
                    net_sales_from_api -= net_amount  # Subtract net refund amount from net sales
                    metrics['total_collected'] -= net_amount  # Subtract net refund amount
                
                # Add fees - use the actual fee_amount_money from the entry
                metrics['fees'] += abs(fee_amount)
                
            except Exception as e:
                error_msg = f"Error processing entry {i}: {str(e)}"
                if self.error_logger:
                    self.error_logger.log_processing_error(
                        error_message=error_msg,
                        location_id=location_id,
                        location_name=location_name,
                        payout_id=payout_id,
                        details=f"Entry ID: {entry.get('id', 'unknown') if isinstance(entry, dict) else 'invalid_entry'}",
                        exception=e
                    )
                metrics['processing_errors'] += 1
                self.logger.error(f"Error processing entry {i}: {str(e)}")
                continue
        
        # FIXED: Use actual net_amount_money values from API instead of calculated value
        metrics['net_sales'] = net_sales_from_api
        metrics['deposit'] = metrics['total_collected']  # Total collected is already net of fees
        
        # Calculate what net_sales would be using the old method for comparison
        calculated_net_sales = metrics['gross_sales'] - metrics['refunds']
        
        # Log summary with comparison
        self.logger.info(f"Processed entries: {dict(metrics['entry_breakdown'])}")
        if metrics['processing_errors'] > 0:
            self.logger.warning(f"Processing errors: {metrics['processing_errors']}")
        self.logger.info(f"Gross sales: ${metrics['gross_sales']:.2f}")
        self.logger.info(f"Refunds: ${metrics['refunds']:.2f}")
        self.logger.info(f"Net sales (from API): ${metrics['net_sales']:.2f}")
        self.logger.info(f"Net sales (calculated): ${calculated_net_sales:.2f}")
        self.logger.info(f"Difference: ${abs(metrics['net_sales'] - calculated_net_sales):.2f}")
        self.logger.info(f"Fees: ${metrics['fees']:.2f}")
        self.logger.info(f"Deposit: ${metrics['deposit']:.2f}")
        
        return metrics
    
    def aggregate_by_location_and_date(self, payout_data: List[Dict]) -> Dict:
        """
        Aggregate payout data by location and date (DEPRECATED - kept for backward compatibility)
        
        Args:
            payout_data: List of processed payout data
            
        Returns:
            Dictionary aggregated by location_id and date
        """
        aggregated = defaultdict(lambda: defaultdict(lambda: {
            'gross_sales': 0.0,
            'refunds': 0.0,
            'net_sales': 0.0,
            'total_collected': 0.0,
            'fees': 0.0,
            'deposit': 0.0,
            'payout_count': 0
        }))
        
        for payout in payout_data:
            location_id = payout['location_id']
            date = payout['date']
            metrics = payout['metrics']
            
            agg = aggregated[location_id][date]
            agg['gross_sales'] += metrics['gross_sales']
            agg['refunds'] += metrics['refunds']
            agg['net_sales'] += metrics['net_sales']
            agg['total_collected'] += metrics['total_collected']
            agg['fees'] += metrics['fees']
            agg['deposit'] += metrics['deposit']
            agg['payout_count'] += 1
        
        return aggregated
    
    def prepare_individual_payout_data(self, payout_data: List[Dict]) -> List[Dict]:
        """
        Prepare payout data for individual payout reporting (one row per payout)
        
        Args:
            payout_data: List of processed payout data
            
        Returns:
            List of individual payout records ready for CSV generation
        """
        individual_payouts = []
        
        for payout in payout_data:
            # Create a record for each individual payout
            payout_record = {
                'location_id': payout['location_id'],
                'location_name': payout['location_name'],
                'payout_id': payout['payout_id'],
                'date': payout['date'],
                'gross_sales': payout['metrics']['gross_sales'],
                'refunds': payout['metrics']['refunds'],
                'net_sales': payout['metrics']['net_sales'],
                'total_collected': payout['metrics']['total_collected'],
                'fees': payout['metrics']['fees'],
                'deposit': payout['metrics']['deposit']
            }
            individual_payouts.append(payout_record)
        
        # Sort by location_name, date, and payout_id for consistent ordering
        individual_payouts.sort(key=lambda x: (x['location_name'], x['date'], x['payout_id']))
        
        return individual_payouts
    
    def validate_metrics(self, metrics: Dict) -> List[str]:
        """
        Validate calculated metrics for consistency
        
        Args:
            metrics: Calculated metrics dictionary
            
        Returns:
            List of validation warnings/errors
        """
        warnings = []
        
        # UPDATED: Net sales now comes from API, so we expect it to be different from gross - refunds
        # This is normal behavior since net_sales accounts for fees on individual transactions
        calculated_net = metrics['gross_sales'] - metrics['refunds']
        net_sales_diff = abs(calculated_net - metrics['net_sales'])
        
        # Only warn if the difference is unusually large (more than 10% of gross sales)
        if metrics['gross_sales'] > 0:
            diff_percentage = (net_sales_diff / metrics['gross_sales']) * 100
            if diff_percentage > 10.0:
                warnings.append(f"Large net sales difference: API=${metrics['net_sales']:.2f}, calculated=${calculated_net:.2f} ({diff_percentage:.1f}% difference)")
        
        # Check if deposit calculation is reasonable (should equal total_collected)
        if abs(metrics['total_collected'] - metrics['deposit']) > 0.01:
            warnings.append(f"Deposit mismatch: total_collected=${metrics['total_collected']:.2f}, deposit=${metrics['deposit']:.2f}")
        
        # Check for negative values where they shouldn't be
        if metrics['gross_sales'] < 0:
            warnings.append("Negative gross sales detected")
        
        if metrics['fees'] < 0:
            warnings.append("Negative fees detected")
        
        # Check fee percentage (should be around 2.17% based on discovery)
        if metrics['gross_sales'] > 0:
            fee_percentage = (metrics['fees'] / metrics['gross_sales']) * 100
            if fee_percentage > 5.0:  # Unusually high
                warnings.append(f"High fee percentage: {fee_percentage:.2f}%")
        
        # NEW: Check that net_sales and gross_sales are different (this was the original bug)
        if abs(metrics['net_sales'] - metrics['gross_sales']) < 0.01 and metrics['gross_sales'] > 0:
            warnings.append("Net sales equals gross sales - this may indicate the old calculation bug")
        
        return warnings
