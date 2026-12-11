from sqlalchemy import create_engine

from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

 
key_vault_url = "https://cmpnt-failure-forcast.vault.azure.net/"
credential = DefaultAzureCredential()
client = SecretClient(vault_url=key_vault_url, credential=credential)
 
dbuser = client.get_secret("dbuser").value
dbpasswd = client.get_secret("dbpasswd").value

DB_USER = dbuser
DB_PASSWORD = dbpasswd
DB_HOST = "apac-services-db.postgres.database.azure.com"
DB_PORT = "5432"
DB_NAME = "postgres"

DATABASE_URL = (
    f"postgresql+psycopg2://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}"
    f"/{DB_NAME}"
)

engine = create_engine(
    DATABASE_URL,
    echo=False
)