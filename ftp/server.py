import argparse
import os
import random
import socket
import threading

CHUNK_SIZE = 65536  
PASV_TIMEOUT = 10.0  


def resolve_safe_path(root_dir: str, filename: str) -> str | None:
    root_real = os.path.realpath(root_dir)
    target_real = os.path.realpath(os.path.join(root_real, filename))
    if os.path.commonpath([root_real, target_real]) != root_real:
        return None
    if target_real == root_real:
        return None
    return target_real


def send_line(conn: socket.socket, message: str) -> None:
    conn.sendall(f"{message}\r\n".encode("utf-8"))


def handle_pasv(conn: socket.socket, host: str, port_range: tuple[int, int]) -> socket.socket | None:
    data_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    data_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    start_port, end_port = port_range
    ports = list(range(start_port, end_port + 1))
    random.shuffle(ports)

    bound_port = None
    for port in ports:
        try:
            data_socket.bind((host, port))
            bound_port = port
            break
        except OSError:
            continue

    if bound_port is None:
        data_socket.close()
        send_line(conn, "425 Kullanilabilir pasif port yok.")
        return None

    data_socket.listen(1)
    data_socket.settimeout(PASV_TIMEOUT)

    server_ip = conn.getsockname()[0]
    h1, h2, h3, h4 = server_ip.split(".")
    p1, p2 = divmod(bound_port, 256)

    send_line(conn, f"227 Entering Passive Mode ({h1},{h2},{h3},{h4},{p1},{p2}).")

    try:
        data_conn, data_addr = data_socket.accept()
        print(f"[PASV] Veri baglantisi kuruldu: {data_addr} -> port {bound_port}")
        return data_conn
    except socket.timeout:
        print(f"[PASV] Zaman asimi: port {bound_port} kapatildi.")
        return None
    finally:
        data_socket.close()


def handle_list(conn: socket.socket, data_conn: socket.socket | None, root_dir: str) -> None:
    if not data_conn:
        send_line(conn, "425 Veri baglantisi yok. Once PASV gonderin.")
        return

    try:
        send_line(conn, "150 Dosya listesi gonderiliyor.")
        entries = sorted(os.listdir(root_dir))
        lines = []
        for entry in entries:
            full_path = os.path.join(root_dir, entry)
            if os.path.isfile(full_path):
                size = os.path.getsize(full_path)
                lines.append(f"[FILE] {entry} ({size} bytes)")
            elif os.path.isdir(full_path):
                lines.append(f"[DIR]  {entry}")

        payload = ("\r\n".join(lines) + "\r\n") if lines else "(Klasor bos)\r\n"
        data_conn.sendall(payload.encode("utf-8"))
        data_conn.close()
        send_line(conn, "226 Transfer tamamlandi.")
    except OSError as exc:
        data_conn.close()
        send_line(conn, f"550 Listeleme hatasi: {exc}")


def handle_retr(conn: socket.socket, data_conn: socket.socket | None, root_dir: str, filename: str) -> None:
    if not data_conn:
        send_line(conn, "425 Veri baglantisi yok. Once PASV gonderin.")
        return

    target_path = resolve_safe_path(root_dir, filename)
    if not target_path or not os.path.isfile(target_path):
        data_conn.close()
        send_line(conn, "550 Dosya bulunamadi veya erisim reddedildi.")
        return

    try:
        send_line(conn, "150 Dosya transferi basliyor.")
        with open(target_path, "rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                data_conn.sendall(chunk)
        data_conn.close()
        send_line(conn, "226 Transfer tamamlandi.")
    except OSError as exc:
        data_conn.close()
        send_line(conn, f"550 Indirme hatasi: {exc}")


def handle_stor(conn: socket.socket, data_conn: socket.socket | None, root_dir: str, filename: str) -> None:
    if not data_conn:
        send_line(conn, "425 Veri baglantisi yok. Once PASV gonderin.")
        return

    clean_name = os.path.basename(filename)
    target_path = resolve_safe_path(root_dir, clean_name)
    if not target_path or os.path.isdir(target_path):
        data_conn.close()
        send_line(conn, "550 Gecersiz dosya adi.")
        return

    try:
        send_line(conn, "150 Dosya yukleme basliyor.")
        with open(target_path, "wb") as f:
            while chunk := data_conn.recv(CHUNK_SIZE):
                f.write(chunk)
        data_conn.close()
        send_line(conn, "226 Yukleme tamamlandi.")
    except OSError as exc:
        data_conn.close()
        send_line(conn, f"550 Yukleme hatasi: {exc}")


def handle_client(conn: socket.socket, addr: tuple[str, int], host: str, root_dir: str, port_range: tuple[int, int]) -> None:
    print(f"[+] Yeni baglanti: {addr[0]}:{addr[1]}")
    send_line(conn, "220 FTP Sunucusuna Hosgeldiniz.")
    data_conn: socket.socket | None = None

    try:
        with conn.makefile("r", encoding="utf-8", errors="replace") as reader:
            for raw_line in reader:
                line = raw_line.strip()
                if not line:
                    continue

                print(f"[{addr[0]}:{addr[1]}] >>> {line}")
                parts = line.split(" ", 1)
                cmd = parts[0].upper()
                arg = parts[1].strip() if len(parts) > 1 else None

                if cmd == "PASV":
                    if data_conn:
                        data_conn.close()
                    data_conn = handle_pasv(conn, host, port_range)
                elif cmd == "LIST":
                    handle_list(conn, data_conn, root_dir)
                    data_conn = None
                elif cmd == "RETR":
                    if not arg:
                        send_line(conn, "501 Dosya adi belirtilmedi.")
                    else:
                        handle_retr(conn, data_conn, root_dir, arg)
                        data_conn = None
                elif cmd == "STOR":
                    if not arg:
                        send_line(conn, "501 Dosya adi belirtilmedi.")
                    else:
                        handle_stor(conn, data_conn, root_dir, arg)
                        data_conn = None
                elif cmd == "QUIT":
                    send_line(conn, "221 Gule Gule.")
                    break
                else:
                    send_line(conn, "502 Komut desteklenmiyor.")
    except (ConnectionResetError, BrokenPipeError):
        print(f"[-] Baglanti koptu: {addr[0]}:{addr[1]}")
    finally:
        if data_conn:
            data_conn.close()
        conn.close()
        print(f"[-] Oturum kapatildi: {addr[0]}:{addr[1]}")


def start_server(host: str, port: int, root_dir: str, port_range: tuple[int, int]) -> None:
    os.makedirs(root_dir, exist_ok=True)
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((host, port))
    server_socket.listen(10)

    print(f"FTP Sunucusu {host}:{port} adresinde dinliyor...")
    print(f"Paylasim dizini: {os.path.realpath(root_dir)}")

    try:
        while True:
            conn, addr = server_socket.accept()
            thread = threading.Thread(
                target=handle_client,
                args=(conn, addr, host, root_dir, port_range),
                daemon=True,
            )
            thread.start()
    except KeyboardInterrupt:
        print("\nSunucu kapatiliyor...")
    finally:
        server_socket.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-threaded Passive FTP Server")
    parser.add_argument("--host", default="0.0.0.0", help="Dinlenecek IP (varsayilan: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=2121, help="Kontrol portu (varsayilan: 2121)")
    parser.add_argument("--dir", default="shared_files", help="Sunucu kok dizini (varsayilan: shared_files)")
    parser.add_argument("--pasv-start", type=int, default=50000, help="Pasif port baslangici")
    parser.add_argument("--pasv-end", type=int, default=50050, help="Pasif port bitisi")
    args = parser.parse_args()

    start_server(args.host, args.port, args.dir, (args.pasv_start, args.pasv_end))