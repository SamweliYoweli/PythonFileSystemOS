from pathlib import Path

# This is now the default root directory
ROOT_DIR = Path(__file__).parent / "storage"
ROOT_DIR.mkdir(exist_ok=True)

class FileSystem:
    def __init__(self, ROOT_DIR):
        self.root_dir = Path(ROOT_DIR)
        self.current_dir = self.root_dir


# create a directory
def mkdir(self, name):
    new_dir = self.current_dir / name
    new_dir.mkdir()

# Create an empty file
def create():

# write to a file
def write():


# Read a file
def read():

# list the directory context
def ls():


# change directory
def cd(self, path):
    new_path = (self.current_dir / path).resolve()

    # making sure that the user can't navigate outside
    # the storage the directory that I have as my root directory
    if new_path.is_relative_to(self.root_dir):
        self.current_dir = new_path


# Display working directory
def pwd():


# Move or rename files
def mv():


# Copy files and directories
def cp():


# Delete files and directories
def rm():


# Help function to give users assitance with commands
def help():
    print("")