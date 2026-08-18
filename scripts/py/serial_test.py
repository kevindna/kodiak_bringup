import serial 
port = serial.Serial('/dev/ttyUSB0', 921600, timeout=1)  # Replace 'COM3' with your port and 9600 with your baud rate

hex_command_string = "DEADBEEF"
bytes_from_string = bytes.fromhex(hex_command_string)
print(f"Sending bytes from string: {bytes_from_string.hex()}")
port.write(bytes_from_string)
#port.write(0xdeadbeef)

