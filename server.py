import socket
import shutil
import stat

from protocol import send_message, receive_message
from pathlib import Path


# region File commands
class FileSystem:
    # method to initalize the file system with the root directory
    def __init__(self, root_dir):
        self.root_dir = Path(root_dir).resolve()
        self.current_dir = self.root_dir

    # Ensuring that the user can't get out of the defined
    # root path
    def get_safe_path(self, user_path):

        user_path = str(user_path).replace("\\", "/")
        if "\x00" in user_path:
            raise ValueError("Path contains a null character")

        # Reject traversal above the virtual export root before resolving the
        # host path. This makes /.. invalid instead of silently mapping to /.
        depth = 0 if user_path.startswith("/") else len(
            self.current_dir.relative_to(self.root_dir).parts
        )
        for component in user_path.split("/"):
            if component in ("", "."):
                continue
            if component == "..":
                if depth == 0:
                    raise PermissionError(
                        "Access denied: path is outside the export root"
                    )
                depth -= 1
            else:
                depth += 1

        # Absolute virtual paths will start froom the export root
        if user_path.startswith("/"):
            target = self.root_dir / user_path.lstrip("/")

        # Relative paths will start from the current working directory
        else:
            target = self.current_dir / user_path


        # Resolve . and .. and follow symbolic links
        target = target.resolve()

        # Ensure the resolved path stays inside the export root
        if not target.is_relative_to(self.root_dir):
            raise PermissionError("Access denied: "
                                  "path is outside the export root"
            )

        return target

    # method to get the size of the directory
    def get_directory_size(self, directory):
        total_size = 0

        for item in directory.rglob("*"):

            # Get information without following symbolic links
            item_info = item.lstat()

            # Only count regular files
            if stat.S_ISREG(item_info.st_mode):
                total_size += item_info.st_size
        return total_size

    # create a directory
    def mkdir(self, name):
        new_dir = self.get_safe_path(name)
        new_dir.mkdir()
        return(f"Directory created: {name}")

    # Create an empty file
    def create(self, filename):
        file_path = self.get_safe_path(filename)

        # Create the file if it doesn't already exist
        file_path.touch(exist_ok=False)

        return(f"File created: {filename}")

    # write to a file
    # write needs to be fixed a little bit
    def write(self, filename, content):
        file_path = self.get_safe_path(filename)

        if not file_path.exists():
            raise FileNotFoundError("File does not exist")
        if not file_path.is_file():
            raise IsADirectoryError("Path is not a file")

        file_path.write_text(content, encoding="utf-8")
        return f"File written: {filename}"

    # Read a file
    def read(self, filename):
        file_path = self.get_safe_path(filename)

        if not file_path.exists():
            raise FileNotFoundError("File does not exist")
        if not file_path.is_file():
            raise IsADirectoryError("Path is not a file")

        return file_path.read_text(encoding="utf-8")

    # list the directory context
    def ls(self, path="."):
        directory = self.get_safe_path(path)

        if not directory.exists():
            raise FileNotFoundError("Directory does not exist")

        if not directory.is_dir():
            raise NotADirectoryError("Current location is not a directory")

        entries = []

        for item in sorted(directory.iterdir()):
            if item.is_symlink():
                item_type = "Link"
            elif item.is_dir():
                item_type = "Directory"
            else:
                item_type = "File"

            if item.is_dir() and not item.is_symlink():
                item_size = self.get_directory_size(item)
            else:
                item_size = item.lstat().st_size

            entries.append(
                f"{item_type}: {item.name} | Size: {item_size} bytes"
            )

        if not entries:
            return "Directory is empty."

        return "\n".join(entries)

    # change directory
    def cd(self, path):
        new_path = self.get_safe_path(path)

        if not new_path.exists():
            raise FileNotFoundError("Directory does not exist")

        if not new_path.is_dir():
            raise NotADirectoryError("Path is not a directory")

        self.current_dir = new_path

        return f"Changed directory to {self.pwd()}"

    # Display working directory
    def pwd(self):
        current_path = self.get_safe_path("").relative_to(self.root_dir)

        if current_path == Path(""):
            return "/"
        else:
            return "/" + current_path.as_posix()

    # Move or rename files
    def mv(self, source, destination):
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        # Check if the source exists
        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        # Prevent moving the export root
        if source_path == self.root_dir:
            raise PermissionError("Cannot move the export root")
        if source_path.is_dir() and self.current_dir.is_relative_to(source_path):
            raise PermissionError("Cannot move the current directory or its parent")

        # If destination is a directory, move source inside it
        if destination_path.is_dir():
            destination_path = destination_path / source_path.name

        # prevent moving a directory into itself
        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot move a directory into itself")

        # Check if destination already exists
        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        # Perform the move
        source_path.rename(destination_path)

        return f"Moved {source} to {destination}"

    # Copy files and directories
    def cp(self, source, destination):

        # Getting the absoulte locations of the source path and
        # desitation path
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        # Check in the source path exists
        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        # Prevent the copying of the export root
        if source_path == self.root_dir:
            raise PermissionError("Cannot copy the export root")

        # If the destination is a directory, copy source inside it
        if destination_path.is_dir():
            destination_path = destination_path / source_path.name

        # Check if the destination's parent directory exists
        if not destination_path.parent.is_dir():
            raise FileNotFoundError("Destination directory does not exist")


        # Prevent copying a directory into itself
        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot copy a directory into itself")

        # Check if destination already exists
        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        # Copy the file or directory
        if source_path.is_file():
            shutil.copy2(source_path, destination_path)

        elif source_path.is_dir():
            shutil.copytree(source_path, destination_path)

        return f"Copied {source} to {destination}"

    # Delete files and directories
    def rm(self, name, recursive=False):
        target = self.get_safe_path(name)

        # Check if the target exists
        if not target.exists():
            raise FileNotFoundError("Target does not exist")

        # Prevent deleting the export root
        if target == self.root_dir:
            raise PermissionError("Cannot delete the export root")
        if target.is_dir() and self.current_dir.is_relative_to(target):
            raise PermissionError("Cannot delete the current directory or its parent")

        # If the target is a file, delete it
        if target.is_file():
            target.unlink()

        # If target is a directory
        elif target.is_dir():

            if recursive:
                shutil.rmtree(target)
            else:
                # only remove the directory if it is empty
                target.rmdir()

        return f"Deleted: {name}"

 # endregion

# region FileSystemServer
class FileSystemServer:
    def __init__(self, host, port, root_dir):
        self.host = host
        self.port = port
        self.root_dir = Path(root_dir).resolve()

        self.root_dir.mkdir(parents=True, exist_ok=True)

    # Handle the commands that get received form the client
    def handle_command(self, filesystem, request):

        if not isinstance(request, dict):
            return {
                "success": False,
                "error": "Request must be a JSON object"
            }

        command = request.get("command")
        arguments = request.get("arguments",[])

        if not isinstance(command, str) or not command:
            return {
                "success": False,
                "error": "Request command must be a non-empty string"
            }
        if not isinstance(arguments, list):
            return {
                "success": False,
                "error": "Request arguments must be a list"
            }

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

        if command == "quit":
            if arguments:
                return {
                    "success": False,
                    "error": "quit does not accept arguments"
                }
            return {
                "success": True,
                "message": "Connection closed"
            }

        if command not in commands:
            return {"success": False, "error": f"Unknown command: {command}"}

        try:
            # Dynamically calling the appropriate filesystem method
            # to use when the server receives a command, using the
            # arguments
            result = commands[command](*arguments)

            return {
                "success": True,
                "message": result
            }
        except (OSError, ValueError, TypeError) as error:
            return {
                "success": False,
                "error": str(error)
            }

    # Handling an individual client connection
    def handle_client(self, client_socket, client_address):

        print(f"Client connected: {client_address}")

        # Each client gets its won filesystem instance
        filesystem = FileSystem(self.root_dir)

        try:
            while True:
                request = receive_message(client_socket)

                if request is None:
                    break
                response = self.handle_command(filesystem, request)

                send_message(client_socket, response)
                if isinstance(request, dict) and (
                    request.get("command") == "quit"
                ):
                    break

        except (ConnectionError, OSError, ValueError, UnicodeError) as error:
            print(f"Client connect ended: {error}")

        finally:
            client_socket.close()
            print(f"Client disconnected: {client_address}")

    # Start the TCP server
    def start(self):

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:

            server_socket.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_EXCLUSIVEADDRUSE,
                1
            )

            server_socket.bind((self.host, self.port))
            server_socket.listen()

            print(f"Server listening on {self.host}: {self.port}")
            print(f"Export root: {self.root_dir}")

            while True:

                client_socket, client_address = server_socket.accept()

                self.handle_client(client_socket, client_address)



# endregion


# region Readers-Writers With Semaphores



# endregion
