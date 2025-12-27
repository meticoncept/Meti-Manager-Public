from django.db import models
from django.utils.translation import gettext_lazy as _

class Fiduciaire(models.Model):
    """
    Configuration globale du cabinet (Vos infos).
    """
    nom = models.CharField(_("Nom du Cabinet"), max_length=100)
    
    # --- CHAMPS QUI MANQUAIENT DANS VOTRE FICHIER ---
    couleur_primaire = models.CharField(_("Couleur du Thème"), max_length=7, default="#4F46E5", help_text="Couleur principale pour vos documents")
    email = models.EmailField(_("Email Contact"), blank=True)
    telephone = models.CharField(_("Téléphone"), max_length=20, blank=True)
    # ------------------------------------------------

    # Adresse Siège
    rue = models.CharField(_("Rue et numéro"), max_length=150)
    code_postal = models.CharField(_("Code Postal"), max_length=10)
    ville = models.CharField(_("Ville"), max_length=100)
    pays = models.CharField(_("Pays"), max_length=50, default="Belgique")
    
    # Identifiants Cabinet
    numero_tva = models.CharField(_("BCE / TVA"), max_length=20)
    numero_itaa = models.CharField(_("N° ITAA Cabinet"), max_length=50)
    unite_etablissement = models.CharField(_("Unité d'établissement"), max_length=50, blank=True, help_text="Si différent du siège")
    iban = models.CharField(_("Compte Bancaire (IBAN)"), max_length=35, blank=True)

    # Représentant Légal (Celui qui signe)
    representant_legal = models.CharField(_("Nom Représentant"), max_length=100)
    qualite_representant = models.CharField(_("Qualité"), max_length=50, default="Gérant(e)")
    
    representant_itaa = models.CharField(_("N° ITAA Représentant"), max_length=50, blank=True)
    representant_tva = models.CharField(_("N° TVA Représentant"), max_length=50, blank=True, help_text="TVA propre du gérant si applicable")
    
    # Logo & Signature
    logo = models.ImageField(upload_to='cabinet/logos/', blank=True, null=True)
    signature_manuscrite = models.ImageField(upload_to='cabinet/signatures/', blank=True, null=True)

    # Tarifs par défaut
    tarif_comptabilite = models.DecimalField("Tarif Horaire Compta", max_digits=6, decimal_places=2, default=75.00)
    tarif_fiscalite_tva = models.DecimalField("Tarif Déclaration TVA", max_digits=6, decimal_places=2, default=82.00)
    tarif_listing_tva = models.DecimalField("Tarif Listing TVA", max_digits=6, decimal_places=2, default=82.00)
    tarif_fiscalite_isoc = models.DecimalField("Tarif ISOC", max_digits=6, decimal_places=2, default=112.00)
    tarif_fiscalite_ipp = models.DecimalField("Tarif IPP", max_digits=6, decimal_places=2, default=125.00)
    tarif_comptes_annuels = models.DecimalField("Tarif Comptes Annuels", max_digits=6, decimal_places=2, default=245.00)
    tarif_cloture = models.DecimalField("Tarif Clôture", max_digits=6, decimal_places=2, default=77.00)
    tarif_fiche_281 = models.DecimalField("Tarif Fiche 281.xx", max_digits=6, decimal_places=2, default=57.00)
    tarif_moniteur = models.DecimalField("Tarif Moniteur", max_digits=6, decimal_places=2, default=210.00)
    tarif_precompte = models.DecimalField("Tarif Précompte Prof.", max_digits=6, decimal_places=2, default=62.00)
    tarif_administratif = models.DecimalField("Tarif Secrétariat", max_digits=6, decimal_places=2, default=16.00)

    conditions_generales = models.FileField(
        upload_to='documents/legal/', 
        null=True, 
        blank=True, 
        verbose_name="Conditions Générales de Vente (PDF)"
    )

    class Meta:
        verbose_name = "Configuration Cabinet"
        verbose_name_plural = "Configuration Cabinet"

    def __str__(self):
        return self.nom