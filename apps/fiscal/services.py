from django.utils import timezone
from datetime import date
from .models import FiscalYear, VatPeriod

def generate_fiscal_year(client, year):
    """
    Génère l'exercice fiscal (ISOC/IPP) si inexistant.
    """
    # Détection fiable du type (évite la confusion si une PP a un champ dénomination)
    is_pm = (client.__class__.__name__ == 'PersonneMorale')
    
    FiscalYear.objects.get_or_create(
        client_pm=client if is_pm else None,
        client_pp=client if not is_pm else None,
        annee=year
    )

def generate_vat_obligations(client, year):
    """
    Génère les obligations TVA selon le régime fiscal belge.
    """
    is_pm = (client.__class__.__name__ == 'PersonneMorale')
    
    # 1. Sécurité : Pas de TVA = Pas d'obligations
    if not client.numero_tva:
        return

    # 2. Définition des échéances selon le régime
    periods_to_create = []

    # --- LOI BELGE TVA ---
    
    # A. Régime Franchise (Petites entreprises < 25k€)
    # Dispense de déclarations périodiques, mais Listing annuel OBLIGATOIRE.
    if hasattr(client, 'regime_tva') and client.regime_tva == 'FRANCHISE':
        periods_to_create = [
            ('CLIENTING', date(year + 1, 3, 31)), # Listing avant 31/03 N+1
        ]
    
    # B. Régime Mensuel
    elif hasattr(client, 'regime_tva') and client.regime_tva == 'MENSUEL':
        # M01 à M12 (Échéance le 20 du mois suivant)
        for month in range(1, 13):
            code = f"M{month:02d}"
            deadline_month = month + 1
            deadline_year = year
            if deadline_month > 12:
                deadline_month = 1
                deadline_year += 1
            
            periods_to_create.append((code, date(deadline_year, deadline_month, 20)))
        
        # + Listing Client
        periods_to_create.append(('CLIENTING', date(year + 1, 3, 31)))

    # C. Régime Trimestriel (Standard)
    else:
        # Q1, Q2, Q3, Q4 (Échéance le 20 du mois suivant le trimestre)
        periods_to_create = [
            ('Q1', date(year, 4, 20)),
            ('Q2', date(year, 7, 20)),
            ('Q3', date(year, 10, 20)),
            ('Q4', date(year + 1, 1, 20)),
            ('CLIENTING', date(year + 1, 3, 31)),
        ]

    # 3. Création en base de données (si n'existe pas déjà)
    for code, deadline in periods_to_create:
        VatPeriod.objects.get_or_create(
            client_pm=client if is_pm else None,
            client_pp=client if not is_pm else None,
            annee=year,
            periode=code,
            defaults={'deadline': deadline}
        )