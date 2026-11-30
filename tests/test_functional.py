import subprocess
import sys
from pathlib import Path

import pytest

from src.manager import Manager
from src.models import Parameters, Transfer

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_tenant_settlements_sum_to_apartment_costs():
    manager = Manager(Parameters())
    apartment_key = 'apart-polanka'
    year = 2025
    month = 1

    apartment_settlement = manager.get_settlement(apartment_key, year, month)
    tenant_settlements = manager.create_tenants_settlements(apartment_settlement)

    total_tenant_due = sum(
        settlement.total_due_pln for settlement in tenant_settlements
    )
    apartment_costs = manager.get_apartment_costs(apartment_key, year, month)

    assert total_tenant_due == pytest.approx(apartment_costs)


def test_tenant_payment_statuses_show_paid_partial_and_unpaid():
    manager = Manager(Parameters())
    manager.transfers = [
        Transfer(
            amount_pln=amount,
            date='2025-01-10',
            settlement_year=2025,
            settlement_month=1,
            tenant=tenant_key,
        )
        for tenant_key, amount in [
            ('tenant-1', 400.0),
            ('tenant-2', 100.0),
            ('tenant-3', 0.0),
        ]
    ]

    statuses = manager.get_tenant_payment_statuses('apart-polanka', 2025, 1)

    assert statuses is not None
    assert {status.tenant: status.payment_status for status in statuses} == {
        'Jan Nowak': 'paid',
        'Adam Kowalski': 'partially_paid',
        'Ewa Adamska': 'unpaid',
    }


def test_apartment_financial_summary_totals_costs_transfers_and_balance():
    manager = Manager(Parameters())
    manager.transfers = [
        Transfer(
            amount_pln=amount,
            date='2025-01-10',
            settlement_year=2025,
            settlement_month=1,
            tenant=tenant_key,
        )
        for tenant_key, amount in [
            ('tenant-1', 150.0),
            ('tenant-2', 100.0),
            ('tenant-3', 50.0),
        ]
    ]

    summary = manager.get_apartment_financial_summary('apart-polanka', 2025, 1)

    assert summary is not None
    assert summary.total_due_pln == pytest.approx(910.0)
    assert summary.total_transfers_pln == pytest.approx(300.0)
    assert summary.balance_pln == pytest.approx(610.0)


def test_get_debtors_returns_tenants_who_paid_less_than_monthly_rent():
    manager = Manager(Parameters())
    manager.transfers = [
        Transfer(
            amount_pln=amount,
            date='2025-01-10',
            settlement_year=2025,
            settlement_month=1,
            tenant=tenant_key,
        )
        for tenant_key, amount in [
            ('tenant-1', 1500.0),
            ('tenant-2', 1000.0),
        ]
    ] + [
        Transfer(
            amount_pln=200.0,
            date='2025-02-10',
            settlement_year=2025,
            settlement_month=2,
            tenant='tenant-1',
        )
    ]

    debtors = manager.get_debtors('apart-polanka', 1, 2025)

    assert debtors is not None
    assert [tenant.name for tenant in debtors] == ['Adam Kowalski', 'Ewa Adamska']


def test_main_displays_only_the_requested_apartment_settlement():
    result = subprocess.run(
        [sys.executable, 'main.py', 'apart-polanka', '2025', '1'],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    assert 'SETTLEMENT: apart-polanka, 1/2025' in result.stdout
    assert 'Total costs: 910.00 PLN' in result.stdout
    assert 'Jan Nowak' in result.stdout
    assert 'APARTMENTS' not in result.stdout
    assert 'TENANTS' not in result.stdout
