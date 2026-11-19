import argparse
from pathlib import Path
from server import FileSystemServer

parser = argparse.ArgumentParser(
    description="Python File System Server"
)

parser.add_argument(
    "--root",
    type = Path,
    default=None,
    help="Directory to use as the filesystem root"
)

parser.add_argument(
    "--host",
    type = str,
    default="127.0.0.1",
    help="IP address to bind the server to"
)

parser.add_argument(
    "--port",
    type=int,
    default=None,
    help="Port to bind the server to"
)

parser.add_argument("port_arg", nargs="?", type=int, help="Port to bind the server to")
parser.add_argument("root_arg", nargs="?", type=Path, help="Export root directory")

args = parser.parse_args()

port = args.port if args.port is not None else (
    args.port_arg if args.port_arg is not None else 5000
)
root = args.root if args.root is not None else (
    args.root_arg if args.root_arg is not None
    else Path(__file__).parent / "storage"
)

if not 1 <= port <= 65535:
    parser.error(f"Port must be between 1 and 65535")

# Resolve the filesystem root to an absolute path
root_dir = root.expanduser().resolve()

try:
    # Make sure the root directory exists
    root_dir.mkdir(parents=True, exist_ok=True)

except OSError as error:
    parser.error(f"Unable to create filesystem root: {error}")


# Initialize and start the server
server = FileSystemServer(
    host= args.host,
    port = port,
    root_dir= root_dir
)

try:
    server.start()
except OSError as error:
    parser.error(f"Unable to start server: {error}")