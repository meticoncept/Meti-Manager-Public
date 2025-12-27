from django import forms
from .models import PersonneMorale, PersonnePhysique, Mandataire, Document, Ubo

# --- MIXIN POUR LE STYLE (Design Pro) ---
class TailwindFormMixin:
    """Applique le style standard à tous les champs automatiquement"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            # Style par défaut
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = "block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm"
            
            # Cas spécifiques
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = "h-4 w-4 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded"

# =============================================================================
# 1. FORMULAIRE PERSONNE MORALE (Sociétés)
# =============================================================================
class PersonneMoraleForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = PersonneMorale
        fields = '__all__'
        widgets = {
            # --- CHAMPS INTELLIGENTS ---
            'numero_tva': forms.TextInput(attrs={
                'id': 'input-tva',  # Cible pour le JS de validation
                'placeholder': 'BE0...',
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm uppercase'
            }),
            'numero_entreprise': forms.TextInput(attrs={
                'id': 'input-bce',  # Sera rempli automatiquement
                'readonly': 'readonly',
                'class': 'block w-full rounded-md border-gray-300 bg-gray-50 text-gray-500 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm cursor-not-allowed'
            }),
            'telephone': forms.TextInput(attrs={
                'id': 'phone',      # Cible pour le drapeau pays
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm pl-12'
            }),
            
            # --- DATES (Débloque le calendrier) ---
            'date_constitution': forms.DateInput(attrs={'type': 'date'}),
            'date_debut_activite': forms.DateInput(attrs={'type': 'date'}),
            'date_debut_mission': forms.DateInput(attrs={'type': 'date'}),
            'date_debut_compta': forms.DateInput(attrs={'type': 'date'}),
            'date_cloture_premier_bilan': forms.DateInput(attrs={'type': 'date'}),
            
            # --- AUTRES ---
            'rue': forms.TextInput(attrs={'id': 'id_rue'}), # Pour auto-remplissage
            'code_postal': forms.TextInput(attrs={'id': 'id_code_postal'}),
            'ville': forms.TextInput(attrs={'id': 'id_ville'}),
        }

# =============================================================================
# 2. FORMULAIRE PERSONNE PHYSIQUE (Indépendants)
# =============================================================================
class PersonnePhysiqueForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = PersonnePhysique
        fields = '__all__'
        widgets = {
            # --- CHAMPS INTELLIGENTS ---
            'numero_tva': forms.TextInput(attrs={
                'id': 'input-tva',
                'placeholder': 'BE0...',
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm uppercase'
            }),
            'numero_entreprise': forms.TextInput(attrs={ # BCE (souvent égal au NN pour PP, mais on garde la logique)
                'id': 'input-bce',
                'readonly': 'readonly',
                'class': 'block w-full rounded-md border-gray-300 bg-gray-50 text-gray-500 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm cursor-not-allowed'
            }),
            'telephone': forms.TextInput(attrs={
                'id': 'phone',
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm pl-12'
            }),

            # --- CHAMPS QUI ÉTAIENT BLOQUÉS (CORRIGÉS ICI) ---
            'activites_nace': forms.TextInput(attrs={
                'placeholder': 'Ex: 62010 - Programmation',
                'class': 'block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'
            }),
            'date_debut_activite': forms.DateInput(attrs={'type': 'date'}), # Affiche le calendrier
            
            # --- IDENTITÉ & DATES ---
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
            'carte_validite_debut': forms.DateInput(attrs={'type': 'date'}),
            'carte_validite_fin': forms.DateInput(attrs={'type': 'date'}),
            
            # --- MISSION ---
            'date_debut_mission': forms.DateInput(attrs={'type': 'date'}),
            'date_debut_compta': forms.DateInput(attrs={'type': 'date'}),
            'date_cloture_premier_bilan': forms.DateInput(attrs={'type': 'date'}),
        }

# =============================================================================
# 3. AUTRES FORMULAIRES (Mandataires, Docs...)
# =============================================================================

class MandataireForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Mandataire
        fields = '__all__'
        exclude = ['societe'] # La société est liée via la vue
        widgets = {
            'date_debut': forms.DateInput(attrs={'type': 'date'}),
            'date_fin': forms.DateInput(attrs={'type': 'date'}),
            'date_naissance': forms.DateInput(attrs={'type': 'date'}),
            'copie_carte_identite': forms.FileInput(attrs={'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100'}),
        }

class DocumentForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Document
        fields = ['categorie', 'nom', 'fichier', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'fichier': forms.FileInput(attrs={'class': 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100'}),
        }