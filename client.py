import server

class Client:
    def __init__(self, filesystem):
        self.filesystem = filesystem

    def run(self):
        while True:
            try:
                user_input = input("File System> ")
            except EOFError:
                print("\nInput stream closed. Exiting.")
                break
            except KeyboardInterrupt:
                print("\nExiting.")
                break

            # I'm getting the command that the user enters to be in a list
            # form so that it's easier to handle
            command = user_input.split()

            if not command:
                continue
            try:
                match command[0]:
                 case "mkdir":
                     if len(command) < 2:
                         print("Use: mkdir <dir>")
                     else:
                        self.filesystem.mkdir(command[1])

                 case "create":
                     if len(command) < 2:
                         print("Use: create <file>")
                     else:
                        self.filesystem.create(command[1])

                 case "write":
                     if len(command) < 3:
                         print("Use: write <file> <text>")
                     else:
                        filename = command[1]
                        content = " ".join(command[2:])
                        self.filesystem.write(filename, content)
                 case "read":
                     if len(command) < 2:
                         print("Use: read <file>")
                     else:
                        self.filesystem.read(command[1])

                 case "ls":
                    self.filesystem.ls()

                 case "cd":
                     if len(command) < 2:
                         print("Use: cd <dir>")
                     else:
                         self.filesystem.cd(command[1])

                 case "pwd":
                     self.filesystem.pwd()

                 case "mv":
                     if len(command) < 3:
                         print("Use: mv <source> <destination>")
                     else:
                         self.filesystem.mv(command[1], command[2])

                 case "cp":
                     if len(command) < 3:
                         print("Use: cp <source> <destination>")
                     else:
                         self.filesystem.cp(command[1], command[2])

                 case "rm":
                     if len(command) < 2:
                         print("Use: rm <path> or rm <file>")
                     else:
                         self.filesystem.rm(command[1])

                 case "help":
                     print("Here are all the commands available to use and how to use them:"
                           "\nmkdir <dir>\n"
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
                    break
                 case _:
                    print(f"Unknown command: {command}\n use the 'help' command to see what "
                        f"the available commands are")
            except FileNotFoundError:
                print("Error: Path does not exist.")

            except FileExistsError:
                print("Error: Path already exists.")

            except PermissionError as error:
                print(f"Error: {error}")

            except IsADirectoryError:
                print("Error: Expected a file, but found a directory.")

            except NotADirectoryError:
                print("Error: Expected a directory, but found a file.")

            except OSError as error:
                print(f"Filesystem error: {error}")

