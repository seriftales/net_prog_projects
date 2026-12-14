import socket, sys

IP   = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
N    = int(sys.argv[2]) if len(sys.argv) > 2 else 2_000_000_000
PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 5000

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect((IP, PORT))

total_bytes = 0                  
buf = bytearray(1 << 20)
view = memoryview(buf)
while True:
    n = s.recv_into(view)
    if n == 0:
        break
    total_bytes += n

counter = total_bytes // 8       
print(f"Alinan (sayac) : {counter}")
print(f"Beklenen       : {N}")
print(f"Hit off (kayip): {N - counter}")
s.close()