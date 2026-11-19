import socket
import shlex
from protocol import send_message, receive_message

class Client:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.client_socket = None

    def send_command(self, command, arguments):
        request = {
            "command": command,
            "arguments": arguments
        }

        send_message(self.client_socket, request)

        response = receive_message(self.client_socket)

        if response is None:
            raise ConnectionError("Server disconnected")

        if response["success"]:
            print(response.get("message", ""))
        else:
            print(f"Error: {response['error']}")

    def run(self, script_path=None):
            script_file = None

            try:
                if script_path is not None:
                    try:
                        script_file = open(script_path, "r", encoding="utf-8")
                    except OSError as error:
                        print(f"Unable to open script file: {error}")
                        return

                # Establishing the connection to the server
                self.client_socket = socket.socket(
                    socket.AF_INET,
                    socket.SOCK_STREAM
                )

                self.client_socket.connect((self.host, self.port))

                print("Connected to the file system server.")

                while True:

                    if script_file is not None:
                        # Read the next command form the script
                        user_input = script_file.readline()

                        # Stop when we reach the end of the script
                        if not user_input:
                            print("Script execution complete")
                            break

                        user_input = user_input.rstrip("\r\n")

                        # Display the comand being executed
                        print(f"File system> {user_input}")

                        # Skip the blank lines and comments
                        if not user_input.strip() or user_input.lstrip().startswith("#"):
                            continue

                    else:
                        # Read the commands from the keyboard
                        try:
                            user_input = input("File System> ")
                        except EOFError:
                            print("\nInput stream closed. Exiting.")
                            break
                        except KeyboardInterrupt:
                            print("\nExiting.")
                            break

                    # I'm getting the command that the user enters to be in a list
                    # from so that it's easier to handle

                    try:
                        command = shlex.split(user_input)

                    except ValueError as error:
                        print(f"Invalid command: {error}")
                        continue

                    if not command:
                        continue

                    try:
                        match command[0]:

                         case "mkdir":
                             if len(command) != 2:
                                 print("Use: mkdir <dir>")
                             else:
                                self.send_command(command[0], command[1:])

                         case "create":
                             if len(command) < 2:
                                 print("Use: create <file>")
                             else:
                                self.send_command(command[0],command[1:])

                         case "write":
                             if len(command) < 3:
                                 print("Use: write <file> <text>")
                             else:
                                filename = command[1]
                                content = " ".join(command[2:])
                                self.send_command(
                                    "write",
                                    [filename, content]
                                )

                         case "read":
                             if len(command) != 2:
                                 print("Use: read <file>")
                             else:
                                self.send_command(command[0], command[1:])

                         case "ls":
                             if len(command) > 2:
                                 print("Use: ls [dir]")
                             else:
                                self.send_command(command[0], command[1:])

                         case "cd":
                             if len(command) != 2:
                                 print("Use: cd <dir>")
                             else:
                                 self.send_command(command[0],command[1:])

                         case "pwd":
                             if len(command) != 1:
                                 print("Use: pwd")
                             else:
                                self.send_command(command[0], [])

                         case "mv":
                             if len(command) != 3:
                                 print("Use: mv <source> <destination>")
                             else:
                                 self.send_command(command[0], command[1:])

                         case "cp":
                             if len(command) != 3:
                                 print("Use: cp <source> <destination>")
                             else:
                                 self.send_command(command[0], command[1:])

                         case "rm":
                             if len(command) == 2:
                                 self.send_command(command[0],command[1:])
                             elif len(command) == 3 and command[1] == "-r":
                                 self.send_command(command[0],[command[2], True])
                             else:
                                 print("Use: rm [-r] <path>")

                         case "help":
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
                             print("Disconnecting from server.")
                             self.send_command("quit", [])
                             break
                         case _:
                            print(f"Unknown command: {command[0]}\n use the 'help' command to see what "
                                f"the available commands are")

                    except (ConnectionError, OSError) as error:
                        print(f"Filesystem error: {error}")
                        break

            except ConnectionError:
                print("Unable to connect. Is the server running?")

            except OSError as error:
                print(f"Socket error: {error}")

            finally:
                if self.client_socket is not None:
                    self.client_socket.close()

                if script_file is not None:
                    script_file.close()

