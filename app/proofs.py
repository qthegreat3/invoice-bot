"""Proof generation and validation logic."""

import csv
import re
from datetime import date
from pathlib import Path
from typing import Iterable

from .models import CustomerConfig, DailyUsageRow, ExportEvent

DEFAULT_PROOFS_DIR = Path("proofs")  # relative for now


def slugify(name: str) -> str:
    """
    Simple slug function: lowercase, replace spaces with hyphens, keep alnum and hyphen.
    
    Args:
        name: The string to slugify
        
    Returns:
        A slugified version of the name
    """
    # Convert to lowercase
    slug = name.lower()
    
    # Replace spaces and multiple spaces with single hyphen
    slug = re.sub(r'\s+', '-', slug)
    
    # Keep only alphanumeric and hyphens
    slug = re.sub(r'[^a-z0-9-]', '', slug)
    
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    
    # Collapse multiple consecutive hyphens into one
    slug = re.sub(r'-+', '-', slug)
    
    return slug


def write_totango_usage_csv(
    customer: CustomerConfig,
    month: int,
    year: int,
    daily_usage: Iterable[DailyUsageRow],
    base_dir: Path | None = None,
) -> str:
    """
    Write a CSV with columns [date, calls] to
    proofs/<year>-<month>/<slug>_api_usage.csv (by default).

    Args:
        customer: Customer configuration
        month: Billing month (1-12)
        year: Billing year
        daily_usage: Iterable of DailyUsageRow objects
        base_dir: Base directory for proofs (defaults to DEFAULT_PROOFS_DIR)

    Returns:
        The string path to the CSV file
    """
    if base_dir is None:
        base_dir = DEFAULT_PROOFS_DIR
    
    # Create subdirectory: <year>-<month>
    subdir = base_dir / f"{year}-{month}"
    subdir.mkdir(parents=True, exist_ok=True)
    
    # Create filename: <slug>_api_usage.csv
    slug = slugify(customer.name)
    filename = f"{slug}_api_usage.csv"
    file_path = subdir / filename
    
    # Write CSV
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "calls"])
        
        for row in daily_usage:
            writer.writerow([row.date.isoformat(), str(row.count)])
    
    return str(file_path)


def write_ui_exports_csv(
    customer: CustomerConfig,
    month: int,
    year: int,
    exports: Iterable[ExportEvent],
    base_dir: Path | None = None,
) -> str:
    """
    Write a CSV with columns [date, export_id, npi_count] to
    proofs/<year>-<month>/<slug>_ui_exports.csv (by default).

    Args:
        customer: Customer configuration
        month: Billing month (1-12)
        year: Billing year
        exports: Iterable of ExportEvent objects
        base_dir: Base directory for proofs (defaults to DEFAULT_PROOFS_DIR)

    Returns:
        The string path to the CSV file
    """
    if base_dir is None:
        base_dir = DEFAULT_PROOFS_DIR
    
    # Create subdirectory: <year>-<month>
    subdir = base_dir / f"{year}-{month}"
    subdir.mkdir(parents=True, exist_ok=True)
    
    # Create filename: <slug>_ui_exports.csv
    slug = slugify(customer.name)
    filename = f"{slug}_ui_exports.csv"
    file_path = subdir / filename
    
    # Write CSV
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "export_id", "npi_count"])
        
        for event in exports:
            writer.writerow([event.date.isoformat(), event.export_id, str(event.npi_count)])
    
    return str(file_path)
