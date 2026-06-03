from azure.cosmos import CosmosClient, PartitionKey

class CosmosDBClient:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self,
                 cosmosdb_uri: str,
                 cosmosdb_key: str,
                 database_name: str,
                 product_container: str):
        if not hasattr(self, 'initialized'):
            self.initialized = True

            # Initialize Cosmos client
            self.cosmos_client = CosmosClient(cosmosdb_uri, credential=cosmosdb_key, connection_verify=False)

            # Set database
            self.database = self.cosmos_client.create_database_if_not_exists(id=database_name)

            # Set product container
            self.product_container = self.database.create_container_if_not_exists(
                id=product_container,
                partition_key=PartitionKey(path='/id'),
                offer_throughput=400
            )

    @staticmethod
    def get_instance(
            cosmosdb_uri: str,
            cosmosdb_key: str,
            database_name: str,
            product_container: str):
        if not CosmosDBClient._instance:
            CosmosDBClient._instance = CosmosDBClient(
                cosmosdb_uri,
                cosmosdb_key,
                database_name,
                product_container
            )
        return CosmosDBClient._instance
