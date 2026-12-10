import tempfile
import shutil
import os


def make_copy(repo_path):
    """Copy repo_path into a new temporary folder and return the copy's path."""
    temp_folder = tempfile.mkdtemp()
    copy_path = os.path.join(temp_folder, "repo")
    shutil.copytree(repo_path, copy_path, ignore=shutil.ignore_patterns("__pycache__"))
    return copy_path


def _safe_path(repo_path, file_path):
    """Return the full path of file_path, making sure it stays inside repo_path."""
    full_file_path = os.path.join(repo_path, file_path)

    # The model chose file_path, so make sure it stays inside the repo.
    repo_root = os.path.realpath(repo_path)
    if not os.path.realpath(full_file_path).startswith(repo_root + os.sep):
        raise ValueError(f"The file '{file_path}' is outside the repository.")

    return full_file_path


def read_repo_file(repo_path, file_path):
    """Read the contents of a file in the repo."""
    full_file_path = _safe_path(repo_path, file_path)

    if not os.path.exists(full_file_path):
        raise FileNotFoundError(f"The file '{file_path}' does not exist in the repo.")

    with open(full_file_path, "r", encoding="utf-8") as f:
        return f.read()


def apply_edit(copy_path, edit):
    """Apply an edit (the dictionary from parse_edit) to a file in the copied repo."""
    file_path = edit["file_path"]
    old_text = edit["old_text"]
    new_text = edit["new_text"]

    content = read_repo_file(copy_path, file_path)

    count = content.count(old_text)
    if count != 1:
        raise ValueError(f"The 'old_text' must appear exactly once in the file. Found {count} occurrences.")

    new_content = content.replace(old_text, new_text)

    with open(_safe_path(copy_path, file_path), "w", encoding="utf-8") as f:
        f.write(new_content)
