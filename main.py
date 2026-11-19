import argparse  # Provides command-line argument parsing.
from pathlib import Path  # Represents an optional script path.
from client import Client  # Imports the interactive client implementation.


# Create the command-line parser for the client program.
parser = argparse.ArgumentParser(description="Python File System Client")

# Define the optional named server host.
parser.add_argument(
    "--host",
    type=str,
    default=None,
    help="Server hostname or IP address"
)

# Define the optional named server port.
parser.add_argument(
    "--port",
    type=int,
    default=None,
    help="Server port number"
)

# Define an optional command script file.
parser.add_argument(
    "--script",
    type=Path,
    default=None,
    help="Path to a file containing commands to execute"
)

# Also support the positional form: host, port, then optional script.
parser.add_argument("host_arg", nargs="?", help="Server hostname or IP address")
parser.add_argument("port_arg", nargs="?", type=int, help="Server port number")
parser.add_argument("script_arg", nargs="?", type=Path, help="Command script path")

# Parse the command-line values.
args = parser.parse_args()

# Prefer the named host, then positional host, then localhost.
host = args.host if args.host is not None else (
    args.host_arg if args.host_arg is not None else "127.0.0.1"
)
# Prefer the named port, then positional port, then the default port.
port = args.port if args.port is not None else (
    args.port_arg if args.port_arg is not None else 5000
)
# Prefer the named script path, otherwise use the positional script path.
script = args.script if args.script is not None else args.script_arg

# Create the client with the selected server address.
client = Client(host, port)

# Start the client, optionally reading commands from the script.
client.run(script)