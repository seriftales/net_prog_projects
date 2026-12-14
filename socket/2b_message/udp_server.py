import socket, struct, sys

CLIENTS = 2
END_MARK = 0xFFFFFFFFFFFFFFFF

N    = int(sys.argv[1]) if len(sys.argv) > 1 else 2_000_000_000
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 6000

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("0.0.0.0", PORT))

clients = []
while len(clients) < CLIENTS:
    _, addr = s.recvfrom(16)
    if addr not in clients:
        clients.append(addr)
        print(f"Client {len(clients)} kayit oldu: {addr}")

pack = struct.Struct(">Q").pack
sendto = s.sendto
for seq in range(N):
    m = pack(seq)
    for c in clients:
        sendto(m, c)

e = pack(END_MARK)
for _ in range(10):
    for c in clients:
        sendto(e, c)

print(f"Server: {N} mesaj x {CLIENTS} client gonderildi")