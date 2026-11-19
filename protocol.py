import json  # Converts Python dictionaries to JSON and back.
import struct  # Packs and unpacks the four-byte message length.


def send_message(sock, message):
    """Send one length-prefixed JSON message over a TCP socket."""

    # Convert the Python message object into a JSON string and then UTF-8 bytes.
    data = json.dumps(message).encode("utf-8")

    # Create a four-byte unsigned big-endian header containing the payload size.
    header = struct.pack("!I", len(data))

    # sendall keeps sending until the complete header and payload are transmitted.
    sock.sendall(header + data)


def receive_message(sock):
    """Receive and decode one complete length-prefixed JSON message."""

    def receive_exactly(num_bytes):
        """Read exactly num_bytes, even when TCP splits data into chunks."""
        # Use a mutable buffer while pieces arrive from the socket.
        data = bytearray()

        # Continue receiving until the requested number of bytes is available.
        while len(data) < num_bytes:
            # TCP recv may return fewer bytes than requested.
            chunk = sock.recv(num_bytes - len(data))

            # An empty chunk means the peer closed its connection.
            if not chunk:
                # No bytes means a normal clean end before another message.
                if not data:
                    return None
                # Some, but not all, bytes means the message was truncated.
                raise ConnectionError("Connection closed unexpectedly")

            # Add the received chunk to the buffer.
            data.extend(chunk)

        # Convert the mutable buffer to immutable bytes for the caller.
        return bytes(data)

    # Read the fixed-size header before reading the variable-size payload.
    header = receive_exactly(4)

    # Return None when the socket closed between messages.
    if header is None:
        return None

    # Decode the header to determine how many payload bytes must be read.
    message_length = struct.unpack("!I", header)[0]

    # Reject empty payloads because every valid request is a JSON message.
    if message_length == 0:
        raise ValueError("Received an empty message")

    # Read the complete JSON payload.
    data = receive_exactly(message_length)

    # A closed connection here means the payload was incomplete.
    if data is None:
        raise ConnectionError("Connection closed before message was received")

    # Decode UTF-8 and parse JSON back into a Python object.
    return json.loads(data.decode("utf-8"))
