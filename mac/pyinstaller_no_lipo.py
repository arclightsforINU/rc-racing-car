"""PyInstaller workaround for Macs where Apple's lipo is license-blocked.

PyInstaller only needs lipo here to extract one architecture from a universal
Mach-O file. macholib already parses the fat header, so copying the selected
slice produces the same thin binary without invoking the Xcode command-line
tool.
"""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

from macholib.MachO import MachO
from macholib import util as macholib_util
from PyInstaller.utils import osx as osxutils


COPY_BUFFER_SIZE = 1024 * 1024


def convert_binary_to_thin_arch(filename, thin_arch, output_filename=None):
    source = Path(filename)
    destination = Path(output_filename or filename)
    executable = MachO(str(source))
    matching_headers = [
        header
        for header in executable.headers
        if osxutils._get_arch_string(header.header) == thin_arch
    ]
    if len(matching_headers) != 1:
        available = [
            osxutils._get_arch_string(header.header)
            for header in executable.headers
        ]
        raise SystemError(
            f"Cannot extract {thin_arch!r} from {source}; available: {available}"
        )

    header = matching_headers[0]
    source_mode = stat.S_IMODE(source.stat().st_mode)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", dir=destination.parent
    )
    try:
        with source.open("rb") as source_file, os.fdopen(
            file_descriptor, "wb"
        ) as destination_file:
            source_file.seek(header.offset)
            remaining = header.size
            while remaining:
                chunk = source_file.read(min(COPY_BUFFER_SIZE, remaining))
                if not chunk:
                    raise SystemError(
                        f"Unexpected end of file while extracting {thin_arch} "
                        f"from {source}"
                    )
                destination_file.write(chunk)
                remaining -= len(chunk)
        os.chmod(temporary_name, source_mode)
        os.replace(temporary_name, destination)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def rewrite_absolute_dylib_paths(filename, target_rpath):
    """Rewrite non-system absolute dependencies without install_name_tool."""
    executable = MachO(filename)
    exemptions = (
        "/Library/Frameworks/Tcl.framework/",
        "/Library/Frameworks/Tk.framework/",
    )
    normalized_filename = os.path.normpath(filename)

    def change_path(path):
        if os.path.normpath(path) == normalized_filename:
            return f"@rpath/{Path(filename).name}"
        if macholib_util.in_system_path(path) or path.startswith(exemptions):
            return None
        if path.startswith("/"):
            return str(Path(target_rpath) / Path(path).name)
        return None

    if executable.rewriteLoadCommands(change_path):
        with open(filename, "rb+") as binary_file:
            executable.write(binary_file)


def install():
    osxutils.convert_binary_to_thin_arch = convert_binary_to_thin_arch
    osxutils.set_dylib_dependency_paths = rewrite_absolute_dylib_paths
