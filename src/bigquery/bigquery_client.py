from google.cloud import bigquery
from typing import List, Dict

class BigQueryClient:
    # ...existing code...

    def insert_metrics(self, metrics: List[Dict]):
        client = bigquery.Client()
        dataset_id = 'your_dataset_id'
        table_id = 'metrics_daily'

        for metric in metrics:
            rows_to_insert = [
                {
                    "date": metric["date"],
                    "total_active_users": metric.get("total_active_users", 0),
                    "total_engaged_users": metric.get("total_engaged_users", 0)
                }
            ]
            errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
            if errors:
                print(f"Encountered errors while inserting rows: {errors}")

            if "copilot_ide_code_completions" in metric:
                self.insert_ide_code_completions(client, dataset_id, metric["copilot_ide_code_completions"], metric["date"])

            if "copilot_ide_chat" in metric:
                self.insert_ide_chat(client, dataset_id, metric["copilot_ide_chat"], metric["date"])

            if "copilot_dotcom_chat" in metric:
                self.insert_dotcom_chat(client, dataset_id, metric["copilot_dotcom_chat"], metric["date"])

            if "copilot_dotcom_pull_requests" in metric:
                self.insert_pull_requests(client, dataset_id, metric["copilot_dotcom_pull_requests"], metric["date"])

    def insert_ide_code_completions(self, client, dataset_id, completions, date):
        table_id = 'ide_code_completions'
        rows_to_insert = [
            {
                "metrics_id": date,
                "total_engaged_users": completions.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert languages
        for language in completions.get("languages", []):
            self.insert_ide_code_completion_languages(client, dataset_id, language, date)

        # Insert editors
        for editor in completions.get("editors", []):
            self.insert_ide_code_completion_editors(client, dataset_id, editor, date)

    def insert_ide_code_completion_languages(self, client, dataset_id, language, date):
        table_id = 'ide_code_completion_languages'
        rows_to_insert = [
            {
                "code_completion_id": date,
                "name": language["name"],
                "total_engaged_users": language.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

    def insert_ide_code_completion_editors(self, client, dataset_id, editor, date):
        table_id = 'ide_code_completion_editors'
        rows_to_insert = [
            {
                "code_completion_id": date,
                "name": editor["name"],
                "total_engaged_users": editor.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert models
        for model in editor.get("models", []):
            self.insert_ide_code_completion_models(client, dataset_id, model, date)

    def insert_ide_code_completion_models(self, client, dataset_id, model, date):
        table_id = 'ide_code_completion_models'
        rows_to_insert = [
            {
                "editor_id": date,
                "name": model["name"],
                "is_custom_model": model.get("is_custom_model", False),
                "custom_model_training_date": model.get("custom_model_training_date"),
                "total_engaged_users": model.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert language metrics
        for language in model.get("languages", []):
            self.insert_ide_code_completion_language_metrics(client, dataset_id, language, date)

    def insert_ide_code_completion_language_metrics(self, client, dataset_id, language, date):
        table_id = 'ide_code_completion_language_metrics'
        rows_to_insert = [
            {
                "model_id": date,
                "name": language["name"],
                "total_engaged_users": language.get("total_engaged_users", 0),
                "total_code_suggestions": language.get("total_code_suggestions", 0),
                "total_code_acceptances": language.get("total_code_acceptances", 0),
                "total_code_lines_suggested": language.get("total_code_lines_suggested", 0),
                "total_code_lines_accepted": language.get("total_code_lines_accepted", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

    def insert_ide_chat(self, client, dataset_id, chat, date):
        table_id = 'ide_chat'
        rows_to_insert = [
            {
                "metrics_id": date,
                "total_engaged_users": chat.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert editors
        for editor in chat.get("editors", []):
            self.insert_ide_chat_editors(client, dataset_id, editor, date)

    def insert_ide_chat_editors(self, client, dataset_id, editor, date):
        table_id = 'ide_chat_editors'
        rows_to_insert = [
            {
                "chat_id": date,
                "name": editor["name"],
                "total_engaged_users": editor.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert models
        for model in editor.get("models", []):
            self.insert_ide_chat_models(client, dataset_id, model, date)

    def insert_ide_chat_models(self, client, dataset_id, model, date):
        table_id = 'ide_chat_models'
        rows_to_insert = [
            {
                "editor_id": date,
                "name": model["name"],
                "is_custom_model": model.get("is_custom_model", False),
                "custom_model_training_date": model.get("custom_model_training_date"),
                "total_engaged_users": model.get("total_engaged_users", 0),
                "total_chats": model.get("total_chats", 0),
                "total_chat_insertion_events": model.get("total_chat_insertion_events", 0),
                "total_chat_copy_events": model.get("total_chat_copy_events", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

    def insert_dotcom_chat(self, client, dataset_id, chat, date):
        table_id = 'dotcom_chat'
        rows_to_insert = [
            {
                "metrics_id": date,
                "total_engaged_users": chat.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert models
        for model in chat.get("models", []):
            self.insert_dotcom_chat_models(client, dataset_id, model, date)

    def insert_dotcom_chat_models(self, client, dataset_id, model, date):
        table_id = 'dotcom_chat_models'
        rows_to_insert = [
            {
                "dotcom_chat_id": date,
                "name": model["name"],
                "is_custom_model": model.get("is_custom_model", False),
                "custom_model_training_date": model.get("custom_model_training_date"),
                "total_engaged_users": model.get("total_engaged_users", 0),
                "total_chats": model.get("total_chats", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

    def insert_pull_requests(self, client, dataset_id, pr, date):
        table_id = 'pull_requests'
        rows_to_insert = [
            {
                "metrics_id": date,
                "total_engaged_users": pr.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert repositories
        for repo in pr.get("repositories", []):
            self.insert_pull_request_repositories(client, dataset_id, repo, date)

    def insert_pull_request_repositories(self, client, dataset_id, repo, date):
        table_id = 'pull_request_repositories'
        rows_to_insert = [
            {
                "pull_request_id": date,
                "name": repo["name"],
                "total_engaged_users": repo.get("total_engaged_users", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")

        # Insert models
        for model in repo.get("models", []):
            self.insert_pull_request_models(client, dataset_id, model, date)

    def insert_pull_request_models(self, client, dataset_id, model, date):
        table_id = 'pull_request_models'
        rows_to_insert = [
            {
                "repository_id": date,
                "name": model["name"],
                "is_custom_model": model.get("is_custom_model", False),
                "custom_model_training_date": model.get("custom_model_training_date"),
                "total_engaged_users": model.get("total_engaged_users", 0),
                "total_pr_summaries_created": model.get("total_pr_summaries_created", 0)
            }
        ]
        errors = client.insert_rows_json(f"{dataset_id}.{table_id}", rows_to_insert)
        if errors:
            print(f"Encountered errors while inserting rows: {errors}")
