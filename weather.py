#!/usr/bin/env python39
"""
Weather MCP Server
A simple MCP server that provides weather data to AI assistants.
Supports getting weather alerts by state and forecasts by location.
"""

from typing import Any, Dict, List, Optional
import asyncio
import logging
import sys
from dataclasses import dataclass
from datetime import datetime

import httpx
from mcp.server.fastmcp import FastMCP

# Configure logging for STDIO servers (write to stderr, never stdout)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("weather-mcp-server")

# Initialize FastMCP server
mcp = FastMCP("weather")

# Constants
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-mcp-server/1.0"
REQUEST_TIMEOUT = 30.0

@dataclass
class WeatherAlert:
    """Represents a weather alert."""
    event: str
    area: str
    severity: str
    urgency: str
    certainty: str
    description: str
    instructions: Optional[str]
    effective: str
    expires: Optional[str]

@dataclass
class ForecastPeriod:
    """Represents a forecast period."""
    name: str
    temperature: int
    temperature_unit: str
    wind_speed: str
    wind_direction: str
    short_forecast: str
    detailed_forecast: str

async def make_nws_request(url: str) -> Optional[Dict[str, Any]]:
    """
    Make a request to the NWS API with proper error handling.
    
    Args:
        url: The URL to request
        
    Returns:
        JSON response data or None if request failed
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/geo+json"
    }
    
    try:
        logger.info(f"Making request to: {url}")
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        logger.error(f"Request timeout for URL: {url}")
        return None
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error {e.response.status_code} for URL: {url}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error for URL {url}: {str(e)}")
        return None

def format_alert(feature: Dict[str, Any]) -> WeatherAlert:
    """
    Format an alert feature into a WeatherAlert object.
    
    Args:
        feature: The alert feature from the API response
        
    Returns:
        Formatted WeatherAlert object
    """
    props = feature.get("properties", {})
    
    return WeatherAlert(
        event=props.get("event", "Unknown"),
        area=props.get("areaDesc", "Unknown area"),
        severity=props.get("severity", "Unknown"),
        urgency=props.get("urgency", "Unknown"),
        certainty=props.get("certainty", "Unknown"),
        description=props.get("description", "No description available"),
        instructions=props.get("instruction"),
        effective=props.get("effective", ""),
        expires=props.get("expires")
    )

def format_forecast_period(period: Dict[str, Any]) -> ForecastPeriod:
    """
    Format a forecast period into a ForecastPeriod object.
    
    Args:
        period: The period data from the API response
        
    Returns:
        Formatted ForecastPeriod object
    """
    return ForecastPeriod(
        name=period.get("name", "Unknown"),
        temperature=period.get("temperature", 0),
        temperature_unit=period.get("temperatureUnit", "F"),
        wind_speed=period.get("windSpeed", "Unknown"),
        wind_direction=period.get("windDirection", "Unknown"),
        short_forecast=period.get("shortForecast", "No forecast available"),
        detailed_forecast=period.get("detailedForecast", "No detailed forecast available")
    )

def format_alert_string(alert: WeatherAlert) -> str:
    """
    Format a weather alert into a readable string.
    
    Args:
        alert: The WeatherAlert object to format
        
    Returns:
        Formatted alert string
    """
    result = f"""Event: {alert.event}
Area: {alert.area}
Severity: {alert.severity}
Urgency: {alert.urgency}
Certainty: {alert.certainty}
Effective: {alert.effective}"""
    
    if alert.expires:
        result += f"\nExpires: {alert.expires}"
    
    result += f"\n\nDescription:\n{alert.description}"
    
    if alert.instructions:
        result += f"\n\nInstructions:\n{alert.instructions}"
    
    return result

def format_forecast_string(periods: List[ForecastPeriod], max_periods: int = 5) -> str:
    """
    Format forecast periods into a readable string.
    
    Args:
        periods: List of ForecastPeriod objects
        max_periods: Maximum number of periods to include
        
    Returns:
        Formatted forecast string
    """
    if not periods:
        return "No forecast data available."
    
    # Limit to requested number of periods
    limited_periods = periods[:max_periods]
    
    forecasts = []
    for i, period in enumerate(limited_periods, 1):
        forecast = f"""{i}. {period.name}
   Temperature: {period.temperature}°{period.temperature_unit}
   Wind: {period.wind_speed} {period.wind_direction}
   Short Forecast: {period.short_forecast}
   
   Detailed: {period.detailed_forecast}"""
        forecasts.append(forecast)
    
    return "\n\n" + "="*60 + "\n\n".join(forecasts)

@mcp.tool()
async def get_weather_alerts(state: str) -> str:
    """
    Get active weather alerts for a US state.
    
    This tool retrieves current weather alerts from the National Weather Service
    for a specified US state. Use this when users want to know about active
    weather warnings, watches, or advisories.
    
    Args:
        state: Two-letter US state code (e.g., 'CA', 'TX', 'NY')
               Case insensitive, will be converted to uppercase
        
    Returns:
        A formatted string containing all active weather alerts for the state,
        or a message if no alerts are found or an error occurs.
    """
    # Validate and normalize state code
    state = state.upper().strip()
    
    if len(state) != 2 or not state.isalpha():
        return "Error: Please provide a valid two-letter US state code (e.g., 'CA', 'TX', 'NY')"
    
    logger.info(f"Getting weather alerts for state: {state}")
    
    # Construct API URL for state alerts
    url = f"{NWS_API_BASE}/alerts/active/area/{state}"
    
    # Make API request
    data = await make_nws_request(url)
    
    if not data:
        return f"Error: Unable to fetch weather alerts for {state}. Please try again later."
    
    if "features" not in data:
        return f"Error: Invalid response format for weather alerts in {state}."
    
    alerts = data["features"]
    
    if not alerts:
        return f"No active weather alerts found for {state}. This is good news - the weather is relatively calm!"
    
    # Format alerts
    formatted_alerts = []
    for alert_feature in alerts:
        try:
            alert = format_alert(alert_feature)
            alert_string = format_alert_string(alert)
            formatted_alerts.append(alert_string)
        except Exception as e:
            logger.error(f"Error formatting alert: {str(e)}")
            continue
    
    if not formatted_alerts:
        return f"Error: Unable to format weather alerts for {state}."
    
    # Join all alerts with separators
    result = f"Active Weather Alerts for {state}:\n" + "="*50 + "\n\n"
    result += "\n\n" + "-"*50 + "\n\n".join(formatted_alerts)
    
    logger.info(f"Successfully retrieved {len(formatted_alerts)} alerts for {state}")
    return result

@mcp.tool()
async def get_weather_forecast(latitude: float, longitude: float) -> str:
    """
    Get weather forecast for a specific location.
    
    This tool retrieves weather forecast data from the National Weather Service
    for a given latitude and longitude. Perfect for getting current weather
    conditions and upcoming forecast.
    
    Args:
        latitude: Latitude of the location (e.g., 37.7749 for San Francisco)
                 Must be between -90 and 90
        longitude: Longitude of the location (e.g., -122.4194 for San Francisco)
                   Must be between -180 and 180
        
    Returns:
        A formatted string containing the weather forecast for the location,
        or an error message if the location is invalid or data cannot be retrieved.
    """
    # Validate coordinates
    if not (-90 <= latitude <= 90):
        return "Error: Latitude must be between -90 and 90 degrees."
    
    if not (-180 <= longitude <= 180):
        return "Error: Longitude must be between -180 and 180 degrees."
    
    logger.info(f"Getting weather forecast for coordinates: {latitude}, {longitude}")
    
    # First, get the forecast grid endpoint
    points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
    points_data = await make_nws_request(points_url)
    
    if not points_data:
        return f"Error: Unable to fetch forecast data for coordinates {latitude}, {longitude}. This location may not be covered by the US National Weather Service."
    
    if "properties" not in points_data or "forecast" not in points_data["properties"]:
        return f"Error: Invalid response format for location {latitude}, {longitude}."
    
    # Get the forecast URL from the points response
    forecast_url = points_data["properties"]["forecast"]
    logger.info(f"Forecast URL: {forecast_url}")
    
    # Add a small delay to avoid rate limiting
    await asyncio.sleep(0.1)
    
    # Get the detailed forecast
    forecast_data = await make_nws_request(forecast_url)
    
    if not forecast_data or "properties" not in forecast_data:
        return f"Error: Unable to fetch detailed forecast for coordinates {latitude}, {longitude}."
    
    if "periods" not in forecast_data["properties"]:
        return f"Error: No forecast periods available for coordinates {latitude}, {longitude}."
    
    # Format the periods
    periods_data = forecast_data["properties"]["periods"]
    try:
        periods = [format_forecast_period(period) for period in periods_data]
    except Exception as e:
        logger.error(f"Error formatting forecast periods: {str(e)}")
        return f"Error: Unable to format forecast data for coordinates {latitude}, {longitude}."
    
    if not periods:
        return f"No forecast data available for coordinates {latitude}, {longitude}."
    
    # Format the forecast
    forecast_string = format_forecast_string(periods)
    
    # Add location context
    result = f"Weather Forecast for {latitude}°N, {longitude}°W:\n" + "="*60 + forecast_string
    
    logger.info(f"Successfully retrieved forecast with {len(periods)} periods for coordinates {latitude}, {longitude}")
    return result

@mcp.tool()
async def get_location_weather(latitude: float, longitude: float, location_name: Optional[str] = None) -> str:
    """
    Get comprehensive weather information for a location with optional name.
    
    This tool provides a combined view of current conditions and forecast
    for a given location, including an optional location name for better readability.
    
    Args:
        latitude: Latitude of the location (e.g., 37.7749 for San Francisco)
        longitude: Longitude of the location (e.g., -122.4194 for San Francisco)
        location_name: Optional name for the location (e.g., 'San Francisco, CA')
        
    Returns:
        A formatted string containing weather information and forecast
    """
    location_display = location_name or f"{latitude}°N, {longitude}°W"
    
    # Validate coordinates first
    if not (-90 <= latitude <= 90):
        return "Error: Latitude must be between -90 and 90 degrees."
    
    if not (-180 <= longitude <= 180):
        return "Error: Longitude must be between -180 and 180 degrees."
    
    logger.info(f"Getting comprehensive weather for {location_display}")
    
    # Get forecast
    forecast = await get_weather_forecast(latitude, longitude)
    
    if "Error:" in forecast:
        return f"Weather information for {location_display}:\n\n{forecast}"
    
    # Prepend location name to forecast
    result = f"Weather Information for {location_display}:\n" + "="*60 + "\n\n"
    result += forecast
    
    return result

def main():
    """Main entry point for the MCP server."""
    logger.info("Starting Weather MCP Server...")
    logger.info(f"Server will provide weather data via NWS API: {NWS_API_BASE}")
    logger.info("Available tools: get_weather_alerts, get_weather_forecast, get_location_weather")
    
    try:
        # Run the server using STDIO transport
        mcp.run(transport='stdio')
    except KeyboardInterrupt:
        logger.info("Server shutting down due to keyboard interrupt")
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()