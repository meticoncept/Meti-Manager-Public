from django.db import models
# Importation précise selon votre structure éclatée
from .person_moral import PersonneMorale
from .person_phys import PersonnePhysique

class OnboardingTask(models.Model):
    """
    Tâche à réaliser pour l'entrée d'un nouveau client (Workflow).
    """
    STATUS_CHOICES = (
        ('TODO', 'À faire'),
        ('DONE', 'Fait'),
        ('SKIPPED', 'Non applicable'),
    )

    # On lie la tâche soit à une Société, soit à un Indépendant
    client_pm = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, null=True, blank=True, related_name='onboarding_tasks')
    client_pp = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, null=True, blank=True, related_name='onboarding_tasks')
    
    name = models.CharField("Tâche", max_length=200)
    description = models.TextField("Détails", blank=True)
    is_done = models.BooleanField("Fait", default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id'] # Important pour garder l'ordre logique (1, 2, 3...)
        verbose_name = "Tâche d'onboarding"
        verbose_name_plural = "Tâches d'onboarding"

    def __str__(self):
        return f"{'✅' if self.is_done else '⬜'} {self.name}"