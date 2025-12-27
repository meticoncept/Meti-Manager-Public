from django.db import models
from django.utils.translation import gettext_lazy as _
from .base import BaseEntity

class PersonnePhysique(BaseEntity):
    """
    Représente un client 'Personne Physique' (Indépendant ou Particulier).
    Fusionne les besoins fiscaux (Etat civil) et les données BCE (NACE, TVA).
    """
    CIVILITE_CHOICES = (
        ('M', 'Monsieur'),
        ('MME', 'Madame'),
        ('X', 'Autre'),
    )
    
    ETAT_CIVIL_CHOICES = (
        ('CEL', 'Célibataire'),
        ('MAR', 'Marié(e)'),
        ('DIV', 'Divorcé(e)'),
        ('VEU', 'Veuf/Veuve'),
        ('COH', 'Cohabitant légal'),
    )

    # --- 1. IDENTITÉ ---
    nom = models.CharField(_("Nom"), max_length=100)
    prenom = models.CharField(_("Prénom"), max_length=100)
    civilite = models.CharField(_("Civilité"), max_length=3, choices=CIVILITE_CHOICES, default='M')
    
    # Photo (Votre ajout - Très utile pour le dossier client)
    photo = models.ImageField(_("Photo d'identité"), upload_to='clients/photos/', blank=True, null=True)
    
    registre_national = models.CharField(_("Numéro Registre National (NN)"), max_length=20, unique=True, blank=True)
    date_naissance = models.DateField(_("Date de naissance"), null=True, blank=True)
    
    # --- 2. ACTIVITÉ PROFESSIONNELLE (Modif pour BCE) ---
    # Renommé de 'numero_bce' à 'numero_entreprise' pour compatibilité avec le script de synchro
    numero_entreprise = models.CharField(_("Numéro d'entreprise (BCE)"), max_length=20, blank=True, null=True, unique=True)
    numero_tva = models.CharField(_("Numéro TVA"), max_length=20, blank=True)
    
    # Stockage des codes NACE (ex: "62010 - Programmation...")
    activites_nace = models.TextField(_("Activités NACE"), blank=True, help_text="Synchronisé via BCE")
    date_debut_activite = models.DateField(_("Début d'activité"), null=True, blank=True)

    # --- 3. COORDONNÉES ---
    rue = models.CharField(_("Rue et numéro"), max_length=150, blank=True)
    code_postal = models.CharField(_("Code Postal"), max_length=10, blank=True)
    ville = models.CharField(_("Ville / Commune"), max_length=100, blank=True)
    pays = models.CharField(_("Pays"), max_length=50, default='Belgique')
    
    email = models.EmailField(_("Email principal"), blank=True)
    telephone = models.CharField(_("Téléphone"), max_length=20, blank=True)
    
    # --- 4. DONNÉES eID (Votre ajout) ---
    carte_identite_numero = models.CharField(_("Numéro de carte d'identité"), max_length=20, blank=True)
    carte_validite_debut = models.DateField(_("Date émission eID"), null=True, blank=True)
    carte_validite_fin = models.DateField(_("Date expiration eID"), null=True, blank=True)
    copie_carte_identite = models.FileField(_("Copie Carte Identité (PDF/Scan)"), upload_to='clients/identity/', blank=True, null=True)
    
    # --- 5. INFOS MÉTIER / FISCAL ---
    etat_civil = models.CharField(_("Etat civil"), max_length=3, choices=ETAT_CIVIL_CHOICES, default='CEL')
    personnes_a_charge = models.IntegerField(_("Enfants/Personnes à charge"), default=0)
    
    class Meta:
        verbose_name = "Personne Physique"
        verbose_name_plural = "Personnes Physiques"
        ordering = ['nom', 'prenom']

    def __str__(self):
        return f"{self.nom} {self.prenom}"

    @property
    def nom_complet(self):
        """Format d'affichage standard"""
        return f"{self.nom.upper()} {self.prenom}"

    @property
    def denomination(self):
        """
        Alias indispensable pour que le tableau de bord fonctionne 
        (il cherche .denomination pour les sociétés ET les physiques).
        """
        return self.nom_complet