import datetime
from django.utils import timezone
from .models import EcheanceFiscale # On utilise le bon modèle

def run_fiscal_surveillance(client, type_client='PM'):
    """
    IA FISCALE V2 : Analyse et remplit le modèle EcheanceFiscale.
    Connectée au Cockpit et à la Matrice.
    """
    today = timezone.now().date()
    current_year = today.year
    
    # 1. Sécurité Régime
    regime = getattr(client, 'regime_tva', 'TRIMESTRIEL') # Par défaut Trimestriel si vide
    if not regime: regime = 'TRIMESTRIEL'

    all_deadlines = []

    # --- A. LOGIQUE TVA ---
    if regime.upper() in ['TRIMESTRIEL', 'T']:
        tva_deadlines = [
            ('TVA_DECL', f"Q1 {current_year}", datetime.date(current_year, 4, 20)),
            ('TVA_DECL', f"Q2 {current_year}", datetime.date(current_year, 7, 20)),
            ('TVA_DECL', f"Q3 {current_year}", datetime.date(current_year, 10, 20)),
            ('TVA_DECL', f"Q4 {current_year}", datetime.date(current_year + 1, 1, 20)),
        ]
        all_deadlines.extend(tva_deadlines)
        
    elif regime.upper() in ['MENSUEL', 'M']:
        for month in range(1, 13):
            next_month = month + 1 if month < 12 else 1
            year_due = current_year if month < 12 else current_year + 1
            all_deadlines.append(
                ('TVA_DECL', f"M{month:02d} {current_year}", datetime.date(year_due, next_month, 20))
            )

    # --- B. LISTING CLIENTS ---
    all_deadlines.append(('TVA_CLIENT', f"Listing {current_year - 1}", datetime.date(current_year, 3, 31)))

    # --- C. IMPÔTS ---
    if type_client == 'PM':
        # ISOC (Ex: 2024 cloture -> échéance 30/09/2025)
        all_deadlines.append(('ISOC', f"Ex. {current_year - 1}", datetime.date(current_year, 9, 30)))
        # BNB (Comptes annuels)
        all_deadlines.append(('BNB', f"Comptes {current_year - 1}", datetime.date(current_year, 7, 31)))
    else:
        # IPP
        all_deadlines.append(('IPP', f"Ex. {current_year}", datetime.date(current_year, 7, 15)))

    # --- D. ENREGISTREMENT EN BASE ---
    for task_type, period_name, due_date in all_deadlines:
        # On crée ou récupère la tâche
        task, created = EcheanceFiscale.objects.get_or_create(
            client_pm=client if type_client == 'PM' else None,
            client_pp=client if type_client == 'PP' else None,
            type_echeance=task_type,
            periode=period_name,
            defaults={'date_limite': due_date}
        )

        # L'IA vérifie le retard en temps réel
        if task.statut != 'DONE' and task.date_limite < today:
            if task.statut != 'LATE':
                task.statut = 'LATE'
                task.save()
                
    return True