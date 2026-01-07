from django.shortcuts import render, redirect
from django.conf import settings
from django.db import models
from .models import doctor, User
from django.http import HttpResponse
from django.http import JsonResponse
from datetime import date
import json

# Mumbai area coordinates for quick lookup
AREA_COORDINATES = {
    'andheri': [19.1136, 72.8697],
    'bandra': [19.0596, 72.8295],
    'borivali': [19.2307, 72.8567],
    'powai': [19.1176, 72.9060],
    'worli': [19.0179, 72.8346],
    'thane': [19.2183, 72.9781],
    'navi mumbai': [19.0330, 73.0297],
    'malad': [19.1871, 72.8482],
    'chembur': [19.0522, 72.9005],
    'ghatkopar': [19.0859, 72.9088],
    'juhu': [19.1075, 72.8263],
    'dadar': [19.0178, 72.8478],
    'goregaon': [19.1663, 72.8526],
    'kandivali': [19.2037, 72.8519],
    'kurla': [19.0726, 72.8845],
    'mumbai': [19.0760, 72.8777],  # Default Mumbai coordinates
}

def get_location_coordinates(address, city):
    """Get coordinates for a given address and city"""
    address = address.lower() if address else ''
    city = city.lower() if city else 'mumbai'
    
    # First check if the address contains any known area
    for area, coords in AREA_COORDINATES.items():
        if area in address:
            return coords
    
    # If no area found in address, check the city
    if city in AREA_COORDINATES:
        return AREA_COORDINATES[city]
    
    # Default to Mumbai central coordinates
    return AREA_COORDINATES['mumbai']

from django.contrib import messages
from django.contrib.auth.models import User , auth
from .models import patient , doctor , diseaseinfo , consultation ,rating_review
from chats.models import Chat,Feedback

# Create your views here.


#loading trained_model
import joblib as jb
import os
import warnings
from django.conf import settings

# Suppress sklearn version warnings
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")

# Get the base directory path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

try:
    # Load the trained models with proper error handling
    # Try to load the primary model (named `trained_model` in repo root) first
    model = None
    model_path = os.path.join(BASE_DIR, 'trained_model')
    if os.path.exists(model_path):
        try:
            model = jb.load(model_path)
            print(f"✅ Primary model loaded from: {model_path}")
        except Exception as e:
            print(f"⚠️ Failed to load primary model ({model_path}): {e}")

    # Auxiliary models not present, set to None
    nb = None
    svm = None
except Exception as e:
    print(f"❌ Error loading models: {e}")
    model = None
    nb = None
    svm = None





def home(request):

  if request.method == 'GET':

      if request.user.is_authenticated:
        return render(request,'homepage/index.html')

      else :
        return render(request,'homepage/index.html')


def about(request):
  if request.method == 'GET':
    return render(request, 'about.html')


def contact(request):
  if request.method == 'GET':
    return render(request, 'contact.html', {"contact_email": "aanchalbhatia4242@gmail.com"})


def find_doctors(request):
    """Find doctors in the user's area"""
    try:
        # Define Mumbai suburbs and city coordinates mapping
        mumbai_coordinates = {
            # Mumbai City
            'Mumbai': [19.0760, 72.8777],
            # Western Suburbs
            'Andheri': [19.1136, 72.8697],
            'Bandra': [19.0596, 72.8295],
            'Borivali': [19.2307, 72.8567],
            'Goregaon': [19.1663, 72.8526],
            'Juhu': [19.1075, 72.8263],
            'Kandivali': [19.2037, 72.8519],
            'Khar': [19.0695, 72.8318],
            'Malad': [19.1871, 72.8482],
            'Santacruz': [19.0850, 72.8367],
            'Vile Parle': [19.0969, 72.8497],
            'Versova': [19.1351, 72.8146],
            # Central Suburbs
            'Kurla': [19.0726, 72.8845],
            'Powai': [19.1176, 72.9060],
            'Ghatkopar': [19.0859, 72.9088],
            'Vikhroli': [19.1110, 72.9372],
            'Bhandup': [19.1511, 72.9372],
            'Mulund': [19.1765, 72.9571],
            # Eastern Suburbs
            'Chembur': [19.0522, 72.9005],
            'Govandi': [19.0583, 72.9129],
            'Mankhurd': [19.0453, 72.9342],
            # South Mumbai
            'Colaba': [18.9067, 72.8147],
            'Fort': [18.9345, 72.8352],
            'Malabar Hill': [18.9548, 72.7985],
            'Worli': [19.0179, 72.8346],
            'Parel': [18.9977, 72.8376],
            'Dadar': [19.0178, 72.8478],
            'Matunga': [19.0283, 72.8558],
            'Mahim': [19.0353, 72.8425],
            'Lower Parel': [18.9983, 72.8259],
            # Extended Mumbai Region
            'Thane': [19.2183, 72.9781],
            'Navi Mumbai': [19.0330, 73.0297],
            'Mira Road': [19.2809, 72.8464],
            'Bhayander': [19.3018, 72.8519],
            'Vasai': [19.3919, 72.8397],
            'Virar': [19.4558, 72.7995],
            'Kalyan': [19.2403, 73.1305],
            'Dombivli': [19.2094, 73.0941],
            # Other major cities
            'Delhi': [28.6139, 77.2090],
            'Bangalore': [12.9716, 77.5946],
            'Chennai': [13.0827, 80.2707],
            'Kolkata': [22.5726, 88.3639],
            'Hyderabad': [17.3850, 78.4867],
            'Pune': [18.5204, 73.8567],
            'Ahmedabad': [23.0225, 72.5714],
            'Jaipur': [26.9124, 75.7873],
            'Lucknow': [26.8467, 80.9462],
            'Indore': [22.7196, 75.8577],
            'Surat': [21.1702, 72.8311],
            'Bhopal': [23.2599, 77.4126],
            'Patna': [25.5941, 85.1376],
            'Vadodara': [22.3072, 73.1812]
        }

        # Get all doctors from database with their locations
        doctors = doctor.objects.all().select_related('user')

        # Convert to list of dicts for template
        doctors_list = []
        used_coords = {}  # Track used coordinates to add jitter for overlaps
        import random

        for doc in doctors:
            if hasattr(doc, 'user') and doc.user:
                city = getattr(doc, 'city', 'Mumbai')
                # Get coordinates based on address and city
                address = getattr(doc, 'address', '').lower()
                coordinates = None

                # First check if the address contains any specific area name
                for area, coords in mumbai_coordinates.items():
                    if area.lower() in address:
                        coordinates = coords
                        break

                # If no specific area found in address, use city coordinates
                if not coordinates:
                    coordinates = mumbai_coordinates.get(city, mumbai_coordinates['Mumbai'])

                # Add jitter if coordinates are already used to prevent marker overlap
                coord_key = (coordinates[0], coordinates[1])
                if coord_key in used_coords:
                    # Add small random offset (±~100 meters)
                    lat_offset = random.uniform(-0.001, 0.001)
                    lng_offset = random.uniform(-0.001, 0.001)
                    coordinates = [coordinates[0] + lat_offset, coordinates[1] + lng_offset]
                    used_coords[coord_key] += 1
                else:
                    used_coords[coord_key] = 1

                doctors_list.append({
                    'id': doc.id,
                    'name': f"{doc.user.first_name} {doc.user.last_name}".strip(),
                    'username': doc.user.username,
                    'specialization': getattr(doc, 'specialization', 'General Practitioner'),
                    'address': getattr(doc, 'address', ''),
                    'city': city,
                    'state': getattr(doc, 'state', 'Maharashtra'),
                    'lat': coordinates[0],  # Latitude
                    'lng': coordinates[1],  # Longitude
                    'rating': getattr(doc, 'rating', 4.0),
                    'fee': getattr(doc, 'fee', None),  # Add fee for popup display
                    'phone': getattr(doc, 'mobile_no', None)  # Add phone for call button
                })
        
        # Serialize doctors for safe JS insertion in template
        doctors_json = json.dumps(doctors_list)

        # Get unique specializations for the filter dropdown, with comprehensive defaults if none
        doctor_specialties = sorted(set(doc['specialization'] for doc in doctors_list if doc['specialization']))
        medical_specialties = doctor_specialties if doctor_specialties else [
            'General Practitioner', 'Cardiologist', 'Neurologist', 'Dermatologist', 'Orthopedist',
            'Urologist', 'ENT specialist', 'Gastroenterologist', 'Rheumatologist',
            'Allergist/Immunologist', 'Gynecologist', 'Endocrinologist', 'Pulmonologist',
            'Infectious Disease Specialist'
        ]

        return render(request, 'find_doctors.html', {"doctors": doctors_list, "doctors_json": doctors_json, "medical_specialties": medical_specialties})
    except Exception as e:
        print(f"Error in find_doctors: {e}")
        return render(request, 'find_doctors.html', {"doctors": [], "doctors_json": json.dumps([])})
def api_doctors_search(request):
    if request.method == 'GET':
        query = request.GET.get('q', '')
        city = request.GET.get('city', '')
        specialty = request.GET.get('specialty', '')
        lat = request.GET.get('lat')
        lng = request.GET.get('lng')
        
        doctors_query = doctor.objects.all().select_related('user')
        
        # Search by query term
        if query:
            doctors_query = doctors_query.filter(
                models.Q(name__icontains=query) |
                models.Q(specialization__icontains=query) |
                models.Q(address__icontains=query) |
                models.Q(city__icontains=query)
            )
        
        # Filter by city or area
        if city:
            doctors_query = doctors_query.filter(
                models.Q(city__icontains=city) |
                models.Q(address__icontains=city)
            )
        
        # Filter by specialty
        if specialty:
            doctors_query = doctors_query.filter(specialization__icontains=specialty)
            
        doctors_data = []
        for doc in doctors_query:
            # Get location coordinates based on address
            address = doc.address.lower() if doc.address else ''
            coordinates = get_location_coordinates(address, doc.city)
            
            doctors_data.append({
                'id': doc.id,
                'name': f"{doc.user.first_name} {doc.user.last_name}".strip() if doc.user else doc.name,
                'specialization': doc.specialization,
                'address': doc.address,
                'city': doc.city,
                'mobile_no': doc.mobile_no,
                'rating': doc.rating,
                'username': doc.user.username if doc.user else '',
                'lat': coordinates[0],
                'lng': coordinates[1]
            })
            
        return JsonResponse({'doctors': doctors_data})



   

       


def admin_ui(request):

    if request.method == 'GET':

      if request.user.is_authenticated:

        auser = request.user
        Feedbackobj = Feedback.objects.all()

        return render(request,'admin/admin_ui/admin_ui.html' , {"auser":auser,"Feedback":Feedbackobj})

      else :
        return redirect('home')



    if request.method == 'POST':

       return render(request,'patient/patient_ui/profile.html')





def patient_ui(request):

    if request.method == 'GET':

      if request.user.is_authenticated:

        patientusername = request.session['patientusername']
        puser = User.objects.get(username=patientusername)

        return render(request,'patient/patient_ui/profile.html' , {"puser":puser})

      else :
        return redirect('home')



    if request.method == 'POST':

       return render(request,'patient/patient_ui/profile.html')

       


def pviewprofile(request, patientusername):

    if request.method == 'GET':

          puser = User.objects.get(username=patientusername)

          return render(request,'patient/view_profile/view_profile.html', {"puser":puser})




DISEASELIST = ['Fungal infection','Allergy','GERD','Chronic cholestasis','Drug Reaction','Peptic ulcer diseae','AIDS','Diabetes ',
  'Gastroenteritis','Bronchial Asthma','Hypertension ','Migraine','Cervical spondylosis','Paralysis (brain hemorrhage)',
  'Jaundice','Malaria','Chicken pox','Dengue','Typhoid','hepatitis A', 'Hepatitis B', 'Hepatitis C', 'Hepatitis D',
  'Hepatitis E', 'Alcoholic hepatitis','Tuberculosis', 'Common Cold', 'Pneumonia', 'Dimorphic hemmorhoids(piles)',
  'Heart attack', 'Varicose veins','Hypothyroidism', 'Hyperthyroidism', 'Hypoglycemia', 'Osteoarthristis',
  'Arthritis', '(vertigo) Paroymsal  Positional Vertigo','Acne', 'Urinary tract infection', 'Psoriasis', 'Impetigo']

SYMPTOMSLIST = ['itching','skin_rash','nodal_skin_eruptions','continuous_sneezing','shivering','chills','joint_pain',
  'stomach_pain','acidity','ulcers_on_tongue','muscle_wasting','vomiting','burning_micturition','spotting_ urination',
  'fatigue','weight_gain','anxiety','cold_hands_and_feets','mood_swings','weight_loss','restlessness','lethargy',
  'patches_in_throat','irregular_sugar_level','cough','high_fever','sunken_eyes','breathlessness','sweating',
  'dehydration','indigestion','headache','yellowish_skin','dark_urine','nausea','loss_of_appetite','pain_behind_the_eyes',
  'back_pain','constipation','abdominal_pain','diarrhoea','mild_fever','yellow_urine',
  'yellowing_of_eyes','acute_liver_failure','fluid_overload','swelling_of_stomach',
  'swelled_lymph_nodes','malaise','blurred_and_distorted_vision','phlegm','throat_irritation',
  'redness_of_eyes','sinus_pressure','runny_nose','congestion','chest_pain','weakness_in_limbs',
  'fast_heart_rate','pain_during_bowel_movements','pain_in_anal_region','bloody_stool',
  'irritation_in_anus','neck_pain','dizziness','cramps','bruising','obesity','swollen_legs',
  'swollen_blood_vessels','puffy_face_and_eyes','enlarged_thyroid','brittle_nails',
  'swollen_extremeties','excessive_hunger','extra_marital_contacts','drying_and_tingling_lips',
  'slurred_speech','knee_pain','hip_joint_pain','muscle_weakness','stiff_neck','swelling_joints',
  'movement_stiffness','spinning_movements','loss_of_balance','unsteadiness',
  'weakness_of_one_body_side','loss_of_smell','bladder_discomfort','foul_smell_of urine',
  'continuous_feel_of_urine','passage_of_gases','internal_itching','toxic_look_(typhos)',
  'depression','irritability','muscle_pain','altered_sensorium','red_spots_over_body','belly_pain',
  'abnormal_menstruation','dischromic _patches','watering_from_eyes','increased_appetite','polyuria','family_history','mucoid_sputum',
  'rusty_sputum','lack_of_concentration','visual_disturbances','receiving_blood_transfusion',
  'receiving_unsterile_injections','coma','stomach_bleeding','distention_of_abdomen',
  'history_of_alcohol_consumption','fluid_overload','blood_in_sputum','prominent_veins_on_calf',
  'palpitations','painful_walking','pus_filled_pimples','blackheads','scurring','skin_peeling',
  'silver_like_dusting','small_dents_in_nails','inflammatory_nails','blister','red_sore_around_nose',
  'yellow_crust_ooze']

def checkdisease(request):

  alphabaticsymptomslist = sorted(SYMPTOMSLIST)

  


  if request.method == 'GET':
    
     return render(request,'patient/checkdisease/checkdisease.html', {"list2":alphabaticsymptomslist})




  elif request.method == 'POST':
       
      ## access you data by playing around with the request.POST object
      
      inputno = int(request.POST["noofsym"])
      print(inputno)
      if (inputno == 0 ) :
          return JsonResponse({'predicteddisease': "none",'confidencescore': 0 })
  
      else :

        psymptoms = []
        psymptoms = request.POST.getlist("symptoms[]")
       
        print(psymptoms)

      
        """      #main code start from here...
        """
      

      
        testingsymptoms = []
        #append zero in all coloumn fields...
        for x in range(0, len(SYMPTOMSLIST)):
          testingsymptoms.append(0)


        #update 1 where symptoms gets matched...
        for k in range(0, len(SYMPTOMSLIST)):

          for z in psymptoms:
              if (z == SYMPTOMSLIST[k]):
                  testingsymptoms[k] = 1


        inputtest = [testingsymptoms]
        print("Input symptoms vector:", inputtest)
        
        # Ensure at least one model is available
        if model is None and nb is None and svm is None:
            print("❌ No prediction models are available (model, nb, svm all None)")
            return JsonResponse({
                'error': 'No prediction models are available. Please check server logs and ensure model files are present.',
                'predicteddisease': 'Error',
                'confidencescore': 0
            })
        
        try:
            # Use ensemble prediction with all available models
            predictions = []
            confidence_scores = []

            # Primary model prediction
            if model is not None:
                try:
                    pred_main = model.predict(inputtest)
                    prob_main = model.predict_proba(inputtest)
                    # Normalize prediction to disease name if it's an index
                    pred_val = pred_main[0]
                    try:
                        # If model returns numeric labels (e.g., 0,1,2), map to DISEASELIST
                        if not isinstance(pred_val, str):
                            pred_name = DISEASELIST[int(pred_val)]
                        else:
                            # numeric strings ("0")
                            if pred_val.isdigit():
                                pred_name = DISEASELIST[int(pred_val)]
                            else:
                                pred_name = pred_val
                    except Exception:
                        pred_name = str(pred_val)
                    predictions.append(pred_name)
                    confidence_scores.append(prob_main.max() * 100)
                except Exception as main_error:
                    print(f"Main model error: {main_error}")

            # Naive Bayes model prediction
            if nb is not None:
                try:
                    pred_nb = nb.predict(inputtest)
                    prob_nb = nb.predict_proba(inputtest)
                    pred_val = pred_nb[0]
                    try:
                        if not isinstance(pred_val, str):
                            pred_name = DISEASELIST[int(pred_val)]
                        else:
                            if pred_val.isdigit():
                                pred_name = DISEASELIST[int(pred_val)]
                            else:
                                pred_name = pred_val
                    except Exception:
                        pred_name = str(pred_val)
                    predictions.append(pred_name)
                    confidence_scores.append(prob_nb.max() * 100)
                except Exception as nb_error:
                    print(f"NB model error: {nb_error}")

            # SVM model prediction
            if svm is not None:
                try:
                    pred_svm = svm.predict(inputtest)
                    pred_val = pred_svm[0]
                    try:
                        if not isinstance(pred_val, str):
                            pred_name = DISEASELIST[int(pred_val)]
                        else:
                            if pred_val.isdigit():
                                pred_name = DISEASELIST[int(pred_val)]
                            else:
                                pred_name = pred_val
                    except Exception:
                        pred_name = str(pred_val)
                    if hasattr(svm, 'predict_proba'):
                        prob_svm = svm.predict_proba(inputtest)
                        confidence_scores.append(prob_svm.max() * 100)
                    else:
                        # SVM might not have predict_proba, use decision_function
                        confidence_scores.append(85.0)  # Default confidence for SVM
                    predictions.append(pred_name)
                except Exception as svm_error:
                    print(f"SVM model error: {svm_error}")
            
            # Ensemble logic: Use majority voting or highest confidence
            if len(predictions) > 1:
                # Find most common prediction
                from collections import Counter
                prediction_counts = Counter(predictions)
                predicted_disease = prediction_counts.most_common(1)[0][0]

                # Use average confidence of models that predicted this disease
                relevant_confidences = [conf for pred, conf in zip(predictions, confidence_scores) if pred == predicted_disease]
                confidencescore = sum(relevant_confidences) / len(relevant_confidences)
            elif len(predictions) == 1:
                predicted_disease = predictions[0]
                confidencescore = confidence_scores[0]
            else:
                # No models worked
                predicted_disease = "Unable to predict - model compatibility issue"
                confidencescore = 0
            
            print(f"🔮 Predicted disease: {predicted_disease}")
            print(f"📊 Confidence score: {confidencescore:.1f}%")
            print(f"🤖 Models used: {len(predictions)} models")
            
            confidencescore = format(confidencescore, '.0f')
        
        except Exception as prediction_error:
            print(f"❌ Prediction error: {prediction_error}")
            return JsonResponse({
                'error': f'Prediction failed: {str(prediction_error)}',
                'predicteddisease': 'Error',
                'confidencescore': 0
            })
        

        #consult_doctor codes----------

        #   doctor_specialization = ["Rheumatologist","Cardiologist","ENT specialist","Orthopedist","Neurologist",
        #                             "Allergist/Immunologist","Urologist","Dermatologist","Gastroenterologist"]
        

        Rheumatologist = [  'Osteoarthristis','Arthritis']
       
        Cardiologist = [ 'Heart attack','Bronchial Asthma','Hypertension ']
       
        ENT_specialist = ['(vertigo) Paroymsal  Positional Vertigo','Hypothyroidism' ]

        Orthopedist = []

        Neurologist = ['Varicose veins','Paralysis (brain hemorrhage)','Migraine','Cervical spondylosis']

        Allergist_Immunologist = ['Allergy']

        Urologist = [ 'Urinary tract infection',
         'Dimorphic hemmorhoids(piles)']

        Dermatologist = [  'Acne','Chicken pox','Fungal infection','Psoriasis','Impetigo']

        Gastroenterologist = ['Peptic ulcer diseae', 'GERD','Chronic cholestasis','Drug Reaction','Gastroenteritis','Hepatitis E',
        'Alcoholic hepatitis','Jaundice','hepatitis A', 'Hepatitis B', 'Hepatitis C', 'Hepatitis D']
         
        # Add Gynecologist for women's health issues
        Gynecologist = ['abnormal menstruation', 'Abnormal menstruation', 'ABNORMAL MENSTRUATION']
        
        # Add Endocrinologist for hormonal issues
        Endocrinologist = ['Hyperthyroidism', 'Hypothyroidism', 'Diabetes ', 'Hypoglycemia']
        
        # Add General Practitioner for common conditions
        General_Practitioner = ['Common Cold', 'Fever', 'Body aches', 'Fatigue', 'Headache']
        
        # Add Pulmonologist for respiratory issues  
        Pulmonologist = ['Bronchial Asthma', 'Pneumonia', 'Tuberculosis']
        
        # Add Infectious Disease Specialist
        Infectious_Disease = ['Malaria', 'Dengue', 'Typhoid', 'AIDS', 'Chicken pox']
        
        # Determine the appropriate doctor
        consultdoctor = "General Practitioner"  # Default to GP instead of "other"
        
        if predicted_disease in Rheumatologist :
           consultdoctor = "Rheumatologist"
           
        elif predicted_disease in Cardiologist :
           consultdoctor = "Cardiologist"
           
        elif predicted_disease in ENT_specialist :
           consultdoctor = "ENT specialist"
     
        elif predicted_disease in Orthopedist :
           consultdoctor = "Orthopedist"
     
        elif predicted_disease in Neurologist :
           consultdoctor = "Neurologist"
     
        elif predicted_disease in Allergist_Immunologist :
           consultdoctor = "Allergist/Immunologist"
     
        elif predicted_disease in Urologist :
           consultdoctor = "Urologist"
     
        elif predicted_disease in Dermatologist :
           consultdoctor = "Dermatologist"
     
        elif predicted_disease in Gastroenterologist :
           consultdoctor = "Gastroenterologist"
           
        elif predicted_disease in Gynecologist :
           consultdoctor = "Gynecologist"
           
        elif predicted_disease in Endocrinologist :
           consultdoctor = "Endocrinologist"
           
        elif predicted_disease in Pulmonologist :
           consultdoctor = "Pulmonologist"
           
        elif predicted_disease in Infectious_Disease :
           consultdoctor = "Infectious Disease Specialist"
           
        elif predicted_disease in General_Practitioner :
           consultdoctor = "General Practitioner"


        request.session['doctortype'] = consultdoctor 

        # Save to database if user is authenticated
        try:
            if 'patientusername' in request.session:
                patientusername = request.session['patientusername']
                puser = User.objects.get(username=patientusername)
                patient_obj = puser.patient
                
                # Save prediction to database
                diseaseinfo_new = diseaseinfo(
                    patient=patient_obj,
                    diseasename=predicted_disease,
                    no_of_symp=inputno,
                    symptomsname=psymptoms,
                    confidence=confidencescore,
                    consultdoctor=consultdoctor
                )
                diseaseinfo_new.save()
                request.session['diseaseinfo_id'] = diseaseinfo_new.id
                print("✅ Disease record saved successfully")
            else:
                print("⚠️ User not logged in - prediction not saved to database")
        except Exception as db_error:
            print(f"❌ Database save error: {db_error}")
            # Continue execution even if database save fails

        return JsonResponse({
            'predicteddisease': predicted_disease,
            'confidencescore': confidencescore,
            'consultdoctor': consultdoctor,
            'message': 'Prediction completed successfully'
        })
   


   
    



   





def pconsultation_history(request):

    if request.method == 'GET':
      # Prefer session-stored patientusername; fallback to authenticated user
      if 'patientusername' in request.session:
          patientusername = request.session['patientusername']
          puser = User.objects.get(username=patientusername)
      else:
          if not request.user or not request.user.is_authenticated:
              # No user context - return empty list
              consultationnew = []
              return render(request,'patient/consultation_history/consultation_history.html',{"consultation":consultationnew})
          puser = request.user

      try:
          patient_obj = puser.patient
          consultationnew = consultation.objects.filter(patient=patient_obj)
      except Exception:
          consultationnew = []

      return render(request,'patient/consultation_history/consultation_history.html',{"consultation":consultationnew})


def dconsultation_history(request):

    if request.method == 'GET':
        # Prefer session-stored doctorusername; fallback to authenticated user
        try:
            if 'doctorusername' in request.session:
                doctorusername = request.session['doctorusername']
                duser = User.objects.get(username=doctorusername)
            else:
                if not request.user or not request.user.is_authenticated:
                    consultationnew = []
                    return render(request,'doctor/consultation_history/consultation_history.html',{"consultation":consultationnew})
                duser = request.user

            doctor_obj = duser.doctor
            consultationnew = consultation.objects.filter(doctor=doctor_obj)
        except User.DoesNotExist:
            consultationnew = []
        except Exception:
            consultationnew = []
            
        return render(request,'doctor/consultation_history/consultation_history.html',{"consultation":consultationnew})



def doctor_ui(request):

    if request.method == 'GET':

      doctorid = request.session['doctorusername']
      duser = User.objects.get(username=doctorid)

    
      return render(request,'doctor/doctor_ui/profile.html',{"duser":duser})



      


def dviewprofile(request, doctorusername):

    if request.method == 'GET':

         
         duser = User.objects.get(username=doctorusername)
         r = rating_review.objects.filter(doctor=duser.doctor)
       
         return render(request,'doctor/view_profile/view_profile.html', {"duser":duser, "rate":r} )








       
def  consult_a_doctor(request):


    if request.method == 'GET':

        doctortype = request.session.get('doctortype', 'General Practitioner')
        print(f"Filtering doctors by specialization: {doctortype}")

        # Filter doctors by specialization, fallback to all doctors if none match
        doctors = doctor.objects.filter(specialization__icontains=doctortype).select_related('user')
        if not doctors.exists():
            print(f"No doctors found for specialization '{doctortype}', showing all doctors")
            doctors = doctor.objects.all().select_related('user')

        # Convert to list of dicts for template with coordinates
        doctors_list = []
        used_coords = {}  # Track used coordinates to add jitter for overlaps
        import random

        for doc in doctors:
            if hasattr(doc, 'user') and doc.user:
                city = getattr(doc, 'city', 'Mumbai')
                # Get coordinates based on address and city
                address = getattr(doc, 'address', '').lower()
                coordinates = get_location_coordinates(address, city)

                # Add jitter if coordinates are already used to prevent marker overlap
                coord_key = (coordinates[0], coordinates[1])
                if coord_key in used_coords:
                    # Add small random offset (±~100 meters)
                    lat_offset = random.uniform(-0.001, 0.001)
                    lng_offset = random.uniform(-0.001, 0.001)
                    coordinates = [coordinates[0] + lat_offset, coordinates[1] + lng_offset]
                    used_coords[coord_key] += 1
                else:
                    used_coords[coord_key] = 1

                doctors_list.append({
                    'id': doc.id,
                    'name': f"{doc.user.first_name} {doc.user.last_name}".strip(),
                    'username': doc.user.username,
                    'specialization': getattr(doc, 'specialization', 'General Practitioner'),
                    'address': getattr(doc, 'address', ''),
                    'city': city,
                    'state': getattr(doc, 'state', 'Maharashtra'),
                    'lat': coordinates[0],  # Latitude
                    'lng': coordinates[1],  # Longitude
                    'rating': getattr(doc, 'rating', 4.0),
                    'fee': getattr(doc, 'fee', None),  # Add fee for popup display
                    'phone': getattr(doc, 'mobile_no', None)  # Add phone for call button
                })

        # Serialize doctors for safe JS insertion in template
        doctors_json = json.dumps(doctors_list)

        return render(request,'patient/consult_a_doctor/consult_a_doctor.html',{
            "dobj": doctors,
            "doctors_list": doctors_list,
            "doctors_json": doctors_json,
            "doctortype": doctortype
        })

   


def  make_consultation(request, doctorusername):
    # Accept both POST (form) and GET (map/book link) for convenience.
    if request.method in ('POST', 'GET'):
        try:
            # Prefer explicit session patientusername, fallback to authenticated user
            if 'patientusername' in request.session:
                patientusername = request.session['patientusername']
                puser = User.objects.get(username=patientusername)
            else:
                if not request.user or not request.user.is_authenticated:
                    # Can't proceed without a patient - redirect to signin
                    return redirect('signin')
                puser = request.user

            # Normalize patient object access
            try:
                patient_obj = puser.patient
            except Exception:
                # If user is a User object with no patient profile, try lookup
                patient_obj = User.objects.get(username=puser.username).patient

            duser = User.objects.get(username=doctorusername)
            doctor_obj = duser.doctor
            request.session['doctorusername'] = doctorusername

            # Try to get diseaseinfo from session; if missing, create a minimal placeholder
            diseaseinfo_obj = None
            diseaseinfo_id = request.session.get('diseaseinfo_id')
            if diseaseinfo_id:
                try:
                    diseaseinfo_obj = diseaseinfo.objects.get(id=diseaseinfo_id)
                except Exception:
                    diseaseinfo_obj = None

            if not diseaseinfo_obj:
                # create a minimal diseaseinfo record so consultation can be tracked
                try:
                    placeholder = diseaseinfo(
                        patient=patient_obj,
                        diseasename='Not specified',
                        no_of_symp=0,
                        symptomsname=[],
                        confidence=0,
                        consultdoctor='General Practitioner'
                    )
                    placeholder.save()
                    diseaseinfo_obj = placeholder
                    request.session['diseaseinfo_id'] = diseaseinfo_obj.id
                except Exception as e:
                    print(f"❌ Could not create placeholder diseaseinfo: {e}")
                    return redirect('home')

            consultation_date = date.today()
            status = "active"

            consultation_new = consultation(patient=patient_obj, doctor=doctor_obj, diseaseinfo=diseaseinfo_obj, consultation_date=consultation_date, status=status)
            consultation_new.save()

            request.session['consultation_id'] = consultation_new.id

            print("consultation record is saved sucessfully.............................")

            return redirect('consultationview', consultation_new.id)
        except Exception as e:
            print(f"❌ make_consultation error: {e}")
            return redirect('home')



def  consultationview(request,consultation_id):
   
    if request.method == 'GET':

   
      request.session['consultation_id'] = consultation_id
      consultation_obj = consultation.objects.get(id=consultation_id)

      return render(request,'consultation/consultation.html', {"consultation":consultation_obj })

   #  if request.method == 'POST':
   #    return render(request,'consultation/consultation.html' )





def rate_review(request,consultation_id):
   if request.method == "POST":
         
         consultation_obj = consultation.objects.get(id=consultation_id)
         patient = consultation_obj.patient
         doctor1 = consultation_obj.doctor
         rating = request.POST.get('rating')
         review = request.POST.get('review')

         rating_obj = rating_review(patient=patient,doctor=doctor1,rating=rating,review=review)
         rating_obj.save()

         rate = int(rating_obj.rating_is)
         doctor.objects.filter(pk=doctor1).update(rating=rate)
         

         return redirect('consultationview',consultation_id)





def close_consultation(request,consultation_id):
   if request.method == "POST":
         
         consultation.objects.filter(pk=consultation_id).update(status="closed")
         
         return redirect('home')






#-----------------------------chatting system ---------------------------------------------------


def post(request):
    if request.method == "POST":
        msg = request.POST.get('msgbox', None)

        consultation_id = request.session['consultation_id'] 
        consultation_obj = consultation.objects.get(id=consultation_id)

        c = Chat(consultation_id=consultation_obj,sender=request.user, message=msg)

        #msg = c.user.username+": "+msg

        if msg != '':            
            c.save()
            print("msg saved"+ msg )
            return JsonResponse({ 'msg': msg })
    else:
        return HttpResponse('Request must be POST.')



def chat_messages(request):
   if request.method == "GET":

         consultation_id = request.session['consultation_id'] 

         c = Chat.objects.filter(consultation_id=consultation_id)
         return render(request, 'consultation/chat_body.html', {'chat': c})


#-----------------------------chatting system ---------------------------------------------------


#-----------------------------Advanced Health AI API ---------------------------------------------------

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
import json
from .health_ai import health_ai
from .models import ChatConversation

@csrf_exempt
def api_health_chat(request):
    """Advanced AI-powered health chat endpoint with emergency detection"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message = data.get('message', '').strip()
            session_id = data.get('session_id', 'anonymous')
            
            if not message:
                return JsonResponse({
                    'error': 'Message cannot be empty',
                    'response': 'Please ask a health-related question.'
                })
            
            # Classify user intent using AI
            intent = health_ai.classify_intent(message)
            
            # Detect emergency situations
            is_emergency = health_ai.detect_emergency(message)
            
            # Generate intelligent response
            ai_response = health_ai.generate_health_response(message, intent)
            
            # Add medical disclaimer
            ai_response = health_ai.add_medical_disclaimer(ai_response)
            
            # Log conversation to database
            try:
                conversation = ChatConversation.objects.create(
                    session_id=session_id,
                    user_message=message,
                    bot_response=ai_response['response'],
                    intent_detected=intent,
                    is_emergency=is_emergency,
                    timestamp=timezone.now()
                )
                print(f"💾 Logged conversation ID: {conversation.id}")
            except Exception as db_error:
                print(f"❌ Database logging error: {db_error}")
            
            response_data = {
                'response': ai_response['response'],
                'intent': intent,
                'emergency': ai_response.get('emergency', False),
                'timestamp': timezone.now().isoformat(),
                'session_id': session_id
            }
            
            # Add emergency alert for frontend
            if ai_response.get('emergency', False):
                response_data['alert'] = {
                    'type': 'emergency',
                    'title': 'Medical Emergency Detected',
                    'message': 'Please seek immediate medical attention or call emergency services.'
                }
            
            return JsonResponse(response_data)
            
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data',
                'response': 'Please send a valid message.'
            }, status=400)
            
        except Exception as e:
            import traceback
            print(f"❌ Health chat API error: {e}")
            traceback.print_exc()

            # Minimal emergency detection (best-effort) without calling heavy services
            is_emergency = False
            message_for_emergency = data.get('message', '') if 'data' in locals() else ''
            try:
                # health_ai.detect_emergency is lightweight (regex based) in our code
                is_emergency = health_ai.detect_emergency(message_for_emergency)
            except Exception as emergency_err:
                print(f"Emergency detection fallback failed: {emergency_err}")
                is_emergency = False

            # Enhanced fallback response with better availability
            fallback_response = (
                "I'm still available to help you! Here's what I can do:\n\n"
                "🩺 **Symptom Help:**\n"
                "• Tell me your symptoms (e.g., 'I have a headache and fever')\n"
                "• I'll provide guidance and suggest when to see a doctor\n\n"
                "🏥 **Find Healthcare:**\n"
                "• Share your location (e.g., 'Bandra', 'Delhi', 'Bangalore')\n"
                "• I'll help you find nearby doctors, hospitals, and clinics\n\n"
                "🚨 **Emergencies:**\n"
                "• For immediate emergencies, call 112 (National Emergency)\n"
                "• For ambulance: 108 | Police: 100 | Fire: 101\n\n"
                "I'm designed to be helpful even when some services are temporarily unavailable!"
            )

            response_payload = {
                'response': fallback_response,
                'fallback': True,
                'emergency': is_emergency,
                'available': True,  # Indicate chatbot is still functional
                'capabilities': [
                    'Symptom analysis and guidance',
                    'Doctor and hospital recommendations',
                    'Health information and tips',
                    'Emergency assistance'
                ],
                'suggestions': [
                    'Describe your symptoms in detail',
                    'Ask for doctors in your city',
                    'Request general health advice'
                ],
                'timestamp': timezone.now().isoformat()
            }

            if is_emergency:
                response_payload['alert'] = {
                    'type': 'emergency',
                    'title': '🚨 Medical Emergency Detected',
                    'message': 'Please seek immediate medical attention or call emergency services (112).'
                }

            return JsonResponse(response_payload, status=200)  # Return 200 instead of 503 to show availability
    
    return JsonResponse({'error': 'Only POST requests allowed'}, status=405)


@csrf_exempt
def api_emergency_check(request):
    """Quick emergency detection endpoint"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message = data.get('message', '')
            
            is_emergency = health_ai.detect_emergency(message)
            
            return JsonResponse({
                'is_emergency': is_emergency,
                'message': '🚨 Emergency detected! Call 911 immediately!' if is_emergency else 'No emergency detected.',
                'timestamp': timezone.now().isoformat()
            })
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Only POST requests allowed'}, status=405)


@csrf_exempt
def api_doctor_search(request):
    """Enhanced doctor search with location and specialty filtering"""
    if request.method == 'GET':
        try:
            city = request.GET.get('city', '')
            specialty = request.GET.get('specialty', '')
            rating_min = request.GET.get('rating_min', 0)
            
            doctors_query = doctor.objects.all()
            
            if city:
                doctors_query = doctors_query.filter(address__icontains=city)
            if specialty:
                doctors_query = doctors_query.filter(specialization__icontains=specialty)
            if rating_min:
                doctors_query = doctors_query.filter(rating__gte=float(rating_min))
                
            # Sort by rating descending
            doctors_query = doctors_query.order_by('-rating')
            
            doctors_data = []
            for doc in doctors_query:
                doctors_data.append({
                    'name': doc.name,
                    'specialization': doc.specialization,
                    'address': doc.address,
                    'mobile_no': doc.mobile_no,
                    'rating': doc.rating,
                    'username': doc.user.username,
                    'available_now': True  # This would be dynamic in a real system
                })
                
            return JsonResponse({
                'doctors': doctors_data,
                'count': len(doctors_data),
                'search_params': {
                    'city': city,
                    'specialty': specialty,
                    'rating_min': rating_min
                }
            })
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Only GET requests allowed'}, status=405)


#-----------------------------Advanced Health AI API ---------------------------------------------------

