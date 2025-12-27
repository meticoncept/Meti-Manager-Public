from django.contrib import admin
from django.http import HttpResponse
from django.core.files.base import ContentFile # <--- Nouveau
from django.utils.timezone import now # <--- Nouveau
from .models import EmailAccount, EmailTemplate, ReceivedEmail, BillablePrestation, GeneratedAnnex # <--- Ajoutez GeneratedAnnex
from .ai_brain import generate_reply
from .pdf_generator import generate_billable_pdf
import io #

# --- ACTION 1 : IA EMAIL ---
@admin.action(description='🤖 Générer une réponse IA pour les mails sélectionnés')
def generate_ai_response_action(modeladmin, request, queryset):
    for email in queryset:
        suggestion = generate_reply(email.body_text, email.sender_name)
        email.ai_suggested_reply = suggestion
        email.is_processed = True 
        email.save()
    modeladmin.message_user(request, f"{queryset.count()} réponse(s) générée(s) par l'IA !")

# --- ACTION 2 : PDF FACTURATION ---
@admin.action(description='📄 Générer & Stocker Annexe PDF')
def generate_pdf_action(modeladmin, request, queryset):
    """
    Génère le PDF, le nomme avec le nom du CLIENT (ou de l'expéditeur Email), et l'archive.
    """
    # 1. Création du PDF en mémoire
    buffer = io.BytesIO()
    generate_billable_pdf(buffer, queryset)
    pdf_content = buffer.getvalue()
    buffer.close()

    # 2. NOMMAGE INTELLIGENT DU FICHIER
    date_str = now().strftime('%Y-%m-%d')
    
    # --- MODIFICATION ICI : On cherche le nom dans le dossier Client OU l'email source ---
    client_names = set()
    for p in queryset:
        if p.client:
            # Priorité 1 : Le dossier client est lié
            client_names.add(str(p.client))
        elif p.source_email:
            # Priorité 2 : Pas de dossier, on prend le nom de l'expéditeur du mail
            client_names.add(p.source_email.sender_name)
    
    if len(client_names) == 1:
        # CAS A : Un seul nom identifié (Client ou Expéditeur)
        client_name = list(client_names)[0]
        
        # On nettoie le nom pour qu'il soit valide comme nom de fichier
        # (On remplace les espaces par des tirets, on enlève les accents/caractères spéciaux)
        safe_name = "".join([c if c.isalnum() else "_" for c in client_name])
        
        filename = f"Annexe_{safe_name}_{date_str}.pdf"
        description_log = f"Annexe pour {client_name}"
    else:
        # CAS B : Plusieurs clients/expéditeurs mélangés -> Nom générique
        count = queryset.count()
        filename = f"Annexe_MultiClients_{count}_items_{date_str}.pdf"
        description_log = f"Export groupé de {count} prestations"

    # 3. Sauvegarde dans l'historique (Base de données)
    annex_record = GeneratedAnnex.objects.create(
        description=description_log,
    )
    annex_record.file.save(filename, ContentFile(pdf_content))
    annex_record.save()

    # 4. Envoi au navigateur
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    modeladmin.message_user(request, f"✅ PDF '{filename}' généré et archivé !")
    
    return response

# Ajoutez ceci à la fin du fichier pour voir l'historique dans l'admin
@admin.register(GeneratedAnnex)
class GeneratedAnnexAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'description', 'file')
    readonly_fields = ('created_at',)

# --- CONFIGURATION ADMIN ---

@admin.register(ReceivedEmail)
class ReceivedEmailAdmin(admin.ModelAdmin):
    list_display = ('subject', 'sender_name', 'received_at', 'ai_category', 'has_suggestion', 'is_billable')
    list_filter = ('ai_category', 'is_processed', 'is_billable')
    search_fields = ('subject', 'sender_email', 'body_text')
    actions = [generate_ai_response_action]

    def has_suggestion(self, obj):
        return bool(obj.ai_suggested_reply)
    has_suggestion.boolean = True
    has_suggestion.short_description = "IA Prête ?"

@admin.register(BillablePrestation)
class BillablePrestationAdmin(admin.ModelAdmin):
    # On garde 'client' dans l'affichage (list_display), ça marche très bien
    list_display = ('title', 'client', 'date_creation', 'amount_manual', 'is_billed')
    
    # ⚠️ CORRECTION ICI : On retire 'client' des filtres
    list_filter = ('is_billed',) 
    
    actions = [generate_pdf_action]

@admin.register(EmailAccount)
class EmailAccountAdmin(admin.ModelAdmin):
    list_display = ('email_address', 'provider', 'is_active')

@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'subject')