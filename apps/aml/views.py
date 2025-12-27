from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse            # Pour le PDF
from django.template.loader import get_template # Pour le PDF
from django.utils import timezone               # Pour la date
from django.db.models import Sum
from django.urls import reverse                 # [NEW] Indispensable pour l'URL avec onglet
from xhtml2pdf import pisa                      # Le moteur PDF

# Imports des modèles et formulaires
from apps.entities.models import PersonneMorale, PersonnePhysique
from .models import RiskAssessment, UboDeclaration
from .forms import RiskAssessmentForm, UboDeclarationForm

# --- 1. ANALYSE DE RISQUE ---
def edit_risk(request, client_id):
    # Identifier le client (PM ou PP)
    client_pm = PersonneMorale.objects.filter(id=client_id).first()
    client_pp = None
    
    if client_pm:
        client = client_pm
        assessment, created = RiskAssessment.objects.get_or_create(client_pm=client)
    else:
        client_pp = get_object_or_404(PersonnePhysique, id=client_id)
        client = client_pp
        assessment, created = RiskAssessment.objects.get_or_create(client_pp=client)

    # Récupération de l'onglet cible (par défaut dashboard pour le risque)
    target_tab = request.POST.get('target_tab') or request.GET.get('tab') or 'dashboard'

    # Gestion du formulaire
    if request.method == 'POST':
        form = RiskAssessmentForm(request.POST, instance=assessment)
        if form.is_valid():
            assessment = form.save(commit=False)
            
            # Calcul expert (Score + Date prochaine)
            assessment.calculate_risk_and_deadline()
            assessment.save()
            
            # Message de confirmation
            niveau = assessment.get_risk_level_display()
            prochaine = assessment.next_review_date.strftime('%d/%m/%Y') if assessment.next_review_date else "Indéterminée"
            
            messages.success(request, f"✅ Analyse mise à jour. Risque : {niveau}. Prochaine révision : {prochaine}")
            
            # Retour sur le bon onglet
            url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
            return redirect(url)
    else:
        form = RiskAssessmentForm(instance=assessment)

    return render(request, 'aml/risk_form.html', {
        'form': form,
        'client': client,
        'assessment': assessment,
        'target_tab': target_tab # On passe le ticket au template si besoin
    })

# --- 2. GESTION UBO (ACTIONNAIRES) ---

def add_ubo(request, client_id):
    """Ajouter un actionnaire avec vérification du total 100%."""
    client = get_object_or_404(PersonneMorale, id=client_id)
    
    # Calcul du disponible (100 - total actuel)
    total_actuel = client.ubos.aggregate(Sum('pourcentage_parts'))['pourcentage_parts__sum'] or 0
    parts_disponibles = 100 - total_actuel

    # 1. Récupération du ticket (onglet)
    target_tab = request.POST.get('target_tab') or request.GET.get('tab') or 'dashboard'

    if request.method == 'POST':
        form = UboDeclarationForm(request.POST)
        if form.is_valid():
            ubo = form.save(commit=False)
            ubo.client = client
            
            # Vérification stricte
            if ubo.pourcentage_parts > parts_disponibles:
                messages.error(request, f"⛔ Impossible ! Vous dépassez les 100%. (Disponible : {parts_disponibles}%)")
            else:
                ubo.save()
                messages.success(request, "✅ Actionnaire ajouté.")
                
                # 2. Retour sur le bon onglet
                url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
                return redirect(url)
    else:
        form = UboDeclarationForm()
        
    return render(request, 'aml/ubo_form.html', {
        'form': form, 
        'client': client,
        'parts_disponibles': parts_disponibles,
        'target_tab': target_tab # 3. On passe le ticket au template
    })

def edit_ubo(request, ubo_id):
    """Modifier un actionnaire existant."""
    ubo = get_object_or_404(UboDeclaration, id=ubo_id)
    client = ubo.client
    
    # Calcul du disponible pour CE bénéficiaire
    total_autres = client.ubos.exclude(id=ubo.id).aggregate(Sum('pourcentage_parts'))['pourcentage_parts__sum'] or 0
    parts_disponibles = 100 - total_autres
    
    # 1. Récupération du ticket
    target_tab = request.POST.get('target_tab') or request.GET.get('tab') or 'dashboard'
    
    if request.method == 'POST':
        form = UboDeclarationForm(request.POST, instance=ubo)
        if form.is_valid():
            nouvel_ubo = form.save(commit=False)
            
            if nouvel_ubo.pourcentage_parts > parts_disponibles:
                messages.error(request, f"⛔ Impossible ! Le total dépasserait 100%. (Max possible pour lui : {parts_disponibles}%)")
            else:
                nouvel_ubo.save()
                messages.success(request, "✅ Actionnaire modifié.")
                
                # 2. Retour sur le bon onglet
                url = reverse('client_detail', kwargs={'client_id': client.id}) + f'?tab={target_tab}'
                return redirect(url)
    else:
        form = UboDeclarationForm(instance=ubo)

    return render(request, 'aml/ubo_form.html', {
        'form': form, 
        'client': client,
        'parts_disponibles': parts_disponibles,
        'target_tab': target_tab # 3. On passe le ticket
    })

def delete_ubo(request, ubo_id):
    """Supprimer un actionnaire."""
    ubo = get_object_or_404(UboDeclaration, id=ubo_id)
    client_id = ubo.client.id
    
    # 1. Récupération du ticket (via GET ou POST selon comment le form est fait, ici GET souvent suffisant si dans l'URL)
    target_tab = request.POST.get('target_tab') or request.GET.get('tab') or 'dashboard'
    
    if request.method == 'POST':
        ubo.delete()
        messages.success(request, "🗑️ Actionnaire supprimé.")
        
    # 2. Retour sur le bon onglet
    url = reverse('client_detail', kwargs={'client_id': client_id}) + f'?tab={target_tab}'
    return redirect(url)

# --- 3. GÉNÉRATEUR PDF (KYC) ---
def generate_kyc_pdf(request, client_id):
    """
    Génère la Fiche d'Identification Client (KYC) au format PDF.
    Document officiel à faire signer.
    """
    # 1. Récupération des données
    client_pm = PersonneMorale.objects.filter(id=client_id).first()
    
    if client_pm:
        client = client_pm
        assessment, _ = RiskAssessment.objects.get_or_create(client_pm=client)
    else:
        client_pp = get_object_or_404(PersonnePhysique, id=client_id)
        client = client_pp 
        assessment, _ = RiskAssessment.objects.get_or_create(client_pp=client)

    # 2. Préparation du contexte (Ce qui sera écrit sur le PDF)
    context = {
        'client': client,
        'assessment': assessment,
        'ubos': client.ubos.all() if hasattr(client, 'ubos') else [],
        'mandataires': client.mandataires.all() if hasattr(client, 'mandataires') else [],
        'date_generation': timezone.now(),
        'user': request.user,
    }

    # 3. Génération du PDF
    template_path = 'aml/pdf_identification.html'
    response = HttpResponse(content_type='application/pdf')
    
    # Nom du fichier téléchargé
    nom_client = client.denomination if hasattr(client, 'denomination') else client.nom_complet
    filename = f"KYC_{nom_client}_{timezone.now().strftime('%Y%m%d')}.pdf"
    
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    template = get_template(template_path)
    html = template.render(context)

    # Création du fichier PDF
    pisa_status = pisa.CreatePDF(html, dest=response)

    if pisa_status.err:
        return HttpResponse('Erreur lors de la génération du PDF <pre>' + html + '</pre>')
    
    return response