from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Song
from .policy import FELLOWSHIP_TEXT, LICENSE_TEXT
class AgreementForm(forms.Form):
    fellowship = forms.BooleanField(label=FELLOWSHIP_TEXT)
    licensing = forms.BooleanField(label=LICENSE_TEXT)

class JoinForm(UserCreationForm):
    hymn_guide_read = forms.BooleanField(label='I have read the Hymn Composition guide.')
    fellowship = forms.BooleanField(label=FELLOWSHIP_TEXT)
    licensing = forms.BooleanField(label=LICENSE_TEXT)
    email = forms.EmailField()
    interests = forms.MultipleChoiceField(choices=[('compose','Compose hymns and spiritual songs'),('comment','Offer comments and suggestions'),('review','Serve as an experienced reviewer')], widget=forms.CheckboxSelectMultiple)
    testimony = forms.CharField(widget=forms.Textarea, help_text='Share a little of your testimony of Christ.')
    experience = forms.CharField(widget=forms.Textarea, help_text='Tell us about your experience of writing, singing, or appreciating hymns and spiritual songs.')
    class Meta:
        model=User
        fields=['username','email','interests','testimony','experience','password1','password2','hymn_guide_read','fellowship','licensing']
class SongForm(forms.ModelForm):
    class Meta:
        model=Song
        fields=['title']
