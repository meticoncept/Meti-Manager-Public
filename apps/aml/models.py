from django.db import models
from django.utils import timezone
from dateutil.relativedelta import relativedelta

# Imports dynamiques pour éviter les erreurs
try:
    from apps.entities.models import PersonneMorale, PersonnePhysique
except ImportError:
    from apps.entities.models.person_moral import PersonneMorale
    from apps.entities.models.person_phys import PersonnePhysique

class RiskAssessment(models.Model):
    """
    ANALYSE DE RISQUE LAB/AML - VERSION EXPERT ITAA
    """
    RISK_LEVEL_CHOICES = (
        ('LOW', '🟢 Faible'),
        ('MEDIUM', '🟠 Moyen'),
        ('HIGH', '🔴 Élevé'),
    )

    client_pm = models.OneToOneField(PersonneMorale, on_delete=models.CASCADE, related_name='risk_assessment', null=True, blank=True)
    client_pp = models.OneToOneField(PersonnePhysique, on_delete=models.CASCADE, related_name='risk_assessment', null=True, blank=True)
    
    updated_at = models.DateTimeField(auto_now=True)

    # --- 0. IDENTIFICATION (Remis pour correction) ---
    is_identity_verified = models.BooleanField("Identité vérifiée (eID/BCE)", default=False)
    verification_date = models.DateField("Date vérification", null=True, blank=True)

    # --- 1. NATURE DU CLIENT & GÉOGRAPHIE ---
    is_ppe = models.BooleanField("Est une PPE (Personne Politiquement Exposée) ?", default=False, help_text="Client, mandataire ou bénéficiaire effectif.")
    is_high_risk_country = models.BooleanField("Lien pays à haut risque ?", default=False, help_text="Résidence, siège ou fonds provenant d'un pays tiers à risque.")
    is_resident_be = models.BooleanField("Résident Belge ?", default=True, help_text="Si Non, vigilance accrue.")

    # --- 2. ACTIVITÉS & PRODUITS (Secteur) ---
    is_sector_sensitive = models.BooleanField("Secteur sensible ?", default=False, help_text="Horeca, Construction, Diamant, Art, Crypto, Immobilier, Foot, etc.")
    is_cash_intensive = models.BooleanField("Activités intensives en espèces ?", default=False)
    is_crypto_assets = models.BooleanField("Usage d'actifs virtuels (Crypto) ?", default=False)

    # --- 3. STRUCTURE & CANAL (Complexité) ---
    is_complex_structure = models.BooleanField("Structure complexe/opaque ?", default=False, help_text="Montage patrimonial sans justification économique claire.")
    has_met_physically = models.BooleanField("Rencontre physique (Face-à-face) ?", default=True, help_text="Si Non, risque d'usurpation d'identité plus élevé.")
    is_new_activity = models.BooleanField("Nouvelle activité / Constitution ?", default=False)

    # --- 4. RÉSULTAT & CALCUL ---
    risk_level = models.CharField("Niveau de Risque Global", max_length=10, choices=RISK_LEVEL_CHOICES, default='LOW')
    manual_override = models.BooleanField("Forçage manuel", default=False)
    
    # --- 5. SUIVI & ÉCHÉANCES ---
    last_review_date = models.DateField("Date de dernière analyse", default=timezone.now)
    next_review_date = models.DateField("Prochaine révision obligatoire", null=True, blank=True)
    
    commentaires = models.TextField("Commentaires / Vigilance", blank=True)

    def calculate_risk_and_deadline(self):
        """Calcul expert du score et de la prochaine échéance."""
        if not self.manual_override:
            score = 0
            
            # Facteurs Critiques
            if self.is_ppe: score += 3
            if self.is_high_risk_country: score += 3
            
            # Facteurs Importants
            if self.is_complex_structure: score += 2
            if self.is_crypto_assets: score += 2
            
            # Facteurs Aggravants
            if not self.has_met_physically: score += 1
            if self.is_sector_sensitive: score += 1
            if self.is_cash_intensive: score += 1
            if not self.is_resident_be: score += 1

            if score >= 3:
                self.risk_level = 'HIGH'
            elif score >= 1:
                self.risk_level = 'MEDIUM'
            else:
                self.risk_level = 'LOW'

        # Calcul Échéance
        today = timezone.now().date()
        if self.risk_level == 'HIGH':
            self.next_review_date = today + relativedelta(years=1)
        elif self.risk_level == 'MEDIUM':
            self.next_review_date = today + relativedelta(years=2)
        else:
            self.next_review_date = today + relativedelta(years=5)
            
        self.last_review_date = today
        self.save()

    @property
    def client(self):
        return self.client_pm or self.client_pp

    def __str__(self):
        return f"Risque {self.get_risk_level_display()}"

# (UboDeclaration reste inchangé)
class UboDeclaration(models.Model):
    """
    Actionnariat et Bénéficiaires Effectifs.
    Peut être une Personne Physique (UBO final) ou une Personne Morale (Société Mère).
    """
    TYPE_CHOICES = (
        ('PP', '👤 Personne Physique (Humain)'),
        ('PM', '🏢 Personne Morale (Société Mère / Holding)'),
    )

    client = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, related_name='ubos')
    type_beneficiaire = models.CharField(max_length=2, choices=TYPE_CHOICES, default='PP')

    # --- CAS 1 : HUMAIN (Personne Physique) ---
    nom = models.CharField("Nom", max_length=100, blank=True)
    prenom = models.CharField("Prénom", max_length=100, blank=True)
    registre_national = models.CharField("Registre National (NN)", max_length=20, blank=True)
    
    # --- CAS 2 : SOCIÉTÉ (Personne Morale) ---
    denomination = models.CharField("Dénomination Société", max_length=150, blank=True)
    numero_entreprise = models.CharField("Numéro Entreprise (BCE)", max_length=20, blank=True)

    # --- COMMUN ---
    pourcentage_parts = models.DecimalField("% de parts", max_digits=5, decimal_places=2, default=100.00)
    
    is_beneficiary = models.BooleanField(
        "Est UBO final ?", 
        default=True, 
        help_text="Cochez si c'est un bénéficiaire effectif selon la loi AML. Décochez pour une société intermédiaire."
    )
    
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        if self.type_beneficiaire == 'PM':
            return f"🏢 {self.denomination} ({self.pourcentage_parts}%)"
        return f"👤 {self.prenom} {self.nom} ({self.pourcentage_parts}%)"