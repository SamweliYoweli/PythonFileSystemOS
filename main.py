import argparse
from pathlib import Path
from server import FileSystem
from client import Client

DEFAULT_ROOT = Path(__file__).parent / "storage"

parser = argparse.ArgumentParser(description="Python FIle System")

parser.add_argument( "--root", type=Path, default=DEFAULT_ROOT, help="Set the root directory for the filesystem")

args = parser.parse_args()

# Getting the absolute path of the root directory
root_dir = args.root.expanduser().resolve()

# Making sure the root directory exists
root_dir.mkdir(parents=True, exist_ok=True)

# Intializing the filesystem and client
filesystem = FileSystem(root_dir)
client = Client("127.0.0.1",5000)

client.run()