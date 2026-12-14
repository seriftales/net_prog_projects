import platform
import os
import time
import dns.message
import dns.query
import dns.rdatatype
import dns.exception

DNS_CACHE = {}

ROOT_SERVER_IP = "198.41.0.4"  # A.ROOT-SERVERS.NET

#Sistemin yerel hosts dosyasini kontrol et ve oku
def check_hosts_file(domain):
    system = platform.system()
    if system == "Windows":
        hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    else:
        hosts_path = "/etc/hosts"

    if not os.path.exists(hosts_path):
        return None

    try:
        with open(hosts_path, 'r') as file:
            for line in file:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    ip = parts[0]
                    domains = parts[1:]
                    if domain in domains:
                        return ip
    except Exception as e:
        print(f"[ERROR] Hosts dosyasi okunurken hata: {e}")
    
    return None

#TTL suresine gore onbellek kontrolu
def check_cache(domain):
    if domain in DNS_CACHE:
        record = DNS_CACHE[domain]
        if time.time() < record['expires_at']:
            return record['ip']
        else:
            del DNS_CACHE[domain]
    return None

#Bulunan IP'yi onbellege yaz.
def add_to_cache(domain, ip, ttl):
    expires_at = time.time() + ttl
    DNS_CACHE[domain] = {'ip': ip, 'expires_at': expires_at}

#Glue Record cek
def get_ip_from_additional(response):
    for rrset in response.additional:
        if rrset.rdtype == dns.rdatatype.A:
            return rrset[0].address
    return None 

#Iteratif cozumleme motoru 
def resolve_domain(domain):
    print(f"\nSorgulanan domain: {domain}")

    # Hosts Kontrolu
    hosts_ip = check_hosts_file(domain)
    if hosts_ip:
        print(f"[0] Hosts dosyasinda bulundu!")
        print(f"RESULT: {domain} -> {hosts_ip}")
        return

    # Cache Kontrolu
    cached_ip = check_cache(domain)
    if cached_ip:
        print(f"[0] Onbellekte bulundu!")
        print(f"RESULT: {domain} -> {cached_ip}")
        return

    # Iteratif cozumleme parametreleri
    current_server_ip = ROOT_SERVER_IP
    step = 1
    server_type_name = "Root Sunucu"

    try:
        while True:
          
            print(f"[{step}] {server_type_name} baglaniliyor ({current_server_ip})...")
            
            # DNS sorgusu olustur
            query = dns.message.make_query(domain, dns.rdatatype.A)
            
            # Sorguyu UDP ile gonder 
            response = dns.query.udp(query, current_server_ip, timeout=10)
            
          
            if len(response.answer) > 0:
                target_ip = None
                ttl = 300 
                
                for rrset in response.answer:
                    # A kaydi ise 
                    if rrset.rdtype == dns.rdatatype.A:
                        target_ip = rrset[0].address
                        ttl = rrset.ttl
                        break

                    # CNAME ise 
                    elif rrset.rdtype == dns.rdatatype.CNAME:
                        cname_target = rrset[0].target.to_text().strip('.')
                        print(f"-> CNAME yonlendirmesi yakalandi: {cname_target}")
                
                if target_ip:
                    print("-> A Kaydi bulundu!")
                    add_to_cache(domain, target_ip, ttl)
                    print(f"RESULT: {domain} -> {target_ip}")
                    return
                else:
                    print("-> A Kaydi bulunamadi.")
                    return

            #Bir alt sunucuya yonlendir (delegasyon) 
            next_server_ip = get_ip_from_additional(response)
            
            if not next_server_ip:

                print("-> ERROR: Yonlendirilecek yeni bir sunucu IP'si bulunamadi.Glue record yok!")
                return

            # 1-> TLD 2 -> Yetkili 3 -> Alt Sunucu 
            if step == 1:
                print(f"-> TLD yaniti alindi ({next_server_ip})")
                server_type_name = "TLD Sunucusu"
            elif step == 2:
                print(f"-> Yetkili sunucu yaniti alindi ({next_server_ip})")
                server_type_name = "Yetkili Sunucu"
            else:
                print(f"-> Alt sunucu yaniti alindi ({next_server_ip})")
                server_type_name = "Alt Sunucu"

            current_server_ip = next_server_ip
            step += 1

    except dns.exception.Timeout:
        print(f"-> ERROR: {current_server_ip} sunucusuna baglanti zaman asimina ugradi.")
    except Exception as e:
        print(f"-> ERROR: {str(e)}")

if __name__ == "__main__":
    while True:
        print("\n***DNS RESOLVER***  Cikis icin q'ya basiniz ")
        hedef_domain = input("\nCozumlenecek alan adi: ").strip()
        if hedef_domain.lower() == 'q':
            break
        if hedef_domain:
            resolve_domain(hedef_domain)

