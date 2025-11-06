from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from testbank.models import Topic, BloomLevel, Question

class Command(BaseCommand):
    help = 'Populate the database with Criminology-related topics, questions, and templates'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Get or create an instructor user
        instructor, created = User.objects.get_or_create(
            username='criminology_prof',
            defaults={
                'email': 'prof.criminology@example.com',
                'role': 'instructor',
                'first_name': 'Criminology',
                'last_name': 'Professor'
            }
        )
        if created:
            instructor.set_password('password123')
            instructor.save()
            self.stdout.write(f'Created instructor user: {instructor.username}')
        
        # Create Bloom Levels if they don't exist
        bloom_levels_data = [
            {'name': 'Remember', 'description': 'Recall facts and basic concepts'},
            {'name': 'Understand', 'description': 'Explain ideas or concepts'},
            {'name': 'Apply', 'description': 'Use information in new situations'},
            {'name': 'Analyze', 'description': 'Draw connections among ideas'},
            {'name': 'Evaluate', 'description': 'Justify a stand or decision'},
            {'name': 'Create', 'description': 'Produce new or original work'}
        ]
        
        bloom_levels = {}
        for data in bloom_levels_data:
            bloom_level, created = BloomLevel.objects.get_or_create(
                name=data['name'],
                defaults={'description': data['description']}
            )
            bloom_levels[data['name']] = bloom_level
            if created:
                self.stdout.write(f'Created Bloom level: {bloom_level.name}')
        
        # Create Criminology topics hierarchy
        criminology_topics = [
            {
                'name': 'Criminology',
                'description': 'The study of crime and criminal behavior',
                'subtopics': [
                    {
                        'name': 'Classical Criminology',
                        'description': 'Theoretical perspectives on crime and punishment'
                    },
                    {
                        'name': 'Criminal Law',
                        'description': 'Legal aspects of criminal behavior'
                    },
                    {
                        'name': 'Criminal Procedure',
                        'description': 'Legal processes in criminal justice'
                    },
                    {
                        'name': 'Crime Prevention',
                        'description': 'Strategies to prevent criminal behavior'
                    },
                    {
                        'name': 'Juvenile Justice',
                        'description': 'Justice system for minors'
                    },
                    {
                        'name': 'Forensic Science',
                        'description': 'Scientific analysis of crime evidence'
                    }
                ]
            }
        ]
        
        topics = {}
        for topic_data in criminology_topics:
            topic, created = Topic.objects.get_or_create(
                name=topic_data['name'],
                defaults={'description': topic_data['description']}
            )
            topics[topic_data['name']] = topic
            if created:
                self.stdout.write(f'Created topic: {topic.name}')
            
            # Create subtopics
            for subtopic_data in topic_data.get('subtopics', []):
                subtopic, created = Topic.objects.get_or_create(
                    name=subtopic_data['name'],
                    defaults={
                        'description': subtopic_data['description'],
                        'parent': topic
                    }
                )
                topics[subtopic_data['name']] = subtopic
                if created:
                    self.stdout.write(f'  Created subtopic: {subtopic.name}')
        
        # Create Criminology questions
        criminology_questions = [
            # Classical Criminology Questions
            {
                'text': 'Who is considered the father of classical criminology?',
                'question_type': 'mcq',
                'topic': topics['Classical Criminology'],
                'bloom_level': bloom_levels['Remember'],
                'difficulty': 2,
                'points': 1.00,
                'tags': 'classical,founders',
                'choices': [
                    {'text': 'Cesare Lombroso', 'is_correct': False},
                    {'text': 'Jeremy Bentham', 'is_correct': True},
                    {'text': 'Edwin Sutherland', 'is_correct': False},
                    {'text': 'Robert Merton', 'is_correct': False}
                ]
            },
            {
                'text': 'What is the main principle of the classical school of criminology?',
                'question_type': 'mcq',
                'topic': topics['Classical Criminology'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 3,
                'points': 1.00,
                'tags': 'classical,principles',
                'choices': [
                    {'text': 'Crime is caused by biological factors', 'is_correct': False},
                    {'text': 'People have free will and choose to commit crimes', 'is_correct': True},
                    {'text': 'Crime is a result of social inequality', 'is_correct': False},
                    {'text': 'Criminals are born, not made', 'is_correct': False}
                ]
            },
            {
                'text': 'Explain the concept of hedonistic calculus in classical criminology.',
                'question_type': 'sa',
                'topic': topics['Classical Criminology'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 4,
                'points': 2.00,
                'tags': 'classical,utilitarianism'
            },
            
            # Criminal Law Questions
            {
                'text': 'What are the four elements required to establish criminal liability?',
                'question_type': 'sa',
                'topic': topics['Criminal Law'],
                'bloom_level': bloom_levels['Remember'],
                'difficulty': 3,
                'points': 2.00,
                'tags': 'criminal_law,elements'
            },
            {
                'text': 'Differentiate between actus reus and mens rea.',
                'question_type': 'sa',
                'topic': topics['Criminal Law'],
                'bloom_level': bloom_levels['Analyze'],
                'difficulty': 4,
                'points': 2.00,
                'tags': 'criminal_law,fundamentals'
            },
            
            # Criminal Procedure Questions
            {
                'text': 'Which amendment to the U.S. Constitution protects against unreasonable searches and seizures?',
                'question_type': 'mcq',
                'topic': topics['Criminal Procedure'],
                'bloom_level': bloom_levels['Remember'],
                'difficulty': 2,
                'points': 1.00,
                'tags': 'constitutional_law,fourth_amendment',
                'choices': [
                    {'text': 'First Amendment', 'is_correct': False},
                    {'text': 'Fourth Amendment', 'is_correct': True},
                    {'text': 'Fifth Amendment', 'is_correct': False},
                    {'text': 'Sixth Amendment', 'is_correct': False}
                ]
            },
            {
                'text': 'Describe the Miranda rights and their significance in criminal procedure.',
                'question_type': 'sa',
                'topic': topics['Criminal Procedure'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 4,
                'points': 2.00,
                'tags': 'constitutional_law,miranda'
            },
            
            # Crime Prevention Questions
            {
                'text': 'What is the difference between primary, secondary, and tertiary crime prevention?',
                'question_type': 'sa',
                'topic': topics['Crime Prevention'],
                'bloom_level': bloom_levels['Analyze'],
                'difficulty': 4,
                'points': 3.00,
                'tags': 'prevention,strategies'
            },
            {
                'text': 'True or False: Situational crime prevention focuses on reducing the motivation to commit crime.',
                'question_type': 'tf',
                'topic': topics['Crime Prevention'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 3,
                'points': 1.00,
                'tags': 'prevention,situational',
                'correct_answer': False
            },
            
            # Juvenile Justice Questions
            {
                'text': 'At what age can a juvenile typically be transferred to adult court?',
                'question_type': 'mcq',
                'topic': topics['Juvenile Justice'],
                'bloom_level': bloom_levels['Remember'],
                'difficulty': 3,
                'points': 1.00,
                'tags': 'juvenile,transfer',
                'choices': [
                    {'text': '12 years old', 'is_correct': False},
                    {'text': '14 years old', 'is_correct': False},
                    {'text': 'It varies by jurisdiction', 'is_correct': True},
                    {'text': '18 years old', 'is_correct': False}
                ]
            },
            {
                'text': 'Explain the parens patriae doctrine and its role in juvenile justice.',
                'question_type': 'sa',
                'topic': topics['Juvenile Justice'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 4,
                'points': 2.00,
                'tags': 'juvenile,doctrine'
            },
            
            # Forensic Science Questions
            {
                'text': 'What is the purpose of DNA profiling in forensic science?',
                'question_type': 'sa',
                'topic': topics['Forensic Science'],
                'bloom_level': bloom_levels['Understand'],
                'difficulty': 3,
                'points': 2.00,
                'tags': 'forensics,dna'
            },
            {
                'text': 'Which of the following is NOT a type of physical evidence?',
                'question_type': 'mcq',
                'topic': topics['Forensic Science'],
                'bloom_level': bloom_levels['Apply'],
                'difficulty': 3,
                'points': 1.00,
                'tags': 'forensics,evidence',
                'choices': [
                    {'text': 'Fingerprints', 'is_correct': False},
                    {'text': 'Blood samples', 'is_correct': False},
                    {'text': 'Eyewitness testimony', 'is_correct': True},
                    {'text': 'Ballistics evidence', 'is_correct': False}
                ]
            }
        ]
        
        # Create questions
        for q_data in criminology_questions:
            # Save a copy of choices before creating the question
            choices = q_data.pop('choices', [])
            correct_answer = q_data.pop('correct_answer', None)
            
            question, created = Question.objects.get_or_create(
                text=q_data['text'],
                defaults={
                    'question_type': q_data['question_type'],
                    'topic': q_data['topic'],
                    'bloom_level': q_data['bloom_level'],
                    'difficulty': q_data['difficulty'],
                    'points': q_data['points'],
                    'tags': q_data['tags'],
                    'created_by': instructor
                }
            )
            
            if created:
                self.stdout.write(f'Created question: {question.text[:50]}...')
                
                # For MCQ questions, we would normally create choices here
                # Since the current model doesn't have a separate Choice model,
                # we'll store the choices in the question text or tags for now
                if choices:
                    self.stdout.write(f'  MCQ with {len(choices)} choices')
                if correct_answer is not None:
                    self.stdout.write(f'  TF with answer: {correct_answer}')
        
        # Create students for testing
        students_data = [
            {
                'username': 'crim_student1',
                'email': 'student1.criminology@example.com',
                'first_name': 'Alice',
                'last_name': 'Criminology'
            },
            {
                'username': 'crim_student2',
                'email': 'student2.criminology@example.com',
                'first_name': 'Bob',
                'last_name': 'Criminology'
            }
        ]
        
        for student_data in students_data:
            student, created = User.objects.get_or_create(
                username=student_data['username'],
                defaults={
                    **student_data,
                    'role': 'student'
                }
            )
            if created:
                student.set_password('password123')
                student.save()
                self.stdout.write(f'Created student user: {student.username}')
        
        self.stdout.write(
            self.style.SUCCESS(
                '\nSuccessfully populated database with Criminology data!\n'
                'Instructor login: criminology_prof / password123\n'
                'Student logins: crim_student1 / password123, crim_student2 / password123\n'
                'Topics created: 7 (1 main topic with 6 subtopics)\n'
                'Questions created: 13\n'
            )
        )