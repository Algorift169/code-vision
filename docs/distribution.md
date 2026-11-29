# CodeVision Distribution

## Identity

- Application: `CodeVision`
- Terminal command: `cv`
- Desktop application ID: `org.codevision.CodeVision`
- Docker image: `codevision`
- Official icon: `resources/icons/cv.png`

The executable, application name, Docker image, and desktop ID are intentionally separate identities.

## Native Installation

Requirements:

- Linux
- Python 3.10 or newer
- GTK4 and PyGObject system packages
- A Python virtual environment with system packages

Install for the current user:

```sh
make install
```

The installer copies the application and resources to `~/.local/share/codevision`, creates `~/.local/share/codevision/venv`, installs `cv` at `~/.local/bin/cv`, and registers `org.codevision.CodeVision.desktop` with the desktop environment.

Ensure `~/.local/bin` is in `PATH`:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

Launch:

```sh
cv
cv .
cv ~/Desktop/my-project
cv /absolute/path/to/project
cv ~/Desktop/my-project/main.py
```

Relative paths are resolved from the current directory. A source file opens in the editor and opens its parent directory in the Project Explorer.

Uninstall:

```sh
make uninstall
```

Uninstallation removes only CodeVision application files, `cv`, the desktop entry, and the installed icon. It does not remove user projects or general application settings.

## Desktop Launcher

The desktop entry is named `CodeVision`, uses the `Development;IDE;` categories, and uses `org.codevision.CodeVision` as both its desktop ID and hicolor icon name. The official icon is copied from `resources/icons/cv.png`; it is not regenerated or replaced.

## Docker

Build:

```sh
make dockerimg
```

If the Docker socket reports a permission error, add the current user to the Docker group once:

```sh
sudo usermod -aG docker "$USER"
```

Log out and back in, or start a new login session, then rerun `make dockerimg`. To build without changing group membership:

```sh
make dockerimg DOCKER='sudo docker'
```

Inspect or remove:

```sh
docker images codevision
make dockerinspect
make dockerclean
```

Run without GUI in a shell or automation environment:

```sh
docker run --rm codevision --help
```

Mount a project for CLI and GUI use:

```sh
docker run --rm \
  -v "$PWD:/workspace/project" \
  codevision cv /workspace/project
```

The mount remains the user's project. CodeVision does not copy or modify project files as part of startup.

### X11 on Linux

```sh
xhost +SI:localuser:$(id -un)
docker run --rm \
  -e DISPLAY="$DISPLAY" \
  -e GDK_BACKEND=x11 \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -v "$PWD:/workspace/project" \
  codevision cv /workspace/project
```

Revoke temporary X access afterward:

```sh
xhost -SI:localuser:$(id -un)
```

### Wayland on Linux

```sh
docker run --rm \
  -e WAYLAND_DISPLAY="$WAYLAND_DISPLAY" \
  -e XDG_RUNTIME_DIR=/tmp/runtime \
  -e GDK_BACKEND=wayland \
  -v "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY:/tmp/runtime/$WAYLAND_DISPLAY:rw" \
  -v "$PWD:/workspace/project" \
  codevision cv /workspace/project
```

Wayland forwarding depends on the host compositor allowing the container socket. Socket permissions and compositor-specific portals may require additional configuration.

### Windows and macOS

Docker Desktop GUI forwarding requires an X11 server or an operating-system-compatible desktop bridge, such as an X server for Windows and XQuartz for macOS. Native Wayland forwarding is not guaranteed. The container remains useful for `--help`, headless tests, and project analysis tasks that do not open GTK windows.

## Known Limitations

- Native GTK GUI support requires a Linux desktop or an explicitly configured X11/Wayland environment.
- Wayland and macOS/Windows GUI forwarding has not been guaranteed without testing the actual host display integration.
- Docker Desktop must have the host display/X server integration required for GTK4 rendering.
- Docker is distribution/development support, not a replacement for native `make install`.
