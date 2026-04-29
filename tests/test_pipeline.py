"""
Test Checkpoint 3: Complete Pipeline

Validates that student has built the complete dbt pipeline:
  - Staging layer: stg_sales (source macro + pdt_id rename), stg_product, stg_ship
  - Intermediate layer: int_orders_margin (margin calc + ref), int_orders_operational (COALESCE)
  - Mart layer: finance_days (all metrics, GROUP BY date_date, schema.yml)
"""

import pytest
from pathlib import Path
import yaml


@pytest.fixture
def project_dir():
    """Get greenweez_dbt/ directory within challenge repo."""
    challenge_dir = Path(__file__).parent.parent
    dbt_project_dir = challenge_dir / "greenweez_dbt"

    assert dbt_project_dir.exists(), (
        f"❌ greenweez_dbt/ directory not found in {challenge_dir}\n"
        f"   Did you complete Checkpoints 1 and 2 first?\n"
        f"   Run: dbt init greenweez_dbt"
    )

    return dbt_project_dir


class TestMartLayer:
    """Checkpoint 3: full pipeline — staging, intermediate, and mart models."""

    # --- Staging ---

    def test_stg_sales_exists(self, project_dir):
        """models/staging/stg_sales.sql must exist."""
        f = project_dir / "models" / "staging" / "stg_sales.sql"
        assert f.exists(), (
            "❌ models/staging/stg_sales.sql not found\n"
            "   Create a staging model for raw_gz_sales (Section 3)"
        )

    def test_stg_sales_uses_source_macro(self, project_dir):
        """stg_sales.sql must use {{ source('raw', 'raw_gz_sales') }}."""
        f = project_dir / "models" / "staging" / "stg_sales.sql"
        if not f.exists():
            pytest.skip("stg_sales.sql doesn't exist yet")
        content = f.read_text()
        assert "source(" in content and "raw_gz_sales" in content, (
            "❌ stg_sales.sql does not use the {{ source() }} macro\n"
            "   Replace hardcoded table names with {{ source('raw', 'raw_gz_sales') }}"
        )

    def test_stg_sales_renames_pdt_id(self, project_dir):
        """stg_sales.sql must rename pdt_id to products_id."""
        f = project_dir / "models" / "staging" / "stg_sales.sql"
        if not f.exists():
            pytest.skip("stg_sales.sql doesn't exist yet")
        content = f.read_text()
        assert "products_id" in content, (
            "❌ stg_sales.sql should rename 'pdt_id' to 'products_id'\n"
            "   This ensures consistent naming with raw_gz_product for downstream joins"
        )

    def test_stg_product_exists(self, project_dir):
        """models/staging/stg_product.sql must exist."""
        f = project_dir / "models" / "staging" / "stg_product.sql"
        assert f.exists(), (
            "❌ models/staging/stg_product.sql not found\n"
            "   Create a staging model for raw_gz_product (Section 3)"
        )

    def test_stg_ship_exists(self, project_dir):
        """models/staging/stg_ship.sql must exist."""
        f = project_dir / "models" / "staging" / "stg_ship.sql"
        assert f.exists(), (
            "❌ models/staging/stg_ship.sql not found\n"
            "   Create a staging model for raw_gz_ship (Section 3)"
        )

    # --- Intermediate ---

    def test_int_orders_margin_exists(self, project_dir):
        """models/intermediate/int_orders_margin.sql must exist."""
        f = project_dir / "models" / "intermediate" / "int_orders_margin.sql"
        assert f.exists(), (
            "❌ models/intermediate/int_orders_margin.sql not found\n"
            "   Create an intermediate model that calculates margin per transaction (Section 4)"
        )

    def test_int_orders_margin_calculates_margin(self, project_dir):
        """int_orders_margin.sql must contain purchase_cost and margin columns."""
        f = project_dir / "models" / "intermediate" / "int_orders_margin.sql"
        if not f.exists():
            pytest.skip("int_orders_margin.sql doesn't exist yet")
        content = f.read_text().lower()
        assert "margin" in content and "purchase_cost" in content, (
            "❌ int_orders_margin.sql must calculate 'purchase_cost' and 'margin'\n"
            "   margin = revenue - (quantity × purchase_price)"
        )

    def test_int_orders_margin_uses_ref(self, project_dir):
        """int_orders_margin.sql must reference staging models via {{ ref() }}."""
        f = project_dir / "models" / "intermediate" / "int_orders_margin.sql"
        if not f.exists():
            pytest.skip("int_orders_margin.sql doesn't exist yet")
        content = f.read_text()
        assert "ref(" in content, (
            "❌ int_orders_margin.sql must use {{ ref() }} to reference staging models\n"
            "   Never hardcode schema or table names — use ref('stg_sales') etc."
        )

    def test_int_orders_operational_exists(self, project_dir):
        """models/intermediate/int_orders_operational.sql must exist."""
        f = project_dir / "models" / "intermediate" / "int_orders_operational.sql"
        assert f.exists(), (
            "❌ models/intermediate/int_orders_operational.sql not found\n"
            "   Create an intermediate model that adds shipping and calculates operational margin (Section 4)"
        )

    def test_int_orders_operational_calculates_operational_margin(self, project_dir):
        """int_orders_operational.sql must contain operational_margin."""
        f = project_dir / "models" / "intermediate" / "int_orders_operational.sql"
        if not f.exists():
            pytest.skip("int_orders_operational.sql doesn't exist yet")
        content = f.read_text().lower()
        assert "operational_margin" in content, (
            "❌ int_orders_operational.sql must calculate 'operational_margin'\n"
            "   operational_margin = margin - ship_cost"
        )

    def test_int_orders_operational_handles_null_ship_cost(self, project_dir):
        """int_orders_operational.sql should use COALESCE to handle missing ship_cost."""
        f = project_dir / "models" / "intermediate" / "int_orders_operational.sql"
        if not f.exists():
            pytest.skip("int_orders_operational.sql doesn't exist yet")
        content = f.read_text().lower()
        assert "coalesce" in content, (
            "❌ int_orders_operational.sql should use COALESCE to handle NULL ship_cost\n"
            "   Not every order has shipping data — COALESCE(ship_cost, 0) prevents NULL margins"
        )

    # --- Mart ---

    def test_finance_days_exists(self, project_dir):
        """models/marts/finance_days.sql must exist."""
        f = project_dir / "models" / "marts" / "finance_days.sql"
        assert f.exists(), (
            "❌ models/marts/finance_days.sql not found\n"
            "   Create the finance_days mart model (Section 5)"
        )

    def test_finance_days_has_required_metrics(self, project_dir):
        """finance_days.sql must contain all required financial metrics."""
        f = project_dir / "models" / "marts" / "finance_days.sql"
        if not f.exists():
            pytest.skip("finance_days.sql doesn't exist yet")
        content = f.read_text().lower()
        required = [
            ("nb_transactions", "count of distinct orders"),
            ("revenue", "total revenue"),
            ("average_basket", "average order value"),
            ("purchase_cost", "total purchase cost"),
            ("margin", "gross margin"),
            ("margin_percent", "gross margin as a percentage of revenue"),
            ("operational_margin", "operational margin"),
            ("operational_margin_percent", "operational margin as a percentage of revenue"),
        ]
        for col, description in required:
            assert col in content, (
                f"❌ finance_days.sql is missing '{col}' ({description})\n"
                f"   The finance team needs all metrics from the brief"
            )

    def test_finance_days_groups_by_date(self, project_dir):
        """finance_days.sql must aggregate to daily grain with GROUP BY date_date."""
        f = project_dir / "models" / "marts" / "finance_days.sql"
        if not f.exists():
            pytest.skip("finance_days.sql doesn't exist yet")
        content = f.read_text().lower()
        assert "group by" in content and "date_date" in content, (
            "❌ finance_days.sql must GROUP BY date_date to aggregate to daily grain\n"
            "   Without GROUP BY, you'll get one row per transaction instead of per day"
        )

    def test_marts_schema_yml_exists(self, project_dir):
        """models/marts/schema.yml must exist and document finance_days."""
        schema = project_dir / "models" / "marts" / "schema.yml"
        assert schema.exists(), (
            "❌ models/marts/schema.yml not found\n"
            "   Create schema.yml to document the finance_days model and its columns (Section 5)"
        )
        with open(schema) as f:
            config = yaml.safe_load(f)
        model_names = [m.get("name") for m in config.get("models", [])]
        assert "finance_days" in model_names, (
            "❌ finance_days is not documented in models/marts/schema.yml\n"
            "   Add a models entry for finance_days with column descriptions"
        )
