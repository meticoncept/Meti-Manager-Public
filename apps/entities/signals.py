from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.entities.models.person_moral import PersonneMorale
from apps.entities.models.person_phys import PersonnePhysique
from apps.entities.models.onboarding import OnboardingTask

# LISTE COMMUNE (Indépendants & Sociétés)
COMMON_STEPS = [
    "1. Identification (eID / Admin)",
    "2. Analyse Risque AML / LAB 🛡️", # CRITIQUE : Avant la signature !
    "3. Établir le Devis",
    "4. Signature Lettre de Mission (LDM) ✍️",
    "5. Mandats CSAM & Procurations",
    "6. Courrier confrère (Si reprise dossier)",
    "7. Activation TVA (604A)",
    "8. Guichet d'entreprise (BCE)",
    "9. Setup Logiciel Comptable",
    "10. Inscription Meti-Box 📦",
    "11. Inscription Meti-Bills 💶"
]

# LISTE SPÉCIFIQUE SOCIÉTÉS (PM)
PM_STEPS = [
    "12. Identification Bénéficiaires Effectifs (Interne)",
    "13. Registre UBO (SPF Finances) 💰",
]

@receiver(post_save, sender=PersonneMorale)
def create_onboarding_pm(sender, instance, created, **kwargs):
    if created:
        # Tâches communes + Spécifiques Société
        full_list = COMMON_STEPS + PM_STEPS
        for step in full_list:
            OnboardingTask.objects.create(client_pm=instance, name=step)

@receiver(post_save, sender=PersonnePhysique)
def create_onboarding_pp(sender, instance, created, **kwargs):
    if created:
        # Tâches communes uniquement
        for step in COMMON_STEPS:
            OnboardingTask.objects.create(client_pp=instance, name=step)