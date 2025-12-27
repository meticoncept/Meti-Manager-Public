from django.db import models
from django.conf import settings
from apps.entities.models import BaseEntity
import uuid

class EmailAccount(models.Model):
    """Configuration des comptes mails (Gmail, Outlook, IMAP)"""
    PROVIDER_CHOICES = [
        ('GMAIL', 'Gmail / Google Workspace'),
        ('OUTLOOK', 'Outlook / Office 365'),
        ('IMAP', 'Autre (IMAP/SMTP)'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    email_address = models.EmailField(unique=True)
    provider = models.CharField(max_length=10, choices=PROVIDER_CHOICES)
    
    # Pour OAuth2 (Gmail/Outlook)
    access_token = models.TextField(blank=True, null=True)
    refresh_token = models.TextField(blank=True, null=True)
    token_expiry = models.DateTimeField(blank=True, null=True)
    
    # Pour IMAP classique
    imap_server = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.email_address} ({self.provider})"

class EmailTemplate(models.Model):
    """Templates de mails avec variables pour les gestionnaires"""
    name = models.CharField("Nom du modèle", max_length=100)
    subject = models.CharField("Sujet du mail", max_length=255)
    content = models.TextField("Corps du mail (HTML)") # Utilise {{ client_name }}, etc.
    
    CATEGORY_CHOICES = [
        ('REFUS_FACTURE', 'Refus de facture (Meti-Box)'),
        ('RELANCE_TVA', 'Relance Documents TVA'),
        ('CONSEIL', 'Réponse Conseil'),
        ('GENERAL', 'Information Générale'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)

    def __str__(self):
        return f"{self.name} - {self.get_category_display()}"

class ReceivedEmail(models.Model):
    """Stockage et classification des mails entrants"""
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE)
    message_id = models.CharField(max_length=255, unique=True)
    sender_email = models.EmailField()
    client = models.ForeignKey(BaseEntity, on_delete=models.SET_NULL, null=True, blank=True)
    
    subject = models.CharField(max_length=255)
    body = models.TextField()
    received_at = models.DateTimeField()
    
    # Analyse IA
    AI_CATEGORY_CHOICES = [
        ('COMPTA', 'Comptabilité / Factures'),
        ('FISCAL', 'Question Fiscale'),
        ('SOCIAL', 'Secrétariat Social'),
        ('JURIDIQUE', 'Juridique / Statuts'),
        ('ADMIN', 'Administratif'),
        ('SPAM', 'Spam / Publicité'),
    ]
    ai_category = models.CharField(max_length=20, choices=AI_CATEGORY_CHOICES, blank=True)
    ai_suggested_reply = models.TextField(blank=True, null=True)
    urgency_score = models.IntegerField(default=0) # 0 to 5
    
    is_processed = models.BooleanField(default=False)
    is_billable = models.BooleanField("À facturer", default=False)

    class Meta:
        ordering = ['-received_at']

class BillablePrestation(models.Model):
    """Tâches extraites des mails pour facturation hors forfait"""
    client = models.ForeignKey(BaseEntity, on_delete=models.CASCADE)
    source_email = models.OneToOneField(ReceivedEmail, on_delete=models.CASCADE)
    
    title = models.CharField(max_length=255)
    description = models.TextField()
    date_creation = models.DateField(auto_now_add=True)
    
    # Pour la validation finale avant PDF
    is_validated = models.BooleanField("Validé pour facturation", default=True)
    amount_manual = models.DecimalField("Montant HTVA", max_digits=10, decimal_places=2, default=0.00)
    
    # Suivi
    is_billed = models.BooleanField(default=False)
    billing_reference = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.client} - {self.title} ({self.amount_manual}€)"