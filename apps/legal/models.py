import uuid
import random
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
# Imports des clients
from apps.entities.models import PersonneMorale, PersonnePhysique

# ==============================================================================
# 1. CONFIGURATIONS API
# ==============================================================================

class CompanyWebConfig(models.Model):
    """
    Stocke les identifiants de connexion au service Companyweb.
    """
    username = models.CharField("Nom d'utilisateur / Login", max_length=100)
    password = models.CharField("Mot de passe / Clé API", max_length=100)
    is_active = models.BooleanField("Activer l'intégration", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Configuration Companyweb ({self.username})"

    class Meta:
        verbose_name = "Configuration Companyweb"

class BceConfig(models.Model):
    """
    Configuration pour l'API BCE Public Search.
    """
    username = models.CharField("User ID (BCE)", max_length=100)
    password = models.CharField("Mot de passe", max_length=100)
    is_active = models.BooleanField("Activer l'API BCE", default=True)
    use_production = models.BooleanField("Mode Production", default=True, help_text="Décocher pour utiliser l'environnement de test")

    def __str__(self):
        return "Configuration BCE"

    class Meta:
        verbose_name = "Configuration BCE"

# ==============================================================================
# 2. LETTRE DE MISSION SÉCURISÉE
# ==============================================================================

class LettreMission(models.Model):
    """
    CONTRAT SÉCURISÉ & AUDITABLE (CONFORME eIDAS NIVEAU AVANCÉ)
    """
    
    STATUS_CHOICES = (
        ('DRAFT', '📄 Brouillon (Généré)'),
        ('SENT', '✉️ Envoyée au client (Verrouillé)'),
        ('SIGNED', '✅ Signée & Validée'),
        ('REFUSED', '❌ Refusée'),
    )

    # --- LIAISON CLIENT ---
    client_pm = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, null=True, blank=True, related_name='lettres_mission')
    client_pp = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, null=True, blank=True, related_name='lettres_mission')

    # --- LE DOCUMENT ---
    fichier = models.FileField(upload_to='legal/contracts/%Y/%m/', blank=True, null=True)
    version_cgv = models.CharField(_("Version CGV"), max_length=20, default="2025.1", help_text="Version des conditions générales acceptées")

    # --- SÉCURITÉ & AUTHENTIFICATION (Aligné avec views.py) ---
    # Token 1 : Le lien unique (Renommé pour correspondre à la vue)
    signing_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Token 2 : Le code OTP (Renommé pour correspondre à la vue)
    access_code = models.CharField(_("Code Sécurité (OTP)"), max_length=6, blank=True, null=True)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    
    # --- DATES ---
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Ajout indispensable pour le tracking d'envoi
    sent_at = models.DateTimeField(_("Date d'envoi"), null=True, blank=True)

    # --- AUDIT TRAIL (PREUVE JURIDIQUE) ---
    signed_at = models.DateTimeField(_("Date de signature"), null=True, blank=True)
    
    # Renommé pour correspondre à views.py (ip_address -> signed_ip)
    signed_ip = models.GenericIPAddressField(_("Adresse IP du signataire"), null=True, blank=True)
    
    user_agent = models.TextField(_("Navigateur/Appareil"), blank=True, help_text="Empreinte technique du périphérique")
    
    # Consentement explicite (Opt-in)
    consent_checkbox_ldm = models.BooleanField(_("A coché : Lu et approuvé LDM"), default=False)
    consent_checkbox_cgv = models.BooleanField(_("A coché : Lu et approuvé CGV"), default=False)
    consent_signature_elec = models.BooleanField(_("A coché : Reconnaissance signature électronique"), default=False)

    class Meta:
        verbose_name = "Lettre de Mission"
        verbose_name_plural = "Lettres de Mission"
        ordering = ['-created_at']

    def __str__(self):
        client = self.client_pm or self.client_pp
        return f"LDM - {client} ({self.get_status_display()})"

    @property
    def client(self):
        return self.client_pm or self.client_pp

    def generate_otp(self):
        """Génère un code à 6 chiffres pour l'accès sécurisé"""
        code = str(random.randint(100000, 999999))
        self.access_code = code # Mis à jour ici aussi
        self.save()
        return code
    
    @property
    def is_expired(self):
        """Vérifie si la demande a plus de 30 jours"""
        if self.status == 'SENT' and self.sent_at:
            # On vérifie si la date d'envoi + 30 jours est passée
            expiration_date = self.sent_at + timezone.timedelta(days=30)
            return timezone.now() > expiration_date
        return False