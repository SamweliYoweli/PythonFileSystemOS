import socket  # Provides the TCP client socket.
import shlex  # Splits shell-like command input while respecting quotes.
from protocol import send_message, receive_message  # Uses framed messages.


class Client:
    def __init__(self, host, port):
        # Save the server address until run() opens the connection.
        self.host = host
        self.port = port
        # This is filled in when the client connects.
        self.client_socket = None

    def send_command(self, command, arguments):
        """Send one command and print the server's response."""
        # Put the command and its arguments into the protocol request shape.
        request = {
            "command": command,
            "arguments": arguments
        }

        # Send the request over the connected TCP socket.
        send_message(self.client_socket, request)

        # Wait for the matching response from the server.
        response = receive_message(self.client_socket)

        # Treat a missing response as an unexpected server disconnect.
        if response is None:
            raise ConnectionError("Server disconnected")

        # Print successful command output or a readable error.
        if response["success"]:
            print(response.get("message", ""))
        else:
            print(f"Error: {response['error']}")

    def run(self, script_path=None):
        """Connect to the server and process interactive or scripted commands."""
        # Keep the script handle available for cleanup in finally.
        script_file = None

        try:
            if script_path is not None:
                try:
                    # Open the optional script as UTF-8 text.
                    script_file = open(script_path, "r", encoding="utf-8")
                except OSError as error:
                    # Report script errors without attempting a server connection.
                    print(f"Unable to open script file: {error}")
                    return

            # Create an IPv4 TCP socket.
            self.client_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            # Connect to the configured server.
            self.client_socket.connect((self.host, self.port))
            print("Connected to the file system server.")

            # Continue until quit, end-of-file, or a connection error.
            while True:
                if script_file is not None:
                    # Read the next command from the script.
                    user_input = script_file.readline()
                    if not user_input:
                        # End-of-file ends script mode.
                        print("Script execution complete")
                        break
                    # Remove only the line ending, not meaningful spaces.
                    user_input = user_input.rstrip("\r\n")
                    # Show script commands as they execute.
                    print(f"File system> {user_input}")
                    # Ignore blank lines and lines beginning with #.
                    if not user_input.strip() or user_input.lstrip().startswith("#"):
                        continue
                else:
                    try:
                        # Read one command from the interactive terminal.
                        user_input = input("File System> ")
                    except EOFError:
                        # Handle redirected input ending normally.
                        print("\nInput stream closed. Exiting.")
                        break
                    except KeyboardInterrupt:
                        # Handle Ctrl+C without a traceback.
                        print("\nExiting.")
                        break

                try:
                    # Parse quoted paths and text into command tokens.
                    command = shlex.split(user_input)
                except ValueError as error:
                    # Report malformed quoting and continue the shell.
                    print(f"Invalid command: {error}")
                    continue

                # Ignore empty input lines.
                if not command:
                    continue

                try:
                    # Dispatch based on the first token.
                    match command[0]:
                        case "mkdir":
                            # mkdir requires exactly one directory path.
                            if len(command) != 2:
                                print("Use: mkdir <dir>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "create":
                            # create requires exactly one file path.
                            if len(command) != 2:
                                print("Use: create <file>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "write":
                            # write requires a path and at least one text token.
                            if len(command) < 3:
                                print("Use: write <file> <text>")
                            else:
                                filename = command[1]
                                content = " ".join(command[2:])
                                self.send_command("write", [filename, content])
                        case "read":
                            # read requires exactly one file path.
                            if len(command) != 2:
                                print("Use: read <file>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "ls":
                            # ls accepts zero or one directory path.
                            if len(command) > 2:
                                print("Use: ls [dir]")
                            else:
                                self.send_command(command[0], command[1:])
                        case "cd":
                            # cd requires exactly one directory path.
                            if len(command) != 2:
                                print("Use: cd <dir>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "pwd":
                            # pwd takes no arguments.
                            if len(command) != 1:
                                print("Use: pwd")
                            else:
                                self.send_command(command[0], [])
                        case "mv":
                            # mv requires source and destination paths.
                            if len(command) != 3:
                                print("Use: mv <source> <destination>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "cp":
                            # cp requires source and destination paths.
                            if len(command) != 3:
                                print("Use: cp <source> <destination>")
                            else:
                                self.send_command(command[0], command[1:])
                        case "rm":
                            # rm accepts a path or -r followed by a path.
                            if len(command) == 2:
                                self.send_command(command[0], command[1:])
                            elif len(command) == 3 and command[1] == "-r":
                                self.send_command(command[0], [command[2], True])
                            else:
                                print("Use: rm [-r] <path>")
                        case "help":
                            # Print the supported commands and their syntax.
                            print("Available commands and how to use them:\n"
                                  "mkdir <dir>\n"
                                  "create <file>\n"
                                  "write <file> <text>\n"
                                  "read <file>\n"
                                  "ls [dir]\n"
                                  "cd <dir>\n"
                                  "pwd\n"
                                  "mv <source> <destination>\n"
                                  "cp <source> <destination>\n"
                                  "rm [-r] <path>\n"
                                  "quit\n")
                        case "quit":
                            # Tell the server to close this connection.
                            print("Disconnecting from server.")
                            self.send_command("quit", [])
                            break
                        case _:
                            # Explain unknown commands without contacting the server.
                            print(f"Unknown command: {command[0]}\n use the 'help' command to see what "
                                  f"the available commands are")
                except (ConnectionError, OSError) as error:
                    # Stop the shell when the connection or socket fails.
                    print(f"Filesystem error: {error}")
                    break
        except ConnectionError:
            # Report a failed initial connection.
            print("Unable to connect. Is the server running?")
        except OSError as error:
            # Report other socket errors.
            print(f"Socket error: {error}")
        finally:
            # Close the network socket if it was created.
            if self.client_socket is not None:
                self.client_socket.close()
            # Close the script file if it was opened.
            if script_file is not None:
                script_file.close()
