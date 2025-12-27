import imaplib
import email
from email.header import decode_header
from django.utils.timezone import now
from .models import EmailAccount, ReceivedEmail

def fetch_emails_from_imap(user):
    """
    Connecte au serveur IMAP configuré pour cet utilisateur.
    Récupère les messages non lus (UNSEEN).
    """
    # 1. Récupérer le compte de l'utilisateur connecté
    account = EmailAccount.objects.filter(user=user, is_active=True).first()
    
    if not account or not account.password:
        raise Exception("Configuration email manquante ou mot de passe vide.")

    # 2. Connexion au serveur
    try:
        # On utilise les champs de votre modèle : imap_server et imap_port
        mail = imaplib.IMAP4_SSL(account.imap_server, account.imap_port)
        mail.login(account.email_address, account.password)
        mail.select("inbox")
    except Exception as e:
        raise Exception(f"Échec de connexion IMAP : {e}")

    # 3. Recherche des emails non lus
    status, messages = mail.search(None, '(UNSEEN)')
    email_ids = messages[0].split()
    
    count = 0
    for e_id in email_ids:
        try:
            # Récupération des données brutes du mail
            _, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Décodage du Sujet
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8")
                    
                    # Décodage de l'Expéditeur
                    sender = msg.get("From")
                    
                    # Extraction du corps du message (en texte brut)
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                try:
                                    body = part.get_payload(decode=True).decode()
                                except: pass
                    else:
                        try:
                            body = msg.get_payload(decode=True).decode()
                        except: pass

                    # Protection contre les doublons via le Message-ID unique
                    msg_id_header = msg.get("Message-ID", "").strip()
                    unique_id = msg_id_header if msg_id_header else f"imap-{e_id.decode()}-{now().timestamp()}"
                    
                    if not ReceivedEmail.objects.filter(message_id=unique_id).exists():
                        ReceivedEmail.objects.create(
                            account=account,
                            message_id=unique_id,
                            subject=subject,
                            sender_name=sender,
                            sender_email=sender, 
                            body_text=body[:10000] if body else "",
                            received_at=now(),
                            is_processed=False
                        )
                        count += 1
        except Exception as e:
            print(f"Erreur lors de l'import d'un mail : {e}")
            continue
    
    # 4. Mise à jour de la date de synchronisation
    account.last_sync = now()
    account.save()
    
    mail.logout()
    return count