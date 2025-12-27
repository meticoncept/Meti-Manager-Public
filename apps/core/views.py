from django.shortcuts import render, redirect
from django.contrib import messages
from django import forms
from django.utils import timezone
import datetime

# --- IMPORTS DES MODÈLES ---
from apps.entities.models import PersonneMorale, PersonnePhysique
from apps.core.models.fiduciary import Fiduciaire
from apps.aml.models import RiskAssessment

# Import LDM corrigé (Gestion d'erreur au cas où)
try:
    from apps.legal.models import LettreMission
except ImportError:
    LettreMission = None

# --- NOUVEAUX IMPORTS FISCAUX ---
from apps.fiscal.models import FiscalYear, VatPeriod
from apps.fiscal.services import generate_fiscal_year, generate_vat_obligations

# Imports PDF
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa

# ==============================================================================
# VUE 1 : TABLEAU DE BORD (DASHBOARD)
# ==============================================================================

def dashboard(request):
    """
    VUE TABLEAU DE BORD (Page d'accueil)
    Version 2.0 : Connectée au nouveau moteur Fiscal (TVA + ISOC).
    """
    
    # 1. Récupération des totaux clients
    all_pm = PersonneMorale.objects.all()
    all_pp = PersonnePhysique.objects.all()
    
    total_clients = all_pm.count() + all_pp.count()
    
    # 2. CALCUL DES DOSSIERS EN ATTENTE & MISE À JOUR FISCALE
    pending_clients = []
    today = timezone.now().date()
    current_year = today.year

    def check_progress(client, type_c):
        # A. Mise à jour automatique des obligations fiscales (Scan)
        try:
            # On s'assure que l'exercice et la TVA existent
            generate_fiscal_year(client, current_year)
            if hasattr(client, 'numero_tva') and client.numero_tva:
                generate_vat_obligations(client, current_year)
        except Exception as e:
            # On log l'erreur silencieusement pour ne pas bloquer l'affichage
            print(f"Erreur scan fiscal {client}: {e}")

        # B. Logique Onboarding
        if hasattr(client, 'onboarding_tasks'):
            tasks = client.onboarding_tasks.all()
            total = tasks.count()
            if total > 0:
                done = tasks.filter(is_done=True).count()
                if done < total:
                    percent = int((done / total) * 100)
                    next_task = tasks.filter(is_done=False).first()
                    blocking_point = next_task.name if next_task else "Inconnu"
                    
                    pending_clients.append({
                        'id': client.id,
                        'name': client.denomination if type_c == 'PM' else f"{client.prenom} {client.nom}",
                        'type': type_c,
                        'percent': percent,
                        'remaining': total - done,
                        'last_task': blocking_point
                    })

    # Scan des clients
    for pm in all_pm: check_progress(pm, 'PM')
    for pp in all_pp: check_progress(pp, 'PP')

    # Tri : les plus urgents (pourcentage faible) en premier
    pending_clients.sort(key=lambda x: x['percent'])

    # 3. RÉCUPÉRATION DES ALERTES FISCALES (NOUVEAU MOTEUR)
    
    # A. Alertes TVA (Retard = Date dépassée ET Pas envoyé/payé)
    tva_late = VatPeriod.objects.filter(
        deadline__lt=today
    ).exclude(status__in=['SENT', 'PAID']).count()

    # B. Alertes TVA (Urgent = Dans les 7 jours)
    next_week = today + datetime.timedelta(days=7)
    tva_urgent = VatPeriod.objects.filter(
        deadline__gte=today,
        deadline__lte=next_week
    ).exclude(status__in=['SENT', 'PAID']).count()

    # C. Alertes ISOC/VA (Somme des VA non payés alors que la date est passée)
    va_late = 0
    # On vérifie les VA1, VA2, VA3, VA4 pour l'année en cours
    active_years = FiscalYear.objects.filter(annee=current_year)
    for fy in active_years:
        if fy.va1_date and fy.va1_date < today and not fy.va1_paye: va_late += 1
        if fy.va2_date and fy.va2_date < today and not fy.va2_paye: va_late += 1
        if fy.va3_date and fy.va3_date < today and not fy.va3_paye: va_late += 1
        if fy.va4_date and fy.va4_date < today and not fy.va4_paye: va_late += 1

    # Totaux pour les badges
    alert_retard = tva_late + va_late
    alert_urgent = tva_urgent

    # 4. MONITORING SIGNATURES (LDM)
    now = timezone.now()
    limit_30_days = now - datetime.timedelta(days=30)

    if LettreMission:
        ldm_expired = LettreMission.objects.filter(status='SENT', sent_at__lt=limit_30_days).order_by('sent_at')
        ldm_pending = LettreMission.objects.filter(status='SENT', sent_at__gte=limit_30_days).order_by('-sent_at')
        ldm_signed = LettreMission.objects.filter(status='SIGNED').order_by('-signed_at')[:5]
    else:
        ldm_expired = []
        ldm_pending = []
        ldm_signed = []

    # 5. RADAR AML
    limit_aml = today + datetime.timedelta(days=30)
    aml_alerts = RiskAssessment.objects.filter(next_review_date__lte=limit_aml).order_by('next_review_date')

    # 6. CONTEXTE
    context = {
        'total_clients': total_clients,
        'pending_clients': pending_clients[:50],
        'alert_retard': alert_retard,
        'alert_urgent': alert_urgent,
        
        'tva_late_count': tva_late,
        'va_late_count': va_late,

        'ldm_expired': ldm_expired,
        'ldm_pending': ldm_pending,
        'ldm_signed': ldm_signed,
        'aml_alerts': aml_alerts,
    }
    
    return render(request, 'core/dashboard.html', context)

# ==============================================================================
# VUE 2 : CONFIGURATION CABINET
# ==============================================================================

class FiduciaireForm(forms.ModelForm):
    class Meta:
        model = Fiduciaire
        fields = '__all__'
        widgets = {
            'logo': forms.FileInput(attrs={'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100'}),
            'signature_manuscrite': forms.FileInput(attrs={'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100'}),
        }

def edit_fiduciary(request):
    """
    Page de configuration du Cabinet.
    Utilisée par meti_manager/urls.py
    """
    fidu, created = Fiduciaire.objects.get_or_create(id=1, defaults={'nom': 'Mon Cabinet'})

    if request.method == 'POST':
        form = FiduciaireForm(request.POST, request.FILES, instance=fidu)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Configuration mise à jour !")
            return redirect('fiduciary_edit') # Attention : vérifiez que ce nom de route existe bien dans vos URLs
    else:
        form = FiduciaireForm(instance=fidu)

    return render(request, 'core/fiduciary_form.html', {'form': form, 'fidu': fidu})

# ALIAS pour éviter la casse si un autre fichier urls.py appelle settings_view
settings_view = edit_fiduciary