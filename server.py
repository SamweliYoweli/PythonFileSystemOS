import shutil
from pathlib import Path

# This is now the default root directory
ROOT_DIR = Path(__file__).parent / "storage"
ROOT_DIR.mkdir(exist_ok=True)

class FileSystem:
    # method to initalize the file system with the root directory
    def __init__(self, root_dir):
        self.root_dir = Path(root_dir).resolve()
        self.current_dir = self.root_dir

    # Ensuring that the user can't get out of the defined
    # root path
    def get_safe_path(self, user_path):
        target = (self.current_dir / Path(user_path)).resolve()

        if not target.is_relative_to(self.root_dir):
            raise PermissionError("Access denied: path is outside the export root")

        return target

    # create a directory
    def mkdir(self, name):
        new_dir = self.get_safe_path(name)
        new_dir.mkdir()
        print(f"Directory created: {name}")

    # Create an empty file
    def create(self, filename):
        file_path = self.get_safe_path(filename)

        # Create the file if it doesn't already exist
        file_path.touch(exist_ok=False)

        print(f"File created: {filename}")

    # write to a file
    # write needs to be fixed a little bit
    def write(self, filename, content):
        file_path = self.get_safe_path(filename)

        file_path.write_text(content, encoding="utf-8")
        print(f"File written: {filename}")

    # Read a file
    def read(self, filename):
        file_path = self.get_safe_path(filename)

        content = file_path.read_text(encoding="utf-8")
        print(content)

    # list the directory context
    def ls(self):
        directory = self.get_safe_path(".")

        if not directory.is_dir():
            raise NotADirectoryError("Current location is not a directory")

        # iterating through the current directory and
        # getting the file names or each
        for item in directory.iterdir():
            print(item.name)

    # change directory
    def cd(self, path):
        new_path = self.get_safe_path(path)

        if not new_path.exists():
            raise FileNotFoundError("Directory does not exist")

        if not new_path.is_dir():
            raise NotADirectoryError("Path is not a directory")

        self.current_dir = new_path

    # Display working directory
    def pwd(self):
        current_path = self.get_safe_path(".").relative_to(self.root_dir)

        if current_path == Path("."):
            print("/")
        else:
            print("/"+ current_path.as_posix())

    # Move or rename files
    def mv(self, source, destination):
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        if source_path == self.root_dir:
            raise PermissionError("Cannot move the export root")

        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot move a directory into itself")

        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        source_path.rename(destination_path)
        print(f"Moved {source} to {destination}")

    # Copy files and directories
    def cp(self, source, destination):

        # Getting the absoulte locations of the source path and
        # desitation path
        source_path = self.get_safe_path(source)
        destination_path = self.get_safe_path(destination)

        if not source_path.exists():
            raise FileNotFoundError("Source does not exist")

        if source_path == self.root_dir:
            raise PermissionError("Cannot copy the export root")

        if source_path.is_dir() and destination_path.is_relative_to(source_path):
            raise ValueError("Cannot copy a directory into itself")

        if destination_path.exists():
            raise FileExistsError("Destination already exists")

        if source_path.is_file():
            shutil.copy2(source_path, destination_path)

        elif source_path.is_dir():
            shutil.copytree(source_path, destination_path)

        print(f"Copied {source} to {destination}")

    # Delete files and directories
    def rm(self, name):
        target = self.get_safe_path(name)

        if not target.exists():
            raise FileNotFoundError("Target does not exist")

        if target == self.root_dir:
            raise PermissionError("Cannot delete the export root")

        if target.is_file():
            target.unlink()

        elif target.is_dir():
            shutil.rmtree(target)

        print(f"Deleted: {name}")




    # Semaphore functionality
