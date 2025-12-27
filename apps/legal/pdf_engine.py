import os
import secrets
from io import BytesIO
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.text import slugify
from django.utils import timezone
from django.core.files.base import ContentFile
from weasyprint import HTML
from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions # Import correct

from .models import LettreMission
from apps.core.models.fiduciary import Fiduciaire

def generate_ldm_pdf(ldm_id):
    """
    Génère le PDF de la Lettre de Mission, le sécurise (Lecture seule + Impression) 
    et l'enregistre avec un nom propre.
    """
    ldm = LettreMission.objects.get(id=ldm_id)
    
    # 1. Déterminer le client (PM ou PP)
    if ldm.client_pm:
        client = ldm.client_pm
        nom_client = client.denomination
        is_pm = True
    else:
        client = ldm.client_pp
        nom_client = client.nom_complet
        is_pm = False

    # 2. Récupérer la configuration du Cabinet
    cabinet = Fiduciaire.objects.first()

    # 3. Préparer le contexte
    context = {
        'ldm': ldm,
        'client': client,
        'is_pm': is_pm,
        'cabinet': cabinet,
        'date_jour': timezone.now(),
        'current_year': timezone.now().year,
        'MEDIA_ROOT': settings.MEDIA_ROOT,
    }

    # 4. Rendu HTML
    html_string = render_to_string('legal/pdf/lettre_mission_base.html', context)

    # 5. Génération du PDF brut avec WeasyPrint
    pdf_bytes = HTML(string=html_string, base_url=str(settings.BASE_DIR)).write_pdf()

    # =========================================================================
    # 6. SÉCURISATION DU PDF
    # =========================================================================
    
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    
    for page in reader.pages:
        writer.add_page(page)

    # Mot de passe propriétaire (nécessaire pour déverrouiller/modifier)
    owner_password = secrets.token_urlsafe(32)

    # CORRECTION ICI : On utilise simplement .PRINT
    # Cela autorise l'impression mais INTERDIT la modification, la copie, etc.
    writer.encrypt(
        user_password="", 
        owner_password=owner_password,
        permissions_flag=UserAccessPermissions.PRINT
    )

    final_output_stream = BytesIO()
    writer.write(final_output_stream)
    secured_pdf_content = final_output_stream.getvalue()

    # =========================================================================

    # 7. Nommage du fichier
    date_str = timezone.now().strftime("%Y%m%d")
    clean_name = slugify(nom_client).replace("-", "_").upper()
    filename = f"LDM_{clean_name}_{date_str}.pdf"
    
    # 8. Sauvegarde
    ldm.fichier.save(filename, ContentFile(secured_pdf_content))
    ldm.save()
    
    return ldm.fichier.path