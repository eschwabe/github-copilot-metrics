from google.cloud import bigquery

class BigQueryClient:
    def __init__(self, project_id):
        self.client = bigquery.Client(project=project_id)

    def insert_data(self, table_id, data):
        table = self.client.get_table(table_id)
        errors = self.client.insert_rows_json(table, data)
        if errors:
            raise Exception(f"Failed to insert rows: {errors}")