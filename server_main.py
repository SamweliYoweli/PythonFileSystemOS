import argparse  # Provides command-line argument parsing.
from pathlib import Path  # Provides platform-independent filesystem paths.
from server import FileSystemServer  # Imports the server implementation.

# region Command-line configuration
# Create the command-line parser for the server program.
parser = argparse.ArgumentParser(
    description="Python File System Server"
)

# Allow the export root to be supplied with an option.
parser.add_argument(
    "--root",
    type = Path,
    default=None,
    help="Directory to use as the filesystem root"
)

# Allow the network interface to be supplied with an option.
parser.add_argument(
    "--host",
    type = str,
    default="127.0.0.1",
    help="IP address to bind the server to"
)

# Allow the port to be supplied with an option.
parser.add_argument(
    "--port",
    type=int,
    default=None,
    help="Port to bind the server to"
)

# Hold read and write locks for this many milliseconds during experiments.
parser.add_argument(
    "--delay",
    type=int,
    default=0,
    help="Milliseconds to sleep while read/write holds its file lock"
)

# Also support the assignment's positional form: port, then export root.
parser.add_argument("port_arg", nargs="?", type=int, help="Port to bind the server to")
parser.add_argument("root_arg", nargs="?", type=Path, help="Export root directory")

# Parse the arguments entered by the user.
args = parser.parse_args()

# Prefer --port, then the positional port, then the default port.
port = args.port if args.port is not None else (
    args.port_arg if args.port_arg is not None else 5000
)
# Prefer --root, then the positional root, then the local storage directory.
root = args.root if args.root is not None else (
    args.root_arg if args.root_arg is not None
    else Path(__file__).parent / "storage"
)

# Reject ports outside the valid TCP port range.
if not 1 <= port <= 65535:
    parser.error(f"Port must be between 1 and 65535")
if args.delay < 0:
    parser.error("Delay must be zero or greater")

# endregion
# region Server startup
# Convert the export root into an absolute path.
root_dir = root.expanduser().resolve()

try:
    # Create the export directory if it does not already exist.
    root_dir.mkdir(parents=True, exist_ok=True)

except OSError as error:
    # Stop with a useful command-line error if the directory cannot be created.
    parser.error(f"Unable to create filesystem root: {error}")


# Build the server object with the selected network and filesystem settings.
server = FileSystemServer(
    host= args.host,
    port = port,
    root_dir= root_dir,
    delay_ms=args.delay
)

try:
    # Start accepting client connections; this normally runs until interrupted.
    server.start()
except OSError as error:
    # Report binding and other startup errors through argparse.
    parser.error(f"Unable to start server: {error}")

# endregion