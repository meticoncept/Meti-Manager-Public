import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from .person_moral import PersonneMorale
from .person_phys import PersonnePhysique

class UniteEtablissement(models.Model):
    """
    Représente un siège d'exploitation ou un siège social.
    Lié soit à une PP, soit à une PM.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # On permet de lier l'adresse soit à une société, soit à un indépendant
    # Note : Dans Django, on utilise souvent GenericForeignKey pour ça, 
    # mais ici on va faire simple avec deux clés étrangères optionnelles.
    societe = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, related_name='unites', null=True, blank=True)
    independant = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, related_name='unites', null=True, blank=True)
    
    numero_unite = models.CharField(_("Numéro d'unité (BCE)"), max_length=20, blank=True)
    nom_lieu = models.CharField(_("Nom du lieu (Enseigne)"), max_length=100, blank=True, help_text="Ex: Dépôt Bruxelles")
    
    # Adresse
    rue = models.CharField(_("Rue et numéro"), max_length=150)
    code_postal = models.CharField(_("Code Postal"), max_length=10)
    ville = models.CharField(_("Ville"), max_length=100)
    pays = models.CharField(_("Pays"), max_length=50, default="Belgique")
    
    # Statuts
    is_siege_social = models.BooleanField(_("Est le Siège Social"), default=False)
    date_debut = models.DateField(_("Date de début"), null=True, blank=True)
    date_fin = models.DateField(_("Date de fin"), null=True, blank=True)

    class Meta:
        verbose_name = "Unité d'établissement"
        verbose_name_plural = "Unités d'établissement"

    def __str__(self):
        parent = self.societe if self.societe else self.independant
        type_siege = "Siège Social" if self.is_siege_social else "Unité"
        return f"{type_siege} - {self.ville} ({parent})"