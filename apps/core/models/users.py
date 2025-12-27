import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
# Note : On utilise une chaîne de caractères pour la ForeignKey pour éviter les imports circulaires
# 'core.Fiduciaire' fait référence au modèle défini dans fiduciary.py

class User(AbstractUser):
    """
    Utilisateur personnalisé pour Meti-Manager.
    Supporte les rôles hiérarchiques et l'appartenance à une fiduciaire (Multi-tenancy).
    """
    
    # --- RÔLES SYSTÈME (Hiérarchie stricte RBAC) ---
    ROLE_SUPER_ADMIN = 'SUPER_ADMIN' # Toi (Meti-Manager) - Accès technique global
    ROLE_ADMIN = 'ADMIN'             # Le Patron du cabinet - Gère les accès de ses employés
    ROLE_EXPERT = 'EXPERT'           # L'Expert-Comptable certifié - Droit de signature
    ROLE_EMPLOYEE = 'EMPLOYEE'       # Le Collaborateur - Gestion courante
    ROLE_TRAINEE = 'TRAINEE'         # Le Stagiaire - Soumis à validation
    ROLE_CLIENT = 'CLIENT'           # Le Client final - Accès lecture seule (Portail)

    ROLES_CHOICES = (
        (ROLE_SUPER_ADMIN, 'Super Administrateur (Meti)'),
        (ROLE_ADMIN, 'Administrateur Cabinet'),
        (ROLE_EXPERT, 'Expert-Comptable (ITAA)'),
        (ROLE_EMPLOYEE, 'Collaborateur / Gestionnaire'),
        (ROLE_TRAINEE, 'Stagiaire'),
        (ROLE_CLIENT, 'Client (Accès Portail)'),
    )

    # Identifiant unique
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # LIEN SAAS : À quel cabinet appartient cet utilisateur ?
    # Important : Le SuperAdmin n'a pas forcément de fiduciaire (null=True)
    fiduciaire = models.ForeignKey(
        'core.Fiduciaire', 
        on_delete=models.CASCADE, 
        related_name='users', 
        null=True, 
        blank=True,
        verbose_name=_("Cabinet de rattachement")
    )
    
    role = models.CharField(_("Rôle utilisateur"), max_length=20, choices=ROLES_CHOICES, default=ROLE_EMPLOYEE)
    
    # Sécurité & 2FA
    phone_number = models.CharField(_("Téléphone (2FA)"), max_length=20, blank=True)
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        firm_name = self.fiduciaire.nom if self.fiduciaire else "METI-SYSTEM"
        return f"{self.username} ({self.get_role_display()}) - {firm_name}"

    # --- PERMISSIONS RAPIDES (Propriétés pour les Vues) ---
    
    @property
    def is_expert_or_higher(self):
        """Vrai si l'utilisateur a le pouvoir de validation finale"""
        return self.role in [self.ROLE_SUPER_ADMIN, self.ROLE_ADMIN, self.ROLE_EXPERT]

    @property
    def can_sign_legal_docs(self):
        """Seuls les Experts et Admins peuvent signer les rapports AML/Fiscaux"""
        return self.role in [self.ROLE_ADMIN, self.ROLE_EXPERT]

    @property
    def needs_supervision(self):
        """Si True, tout document créé doit passer en statut 'En attente de validation'"""
        return self.role == self.ROLE_TRAINEE