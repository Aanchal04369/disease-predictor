from django.core.management.base import BaseCommand
import joblib as jb
import os


class Command(BaseCommand):
    help = 'Test if the disease prediction models are working correctly'

    def handle(self, *args, **options):
        self.stdout.write('🔍 Testing Disease Prediction Models...\n')
        
        # Get the base directory path
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        
        try:
            # Load the trained models
            model = jb.load(os.path.join(BASE_DIR, 'trained_model'))
            nb = jb.load(os.path.join(BASE_DIR, 'nb_trained_model.pkl'))
            svm = jb.load(os.path.join(BASE_DIR, 'svm_trained_model.pkl'))
            
            self.stdout.write(self.style.SUCCESS('✅ All models loaded successfully!'))
            
            # Test with sample symptoms
            symptomslist = ['itching','skin_rash','nodal_skin_eruptions','continuous_sneezing','shivering','chills','joint_pain',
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
            
            # Test case 1: Fever symptoms
            test_symptoms = ['high_fever', 'headache', 'nausea']
            testingsymptoms = [0] * len(symptomslist)
            
            for symptom in test_symptoms:
                if symptom in symptomslist:
                    testingsymptoms[symptomslist.index(symptom)] = 1
            
            inputtest = [testingsymptoms]
            
            self.stdout.write('\n🧪 Test Case: Fever + Headache + Nausea')
            self.stdout.write(f'Input vector: {sum(testingsymptoms)} symptoms selected')
            
            # Test primary model
            if model:
                pred_main = model.predict(inputtest)
                prob_main = model.predict_proba(inputtest)
                self.stdout.write(f'📊 Primary Model: {pred_main[0]} (Confidence: {prob_main.max()*100:.1f}%)')
            
            # Test Naive Bayes
            if nb:
                pred_nb = nb.predict(inputtest)
                prob_nb = nb.predict_proba(inputtest)
                self.stdout.write(f'📊 Naive Bayes: {pred_nb[0]} (Confidence: {prob_nb.max()*100:.1f}%)')
            
            # Test SVM
            if svm:
                pred_svm = svm.predict(inputtest)
                self.stdout.write(f'📊 SVM Model: {pred_svm[0]}')
            
            self.stdout.write(self.style.SUCCESS('\n✅ Model testing completed successfully!'))
            self.stdout.write('🎯 All models are working and ready for disease prediction.')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error testing models: {e}'))
            self.stdout.write('Please check if model files exist and are accessible.')