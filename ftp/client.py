import argparse
import os
import re
import socket

CHUNK_SIZE = 65536  # 64 KB


def get_response(reader) -> str:
    line = reader.readline()
    if not line:
        raise ConnectionError("Sunucu baglantiyi kapatti.")
    response = line.strip()
    print(f"<<< {response}")
    return response


def send_command(sock: socket.socket, cmd: str) -> None:
    sock.sendall(f"{cmd}\r\n".encode("utf-8"))
    print(f">>> {cmd}")


def enter_pasv(sock: socket.socket, reader) -> socket.socket | None:
    send_command(sock, "PASV")
    response = get_response(reader)

    match = re.search(r"\((\d+),(\d+),(\d+),(\d+),(\d+),(\d+)\)", response)
    if not match:
        print("[!] PASV yaniti ayristirilamadi.")
        return None

    p_ip = ".".join(match.groups()[:4])
    p_port = int(match.group(5)) * 256 + int(match.group(6))

    data_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    data_socket.settimeout(10.0)
    data_socket.connect((p_ip, p_port))
    return data_socket


def list_files(sock: socket.socket, reader) -> None:
    data_socket = enter_pasv(sock, reader)
    if not data_socket:
        return

    send_command(sock, "LIST")
    resp = get_response(reader)
    if not resp.startswith("150"):
        data_socket.close()
        return

    chunks = []
    while chunk := data_socket.recv(CHUNK_SIZE):
        chunks.append(chunk)
    data_socket.close()

    print("--- Sunucudaki Dosyalar ---")
    print(b"".join(chunks).decode("utf-8", errors="replace").strip())
    print("---------------------------")
    get_response(reader)


def download_file(sock: socket.socket, reader, filename: str, download_dir: str) -> None:
    data_socket = enter_pasv(sock, reader)
    if not data_socket:
        return

    send_command(sock, f"RETR {filename}")
    resp = get_response(reader)
    if not resp.startswith("150"):
        data_socket.close()
        return

    os.makedirs(download_dir, exist_ok=True)
    local_path = os.path.join(download_dir, os.path.basename(filename))

    try:
        with open(local_path, "wb") as f:
            while chunk := data_socket.recv(CHUNK_SIZE):
                f.write(chunk)
        print(f"[+] Indirildi: {local_path}")
    except OSError as exc:
        print(f"[!] Dosya yazma hatasi: {exc}")
    finally:
        data_socket.close()

    get_response(reader)


def upload_file(sock: socket.socket, reader, local_path: str) -> None:
    if not os.path.isfile(local_path):
        print(f"[!] Yerel dosya bulunamadi: {local_path}")
        return

    data_socket = enter_pasv(sock, reader)
    if not data_socket:
        return

    remote_name = os.path.basename(local_path)
    send_command(sock, f"STOR {remote_name}")
    resp = get_response(reader)
    if not resp.startswith("150"):
        data_socket.close()
        return

    try:
        with open(local_path, "rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                data_socket.sendall(chunk)
        print(f"[+] Yuklendi: {remote_name}")
    except OSError as exc:
        print(f"[!] Dosya okuma/gonderme hatasi: {exc}")
    finally:
        data_socket.close()

    get_response(reader)


def print_help() -> None:
    print("Komutlar:")
    print("  list               -> Sunucudaki dosyalari listeler")
    print("  get <dosya_adi>    -> Sunucudan dosya indirir")
    print("  put <dosya_yolu>   -> Sunucuya dosya yukler")
    print("  help               -> Bu yardimi gosterir")
    print("  quit               -> Baglantiyi kapatir")


def main(host: str, port: int, download_dir: str) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((host, port))
        print(f"[+] {host}:{port} adresine baglanildi.")
        with sock.makefile("r", encoding="utf-8", errors="replace") as reader:
            get_response(reader)
            print_help()

            while True:
                try:
                    raw_input = input("\nftp> ").strip()
                except (EOFError, KeyboardInterrupt):
                    raw_input = "quit"

                if not raw_input:
                    continue

                parts = raw_input.split(" ", 1)
                cmd = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else None

                if cmd in ("list", "ls"):
                    list_files(sock, reader)
                elif cmd == "get":
                    if not arg:
                        print("Kullanim: get <dosya_adi>")
                    else:
                        download_file(sock, reader, arg, download_dir)
                elif cmd == "put":
                    if not arg:
                        print("Kullanim: put <yerel_dosya_yolu>")
                    else:
                        upload_file(sock, reader, arg)
                elif cmd == "help":
                    print_help()
                elif cmd in ("quit", "exit"):
                    send_command(sock, "QUIT")
                    get_response(reader)
                    break
                else:
                    print("Bilinmeyen komut. 'help' yazarak komutlari gorebilirsiniz.")
    except (ConnectionError, OSError) as exc:
        print(f"[!] Baglanti hatasi: {exc}")
    finally:
        sock.close()
        print("[-] Baglanti kapatildi.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Interactive Passive FTP Client")
    parser.add_argument("--host", default="127.0.0.1", help="Sunucu IP (varsayilan: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=2121, help="Sunucu portu (varsayilan: 2121)")
    parser.add_argument("--download-dir", default="downloads", help="Indirme klasoru (varsayilan: downloads)")
    args = parser.parse_args()

    main(args.host, args.port, args.download_dir)