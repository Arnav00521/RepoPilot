import tempfile
import shutil
import os

def make_copy(repo_path):
    """Copy repo_path into a new temporary folder and return the copy's path."""
    temp_folder = tempfile.mkdtemp()
    copy_path = os.path.join(temp_folder, "repo")
    shutil.copytree(repo_path, copy_path, ignore=shutil.ignore_patterns("__pycache__"))
    return copy_path

def apply_edit(copy_path, edit):
    """Apply an edit (the dictionary from parse_edit) to a file in the copied repo."""
    file_path = edit["file_path"]
    old_text = edit["old_text"]
    new_text = edit["new_text"]

    full_file_path = os.path.join(copy_path, file_path)

    # The model chose file_path, so make sure it stays inside the copy.
    copy_root = os.path.realpath(copy_path)
    if not os.path.realpath(full_file_path).startswith(copy_root + os.sep):
        raise ValueError(f"The file '{file_path}' is outside the repository.")

    if not os.path.exists(full_file_path):
        raise FileNotFoundError(f"The file '{file_path}' does not exist in the copied repo.")

    with open(full_file_path, "r", encoding="utf-8") as f:
        content = f.read()

    count = content.count(old_text)
    if count != 1:
        raise ValueError(f"The 'old_text' must appear exactly once in the file. Found {count} occurrences.")

    new_content = content.replace(old_text, new_text)

    with open(full_file_path, "w", encoding="utf-8") as f:
        f.write(new_content)