from server import FileSystem
from client import Client

filesystem = FileSystem("storage")
client = Client(filesystem)

client.run()