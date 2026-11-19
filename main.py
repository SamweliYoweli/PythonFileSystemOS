import argparse
from pathlib import Path
from client import Client


parser = argparse.ArgumentParser(description="Python File System Client")

# Server connection arguments
parser.add_argument(
    "--host",
    type=str,
    default="127.0.0.1",
    help="Server hostname or IP address"
)

parser.add_argument(
    "--port",
    type=int,
    default=5000,
    help="Server port number"
)

# Optional script file
parser.add_argument(
    "--script",
    type=Path,
    help="Path to a file containing commands to execute"
)

args = parser.parse_args()

# Intialzie the client
client = Client(args.host, args.port)

# Run the client, Optionally passing a script
client.run(args.script)