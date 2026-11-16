from unittest import case

import server

while True:
    user_input = input("File System> ")

    # I'm getting the command that the user enters to be in a list
    # form so that it's easier to handle
    command = user_input.split()

    match command:
        case "mkdir":

        case "create":

        case "write":

        case "read":

        case "ls":

        case "pwd":

        case "mv":

        case "cp":

        case "rm":

        case "help":

        case "exit":
            return "Goodbye"
        case _:
            print(f"Unknown command: {command}\n use the 'help' command to see what "
                  f"the available commands are")
