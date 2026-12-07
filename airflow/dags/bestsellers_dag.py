from datetime import datetime
from pathlib import Path

from airflow import DAG
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig
from fivetran_provider_async.operators import FivetranOperator

DBT_PROJECT = Path("/usr/local/airflow/include/dbt/bestsellers_dbt_project")

with DAG(
    dag_id="bestsellers_pipeline",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
) as dag:

    fivetran_sync = FivetranOperator(
        task_id="fivetran_sync",
        connector_id="salt_travelling", # Update with your own connector id.
        fivetran_conn_id="fivetran",
    )

    dbt_build = DbtTaskGroup(
        group_id="dbt_build",
        project_config=ProjectConfig(DBT_PROJECT),
        profile_config=ProfileConfig(
            profile_name="bestsellers_dbt_project",
            target_name="dev",
            profiles_yml_filepath=DBT_PROJECT / "profiles.yml",
        ),
        execution_config=ExecutionConfig(
            dbt_executable_path="/usr/local/airflow/dbt_venv/bin/dbt",
        ),
        operator_args={"install_deps": True},
    )

    fivetran_sync >> dbt_build