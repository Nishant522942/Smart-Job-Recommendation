from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import CandidateProfile, RecruiterProfile, Job, JobApplication

User = get_user_model()

# Standardized location choices for candidate preferences, recruiter postings, and discovery filters
LOCATION_CHOICES = [
    ("", "-- Select Location --"),
    ("Remote", "Remote / Anywhere"),
    ("Bengaluru", "Bengaluru / Bangalore"),
    ("Noida", "Noida (Delhi NCR)"),
    ("Gurugram", "Gurugram / Gurgaon (Delhi NCR)"),
    ("Delhi NCR", "Delhi NCR (All)"),
    ("Greater Noida", "Greater Noida (Delhi NCR)"),
    ("Hyderabad", "Hyderabad"),
    ("Pune", "Pune"),
    ("Mumbai", "Mumbai / Navi Mumbai"),
    ("Chennai", "Chennai"),
    ("Kolkata", "Kolkata"),
    ("Ahmedabad", "Ahmedabad"),
    ("Jaipur", "Jaipur"),
    ("Chandigarh", "Chandigarh / Mohali"),
    ("Indore", "Indore"),
    ("Kochi", "Kochi / Cochin"),
    ("Coimbatore", "Coimbatore"),
    ("Thiruvananthapuram", "Thiruvananthapuram"),
    ("Other", "Other / Flexible"),
]


class CandidateRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email Address'}))
    skills = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python, SQL, Machine Learning, Git'}),
        help_text="Enter comma-separated technical skills"
    )
    preferred_role = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python Developer / ML Engineer'})
    )
    preferred_location = forms.CharField(
        required=False,
        widget=forms.Select(choices=LOCATION_CHOICES, attrs={'class': 'form-select'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'candidate'
        if commit:
            user.save()
            CandidateProfile.objects.create(
                user=user,
                skills=self.cleaned_data.get('skills', ''),
                preferred_role=self.cleaned_data.get('preferred_role', ''),
                preferred_location=self.cleaned_data.get('preferred_location', '')
            )
        return user


class RecruiterRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Company Email'}))
    company_name = forms.CharField(required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Organization / Company Name'}))
    designation = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. HR Manager, Lead Technical Recruiter'}))
    company_website = forms.URLField(required=False, widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://company.example.com'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'recruiter'
        if commit:
            user.save()
            RecruiterProfile.objects.create(
                user=user,
                company_name=self.cleaned_data.get('company_name', ''),
                designation=self.cleaned_data.get('designation', 'Hiring Manager'),
                company_website=self.cleaned_data.get('company_website', '')
            )
        return user


class CandidateProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = CandidateProfile
        fields = [
            'skills', 'education', 'experience_years', 'preferred_role',
            'preferred_location', 'expected_salary', 'bio', 'projects'
        ]
        widgets = {
            'skills': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Python, SQL, Machine Learning, Scikit-Learn, Git'}),
            'education': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. B.Tech in CSE (II Year)'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1', 'min': '0'}),
            'preferred_role': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Python Developer'}),
            'preferred_location': forms.Select(choices=LOCATION_CHOICES, attrs={'class': 'form-select'}),
            'expected_salary': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ₹6.0 - ₹9.0 LPA'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Short career summary or academic background...'}),
            'projects': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Notable projects and technical achievements...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            current_loc = getattr(self.instance, 'preferred_location', None)
            if current_loc and current_loc not in [c[0] for c in LOCATION_CHOICES]:
                updated_choices = list(LOCATION_CHOICES)
                updated_choices.insert(1, (current_loc, current_loc))
                self.fields['preferred_location'].widget.choices = updated_choices
        try:
            if self.instance and self.instance.user:
                self.fields['first_name'].initial = self.instance.user.first_name
                self.fields['last_name'].initial = self.instance.user.last_name
                self.fields['email'].initial = self.instance.user.email
        except Exception:
            pass

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit and profile.user:
            profile.user.first_name = self.cleaned_data.get('first_name', '')
            profile.user.last_name = self.cleaned_data.get('last_name', '')
            profile.user.email = self.cleaned_data.get('email', '')
            profile.user.save()
        return profile


class RecruiterProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=30, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = RecruiterProfile
        fields = ['company_name', 'designation', 'company_website', 'company_description']
        widgets = {
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'designation': forms.TextInput(attrs={'class': 'form-control'}),
            'company_website': forms.URLInput(attrs={'class': 'form-control'}),
            'company_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            current_loc = getattr(self.instance, 'preferred_location', None)
            if current_loc and current_loc not in [c[0] for c in LOCATION_CHOICES]:
                updated_choices = list(LOCATION_CHOICES)
                updated_choices.insert(1, (current_loc, current_loc))
                self.fields['preferred_location'].widget.choices = updated_choices
        try:
            if self.instance and self.instance.user:
                self.fields['first_name'].initial = self.instance.user.first_name
                self.fields['last_name'].initial = self.instance.user.last_name
                self.fields['email'].initial = self.instance.user.email
        except Exception:
            pass

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if commit and profile.user:
            profile.user.first_name = self.cleaned_data.get('first_name', '')
            profile.user.last_name = self.cleaned_data.get('last_name', '')
            profile.user.email = self.cleaned_data.get('email', '')
            profile.user.save()
        return profile


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'title', 'company', 'category', 'location', 'salary_range',
            'experience_required', 'employment_type', 'required_skills',
            'preferred_skills', 'description', 'is_active', 'application_deadline'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Junior Python Developer'}),
            'company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company Name'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Software Engineering, AI / ML'}),
            'location': forms.Select(choices=LOCATION_CHOICES, attrs={'class': 'form-select'}),
            'salary_range': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ₹5.0 - ₹8.0 LPA'}),
            'experience_required': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 0-2 years'}),
            'employment_type': forms.Select(attrs={'class': 'form-select'}),
            'required_skills': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Mandatory skills separated by commas'}),
            'preferred_skills': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional nice-to-have skills'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Detailed job description...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'application_deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            current_loc = getattr(self.instance, 'location', None)
            if current_loc and current_loc not in [c[0] for c in LOCATION_CHOICES]:
                updated_choices = list(LOCATION_CHOICES)
                updated_choices.insert(1, (current_loc, current_loc))
                self.fields['location'].widget.choices = updated_choices


class JobApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ['cover_letter']
        widgets = {
            'cover_letter': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Explain why your skills make you a strong fit for this opportunity...'
            })
        }


class ResumeUploadForm(forms.Form):
    resume_file = forms.FileField(
        required=True,
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
        help_text="PDF files only, maximum 5MB in size"
    )
