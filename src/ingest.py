import os
from PyPDF2 import PdfReader


def get_resume_files(folder: str):
    files = []
    for file in os.listdir(folder):
        if file.lower().endswith(('.pdf', '.txt')):
            files.append(os.path.join(folder, file))
    return files


def extract_text(file_path: str) -> str:
    if file_path.lower().endswith('.pdf'):
        text = ""
        reader = PdfReader(file_path)
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    elif file_path.lower().endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        return ""
