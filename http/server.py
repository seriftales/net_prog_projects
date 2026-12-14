import asyncio
from websockets.asyncio.server import serve, broadcast

oyuncular = {}      # bağlantı -> {"isim", "puan", "hak"}
basladi = False
gizli = ""


def gecerli(sayi):
    return len(sayi) == 4 and len(set(sayi)) == 4 and set(sayi) <= set("0123456789")



def herkese(mesaj):
    print(mesaj)
    broadcast(oyuncular, mesaj)
    

def baslat():
    global basladi
    basladi = True
    for o in oyuncular.values():
        o["puan"], o["hak"] = 100, 10
    herkese("=== OYUN BAŞLADI === Her tahmin -10 puan, 10 hakkın var. İlk bulan kazanır!")


async def bitir(sonuc):
    global basladi
    basladi = False
    herkese(sonuc)
    herkese("Gizli sayı: " + gizli)
    for o in oyuncular.values():
        herkese(f"{o['isim']}: {o['puan']} puan")
    herkese("OYUN BİTTİ.")
    baglantilar = list(oyuncular)
    oyuncular.clear()
    for ws in baglantilar:
        await ws.close()


async def elenme_kontrol():
    if basladi and all(o["hak"] == 0 for o in oyuncular.values()):
        await bitir("Kimse sayıyı bulamadı, kazanan yok!")


async def tahmin_yap(ws, tahmin):
    o = oyuncular[ws]
    if not basladi:
        await ws.send("Oyun henüz başlamadı, bekle.")
    elif o["hak"] == 0:
        await ws.send("Elendin, artık sadece izleyebilirsin.")
    elif not gecerli(tahmin):
        await ws.send("Geçersiz tahmin! 4 farklı rakam gir.")
    else:
        o["puan"] -= 10
        o["hak"] -= 1
        arti = sum(a == b for a, b in zip(tahmin, gizli))   # sayı doğru ve yerinde
        eksi = len(set(tahmin) & set(gizli)) - arti         # sayı doğru ama yerinde değil
        herkese(f"{o['isim']}: **** {arti}+ {eksi}-  (puan: {o['puan']})")

        if arti == 4:
            await bitir(f"KAZANAN: {o['isim']}")
        elif o["hak"] == 0:
            herkese(f"{o['isim']} ELENDİ!")
            await elenme_kontrol()



async def client_baglandi(ws):
    global basladi
    isim = (await ws.recv()).strip()            # ilk mesaj: oyuncunun adı
    if basladi:
        await ws.send("Oyun zaten başladı, katılamazsın.")
        return

    oyuncular[ws] = {"isim": isim, "puan": 100, "hak": 10}
    await ws.send(f"Hoş geldin {isim}!")
    herkese(f"{isim} katıldı. Toplam: {len(oyuncular)}")

    try:
        async for mesaj in ws:
            if ws in oyuncular:
                await tahmin_yap(ws, str(mesaj).strip())
    finally:                                    # client ayrıldı
        if oyuncular.pop(ws, None):
            herkese(f"{isim} ayrıldı.")
            if not oyuncular:
                basladi = False
            await elenme_kontrol()


async def main():
    async with serve(client_baglandi, "0.0.0.0", 5000):
        print("Sunucu 5000 portunda. Komutlar: start, quit")
        while True:
            komut = await asyncio.to_thread(input)
            if komut == "quit":
                break
            if komut == "start":
                if basladi:
                    print("Oyun zaten başladı.")
                elif len(oyuncular) < 2:
                    print("En az 2 client gerekli.")
                else:
                    baslat()



while not gecerli(gizli) or gizli[0] == "0":
    gizli = input("Gizli sayı (4 farklı rakam, 0 ile başlamaz): ").strip()

asyncio.run(main())
