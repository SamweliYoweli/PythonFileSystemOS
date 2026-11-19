import argparse
from pathlib import Path
from client import Client


parser = argparse.ArgumentParser(description="Python File System Client")

# Server connection arguments
parser.add_argument(
    "--host",
    type=str,
    default=None,
    help="Server hostname or IP address"
)

parser.add_argument(
    "--port",
    type=int,
    default=None,
    help="Server port number"
)

# Optional script file
parser.add_argument(
    "--script",
    type=Path,
    default=None,
    help="Path to a file containing commands to execute"
)

parser.add_argument("host_arg", nargs="?", help="Server hostname or IP address")
parser.add_argument("port_arg", nargs="?", type=int, help="Server port number")
parser.add_argument("script_arg", nargs="?", type=Path, help="Command script path")

args = parser.parse_args()

host = args.host if args.host is not None else (
    args.host_arg if args.host_arg is not None else "127.0.0.1"
)
port = args.port if args.port is not None else (
    args.port_arg if args.port_arg is not None else 5000
)
script = args.script if args.script is not None else args.script_arg

# Intialzie the client
client = Client(host, port)

# Run the client, Optionally passing a script
client.run(script)