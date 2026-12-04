from django import forms
from django.contrib.auth.models import User
from .models import UserProfile, Group, Activity
from .validation import validate_dataset
from .library import fill_texts, read_tables

import pandas as pd
import uuid
from pathlib import Path

class LoginForm(forms.Form):
    username = forms.CharField(max_length=100)
    password = forms.CharField(widget=forms.PasswordInput)
    
    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')
        
        if not username or not password:
            raise forms.ValidationError("Both fields are required.")
        return cleaned_data

class RegistrationForm(forms.ModelForm):
    CHOICES = {
       "1": "student",
       "2": "teacher"
    }
    
    username = forms.CharField(
        max_length=150,
        error_messages={
            'required': '',
            'max_length': '',
            'invalid': ''
        }
    )
    role = forms.ChoiceField(widget=forms.RadioSelect, choices=CHOICES)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    
    class Meta:
       model = User
       fields = ['email', 'username']

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        username = cleaned_data.get('username')
        role = cleaned_data.get('role')
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        if not email or not username or not role or not password or not confirm_password:
            raise forms.ValidationError("All fields are required.")
        return cleaned_data

class CreateClass(forms.Form):
    class_name = forms.CharField(max_length=100)
    share_link = forms.CharField(max_length=256, widget=forms.TextInput(attrs={'readonly': 'readonly'}))
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.group_id = None
        if len(args) > 0 and 'group_id' in args[0].keys():
            self.group_id = args[0]['group_id']
            self.fields["class_name"].initial = Group.objects.get(id=self.group_id).name
            self.fields["share_link"].initial = Group.objects.get(id=self.group_id).share_link
            self.fields["class_name"].required = False
            self.fields["share_link"].required = False

            args[0]._mutable = True
            args[0]['class_name'] = self.fields["class_name"].initial
            args[0]['share_link'] = self.fields["share_link"].initial
            args[0]._mutable = False

            self.fields['share_link'].widget.attrs['readonly'] = True
        else:
            generated_id = uuid.uuid1().hex
            self.fields['share_link'].initial = generated_id

    def clean(self):
        cleaned_data = super().clean()
        class_name = cleaned_data.get('class_name')
        share_link = cleaned_data.get('share_link')

        if self.group_id is not None:
           class_name = self.fields["class_name"].initial
           share_link = self.fields["share_link"].initial
           cleaned_data['share_link'] = share_link
           cleaned_data['class_name'] = share_link
        else:
           self.group_id = ""

        if not class_name or class_name == "" or self.group_id is None:
            raise forms.ValidationError("A class name is required")

        return cleaned_data

class JoinClass(forms.Form):
    share_link = forms.CharField(max_length=256)
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.group_id = None
        if len(args) > 0 and 'group_id' in args[0].keys():
            self.group_id = args[0]['group_id']
            self.fields["share_link"].initial = Group.objects.get(id=self.group_id).share_link
            self.fields["share_link"].required = False

            args[0]._mutable = True
            args[0]['share_link'] = self.fields["share_link"].initial
            args[0]._mutable = False

            self.fields['share_link'].widget.attrs['readonly'] = True

    def clean(self):
        cleaned_data = super().clean()
        share_link = cleaned_data.get('share_link')
        if self.group_id is not None:
           share_link = self.fields["share_link"].initial
           cleaned_data['share_link'] = share_link
        else:
           self.group_id = ""

        if not share_link or share_link == "" or self.group_id is None:
            raise forms.ValidationError("A class name is required")
        return cleaned_data

class GetActivityForm(forms.Form):
   name = forms.CharField(max_length=256)
   description = forms.CharField()
   text = forms.CharField()

   phases = forms.FileField()
   criteria = forms.FileField()
   interaction = forms.FileField()
   logic = forms.FileField()

   def __init__(self, *args, **kwargs):
       super().__init__(*args, **kwargs)

       self.activity_id = None
       if len(args) > 0 and 'activity_id' in args[0].keys():
          try:
              self.activity_id = args[0]['activity_id']
              self.fields["name"].initial = Activity.objects.get(id=self.activity_id).name
              self.fields["description"].initial = Activity.objects.get(id=self.activity_id).description
              self.fields["text"].initial = Activity.objects.get(id=self.activity_id).text

              args[0]._mutable = True
              args[0]['name'] = self.fields["name"].initial
              args[0]['description'] = self.fields["description"].initial
              args[0]['text'] = self.fields["text"].initial
              args[0]._mutable = False
          except:
              pass

   def clean(self):
       cleaned_data = super().clean()
       name = cleaned_data.get('name')
       description = cleaned_data.get('description')
       text = cleaned_data.get('text')
       
       if not name or not description or not text:
           raise forms.ValidationError("All fields are required.")
       return cleaned_data

class PostActivityForm(forms.Form):
   name = forms.CharField(max_length=256)
   description = forms.CharField()
   text = forms.CharField()

   phases = forms.FileField(widget=forms.ClearableFileInput(attrs={'accept': '.xls,.xlsx'}))
   criteria = forms.FileField(widget=forms.ClearableFileInput(attrs={'accept': '.xls,.xlsx'}))
   interaction = forms.FileField(widget=forms.ClearableFileInput(attrs={'accept': '.xls,.xlsx'}))
   logic = forms.FileField(widget=forms.ClearableFileInput(attrs={'accept': '.xls,.xlsx'}))

   def clean(self):
       cleaned_data = super().clean()
       required_files = ['phases', 'criteria', 'interaction', 'logic']

       name = cleaned_data.get('name')
       description = cleaned_data.get('description')
       text = cleaned_data.get('text')

       allowed_exts = ['.xls', '.xlsx']

       if not name or not description or not text:
           raise forms.ValidationError("All fields are required.")

       for field in required_files:
           file = cleaned_data.get(field)
           if not file:
               raise forms.ValidationError("No parsable file provided.")
           if Path(file.name).suffix.lower() not in allowed_exts:
               raise forms.ValidationError(f"All uploaded files must be Excel files (.xls, .xlsx).")

       tables = {}
       for field in required_files:
           try:
               tables[field] = pd.read_excel(cleaned_data[field])
           except Exception:
               raise forms.ValidationError(f"{field}: the file cannot be readed as Excel.")
           cleaned_data[field].seek(0)  # the view reads the file again to save it

       errors, self.warnings = validate_dataset(tables)
       for field, message in errors:
           self.add_error(field, message)

       return cleaned_data

class LibraryActivityForm(forms.Form):
   name = forms.CharField(label="Titolo attività", max_length=256)
   description = forms.CharField(label="Descrizione")

   def __init__(self, *args, item_files, **kwargs):
       super().__init__(*args, **kwargs)
       self.item_files = item_files
       for i, phase in read_tables(item_files)["phases"].iterrows():
           self.fields[f"text_{i}"] = forms.CharField(
               label=f"Fase {phase['Fase']} - {phase['Nome']}",
               help_text=phase["Obiettivo"],
               required=(i == 0),
               max_length=32000,  # Excel cells hold at most 32767 characters
               widget=forms.Textarea(attrs={"rows": 5}),
           )

   def clean(self):
       cleaned_data = super().clean()
       if not self.errors:
           self.texts = [value for field, value in cleaned_data.items() if field.startswith("text_")]
           self.dataset = fill_texts(self.item_files, self.texts)
           errors, _ = validate_dataset(read_tables(self.dataset))
           for file, message in errors:
               self.add_error(None, f"{file}: {message}")
       return cleaned_data

class GenerateLessonForm(forms.Form):
   name = forms.CharField(label="Titolo attività", max_length=256)
   goal = forms.CharField(label="Obiettivo della lezione (con età degli studenti)", widget=forms.Textarea(attrs={"rows": 2}))
   framework = forms.CharField(label="Framework pedagogico: come funziona, i passi, cosa deve e non deve fare il tutor", widget=forms.Textarea(attrs={"rows": 8}))
   material = forms.CharField(label="Materiale (il testo della lezione)", widget=forms.Textarea(attrs={"rows": 8}))
   levels = forms.IntegerField(label="Numero di livelli di valutazione", min_value=1, max_value=5, initial=3)