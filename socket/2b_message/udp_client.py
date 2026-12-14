import socket, struct, sys

END_MARK = 0xFFFFFFFFFFFFFFFF

IP   = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
N    = int(sys.argv[2]) if len(sys.argv) > 2 else 2_000_000_000
PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 6000

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 64 * 1024 * 1024) 
s.settimeout(10)                 
s.sendto(b"HELLO", (IP, PORT))

unpack = struct.Struct(">Q").unpack
recv = s.recv
counter = 0
try:
    while True:
        data = recv(16)
        if len(data) == 8:
            if unpack(data)[0] == END_MARK:
                break
            counter += 1         
except socket.timeout:
    print("(zaman asimi: bitis paketi gelmedi)")

print(f"Alinan (sayac) : {counter}")
print(f"Beklenen       : {N}")
print(f"Hit off (kayip): {N - counter}")
print(f"Kayip orani    : {100 * (N - counter) / N:.4f} %")
s.close()