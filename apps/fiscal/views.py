from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q

# --- IMPORTS CORRECTS (Version Pro) ---
from .models import FiscalYear, VatPeriod
from apps.entities.models import PersonneMorale, PersonnePhysique
from .services import generate_fiscal_year, generate_vat_obligations

# ==============================================================================
# VUE 1 : COCKPIT FISCAL
# ==============================================================================

def fiscal_dashboard(request):
    """
    VUE COCKPIT : Affiche les échéances triées par catégorie.
    """
    today = timezone.now().date()
    current_year = today.year
    
    # 1. Action Recalculer (Bouton)
    if request.method == 'POST' and request.POST.get('generate'):
        count = 0
        for pm in PersonneMorale.objects.all():
            generate_fiscal_year(pm, current_year)
            if pm.numero_tva: generate_vat_obligations(pm, current_year)
            count += 1
        for pp in PersonnePhysique.objects.all():
            generate_fiscal_year(pp, current_year)
            if pp.numero_tva: generate_vat_obligations(pp, current_year)
            count += 1
        messages.success(request, f"Échéancier mis à jour pour {count} dossiers.")
        return redirect('fiscal_dashboard')

    # 2. Récupération des données
    # TVA : On prend tout ce qui est récent (>= cette année)
    tva_tasks = VatPeriod.objects.filter(annee__gte=current_year).order_by('deadline')
    
    # ISOC/IPP : Exercices de l'année
    fiscal_years = FiscalYear.objects.filter(annee=current_year)

    # 3. Compteurs d'alerte
    # Retard TVA = Date passée ET (Pas envoyé OU Pas payé)
    tva_late = tva_tasks.filter(deadline__lt=today).exclude(status__in=['SENT', 'PAID']).count()
    
    # Retard ISOC = Un des VA est en retard de paiement
    va_late = 0
    for fy in fiscal_years:
        if (fy.va1_date and fy.va1_date < today and not fy.va1_paye) or \
           (fy.va2_date and fy.va2_date < today and not fy.va2_paye) or \
           (fy.va3_date and fy.va3_date < today and not fy.va3_paye) or \
           (fy.va4_date and fy.va4_date < today and not fy.va4_paye):
            va_late += 1
            
    alert_retard = tva_late + va_late

    context = {
        'tva_tasks': tva_tasks,
        'fiscal_years': fiscal_years,
        'alert_retard': alert_retard,
        'today': today,
    }
    return render(request, 'fiscal/dashboard.html', context)

# ==============================================================================
# VUE 2 : MATRICE DE SUPERVISION
# ==============================================================================

def fiscal_matrix(request):
    """
    VUE MATRICE : Affiche uniquement les clients ayant des obligations actives.
    """
    current_year = timezone.now().year
    
    # 1. On récupère tout le monde
    pms = PersonneMorale.objects.all().order_by('denomination')
    pps = PersonnePhysique.objects.all().order_by('nom')
    
    # 2. On récupère les données fiscales
    all_vats = VatPeriod.objects.filter(annee=current_year)
    
    vat_map = {}
    for v in all_vats:
        c_id = v.client_pm_id if v.client_pm else v.client_pp_id
        c_type = 'PM' if v.client_pm else 'PP'
        
        # Mapping des colonnes
        col_key = 'OTHER'
        p = v.periode
        if p in ['Q1', 'M01', 'M02', 'M03']: col_key = 'Q1'
        elif p in ['Q2', 'M04', 'M05', 'M06']: col_key = 'Q2'
        elif p in ['Q3', 'M07', 'M08', 'M09']: col_key = 'Q3'
        elif p in ['Q4', 'M10', 'M11', 'M12']: col_key = 'Q4'
        elif p == 'CLIENTING': col_key = 'LISTING'
        
        vat_map[(c_id, c_type, col_key)] = v

    matrix_rows = []

    def build_row(client, type_c):
        cid = client.id
        
        # Récupération ISOC/IPP
        try:
            fy = FiscalYear.objects.get(
                client_pm=client if type_c == 'PM' else None,
                client_pp=client if type_c == 'PP' else None,
                annee=current_year
            )
        except FiscalYear.DoesNotExist:
            fy = None

        # Récupération des TVA via le map
        q1 = vat_map.get((cid, type_c, 'Q1'))
        q2 = vat_map.get((cid, type_c, 'Q2'))
        q3 = vat_map.get((cid, type_c, 'Q3'))
        q4 = vat_map.get((cid, type_c, 'Q4'))
        listing = vat_map.get((cid, type_c, 'LISTING'))

        # --- LE FILTRE INTELLIGENT ---
        # Si le client n'a AUCUNE obligation (ni TVA trimestrielle, ni Listing, ni ISOC), on ne l'affiche pas.
        has_obligations = any([q1, q2, q3, q4, listing, fy])
        
        if has_obligations:
            return {
                'client': client,
                'is_pm': (type_c == 'PM'),
                'nom': client.denomination if type_c == 'PM' else client.nom_complet,
                'url': f"/clients/{client.id}/?tab=fiscal",
                'q1': q1, 'q2': q2, 'q3': q3, 'q4': q4,
                'listing': listing,
                'impot': fy,
            }
        return None

    for pm in pms:
        row = build_row(pm, 'PM')
        if row: matrix_rows.append(row)
        
    for pp in pps:
        row = build_row(pp, 'PP')
        if row: matrix_rows.append(row)

    return render(request, 'fiscal/matrix.html', {
        'matrix_rows': matrix_rows,
        'annee': current_year
    })

# ==============================================================================
# VUE 3 : VUE GLOBALE (Statistiques)
# ==============================================================================

def fiscal_summary(request):
    """
    VUE GLOBALE : Barres de progression par dossier.
    """
    current_year = timezone.now().year
    stats = []
    
    all_vats = VatPeriod.objects.filter(annee=current_year)

    def calc_stats(client, type_c):
        is_pm = (type_c == 'PM')
        
        if is_pm: vats = all_vats.filter(client_pm=client)
        else: vats = all_vats.filter(client_pp=client)
        
        total = vats.count()
        if total == 0: return 
        
        # Fait = Envoyé ou Payé ou Encodé
        done = vats.filter(status__in=['SENT', 'PAID', 'PROCESSED']).count()
        late = vats.filter(status='LATE').count()
        
        pct = int((done / total) * 100) if total > 0 else 0
        
        stats.append({
            'nom': client.denomination if is_pm else client.nom_complet,
            'is_pm': is_pm,
            'total': total,
            'fait': done,
            'retards': late,
            'pourcentage': pct,
            'reste': total - done
        })

    for pm in PersonneMorale.objects.all(): calc_stats(pm, 'PM')
    for pp in PersonnePhysique.objects.all(): calc_stats(pp, 'PP')
    
    stats.sort(key=lambda x: x['pourcentage'])
    
    return render(request, 'fiscal/summary.html', {'stats': stats})

# ==============================================================================
# ACTIONS RAPIDES
# ==============================================================================

def update_task_status(request, task_id, new_status):
    """
    Action API : Change le statut d'une Période TVA.
    """
    task = get_object_or_404(VatPeriod, id=task_id)
    task.status = new_status
    task.save()
    return redirect(request.META.get('HTTP_REFERER', 'fiscal_dashboard'))