# Advanced Health AI Assistant Backend
import re
import json
import random
from datetime import datetime
from django.conf import settings
try:
    from .models import ChatConversation
except Exception:
    # Allow importing this module without Django settings configured (tests, linters)
    ChatConversation = None

# Optional: use requests to query OpenStreetMap Nominatim for free location lookups.
# This is optional and will be used only when `requests` is installed and network is available.
try:
    import requests
    _HAS_REQUESTS = True
except Exception:
    _HAS_REQUESTS = False


def _nominatim_search(query):
    """Return first Nominatim result for query or None."""
    if not _HAS_REQUESTS:
        return None
    try:
        url = 'https://nominatim.openstreetmap.org/search'
        # Try original query, then try with country hint (India) as fallback
        for q in (query, f"{query}, India"):
            try:
                resp = requests.get(url, params={'q': q, 'format': 'json', 'limit': 1}, headers={'User-Agent': 'disease-predictor/1.0'})
                if resp.status_code == 200:
                    j = resp.json()
                    if j:
                        return j[0]
            except Exception:
                continue
    except Exception as e:
        print(f"Nominatim search error: {e}")
    return None


def _overpass_nearby(lat, lon, radius=10000, limit=8):
    """Query Overpass API for nearby hospitals/clinics. Returns list of dicts."""
    if not _HAS_REQUESTS:
        return []
    try:
        overpass_url = 'https://overpass-api.de/api/interpreter'
        # search for hospitals, clinics, healthcare within radius
        query = f"[out:json][timeout:25];(node[\"amenity\"=\"hospital\"](around:{radius},{lat},{lon});way[\"amenity\"=\"hospital\"](around:{radius},{lat},{lon});node[\"amenity\"=\"clinic\"](around:{radius},{lat},{lon});way[\"amenity\"=\"clinic\"](around:{radius},{lat},{lon});node[\"healthcare\"](around:{radius},{lat},{lon});way[\"healthcare\"](around:{radius},{lat},{lon}););out center {limit};"
        resp = requests.post(overpass_url, data={'data': query}, headers={'User-Agent': 'disease-predictor/1.0'})
        if resp.status_code == 200:
            data = resp.json()
            results = []
            for el in data.get('elements', []):
                tags = el.get('tags', {})
                name = tags.get('name') or tags.get('operator') or tags.get('official_name')
                if not name:
                    # skip unnamed elements
                    continue
                kind = tags.get('amenity') or tags.get('healthcare') or 'clinic'
                # address assembly
                addr = []
                for k in ('addr:street', 'addr:suburb', 'addr:city', 'addr:state'):
                    if tags.get(k):
                        addr.append(tags.get(k))
                results.append({'name': name, 'type': kind, 'address': ', '.join(addr)})
            # dedupe by name
            seen = set(); uniq = []
            for r in results:
                if r['name'] not in seen:
                    seen.add(r['name']); uniq.append(r)
            return uniq[:limit]
    except Exception as e:
        print(f"Overpass query error: {e}")
    return []

class HealthAI:
    def __init__(self):
        self.emergency_keywords = [
            'chest pain', 'heart attack', 'can\'t breathe', 'choking', 'unconscious',
            'severe bleeding', 'poisoning', 'overdose', 'suicide', 'stroke',
            'allergic reaction', 'anaphylaxis', 'seizure', 'head injury'
        ]

        self.symptom_keywords = [
            'fever', 'headache', 'cough', 'sore throat', 'nausea', 'vomiting',
            'diarrhea', 'stomach pain', 'back pain', 'joint pain', 'fatigue',
            'dizziness', 'rash', 'itching', 'shortness of breath', 'cold', 'flu',
            'pain', 'swelling', 'bleeding', 'infection', 'inflammation', 'weakness',
            'numbness', 'tingling', 'burning', 'stiffness', 'cramping', 'spasms',
            'runny nose', 'congestion', 'sneezing', 'chills', 'body ache', 'muscle pain'
        ]

        # Disease prediction database
        self.disease_database = {
            'fever': {
                'symptoms': ['fever', 'headache', 'fatigue', 'body ache', 'chills'],
                'possible_diseases': [
                    {'name': 'Viral Infection', 'confidence': 0.80, 'specialist': 'General Physician'},
                    {'name': 'Bacterial Infection', 'confidence': 0.75, 'specialist': 'General Physician'},
                    {'name': 'Malaria', 'confidence': 0.70, 'specialist': 'Infectious Disease Specialist'},
                    {'name': 'Dengue', 'confidence': 0.65, 'specialist': 'Infectious Disease Specialist'}
                ],
                'description': 'Elevated body temperature indicating the body is fighting an infection.'
            },
            'cough': {
                'symptoms': ['cough', 'sore throat', 'runny nose', 'fever', 'fatigue'],
                'possible_diseases': [
                    {'name': 'Common Cold', 'confidence': 0.85, 'specialist': 'General Physician'},
                    {'name': 'Bronchitis', 'confidence': 0.75, 'specialist': 'Pulmonologist'},
                    {'name': 'Pneumonia', 'confidence': 0.70, 'specialist': 'Pulmonologist'},
                    {'name': 'Asthma', 'confidence': 0.65, 'specialist': 'Pulmonologist'}
                ],
                'description': 'A reflex action to clear the airways of irritants, mucus, or foreign particles.'
            },
            'headache': {
                'symptoms': ['headache', 'nausea', 'dizziness', 'sensitivity to light'],
                'possible_diseases': [
                    {'name': 'Tension Headache', 'confidence': 0.80, 'specialist': 'Neurologist'},
                    {'name': 'Migraine', 'confidence': 0.75, 'specialist': 'Neurologist'},
                    {'name': 'Cluster Headache', 'confidence': 0.70, 'specialist': 'Neurologist'},
                    {'name': 'Sinusitis', 'confidence': 0.60, 'specialist': 'ENT Specialist'}
                ],
                'description': 'Pain in the head or neck region, often caused by tension, migraine, or other conditions.'
            },
            'stomach pain': {
                'symptoms': ['stomach pain', 'nausea', 'vomiting', 'diarrhea', 'gas'],
                'possible_diseases': [
                    {'name': 'Gastritis', 'confidence': 0.80, 'specialist': 'Gastroenterologist'},
                    {'name': 'Food Poisoning', 'confidence': 0.75, 'specialist': 'General Physician'},
                    {'name': 'Irritable Bowel Syndrome', 'confidence': 0.70, 'specialist': 'Gastroenterologist'},
                    {'name': 'Appendicitis', 'confidence': 0.65, 'specialist': 'General Surgeon'}
                ],
                'description': 'Discomfort or pain in the abdominal area, often related to digestive issues.'
            },
            'joint pain': {
                'symptoms': ['joint pain', 'swelling', 'stiffness', 'inflammation'],
                'possible_diseases': [
                    {'name': 'Arthritis', 'confidence': 0.85, 'specialist': 'Rheumatologist'},
                    {'name': 'Osteoarthritis', 'confidence': 0.80, 'specialist': 'Orthopedic Surgeon'},
                    {'name': 'Rheumatoid Arthritis', 'confidence': 0.75, 'specialist': 'Rheumatologist'},
                    {'name': 'Gout', 'confidence': 0.70, 'specialist': 'Rheumatologist'}
                ],
                'description': 'Pain, stiffness, or swelling in one or more joints, affecting mobility.'
            },
            'skin rash': {
                'symptoms': ['rash', 'itching', 'redness', 'swelling', 'burning'],
                'possible_diseases': [
                    {'name': 'Allergic Reaction', 'confidence': 0.80, 'specialist': 'Dermatologist'},
                    {'name': 'Eczema', 'confidence': 0.75, 'specialist': 'Dermatologist'},
                    {'name': 'Psoriasis', 'confidence': 0.70, 'specialist': 'Dermatologist'},
                    {'name': 'Fungal Infection', 'confidence': 0.65, 'specialist': 'Dermatologist'}
                ],
                'description': 'Changes in skin appearance, often causing itching, redness, or irritation.'
            },
            'fatigue': {
                'symptoms': ['fatigue', 'weakness', 'tiredness', 'lack of energy'],
                'possible_diseases': [
                    {'name': 'Anemia', 'confidence': 0.75, 'specialist': 'Hematologist'},
                    {'name': 'Thyroid Disorder', 'confidence': 0.70, 'specialist': 'Endocrinologist'},
                    {'name': 'Chronic Fatigue Syndrome', 'confidence': 0.65, 'specialist': 'Internal Medicine'},
                    {'name': 'Depression', 'confidence': 0.60, 'specialist': 'Psychiatrist'}
                ],
                'description': "Extreme tiredness or lack of energy that doesn't improve with rest."
            },
            'shortness of breath': {
                'symptoms': ['shortness of breath', 'difficulty breathing', 'chest tightness'],
                'possible_diseases': [
                    {'name': 'Asthma', 'confidence': 0.80, 'specialist': 'Pulmonologist'},
                    {'name': 'Chronic Obstructive Pulmonary Disease', 'confidence': 0.75, 'specialist': 'Pulmonologist'},
                    {'name': 'Heart Failure', 'confidence': 0.70, 'specialist': 'Cardiologist'},
                    {'name': 'Anxiety', 'confidence': 0.60, 'specialist': 'Psychiatrist'}
                ],
                'description': 'Difficulty breathing or feeling like you cannot get enough air.'
            }
        }

        self.doctor_keywords = [
            'find doctor', 'doctor near me', 'appointment', 'specialist',
            'cardiologist', 'dermatologist', 'pediatrician', 'gynecologist',
            'orthopedist', 'neurologist', 'psychiatrist', 'dentist', 'gp', 'general practitioner'
        ]

        # Location keywords for Indian cities
        self.location_keywords = [
            'mumbai', 'delhi', 'bangalore', 'chennai', 'kolkata', 'pune', 'ahmedabad',
            'hyderabad', 'surat', 'jaipur', 'lucknow', 'kanpur', 'nagpur', 'indore',
            'thane', 'bhopal', 'visakhapatnam', 'pimpri-chinchwad', 'patna', 'vadodara',
            'ghaziabad', 'ludhiana', 'agra', 'nashik', 'faridabad', 'meerut', 'rajkot',
            'kalyan-dombivli', 'vasai-virar', 'varanasi', 'srinagar', 'aurangabad',
            'dhanbad', 'amritsar', 'navi mumbai', 'allahabad', 'howrah', 'ranchi',
            'jabalpur', 'gwalior', 'coimbatore', 'vijayawada', 'jodhpur', 'madurai',
            'raipur', 'kota', 'guwahati', 'chandigarh', 'solapur', 'hubli-dharwad',
            'bareilly', 'moradabad', 'mysore', 'gurgaon', 'aligarh', 'jalandhar',
            'tiruchirappalli', 'bhubaneswar', 'salem', 'warangal', 'guntur', 'bhiwandi',
            'saharanpur', 'gorakhpur', 'bikaner', 'amravati', 'noida', 'jamshedpur',
            'bhilai', 'cuttack', 'firozabad', 'kochi', 'bhavnagar', 'dehradun',
            'durgapur', 'asansol', 'nanded', 'kolhapur', 'ajmer', 'akola', 'gulbarga',
            'jamnagar', 'ujjain', 'loni', 'siliguri', 'jhansi', 'ulhasnagar', 'nellore',
            'jalgaon', 'kalyan', 'bhilwara', 'ambala', 'ratlam', 'bidar', 'muzaffarnagar',
            'malegaon', 'bathinda', 'rae bareli', 'haridwar', 'karnal', 'agra', 'bandra',
            'andheri', 'borivali', 'dadar', 'goregaon', 'juhu', 'kandivali', 'malad',
            'mulund', 'powai', 'sakinaka', 'vile parle', 'worli', 'lower parel'
        ]

    def get_user_info(self, session_id):
        """Get user information for a session"""
        try:
            # Get the latest conversation for this session
            latest_conversation = ChatConversation.objects.filter(
                session_id=session_id
            ).order_by('-timestamp').first()

            if latest_conversation:
                return {
                    'name': latest_conversation.user_name,
                    'age': latest_conversation.user_age,
                    'gender': latest_conversation.user_gender,
                    'complete': all([
                        latest_conversation.user_name,
                        latest_conversation.user_age,
                        latest_conversation.user_gender
                    ])
                }
        except Exception as e:
            print(f"Error getting user info: {e}")

        return {
            'name': None,
            'age': None,
            'gender': None,
            'complete': False
        }

    def save_user_info(self, session_id, info_type, value):
        """Save user information to the latest conversation"""
        try:
            # Get the latest conversation for this session
            latest_conversation = ChatConversation.objects.filter(
                session_id=session_id
            ).order_by('-timestamp').first()

            if latest_conversation:
                if info_type == 'name':
                    latest_conversation.user_name = value
                elif info_type == 'age':
                    try:
                        latest_conversation.user_age = int(value)
                    except ValueError:
                        return False
                elif info_type == 'gender':
                    if value.lower() in ['male', 'female', 'other', 'prefer not to say']:
                        latest_conversation.user_gender = value.lower()
                    else:
                        return False

                latest_conversation.save()
                return True
        except Exception as e:
            print(f"Error saving user info: {e}")

        return False

    def classify_intent(self, message):
        """Classify user intent using pattern matching"""
        message_lower = message.lower()
        
        # Emergency detection
        for keyword in self.emergency_keywords:
            if keyword in message_lower:
                return 'emergency'
        
        # Doctor search detection
        for keyword in self.doctor_keywords:
            if keyword in message_lower:
                return 'find_doctor'
        
        # Symptom discussion detection
        for keyword in self.symptom_keywords:
            if keyword in message_lower:
                return 'symptoms'
        
        # General health questions
        health_patterns = ['health', 'medical', 'medicine', 'treatment', 'cure', 'diagnosis', 'tips', 'advice', 'wellness', 'healthy living', 'lifestyle']
        for pattern in health_patterns:
            if pattern in message_lower:
                return 'health_info'

        # General questions (non-health)
        general_patterns = ['what', 'how', 'when', 'where', 'why', 'who', 'tell me', 'explain', 'weather', 'time', 'joke', 'hello', 'hi', 'bye', 'thank']
        for pattern in general_patterns:
            if pattern in message_lower and not any(hp in message_lower for hp in health_patterns + self.symptom_keywords + self.doctor_keywords):
                return 'general'

        return 'general'

    def detect_emergency(self, message):
        """Detect emergency situations"""
        message_lower = message.lower()
        emergency_phrases = [
            'emergency', 'urgent', 'call 911', 'ambulance', 'hospital now',
            'severe pain', 'difficulty breathing', 'chest pain', 'heart attack'
        ]
        
        for phrase in emergency_phrases:
            if phrase in message_lower:
                return True
        
        for keyword in self.emergency_keywords:
            if keyword in message_lower:
                return True
                
        return False

    def generate_health_response(self, message, intent, session_id=None):
        """Generate contextual health responses using rule-based AI with robust error handling"""
        
        try:
            # Get user info for personalization with error handling
            user_info = None
            if session_id:
                try:
                    user_info = self.get_user_info(session_id)
                except Exception as user_info_err:
                    print(f"Warning: Could not get user info: {user_info_err}")
                    user_info = {'name': None, 'age': None, 'gender': None, 'complete': False}

            if intent == 'emergency':
                response = "🚨 EMERGENCY DETECTED 🚨\n\nIf this is a medical emergency, please:\n"
                response += "• Call 112 (National Emergency Number) immediately\n"
                response += "• For ambulance: 108\n"
                response += "• Go to the nearest emergency room\n\n"
                response += "For specific emergencies:\n"
                response += "• Poison control: Contact local poison control center\n"
                response += "• Mental health crisis: 9152987821 (KIRAN Helpline)\n\n"
                response += "I'm an AI assistant and cannot provide emergency medical care."

                # Add personalization if available
                if user_info and user_info.get('name'):
                    response += f"\n\n{user_info['name']}, please seek immediate medical attention."

                return {
                    'response': response,
                    'emergency': True,
                    'disclaimer': True,
                    'user_info': user_info,
                    'available': True
                }

            elif intent == 'symptoms':
                symptoms = self._extract_symptoms(message)
                response = self._generate_symptom_response(symptoms, message, user_info)

                # Check if we need to collect user info
                if not user_info or not user_info['complete']:
                    response['needs_user_info'] = True
                    response['user_info'] = user_info

                return response

            elif intent == 'find_doctor':
                return self._generate_doctor_search_response(message, user_info)

            elif intent == 'health_info':
                return self._generate_health_info_response(message, user_info)

            elif intent == 'general':
                return self._generate_general_response(message, user_info)

            else:
                # More conversational general response with personalization
                if user_info and user_info['name']:
                    conversational_responses = [
                        f"Hello {user_info['name']}! I'm here to help with your health questions. Whether you have symptoms you'd like to discuss, need to find a doctor, or want general health advice, I'm here to assist. What can I help you with today?",
                        f"Hi {user_info['name']}! I'm your health assistant. I can provide information about symptoms, help you find doctors in your area, or answer general health questions. What's on your mind?",
                        f"Welcome back {user_info['name']}! I'm designed to help with health-related concerns. I can discuss symptoms, suggest home care tips, help locate healthcare providers, or provide general wellness information. How can I assist you?",
                        f"Good day {user_info['name']}! I'm an AI health assistant ready to help. Whether it's understanding symptoms, finding medical professionals, or learning about healthy living, I'm here to provide helpful information. What would you like to explore?"
                    ]
                else:
                    conversational_responses = [
                        "Hello! I'm here to help with your health questions. Whether you have symptoms you'd like to discuss, need to find a doctor, or want general health advice, I'm here to assist. What can I help you with today?",
                        "Hi there! I'm your health assistant. I can provide information about symptoms, help you find doctors in your area, or answer general health questions. What's on your mind?",
                        "Welcome! I'm designed to help with health-related concerns. I can discuss symptoms, suggest home care tips, help locate healthcare providers, or provide general wellness information. How can I assist you?",
                        "Good day! I'm an AI health assistant ready to help. Whether it's understanding symptoms, finding medical professionals, or learning about healthy living, I'm here to provide helpful information. What would you like to explore?"
                    ]

                response = {
                    'response': random.choice(conversational_responses),
                    'emergency': False,
                    'disclaimer': True,
                    'user_info': user_info
                }

                # Check if we need to collect user info
                if not user_info or not user_info['complete']:
                    response['needs_user_info'] = True

                return response

        except Exception as e:
            print(f"Error in generate_health_response: {e}")
            # Fallback response when all else fails
            return {
                'response': "I'm having some technical difficulties, but I'm still here to help! Please try rephrasing your question or ask about symptoms, finding doctors, or health advice.",
                'emergency': False,
                'disclaimer': True,
                'available': True,
                'fallback': True
            }

    def _extract_symptoms(self, message):
        """Extract symptoms from user message"""
        found_symptoms = []
        message_lower = message.lower()
        
        for symptom in self.symptom_keywords:
            if symptom in message_lower:
                found_symptoms.append(symptom)
        
        return found_symptoms

    def _generate_symptom_response(self, symptoms, message="", user_info=None):
        """Generate conversational response for symptom-related queries"""
        if not symptoms:
            # Check for "I have" patterns and extract symptoms from natural language
            message_lower = message.lower()
            if re.search(r'i have|i\'m having|i feel|my .* hurts|hurting|ache|paining', message_lower):
                symptoms = self._extract_symptoms_from_description(message)
                if symptoms:
                    return self._generate_detailed_symptom_response(symptoms, message, user_info)

            # More conversational fallback for unclear symptoms with personalization
            if user_info and user_info['name']:
                conversational_responses = [
                    f"I'd be happy to help with your symptoms, {user_info['name']}! Could you tell me more about what's bothering you? For example, 'I have a persistent cough' or 'I'm experiencing stomach pain'.",
                    f"I want to help you understand your symptoms better, {user_info['name']}. Can you describe them in more detail? Like 'I have a headache and feel nauseous' or 'My joints are aching'.",
                    f"Understanding your symptoms is important for providing good advice, {user_info['name']}. Please share more details - for instance, 'I have a sore throat and fever' or 'I'm feeling unusually tired'.",
                    f"Let's work together to understand what's going on, {user_info['name']}. Could you describe your symptoms more specifically? Such as 'I have chest pain' or 'I'm having trouble breathing'."
                ]
            else:
                conversational_responses = [
                    "I'd be happy to help with your symptoms! Could you tell me more about what's bothering you? For example, 'I have a persistent cough' or 'I'm experiencing stomach pain'.",
                    "I want to help you understand your symptoms better. Can you describe them in more detail? Like 'I have a headache and feel nauseous' or 'My joints are aching'.",
                    "Understanding your symptoms is important for providing good advice. Please share more details - for instance, 'I have a sore throat and fever' or 'I'm feeling unusually tired'.",
                    "Let's work together to understand what's going on. Could you describe your symptoms more specifically? Such as 'I have chest pain' or 'I'm having trouble breathing'."
                ]

            response = {
                'response': random.choice(conversational_responses),
                'emergency': False,
                'disclaimer': True,
                'user_info': user_info
            }

            # Check if we need to collect user info
            if not user_info or not user_info['complete']:
                response['needs_user_info'] = True

            return response

        return self._generate_detailed_symptom_response(symptoms, message, user_info)

    def _extract_symptoms_from_description(self, message):
        """Extract symptoms from natural language descriptions"""
        message_lower = message.lower()
        found_symptoms = []

        # Direct symptom mentions
        for symptom in self.symptom_keywords:
            if symptom in message_lower:
                found_symptoms.append(symptom)

        # Pattern-based extraction
        patterns = {
            'cough': r'cough| coughing',
            'fever': r'fever|temperature|hot',
            'headache': r'headache|head ache|head hurts',
            'nausea': r'nausea|nauseous|queasy|sick to stomach',
            'fatigue': r'tired|fatigue|exhausted|weak',
            'pain': r'pain|hurts|aching|sore',
            'dizziness': r'dizzy|dizziness|lightheaded',
            'rash': r'rash|red skin|skin irritation',
            'cough': r'cough|coughing',
            'sore throat': r'sore throat|throat hurts',
            'runny nose': r'runny nose|sneezing',
            'stomach pain': r'stomach pain|belly ache|abdominal pain',
            'back pain': r'back pain|back hurts',
            'joint pain': r'joint pain|arthritis|aching joints',
            'shortness of breath': r'short of breath|breathing difficulty|can\'t breathe',
            'itching': r'itching|itchy',
            'swelling': r'swelling|swollen',
            'bleeding': r'bleeding|blood',
            'vomiting': r'vomiting|throwing up',
            'diarrhea': r'diarrhea|loose stools'
        }

        for symptom, pattern in patterns.items():
            if re.search(pattern, message_lower) and symptom not in found_symptoms:
                found_symptoms.append(symptom)

        return found_symptoms

    def _generate_detailed_symptom_response(self, symptoms, original_message="", user_info=None):
        """Generate detailed, conversational symptom response"""
        if not symptoms:
            return {
                'response': "I couldn't identify specific symptoms in your message. Could you please describe them more clearly? For example: 'I have a persistent cough and feel tired'.",
                'emergency': False,
                'disclaimer': True
            }

        # Personalized greeting
        greetings = ["I understand you're experiencing", "It sounds like you're dealing with", "I hear you're having"]
        greeting = random.choice(greetings)

        response = f"{greeting} {' and '.join(symptoms[:3])}. Let me provide some helpful information:\n\n"

        # Comprehensive symptom advice
        symptom_database = {
            'cough': {
                'description': "A cough can be caused by many things - from a simple cold to allergies or other conditions.",
                'home_care': [
                    "Stay hydrated with warm fluids like tea or broth",
                    "Use a humidifier to keep air moist",
                    "Try honey (for adults) or lozenges for throat soothing",
                    "Rest your voice and avoid irritants like smoke",
                    "Elevate your head while sleeping to reduce throat irritation"
                ],
                'when_to_see_doctor': "If cough lasts more than 3 weeks, produces blood, or is accompanied by high fever, chest pain, or difficulty breathing",
                'prevention': "Wash hands frequently, avoid sick people, and maintain good hygiene"
            },
            'fever': {
                'description': "Fever is your body's natural response to infection and usually isn't dangerous by itself.",
                'home_care': [
                    "Rest and conserve your energy",
                    "Drink plenty of fluids to prevent dehydration",
                    "Dress lightly and keep room temperature comfortable",
                    "Take acetaminophen (Tylenol) or ibuprofen if needed for comfort",
                    "Monitor your temperature regularly"
                ],
                'when_to_see_doctor': "If temperature exceeds 103°F (39.4°C), lasts more than 3 days, or if you have severe headache, confusion, or difficulty breathing",
                'prevention': "Practice good hygiene, get vaccinated, and maintain a healthy lifestyle"
            },
            'headache': {
                'description': "Headaches can range from mild tension headaches to severe migraines.",
                'home_care': [
                    "Rest in a quiet, dark room",
                    "Apply a cold or warm compress to your forehead",
                    "Practice relaxation techniques like deep breathing",
                    "Stay hydrated and maintain regular meals",
                    "Try gentle neck and shoulder stretches"
                ],
                'when_to_see_doctor': "If headaches are sudden and severe, worsen over time, or are accompanied by neurological symptoms like confusion, seizures, or vision changes",
                'prevention': "Maintain regular sleep patterns, manage stress, and stay hydrated"
            },
            'nausea': {
                'description': "Nausea can be caused by many factors including infection, medication, or digestive issues.",
                'home_care': [
                    "Eat small, frequent meals throughout the day",
                    "Stay hydrated with clear fluids like water or electrolyte drinks",
                    "Avoid strong odors and fatty or spicy foods",
                    "Try ginger tea or ginger ale",
                    "Rest and avoid sudden movements"
                ],
                'when_to_see_doctor': "If nausea prevents you from keeping fluids down, is accompanied by severe abdominal pain, or persists for more than 2-3 days",
                'prevention': "Eat bland foods, avoid triggers, and manage stress"
            },
            'fatigue': {
                'description': "Feeling tired can be normal after exertion, but chronic fatigue may indicate other issues.",
                'home_care': [
                    "Ensure you're getting 7-9 hours of quality sleep",
                    "Maintain a consistent sleep schedule",
                    "Stay physically active with moderate exercise",
                    "Eat a balanced diet rich in nutrients",
                    "Practice stress management techniques"
                ],
                'when_to_see_doctor': "If fatigue is severe, persistent, or accompanied by other symptoms like unexplained weight loss or depression",
                'prevention': "Maintain healthy sleep habits, exercise regularly, and manage stress"
            },
            'pain': {
                'description': "Pain is your body's way of signaling that something needs attention.",
                'home_care': [
                    "Rest the affected area",
                    "Apply ice for acute injuries (first 24-48 hours)",
                    "Use over-the-counter pain relievers as directed",
                    "Try gentle stretching or physical therapy",
                    "Maintain good posture and ergonomics"
                ],
                'when_to_see_doctor': "If pain is severe, persistent, or accompanied by swelling, redness, or neurological symptoms",
                'prevention': "Maintain good posture, exercise regularly, and avoid injury"
            }
        }

        # Generate response for each symptom
        for symptom in symptoms[:3]:  # Limit to top 3 symptoms
            if symptom in symptom_database:
                info = symptom_database[symptom]
                response += f"**{symptom.title()}:**\n{info['description']}\n\n"
                response += "**What you can try at home:**\n"
                for tip in info['home_care'][:3]:
                    response += f"• {tip}\n"
                response += "\n"
                response += f"**When to see a doctor:** {info['when_to_see_doctor']}\n\n"

        # Add disease prediction
        disease_predictions = self.predict_disease_from_symptoms(symptoms)
        if disease_predictions:
            response += "🔍 **Possible Conditions Based on Your Symptoms:**\n\n"
            for i, prediction in enumerate(disease_predictions[:3], 1):  # Show top 3 predictions
                response += f"**{i}. {prediction['predicted_disease']}**\n"
                response += f"   • **Related to:** {prediction['symptom']}\n"
                response += f"   • **Confidence:** {prediction['confidence']}%\n"
                response += f"   • **Recommended Specialist:** {prediction['specialist']}\n"
                response += f"   • **About:** {prediction['description']}\n\n"

            response += "⚠️ **Important:** These are possible conditions based on symptom patterns. This is not a diagnosis. Please consult a healthcare professional for proper evaluation.\n\n"

        # Add general advice
        response += "**General Recommendations:**\n"
        response += "• Monitor your symptoms and note any changes\n"
        response += "• Keep track of when symptoms started and what makes them better/worse\n"
        response += "• Consider your overall health and any recent changes\n"
        response += "• Don't ignore persistent or worsening symptoms\n\n"

        # Add empathetic closing
        closings = [
            "I hope this information helps you feel better soon!",
            "Take care of yourself and don't hesitate to seek medical attention if needed.",
            "Remember, I'm here to help with any health questions you have.",
            "Stay healthy and feel better soon!"
        ]
        response += random.choice(closings)

        return {
            'response': response,
            'emergency': False,
            'disclaimer': True
        }

    def _generate_doctor_search_response(self, message, user_info=None):
        """Generate conversational doctor search response with location support"""
        message_lower = message.lower()

        # Extract location - enhanced pattern matching
        location = None
        location_patterns = [
            r'near\s+([a-zA-Z\s,]+)',
            r'in\s+([a-zA-Z\s,]+)',
            r'at\s+([a-zA-Z\s,]+)',
            r'([a-zA-Z\s,]+)\s+(area|city|place)',
        ]

        for pattern in location_patterns:
            match = re.search(pattern, message_lower, re.IGNORECASE)
            if match:
                location = match.group(1).strip()
                break

        # If no location found, check for specific city/area mentions
        if not location:
            for city in self.location_keywords:
                if city in message_lower:
                    location = city.title()
                    break

        # If still no location, attempt Nominatim lookup (free) for phrases like 'near {place}'
        if not location and _HAS_REQUESTS:
            try:
                # try to extract a phrase after 'near' or 'in' as a candidate query
                nom_query = None
                m = re.search(r'near\s+([\w\s,-]+)', message_lower)
                if not m:
                    m = re.search(r'in\s+([\w\s,-]+)', message_lower)
                if m:
                    nom_query = m.group(1).strip()

                if nom_query:
                    nom_hit = _nominatim_search(nom_query)
                    if nom_hit:
                        # prefer a concise place name when possible
                        display = nom_hit.get('display_name') or nom_query
                        location = display.split(',')[0].strip()
            except Exception as e:
                # network or parsing failure — silently fallback
                print(f"Nominatim lookup failed: {e}")

        if not location:
            location = "your area"

        # Extract specialty with enhanced matching
        specialties = {
            'heart': 'Cardiologist', 'cardiac': 'Cardiologist', 'cardiology': 'Cardiologist',
            'skin': 'Dermatologist', 'dermatology': 'Dermatologist', 'dermatologist': 'Dermatologist',
            'children': 'Pediatrician', 'pediatric': 'Pediatrician', 'kids': 'Pediatrician', 'child': 'Pediatrician',
            'women': 'Gynecologist', 'gynecology': 'Gynecologist', 'female': 'Gynecologist',
            'bones': 'Orthopedist', 'orthopedic': 'Orthopedist', 'joint': 'Orthopedist',
            'brain': 'Neurologist', 'neurology': 'Neurologist', 'nervous': 'Neurologist',
            'mental': 'Psychiatrist', 'psychiatry': 'Psychiatrist', 'psychologist': 'Psychologist',
            'teeth': 'Dentist', 'dental': 'Dentist', 'tooth': 'Dentist',
            'eyes': 'Ophthalmologist', 'eye': 'Ophthalmologist', 'vision': 'Ophthalmologist',
            'ear': 'ENT Specialist', 'nose': 'ENT Specialist', 'throat': 'ENT Specialist',
            'stomach': 'Gastroenterologist', 'digestive': 'Gastroenterologist', 'gut': 'Gastroenterologist',
            'kidney': 'Nephrologist', 'renal': 'Nephrologist',
            'lung': 'Pulmonologist', 'respiratory': 'Pulmonologist', 'breathing': 'Pulmonologist',
            'diabetes': 'Endocrinologist', 'hormone': 'Endocrinologist', 'thyroid': 'Endocrinologist'
        }

        specialty = "General Practitioner"
        for key, spec in specialties.items():
            if key in message_lower:
                specialty = spec
                break

        # Personalized response based on location
        location_responses = {
            'mumbai': "Mumbai has excellent healthcare facilities. You can check hospitals like Kokilaben Dhirubhai Ambani Hospital, Lilavati Hospital, or Breach Candy Hospital.",
            'thane': "Thane has good medical facilities. Consider Jupiter Hospital, Currae Specialty Hospital, or local clinics in areas like Ghodbunder Road.",
            'bandra': "Bandra has several good healthcare options. Look for doctors at Lilavati Hospital, Holy Family Hospital, or private clinics in Bandra West.",
            'andheri': "Andheri has multiple hospitals including Kokilaben Hospital, Criticare Hospital, and SevenHills Hospital.",
            'borivali': "Borivali has Gandhi Nagar Hospital and several private clinics. You can also consider hospitals in nearby Kandivali.",
            'delhi': "Delhi has world-class hospitals like AIIMS, Apollo, Max Healthcare, and Fortis. Check areas like Connaught Place or South Delhi.",
            'pune': "Pune offers excellent healthcare at Ruby Hall Clinic, Sahyadri Hospitals, or Jehangir Hospital.",
            'bangalore': "Bangalore has top hospitals like Manipal Hospital, Apollo Hospitals, and Narayana Health.",
            'chennai': "Chennai has renowned hospitals like Apollo Hospitals, Madras Medical Mission, and Kauvery Hospital."
        }

        location_info = ""
        if location.lower() in location_responses:
            location_info = f"\n\n{location_responses[location.lower()]}"

        # Personalized conversational opening (more GPT-like phrasing)
        if user_info and user_info['name']:
            openings = [
                f"Hey {user_info['name']}, I can help you find a {specialty} near {location}.",
                f"Looking for a {specialty} in {location}? I can suggest some options and how to choose the right doctor, {user_info['name']}.",
                f"I can search for {specialty} around {location} and share nearby hospitals and tips, {user_info['name']}.",
                f"Sure — let's find a {specialty} close to {location}, {user_info['name']}."
            ]
        else:
            openings = [
                f"I can help you find a {specialty} near {location}.",
                f"Looking for a {specialty} in {location}? I can suggest options and tips for choosing one.",
                f"I can search nearby hospitals and clinics for a {specialty} in {location}.",
                f"Sure — let's find a {specialty} close to {location}."
            ]
        opening = random.choice(openings)

        response = f"🏥 {opening}\n\n"

        # Specific location-based suggestions
        if location.lower() in ['bandra', 'thane', 'mumbai', 'andheri', 'borivali']:
            response += "**Quick local options:**\n"
            if 'bandra' in location.lower():
                response += "• Lilavati Hospital (Bandra West)\n• Holy Family Hospital\n• Dr. L H Hiranandani Hospital (nearby Powai)\n• Private clinics in Bandra Reclamation\n"
            elif 'thane' in location.lower():
                response += "• Jupiter Hospital (Thane West)\n• Currae Specialty Hospital\n• Horizon Hospital\n• Bethany Hospital\n"
            elif 'andheri' in location.lower():
                response += "• Kokilaben Dhirubhai Ambani Hospital\n• Criticare Hospital\n• SevenHills Hospital\n• Holy Spirit Hospital\n"
            elif 'borivali' in location.lower():
                response += "• Gandhi Nagar Hospital\n• Mangal Murti Hospital\n• Apex Hospital\n• Local clinics in Borivali West\n"
            else:  # general mumbai
                response += "• Major hospitals: Kokilaben, Lilavati, Breach Candy\n• Multi-specialty: Hinduja, Jaslok, Bombay Hospital\n• Emergency: 24/7 hospitals with casualty departments\n"
        else:
            response += "**Ways to find doctors in your area:**\n"

        response += "\n**Online Platforms (free options):**\n"
        response += "• **Practo:** Search by specialty and location, read reviews, book appointments\n"
        response += "• **DocsApp:** Find doctors, compare fees, check availability\n"
        response += "• **1mg:** Doctor consultation and booking platform\n"
        response += "• **OpenStreetMap / Nominatim:** Free place search (used here when available)\n"
        response += "• **Google Maps:** (paid API for programmatic use) — use only if you have an API key\n"

        response += "\n**Hospital Networks:**\n"
        response += "• Apollo Hospitals - Multiple locations\n"
        response += "• Max Healthcare - Delhi NCR focused\n"
        response += "• Fortis Healthcare - Pan India presence\n"
        response += "• Manipal Hospitals - Bangalore/Mumbai presence\n"

        response += "\n**Tips for choosing the right doctor:**\n"
        response += "• Check qualifications and experience\n"
        response += "• Read patient reviews and ratings\n"
        response += "• Verify consultation fees and insurance coverage\n"
        response += "• Consider location and appointment availability\n"
        response += "• Look for doctors with good bedside manner\n"

        # Add location-specific info
        response += location_info

        # If requests available and location resolved, try to find nearby hospitals/clinics
        if _HAS_REQUESTS and location and location != 'your area':
            try:
                nom = _nominatim_search(location)
                if nom and nom.get('lat') and nom.get('lon'):
                    lat = nom['lat']; lon = nom['lon']
                    nearby = _overpass_nearby(lat, lon, radius=15000, limit=6)
                    # If no results, try a larger radius once to increase coverage
                    if not nearby:
                        nearby = _overpass_nearby(lat, lon, radius=50000, limit=8)

                    if nearby:
                        response += "\n\n**Nearby hospitals & clinics:**\n"
                        for h in nearby:
                            response += f"• {h['name']} ({h.get('type','clinic')})"
                            if h.get('address'):
                                response += f" — {h['address']}"
                            response += "\n"
                    else:
                        response += f"\n\n_No exact nearby hospitals found for {location}. Try a nearby larger city or provide a landmark._\n"
            except Exception as e:
                print(f"Error fetching nearby clinics: {e}")

        # Personalized helpful closing
        if user_info and user_info['name']:
            closings = [
                f"\nWould you like me to help you with anything else related to your health, {user_info['name']}?",
                f"\nIf you need more specific recommendations or have other health questions, I'm here to help, {user_info['name']}!",
                f"\nRemember, it's always good to research and choose a doctor who makes you feel comfortable, {user_info['name']}.",
                f"\nTake your time to find the right healthcare provider for your needs, {user_info['name']}."
            ]
        else:
            closings = [
                "\nWould you like me to help you with anything else related to your health?",
                "\nIf you need more specific recommendations or have other health questions, I'm here to help!",
                "\nRemember, it's always good to research and choose a doctor who makes you feel comfortable.",
                "\nTake your time to find the right healthcare provider for your needs."
            ]
        response += random.choice(closings)

        result = {
            'response': response,
            'emergency': False,
            'disclaimer': False,
            'user_info': user_info
        }

        # Check if we need to collect user info
        if not user_info or not user_info['complete']:
            result['needs_user_info'] = True

        return result

    def _generate_health_info_response(self, message, user_info=None):
        """Generate conversational response for general health information"""
        message_lower = message.lower()

        # Check for general health tips request
        if 'general health tips' in message_lower or ('health tips' in message_lower and 'general' in message_lower):
            # Personalized opening for general health tips
            if user_info and user_info['name']:
                response = f"💡 **General Health Tips for a Better Life, {user_info['name']}**\n\nHere are some comprehensive health tips across different areas to help you maintain optimal wellness:\n\n"
            else:
                response = "💡 **General Health Tips for a Better Life**\n\nHere are some comprehensive health tips across different areas to help you maintain optimal wellness:\n\n"

            response += "**🍎 Nutrition & Diet:**\n"
            response += "• Eat a balanced diet with plenty of fruits and vegetables\n"
            response += "• Choose whole grains over refined grains\n"
            response += "• Include lean proteins and healthy fats\n"
            response += "• Stay hydrated with water throughout the day\n"
            response += "• Limit processed foods, sugar, and excessive salt\n\n"

            response += "**🏃‍♂️ Exercise & Physical Activity:**\n"
            response += "• Aim for at least 150 minutes of moderate exercise weekly\n"
            response += "• Include strength training 2-3 times per week\n"
            response += "• Find activities you enjoy - walking, swimming, or dancing\n"
            response += "• Take regular breaks from sitting\n"
            response += "• Start slowly and gradually increase intensity\n\n"

            response += "**😴 Sleep & Rest:**\n"
            response += "• Get 7-9 hours of quality sleep per night\n"
            response += "• Maintain consistent sleep and wake times\n"
            response += "• Create a relaxing bedtime routine\n"
            response += "• Keep your bedroom cool, dark, and quiet\n"
            response += "• Avoid screens and heavy meals before bed\n\n"

            response += "**🧘 Stress Management:**\n"
            response += "• Practice deep breathing or meditation daily\n"
            response += "• Take regular breaks and maintain work-life balance\n"
            response += "• Stay connected with friends and family\n"
            response += "• Engage in hobbies and enjoyable activities\n"
            response += "• Learn to say 'no' when needed\n\n"

            response += "**🏥 Preventive Care:**\n"
            response += "• Schedule regular health check-ups\n"
            response += "• Stay up to date with vaccinations\n"
            response += "• Know your family's health history\n"
            response += "• Maintain a healthy weight\n"
            response += "• Avoid smoking and limit alcohol\n\n"

            response += "**💧 Daily Habits:**\n"
            response += "• Wash hands frequently to prevent illness\n"
            response += "• Practice good hygiene\n"
            response += "• Get regular health screenings\n"
            response += "• Monitor your mental health\n"
            response += "• Stay informed about health issues\n\n"

            if user_info and user_info['name']:
                response += f"**Remember {user_info['name']}:** Small, consistent changes lead to big improvements in your health. For personalized advice, consult with healthcare professionals."
            else:
                response += "**Remember:** Small, consistent changes lead to big improvements in your health. For personalized advice, consult with healthcare professionals."

            result = {
                'response': response,
                'emergency': False,
                'disclaimer': True,
                'user_info': user_info
            }

            # Check if we need to collect user info
            if not user_info or not user_info['complete']:
                result['needs_user_info'] = True

            return result

        health_topics = {
            'diet': {
                'description': "A balanced diet is the foundation of good health. Focus on whole foods that nourish your body and provide sustained energy throughout the day.",
                'tips': [
                    "Include plenty of colorful fruits and vegetables in every meal",
                    "Choose whole grains like brown rice, quinoa, and oats over refined grains",
                    "Include lean proteins such as fish, poultry, beans, and nuts",
                    "Stay hydrated with water throughout the day",
                    "Limit processed foods, sugary drinks, and excessive salt"
                ],
                'benefits': "Proper nutrition supports immune function, maintains healthy weight, and reduces risk of chronic diseases."
            },
            'exercise': {
                'description': "Regular physical activity is one of the most important things you can do for your health. It doesn't have to be intense to be effective.",
                'tips': [
                    "Aim for at least 150 minutes of moderate aerobic activity per week",
                    "Include strength training exercises 2-3 times per week",
                    "Find activities you enjoy - walking, swimming, cycling, or dancing",
                    "Start slowly if you're new to exercise and gradually increase intensity",
                    "Include flexibility exercises like yoga or stretching"
                ],
                'benefits': "Exercise strengthens your heart, improves mood, helps maintain healthy weight, and boosts energy levels."
            },
            'sleep': {
                'description': "Quality sleep is essential for physical and mental health. It's when your body repairs itself and your brain processes information.",
                'tips': [
                    "Aim for 7-9 hours of sleep per night for adults",
                    "Maintain a consistent sleep schedule, even on weekends",
                    "Create a relaxing bedtime routine without screens",
                    "Keep your bedroom cool, dark, and quiet",
                    "Avoid large meals, caffeine, and alcohol close to bedtime"
                ],
                'benefits': "Good sleep supports immune function, improves concentration, regulates mood, and helps prevent chronic diseases."
            },
            'stress': {
                'description': "Stress is a normal part of life, but chronic stress can affect your physical and mental health. Learning to manage it effectively is crucial.",
                'tips': [
                    "Practice deep breathing exercises when you feel stressed",
                    "Take regular breaks throughout the day for short walks or stretching",
                    "Maintain social connections with friends and family",
                    "Try mindfulness meditation or yoga",
                    "Engage in hobbies and activities you enjoy"
                ],
                'benefits': "Effective stress management improves mental clarity, supports immune function, and enhances overall quality of life."
            },
            'prevention': {
                'description': "Preventive healthcare helps you stay healthy and catch potential issues early. It's always better to prevent than to treat.",
                'tips': [
                    "Schedule regular check-ups with your healthcare provider",
                    "Stay up to date with recommended vaccinations",
                    "Know your family's health history and discuss it with your doctor",
                    "Maintain a healthy lifestyle with good diet and exercise",
                    "Learn to recognize early warning signs of common health issues"
                ],
                'benefits': "Prevention can significantly reduce your risk of serious illnesses and help you maintain optimal health."
            }
        }

        for topic, info in health_topics.items():
            if topic in message_lower:
                if user_info and user_info['name']:
                    response = f"💡 **{topic.title()} and Health, {user_info['name']}**\n\n{info['description']}\n\n**Key Tips:**\n"
                else:
                    response = f"💡 **{topic.title()} and Health**\n\n{info['description']}\n\n**Key Tips:**\n"

                for tip in info['tips'][:4]:
                    response += f"• {tip}\n"
                response += f"\n**Benefits:** {info['benefits']}\n\nRemember, this is general information. For personalized advice, consult with a healthcare professional."

                result = {
                    'response': response,
                    'emergency': False,
                    'disclaimer': True,
                    'user_info': user_info
                }

                # Check if we need to collect user info
                if not user_info or not user_info['complete']:
                    result['needs_user_info'] = True

                return result

        # More conversational fallback with personalization
        if user_info and user_info['name']:
            conversational_fallbacks = [
                f"I'd be happy to share information on various health topics, {user_info['name']}! I can tell you about nutrition, exercise, sleep, stress management, or preventive care. Which area interests you most?",
                f"Health is such an important topic, {user_info['name']}! I can provide guidance on diet, physical activity, sleep hygiene, stress reduction, or preventive healthcare. What would you like to learn about?",
                f"There are so many fascinating aspects of health to explore, {user_info['name']}. Whether it's about eating well, staying active, getting good sleep, managing stress, or preventive care - I'm here to help. What's on your mind?",
                f"I'm passionate about helping you understand health better, {user_info['name']}. I can discuss nutrition, exercise routines, sleep habits, stress management techniques, or preventive healthcare strategies. Which topic would you like me to elaborate on?"
            ]
        else:
            conversational_fallbacks = [
                "I'd be happy to share information on various health topics! I can tell you about nutrition, exercise, sleep, stress management, or preventive care. Which area interests you most?",
                "Health is such an important topic! I can provide guidance on diet, physical activity, sleep hygiene, stress reduction, or preventive healthcare. What would you like to learn about?",
                "There are so many fascinating aspects of health to explore. Whether it's about eating well, staying active, getting good sleep, managing stress, or preventive care - I'm here to help. What's on your mind?",
                "I'm passionate about helping people understand health better. I can discuss nutrition, exercise routines, sleep habits, stress management techniques, or preventive healthcare strategies. Which topic would you like to elaborate on?"
            ]

        result = {
            'response': random.choice(conversational_fallbacks),
            'emergency': False,
            'disclaimer': True,
            'user_info': user_info
        }

        # Check if we need to collect user info
        if not user_info or not user_info['complete']:
            result['needs_user_info'] = True

        return result

    def _generate_general_response(self, message, user_info=None):
        """Generate response for general (non-health) questions"""
        message_lower = message.lower()

        # Handle greetings
        if any(word in message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']):
            if user_info and user_info['name']:
                greetings = [
                    f"Hello {user_info['name']}! How can I help you with your health questions today?",
                    f"Hi {user_info['name']}! I'm here to assist with any health-related concerns you might have.",
                    f"Hey {user_info['name']}! What health topics can I help you with?",
                    f"Good day {user_info['name']}! I'm your health assistant - what can I do for you?"
                ]
            else:
                greetings = [
                    "Hello! I'm a health assistant. How can I help you today?",
                    "Hi there! I'm here to help with health questions and concerns.",
                    "Hey! What health topics would you like to discuss?",
                    "Good day! I'm your health assistant - how can I assist you?"
                ]
            return {
                'response': random.choice(greetings),
                'emergency': False,
                'disclaimer': False,
                'user_info': user_info,
                'needs_user_info': not (user_info and user_info['complete'])
            }

        # Handle thanks
        if any(word in message_lower for word in ['thank', 'thanks', 'appreciate']):
            if user_info and user_info['name']:
                thanks_responses = [
                    f"You're welcome {user_info['name']}! Feel free to ask if you have any more health questions.",
                    f"My pleasure {user_info['name']}! I'm always here to help with health concerns.",
                    f"Glad I could help {user_info['name']}! Don't hesitate to reach out anytime.",
                    f"No problem at all {user_info['name']}! Stay healthy!"
                ]
            else:
                thanks_responses = [
                    "You're welcome! Feel free to ask if you have any more health questions.",
                    "My pleasure! I'm always here to help with health concerns.",
                    "Glad I could help! Don't hesitate to reach out anytime.",
                    "No problem at all! Stay healthy!"
                ]
            return {
                'response': random.choice(thanks_responses),
                'emergency': False,
                'disclaimer': False,
                'user_info': user_info,
                'needs_user_info': not (user_info and user_info['complete'])
            }

        # Handle weather questions
        if 'weather' in message_lower:
            return {
                'response': "I'm a health assistant focused on medical and wellness topics. For weather information, I recommend checking a weather app or website. Is there anything health-related I can help you with?",
                'emergency': False,
                'disclaimer': False,
                'user_info': user_info,
                'needs_user_info': not (user_info and user_info['complete'])
            }

        # Handle time questions
        if any(word in message_lower for word in ['time', 'what time']):
            current_time = datetime.now().strftime("%I:%M %p")
            return {
                'response': f"The current time is {current_time}. While I'm primarily here for health questions, I hope this helps! Do you have any health concerns you'd like to discuss?",
                'emergency': False,
                'disclaimer': False,
                'user_info': user_info,
                'needs_user_info': not (user_info and user_info['complete'])
            }

        # Handle jokes (light-hearted but redirect to health)
        if 'joke' in message_lower:
            jokes = [
                "Why did the scarecrow win an award? Because he was outstanding in his field! 😄 Now, speaking of health - how are you feeling today?",
                "What do you call fake spaghetti? An impasta! 🍝 Hope that brought a smile! Any health questions on your mind?",
                "Why don't scientists trust atoms? Because they make up everything! 🧪 Speaking of science, I can help with health science questions!",
                "What did the grape say when it got stepped on? Nothing, it just let out a little wine! 🍷 Now, let's talk about healthy living!"
            ]
            return {
                'response': random.choice(jokes),
                'emergency': False,
                'disclaimer': False,
                'user_info': user_info,
                'needs_user_info': not (user_info and user_info['complete'])
            }

        # Handle general questions by redirecting to health topics
        if user_info and user_info['name']:
            general_responses = [
                f"I specialize in health and wellness topics, {user_info['name']}. I can help with symptoms, finding doctors, health tips, or general medical questions. What would you like to know?",
                f"I'm your health assistant, {user_info['name']}! I can discuss symptoms, provide health advice, help locate medical professionals, or answer wellness questions. How can I assist you?",
                f"While I focus on health matters, {user_info['name']}, I'm here to help with any medical concerns, symptom discussions, or wellness information. What's on your mind?",
                f"I'd be happy to help with health-related questions, {user_info['name']}. Whether it's symptoms, doctor recommendations, or general health tips - I'm here to assist!"
            ]
        else:
            general_responses = [
                "I specialize in health and wellness topics. I can help with symptoms, finding doctors, health tips, or general medical questions. What would you like to know?",
                "I'm your health assistant! I can discuss symptoms, provide health advice, help locate medical professionals, or answer wellness questions. How can I assist you?",
                "While I focus on health matters, I'm here to help with any medical concerns, symptom discussions, or wellness information. What's on your mind?",
                "I'd be happy to help with health-related questions. Whether it's symptoms, doctor recommendations, or general health tips - I'm here to assist!"
            ]

        return {
            'response': random.choice(general_responses),
            'emergency': False,
            'disclaimer': False,
            'user_info': user_info,
            'needs_user_info': not (user_info and user_info['complete'])
        }

    def predict_disease_from_symptoms(self, symptoms):
        """Predict possible diseases based on symptoms using rule-based matching"""
        if not symptoms:
            return []

        predictions = []

        # Predict for each symptom individually
        for symptom in symptoms:
            symptom_predictions = []

            # Check each disease category for this symptom
            for symptom_key, disease_info in self.disease_database.items():
                if symptom in disease_info['symptoms']:
                    # Calculate confidence based on symptom matches in this category
                    symptom_matches = sum(1 for s in symptoms if s in disease_info['symptoms'])
                    confidence = min(0.95, symptom_matches / len(disease_info['symptoms']) * 0.8)

                    # Add all possible diseases for this symptom category
                    for disease in disease_info['possible_diseases']:
                        symptom_predictions.append({
                            'symptom': symptom,
                            'predicted_disease': disease['name'],
                            'confidence': int(confidence * 100),
                            'specialist': disease['specialist'],
                            'description': disease_info['description']
                        })

            # Sort by confidence and take top predictions for this symptom
            symptom_predictions.sort(key=lambda x: x['confidence'], reverse=True)
            predictions.extend(symptom_predictions[:2])  # Top 2 predictions per symptom

        # Remove duplicates and sort by confidence
        seen = set()
        unique_predictions = []
        for pred in predictions:
            key = (pred['symptom'], pred['predicted_disease'])
            if key not in seen:
                seen.add(key)
                unique_predictions.append(pred)

        unique_predictions.sort(key=lambda x: x['confidence'], reverse=True)

        return unique_predictions

    def add_medical_disclaimer(self, response_dict):
        """Add medical disclaimer to responses"""
        if response_dict.get('disclaimer', False):
            disclaimer = "\n\n⚠️ **Medical Disclaimer:** This information is for educational purposes only and not a substitute for professional medical advice. Always consult qualified healthcare providers for medical concerns."
            response_dict['response'] += disclaimer

        return response_dict

# Initialize global instance
health_ai = HealthAI()
