import subprocess
from pathlib import Path

from minimal_rag.application.ports import DocumentError


def extract_pages(filename: str, content: bytes) -> list[tuple[int | None, str]]:
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        try:
            extracted = subprocess.run(
                ["pdftotext", "-layout", "-", "-"],
                input=content,
                capture_output=True,
                check=True,
                timeout=20,
            ).stdout.decode("utf-8")
        except (subprocess.SubprocessError, UnicodeDecodeError) as error:
            raise DocumentError("The PDF could not be read.") from error
        return list(enumerate(extracted.split("\f"), start=1))
    if extension == ".txt":
        try:
            return [(None, content.decode("utf-8-sig"))]
        except UnicodeDecodeError as error:
            raise DocumentError("Text files must use UTF-8.") from error
    raise DocumentError("Upload a PDF or TXT file.")
