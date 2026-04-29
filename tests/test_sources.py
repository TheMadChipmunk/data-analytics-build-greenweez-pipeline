"""
Test Checkpoint 2: Sources Definition

Validates that student has:
- Created models/staging/sources.yml
- Defined a source named 'raw'
- Declared all three Greenweez source tables
- Added descriptions to all tables and columns
- Added a uniqueness test on products_id in raw_gz_product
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
        f"   Did you complete Checkpoint 1 first?\n"
        f"   Run: dbt init greenweez_dbt"
    )

    return dbt_project_dir


@pytest.fixture
def sources_yml(project_dir):
    """Load and parse models/staging/sources.yml."""
    path = project_dir / "models" / "staging" / "sources.yml"
    assert path.exists(), (
        "❌ models/staging/sources.yml not found\n"
        "   Did you create and save models/staging/sources.yml? (Section 2)\n"
        "   Create the file in VS Code: code greenweez_dbt/models/staging/sources.yml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


class TestSources:
    """Checkpoint 2: sources.yml documents all three Greenweez source tables."""

    def test_sources_yml_has_raw_source(self, sources_yml):
        """sources.yml must define a source named 'raw'."""
        sources = sources_yml.get("sources", [])
        names = [s.get("name") for s in sources]
        assert "raw" in names, (
            f"❌ No source named 'raw' in sources.yml\n"
            f"   Found sources: {names}\n"
            f"   The source must be named 'raw' to match {{{{ source('raw', ...) }}}} in your models"
        )

    def test_all_three_tables_defined(self, sources_yml):
        """sources.yml must define raw_gz_sales, raw_gz_product, and raw_gz_ship."""
        raw_source = next(
            (s for s in sources_yml.get("sources", []) if s.get("name") == "raw"), {}
        )
        tables = [t.get("name") for t in raw_source.get("tables", [])]
        required = {"raw_gz_sales", "raw_gz_product", "raw_gz_ship"}
        missing = required - set(tables)
        assert not missing, (
            f"❌ Missing tables in sources.yml: {sorted(missing)}\n"
            f"   Found: {tables}\n"
            f"   All three Greenweez source tables must be declared"
        )

    def test_all_tables_have_descriptions(self, sources_yml):
        """Every source table must have a non-empty description."""
        raw_source = next(
            (s for s in sources_yml.get("sources", []) if s.get("name") == "raw"), {}
        )
        for table in raw_source.get("tables", []):
            desc = table.get("description", "").strip()
            assert desc, (
                f"❌ Source table '{table.get('name')}' has no description\n"
                f"   Replace the empty description with a meaningful one"
            )

    def test_all_columns_have_descriptions(self, sources_yml):
        """Every column in every source table must have a non-empty description."""
        raw_source = next(
            (s for s in sources_yml.get("sources", []) if s.get("name") == "raw"), {}
        )
        for table in raw_source.get("tables", []):
            for col in table.get("columns", []):
                desc = col.get("description", "").strip()
                assert desc, (
                    f"❌ Column '{col.get('name')}' in '{table.get('name')}' has no description\n"
                    f"   Replace every empty description with a meaningful one"
                )

    def test_primary_keys_have_uniqueness_tests(self, sources_yml):
        """products_id in raw_gz_product should have a unique test."""
        raw_source = next(
            (s for s in sources_yml.get("sources", []) if s.get("name") == "raw"), {}
        )
        product_table = next(
            (t for t in raw_source.get("tables", []) if t.get("name") == "raw_gz_product"), {}
        )
        pk_col = next(
            (c for c in product_table.get("columns", []) if c.get("name") == "products_id"), {}
        )
        tests = pk_col.get("tests", [])
        has_unique = any(
            (t == "unique" or (isinstance(t, dict) and "unique" in t))
            for t in tests
        )
        assert has_unique, (
            "❌ 'products_id' in raw_gz_product should have a 'unique' test\n"
            "   It's the primary key — duplicates would break downstream joins"
        )
