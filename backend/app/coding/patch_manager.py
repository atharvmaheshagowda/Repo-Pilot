
import subprocess
from pathlib import Path, PurePosixPath, PureWindowsPath


class PatchError(Exception):
    """Raised when a patch cannot be safely applied."""


GIT_TIMEOUT = 15


def validate_patch(unified_diff: str) -> list[str]:
    """
    Validate a unified diff and return the files it modifies.
    File creation, deletion, and renaming are not supported.
    """

    if not unified_diff or not unified_diff.strip():
        raise PatchError("Patch cannot be empty.")

    lines = unified_diff.splitlines()
    changed_files = []

    for index, line in enumerate(lines):
        if not line.startswith("--- "):
            continue

        if index + 1 >= len(lines):
            raise PatchError("Patch is missing its destination file.")

        destination = lines[index + 1]

        if not destination.startswith("+++ "):
            raise PatchError("Invalid unified diff file headers.")

        source_path = line[4:].split("\t")[0].strip()
        destination_path = destination[4:].split("\t")[0].strip()

        if source_path.startswith("a/"):
            source_path = source_path[2:]

        if destination_path.startswith("b/"):
            destination_path = destination_path[2:]

        if source_path == "/dev/null" or destination_path == "/dev/null":
            raise PatchError("File creation and deletion are not supported.")

        if source_path != destination_path:
            raise PatchError("File renames are not supported.")

        for path in (source_path, destination_path):
            posix_path = PurePosixPath(path)
            windows_path = PureWindowsPath(path)

            if (
                not path
                or posix_path.is_absolute()
                or windows_path.is_absolute()
                or windows_path.drive
                or "\\" in path
                or ".." in posix_path.parts
                or path.startswith("/")
            ):
                raise PatchError(f"Unsafe file path: {path}")

        changed_files.append(destination_path)

    if not changed_files:
        raise PatchError("No modified files found in the patch.")

    return list(dict.fromkeys(changed_files))


def _run_git(args: list[str], repository: Path, patch: str | None = None):
    """Run a Git command with a timeout and captured output."""

    try:
        return subprocess.run(
            ["git", *args],
            cwd=repository,
            input=patch,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise PatchError("Git operation timed out.") from exc
    except OSError as exc:
        raise PatchError(f"Could not execute Git: {exc}") from exc


def apply_patch(repository_path: str, unified_diff: str) -> list[str]:
    """
    Safely validate and apply a unified diff using Git.
    Returns the list of modified files.
    """

    repository = Path(repository_path).resolve()

    if not repository.is_dir():
        raise PatchError("Repository directory does not exist.")

    changed_files = validate_patch(unified_diff)

    # Confirm this is a Git repository.
    check_repo = _run_git(
        ["rev-parse", "--show-toplevel"],
        repository,
    )

    if check_repo.returncode != 0:
        raise PatchError("Target directory is not a Git repository.")

    # Resolve the actual Git root.
    git_root = Path(check_repo.stdout.strip()).resolve()

    for relative_path in changed_files:
        target = repository / relative_path

        # Reject symlinks in every existing path component.
        current = repository

        for part in PurePosixPath(relative_path).parts:
            current = current / part

            if current.is_symlink():
                raise PatchError(
                    f"Symlinks are not allowed in patch targets: {relative_path}"
                )

        resolved_target = target.resolve()

        try:
            resolved_target.relative_to(git_root)
        except ValueError as exc:
            raise PatchError(
                f"File is outside the repository: {relative_path}"
            ) from exc

        if not resolved_target.is_file():
            raise PatchError(
                f"Target file does not exist: {relative_path}"
            )

        # Do not overwrite files with uncommitted changes.
        status = _run_git(
            ["status", "--porcelain", "--", relative_path],
            repository,
        )

        if status.returncode != 0:
            raise PatchError("Could not check the target file's Git status.")

        if status.stdout.strip():
            raise PatchError(
                f"Target file has uncommitted changes: {relative_path}"
            )

    # Check the patch before applying it.
    check = _run_git(
        ["apply", "--check"],
        repository,
        unified_diff,
    )

    if check.returncode != 0:
        raise PatchError(
            f"Patch validation failed: {check.stderr.strip()}"
        )

    # Apply only after all checks succeed.
    result = _run_git(
        ["apply"],
        repository,
        unified_diff,
    )

    if result.returncode != 0:
        raise PatchError(
            f"Patch application failed: {result.stderr.strip()}"
        )

    return changed_files
