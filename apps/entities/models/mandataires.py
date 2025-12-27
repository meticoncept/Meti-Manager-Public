from django.db import models
from django.utils.translation import gettext_lazy as _
from .person_moral import PersonneMorale

class Mandataire(models.Model):
    """
    Représente un dirigeant avec identité eID complète (pour AML et LDM).
    """
    ROLE_CHOICES = (
        ('ADMINISTRATEUR', 'Administrateur'),
        ('GERANT', 'Gérant'),
        ('LIQUIDATEUR', 'Liquidateur'),
        ('DELEGUE', 'Délégué à la gestion journalière'),
    )

    societe = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, related_name='mandataires')
    
    # --- A. DONNÉES RÉCOLTÉES VIA eID (Identiques à une Personne Physique) ---
    nom = models.CharField("Nom", max_length=100)
    prenom = models.CharField("Prénom", max_length=100)
    registre_national = models.CharField("Registre National (NN)", max_length=20, blank=True)
    date_naissance = models.DateField("Date de naissance", null=True, blank=True)
    
    # Adresse (Indispensable pour l'identification AML)
    rue = models.CharField("Rue et numéro", max_length=150, blank=True)
    code_postal = models.CharField("Code Postal", max_length=10, blank=True)
    ville = models.CharField("Ville / Commune", max_length=100, blank=True)
    pays = models.CharField("Pays", max_length=50, default='Belgique')
    
    # Données Carte
    carte_identite_numero = models.CharField("Numéro de carte", max_length=20, blank=True)
    carte_validite_debut = models.DateField("Date émission", null=True, blank=True)
    carte_validite_fin = models.DateField("Date expiration", null=True, blank=True)
    
    photo = models.ImageField("Photo", upload_to='mandataires/photos/', blank=True, null=True)

    # --- B. DONNÉES DU MANDAT ---
    fonction = models.CharField("Fonction", max_length=50, choices=ROLE_CHOICES, default='ADMINISTRATEUR')
    is_signataire = models.BooleanField("Signataire LDM", default=True)
    date_debut = models.DateField("Début mandat", null=True, blank=True)
    date_fin = models.DateField("Fin mandat", null=True, blank=True)
    
    # Scan obligatoire AML
    copie_carte_identite = models.FileField("Copie Carte Identité (PDF/Scan)", upload_to='mandataires/identity/', blank=True, null=True)

    def __str__(self):
        return f"{self.prenom} {self.nom}"

    class Meta:
        verbose_name = "Mandataire"
        verbose_name_plural = "Mandataires"