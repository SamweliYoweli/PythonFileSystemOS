
from protocol import send_message, receive_message


class FragmentedSocket:
    def __init__(self, max_chunk_size=3):
        self.data = bytearray()
        self.max_chunk_size = max_chunk_size

    def sendall(self, data):
        self.data.extend(data)

    def recv(self, num_bytes):
        if not self.data:
            return b""

        chunk_size = min(num_bytes, self.max_chunk_size)

        chunk = self.data[:chunk_size]
        del self.data[:chunk_size]

        return bytes(chunk)


# Create a message
original_message = {
    "command": "write",
    "arguments": ["test.txt", "Hello from fragmented TCP!"]
}

# Simulate sending the message
sender = FragmentedSocket()
send_message(sender, original_message)

# Simulate receiving it in small chunks
receiver = FragmentedSocket()
receiver.data = sender.data.copy()

received_message = receive_message(receiver)

# Compare original and received messages
assert received_message == original_message

print("PASS: Fragmented message received correctly!")
print("Original:", original_message)
print("Received:", received_message)

# Simulate a message with an incomplete header
broken_socket = FragmentedSocket()
broken_socket.data = bytearray(b"\x00\x00")

try:
    receive_message(broken_socket)
    print("FAIL: Incomplete message was accepted")
except ConnectionError:
    print("PASS: Incomplete message was rejected")