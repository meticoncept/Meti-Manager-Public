from django.core.management.base import BaseCommand
from django.utils.timezone import now
from apps.inbox.models import ReceivedEmail, EmailAccount
import uuid  # <--- C'est la clé pour générer des IDs uniques

class Command(BaseCommand):
    help = "Génère des emails de démonstration pour tester l'Inbox"

    def handle(self, *args, **options):
        # 1. On s'assure qu'on a un compte email par défaut
        account, _ = EmailAccount.objects.get_or_create(
            email_address="contact@meticoncept.be",
            defaults={
                'host': 'imap.gmail.com',
                'username': 'meticoncept2021@gmail.com',
                'password_encrypted': 'demo'
            }
        )

        self.stdout.write("📧 Génération des emails de démo...")

        # Liste des scénarios de mails
        scenarios = [
            {
                "sender_name": "Marc Zuckerberg",
                "sender_email": "ceo@facebook.com",
                "subject": "URGENT : Question sur la déductibilité voiture",
                "body": "Bonjour,\n\nJe compte acheter une Porsche Taycan électrique pour la société.\nEst-ce que c'est déductible à 100% en Belgique ?\n\nMerci,\nMarc"
            },
            {
                "sender_name": "Administration TVA",
                "sender_email": "noreply@minfin.fgov.be",
                "subject": "Accusé de réception déclaration TVA",
                "body": "Votre déclaration périodique a bien été reçue.\nRéférence: 2025-Q4-123456."
            },
            {
                "sender_name": "Client Chiant",
                "sender_email": "client.chiant@gmail.com",
                "subject": "Facture Restaurant",
                "body": "Voici ma note de resto de ce midi (150€).\nC'est pour le bilan.\n\nBien à vous."
            }
        ]

        created_count = 0
        for scenario in scenarios:
            # On utilise uuid.uuid4() pour garantir un ID unique à chaque fois !
            unique_id = str(uuid.uuid4())

            email = ReceivedEmail.objects.create(
                message_id=unique_id,  # <--- ICI : ID UNIQUE GÉNÉRÉ
                account=account,
                subject=scenario["subject"],
                sender_name=scenario["sender_name"],
                sender_email=scenario["sender_email"],
                body_text=scenario["body"],
                received_at=now(),
                is_processed=False
            )
            created_count += 1
            self.stdout.write(f"  + Créé : {scenario['subject']}")

        self.stdout.write(self.style.SUCCESS(f"✅ Terminé ! {created_count} emails ajoutés."))