'''
To run these tests: astro dev pytest 
'''

from pathlib import Path

import pytest
from airflow.models import DagBag

DAG_ID = "bestsellers_pipeline"
DAGS_DIR = Path(__file__).resolve().parents[1] / "dags"

@pytest.fixture(scope="module")
def dagbag():
    '''Load every file in airflow/dags/'''
    return DagBag(dag_folder=str(DAGS_DIR), include_examples=False)

@pytest.fixture(scope="module")
def dag(dagbag):
    '''Pull the bestsellers_pipeline out of  airflow/dags/'''
    return dagbag.dags.get(DAG_ID)

def test_no_import_errors(dagbag):
    '''Check that there are no import errors.'''
    assert dagbag.import_errors == {}, f"DAG import errors: {dagbag.import_errors}"

def test_dag_exists(dag):
    '''Check that the dag exists.'''
    assert dag is not None, f"DAG '{DAG_ID}' was not found"

def test_connector_id_is_set(dag):
    '''Checks the connection to Fivetran, ensuring connector id match.'''
    connector_id = dag.get_task("fivetran_sync").connector_id
    assert connector_id and connector_id != "YOUR_CONNECTOR_ID", "Set the real Fivetran connector ID"

def test_fivetran_runs_first(dag):
    '''Check that there is nothing before the Fivetran sync.'''
    assert dag.get_task("fivetran_sync").upstream_task_ids == set()

def test_dbt_tasks_run_after_fivetran(dag):
    '''Make sure that the dbt_build tasks are AFTER fivetran.'''
    dbt_ids = {t for t in dag.task_ids if t.startswith("dbt_build.")}
    assert dbt_ids, "No dbt tasks were generated"
    downstream = dag.get_task("fivetran_sync").get_flat_relative_ids(upstream=False)
    assert dbt_ids <= set(downstream), "Some dbt tasks do not depend on fivetran_sync"

@pytest.mark.parametrize("model", ["stg_bestsellers", "dim_books", "dim_authors", "bridge_book_authors", "fct_bestseller_rankings"])
def test_expected_models_present(dag, model):
    '''Each model is built.'''
    assert any(model in task_id for task_id in dag.task_ids), f"No task found for {model}"