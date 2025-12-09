"""
Square API Client for Payout Reporting
Handles authentication, API calls, and data retrieval from Square API
Enhanced with comprehensive error handling and retry logic
"""

import requests
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import time
from error_logger import ErrorLogger, ErrorType

class SquareAPIClient:
    def __init__(self, access_token: str, environment: str = "production", error_logger: Optional[ErrorLogger] = None):
        """
        Initialize Square API client
        
        Args:
            access_token: Square API access token
            environment: 'production' or 'sandbox'
            error_logger: Optional ErrorLogger instance for error tracking
        """
        self.access_token = access_token
        self.environment = environment
        self.error_logger = error_logger
        
        # Set base URL based on environment
        if environment == "sandbox":
            self.base_url = "https://connect.squareupsandbox.com"
        else:
            self.base_url = "https://connect.squareup.com"
        
        # Setup headers
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Square-Version": "2024-10-17"
        }
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 1.0  # Base delay in seconds
        self.backoff_factor = 2.0  # Exponential backoff multiplier
    
    def _make_request(self, endpoint: str, params: Dict = None, location_id: str = None, 
                     location_name: str = None, timeout: int = 30) -> Dict:
        """
        Make authenticated request to Square API with comprehensive error handling and retry logic
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            location_id: Location ID for error context (optional)
            location_name: Location name for error context (optional)
            timeout: Request timeout in seconds
            
        Returns:
            JSON response data
        """
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.max_retries + 1):
            try:
                # Calculate delay for this attempt
                if attempt > 0:
                    delay = self.retry_delay * (self.backoff_factor ** (attempt - 1))
                    self.logger.info(f"Retrying request to {endpoint} (attempt {attempt + 1}/{self.max_retries + 1}) after {delay:.1f}s delay")
                    time.sleep(delay)
                
                response = requests.get(url, headers=self.headers, params=params, timeout=timeout)
                response.raise_for_status()
                
                data = response.json()
                
                # Log API usage info if available
                if 'X-RateLimit-Remaining' in response.headers:
                    remaining = response.headers.get('X-RateLimit-Remaining')
                    self.logger.debug(f"API rate limit remaining: {remaining}")
                
                # If we got here after retries, log success
                if attempt > 0:
                    self.logger.info(f"Request to {endpoint} succeeded on attempt {attempt + 1}")
                
                return data
                
            except requests.exceptions.HTTPError as e:
                status_code = response.status_code if 'response' in locals() else None
                error_message = f"HTTP {status_code} error"
                
                # Get response text for more details
                try:
                    error_details = response.text if 'response' in locals() else str(e)
                except:
                    error_details = str(e)
                
                # Log error with context
                if self.error_logger:
                    self.error_logger.log_api_error(
                        endpoint=endpoint,
                        error_message=error_message,
                        location_id=location_id,
                        location_name=location_name,
                        http_status_code=status_code,
                        retry_count=attempt,
                        exception=e
                    )
                
                # Don't retry on certain HTTP errors
                if status_code in [401, 403, 404]:  # Authentication, forbidden, not found
                    self.logger.error(f"Non-retryable HTTP error {status_code} for {endpoint}: {error_details}")
                    raise
                
                # For rate limiting (429), wait longer
                if status_code == 429:
                    if attempt < self.max_retries:
                        retry_after = response.headers.get('Retry-After', '60')
                        try:
                            wait_time = int(retry_after)
                        except:
                            wait_time = 60
                        self.logger.warning(f"Rate limited on {endpoint}. Waiting {wait_time}s before retry")
                        time.sleep(wait_time)
                        continue
                
                # Retry on server errors (5xx) and other client errors
                if attempt < self.max_retries and status_code >= 500:
                    self.logger.warning(f"Server error {status_code} for {endpoint}. Will retry.")
                    continue
                
                # Final attempt failed
                self.logger.error(f"HTTP Error {status_code} for {endpoint} after {attempt + 1} attempts: {error_details}")
                raise
                
            except requests.exceptions.Timeout as e:
                error_message = f"Request timeout after {timeout}s"
                
                if self.error_logger:
                    self.error_logger.log_error(
                        error_type=ErrorType.TIMEOUT_ERROR,
                        error_message=error_message,
                        location_id=location_id,
                        location_name=location_name,
                        api_endpoint=endpoint,
                        retry_count=attempt,
                        exception=e
                    )
                
                if attempt < self.max_retries:
                    self.logger.warning(f"Timeout for {endpoint} on attempt {attempt + 1}. Will retry.")
                    continue
                
                self.logger.error(f"Request timeout for {endpoint} after {attempt + 1} attempts")
                raise
                
            except requests.exceptions.ConnectionError as e:
                error_message = "Network connection error"
                
                if self.error_logger:
                    self.error_logger.log_error(
                        error_type=ErrorType.NETWORK_ERROR,
                        error_message=error_message,
                        location_id=location_id,
                        location_name=location_name,
                        api_endpoint=endpoint,
                        retry_count=attempt,
                        exception=e
                    )
                
                if attempt < self.max_retries:
                    self.logger.warning(f"Connection error for {endpoint} on attempt {attempt + 1}. Will retry.")
                    continue
                
                self.logger.error(f"Connection error for {endpoint} after {attempt + 1} attempts: {str(e)}")
                raise
                
            except requests.exceptions.RequestException as e:
                error_message = f"Request failed: {str(e)}"
                
                if self.error_logger:
                    self.error_logger.log_api_error(
                        endpoint=endpoint,
                        error_message=error_message,
                        location_id=location_id,
                        location_name=location_name,
                        retry_count=attempt,
                        exception=e
                    )
                
                if attempt < self.max_retries:
                    self.logger.warning(f"Request error for {endpoint} on attempt {attempt + 1}. Will retry.")
                    continue
                
                self.logger.error(f"Request failed for {endpoint} after {attempt + 1} attempts: {str(e)}")
                raise
                
            except Exception as e:
                error_message = f"Unexpected error: {str(e)}"
                
                if self.error_logger:
                    self.error_logger.log_error(
                        error_type=ErrorType.UNKNOWN_ERROR,
                        error_message=error_message,
                        location_id=location_id,
                        location_name=location_name,
                        api_endpoint=endpoint,
                        retry_count=attempt,
                        exception=e
                    )
                
                self.logger.error(f"Unexpected error for {endpoint}: {str(e)}")
                raise
    
    def list_payouts(self, location_id: str, begin_time: str, end_time: str, location_name: str = None) -> List[Dict]:
        """
        List payouts for a location within date range
        
        Args:
            location_id: Square location ID
            begin_time: Start time in RFC 3339 format
            end_time: End time in RFC 3339 format
            location_name: Human-readable location name for error context
            
        Returns:
            List of payout objects
        """
        endpoint = "/v2/payouts"
        params = {
            "location_id": location_id,
            "begin_time": begin_time,
            "end_time": end_time
        }
        
        self.logger.info(f"Fetching payouts for location {location_id} from {begin_time} to {end_time}")
        
        all_payouts = []
        cursor = None
        
        while True:
            if cursor:
                params["cursor"] = cursor
            
            try:
                data = self._make_request(endpoint, params, location_id=location_id, location_name=location_name)
                
                payouts = data.get("payouts", [])
                all_payouts.extend(payouts)
                
                self.logger.info(f"Retrieved {len(payouts)} payouts (total: {len(all_payouts)})")
                
                # Check for more pages
                cursor = data.get("cursor")
                if not cursor:
                    break
                
                # Remove cursor from params for next iteration
                if "cursor" in params:
                    del params["cursor"]
                    
            except Exception as e:
                # Log the error and re-raise
                if self.error_logger:
                    self.error_logger.log_api_error(
                        endpoint=endpoint,
                        error_message=f"Failed to fetch payouts: {str(e)}",
                        location_id=location_id,
                        location_name=location_name,
                        exception=e
                    )
                raise
        
        return all_payouts
    
    def list_payout_entries(self, payout_id: str, limit: int = 40, location_id: str = None, location_name: str = None) -> List[Dict]:
        """
        List payout entries for a specific payout with pagination
        
        Args:
            payout_id: Square payout ID
            limit: Number of entries per page (max 100, using 40 as requested)
            location_id: Location ID for error context (optional)
            location_name: Location name for error context (optional)
            
        Returns:
            List of payout entry objects
        """
        endpoint = f"/v2/payouts/{payout_id}/payout-entries"
        params = {"limit": limit}
        
        self.logger.info(f"Fetching payout entries for payout {payout_id}")
        
        all_entries = []
        cursor = None
        page = 1
        
        while True:
            if cursor:
                params["cursor"] = cursor
            
            try:
                data = self._make_request(endpoint, params, location_id=location_id, location_name=location_name)
                
                entries = data.get("payout_entries", [])
                all_entries.extend(entries)
                
                self.logger.info(f"Page {page}: Retrieved {len(entries)} entries (total: {len(all_entries)})")
                
                # Check for more pages
                cursor = data.get("cursor")
                if not cursor:
                    break
                
                page += 1
                
                # Small delay to be respectful to API
                time.sleep(0.1)
                
            except Exception as e:
                # Log the error and re-raise
                if self.error_logger:
                    self.error_logger.log_api_error(
                        endpoint=endpoint,
                        error_message=f"Failed to fetch payout entries: {str(e)}",
                        location_id=location_id,
                        location_name=location_name,
                        exception=e
                    )
                raise
        
        return all_entries
    
    def get_location_info(self, location_id: str) -> Dict:
        """
        Get location information
        
        Args:
            location_id: Square location ID
            
        Returns:
            Location object with name and other details
        """
        endpoint = f"/v2/locations/{location_id}"
        
        self.logger.info(f"Fetching location info for {location_id}")
        
        try:
            data = self._make_request(endpoint, location_id=location_id)
            return data.get("location", {})
        except Exception as e:
            # Log the error and re-raise
            if self.error_logger:
                self.error_logger.log_api_error(
                    endpoint=endpoint,
                    error_message=f"Failed to fetch location info: {str(e)}",
                    location_id=location_id,
                    exception=e
                )
            raise
    
    def test_connection(self) -> bool:
        """
        Test API connection and authentication
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            endpoint = "/v2/locations"
            data = self._make_request(endpoint)
            
            locations = data.get("locations", [])
            self.logger.info(f"Connection successful. Found {len(locations)} locations.")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Connection test failed: {str(e)}")
            return False
    
    def list_locations(self) -> List[Dict]:
        """
        List all locations for the seller account
        
        Returns:
            List of location objects with id and name
        """
        endpoint = "/v2/locations"
        
        self.logger.info("Fetching all locations for the account")
        
        all_locations = []
        cursor = None
        
        while True:
            params = {}
            if cursor:
                params["cursor"] = cursor
            
            data = self._make_request(endpoint, params)
            
            locations = data.get("locations", [])
            all_locations.extend(locations)
            
            self.logger.info(f"Retrieved {len(locations)} locations (total: {len(all_locations)})")
            
            # Check for more pages
            cursor = data.get("cursor")
            if not cursor:
                break
        
        # Extract relevant information and filter active locations
        active_locations = []
        for location in all_locations:
            if location.get('status') == 'ACTIVE':
                location_info = {
                    'id': location.get('id'),
                    'name': location.get('name', f"Location_{location.get('id', 'unknown')}"),
                    'address': location.get('address', {}),
                    'timezone': location.get('timezone'),
                    'capabilities': location.get('capabilities', [])
                }
                active_locations.append(location_info)
                self.logger.info(f"Active location: {location_info['name']} ({location_info['id']})")
        
        self.logger.info(f"Found {len(active_locations)} active locations")
        return active_locations

    def get_date_range_for_days(self, days: int) -> Tuple[str, str]:
        """
        Get RFC 3339 formatted date range for the past N days
        
        Args:
            days: Number of past days to include
            
        Returns:
            Tuple of (begin_time, end_time) in RFC 3339 format
        """
        end_time = datetime.now()
        begin_time = end_time - timedelta(days=days)
        
        # Set to start/end of day
        begin_time = begin_time.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = end_time.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Convert to RFC 3339 format
        begin_str = begin_time.isoformat() + "Z"
        end_str = end_time.isoformat() + "Z"
        
        return begin_str, end_str

    def get_date_range_for_previous_day(self) -> Tuple[str, str]:
        """
        Get RFC 3339 formatted date range for previous day
        
        Returns:
            Tuple of (begin_time, end_time) in RFC 3339 format
        """
        yesterday = datetime.now() - timedelta(days=1)
        begin_time = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
        
        # Convert to RFC 3339 format
        begin_str = begin_time.isoformat() + "Z"
        end_str = end_time.isoformat() + "Z"
        
        return begin_str, end_str
