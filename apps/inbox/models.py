from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class EmailAccount(models.Model):
    """Configuration des comptes mails (Gmail, Outlook, IMAP)"""
    PROVIDER_CHOICES = [
        ('GMAIL', 'Gmail / Google Workspace'),
        ('OUTLOOK', 'Outlook / Office 365'),
        ('IMAP', 'Autre (IMAP/SMTP)'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='email_accounts')
    email_address = models.EmailField("Adresse Email", unique=True)
    provider = models.CharField("Fournisseur", max_length=10, choices=PROVIDER_CHOICES, default='IMAP')
    
    # Authentification moderne (OAuth)
    access_token = models.TextField(blank=True, null=True)
    refresh_token = models.TextField(blank=True, null=True)
    token_expiry = models.DateTimeField(blank=True, null=True)
    
    # Authentification classique (Mot de passe d'application) -> AJOUTÉ
    password = models.CharField("Mot de passe (App Password)", max_length=255, blank=True, null=True)

    # Configuration Serveurs
    imap_server = models.CharField("Serveur IMAP", max_length=255, default="imap.gmail.com")
    imap_port = models.IntegerField("Port IMAP", default=993)
    smtp_server = models.CharField("Serveur SMTP", max_length=255, default="smtp.gmail.com")
    smtp_port = models.IntegerField("Port SMTP", default=587)
    
    is_active = models.BooleanField("Actif", default=True)
    last_sync = models.DateTimeField("Dernière synchro", blank=True, null=True)

    def __str__(self):
        return f"{self.email_address} ({self.get_provider_display()})"

class EmailTemplate(models.Model):
    """Templates de réponses avec variables"""
    name = models.CharField("Nom du modèle", max_length=100)
    subject = models.CharField("Sujet du mail", max_length=255)
    content = models.TextField("Corps du mail (HTML)") 
    
    CATEGORY_CHOICES = [
        ('REFUS_FACTURE', 'Refus de facture (Meti-Box)'),
        ('RELANCE_TVA', 'Relance Documents TVA'),
        ('CONSEIL', 'Réponse Conseil'),
        ('GENERAL', 'Information Générale'),
    ]
    category = models.CharField("Catégorie", max_length=20, choices=CATEGORY_CHOICES)
    description = models.CharField("Description interne", max_length=255, blank=True)

    def __str__(self):
        return f"[{self.get_category_display()}] {self.name}"

class ReceivedEmail(models.Model):
    """Mails entrants centralisés"""
    account = models.ForeignKey(EmailAccount, on_delete=models.CASCADE, related_name='received_emails')
    message_id = models.CharField("ID Message", max_length=255, unique=True)
    
    sender_email = models.EmailField("Expéditeur")
    sender_name = models.CharField("Nom", max_length=255, blank=True)
    
    # --- CORRECTION : LIEN GÉNÉRIQUE VERS LE CLIENT ---
    # Permet de lier à PersonnePhysique OU PersonneMorale
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    client = GenericForeignKey('content_type', 'object_id')
    # --------------------------------------------------
    
    subject = models.CharField("Sujet", max_length=255)
    body_text = models.TextField("Corps (Texte)", blank=True)
    received_at = models.DateTimeField("Reçu le")
    
    AI_CATEGORY_CHOICES = [
        ('COMPTA', 'Comptabilité'),
        ('FISCAL', 'Fiscalité'),
        ('SOCIAL', 'Social'),
        ('JURIDIQUE', 'Juridique'),
        ('ADMIN', 'Administratif'),
        ('SPAM', 'Spam'),
        ('UNKNOWN', 'Inconnu'),
    ]
    ai_category = models.CharField("Catégorie IA", max_length=20, choices=AI_CATEGORY_CHOICES, default='UNKNOWN')
    ai_suggested_reply = models.TextField("Suggestion IA", blank=True, null=True)
    urgency_score = models.IntegerField("Urgence", default=0)
    
    is_processed = models.BooleanField("Traité", default=False)
    is_billable = models.BooleanField("À facturer", default=False)
    is_archived = models.BooleanField(default=False, verbose_name="Archivé (Traité)")
    is_starred = models.BooleanField(default=False, verbose_name="Favori ⭐")

    class Meta:
        ordering = ['-received_at']

    def __str__(self):
        return f"{self.sender_email} - {self.subject}"

class BillablePrestation(models.Model):
    """Prestations facturables issues des mails"""
    
    # --- CORRECTION : LIEN GÉNÉRIQUE VERS LE CLIENT ---
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    client = GenericForeignKey('content_type', 'object_id')
    # --------------------------------------------------

    source_email = models.OneToOneField(ReceivedEmail, on_delete=models.CASCADE, null=True, blank=True)
    
    title = models.CharField("Titre", max_length=255)
    description = models.TextField("Détails")
    date_creation = models.DateField(auto_now_add=True)
    time_spent = models.DecimalField("Temps (h)", max_digits=4, decimal_places=2, default=0.25)
    
    is_validated = models.BooleanField("Validé", default=True)
    amount_manual = models.DecimalField("Montant HTVA", max_digits=10, decimal_places=2, default=0.00)
    is_billed = models.BooleanField("Facturé", default=False)

    def __str__(self):
        return f"{self.title} ({self.time_spent}h)"


class GeneratedAnnex(models.Model):
    """
    Table pour stocker l'historique des PDF générés
    """
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    file = models.FileField(upload_to='annexes/', verbose_name="Fichier PDF")
    description = models.CharField(max_length=255, verbose_name="Description / Clients")

    def __str__(self):
        return f"Annexe du {self.created_at.strftime('%d/%m/%Y')} - {self.description}"

    class Meta:
        verbose_name = "📁 Historique Annexe PDF"
        verbose_name_plural = "📁 Historique Annexes PDF"