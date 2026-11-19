
from protocol import send_message, receive_message  # Import protocol functions.


class FragmentedSocket:
    def __init__(self, max_chunk_size=3):
        # Store bytes waiting to be received.
        self.data = bytearray()
        # Limit each simulated recv call to expose framing bugs.
        self.max_chunk_size = max_chunk_size

    def sendall(self, data):
        # Simulate sending by appending bytes to the receive buffer.
        self.data.extend(data)

    def recv(self, num_bytes):
        # Simulate an empty socket when no bytes remain.
        if not self.data:
            return b""

        # Return at most the configured fragment size.
        chunk_size = min(num_bytes, self.max_chunk_size)

        # Copy the next fragment and remove it from the buffer.
        chunk = self.data[:chunk_size]
        del self.data[:chunk_size]

        # Return the fragment as immutable bytes.
        return bytes(chunk)


# Define a representative framed request.
original_message = {
    "command": "write",
    "arguments": ["test.txt", "Hello from fragmented TCP!"]
}

# Send the message into a simulated fragmented socket.
sender = FragmentedSocket()
send_message(sender, original_message)

# Give a second socket the transmitted bytes.
receiver = FragmentedSocket()
receiver.data = sender.data.copy()

# Decode the fragmented bytes and verify the original object returns.
received_message = receive_message(receiver)

# Fail the test if framing or JSON decoding changed the message.
assert received_message == original_message

# Print successful test details.
print("PASS: Fragmented message received correctly!")
print("Original:", original_message)
print("Received:", received_message)

# Simulate a connection that ends halfway through the four-byte header.
broken_socket = FragmentedSocket()
broken_socket.data = bytearray(b"\x00\x00")

try:
    # This must reject the incomplete header.
    receive_message(broken_socket)
    # Reaching here means the test unexpectedly accepted bad input.
    print("FAIL: Incomplete message was accepted")
except ConnectionError:
    # The expected result is a ConnectionError.
    print("PASS: Incomplete message was rejected")