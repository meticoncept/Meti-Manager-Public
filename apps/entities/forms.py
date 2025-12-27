from django import forms
from .models import PersonnePhysique, PersonneMorale, Mandataire, Document

class TailwindFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            css_class = 'mt-1 block w-full rounded-lg border-slate-300 bg-white py-2.5 px-3 text-slate-900 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm'
            
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'h-5 w-5 text-indigo-600 focus:ring-indigo-500 border-gray-300 rounded cursor-pointer'
            elif isinstance(field.widget, forms.FileInput):
                field.widget.attrs['class'] = 'block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100 cursor-pointer'
            else:
                field.widget.attrs['class'] = css_class

class PersonnePhysiqueForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = PersonnePhysique
        fields = [
            'photo', 'nom', 'prenom', 'civilite', 'registre_national', 'copie_carte_identite',
            'date_naissance', 'email', 'telephone', 'rue', 'code_postal', 'ville', 'pays',
            'carte_identite_numero', 'carte_validite_debut', 'carte_validite_fin',
            'etat_civil', 'personnes_a_charge', 'numero_entreprise', 'numero_tva', 
            'is_client', 'is_prospect', 'is_fournisseur',
            'unite_etablissement', 'adresse_etablissement', 'representant_legal_nom', 'qualite_representant',
            'mission_dirigeant', 'regime_tva', 'date_debut_mission', 'date_debut_compta', 
            'periode_debut_tva', 'debut_impot_annee', 'date_cloture_premier_bilan',
            'forfait_prorata_annee', 'forfait_prorata_montant', 'forfait_prorata_factures',
            'forfait_pleine_annee', 'forfait_pleine_montant', 'forfait_pleine_factures', 'debut_facturation_mois',
            'article_10_actif', 'article_10_titre', 'article_10_contenu', 'dispositions_hors_article',
            # Ajout du champ manquant pour que le template ne plante pas
            'activites_nace', 'date_debut_activite'
        ]
        widgets = {
            'date_naissance': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut_activite': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'carte_validite_debut': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'carte_validite_fin': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut_mission': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut_compta': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_cloture_premier_bilan': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'photo': forms.FileInput(attrs={'class': 'hidden'}), 
            'article_10_contenu': forms.Textarea(attrs={'rows': 3}),
            'dispositions_hors_article': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # --- Injection des ID pour le JavaScript (sans casser le Mixin) ---
        self.fields['telephone'].widget.attrs.update({'id': 'phone_input', 'class': self.fields['telephone'].widget.attrs.get('class', '') + ' pl-12'})
        self.fields['numero_tva'].widget.attrs.update({'id': 'input_tva', 'class': self.fields['numero_tva'].widget.attrs.get('class', '') + ' uppercase', 'placeholder': 'BE0...'})
        self.fields['numero_entreprise'].widget.attrs.update({'id': 'input_bce', 'readonly': True, 'class': self.fields['numero_entreprise'].widget.attrs.get('class', '') + ' bg-gray-50 cursor-not-allowed'})
        if 'activites_nace' in self.fields:
            self.fields['activites_nace'].widget.attrs.update({'placeholder': 'Ex: 62010'})

class PersonneMoraleForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = PersonneMorale
        fields = [
            'denomination', 'forme_juridique', 'numero_entreprise', 'rue', 'code_postal', 'ville', 'pays',
            'statut_bce', 'date_debut_bce', 'nace_principal',
            'email', 'telephone', 'site_web', 'secteur_activite', 'numero_tva', 'date_constitution',
            'is_client', 'is_prospect', 'is_fournisseur',
            'unite_etablissement', 'adresse_etablissement', 'representant_legal_nom', 'qualite_representant',
            'mission_dirigeant', 'regime_tva', 'date_debut_mission', 'date_debut_compta', 
            'periode_debut_tva', 'debut_impot_annee', 'date_cloture_premier_bilan',
            'forfait_prorata_annee', 'forfait_prorata_montant', 'forfait_prorata_factures',
            'forfait_pleine_annee', 'forfait_pleine_montant', 'forfait_pleine_factures', 'debut_facturation_mois',
            'article_10_actif', 'article_10_titre', 'article_10_contenu', 'dispositions_hors_article'
        ]
        widgets = {
            'nace_principal': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Codes activités importés...'}),
            'date_debut_bce': forms.DateInput(attrs={'type': 'date'}),
            'statut_bce': forms.TextInput(attrs={'readonly': True, 'class': 'bg-gray-50 text-gray-600'}),
            'date_constitution': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut_mission': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut_compta': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_cloture_premier_bilan': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'article_10_contenu': forms.Textarea(attrs={'rows': 3}),
            'dispositions_hors_article': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # --- C'EST ICI QUE LA MAGIE OPÈRE ---
        # On donne des ID précis aux champs pour que le JS puisse les trouver et les remplir
        self.fields['telephone'].widget.attrs.update({'id': 'phone_input'})
        self.fields['numero_tva'].widget.attrs.update({'id': 'input_tva'})
        self.fields['numero_entreprise'].widget.attrs.update({'id': 'input_bce'})
        
        # Nouveaux champs BCE
        if 'statut_bce' in self.fields:
            self.fields['statut_bce'].widget.attrs.update({'id': 'id_statut_bce'})
        if 'nace_principal' in self.fields:
            self.fields['nace_principal'].widget.attrs.update({'id': 'id_nace_principal'})
        if 'date_debut_bce' in self.fields:
            self.fields['date_debut_bce'].widget.attrs.update({'id': 'id_date_debut_bce'})

class DocumentForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Document
        fields = ['nom', 'categorie', 'fichier']

class MandataireForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Mandataire
        fields = [
            'photo', 'prenom', 'nom', 'registre_national', 'date_naissance',
            'rue', 'code_postal', 'ville', 'pays',
            'carte_identite_numero', 'carte_validite_debut', 'carte_validite_fin',
            'copie_carte_identite',
            'fonction', 'date_debut', 'date_fin', 'is_signataire'
        ]
        widgets = {
            'date_naissance': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_debut': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'date_fin': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'carte_validite_debut': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'carte_validite_fin': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'photo': forms.FileInput(attrs={'class': 'hidden'}), 
        }