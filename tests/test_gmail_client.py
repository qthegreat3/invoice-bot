"""Tests for Gmail draft composition."""

from app.gmail_client import GmailDraft, build_billing_draft
from app.models import BillingLineItem


def test_build_billing_draft_subject():
    """Test that subject is formatted correctly."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    assert draft.subject == "Orderly Invoicing for June 2025"


def test_build_billing_draft_subject_january():
    """Test subject for January."""
    line_items = [
        BillingLineItem(
            name="Test Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=500,
            ui_usage_count=0,
            usage_amount=75.0,
            platform_fee=0.0,
            total=75.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=1, year=2025, line_items=line_items)
    
    assert draft.subject == "Orderly Invoicing for January 2025"


def test_build_billing_draft_body_contains_month():
    """Test that body contains the billing month name."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    assert "June" in draft.body
    assert "2025" in draft.body


def test_build_billing_draft_body_contains_customer_name():
    """Test that body contains customer names."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
        BillingLineItem(
            name="Beta Inc",
            billing_type="UI",
            rate=0.25,
            api_usage_count=0,
            ui_usage_count=200,
            usage_amount=50.0,
            platform_fee=0.0,
            total=50.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    assert "Acme Corp" in draft.body
    assert "Beta Inc" in draft.body


def test_build_billing_draft_body_contains_totals():
    """Test that body contains correctly formatted total amounts."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
        BillingLineItem(
            name="Premium Corp",
            billing_type="API & UI",
            rate=0.25,
            api_usage_count=500,
            ui_usage_count=300,
            usage_amount=200.0,
            platform_fee=2400.0,
            total=2600.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check totals are formatted with 2 decimal places
    assert "$150.00" in draft.body or "150.00" in draft.body
    assert "$2600.00" in draft.body or "2600.00" in draft.body


def test_build_billing_draft_body_contains_billing_type():
    """Test that body contains billing type information."""
    line_items = [
        BillingLineItem(
            name="API Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
        BillingLineItem(
            name="UI Corp",
            billing_type="UI",
            rate=0.25,
            api_usage_count=0,
            ui_usage_count=200,
            usage_amount=50.0,
            platform_fee=0.0,
            total=50.0,
            proof_links=[],
            notes=None,
        ),
        BillingLineItem(
            name="Full Corp",
            billing_type="API & UI",
            rate=0.25,
            api_usage_count=500,
            ui_usage_count=300,
            usage_amount=200.0,
            platform_fee=0.0,
            total=200.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check that billing types are mentioned
    assert "API" in draft.body
    assert "UI" in draft.body


def test_build_billing_draft_body_contains_proof_links():
    """Test that body contains proof links."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[
                "proofs/2025-6/acme-corp_api_usage.csv",
                "proofs/2025-6/acme-corp_ui_exports.csv",
            ],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    assert "proofs/2025-6/acme-corp_api_usage.csv" in draft.body
    assert "proofs/2025-6/acme-corp_ui_exports.csv" in draft.body


def test_build_billing_draft_body_contains_platform_fee():
    """Test that body mentions platform fee when present."""
    line_items = [
        BillingLineItem(
            name="Premium Corp",
            billing_type="API & UI",
            rate=0.25,
            api_usage_count=1000,
            ui_usage_count=500,
            usage_amount=375.0,
            platform_fee=2400.0,
            total=2775.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check that platform fee is mentioned
    assert "2400" in draft.body or "platform" in draft.body.lower()


def test_build_billing_draft_body_contains_usage_counts():
    """Test that body contains usage count information."""
    line_items = [
        BillingLineItem(
            name="API Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
        BillingLineItem(
            name="UI Corp",
            billing_type="UI",
            rate=0.25,
            api_usage_count=0,
            ui_usage_count=200,
            usage_amount=50.0,
            platform_fee=0.0,
            total=50.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check that usage counts are mentioned (may be formatted with commas)
    assert "1,000" in draft.body or "1000" in draft.body  # API usage count
    assert "200" in draft.body  # UI usage count


def test_build_billing_draft_body_contains_rate():
    """Test that body contains rate information."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check that rate is mentioned
    assert "0.15" in draft.body or "0.25" in draft.body or "rate" in draft.body.lower()


def test_build_billing_draft_body_contains_closing():
    """Test that body contains a closing with Quintin's name."""
    line_items = [
        BillingLineItem(
            name="Acme Corp",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=[],
            notes=None,
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check for closing signature
    assert "Quintin" in draft.body


def test_build_billing_draft_empty_line_items():
    """Test that draft can be built with empty line items."""
    draft = build_billing_draft(month=6, year=2025, line_items=[])
    
    assert draft.subject == "Orderly Invoicing for June 2025"
    assert "June" in draft.body
    assert "2025" in draft.body


def test_build_billing_draft_multiple_customers():
    """Test building draft with multiple customers."""
    line_items = [
        BillingLineItem(
            name="Corp A",
            billing_type="API",
            rate=0.15,
            api_usage_count=1000,
            ui_usage_count=0,
            usage_amount=150.0,
            platform_fee=0.0,
            total=150.0,
            proof_links=["proof1.csv"],
            notes=None,
        ),
        BillingLineItem(
            name="Corp B",
            billing_type="UI",
            rate=0.25,
            api_usage_count=0,
            ui_usage_count=200,
            usage_amount=50.0,
            platform_fee=0.0,
            total=50.0,
            proof_links=["proof2.csv"],
            notes=None,
        ),
        BillingLineItem(
            name="Corp C",
            billing_type="API & UI",
            rate=0.25,
            api_usage_count=500,
            ui_usage_count=300,
            usage_amount=200.0,
            platform_fee=2400.0,
            total=2600.0,
            proof_links=["proof3.csv", "proof4.csv"],
            notes="Special notes",
        ),
    ]
    
    draft = build_billing_draft(month=6, year=2025, line_items=line_items)
    
    # Check all customers are present
    assert "Corp A" in draft.body
    assert "Corp B" in draft.body
    assert "Corp C" in draft.body
    
    # Check all proof links are present
    assert "proof1.csv" in draft.body
    assert "proof2.csv" in draft.body
    assert "proof3.csv" in draft.body
    assert "proof4.csv" in draft.body

