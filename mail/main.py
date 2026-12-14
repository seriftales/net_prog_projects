from config import load_env
from database import get_email_detail, init_db, list_local_emails
from generate_samples import generate_all
from imap_client import fetch_imap_metadata
from pop3_client import fetch_pop3_emails
from smtp_client import send_email


def handle_send_email(config: dict) -> None:
    print("\n--- SMTP E-Posta Gonderimi ---")
    raw_to = input("Alicilar (virgulle ayirin): ").strip()
    recipients = [r.strip() for r in raw_to.split(",") if r.strip()]
    subject = input("Konu: ").strip()
    body = input("Mesaj govdesi: ").strip()
    raw_att = input(
        "Ek dosya yollari (virgulle ayirin, hazir ornekler icin 'samples' yazin, bossa Enter): "
    ).strip()

    if raw_att.lower() == "samples":
        sample_files = generate_all()
        attachments = [str(p) for p in sample_files]
    else:
        attachments = [a.strip() for a in raw_att.split(",") if a.strip()]

    send_email(config, recipients, subject, body, attachments)
    print("E-posta basariyla gonderildi.")


def handle_pop3_sync(config: dict) -> None:
    print("\n--- POP3 ile E-Posta Indirme ---")
    raw_limit = input("Son kac e-posta kontrol edilsin? (Varsayilan 10): ").strip()
    limit = int(raw_limit) if raw_limit.isdigit() else 10

    stats = fetch_pop3_emails(config, limit=limit)
    print(
        f"Sunucudaki toplam: {stats['total_on_server']} | "
        f"Yeni indirilen: {stats['downloaded']} | "
        f"Zaten mevcut (atlanan): {stats['skipped']}"
    )


def handle_list_local(config: dict) -> None:
    print("\n--- Yerel SQLite Gelen Kutusu ---")
    emails = list_local_emails(config["db_path"], limit=20)
    if not emails:
        print("Yerel veritabaninda kayitli e-posta yok.")
        return

    for item in emails:
        print(
            f"[{item['id']}] {item['date']} | {item['sender']} | "
            f"{item['subject']} (Ek: {item['attachment_count']})"
        )

    raw_id = input("\nDetayini gormek istediginiz mail ID (iptal icin Enter): ").strip()
    if raw_id.isdigit():
        detail = get_email_detail(config["db_path"], int(raw_id))
        if not detail:
            print("Kayit bulunamadi.")
            return
        print("\n" + "=" * 60)
        print(f"Kimden : {detail['sender']}")
        print(f"Kime   : {detail['recipient']}")
        print(f"Tarih  : {detail['date']}")
        print(f"Konu   : {detail['subject']}")
        print("-" * 60)
        print(detail["body"])
        if detail["attachments"]:
            print("-" * 60)
            print("Ekler:")
            for att in detail["attachments"]:
                print(
                    f" - {att['filename']} ({att['content_type']}, "
                    f"{att['size_bytes']} byte) -> {att['file_path']}"
                )
        print("=" * 60)


def handle_imap_metadata(config: dict) -> None:
    print("\n--- IMAP Sunucu Metadata Sorgusu ---")
    raw_limit = input("Son kac e-postanin ustverisi cekilsin? (Varsayilan 10): ").strip()
    limit = int(raw_limit) if raw_limit.isdigit() else 10

    data = fetch_imap_metadata(config, limit=limit)
    print(f"\nSunucudaki toplam e-posta sayisi (INBOX): {data['total_count']}\n")
    for idx, msg in enumerate(data["messages"], start=1):
        print(f"{idx}. Tarih : {msg['date']}")
        print(f"   Kimden: {msg['from']}")
        print(f"   Konu  : {msg['subject']}\n")


def main() -> None:
    config = load_env()
    init_db(config["db_path"])

    while True:
        print("\n=== E-Posta Istemcisi (SMTP + POP3 + IMAP) ===")
        print("1. SMTP ile E-Posta Gonder")
        print("2. POP3 ile E-Posta Indir ve SQLite'a Kaydet")
        print("3. Yerel Gelen Kutusunu Goruntule (SQLite)")
        print("4. IMAP ile Sunucu Metadata ve Sayi Sorgula")
        print("5. Hazir Test Eklerini Olustur (TXT, PNG, PDF)")
        print("0. Cikis")

        choice = input("Seciminiz: ").strip()
        try:
            if choice == "1":
                handle_send_email(config)
            elif choice == "2":
                handle_pop3_sync(config)
            elif choice == "3":
                handle_list_local(config)
            elif choice == "4":
                handle_imap_metadata(config)
            elif choice == "5":
                files = generate_all()
                print("Olusturuldu:", ", ".join(str(f) for f in files))
            elif choice == "0":
                print("Cikis yapiliyor.")
                break
            else:
                print("Gecersiz secim.")
        except Exception as exc:
            print(f"[HATA] {exc}")


if __name__ == "__main__":
    main()