import json
import struct

# function to send messages
def send_message(sock, message):

    # Converting the dictionary into JSON bytes
    data = json.dumps(message).encode("utf-8")

    # Creating the 4-byte header containg the message length
    # ! the network byte is big endian: and
    # # I want the unsigned 4-byte integer
    header = struct.pack("!I", len(data))

    # Send the header and message together
    sock.sendall(header + data)

def receive_message(sock):
    # Reading the exact requested number of bytes
    def receive_exactly(num_bytes):
        data = bytearray()

        while len(data) < num_bytes:
            chunk = sock.recv(num_bytes - len(data))

            if not chunk:
                if not data:
                    return None
                raise ConnectionError("Connection closed unexpectedly")

            data.extend(chunk)

        return bytes(data)

    # First receive the 4-byte message header
    header = receive_exactly(4)

    if header is None:
        return None

    # unpack the header to get the message length
    message_length = struct.unpack("!I", header)[0]

    if message_length == 0:
        raise ValueError("Received an empty message")

    # receiveing the actual message
    data = receive_exactly(message_length)

    if data is None:
        raise ConnectionError("Connection closed before message was received")

    # Converting the Json bytes back into a python dictionairy
    return json.loads(data.decode("utf-8"))