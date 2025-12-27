import os
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from .bridge_csam import processing_csam_imports

def import_dashboard(request):
    """
    Interface pour uploader manuellement des fichiers et lancer l'IA de tri.
    """
    # Dossier tampon surveillé par l'IA
    import_path = os.path.join(settings.MEDIA_ROOT, 'temporary', 'csam_imports')
    if not os.path.exists(import_path):
        os.makedirs(import_path)

    if request.method == 'POST' and request.FILES.getlist('files'):
        uploaded_files = request.FILES.getlist('files')
        fs = FileSystemStorage(location=import_path)
        
        count = 0
        for f in uploaded_files:
            fs.save(f.name, f)
            count += 1
            
        messages.success(request, f"{count} fichiers envoyés à l'IA.")
        
        # On lance l'analyse immédiate (votre script bridge_csam.py)
        try:
            result = processing_csam_imports()
            messages.info(request, result)
        except Exception as e:
            messages.error(request, f"Erreur lors de l'analyse : {str(e)}")
            
        return redirect('import_dashboard')

    # Fichiers restants (non classés)
    pending_files = os.listdir(import_path) if os.path.exists(import_path) else []

    return render(request, 'automation/import_dashboard.html', {
        'pending_count': len(pending_files),
        'pending_files': pending_files
    })