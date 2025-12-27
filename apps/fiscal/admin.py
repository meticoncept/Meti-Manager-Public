from django.contrib import admin
from .models import FiscalYear, VatPeriod

@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    # On utilise une fonction personnalisée 'get_total_verses' au lieu du champ manquant
    list_display = ('__str__', 'annee', 'status', 'get_total_verses')
    list_filter = ('annee', 'status')
    search_fields = ('client_pm__denomination', 'client_pp__nom', 'client_pp__prenom')
    
    fieldsets = (
        ('Dossier', {
            'fields': ('client_pm', 'client_pp', 'annee', 'status')
        }),
        ('Versements Anticipés (VA)', {
            'fields': (
                ('va1_date', 'va1_montant', 'va1_paye'),
                ('va2_date', 'va2_montant', 'va2_paye'),
                ('va3_date', 'va3_montant', 'va3_paye'),
                ('va4_date', 'va4_montant', 'va4_paye'),
            )
        }),
    )

    @admin.display(description="Total Versé")
    def get_total_verses(self, obj):
        """Calcule la somme des 4 VA pour l'affichage"""
        return sum([
            obj.va1_montant or 0,
            obj.va2_montant or 0,
            obj.va3_montant or 0,
            obj.va4_montant or 0
        ])

@admin.register(VatPeriod)
class VatPeriodAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'deadline', 'status', 'solde', 'is_late')
    list_filter = ('annee', 'status', 'periode')
    list_editable = ('status', 'solde')
    search_fields = ('client_pm__denomination', 'client_pp__nom')