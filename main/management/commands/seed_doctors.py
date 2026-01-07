from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import doctor
from datetime import date

class Command(BaseCommand):
    help = 'Seeds the database with sample doctors'

    def handle(self, *args, **options):
        # Sample doctors data
        doctors_data = [
            {
                'username': 'dr_sharma_cardio', 'email': 'sharma@predicare.com', 'password': 'doctor123',
                'name': 'Rajesh Sharma', 'specialization': 'Cardiologist', 
                'address': 'Apollo Hospital, Mumbai, Maharashtra',
                'mobile_no': '+91-9876543210', 'rating': 5,
                'qualification': 'MD, DM Cardiology', 'registration_no': 'MH12345',
                'State_Medical_Council': 'Maharashtra Medical Council'
            },
            {
                'username': 'dr_patel_neuro', 'email': 'patel@predicare.com', 'password': 'doctor123',
                'name': 'Priya Patel', 'specialization': 'Neurologist', 
                'address': 'Kokilaben Hospital, Mumbai, Maharashtra',
                'mobile_no': '+91-9876543211', 'rating': 4,
                'qualification': 'MD, DM Neurology', 'registration_no': 'MH12346',
                'State_Medical_Council': 'Maharashtra Medical Council'
            },
            {
                'username': 'dr_kumar_derma', 'email': 'kumar@predicare.com', 'password': 'doctor123',
                'name': 'Suresh Kumar', 'specialization': 'Dermatologist', 
                'address': 'Fortis Hospital, Delhi, Delhi',
                'mobile_no': '+91-9876543212', 'rating': 4,
                'qualification': 'MD Dermatology', 'registration_no': 'DL12345',
                'State_Medical_Council': 'Delhi Medical Council'
            },
            {
                'username': 'dr_singh_ortho', 'email': 'singh@predicare.com', 'password': 'doctor123',
                'name': 'Manpreet Singh', 'specialization': 'Orthopedist', 
                'address': 'AIIMS, Delhi, Delhi',
                'mobile_no': '+91-9876543213', 'rating': 5,
                'qualification': 'MS Orthopedics', 'registration_no': 'DL12346',
                'State_Medical_Council': 'Delhi Medical Council'
            },
            {
                'username': 'dr_reddy_uro', 'email': 'reddy@predicare.com', 'password': 'doctor123',
                'name': 'Lakshmi Reddy', 'specialization': 'Urologist', 
                'address': 'Apollo Hospital, Bangalore, Karnataka',
                'mobile_no': '+91-9876543214', 'rating': 4,
                'qualification': 'MS, MCh Urology', 'registration_no': 'KA12345',
                'State_Medical_Council': 'Karnataka Medical Council'
            },
            {
                'username': 'dr_iyer_ent', 'email': 'iyer@predicare.com', 'password': 'doctor123',
                'name': 'Sunita Iyer', 'specialization': 'ENT specialist', 
                'address': 'Manipal Hospital, Bangalore, Karnataka',
                'mobile_no': '+91-9876543215', 'rating': 4,
                'qualification': 'MS ENT', 'registration_no': 'KA12346',
                'State_Medical_Council': 'Karnataka Medical Council'
            },
            {
                'username': 'dr_mehta_gastro', 'email': 'mehta@predicare.com', 'password': 'doctor123',
                'name': 'Ashwin Mehta', 'specialization': 'Gastroenterologist', 
                'address': 'Apollo Hospital, Chennai, Tamil Nadu',
                'mobile_no': '+91-9876543216', 'rating': 5,
                'qualification': 'MD, DM Gastro', 'registration_no': 'TN12345',
                'State_Medical_Council': 'Tamil Nadu Medical Council'
            },
            {
                'username': 'dr_gupta_rheum', 'email': 'gupta@predicare.com', 'password': 'doctor123',
                'name': 'Vikram Gupta', 'specialization': 'Rheumatologist', 
                'address': 'Fortis Hospital, Chennai, Tamil Nadu',
                'mobile_no': '+91-9876543217', 'rating': 4,
                'qualification': 'MD, DM Rheumatology', 'registration_no': 'TN12346',
                'State_Medical_Council': 'Tamil Nadu Medical Council'
            },
            {
                'username': 'dr_joshi_allergy', 'email': 'joshi@predicare.com', 'password': 'doctor123',
                'name': 'Neha Joshi', 'specialization': 'Allergist/Immunologist', 
                'address': 'Ruby Hall Clinic, Pune, Maharashtra',
                'mobile_no': '+91-9876543218', 'rating': 4,
                'qualification': 'MD, DM Immunology', 'registration_no': 'MH12347',
                'State_Medical_Council': 'Maharashtra Medical Council'
            },
            {
                'username': 'dr_nair_cardio', 'email': 'nair@predicare.com', 'password': 'doctor123',
                'name': 'Arun Nair', 'specialization': 'Cardiologist', 
                'address': 'AMRI Hospital, Kolkata, West Bengal',
                'mobile_no': '+91-9876543219', 'rating': 5,
                'qualification': 'MD, DM Cardiology', 'registration_no': 'WB12345',
                'State_Medical_Council': 'West Bengal Medical Council'
            }
        ]

        created_count = 0
        for doc_data in doctors_data:
            # Check if user already exists
            if User.objects.filter(username=doc_data['username']).exists():
                self.stdout.write(f"Doctor {doc_data['name']} already exists, skipping...")
                continue
                
            # Create user
            user = User.objects.create_user(
                username=doc_data['username'],
                email=doc_data['email'],
                password=doc_data['password']
            )
            
            # Create doctor
            doc = doctor.objects.create(
                user=user,
                name=doc_data['name'],
                dob=date(1980, 1, 1),  # Default DOB
                address=doc_data['address'],
                mobile_no=doc_data['mobile_no'],
                gender='Male',  # Default gender
                registration_no=doc_data['registration_no'],
                year_of_registration=date(2010, 1, 1),  # Default registration date
                qualification=doc_data['qualification'],
                State_Medical_Council=doc_data['State_Medical_Council'],
                specialization=doc_data['specialization'],
                rating=doc_data['rating']
            )
            
            created_count += 1
            self.stdout.write(f"Created doctor: Dr. {doc_data['name']} ({doc_data['specialization']})")

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} doctors!')
        )