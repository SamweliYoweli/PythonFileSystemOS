import socket  # Provides the TCP listening and client sockets.
import shutil  # Copies and removes files and directory trees.
import stat  # Identifies regular files when calculating sizes.

from protocol import send_message, receive_message  # Uses framed messages.
from pathlib import Path  # Provides safe, portable path operations.


class FileSystem:
    """Implements filesystem commands within one client's virtual root."""

    def __init__(self, root_dir):
        # Resolve the shared export root to an absolute canonical path.
        self.root_dir = Path(root_dir).resolve()
        # Each client starts in the export root.
        self.current_dir = self.root_dir

    def get_safe_path(self, user_path):
        """Convert a virtual path to a validated host path."""

        # Normalize Windows separators and reject unsafe null-byte paths.
        user_path = str(user_path).replace("\\", "/")
        if "\x00" in user_path:
            raise ValueError("Path contains a null character")

        # Start absolute paths at the virtual root and relative paths at cwd.
        depth = 0 if user_path.startswith("/") else len(
            self.current_dir.relative_to(self.root_dir).parts
        )
        # Track path depth to reject attempts to walk above the virtual root.
        for component in user_path.split("/"):
            # Empty and current-directory components do not change depth.
            if component in ("", "."):
                continue
            # A parent component moves one level toward the root.
            if component == "..":
                # Reject a parent component that would leave the export root.
                if depth == 0:
                    raise PermissionError(
                        "Access denied: path is outside the export root"
                    )
                depth -= 1
            else:
                # A normal component moves one level deeper.
                depth += 1

        # Interpret virtual absolute paths relative to the export root.
        if user_path.startswith("/"):
            target = self.root_dir / user_path.lstrip("/")
        else:
            # Interpret relative paths relative to this client's cwd.
            target = self.current_dir / user_path

        # Resolve dot components and symbolic links before checking containment.
        target = target.resolve()

        # Prevent symlinks or other resolution tricks from escaping the root.
        if not target.is_relative_to(self.root_dir):
            raise PermissionError("Access denied: "
                                  "path is outside the export root"
            )

        # Return the validated absolute host path.
        return target

    def get_directory_size(self, directory):
        """Return the total size of regular files below a directory."""
        # Start the accumulated byte count at zero.
        total_size = 0

        # Walk through every descendant of the directory.
        for item in directory.rglob("*"):
            # Inspect metadata without following symbolic links.
            item_info = item.lstat()
            # Add only regular-file sizes, not directory or link metadata.
            if stat.S_ISREG(item_info.st_mode):
                total_size += item_info.st_size
        # Return the total number of file bytes.
        return total_size

    def mkdir(self, name):
        """Create one new directory."""
        # Validate the requested directory path.
        new_dir = self.get_safe_path(name)
        # mkdir fails clearly if the parent is missing or target exists.
        new_dir.mkdir()
        # Return user-facing success text.
        return(f"Directory created: {name}")

    def create(self, filename):
        """Create one new empty file."""
        # Validate the requested file path.
        file_path = self.get_safe_path(filename)
        # exist_ok=False prevents accidentally replacing an existing file.
        file_path.touch(exist_ok=False)
        # Return user-facing success text.
        return(f"File created: {filename}")

    def write(self, filename, content):
        """Replace an existing regular file's contents."""
        # Validate the requested file path.
        file_path = self.get_safe_path(filename)
        # Require create to be used before write.
        if not file_path.exists():
            raise FileNotFoundError("File does not exist")
        # Do not write text into a directory.
        if not file_path.is_file():
            raise IsADirectoryError("Path is not a file")
        # Replace the file contents using UTF-8 encoding.
        file_path.write_text(content, encoding="utf-8")
        # Return user-facing success text.
        return f"File written: {filename}"

    def read(self, filename):
        """Return the UTF-8 contents of an existing regular file."""
        # Validate the requested file path.
        file_path = self.get_safe_path(filename)
        # Report a missing file explicitly.
        if not file_path.exists():
            raise FileNotFoundError("File does not exist")
        # Reject directories as file inputs.
        if not file_path.is_file():
            raise IsADirectoryError("Path is not a file")
        # Read and return the complete file contents.
        return file_path.read_text(encoding="utf-8")

    def ls(self, path="."):
        """List entries in a directory with type and size information."""
        # Resolve the requested directory, defaulting to the current directory.
        directory = self.get_safe_path(path)
        # A missing path cannot be listed.
        if not directory.exists():
            raise FileNotFoundError("Directory does not exist")
        # A regular file cannot be listed as a directory.
        if not directory.is_dir():
            raise NotADirectoryError("Current location is not a directory")
        # Store formatted entry descriptions for the final response.
        entries = []

        # Sort entries for stable, predictable output.
        for item in sorted(directory.iterdir()):
            # Identify symbolic links before checking directory status.
            if item.is_symlink():
                item_type = "Link"
            elif item.is_dir():
                item_type = "Directory"
            else:
                item_type = "File"

            # Directories report recursive regular-file size.
            if item.is_dir() and not item.is_symlink():
                item_size = self.get_directory_size(item)
            else:
                # Files and links report their own metadata size.
                item_size = item.lstat().st_size

            # Add one human-readable line for this entry.
            entries.append(
                f"{item_type}: {item.name} | Size: {item_size} bytes"
            )

        # Give an explicit response for an empty directory.
        if not entries:
            return "Directory is empty."

        # Join all entry lines into one protocol response.
        return "\n".join(entries)

    def cd(self, path):
        """Change this client's current working directory."""
        # Resolve the destination within the export root.
        new_path = self.get_safe_path(path)
        # Reject nonexistent destinations.
        if not new_path.exists():
            raise FileNotFoundError("Directory does not exist")
        # Reject files as directory destinations.
        if not new_path.is_dir():
            raise NotADirectoryError("Path is not a directory")
        # Store the new client-specific working directory.
        self.current_dir = new_path
        # Confirm the resulting virtual working directory.
        return f"Changed directory to {self.pwd()}"

    def pwd(self):
        """Return the current directory using virtual '/' notation."""
        # Express cwd relative to the export root.
        current_path = self.get_safe_path("").relative_to(self.root_dir)
        # Represent the export root as exactly '/'.
        if current_path == Path(""):
            return "/"
        else:
            # Convert the relative path to a virtual slash-prefixed path.
            return "/" + current_path.as_posix()

    def mv(self, source, destination):
        """Move or rename a file or directory."""
        # Resolve source and destination inside the export root.
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        # A move requires an existing source.
        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        # Never move the virtual export root.
        if source_path == self.root_dir:
            raise PermissionError("Cannot move the export root")
        # Do not move a directory containing this client's current directory.
        if source_path.is_dir() and self.current_dir.is_relative_to(source_path):
            raise PermissionError("Cannot move the current directory or its parent")

        # A directory destination means move inside that directory.
        if destination_path.is_dir():
            destination_path = destination_path / source_path.name

        # Prevent recursive self-moves such as mv dir dir/child.
        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot move a directory into itself")

        # Do not overwrite an existing destination.
        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        # Rename performs the move on the same filesystem.
        source_path.rename(destination_path)

        # Return a success message to the client.
        return f"Moved {source} to {destination}"

    def cp(self, source, destination):
        """Copy a file or an entire directory tree."""

        # Resolve source and destination inside the export root.
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        # A copy requires an existing source.
        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        # Never copy the virtual export root.
        if source_path == self.root_dir:
            raise PermissionError("Cannot copy the export root")

        # A directory destination means copy inside that directory.
        if destination_path.is_dir():
            destination_path = destination_path / source_path.name

        # The destination's parent must already be a directory.
        if not destination_path.parent.is_dir():
            raise FileNotFoundError("Destination directory does not exist")

        # Prevent recursive copies such as cp dir dir/child.
        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot copy a directory into itself")

        # Do not overwrite an existing destination.
        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        # Preserve metadata when copying a regular file.
        if source_path.is_file():
            shutil.copy2(source_path, destination_path)
        elif source_path.is_dir():
            # Recursively copy a directory and all its contents.
            shutil.copytree(source_path, destination_path)

        # Return a success message to the client.
        return f"Copied {source} to {destination}"

    def rm(self, name, recursive=False):
        """Delete a file or directory, optionally recursively."""
        # Resolve the target inside the export root.
        target = self.get_safe_path(name)

        # Deletion requires an existing target.
        if not target.exists():
            raise FileNotFoundError("Target does not exist")

        # Never delete the virtual export root.
        if target == self.root_dir:
            raise PermissionError("Cannot delete the export root")
        # Do not delete a directory containing this client's current directory.
        if target.is_dir() and self.current_dir.is_relative_to(target):
            raise PermissionError("Cannot delete the current directory or its parent")

        # Delete files and links with unlink.
        if target.is_file():
            target.unlink()
        elif target.is_dir():
            # Recursive removal handles nonempty directory trees.
            if recursive:
                shutil.rmtree(target)
            else:
                # Nonrecursive removal succeeds only for empty directories.
                target.rmdir()

        # Return a success message to the client.
        return f"Deleted: {name}"

class FileSystemServer:
    """Accept TCP clients and route requests to FileSystem."""

    def __init__(self, host, port, root_dir):
        # Save the network settings.
        self.host = host
        self.port = port
        # Resolve the shared export root once.
        self.root_dir = Path(root_dir).resolve()

        # Ensure the export directory exists before listening.
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def handle_command(self, filesystem, request):
        """Validate, execute, and format one client request."""

        # Every request must be a JSON object/dictionary.
        if not isinstance(request, dict):
            return {
                "success": False,
                "error": "Request must be a JSON object"
            }

        # Extract the operation name and optional arguments.
        command = request.get("command")
        arguments = request.get("arguments", [])

        # Require a nonempty string command name.
        if not isinstance(command, str) or not command:
            return {
                "success": False,
                "error": "Request command must be a non-empty string"
            }
        # Require a list so arguments can safely be unpacked.
        if not isinstance(arguments, list):
            return {
                "success": False,
                "error": "Request arguments must be a list"
            }

        # Map protocol names to the client's filesystem methods.
        commands = {
            "mkdir": filesystem.mkdir,
            "create": filesystem.create,
            "write": filesystem.write,
            "read": filesystem.read,
            "ls": filesystem.ls,
            "cd": filesystem.cd,
            "pwd": filesystem.pwd,
            "mv": filesystem.mv,
            "cp": filesystem.cp,
            "rm": filesystem.rm
        }

        # quit closes the connection instead of changing the filesystem.
        if command == "quit":
            # Do not accept unexpected quit arguments.
            if arguments:
                return {
                    "success": False,
                    "error": "quit does not accept arguments"
                }
            # A successful response lets the client close cleanly.
            return {
                "success": True,
                "message": "Connection closed"
            }

        # Reject unsupported operation names.
        if command not in commands:
            return {"success": False, "error": f"Unknown command: {command}"}

        try:
            # Call the selected method with the supplied positional arguments.
            result = commands[command](*arguments)

            # Return successful output using the response format.
            return {
                "success": True,
                "message": result
            }
        except (OSError, ValueError, TypeError) as error:
            # Convert expected operation errors into a client-visible response.
            return {
                "success": False,
                "error": str(error)
            }

    def handle_client(self, client_socket, client_address):
        """Serve one client until it disconnects or sends quit."""

        # Log the connection for the server operator.
        print(f"Client connected: {client_address}")

        # Give this client its own current working directory.
        filesystem = FileSystem(self.root_dir)

        try:
            # Process requests until the connection ends.
            while True:
                request = receive_message(client_socket)

                # None means the client closed the socket normally.
                if request is None:
                    break
                # Execute the request and send one response.
                response = self.handle_command(filesystem, request)

                send_message(client_socket, response)
                # Stop after acknowledging a valid quit command.
                if isinstance(request, dict) and (
                    request.get("command") == "quit"
                ):
                    break

        except (ConnectionError, OSError, ValueError, UnicodeError) as error:
            # Keep the server alive after malformed input or disconnects.
            print(f"Client connect ended: {error}")

        finally:
            # Always release the client socket.
            client_socket.close()
            # Log the disconnection.
            print(f"Client disconnected: {client_address}")

    def start(self):
        """Bind the listening socket and serve clients sequentially."""

        # Close the listening socket automatically when this method exits.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:

            # Prevent local address reuse while this server is active.
            server_socket.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_EXCLUSIVEADDRUSE,
                1
            )

            # Bind to the configured interface and port.
            server_socket.bind((self.host, self.port))
            # Begin listening for incoming TCP connections.
            server_socket.listen()

            # Display startup configuration.
            print(f"Server listening on {self.host}: {self.port}")
            print(f"Export root: {self.root_dir}")

            # Continue serving clients until the process is stopped.
            while True:

                # Wait for the next client connection.
                client_socket, client_address = server_socket.accept()

                # Part 1 intentionally serves one client at a time.
                self.handle_client(client_socket, client_address)
