"""
Question Import Service
Handles parsing of various file formats to extract questions
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from io import BytesIO

# File processing imports
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

from django.core.files.uploadedfile import UploadedFile
from .models import Question, Topic, BloomLevel, QuestionChoice, QuestionImport

logger = logging.getLogger(__name__)

class QuestionParser:
    """Base class for question parsers"""
    
    def __init__(self, import_session: QuestionImport):
        self.import_session = import_session
        self.errors = []
        self.questions_data = []
        
    def parse(self) -> List[Dict[str, Any]]:
        """Parse the file and return question data"""
        raise NotImplementedError
    
    def save_questions(self) -> Tuple[int, int]:
        """Save parsed questions to database"""
        imported_count = 0
        failed_count = 0
        
        for question_data in self.questions_data:
            try:
                question = self._create_question(question_data)
                if question:
                    imported_count += 1
                else:
                    failed_count += 1
            except Exception as e:
                logger.error(f"Failed to create question: {e}")
                self.errors.append(f"Failed to create question: {e}")
                failed_count += 1
        
        # Update import session
        self.import_session.questions_imported = imported_count
        self.import_session.questions_failed = failed_count
        self.import_session.total_questions_found = len(self.questions_data)
        self.import_session.error_log = '\n'.join(self.errors)
        self.import_session.status = 'completed' if failed_count == 0 else 'failed'
        self.import_session.save()
        
        return imported_count, failed_count
    
    def _create_question(self, question_data: Dict[str, Any]) -> Optional[Question]:
        """Create a Question object from parsed data"""
        try:
            # Get or use default values
            topic = self._get_or_create_topic(question_data.get('topic'))
            bloom_level = self._get_or_create_bloom_level(question_data.get('bloom_level'))
            
            question = Question.objects.create(
                text=question_data['text'],
                question_type=question_data.get('type', 'sa'),  # Default to short answer
                topic=topic,
                bloom_level=bloom_level,
                difficulty=question_data.get('difficulty', self.import_session.default_difficulty),
                points=question_data.get('points', 1.0),
                tags=question_data.get('tags', ''),
                created_by=self.import_session.created_by
            )
            
            # Handle multiple choice options
            if question.question_type == 'mcq' and 'choices' in question_data:
                self._create_choices(question, question_data['choices'])
            
            return question
            
        except Exception as e:
            logger.error(f"Error creating question: {e}")
            self.errors.append(f"Error creating question '{question_data.get('text', 'Unknown')}': {e}")
            return None
    
    def _get_or_create_topic(self, topic_name: Optional[str]) -> Topic:
        """Get or create topic"""
        if topic_name:
            topic, created = Topic.objects.get_or_create(
                name=topic_name.strip(),
                defaults={'description': f'Auto-created from import'}
            )
            return topic
        return self.import_session.default_topic
    
    def _get_or_create_bloom_level(self, bloom_name: Optional[str]) -> BloomLevel:
        """Get or create bloom level"""
        if bloom_name:
            bloom_level, created = BloomLevel.objects.get_or_create(
                name=bloom_name.strip(),
                defaults={'description': f'Auto-created from import'}
            )
            return bloom_level
        return self.import_session.default_bloom_level
    
    def _create_choices(self, question: Question, choices_data: List[Dict[str, Any]]):
        """Create multiple choice options"""
        for i, choice_data in enumerate(choices_data):
            # Normalize the choice letter and ensure we don't create duplicates
            letter = (choice_data.get('letter') or chr(65 + i)).upper()
            defaults = {
                'choice_text': choice_data.get('text', ''),
                'is_correct': choice_data.get('is_correct', False),
                'order': i,
            }
            # Use update_or_create so re-imports or duplicate entries update existing choices
            QuestionChoice.objects.update_or_create(
                question=question,
                choice_letter=letter,
                defaults=defaults
            )

class WordParser(QuestionParser):
    """Parser for Word documents (.docx)"""
    
    def parse(self) -> List[Dict[str, Any]]:
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx is required for Word document parsing")
        
        try:
            # Reset file pointer to beginning before reading
            self.import_session.file.seek(0)
            # Read the document
            file_content = self.import_session.file.read()
            document = Document(BytesIO(file_content))

            # Build text blocks. Many .docx files use numbering styles rather than
            # literal numbers in the text; python-docx doesn't include numbering
            # prefixes in paragraph.text, so we detect numbered paragraphs via
            # the low-level numPr element or by a visible leading number pattern.
            blocks = []

            for paragraph in document.paragraphs:
                txt = paragraph.text.strip()
                if not txt:
                    continue

                # Detect numbering via w:numPr (works for real numbered lists)
                has_numpr = False
                try:
                    has_numpr = bool(paragraph._p.xpath('.//w:numPr'))
                except Exception:
                    has_numpr = False

                # Also detect explicit numbering like "1. " or "1)" or "Question 1."
                starts_number = bool(re.match(r'^(?:Question\s+)?\d+[\.\)]\s+', txt, re.IGNORECASE))

                if has_numpr or starts_number:
                    # Start a new block (a new question)
                    blocks.append(txt)
                else:
                    # Append to the last block if any, otherwise start a block
                    if blocks:
                        blocks[-1] += '\n' + txt
                    else:
                        blocks.append(txt)

            # Include simple table extraction: sometimes questions are in tables
            for table in document.tables:
                for row in table.rows:
                    row_text = ' '.join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                    if row_text:
                        blocks.append(row_text)

            full_text = '\n\n'.join(blocks)

            # Parse questions from constructed blocks
            self.questions_data = self._parse_text_questions(full_text)

            logger.debug(f"WordParser: parsed {len(self.questions_data)} questions from {self.import_session.file.name}")
            return self.questions_data
            
        except Exception as e:
            logger.error(f"Error parsing Word document: {e}")
            self.errors.append(f"Error parsing Word document: {e}")
            return []
    
    def _parse_text_questions(self, text: str) -> List[Dict[str, Any]]:
        """Parse questions from plain text"""
        questions = []
        
        # Split by question numbers (1., 2., etc.) or Question patterns
        question_pattern = r'(?:^|\n)(?:Question\s+)?(\d+)\.?\s*(.+?)(?=(?:^|\n)(?:Question\s+)?\d+\.|\Z)'
        matches = re.findall(question_pattern, text, re.MULTILINE | re.DOTALL)
        
        for match in matches:
            question_num, question_content = match
            question_data = self._parse_single_question(question_content.strip())
            if question_data:
                questions.append(question_data)
        
        # If no numbered questions found, try to split by double newlines
        if not questions:
            sections = text.split('\n\n')
            for section in sections:
                section = section.strip()
                if len(section) > 10:  # Minimum question length
                    question_data = self._parse_single_question(section)
                    if question_data:
                        questions.append(question_data)
        
        return questions
    
    def _parse_single_question(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse a single question from text content"""
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        if not lines:
            return None
        
        question_text = lines[0]
        question_data = {
            'text': question_text,
            'type': 'sa',  # Default to short answer
            'choices': []
        }
        
        # Check if it's a multiple choice question
        choice_pattern = r'^[A-F][\.\)]\s*(.+)'
        choices = []
        correct_answers = []
        
        for line in lines[1:]:
            choice_match = re.match(choice_pattern, line)
            if choice_match:
                choice_letter = line[0].upper()
                choice_text = choice_match.group(1)
                
                # Check if this choice is marked as correct (*, ✓, or CORRECT)
                is_correct = bool(re.search(r'[\*✓]|CORRECT|RIGHT', choice_text, re.IGNORECASE))
                if is_correct:
                    choice_text = re.sub(r'[\*✓]|(CORRECT|RIGHT)', '', choice_text, flags=re.IGNORECASE).strip()
                    correct_answers.append(choice_letter)
                
                choices.append({
                    'letter': choice_letter,
                    'text': choice_text,
                    'is_correct': is_correct
                })
        
        # If we found choices, it's an MCQ
        if choices:
            question_data['type'] = 'mcq'
            question_data['choices'] = choices
        
        # Check for True/False questions
        if re.search(r'\b(true|false)\b', question_text, re.IGNORECASE):
            question_data['type'] = 'tf'
        
        return question_data

class PDFParser(QuestionParser):
    """Parser for PDF documents"""
    
    def parse(self) -> List[Dict[str, Any]]:
        if not PDF_AVAILABLE:
            raise ImportError("PyPDF2 is required for PDF parsing")
        
        try:
            # Reset file pointer to beginning before reading
            self.import_session.file.seek(0)
            # Read the PDF
            file_content = self.import_session.file.read()
            pdf_reader = PyPDF2.PdfReader(BytesIO(file_content))
            
            # Extract text from all pages
            text_content = []
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text.strip():
                    text_content.append(page_text)
            
            # Parse questions from extracted text
            full_text = '\n'.join(text_content)
            word_parser = WordParser(self.import_session)
            self.questions_data = word_parser._parse_text_questions(full_text)
            return self.questions_data
            
        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            self.errors.append(f"Error parsing PDF: {e}")
            return []

class ExcelParser(QuestionParser):
    """Parser for Excel files (.xlsx)"""
    
    def parse(self) -> List[Dict[str, Any]]:
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas is required for Excel parsing")
        
        try:
            # Reset file pointer to beginning before reading
            self.import_session.file.seek(0)
            # Read the Excel file
            file_content = self.import_session.file.read()
            df = pd.read_excel(BytesIO(file_content))
            
            # Expected columns: question, type, topic, bloom_level, difficulty, points, choice_a, choice_b, choice_c, choice_d, correct_answer
            questions = []
            
            for index, row in df.iterrows():
                try:
                    question_data = {
                        'text': str(row.get('question', '')).strip(),
                        'type': str(row.get('type', 'sa')).lower(),
                        'topic': str(row.get('topic', '')).strip() if pd.notna(row.get('topic')) else None,
                        'bloom_level': str(row.get('bloom_level', '')).strip() if pd.notna(row.get('bloom_level')) else None,
                        'difficulty': int(row.get('difficulty', 3)) if pd.notna(row.get('difficulty')) else 3,
                        'points': float(row.get('points', 1.0)) if pd.notna(row.get('points')) else 1.0,
                        'tags': str(row.get('tags', '')).strip() if pd.notna(row.get('tags')) else '',
                    }
                    
                    # Handle multiple choice options
                    if question_data['type'] == 'mcq':
                        choices = []
                        correct_answer = str(row.get('correct_answer', 'A')).upper().strip()
                        
                        for letter in ['A', 'B', 'C', 'D', 'E', 'F']:
                            choice_col = f'choice_{letter.lower()}'
                            if choice_col in df.columns and pd.notna(row.get(choice_col)):
                                choice_text = str(row[choice_col]).strip()
                                if choice_text:
                                    choices.append({
                                        'letter': letter,
                                        'text': choice_text,
                                        'is_correct': letter == correct_answer
                                    })
                        question_data['choices'] = choices
                    
                    if question_data['text']:  # Only add if question text is not empty
                        questions.append(question_data)
                        
                except Exception as e:
                    logger.error(f"Error parsing row {index}: {e}")
                    self.errors.append(f"Error parsing row {index + 1}: {e}")
            
            self.questions_data = questions
            return questions
            
        except Exception as e:
            logger.error(f"Error parsing Excel file: {e}")
            self.errors.append(f"Error parsing Excel file: {e}")
            return []

class CSVParser(QuestionParser):
    """Parser for CSV files"""
    
    def parse(self) -> List[Dict[str, Any]]:
        if not PANDAS_AVAILABLE:
            raise ImportError("pandas is required for CSV parsing")
        
        try:
            # Reset file pointer to beginning before reading
            self.import_session.file.seek(0)
            # Read the CSV file
            file_content = self.import_session.file.read()
            df = pd.read_csv(BytesIO(file_content))
            
            # Use the same logic as Excel parser
            excel_parser = ExcelParser(self.import_session)
            # Manually set the dataframe
            excel_parser.df = df
            return excel_parser.parse()
            
        except Exception as e:
            logger.error(f"Error parsing CSV file: {e}")
            self.errors.append(f"Error parsing CSV file: {e}")
            return []

def get_parser(import_session: QuestionImport) -> QuestionParser:
    """Factory function to get the appropriate parser"""
    file_name = import_session.file.name.lower()
    
    if file_name.endswith('.docx'):
        return WordParser(import_session)
    elif file_name.endswith('.pdf'):
        return PDFParser(import_session)
    elif file_name.endswith('.xlsx'):
        return ExcelParser(import_session)
    elif file_name.endswith('.csv'):
        return CSVParser(import_session)
    else:
        raise ValueError(f"Unsupported file format: {file_name}")

def process_import(import_session: QuestionImport) -> Tuple[int, int]:
    """Process a question import session"""
    try:
        import_session.status = 'processing'
        import_session.save()
        
        # Get appropriate parser
        parser = get_parser(import_session)
        
        # Parse the file
        questions_data = parser.parse()
        
        # Save questions to database
        imported_count, failed_count = parser.save_questions()
        
        return imported_count, failed_count
        
    except Exception as e:
        logger.error(f"Error processing import: {e}")
        import_session.status = 'failed'
        import_session.error_log = str(e)
        import_session.save()
        return 0, 0