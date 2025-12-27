from django.db import models
from django.utils.translation import gettext_lazy as _
from datetime import date
from apps.entities.models import PersonnePhysique, PersonneMorale

class FiscalYear(models.Model):
    """
    EXERCICE FISCAL (ISOC / IPP)
    Gère les Versements Anticipés (VA) et le résultat final.
    """
    STATUS_CHOICES = (
        ('OPEN', '📂 En cours'),
        ('CLOSED', '🔒 Clôturé'),
        ('CONTROL', '⚠️ Contrôle Fiscal'),
    )

    client_pm = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, null=True, blank=True, related_name='fiscal_years')
    client_pp = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, null=True, blank=True, related_name='fiscal_years')
    
    annee = models.IntegerField(_("Année / Millésime"), default=2025)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')

    # --- VERSEMENTS ANTICIPÉS (ISOC / VAPI) ---
    va1_date = models.DateField(_("Date VA1"), null=True, blank=True)
    va1_montant = models.DecimalField(_("Montant VA1"), max_digits=10, decimal_places=2, default=0.00)
    va1_paye = models.BooleanField(_("VA1 Payé"), default=False)

    va2_date = models.DateField(_("Date VA2"), null=True, blank=True)
    va2_montant = models.DecimalField(_("Montant VA2"), max_digits=10, decimal_places=2, default=0.00)
    va2_paye = models.BooleanField(_("VA2 Payé"), default=False)

    va3_date = models.DateField(_("Date VA3"), null=True, blank=True)
    va3_montant = models.DecimalField(_("Montant VA3"), max_digits=10, decimal_places=2, default=0.00)
    va3_paye = models.BooleanField(_("VA3 Payé"), default=False)

    va4_date = models.DateField(_("Date VA4"), null=True, blank=True)
    va4_montant = models.DecimalField(_("Montant VA4"), max_digits=10, decimal_places=2, default=0.00)
    va4_paye = models.BooleanField(_("VA4 Payé"), default=False)

    class Meta:
        verbose_name = "Exercice Fiscal"
        verbose_name_plural = "Exercices Fiscaux"
        unique_together = [('client_pm', 'annee'), ('client_pp', 'annee')]
        ordering = ['-annee']

    def __str__(self):
        client = self.client_pm or self.client_pp
        return f"Ex. {self.annee} - {client}"

    def save(self, *args, **kwargs):
        if not self.id:
            if not self.va1_date: self.va1_date = date(self.annee, 4, 10)
            if not self.va2_date: self.va2_date = date(self.annee, 7, 10)
            if not self.va3_date: self.va3_date = date(self.annee, 10, 10)
            if not self.va4_date: self.va4_date = date(self.annee, 12, 20)
        super().save(*args, **kwargs)


class VatPeriod(models.Model):
    """
    PÉRIODE TVA (Mensuelle ou Trimestrielle)
    """
    PERIOD_CHOICES = (
        ('Q1', 'Trimestre 1'), ('Q2', 'Trimestre 2'), 
        ('Q3', 'Trimestre 3'), ('Q4', 'Trimestre 4'),
        ('M01', 'Janvier'), ('M02', 'Février'), ('M03', 'Mars'), ('M04', 'Avril'),
        ('M05', 'Mai'), ('M06', 'Juin'), ('M07', 'Juillet'), ('M08', 'Août'),
        ('M09', 'Septembre'), ('M10', 'Octobre'), ('M11', 'Novembre'), ('M12', 'Décembre'),
        ('CLIENTING', 'Listing Clients'),
    )

    STATUS_CHOICES = (
        ('EMPTY', '⚪ À faire'),
        ('RECEIVED', '🔵 Docs Reçus'),
        ('PROCESSED', '🟣 Encodé'),
        ('SENT', '✅ Déposé'),
        ('PAID', '🟢 Payé'),
        ('LATE', '🔴 En retard'),
    )

    client_pm = models.ForeignKey(PersonneMorale, on_delete=models.CASCADE, null=True, blank=True, related_name='vat_periods')
    client_pp = models.ForeignKey(PersonnePhysique, on_delete=models.CASCADE, null=True, blank=True, related_name='vat_periods')
    
    annee = models.IntegerField(default=2025)
    periode = models.CharField(max_length=15, choices=PERIOD_CHOICES)
    deadline = models.DateField(_("Échéance"))
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='EMPTY')
    
    # CHAMPS DE DONNÉES FINANCIÈRES
    ca_total = models.DecimalField(_("Chiffre d'Affaires"), max_digits=12, decimal_places=2, default=0.00)
    solde = models.DecimalField(_("Solde (Case 71)"), max_digits=12, decimal_places=2, default=0.00)
    
    # LE CHAMP QUI MANQUAIT :
    commentaires = models.TextField(_("Commentaires"), blank=True, default="")
    
    class Meta:
        verbose_name = "Période TVA"
        verbose_name_plural = "Périodes TVA"
        ordering = ['deadline']
        unique_together = [('client_pm', 'annee', 'periode'), ('client_pp', 'annee', 'periode')]

    def __str__(self):
        return f"TVA {self.periode} {self.annee}"

    @property
    def is_late(self):
        if self.status in ['SENT', 'PAID']: return False
        return self.deadline < date.today()