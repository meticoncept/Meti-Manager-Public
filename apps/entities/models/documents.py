import uuid
import os
from django.db import models
from django.utils.translation import gettext_lazy as _
from .person_moral import PersonneMorale
from .person_phys import PersonnePhysique

def document_upload_path(instance, filename):
    # Organise les fichiers : media/documents/NOM_CLIENT/CATEGORIE/fichier.pdf
    client_name = "Inconnu"
    if instance.societe:
        client_name = instance.societe.denomination.replace(" ", "_")
    elif instance.personne:
        client_name = instance.personne.nom.replace(" ", "_")
    
    return f"documents/{client_name}/{instance.categorie}/{filename}"

class Document(models.Model):
    """
    Système de Gestion Électronique de Documents (GED).
    Centralise tous les fichiers du cabinet.
    """
    
    CATEGORIE_CHOICES = (
        ('ADMIN', '🟦 Administration & MyMinfin'),
        ('COMPTA', '⬜ Comptabilité & Factures'),
        ('LEGAL', '🟥 Juridique & Permanent'),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Liens (Comme pour les unités d'établissement)
    societe = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, related_name='documents', null=True, blank=True)
    personne = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, related_name='documents', null=True, blank=True)
    
    # Métadonnées
    nom = models.CharField(_("Nom du fichier"), max_length=255)
    categorie = models.CharField(max_length=20, choices=CATEGORIE_CHOICES, default='COMPTA')
    fichier = models.FileField(upload_to=document_upload_path)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-created_at']

    def __str__(self):
        return self.nom

    @property
    def extension(self):
        name, extension = os.path.splitext(self.fichier.name)
        return extension.lower()