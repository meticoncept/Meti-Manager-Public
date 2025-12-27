from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import ReceivedEmail
# Assurez-vous que le chemin apps.entities.models est correct selon votre projet
from apps.entities.models import PersonnePhysique, PersonneMorale 

@receiver(post_save, sender=ReceivedEmail)
def auto_link_client(sender, instance, created, **kwargs):
    """
    Dès qu'un mail est créé, on cherche si l'expéditeur existe dans les clients.
    """
    # 1. On ne travaille que si c'est un NOUVEAU mail et qu'il n'est pas déjà lié
    if not created or instance.client:
        return

    # 2. On nettoie l'email (minuscule, sans espaces) pour comparer proprement
    # (Parfois l'email arrive sous forme "Marc <marc@fb.com>", on essaie de gérer ça simplement ici)
    sender = instance.sender_email.lower().strip()
    
    # Si l'email contient des < >, on extrait ce qu'il y a dedans
    if "<" in sender and ">" in sender:
        import re
        match = re.search(r'<(.*?)>', sender)
        if match:
            sender = match.group(1)

    print(f"🕵️ Détective Inbox : Recherche du client pour l'email '{sender}'...")

    # 3. Recherche dans les Personnes Physiques
    # (On utilise __iexact pour ignorer les majuscules/minuscules)
    physique = PersonnePhysique.objects.filter(email__iexact=sender).first()
    if physique:
        instance.client = physique
        instance.save()
        print(f"✅ Trouvé ! Lié à la personne physique : {physique}")
        return

    # 4. Recherche dans les Sociétés (Personnes Morales)
    morale = PersonneMorale.objects.filter(email__iexact=sender).first()
    if morale:
        instance.client = morale
        instance.save()
        print(f"✅ Trouvé ! Lié à la société : {morale}")
        return

    print("❌ Aucun client connu avec cet email.")