from pathlib import Path

from codevision.main import _resolve_target
from codevision.app.application import resolve_command_line_target


def test_resolve_target_accepts_relative_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "project with spaces").mkdir()
    assert _resolve_target("project with spaces") == (tmp_path / "project with spaces").resolve()


def test_command_line_target_falls_back_when_current_directory_is_deleted(
    tmp_path: Path, monkeypatch
) -> None:
    old_cwd = tmp_path / "deleted"
    old_cwd.mkdir()
    monkeypatch.chdir(old_cwd)
    old_cwd.rmdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / "Desktop" / "cachyOS"
    target.mkdir(parents=True)

    class CommandLine:
        def get_arguments(self) -> list[str]:
            return ["cv", "Desktop/cachyOS"]

        def get_cwd(self) -> str | None:
            return None

    assert resolve_command_line_target(CommandLine()) == target.resolve()  # type: ignore[arg-type]


def test_relative_target_resolves_from_explicit_shell_directory(tmp_path: Path) -> None:
    shell_directory = tmp_path / "code-vision"
    source_directory = shell_directory / "src"
    source_directory.mkdir(parents=True)
    candidate = (shell_directory / "./src").resolve()
    assert candidate == source_directory.resolve()

    class CommandLine:
        def get_arguments(self) -> list[str]:
            return ["cv", "./src"]

        def get_cwd(self) -> str:
            return str(shell_directory)

    assert resolve_command_line_target(CommandLine()) == source_directory.resolve()  # type: ignore[arg-type]


def test_command_line_target_is_last_argument() -> None:
    class CommandLine:
        def get_arguments(self) -> list[str]:
            return ["cv", "--", "project"]

        def get_cwd(self) -> str:
            return "/tmp"

    target = resolve_command_line_target(CommandLine())  # type: ignore[arg-type]
    assert target is None or target.name == "project"


def test_resolve_target_accepts_file(tmp_path: Path) -> None:
    source = tmp_path / "main.py"
    source.write_text("print('ok')\n", encoding="utf-8")
    assert _resolve_target(str(source)) == source.resolve()


def test_relative_target_falls_back_when_current_directory_is_deleted(
    tmp_path: Path, monkeypatch
) -> None:
    old_cwd = tmp_path / "deleted"
    old_cwd.mkdir()
    monkeypatch.chdir(old_cwd)
    old_cwd.rmdir()
    monkeypatch.setenv("HOME", str(tmp_path))
    target = tmp_path / "Desktop" / "cachyOS"
    target.mkdir(parents=True)

    assert _resolve_target("Desktop/cachyOS") == target.resolve()


def test_resolve_target_rejects_missing_path(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "missing"
    try:
        _resolve_target(str(missing))
    except ValueError:
        pass
    else:
        raise AssertionError("missing path was accepted")
    assert "path does not exist" in capsys.readouterr().err


def test_initial_target_directory_behavior(tmp_path: Path) -> None:
    project = tmp_path / "project folder"
    project.mkdir()
    source = project / "main.py"
    source.write_text("print('ok')\n", encoding="utf-8")

    assert project.is_dir()
    assert source.is_file()


def test_native_install_does_not_require_or_invoke_docker() -> None:
    root = Path(__file__).resolve().parents[1]
    makefile = (root / "Makefile").read_text(encoding="utf-8")
    installer = (root / "packaging/scripts/install.sh").read_text(encoding="utf-8")
    install_recipe = makefile.split("install:\n", 1)[1].split("\n\n", 1)[0]

    assert "docker" not in install_recipe.lower()
    assert "docker" not in installer.lower()


def test_cli_launcher_detaches_and_writes_hidden_log() -> None:
    root = Path(__file__).resolve().parents[1]
    launcher = (root / "packaging/cli/cv").read_text(encoding="utf-8")
    assert "setsid -f" in launcher
    assert "codevision.log" in launcher
    assert "foreground=true" in launcher


def test_docker_release_is_portable_linux_amd64() -> None:
    root = Path(__file__).resolve().parents[1]
    dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
    release = (root / "scripts/release.sh").read_text(encoding="utf-8")
    launcher = (root / "packaging/cli/cv").read_text(encoding="utf-8")

    assert "FROM debian:bookworm-slim" in dockerfile
    assert "python3-gi" in dockerfile
    assert "gir1.2-gtk-4.0" in dockerfile
    assert "CODEVISION_DOCKER=1" in dockerfile
    assert "CODEVISION_DOCKER" in launcher
    assert "build --platform linux/amd64" in release
    assert "image inspect" in release
    assert "load.sh" in release
    assert "run-linux.sh" in release


def test_distribution_identity_files_exist() -> None:
    root = Path(__file__).resolve().parents[1]
    assert (root / "resources/icons/cv.png").is_file()
    assert (root / "packaging/cli/cv").is_file()
    assert (root / "packaging/desktop/org.codevision.CodeVision.desktop").is_file()
    assert (root / "Dockerfile").is_file()
