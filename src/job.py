import yaml


def load_job(file_path: str) -> dict:
    with open(file_path, 'r', encoding='utf-8') as f:
        job = yaml.safe_load(f)
    return job
