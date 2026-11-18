from server import FileSystemServer

# This is the file that start the server
server = FileSystemServer(
    host="127.0.0.1",
    port =5000,
    root_dir="storage"
)

server.start()