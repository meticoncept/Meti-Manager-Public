from django.db import models
from django.utils.translation import gettext_lazy as _
from .base import BaseEntity

class PersonneMorale(BaseEntity):
    """
    Représente une société (Personne Morale).
    """
    FORME_LEGALE_CHOICES = (
        ('SRL', 'SRL (Société à Responsabilité Limitée)'),
        ('SA', 'SA (Société Anonyme)'),
        ('SC', 'SC (Société Coopérative)'),
        ('ASBL', 'ASBL'),
        ('SNC', 'SNC'),
        ('SCOMM', 'SComm'),
    )
    
    REGIME_TVA_CHOICES = (
        ('MENSUEL', 'Mensuel'),
        ('TRIMESTRIEL', 'Trimestriel'),
        ('FRANCHISE', 'Franchise'),
        ('EXEMPTE', 'Exempté'),
        ('AUTRE', 'Autre'),
    )

    denomination = models.CharField(_("Dénomination sociale"), max_length=200)
    forme_juridique = models.CharField(_("Forme Juridique"), max_length=10, choices=FORME_LEGALE_CHOICES, default='SRL')
    numero_entreprise = models.CharField(_("Numéro d'entreprise (BCE)"), max_length=20, unique=True)
    
    # Infos spécifiques LDM
    personne_contact = models.CharField(_("Représentée par (Signataire)"), max_length=100, blank=True, help_text="Nom du gérant qui signe la LDM")

    rue = models.CharField(_("Rue et numéro"), max_length=150, blank=True)
    code_postal = models.CharField(_("Code Postal"), max_length=10, blank=True)
    ville = models.CharField(_("Ville / Commune"), max_length=100, blank=True)
    pays = models.CharField(_("Pays"), max_length=50, default='Belgique')
    
    email = models.EmailField(_("Email société"), blank=True)
    telephone = models.CharField(_("Téléphone"), max_length=20, blank=True)
    
    site_web = models.URLField(_("Site Web"), blank=True)
    secteur_activite = models.CharField(_("Secteur d'activité"), max_length=100, blank=True)
    
    numero_tva = models.CharField(_("Numéro TVA"), max_length=20, blank=True)
    regime_tva = models.CharField(_("Régime TVA"), max_length=20, choices=REGIME_TVA_CHOICES, default='TRIMESTRIEL')
    
    date_constitution = models.DateField(_("Date de constitution"), null=True, blank=True)

    statut_bce = models.CharField("Statut BCE", max_length=50, blank=True, help_text="Ex: Actif, Arrêté")
    date_debut_bce = models.DateField("Début BCE", null=True, blank=True)
    nace_principal = models.TextField("Activités NACE (BCE)", blank=True, help_text="Liste des codes activités importés")

    class Meta:
        verbose_name = "Société"
        verbose_name_plural = "Sociétés"
        ordering = ['denomination']

    def __str__(self):
        return f"{self.denomination} ({self.numero_entreprise})"

    # --- AJOUT INDISPENSABLE POUR CORRIGER L'ERREUR DANS LES TEMPLATES ---
    @property
    def nom_complet(self):
        """
        Alias pour que les templates puissent utiliser 'client.nom_complet' 
        sans se soucier de savoir si c'est une PP ou une PM.
        """
        return self.denomination