from django.db import models
from django.contrib.auth.models import User

from datetime import date

# Create your models here.


#user = models.OneToOneField(settings.AUTH_USER_MODEL)

class patient(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    
    is_patient = models.BooleanField(default=True)
    is_doctor = models.BooleanField(default=False)

    name = models.CharField(max_length = 50)
    dob = models.DateField()
    address = models.CharField(max_length = 100)
    mobile_no = models.CharField(max_length = 15)
    gender = models.CharField(max_length = 10)

    
    @property
    def age(self):
        today = date.today()
        db = self.dob
        age = today.year - db.year
        if today.month < db.month or today.month == db.month and today.day < db.day:
            age -= 1
        return age 



class doctor(models.Model):

    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    
    is_patient = models.BooleanField(default=False)
    is_doctor = models.BooleanField(default=True)

    name = models.CharField(max_length = 50)
    dob = models.DateField()
    address = models.CharField(max_length = 100)
    mobile_no = models.CharField(max_length = 15)
    gender = models.CharField(max_length = 10)

    registration_no = models.CharField(max_length = 20)
    year_of_registration = models.DateField()
    qualification = models.CharField(max_length = 20)
    State_Medical_Council = models.CharField(max_length = 30)

    specialization = models.CharField(max_length = 30)

    rating = models.IntegerField(default=0)





class diseaseinfo(models.Model):

    patient = models.ForeignKey(patient , null=True, on_delete=models.SET_NULL)

    diseasename = models.CharField(max_length = 200)
    no_of_symp = models.IntegerField()
    symptomsname = models.JSONField()
    confidence = models.DecimalField(max_digits=5, decimal_places=2)
    consultdoctor = models.CharField(max_length = 200)



class consultation(models.Model):

    patient = models.ForeignKey(patient ,null=True, on_delete=models.SET_NULL)
    doctor = models.ForeignKey(doctor ,null=True, on_delete=models.SET_NULL)
    diseaseinfo = models.OneToOneField(diseaseinfo, null=True, on_delete=models.SET_NULL)
    consultation_date = models.DateField()
    status = models.CharField(max_length = 20)





class rating_review(models.Model):

    patient = models.ForeignKey(patient ,null=True, on_delete=models.SET_NULL)
    doctor = models.ForeignKey(doctor ,null=True, on_delete=models.SET_NULL)
    
    rating = models.IntegerField(default=0)
    review = models.TextField( blank=True ) 


    @property
    def rating_is(self):
        new_rating = 0
        rating_obj = rating_review.objects.filter(doctor=self.doctor)
        for i in rating_obj:
            new_rating += i.rating
       
        new_rating = new_rating/len(rating_obj)
        new_rating = int(new_rating)
        
        return new_rating


# Advanced Chatbot Models
class ChatDoctor(models.Model):
    """Extended doctor model for chatbot with location and timing data"""
    name = models.CharField(max_length=200)
    specialty = models.CharField(max_length=200)
    phone = models.CharField(max_length=50, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    opening_hours = models.JSONField(blank=True, null=True)  # Store opening hours
    clinic_url = models.URLField(blank=True, null=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    experience_years = models.IntegerField(default=0)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    languages = models.CharField(max_length=200, default="English, Hindi")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['specialty', 'city']),
            models.Index(fields=['city']),
        ]
    
    def __str__(self):
        return f"Dr. {self.name} - {self.specialty} ({self.city})"


class ChatConversation(models.Model):
    """Log all chatbot conversations for analytics and improvement"""
    session_id = models.CharField(max_length=100)  # Browser session or user ID
    user_message = models.TextField()
    bot_response = models.TextField()
    intent_detected = models.CharField(max_length=50, blank=True, null=True)
    is_emergency = models.BooleanField(default=False)
    response_time_ms = models.IntegerField(blank=True, null=True)
    user_ip = models.GenericIPAddressField(blank=True, null=True)
    user_city = models.CharField(max_length=100, blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    # User information for personalization
    user_name = models.CharField(max_length=100, blank=True, null=True)
    user_age = models.IntegerField(blank=True, null=True)
    user_gender = models.CharField(max_length=20, blank=True, null=True, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say')
    ])

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Chat {self.session_id[:8]} - {self.intent_detected or 'general'}"


class HealthKnowledgeBase(models.Model):
    """Store curated health information for quick responses"""
    condition_name = models.CharField(max_length=200, unique=True)
    symptoms = models.TextField(help_text="Common symptoms, comma-separated")
    immediate_care = models.TextField(help_text="Immediate relief tips")
    prevention = models.TextField(help_text="Prevention advice")
    when_to_see_doctor = models.TextField(help_text="Red flags and when to seek help")
    specialist_type = models.CharField(max_length=200, help_text="Type of specialist to consult")
    is_emergency = models.BooleanField(default=False)
    keywords = models.TextField(help_text="Keywords for matching, comma-separated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Health Knowledge Entry"
        verbose_name_plural = "Health Knowledge Base"
    
    def __str__(self):
        return self.condition_name


class EmergencyKeyword(models.Model):
    """Store emergency keywords for red-flag detection"""
    keyword = models.CharField(max_length=200, unique=True)
    emergency_level = models.CharField(max_length=20, choices=[
        ('high', 'High - Call 112 immediately'),
        ('medium', 'Medium - Seek urgent care'),
        ('low', 'Low - Schedule doctor visit')
    ])
    response_message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.keyword} ({self.emergency_level})"


class ChatbotAnalytics(models.Model):
    """Store chatbot performance analytics"""
    date = models.DateField()
    total_conversations = models.IntegerField(default=0)
    emergency_detected = models.IntegerField(default=0)
    doctor_searches = models.IntegerField(default=0)
    symptom_queries = models.IntegerField(default=0)
    avg_response_time_ms = models.IntegerField(default=0)
    unique_users = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['date']
        verbose_name = "Chatbot Analytics"
        verbose_name_plural = "Chatbot Analytics"
    
    def __str__(self):
        return f"Analytics for {self.date}"
