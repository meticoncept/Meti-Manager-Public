from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.contrib import messages
from django.http import HttpResponse
# Si vous avez un modèle EmailTemplate et BillablePrestation, assurez-vous qu'ils sont importés
from .models import ReceivedEmail, EmailAccount, EmailTemplate 
from .forms import EmailTemplateForm # Assurez-vous d'avoir ce formulaire ou commentez si absent
from .services import fetch_emails_from_imap
from .ai_brain import generate_reply

# --- DASHBOARD & ACTIONS ---

@login_required
def inbox_dashboard(request):
    """
    Dashboard Principal avec Actions de Masse
    """
    status_filter = request.GET.get('filter', 'inbox')
    search_query = request.GET.get('q', '')
    
    # 1. TRAITEMENT DES ACTIONS DE MASSE (POST)
    if request.method == 'POST':
        action = request.POST.get('action')
        selected_ids = request.POST.getlist('selected_ids')
        
        # Action unitaire (star/unstar) via bouton simple
        email_id = request.POST.get('email_id')
        if email_id and action == 'toggle_star':
             mail = get_object_or_404(ReceivedEmail, id=email_id)
             mail.is_starred = not mail.is_starred
             mail.save()
             return redirect(f"{request.path}?filter={status_filter}")

        # Action de masse (Archive/Delete)
        if selected_ids and action:
            queryset = ReceivedEmail.objects.filter(id__in=selected_ids)
            count = queryset.count()
            
            if action == 'archive':
                queryset.update(is_archived=True)
                messages.success(request, f"{count} message(s) archivé(s).")
            elif action == 'delete':
                queryset.delete()
                messages.warning(request, f"{count} message(s) supprimé(s) définitivement.")
            
            return redirect(f"{request.path}?filter={status_filter}")

    # 2. RÉCUPÉRATION ET FILTRES
    emails = ReceivedEmail.objects.all().order_by('-received_at')

    if status_filter == 'archived':
        emails = emails.filter(is_archived=True)
    elif status_filter == 'starred':
        emails = emails.filter(is_starred=True)
    else:
        emails = emails.filter(is_archived=False)

    if search_query:
        emails = emails.filter(
            Q(sender_name__icontains=search_query) | 
            Q(subject__icontains=search_query) | 
            Q(body_text__icontains=search_query)
        )

    context = {
        'emails': emails,
        'current_filter': status_filter,
        'search_query': search_query,
        'count_inbox': ReceivedEmail.objects.filter(is_archived=False).count(),
        'count_starred': ReceivedEmail.objects.filter(is_starred=True).count(),
    }
    return render(request, 'inbox/dashboard.html', context)

# --- CONFIGURATION & SYNCHRO ---

@login_required
def inbox_settings(request):
    """Page de configuration du compte IMAP"""
    # On prend le compte de l'utilisateur connecté
    account = EmailAccount.objects.filter(user=request.user).first()
    
    if request.method == 'POST':
        if not account:
            account = EmailAccount(user=request.user)
        
        account.email_address = request.POST.get('email_address')
        account.imap_server = request.POST.get('imap_server')
        # Pour simplifier ici, on suppose que l'username est l'email, sinon ajoutez un champ
        account.username = request.POST.get('email_address') 
        account.password = request.POST.get('password')
        
        # Détection auto simple
        if 'gmail.com' in account.email_address:
            account.provider = 'GMAIL'
        else:
            account.provider = 'IMAP'
            
        account.save()
        
        messages.success(request, "Configuration sauvegardée avec succès.")
        return redirect('inbox:settings')

    return render(request, 'inbox/settings.html', {'account': account})

@login_required
def sync_emails(request):
    """Déclenche la récupération IMAP"""
    try:
        count = fetch_emails_from_imap(request.user)
        if count > 0:
            messages.success(request, f"📬 {count} nouveaux emails récupérés !")
        else:
            messages.info(request, "Aucun nouveau message.")
    except Exception as e:
        messages.error(request, f"Erreur de connexion : {str(e)}")
    
    return redirect('inbox:dashboard')

@login_required
def flush_inbox(request):
    """Efface TOUS les emails (Utile pour nettoyer les tests)"""
    if request.method == 'POST':
        count, _ = ReceivedEmail.objects.all().delete()
        messages.warning(request, f"🧹 Boîte de réception vidée ({count} messages supprimés).")
    return redirect('inbox:settings')

# --- VUES MANQUANTES (RESTITUÉES) ---

@login_required
def email_detail(request, pk):
    """Vue détaillée d'un email avec IA et réponse"""
    email = get_object_or_404(ReceivedEmail, pk=pk)
    
    # Marquer comme lu à l'ouverture
    if not email.is_processed:
        email.is_processed = True
        email.save()

    if request.method == 'POST':
        # Gestion de l'IA
        custom_instructions = request.POST.get('ai_instructions', '').strip()

        if 'generate_formal' in request.POST:
            email.ai_suggested_reply = generate_reply(
                email.body_text, 
                email.sender_name, 
                tone="formal",
                custom_instructions=custom_instructions
            )
            email.save()
            return redirect('inbox:email_detail', pk=pk)

        elif 'generate_informal' in request.POST:
            email.ai_suggested_reply = generate_reply(
                email.body_text, 
                email.sender_name, 
                tone="informal",
                custom_instructions=custom_instructions
            )
            email.save()
            return redirect('inbox:email_detail', pk=pk)
            
        elif 'send_email' in request.POST:
            # Ici on simule l'envoi pour l'instant
            messages.success(request, "Réponse envoyée (Simulation) !")
            return redirect('inbox:dashboard')

    # Récupération des templates pour le menu déroulant
    try:
        templates = EmailTemplate.objects.all().order_by('category', 'name')
    except:
        templates = []

    return render(request, 'inbox/email_detail.html', {
        'email': email,
        'templates': templates,
    })

# --- VUES PLACEHOLDERS (Pour éviter les erreurs 404/500 sur les autres liens) ---

@login_required
def template_list(request):
    """Liste des modèles de mails"""
    templates = EmailTemplate.objects.all()
    return render(request, 'inbox/template_list.html', {'templates': templates})

@login_required
def template_create(request):
    """Créer un modèle"""
    # Logique simplifiée pour éviter le crash si le form n'existe pas encore
    if request.method == 'POST':
        # Sauvegarde manuelle ou via form
        return redirect('inbox:template_list')
    return render(request, 'inbox/template_form.html')

@login_required
def template_edit(request, pk):
    """Éditer un modèle"""
    return redirect('inbox:template_list')

@login_required
def billable_list(request):
    """Liste des éléments à facturer"""
    return render(request, 'inbox/billable_list.html')