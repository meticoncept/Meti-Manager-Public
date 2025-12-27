import uuid
from datetime import date
from django.db import models
from django.utils.translation import gettext_lazy as _

class BaseEntity(models.Model):
    """
    Modèle parent complet incluant classification, mission et facturation.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    fiduciaire = models.ForeignKey(
        'core.Fiduciaire', 
        on_delete=models.CASCADE, 
        related_name="%(class)s_clients", 
        null=True, 
        blank=True
    )

    # --- 0. CLASSIFICATION ---
    is_client = models.BooleanField(_("Est un client"), default=True)
    is_prospect = models.BooleanField(_("Est un prospect"), default=False)
    is_fournisseur = models.BooleanField(_("Est un fournisseur"), default=False)

    # --- 1. IDENTIFICATION & ETABLISSEMENT ---
    unite_etablissement = models.CharField(_("Unité d'établissement"), max_length=50, blank=True, help_text="Ex: 2.123.456.789")
    adresse_etablissement = models.CharField(_("Adresse d'exploitation"), max_length=255, blank=True, help_text="Si différente du siège")

    # --- 2. REPRÉSENTANT (POUR SIGNATURE LDM) ---
    representant_legal_nom = models.CharField(_("Nom Représentant Légal"), max_length=100, blank=True, help_text="Pour la signature du PDF")
    qualite_representant = models.CharField(_("Qualité Représentant"), max_length=50, blank=True, default="Gérant")

    # --- 3. DÉTAILS DE LA MISSION (Article 1) ---
    mission_dirigeant = models.BooleanField(_("Déclaration IPP Dirigeant"), default=False, help_text="Cocher si le cabinet gère aussi la déclaration privée du dirigeant")
    
    REGIME_TVA_CHOICES = [
        ('TRIMESTRIEL', 'Trimestrielle'),
        ('MENSUEL', 'Mensuelle'),
        ('NEANT', 'Néant / Franchise'),
    ]
    regime_tva = models.CharField(_("Régime TVA"), max_length=20, choices=REGIME_TVA_CHOICES, default='TRIMESTRIEL')

    # --- 4. DATES & DÉLAIS (Article 1bis) ---
    date_debut_mission = models.DateField(_("Date début mission"), default=date.today)
    date_debut_compta = models.DateField(_("Début tenue comptabilité"), null=True, blank=True)
    periode_debut_tva = models.CharField(_("Début période TVA"), max_length=100, blank=True, help_text="Ex: 1er trimestre 2025")
    debut_impot_annee = models.CharField(_("Début Impôt (Année/Ex)"), max_length=50, blank=True, default="2025", help_text="Année de l'exercice d'imposition")
    date_cloture_premier_bilan = models.DateField(_("Date clôture 1er bilan"), null=True, blank=True, help_text="Date de fin du premier exercice traité")

    # --- 5. FORFAITS & HONORAIRES (Article 2) ---
    # A. Année de démarrage (Prorata)
    forfait_prorata_annee = models.IntegerField(_("Année Prorata"), default=2025)
    forfait_prorata_montant = models.DecimalField(_("Montant Prorata (€)"), max_digits=10, decimal_places=2, default=0.00)
    forfait_prorata_factures = models.IntegerField(_("Nb factures Prorata"), default=1)
    
    # B. Année pleine (Futur)
    forfait_pleine_annee = models.IntegerField(_("Année Pleine (Futur)"), default=2026)
    forfait_pleine_montant = models.DecimalField(_("Montant Plein (€)"), max_digits=10, decimal_places=2, default=3400.00)
    forfait_pleine_factures = models.IntegerField(_("Nb factures Plein"), default=4)

    # C. Echéancier Trimestriel (AUTOMATIQUE)
    MOIS_CHOICES = [
        (1, 'Janvier (Q1)'),
        (4, 'Avril (Q2)'),
        (7, 'Juillet (Q3)'),
        (10, 'Octobre (Q4)'),
    ]
    debut_facturation_mois = models.IntegerField(_("Mois 1ère facture (Année pleine)"), choices=MOIS_CHOICES, default=1)

    @property
    def phrase_facturation_trimestrielle(self):
        """
        Génère la phrase : '4 provisions trimestrielles de 850,00 € HTVA aux mois de : janvier 2026, ...'
        """
        # Sécurité si pas de montant
        if not self.forfait_pleine_montant or self.forfait_pleine_montant == 0:
            return f"{self.forfait_pleine_factures} fois"
            
        # 1. Calcul du montant trimestriel
        montant_trim = self.forfait_pleine_montant / 4
        # Formatage français (ex: 850,00)
        montant_str = f"{montant_trim:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
        
        # 2. Calcul des dates (Mois + Année)
        mois_map = {1: 'janvier', 4: 'avril', 7: 'juillet', 10: 'octobre'}
        echeances_list = []
        
        curr_m = self.debut_facturation_mois
        curr_y = self.forfait_pleine_annee
        
        for _ in range(4):
            # Gestion du passage à l'année suivante (ex: Octobre -> Janvier N+1)
            annee_calc = curr_y
            mois_calcul = curr_m
            
            if mois_calcul > 12:
                mois_calcul -= 12
                annee_calc += 1
            
            nom_mois = mois_map.get(mois_calcul, "mois")
            echeances_list.append(f"{nom_mois} {annee_calc}")
            
            # Trimestre suivant
            curr_m += 3
            
        # 3. Construction de la phrase finale
        # On joint les 3 premiers avec une virgule, et le dernier avec "et"
        if len(echeances_list) > 1:
            dates_str = ", ".join(echeances_list[:-1]) + " et " + echeances_list[-1]
        else:
            dates_str = echeances_list[0]
        
        return f"4 provisions trimestrielles de {montant_str} € HTVA aux mois de : {dates_str}"

    # --- 6. DISPOSITIONS LÉGALES SPÉCIFIQUES ---
    article_10_actif = models.BooleanField(_("Activer Article 10"), default=False)
    article_10_titre = models.CharField(_("Titre Article 10"), max_length=100, blank=True)
    article_10_contenu = models.TextField(_("Contenu Article 10"), blank=True)
    
    dispositions_hors_article = models.TextField(_("Dispositions hors articles"), blank=True, help_text="Texte libre ajouté en fin de contrat")

    # --- 7. INFO GÉNÉRALE (Legacy/Tri) ---
    MODE_FACTURATION_CHOICES = (
        ('FORFAIT', 'Forfait'),
        ('REGIE', 'Régie (Tarif horaire)'),
    )
    mode_facturation = models.CharField(_("Mode de facturation"), max_length=10, choices=MODE_FACTURATION_CHOICES, default='FORFAIT')
    
    class Meta:
        abstract = True