"""
Error Logger for Square Payout Report Generator
Comprehensive error tracking and CSV error reporting system
"""

import csv
import logging
import os
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

class ErrorType(Enum):
    """Enumeration of error types for categorization"""
    API_ERROR = "API_ERROR"
    DATA_VALIDATION_ERROR = "DATA_VALIDATION_ERROR"
    PROCESSING_ERROR = "PROCESSING_ERROR"
    TIMEOUT_ERROR = "TIMEOUT_ERROR"
    LOCATION_ERROR = "LOCATION_ERROR"
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    RATE_LIMIT_ERROR = "RATE_LIMIT_ERROR"
    NETWORK_ERROR = "NETWORK_ERROR"
    UNKNOWN_ERROR = "UNKNOWN_ERROR"

@dataclass
class ErrorRecord:
    """Data class for error record structure"""
    timestamp: str
    location_id: Optional[str]
    location_name: Optional[str]
    error_type: str
    error_message: str
    api_endpoint: Optional[str]
    details: str
    payout_id: Optional[str] = None
    http_status_code: Optional[int] = None
    retry_count: Optional[int] = None
    stack_trace: Optional[str] = None

class ErrorLogger:
    """
    Comprehensive error logging system with CSV reporting capabilities
    """
    
    def __init__(self, reports_dir: str = "reports"):
        """
        Initialize the error logger
        
        Args:
            reports_dir: Directory to store error reports
        """
        self.reports_dir = reports_dir
        self.errors: List[ErrorRecord] = []
        self.error_counts = {error_type.value: 0 for error_type in ErrorType}
        self.location_error_counts = {}
        
        # Ensure reports directory exists
        os.makedirs(reports_dir, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
        # Generate error CSV filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.error_csv_path = os.path.join(reports_dir, f"square_payout_errors_{timestamp}.csv")
        
        # Initialize CSV file with headers
        self._initialize_error_csv()
    
    def _initialize_error_csv(self):
        """Initialize the error CSV file with headers"""
        headers = [
            'timestamp',
            'location_id',
            'location_name',
            'error_type',
            'error_message',
            'api_endpoint',
            'details',
            'payout_id',
            'http_status_code',
            'retry_count',
            'stack_trace'
        ]
        
        try:
            with open(self.error_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(headers)
            self.logger.info(f"Initialized error CSV file: {self.error_csv_path}")
        except Exception as e:
            self.logger.error(f"Failed to initialize error CSV file: {str(e)}")
    
    def log_error(self, 
                  error_type: ErrorType,
                  error_message: str,
                  location_id: Optional[str] = None,
                  location_name: Optional[str] = None,
                  api_endpoint: Optional[str] = None,
                  details: Optional[str] = None,
                  payout_id: Optional[str] = None,
                  http_status_code: Optional[int] = None,
                  retry_count: Optional[int] = None,
                  exception: Optional[Exception] = None) -> None:
        """
        Log an error with full context
        
        Args:
            error_type: Type of error from ErrorType enum
            error_message: Human-readable error message
            location_id: Square location ID (if applicable)
            location_name: Human-readable location name (if applicable)
            api_endpoint: API endpoint that failed (if applicable)
            details: Additional error details
            payout_id: Payout ID (if applicable)
            http_status_code: HTTP status code (if applicable)
            retry_count: Number of retries attempted (if applicable)
            exception: Original exception object for stack trace
        """
        timestamp = datetime.now().isoformat()
        
        # Extract stack trace if exception provided
        stack_trace = None
        if exception:
            stack_trace = ''.join(traceback.format_exception(
                type(exception), exception, exception.__traceback__
            ))
        
        # Create error record
        error_record = ErrorRecord(
            timestamp=timestamp,
            location_id=location_id,
            location_name=location_name,
            error_type=error_type.value,
            error_message=error_message,
            api_endpoint=api_endpoint,
            details=details or "",
            payout_id=payout_id,
            http_status_code=http_status_code,
            retry_count=retry_count,
            stack_trace=stack_trace
        )
        
        # Add to internal tracking
        self.errors.append(error_record)
        self.error_counts[error_type.value] += 1
        
        # Track errors by location
        if location_id:
            if location_id not in self.location_error_counts:
                self.location_error_counts[location_id] = {
                    'location_name': location_name or f'Location_{location_id}',
                    'error_count': 0,
                    'error_types': {}
                }
            self.location_error_counts[location_id]['error_count'] += 1
            
            if error_type.value not in self.location_error_counts[location_id]['error_types']:
                self.location_error_counts[location_id]['error_types'][error_type.value] = 0
            self.location_error_counts[location_id]['error_types'][error_type.value] += 1
        
        # Write to CSV immediately for real-time tracking
        self._write_error_to_csv(error_record)
        
        # Log to standard logger with appropriate level
        log_message = f"[{error_type.value}] {error_message}"
        if location_name:
            log_message += f" (Location: {location_name})"
        if api_endpoint:
            log_message += f" (Endpoint: {api_endpoint})"
        if details:
            log_message += f" - {details}"
        
        # Use appropriate log level based on error type
        if error_type in [ErrorType.AUTHENTICATION_ERROR, ErrorType.NETWORK_ERROR]:
            self.logger.error(log_message)
        elif error_type in [ErrorType.RATE_LIMIT_ERROR, ErrorType.TIMEOUT_ERROR]:
            self.logger.warning(log_message)
        else:
            self.logger.error(log_message)
    
    def _write_error_to_csv(self, error_record: ErrorRecord):
        """Write a single error record to CSV file"""
        try:
            with open(self.error_csv_path, 'a', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Convert error record to list for CSV writing
                row = [
                    error_record.timestamp,
                    error_record.location_id or '',
                    error_record.location_name or '',
                    error_record.error_type,
                    error_record.error_message,
                    error_record.api_endpoint or '',
                    error_record.details,
                    error_record.payout_id or '',
                    error_record.http_status_code or '',
                    error_record.retry_count or '',
                    error_record.stack_trace or ''
                ]
                
                writer.writerow(row)
                
        except Exception as e:
            self.logger.error(f"Failed to write error to CSV: {str(e)}")
    
    def log_api_error(self, 
                      endpoint: str,
                      error_message: str,
                      location_id: Optional[str] = None,
                      location_name: Optional[str] = None,
                      http_status_code: Optional[int] = None,
                      retry_count: Optional[int] = None,
                      exception: Optional[Exception] = None):
        """Convenience method for logging API errors"""
        
        # Determine specific error type based on HTTP status code
        if http_status_code == 401:
            error_type = ErrorType.AUTHENTICATION_ERROR
        elif http_status_code == 429:
            error_type = ErrorType.RATE_LIMIT_ERROR
        elif http_status_code and 500 <= http_status_code < 600:
            error_type = ErrorType.API_ERROR
        elif http_status_code and 400 <= http_status_code < 500:
            error_type = ErrorType.API_ERROR
        else:
            error_type = ErrorType.NETWORK_ERROR
        
        self.log_error(
            error_type=error_type,
            error_message=error_message,
            location_id=location_id,
            location_name=location_name,
            api_endpoint=endpoint,
            http_status_code=http_status_code,
            retry_count=retry_count,
            exception=exception
        )
    
    def log_processing_error(self,
                           error_message: str,
                           location_id: Optional[str] = None,
                           location_name: Optional[str] = None,
                           payout_id: Optional[str] = None,
                           details: Optional[str] = None,
                           exception: Optional[Exception] = None):
        """Convenience method for logging processing errors"""
        self.log_error(
            error_type=ErrorType.PROCESSING_ERROR,
            error_message=error_message,
            location_id=location_id,
            location_name=location_name,
            payout_id=payout_id,
            details=details,
            exception=exception
        )
    
    def log_validation_error(self,
                           error_message: str,
                           location_id: Optional[str] = None,
                           location_name: Optional[str] = None,
                           payout_id: Optional[str] = None,
                           details: Optional[str] = None):
        """Convenience method for logging data validation errors"""
        self.log_error(
            error_type=ErrorType.DATA_VALIDATION_ERROR,
            error_message=error_message,
            location_id=location_id,
            location_name=location_name,
            payout_id=payout_id,
            details=details
        )
    
    def get_error_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive error summary
        
        Returns:
            Dictionary with error statistics and summaries
        """
        total_errors = len(self.errors)
        
        summary = {
            'total_errors': total_errors,
            'error_csv_file': self.error_csv_path,
            'error_counts_by_type': dict(self.error_counts),
            'locations_with_errors': len(self.location_error_counts),
            'location_error_details': dict(self.location_error_counts),
            'has_errors': total_errors > 0
        }
        
        # Calculate error rates
        if total_errors > 0:
            summary['most_common_error_type'] = max(
                self.error_counts.items(), 
                key=lambda x: x[1]
            )[0]
            
            # Find location with most errors
            if self.location_error_counts:
                location_with_most_errors = max(
                    self.location_error_counts.items(),
                    key=lambda x: x[1]['error_count']
                )
                summary['location_with_most_errors'] = {
                    'location_id': location_with_most_errors[0],
                    'location_name': location_with_most_errors[1]['location_name'],
                    'error_count': location_with_most_errors[1]['error_count']
                }
        
        return summary
    
    def get_console_error_summary(self) -> str:
        """
        Get formatted error summary for console output
        
        Returns:
            Formatted string with error summary
        """
        summary = self.get_error_summary()
        
        if not summary['has_errors']:
            return "✅ No errors encountered during processing"
        
        lines = [
            f"⚠️  Error Summary ({summary['total_errors']} total errors):",
            f"   📄 Error details saved to: {summary['error_csv_file']}",
            ""
        ]
        
        # Error counts by type
        lines.append("   📊 Error breakdown by type:")
        for error_type, count in summary['error_counts_by_type'].items():
            if count > 0:
                lines.append(f"      • {error_type}: {count}")
        
        # Location error summary
        if summary['locations_with_errors'] > 0:
            lines.append("")
            lines.append(f"   🏢 {summary['locations_with_errors']} locations had errors:")
            
            # Sort locations by error count (descending)
            sorted_locations = sorted(
                summary['location_error_details'].items(),
                key=lambda x: x[1]['error_count'],
                reverse=True
            )
            
            for location_id, details in sorted_locations[:5]:  # Show top 5
                lines.append(f"      • {details['location_name']}: {details['error_count']} errors")
            
            if len(sorted_locations) > 5:
                lines.append(f"      • ... and {len(sorted_locations) - 5} more locations")
        
        return "\n".join(lines)
    
    def should_continue_processing(self, 
                                 ignore_errors: bool = False,
                                 max_consecutive_errors: int = 5) -> bool:
        """
        Determine if processing should continue based on error patterns
        
        Args:
            ignore_errors: If True, always continue processing
            max_consecutive_errors: Maximum consecutive errors before stopping
            
        Returns:
            True if processing should continue, False otherwise
        """
        if ignore_errors:
            return True
        
        # Check for authentication errors (should stop immediately)
        auth_errors = self.error_counts.get(ErrorType.AUTHENTICATION_ERROR.value, 0)
        if auth_errors > 0:
            self.logger.error("Authentication errors detected - stopping processing")
            return False
        
        # Check for too many consecutive API errors
        if len(self.errors) >= max_consecutive_errors:
            recent_errors = self.errors[-max_consecutive_errors:]
            api_error_types = [ErrorType.API_ERROR.value, ErrorType.NETWORK_ERROR.value, ErrorType.RATE_LIMIT_ERROR.value]
            
            if all(error.error_type in api_error_types for error in recent_errors):
                self.logger.error(f"Too many consecutive API errors ({max_consecutive_errors}) - stopping processing")
                return False
        
        return True
    
    def finalize_error_report(self) -> str:
        """
        Finalize the error report and return the CSV file path
        
        Returns:
            Path to the error CSV file
        """
        if self.errors:
            self.logger.info(f"Error report finalized with {len(self.errors)} errors: {self.error_csv_path}")
        else:
            # If no errors, we can optionally remove the empty CSV file
            try:
                if os.path.exists(self.error_csv_path):
                    os.remove(self.error_csv_path)
                self.logger.info("No errors encountered - error CSV file removed")
                return None
            except Exception as e:
                self.logger.warning(f"Could not remove empty error CSV file: {str(e)}")
        
        return self.error_csv_path
