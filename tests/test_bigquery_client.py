import unittest
from unittest.mock import patch, MagicMock
from src.bigquery.client import BigQueryClient

class TestBigQueryClient(unittest.TestCase):

    @patch('src.bigquery.client.bigquery.Client')
    def test_insert_data(self, mock_client):
        # Arrange
        mock_table = MagicMock()
        mock_client.return_value.get_table.return_value = mock_table
        mock_client.return_value.insert_rows_json.return_value = []
        bigquery_client = BigQueryClient('test-project')
        table_id = 'project.dataset.table'
        data = [{'column1': 'value1', 'column2': 'value2'}]

        # Act
        bigquery_client.insert_data(table_id, data)

        # Assert
        mock_client.return_value.insert_rows_json.assert_called_once_with(mock_table, data)

if __name__ == '__main__':
    unittest.main()