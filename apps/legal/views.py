from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
import traceback 
import re
import random
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from apps.core.models.fiduciary import Fiduciaire
from django.utils import timezone
from django.core.mail import EmailMessage

# --- IMPORTS DES MODÈLES ---
try:
    from apps.entities.models import PersonneMorale, PersonnePhysique
except ImportError:
    from apps.entities.models.person_moral import PersonneMorale
    from apps.entities.models.person_phys import PersonnePhysique

from .models import CompanyWebConfig, BceConfig, LettreMission
from .forms import CompanyWebSettingsForm, BceSettingsForm
from .services import get_publications_data, process_import_text
from .bce_service import fetch_bce_data
from .pdf_engine import generate_ldm_pdf
from django.urls import reverse

# ==============================================================================
# 1. TABLEAU DE BORD LEGAL (Moniteur / BCE)
# ==============================================================================
def moniteur_dashboard(request):
    """
    Affiche la liste des clients avec les boutons d'actions (BCE, Moniteur, Companyweb).
    """
    clients = PersonneMorale.objects.exclude(numero_entreprise__isnull=True).exclude(numero_entreprise__exact='')

    return render(request, 'legal/moniteur_dashboard.html', {
        'clients': clients
    })

# ==============================================================================
# 2. PAGE DE RÉGLAGES (API Keys)
# ==============================================================================
def companyweb_settings(request):
    """
    Page pour configurer TOUS les accès (Companyweb ET BCE).
    """
    cw_config, _ = CompanyWebConfig.objects.get_or_create(id=1)
    bce_config, _ = BceConfig.objects.get_or_create(id=1)

    if request.method == 'POST':
        if 'submit_cw' in request.POST:
            cw_form = CompanyWebSettingsForm(request.POST, instance=cw_config)
            if cw_form.is_valid():
                cw_form.save()
                messages.success(request, "Accès Companyweb sauvegardés.")
            bce_form = BceSettingsForm(instance=bce_config)

        elif 'submit_bce' in request.POST:
            bce_form = BceSettingsForm(request.POST, instance=bce_config)
            if bce_form.is_valid():
                bce_form.save()
                mode = "PRODUCTION" if bce_config.use_production else "TEST"
                messages.success(request, f"Accès BCE sauvegardés (Mode {mode}).")
            cw_form = CompanyWebSettingsForm(instance=cw_config)
            
        return redirect('companyweb_settings')

    else:
        cw_form = CompanyWebSettingsForm(instance=cw_config)
        bce_form = BceSettingsForm(instance=bce_config)

    return render(request, 'legal/settings.html', {
        'cw_form': cw_form,
        'bce_form': bce_form
    })

# ==============================================================================
# 3. SYNCHRONISATION API BCE
# ==============================================================================
def sync_bce_data(request, client_id):
    """
    Appelle l'API officielle de la BCE et met à jour le client.
    """
    client = get_object_or_404(PersonneMorale, id=client_id)
    bce_result = fetch_bce_data(client.numero_entreprise)
    
    if bce_result.get('error'):
        messages.error(request, f"Erreur BCE : {bce_result['error']}")
    elif bce_result.get('success'):
        changed = False
        if bce_result.get('statut'):
            client.statut_bce = bce_result['statut']
            changed = True
        if bce_result.get('forme_juridique'):
            client.forme_juridique = bce_result['forme_juridique']
            changed = True
        if bce_result.get('date_debut'):
            client.date_constitution = bce_result['date_debut']
            changed = True
        if bce_result.get('activites'):
            client.activites_nace = "\n".join(bce_result['activites'])
            changed = True
            
        if changed:
            client.save()
            messages.success(request, f"✅ Données BCE synchronisées pour {client.denomination} !")
        else:
            messages.info(request, "Données déjà à jour.")
        
    return redirect('moniteur_dashboard')

# ==============================================================================
# 4. IMPORT INTELLIGENT
# ==============================================================================
def import_data(request, client_id):
    """
    Analyse le texte collé (Companyweb ou BCE) et extrait les infos.
    """
    if request.method == 'POST':
        client = get_object_or_404(PersonneMorale, id=client_id)
        raw_text = request.POST.get('raw_text', '')
        
        process_import_text(client, raw_text)
        
        messages.success(request, f"Données analysées et importées pour {client.denomination}.")
        
    return redirect('moniteur_dashboard')

def import_financial_data(request, client_id):
    return import_data(request, client_id)

# ==============================================================================
# 5. GÉNÉRATION LETTRE DE MISSION (ACTION)
# ==============================================================================
def generate_ldm(request, client_id):
    """
    Crée la LDM, génère le PDF et redirige vers l'onglet DOCUMENTS.
    """
    # 1. Identification
    is_pm = False
    try:
        from apps.entities.models import PersonneMorale
        client = PersonneMorale.objects.get(id=client_id)
        is_pm = True
    except:
        from apps.entities.models import PersonnePhysique
        client = get_object_or_404(PersonnePhysique, id=client_id)

    # 2. Création de l'objet
    try:
        ldm = LettreMission.objects.create(
            client_pm=client if is_pm else None,
            client_pp=client if not is_pm else None,
            status='DRAFT'
        )
    except Exception as e:
        messages.error(request, f"Erreur Base de Données : {e}")
        return redirect('client_detail', client_id=client.id)

    # 3. Génération du PDF
    try:
        generate_ldm_pdf(ldm.id)
        messages.success(request, "📄 Lettre de Mission générée !")
    except Exception as e:
        ldm.delete()
        messages.error(request, f"Erreur génération PDF : {e}")
        import traceback
        traceback.print_exc()

    # 4. REDIRECTION INTELLIGENTE
    # On renvoie vers la fiche client en demandant l'onglet 'documents'
    base_url = reverse('client_detail', args=[client.id])
    return redirect(f"{base_url}?tab=documents")

# ==============================================================================
# 6. SUPPRESSION LETTRE DE MISSION
# ==============================================================================
def delete_ldm(request, ldm_id):
    """
    Supprime une LDM et son fichier PDF associé.
    """
    ldm = get_object_or_404(LettreMission, id=ldm_id)
    
    # Récupération de l'ID client pour la redirection
    client = ldm.client_pm if ldm.client_pm else ldm.client_pp
    client_id = client.id
    
    try:
        # Suppression du fichier physique si nécessaire (Django le fait parfois auto, mais prudence)
        if ldm.fichier:
            ldm.fichier.delete(save=False)
            
        ldm.delete()
        messages.success(request, "🗑️ Lettre de mission supprimée.")
    except Exception as e:
        messages.error(request, f"Erreur lors de la suppression : {e}")
    
    # Redirection vers l'onglet documents
    base_url = reverse('client_detail', args=[client_id])
    return redirect(f"{base_url}?tab=documents")


# ==============================================================================
# 7. ENVOI LETTRE DE MISSION
# ==============================================================================

duree_validite_jours = 30  # Le lien expire après 30 jours

def send_ldm_email(request, ldm_id):
    """
    Génère un NOUVEAU token, un code OTP et envoie le lien par email.
    Chaque envoi invalide le lien précédent (Sécurité).
    """
    ldm = get_object_or_404(LettreMission, id=ldm_id)
    cabinet = Fiduciaire.objects.first()
    
    # 1. Identifier le client
    if ldm.client_pm:
        client = ldm.client_pm
        email_client = client.email
        nom_client = client.denomination
    else:
        client = ldm.client_pp
        email_client = client.email
        nom_client = client.nom_complet
    
    if not email_client:
        messages.error(request, f"⚠️ Impossible d'envoyer : {nom_client} n'a pas d'adresse email.")
        return redirect(request.META.get('HTTP_REFERER', '/'))

    # 2. ROTATION DE SÉCURITÉ (Nouveau Token + Nouveau Code)
    # Cela permet de "Régénérer le lien" si l'ancien est expiré ou perdu
    ldm.signing_token = uuid.uuid4()
    ldm.access_code = str(random.randint(100000, 999999))
    ldm.sent_at = timezone.now() # On met à jour la date d'envoi pour le calcul d'expiration
    ldm.status = 'SENT'
    ldm.save()
    
    # 3. Lien et Message
    domain = request.build_absolute_uri('/')[:-1] 
    link_path = reverse('sign_ldm_page', args=[ldm.signing_token])
    sign_link = f"{domain}{link_path}"
    
    nom_cabinet = cabinet.nom if cabinet else "Le Cabinet"
    
    subject = f"ACTION REQUISE : Signature de votre Lettre de Mission - {nom_cabinet}"
    
    message = f"""
    Bonjour {nom_client},
    
    Votre lettre de mission est prête pour signature électronique.
    
    Veuillez cliquer sur le lien sécurisé ci-dessous pour valider votre accord.
    Ce lien est valable {duree_validite_jours} jours.
    
    🔗 LIEN DE SIGNATURE : 
    {sign_link}
    
    🔒 VOTRE CODE DE SÉCURITÉ (OTP) : 
    {ldm.access_code}
    
    Cordialement,
    L'équipe {nom_cabinet}
    """
    
    # 4. Envoi
    try:
        email = EmailMessage(
            subject, 
            message, 
            settings.DEFAULT_FROM_EMAIL, 
            [email_client]
        )
        email.send(fail_silently=False)
        
        messages.success(request, f"✅ Email envoyé avec succès à {email_client} (Nouveau lien généré) !")
        
    except Exception as e:
        messages.error(request, f"❌ Erreur technique : {e}")
        
    return redirect(request.META.get('HTTP_REFERER', '/'))

# ==============================================================================
# 8. ENVOI MAIL DE CONFIRATION CERTIFICAT PREUVE
# ==============================================================================

def sign_ldm_page(request, token):
    """
    Page publique de signature avec vérification d'expiration.
    """
    # 1. Récupération (Si token invalide -> 404)
    ldm = get_object_or_404(LettreMission, signing_token=token)
    cabinet = Fiduciaire.objects.first()

    # 2. VÉRIFICATION D'EXPIRATION (Sécurité)
    # Si le lien a été envoyé il y a plus de 30 jours
    if ldm.sent_at and (timezone.now() - ldm.sent_at) > timedelta(days=duree_validite_jours):
        # On affiche une page d'erreur spécifique
        return render(request, 'legal/link_expired.html', {'cabinet': cabinet})

    # 3. Si déjà signé, redirection succès
    if ldm.status == 'SIGNED':
        return render(request, 'legal/sign_success.html', {'ldm': ldm, 'cabinet': cabinet})

    # 4. Traitement Signature
    if request.method == 'POST':
        code_input = request.POST.get('otp_code')
        
        if code_input == ldm.access_code:
            # Validation
            ldm.status = 'SIGNED'
            ldm.signed_at = timezone.now()
            
            # IP Trace
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            ip = x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')
            ldm.signed_ip = ip
            ldm.save()
            
            # --- NOTIFICATION CABINET & CLIENT ---
            try:
                proof_content = f"""CERTIFICAT DE PREUVE - SIGNATURE ÉLECTRONIQUE
--------------------------------------------------
Document : Lettre de Mission #{ldm.id}
Cabinet  : {cabinet.nom}
Date     : {ldm.signed_at.strftime('%d/%m/%Y %H:%M:%S')} (UTC)
IP       : {ldm.signed_ip}
Token    : {ldm.signing_token}
--------------------------------------------------
"""
                subject = f"✅ Signature Confirmée - Dossier {ldm.client} - {cabinet.nom}"
                body = f"""
                Bonjour,
                
                La Lettre de Mission pour le dossier {ldm.client} a été signée avec succès.
                
                Vous trouverez les documents signés en pièce jointe.
                """
                
                email = EmailMessage(
                    subject,
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [ldm.client.email],
                    # ICI : On ajoute le cabinet en copie cachée (BCC) pour notification
                    bcc=[settings.DEFAULT_FROM_EMAIL] 
                )

                if ldm.fichier:
                    email.attach_file(ldm.fichier.path)
                email.attach(f"Preuve_Signature_{ldm.id}.txt", proof_content, 'text/plain')
                
                email.send(fail_silently=True)

            except Exception as e:
                print(f"Erreur mail confirm: {e}")

            return render(request, 'legal/sign_success.html', {'ldm': ldm, 'cabinet': cabinet})
        else:
            messages.error(request, "❌ Code de sécurité incorrect.")

    return render(request, 'legal/sign_page.html', {'ldm': ldm, 'cabinet': cabinet})

# ==============================================================================
# 9. DOWNLOAD CERTIFICAT PREUVE
# ==============================================================================

def download_proof(request, token):
    """
    Génère un fichier texte de preuve de signature pour le client.
    """
    ldm = get_object_or_404(LettreMission, signing_token=token)
    
    if ldm.status != 'SIGNED':
        messages.error(request, "Ce document n'est pas encore signé.")
        return redirect('sign_ldm_page', token=token)

    # Contenu du certificat de preuve
    content = f"""CERTIFICAT DE SIGNATURE ÉLECTRONIQUE (PREUVE)
------------------------------------------------------------------
Document : Lettre de Mission #{ldm.id}
Cabinet  : {Fiduciaire.objects.first().nom}
Client   : {ldm.client}

STATUT   : SIGNÉ ET VALIDÉ
DATE     : {ldm.signed_at.strftime('%d/%m/%Y à %H:%M:%S') if ldm.signed_at else 'N/A'} (UTC)
IP       : {ldm.signed_ip}

EMPREINTE DE SÉCURITÉ (TOKEN) :
{ldm.signing_token}

MÉTHODE D'AUTHENTIFICATION :
- Accès par lien sécurisé unique (Email)
- Validation par code à usage unique (OTP) : {ldm.access_code}

Ce fichier constitue une preuve technique de votre signature.
Généré par Meti-Manager le {timezone.now().strftime('%d/%m/%Y %H:%M')}
------------------------------------------------------------------
"""

    response = HttpResponse(content, content_type='text/plain')
    response['Content-Disposition'] = f'attachment; filename="Preuve_Signature_LDM_{ldm.id}.txt"'
    return response