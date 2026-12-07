# International Bestsellers Dashboard

The objective of this project was to construct an entire end to end pipeline for the sake of a dashboard, written in streamlit, leveraging standard data warehousing/engineering tools. Airflow orchestrates the data engineering pipeline. Fivetran is used to connect the raw data, stored in an AWS S3 bucket, to Snowflake. Then, dbt is utilized for data cleaning, transformation, and loading. Lastly, a streamlit app renders some visuals. 

## Repository Structure
```
C:.
│   .dockerignore
│   .env
│   .gitignore
│   airflow_settings.yaml
│   Dockerfile
│   packages.txt
│   README.md
│   requirements.txt
│
├───.astro
│       config.yaml
│       config.yaml.lock
│       dag_integrity_exceptions.txt
│       test_dag_integrity_default.py
│
├───dags
│       .airflowignore
│       bestsellers_dag.py
│
├───include
│   │   rsa_example.txt # Modify accordingly and rename to rsa_key.p8
│   │
│   └───dbt
│       └───bestsellers_dbt_project
│           │   .gitignore
│           │   .user.yml
│           │   dbt_project.yml
│           │   package-lock.yml
│           │   packages.yml
│           │   profiles_example.yml # Modify and rename to profiles.yml
│           │
│           └───models
│               ├───intermediate
│               │       int_book_authors.sql
│               │       schema.yaml
│               │
│               ├───marts
│               │       bridge_author_nationalities.sql
│               │       bridge_book_authors.sql
│               │       dim_authors.sql
│               │       dim_books.sql
│               │       dim_countries.sql
│               │       fct_bestseller_rankings.sql
│               │       schema.yaml
│               │
│               └───staging
│                       schema.yaml
│                       stg_bestsellers.sql
│
├───plugins
└───tests
        test_bestsellers_dag.py
```

## Set Up 

### General Configuration
1. The raw data can be found [here](https://www.kaggle.com/datasets/mnkaggler/international-bestselling-books-market-trends). Download this locally.
2. Additionally, generate public/private rsa keys locally, note the location of this key. 
    * openssl genpkey -algorithm RSA -out rsa_key.p8 -pkeyopt rsa_keygen_bits:2048
    * openssl rsa -pubout -in rsa_key.p8 -out rsa_key.pub
3. Configure Snowflake using the public key from above. Create a new db called `NU_FIVETRAN_DB`.

### Extract
1. Load into an S3 bucket the raw data. Note the name of the bucket and the associate identifiers after uploading the raw dataset, including the name of the dataset in S3.
2. Create/login to Fivetran. Then, configure the connection and destination.
    * **Connection**: The first part is creating a connection to the S3 instance. Follow the instructions and utilize the keys to authenticate this connection.
    * **Destination**: This is to be the Snowflake warehouse you have configured, follow the instructions as outlined, when prompted for the key paste the entire private key string including the begin and end portions.

### Load & Transform
1. Configure the dbt files. Primarily, edit `airflow/include/dbt/bestsellers_dbt_project/profiles_example.py`. Follow the instructions listed and rename to `profiles.yml`. 
2. In the same `include` directory, be sure to paste your private key into `rsa_example.txt`, be sure to follow the instructions in the provided file including renaming the file and changing its extension. 

### Running the Pipeline
1. What remains now is ensuring that Airflow can sync Fivetran. 
2. Generate a new API key underneath the Account tab on Fivetran by selecting `API Key`. Be sure to safely store these 3 keys.
3. Start up the docker engine, open docker desktop to ensure it is running.
4. Run `astro dev start` inside `/airflow`. This will open the Airflow UI on your browser. 
5. On the browser UI, navigate to `admin > connections` and click the `+` button, choosing `Fivetran` as connection type and `fivetran` as connection id (Case sensitive, so ensure lowercase). The `login` field is the key from Fivetran and the `password` field is the secret from Fivetran. 
6. Head back to your Fivetran UI, navigate to connections, and select the connection from S3 where you stored the raw data. Looking at the URL, which looks like `https://fivetran.com/dashboard/connections/<your_connector_id>/status?groupId=aground_busily&service=s3`, note the connector id. In your local version of this repo, head to `airflow/dags/bestsellers_dag.py`, and on line 19 replace the connector id with this string. 
7. With this all in place, you can now trigger the pipeline under the `dag` tab on the Airflow UI. If you would like to run tests on the DAG, locally, whilst inside the `airflow` directory, run `astro dev pytest`. To close Airflow, `astro dev stop`. 

### Dashboard
1. Airflow will extract the data from S3 and load into Snowflake using Fivetran, whereby dbt will then transform the data into its final form. At this point, we can begin using our cleaned data, namely for dashboards.
2. Using `cd` commands, navigate into the `streamlit` directory.
3. Create a virtual environment and activate it. 
    * Windows: `python -m venv venv` then to activate inside powershell, `./venv/scripts/Activate.ps1`
    * MacOS/Linux: `python -m venv venv` then to activate, `source venv/bin/activate`
4. Install all the necessary requirements, `pip install -r requirements.txt`.
5. Edit `.streamlit/secrets_edit.toml` accordingly, to ensure data retrieval from Snowflake. Rename this file to `secrets.toml`. 
6. Open the dashboard and explore using `streamlit run app.py`!