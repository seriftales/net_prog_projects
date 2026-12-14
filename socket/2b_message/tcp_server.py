import socket, struct, sys

CLIENTS = 2
BATCH = 8192                     

N    = int(sys.argv[1]) if len(sys.argv) > 1 else 2_000_000_000
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5000

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", PORT))
srv.listen(CLIENTS)

conns = []
for i in range(CLIENTS):
    c, addr = srv.accept()
    c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    conns.append(c)
    print(f"Client {i+1} baglandi: {addr}")

full_fmt = struct.Struct(f">{BATCH}Q")
seq = 0
while seq < N:
    n = min(BATCH, N - seq)
    if n == BATCH:
        data = full_fmt.pack(*range(seq, seq + n))
    else:
        data = struct.pack(f">{n}Q", *range(seq, seq + n))
    for c in conns:
        c.sendall(data)
    seq += n

for c in conns:
    c.close()
print(f"Server: {N} mesaj x {CLIENTS} client gonderildi")