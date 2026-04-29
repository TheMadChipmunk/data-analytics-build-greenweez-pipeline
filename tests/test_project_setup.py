"""
Test Checkpoint 1: Project Setup

Validates that student has:
- Created greenweez_dbt/ with dbt init
- Created staging/, intermediate/, and marts/ model directories
- Configured dbt_project.yml with folder-level materialization for all three layers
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
        f"   Did you run `dbt init greenweez_dbt` from this challenge directory?\n"
        f"   Run: dbt init greenweez_dbt"
    )

    return dbt_project_dir


@pytest.fixture
def dbt_project_yml(project_dir):
    """Load and parse dbt_project.yml."""
    path = project_dir / "dbt_project.yml"
    assert path.exists(), (
        "❌ dbt_project.yml not found\n"
        "   This is created automatically by `dbt init`. Did you run it?"
    )
    with open(path) as f:
        return yaml.safe_load(f)


class TestProjectSetup:
    """Checkpoint 1: project initialised and folder-level config in place."""

    def test_staging_folder_exists(self, project_dir):
        """models/staging/ directory must exist."""
        staging = project_dir / "models" / "staging"
        assert staging.exists(), (
            "❌ models/staging/ not found\n"
            "   Run: mkdir -p greenweez_dbt/models/staging"
        )

    def test_intermediate_folder_exists(self, project_dir):
        """models/intermediate/ directory must exist."""
        intermediate = project_dir / "models" / "intermediate"
        assert intermediate.exists(), (
            "❌ models/intermediate/ not found\n"
            "   Run: mkdir -p greenweez_dbt/models/intermediate"
        )

    def test_marts_folder_exists(self, project_dir):
        """models/marts/ directory must exist."""
        marts = project_dir / "models" / "marts"
        assert marts.exists(), (
            "❌ models/marts/ not found\n"
            "   Run: mkdir -p greenweez_dbt/models/marts"
        )

    def test_dbt_project_yml_has_folder_level_materialization(self, dbt_project_yml):
        """dbt_project.yml must configure materialization for all three layers."""
        project_name = dbt_project_yml.get("name", "")
        models_config = dbt_project_yml.get("models", {})

        assert project_name in models_config, (
            f"❌ No project-level models config found in dbt_project.yml\n"
            f"   Add a 'models:' section with your project name '{project_name}'"
        )

        proj = models_config[project_name]

        for layer in ("staging", "intermediate", "marts"):
            assert layer in proj, (
                f"❌ No '{layer}' section under models.{project_name} in dbt_project.yml\n"
                f"   Add folder-level config for {layer} with +materialized and +schema"
            )
            layer_cfg = proj[layer]
            has_mat = "+materialized" in layer_cfg or "materialized" in layer_cfg
            assert has_mat, (
                f"❌ '{layer}' layer is missing '+materialized' in dbt_project.yml\n"
                f"   Add: +materialized: view  (or table for marts)"
            )
            has_schema = "+schema" in layer_cfg or "schema" in layer_cfg
            assert has_schema, (
                f"❌ '{layer}' layer is missing '+schema' in dbt_project.yml\n"
                f"   Add: +schema: {layer}"
            )

        marts_mat = (
            proj.get("marts", {}).get("+materialized")
            or proj.get("marts", {}).get("materialized")
        )
        assert marts_mat == "table", (
            f"❌ marts layer should be materialized as 'table', got: {marts_mat}\n"
            f"   Change to: +materialized: table"
        )
