from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum
from django.urls import reverse
from django.http import JsonResponse 
from apps.inbox.models import ReceivedEmail
from django.contrib.contenttypes.models import ContentType

# --- IMPORTS MODÈLES ---
from .models import PersonneMorale, PersonnePhysique, Mandataire, OnboardingTask, Document
from apps.aml.models import RiskAssessment
from apps.fiscal.models import FiscalYear, VatPeriod
from apps.fiscal.services import generate_fiscal_year, generate_vat_obligations
from .services import fetch_bce_data

# --- IMPORTS FORMULAIRES ---
from .forms import (
    PersonneMoraleForm, 
    PersonnePhysiqueForm, 
    MandataireForm, 
    DocumentForm,
)

# Gestion optionnelle de la LDM si le module legal n'est pas chargé
try:
    from apps.legal.models import LettreMission
except ImportError:
    LettreMission = None

# =============================================================================
# 1. LISTE & ACCUEIL
# =============================================================================

def client_list(request):
    """Affiche l'annuaire des clients (PM et PP)."""
    pm_clients = PersonneMorale.objects.all().order_by('denomination')
    pp_clients = PersonnePhysique.objects.all().order_by('nom', 'prenom')
    
    context = {
        'pm_clients': pm_clients,
        'pp_clients': pp_clients,
    }
    return render(request, 'entities/client_list.html', context)

# =============================================================================
# 2. CRÉATION DE DOSSIER
# =============================================================================

def client_create_choice(request):
    """Page de choix : Personne Morale ou Physique"""
    return render(request, 'entities/client_create_choice.html')

def add_personne_morale(request):
    if request.method == 'POST':
        form = PersonneMoraleForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save()
            messages.success(request, f"Société {client.denomination} créée avec succès.")
            return redirect('client_detail', client_id=client.id)
    else:
        form = PersonneMoraleForm()
    
    return render(request, 'entities/client_form.html', {
        'form': form, 'type': 'PM', 'title': 'Nouvelle Société'
    })

def add_personne_physique(request):
    if request.method == 'POST':
        form = PersonnePhysiqueForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save()
            messages.success(request, f"Dossier {client.nom_complet} créé avec succès.")
            return redirect('client_detail', client_id=client.id)
    else:
        form = PersonnePhysiqueForm()
    
    return render(request, 'entities/client_form.html', {
        'form': form, 'type': 'PP', 'title': 'Nouvelle Personne Physique'
    })

def edit_client(request, client_id):
    """Édition générique (détecte le type)"""
    try:
        instance = PersonneMorale.objects.get(pk=client_id)
        form_class = PersonneMoraleForm
        type_client = 'PM'
        title = f"Modifier {instance.denomination}"
    except PersonneMorale.DoesNotExist:
        instance = get_object_or_404(PersonnePhysique, pk=client_id)
        form_class = PersonnePhysiqueForm
        type_client = 'PP'
        title = f"Modifier {instance.nom_complet}"

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, "Dossier mis à jour.")
            return redirect('client_detail', client_id=client_id)
    else:
        form = form_class(instance=instance)

    return render(request, 'entities/client_form.html', {
        'form': form, 'type': type_client, 'title': title
    })

# =============================================================================
# 3. COCKPIT CLIENT (Détail + Fiscalité)
# =============================================================================

def client_detail(request, client_id):
    client = None
    type_client = None
    
    # Init variables contextuelles
    mandataires_actifs = []
    mandataires_historique = []
    risk_assessment = None
    ubos = []
    total_parts = 0
    onboarding_tasks = []

    # A. Récupération & Génération Rétroactive
    try:
        client = PersonneMorale.objects.get(pk=client_id)
        type_client = 'PM'
    except PersonneMorale.DoesNotExist:
        client = get_object_or_404(PersonnePhysique, pk=client_id)
        type_client = 'PP'

    # --- GÉNÉRATEUR RÉTROACTIF CHECKLIST ---
    if not client.onboarding_tasks.exists():
        full_tasks = [
            "1. Identification & Signalétique (eID/BCE)",
            "2. Signature Lettre de Mission",
            "3. Mandats (CSAM, CODA, SODA)",
            "4. Analyse Risque AML (Anti-Blanchiment)",
            "5. Identification Bénéficiaires (UBO)",
            "6. Activation TVA & Obligations",
            "7. Configuration Fiscalité & Impôts",
            "8. Premier Acompte / Provision"
        ]
        for task_name in full_tasks:
            if type_client == 'PM':
                OnboardingTask.objects.create(client_pm=client, name=task_name)
            else:
                OnboardingTask.objects.create(client_pp=client, name=task_name)

    # B. Chargement des données liées
    if type_client == 'PM' and hasattr(client, 'mandataires'):
        today = timezone.now().date()
        all_mandataires = client.mandataires.all().order_by('-date_debut')
        for m in all_mandataires:
            if m.date_fin and m.date_fin < today:
                mandataires_historique.append(m)
            else:
                mandataires_actifs.append(m)

    if hasattr(client, 'ubos'): 
        ubos = client.ubos.all()
        total_parts = client.ubos.aggregate(Sum('pourcentage_parts'))['pourcentage_parts__sum'] or 0

    # Gestion Safe du risque AML
    try:
        risk_assessment, _ = RiskAssessment.objects.get_or_create(
            client_pm=client if type_client == 'PM' else None,
            client_pp=client if type_client == 'PP' else None
        )
    except:
        risk_assessment = None
    
    onboarding_tasks = client.onboarding_tasks.all()

    # C. Intelligence d'automatisation
    tasks_changed = False 
    for task in onboarding_tasks:
        if task.is_done: continue 

        if "Identification" in task.name:
            if type_client == 'PM':
                if len(mandataires_actifs) > 0 and client.numero_entreprise:
                    task.is_done = True; tasks_changed = True
            else:
                if client.registre_national:
                    task.is_done = True; tasks_changed = True

        if "Lettre de Mission" in task.name and client.lettres_mission.exists():
             task.is_done = True; tasks_changed = True

        if "Analyse Risque" in task.name and risk_assessment and risk_assessment.risk_level:
            task.is_done = True; tasks_changed = True

        if "Bénéficiaires (UBO)" in task.name and len(ubos) > 0:
            task.is_done = True; tasks_changed = True
        
        if "TVA" in task.name and client.numero_tva:
             task.is_done = True; tasks_changed = True

        if task.is_done: task.save()

    if tasks_changed:
        onboarding_tasks = client.onboarding_tasks.all()

    # D. Calculs Statistiques
    total_tasks_count = len(onboarding_tasks)
    completed_tasks_count = len([t for t in onboarding_tasks if t.is_done])
    progress_percent = 0 if total_tasks_count == 0 else int((completed_tasks_count / total_tasks_count) * 100)

    # =========================================================================
    # F. DONNÉES FISCALES (Le Cerveau du module Fiscalité)
    # =========================================================================
    current_year = timezone.now().year
    
    # 1. On s'assure que les données existent (Génération automatique)
    fiscal_year = generate_fiscal_year(client, current_year)
    if hasattr(client, 'numero_tva') and client.numero_tva:
        generate_vat_obligations(client, current_year)

    # 2. Récupération des Périodes TVA pour l'affichage
    vat_periods = VatPeriod.objects.filter(
        client_pm=client if type_client == 'PM' else None,
        client_pp=client if type_client == 'PP' else None,
        annee=current_year
    ).order_by('deadline')

    # 3. Récupération Documents
    docs_admin = client.documents.filter(categorie='ADMIN')
    docs_compta = client.documents.filter(categorie='COMPTA')
    docs_legal = client.documents.filter(categorie='LEGAL')
    docs_legal = client.documents.filter(categorie='LEGAL')
    client_content_type = ContentType.objects.get_for_model(client)
    
    # On filtre les emails qui correspondent exactement à ce type et à cet ID
    client_emails = ReceivedEmail.objects.filter(
        content_type=client_content_type, 
        object_id=client.id
    ).order_by('-received_at')

    # E. Contexte Complet
    context = {
        'client': client,
        'type_client': type_client,
        'mandataires_actifs': mandataires_actifs,
        'mandataires_historique': mandataires_historique,
        'risk_assessment': risk_assessment,
        'ubos': ubos,
        'total_parts': total_parts,
        'onboarding_tasks': onboarding_tasks,
        'total_tasks_count': total_tasks_count,
        'completed_tasks_count': completed_tasks_count,
        'progress_percent': progress_percent,
        'docs_admin': docs_admin,
        'docs_compta': docs_compta,
        'docs_legal': docs_legal,
        'fiscal_year': fiscal_year,
        'vat_periods': vat_periods,
        'current_year': current_year,
    }
    
    return render(request, 'entities/client_detail.html', context)


def toggle_task(request, task_id):
    """Cocher/Décocher une tâche manuellement"""
    task = get_object_or_404(OnboardingTask, pk=task_id)
    task.is_done = not task.is_done
    task.save()
    client = task.client_pm or task.client_pp
    return redirect('client_detail', client_id=client.id)



# =============================================================================
# 4. GESTION DES MANDATAIRES & UBO
# =============================================================================

def add_mandataire(request, client_id):
    client = get_object_or_404(PersonneMorale, pk=client_id)
    target_tab = request.GET.get('tab', 'dashboard')

    if request.method == 'POST':
        form = MandataireForm(request.POST, request.FILES)
        if form.is_valid():
            mandataire = form.save(commit=False)
            mandataire.societe = client
            mandataire.save()
            messages.success(request, f"Mandataire {mandataire} ajouté.")
            url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
            return redirect(url)
    else:
        form = MandataireForm()

    return render(request, 'entities/mandataire_form.html', {
        'form': form, 'title': client.denomination, 'target_tab': target_tab
    })

def edit_mandataire(request, mandataire_id):
    mandataire = get_object_or_404(Mandataire, pk=mandataire_id)
    client = mandataire.societe
    target_tab = request.GET.get('tab', 'dashboard')

    if request.method == 'POST':
        form = MandataireForm(request.POST, request.FILES, instance=mandataire)
        if form.is_valid():
            form.save()
            messages.success(request, f"Mandat de {mandataire} modifié.")
            url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
            return redirect(url)
    else:
        form = MandataireForm(instance=mandataire)

    return render(request, 'entities/mandataire_form.html', {
        'form': form, 'title': f"Modifier {mandataire}", 'target_tab': target_tab
    })

def delete_mandataire(request, mandataire_id):
    mandataire = get_object_or_404(Mandataire, pk=mandataire_id)
    client_id = mandataire.societe.id
    target_tab = request.GET.get('tab', 'dashboard')
    
    if request.method == 'POST':
        mandataire.delete()
        messages.success(request, "Mandataire supprimé.")
        
    url = reverse('client_detail', kwargs={'client_id': client_id}) + f'?tab={target_tab}'
    return redirect(url)

# (Ajoutez ici add_ubo, edit_ubo, delete_ubo si vous avez les formulaires UBO)

# =============================================================================
# 5. DOCUMENTS
# =============================================================================

def upload_document(request, client_id):
    # Détection type client
    try:
        client = PersonneMorale.objects.get(pk=client_id)
        type_c = 'PM'
    except:
        client = get_object_or_404(PersonnePhysique, pk=client_id)
        type_c = 'PP'

    target_tab = request.GET.get('tab', 'documents')

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            if type_c == 'PM': doc.societe = client
            else: doc.personne = client
            doc.save()
            messages.success(request, "Document ajouté au coffre-fort.")
            url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
            return redirect(url)
    else:
        form = DocumentForm()

    return render(request, 'entities/document_form.html', {
        'form': form, 'client': client, 'type': type_c
    })

def delete_ldm(request, ldm_id):
    """Suppression d'une Lettre de Mission"""
    if LettreMission:
        ldm = get_object_or_404(LettreMission, id=ldm_id)
        # Récupération client pour redirection
        client = ldm.client_pm or ldm.client_pp
        client_id = client.id if client else None
        
        if request.method == 'POST':
            ldm.delete()
            messages.success(request, "Lettre de mission supprimée.")
            
        if client_id:
            url = reverse('client_detail', kwargs={'client_id': client_id}) + '?tab=documents'
            return redirect(url)
            
    return redirect('client_list')

# =============================================================================
# 6. API & SERVICES (IMPORTANT POUR URLS.PY)
# =============================================================================

def fetch_company_data(request):
    vat = request.GET.get('vat', '')
    if not vat: 
        return JsonResponse({'success': False, 'error': 'Numéro manquant'})
    
    # Appel de la fonction V7
    data = fetch_bce_data(vat)
    
    return JsonResponse(data)

# Garder cette fonction pour éviter l'erreur sur l'URL api_company_info
def api_company_info(request):
    return JsonResponse({'status': 'ok'})