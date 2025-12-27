from .models import ReceivedEmail

def inbox_counter(request):
    """
    Rend le nombre de mails non lus disponible dans TOUS les templates.
    """
    if request.user.is_authenticated:
        # On compte les mails qui ne sont pas encore traités/lus
        count = ReceivedEmail.objects.filter(is_processed=False).count()
        return {'inbox_unread_count': count}
    return {'inbox_unread_count': 0}