import argparse
from server import FileSystemServer

parser = argparse.ArgumentParser()

parser.add_argument(
    "--root",
    default="storage",
    help="Directory to use as the filesystem root"
)

parser.add_argument(
    "--port",
    type=int,
    default=5000
)

args = parser.parse_args()

# This is the file that start the server
server = FileSystemServer(
    host="127.0.0.1",
    port = args.port,
    root_dir= args.root
)

server.start()