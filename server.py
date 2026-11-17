import shutil
from pathlib import Path

# This is now the default root directory
ROOT_DIR = Path(__file__).parent / "storage"
ROOT_DIR.mkdir(exist_ok=True)

class FileSystem:
    # method to initalize the file system with the root directory
    def __init__(self, root_dir):
        self.root_dir = Path(ROOT_DIR)
        self.current_dir = self.root_dir

    # create a directory
    def mkdir(self, name):
        new_dir = self.current_dir / name
        new_dir.mkdir()

    # Create an empty file
    def create(self, filename):
        file_path = self.current_dir / filename
        file_path.touch()

    # write to a file
    # write needs to be fixed a little bit
    def write(self, filename, content):
        file_path = self.current_dir / filename

        file_path.write_text(content)

    # Read a file
    def read(self, filename):
        file_path = self.current_dir / filename

        content = file_path.read_text(encoding="utf-8")
        print(content)

    # list the directory context
    def ls(self):
        # iterating through the current directory and
        # gettign the file names or each
        for item in self.current_dir.iterdir():
            print(item.name)

    # change directory
    def cd(self, path):
        new_path = (self.current_dir / path).resolve()

        # making sure that the user can't navigate outside
        # the storage the directory that I have as my root directory
        if new_path.is_relative_to(self.root_dir):
            self.current_dir = new_path

    # Display working directory
    def pwd(self):
        current_path = self.current_dir.relative_to(self.root_dir)
        print("/"+ str(current_path))

    # Move or rename files
    def mv(self, source, destination):
        source_path = self.current_dir / source
        destination_path = self.current_dir / destination

        source_path.rename(destination_path)

    # Copy files and directories
    def cp(self, source, destination):

        # Getting the absoulte locations of the source path and
        # desitation path
        source_path = (self.current_dir /source).resolve()
        destination_path = (self.current_dir / destination).resolve()

        # Making sure that both source and desitnation paths
        # aren't escaping the root directory
        if not source_path.is_relative_to(self.root_dir):
            print("Access denied")
            return

        if not destination_path.is_relative_to(self.root_dir):
            print("Access denied")
            return

        # Copies the file to the destination path
        if source_path.is_file():
            shutil.copy2(source_path, destination_path)

        # Copies the directory to the destiantion path
        elif source_path.is_dir():
            shutil.copytree(source_path, destination_path)

        else:
            print("Source does not exist")

    # Delete files and directories
    def rm(self, name):
        target = (self.current_dir / name).resolve()

        if not target.is_relative_to(self.root_dir):
            print("Access denied")
            return

        # deltes the individual file
        if target.is_file():
            target.unlink()

        # Recursively deletes directories and all it's contents
        elif target.is_dir():
            shutil.rmtree(target)

        else:
            print("Target does not exist")



    # Semaphore functionality
