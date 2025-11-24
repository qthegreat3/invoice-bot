"""Data models for billing bot configuration and billing line items."""

from dataclasses import dataclass
from datetime import date


@dataclass
class CustomerConfig:
    """Configuration for a customer's billing setup."""
    name: str
    billing_type: str  # one of "API", "UI", "API & UI"
    rate: float  # typical values 0.15 or 0.25
    active: bool
    platform_fee_month: str | None
    totango_account_id: str | None
    orderly_customer_id: str | None
    notes: str | None


@dataclass
class DailyUsageRow:
    """Daily usage data point."""
    date: date
    count: int


@dataclass
class ExportEvent:
    """Export event record."""
    date: date
    npi_count: int
    export_id: str


@dataclass
class BillingLineItem:
    """A single billing line item for a customer."""
    name: str
    billing_type: str
    rate: float
    api_usage_count: int
    ui_usage_count: int
    usage_amount: float  # (api_usage_count + ui_usage_count) * rate
    platform_fee: float  # 0.0 or 2400.0
    total: float  # usage_amount + platform_fee
    proof_links: list[str]
    notes: str | None
