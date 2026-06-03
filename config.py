from .db.cosmos_db_client import CosmosDBClient

class Config:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    @staticmethod
    def get_instance(cosmos_credentials=None):
        if not Config._instance:
            if not cosmos_credentials:
                raise ValueError("cosmos_credentials must be provided on the first call to get_instance().")
            Config._instance = Config(cosmos_credentials)
        return Config._instance

    def __init__(self, cosmos_credentials):
        self.cosmos_client = CosmosDBClient.get_instance(
            cosmosdb_uri=cosmos_credentials["COSMOSDB_URI"],
            cosmosdb_key=cosmos_credentials["COSMOSDB_KEY"],
            database_name=cosmos_credentials["DATABASE_NAME"],
            product_container=cosmos_credentials["CONTAINER_NAME"]
        )
