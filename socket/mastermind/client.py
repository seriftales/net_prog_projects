import socket
import threading
import sys

server_ip = '127.0.0.1'
server_port = 5555

def receive_messages(sock):
    buffer = ""
    while True:
        try:
            data = sock.recv(1024).decode('utf-8')
            if not data:
                print("server baglantiyi kapatti.")
                break
            
            buffer += data
            
            while "\n" in buffer:
                msg, buffer = buffer.split("\n", 1)
                
                if msg == "[sira_sende]":
                    while True:
                        guess = input("\n>> sira sende! 4 rakamli benzersiz bir sayi gir: ")
                        if len(guess) == 4 and guess.isdigit() and len(set(guess)) == 4:
                            sock.send(guess.encode('utf-8'))
                            break
                        else:
                            print("hatali format! (ornek: 1023, 9876)")
                else:
                    print(msg)
                    
        except Exception as e:
            print("baglanti koptu veya hata olustu.")
            break
            
    sock.close()
    sys.exit(0)

def main():
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((server_ip, server_port))
    except Exception as e:
        print("servera baglanilamadi. serverin acik oldugundan emin ol.")
        return

    receive_thread = threading.Thread(target=receive_messages, args=(client,))
    receive_thread.daemon = True
    receive_thread.start()

    receive_thread.join()

if __name__ == "__main__":
    main()