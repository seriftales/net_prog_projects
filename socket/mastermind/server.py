import socket
import random

server_ip = '127.0.0.1'
server_port = 5555
max_players = 2

clients = [] 
client_info = {} 
secret_number = ""
game_active = False
current_turn = 0

def generate_number():
    return "".join(random.sample('0123456789', 4))

def calculate_hint(guess, secret):
    plus = sum(1 for i in range(4) if guess[i] == secret[i])
    minus = sum(1 for i in range(4) if guess[i] in secret and guess[i] != secret[i])
    return f"{plus}+ {minus}-"

def broadcast(msg):
    for c in clients:
        if client_info[c]["active"]:
            try:
                c.send((msg + "\n").encode('utf-8'))
            except:
                pass
            
def handle_disconnect(c, reason="koptu"):
    if client_info[c]["active"]:
        client_info[c]["active"] = False
        client_id = client_info[c]["id"]
        broadcast(f"[sistem] oyuncu {client_id} baglantiyi kesti ({reason}).")

def game_loop():
    global current_turn, game_active
    broadcast(f"[sistem] oyun basladi! toplam {max_players} kisi. sirasi gelen tahmin yapacak.")
    
    while game_active:
        active_count = sum(1 for c in clients if client_info[c]["active"] and client_info[c]["guesses"] < 10)
        
        if active_count == 0:
            broadcast(f"[sistem] oyun bitti! kimse kazanamadi. gizli sayi: {secret_number}")
            break

        current_client = clients[current_turn]
        info = client_info[current_client]

        if not info["active"] or info["guesses"] >= 10:
            current_turn = (current_turn + 1) % max_players
            continue

        try:
            current_client.send("[sira_sende]\n".encode('utf-8'))            
            current_client.settimeout(30.0) 
            data = current_client.recv(1024).decode('utf-8').strip()
            current_client.settimeout(None) 
            
            if not data:
                handle_disconnect(current_client, "beklenmedik kopukluk")
                continue

            info["guesses"] += 1
            hint = calculate_hint(data, secret_number)
            
            if hint == "4+ 0-":
                score = (11 - info["guesses"]) * 10
                broadcast(f"[sistem] oyuncu {info['id']} kazandi! puan: {score} sayi: {secret_number}")
                game_active = False
                break
            else:
                broadcast(f"[oyun] oyuncu {info['id']} ipucu aldi: {hint}")
            
        except socket.timeout:
            handle_disconnect(current_client, "afk kaldi")
            current_client.close()
        except Exception as e:
            handle_disconnect(current_client, "hata")

        current_turn = (current_turn + 1) % max_players

    for c in clients:
        c.close()

def main():
    global secret_number, game_active
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server.bind((server_ip, server_port))
    server.listen(max_players)
    print(f"server {server_ip}:{server_port} adresinde lobi olusturdu, dinliyor...")

    client_id_counter = 1
    while len(clients) < max_players:
        conn, addr = server.accept()
        clients.append(conn)
        client_info[conn] = {"id": client_id_counter, "guesses": 0, "active": True}
        print(f"oyuncu {client_id_counter} baglandi: {addr}")
        conn.send(f"[sistem] lobiye katildin. oyuncu {client_id_counter}. diger oyuncular bekleniyor...\n".encode('utf-8'))        
        client_id_counter += 1

    secret_number = generate_number()
    print(f"server log: gizli sayi {secret_number}")
    game_active = True
    
    game_loop()

if __name__ == "__main__":
    main()