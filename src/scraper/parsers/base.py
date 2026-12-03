from vacancy.models import Vacancy, Skill, build_content_hash
from abc import ABC, abstractmethod
import re
import copy
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)
User = get_user_model()


class BaseParser(ABC):
    @abstractmethod
    def run(self, *args, **kwargs):
        pass

    def save(self, vacancies_data):
        saved_count = 0

        system_employer, _ = User.objects.get_or_create(
            username="hh_bot",
            defaults={
                "role": User.Role.EMPLOYER,
                "role_selected": True,
                "email": "hh@pywork.local",
                "is_active": False,
            }
        )

        for data in vacancies_data:
            try:
                external_id = data['external_id']
                defaults = {
                    'employer': system_employer,
                    'title': data['title'],
                    'description': data.get('description', ''),
                    "requirements": data.get('requirements', ''),
                    "responsibilities": data.get('responsibilities', ''),
                    "conditions": data.get('conditions', ''),
                    'company_name': data.get('company_name', ''),
                    'city': data.get('city', ''),
                    'salary_min': data.get('salary_min'),
                    'salary_max': data.get('salary_max'),
                    'is_remote': data.get('is_remote', False),
                    'experience_years_min': data.get("experience_years_min"),
                    'status': Vacancy.Status.PUBLISHED,
                }
                content_hash = build_content_hash(
                    data['title'], data.get('company_name', '')
                )

                obj = Vacancy.objects.filter(
                    source=self.source_name, external_id=external_id
                ).first()
                created = False

                if obj is None:
                    # Вакансия уже встречалась в другом источнике — не плодим дубль
                    obj = Vacancy.objects.filter(content_hash=content_hash).first()
                    if obj is not None:
                        logger.info(
                            "[%s] Дубликат «%s» (%s) уже есть как %s:%s — обновляю существующую",
                            self.source_name, data['title'],
                            data.get('company_name', ''), obj.source, obj.external_id,
                        )

                if obj is None:
                    obj = Vacancy(source=self.source_name, external_id=external_id)
                    created = True

                for field, value in defaults.items():
                    setattr(obj, field, value)
                obj.save()

                skill_names = data.get('skills', [])
                if skill_names:
                    skill_objects = []
                    for skill_name in skill_names:
                        if not self.is_valid_skill(skill_name):
                            continue
                        
                        normalized_name = self.normalize_skill_name(skill_name)
                        if not normalized_name:
                            continue
                        
                        skill_obj = Skill.objects.filter(name__iexact=normalized_name).first()
                        if not skill_obj:
                            skill_obj = Skill.objects.create(
                                name=normalized_name, 
                                category=Skill.Category.TOOL
                            )
                        skill_objects.append(skill_obj)
                    
                    obj.skills.set(skill_objects)


                if created:
                    saved_count += 1
            except KeyError as e:
                logger.error(f"[{self.source_name}] Ошибка в данных: отсутствует ключ {e}")
            except Exception as e:
                logger.error(f"[{self.source_name}] Ошибка сохранения вакансии: {e}")
                
        return saved_count

    @staticmethod
    def clean_salary(raw_text):
        if not raw_text or raw_text == "Уровень дохода не указан":
            return "Уровень дохода не указан"
        
        text = raw_text.replace("\xa0", " ")
        text = re.sub(r'([a-zA-Zа-яА-Я])(\d)', r'\1 \2', text)
        text = re.sub(r'(\d)([a-zA-Zа-яА-Я₽$€])', r'\1 \2', text)
        text = text.replace(",", ", ")
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    @staticmethod
    def extract_salary_numbers(raw_text):
        if not raw_text:
            return None, None
        numbers = re.findall(r'\d[\d\s]*\d|\d', raw_text.replace("\xa0", " "))
        numbers = [int(n.replace(" ", "")) for n in numbers if n.replace(" ", "").isdigit()]
        if len(numbers) >= 2:
            return min(numbers), max(numbers)
        elif len(numbers) == 1:
            if "до" in raw_text.lower():
                return None, numbers[0]
            return numbers[0], None
        return None, None

    @staticmethod
    def extract_sections_from_html(soup):
        desc_elem = soup.find('div', {'data-qa': 'vacancy-description'})
        if not desc_elem:
            return "", "", "", ""

        import copy
        desc_analysis = copy.deepcopy(desc_elem)
        desc_clean = copy.deepcopy(desc_elem)

        patterns = {
            'requirements': r'^(требования|что мы ждем|что важно|чего мы ждем|ожидания)',
            'responsibilities': r'^(обязанности|чем предстоит заниматься|что предстоит делать|задачи|что нужно делать)',
            'conditions': r'^(условия|мы предлагаем|что мы предлагаем|условия работы)',
        }

        sections = {'requirements': [], 'responsibilities': [], 'conditions': []}
        current_section = None

        for element in desc_analysis.find_all(['p', 'li', 'h3', 'h4', 'strong']):
            if element.name in ('h3', 'h4', 'strong'):
                text = element.get_text(strip=True).lower()
                is_header = False
                for section, pattern in patterns.items():
                    if re.search(pattern, text):
                        current_section = section
                        is_header = True
                        break
                if is_header:
                    continue
            
            if current_section and element.name in ('p', 'li'):
                if element.find(['p', 'li']):
                    continue
                
                clean_text = element.get_text(separator=" ", strip=True)
                if clean_text and not clean_text.endswith(':') and len(clean_text) > 3:
                    sections[current_section].append(clean_text)

        result = {}
        for key, texts in sections.items():
            unique_texts = []
            for t in texts:
                if t not in unique_texts:
                    unique_texts.append(t)
            result[key] = "\n".join(unique_texts)

        elements_to_remove = []
        current_section_for_clean = None
        
        for element in desc_clean.find_all(['p', 'li', 'h3', 'h4', 'strong']):
            text = element.get_text(strip=True).lower()
            
            is_header = False
            for section, pattern in patterns.items():
                if re.search(pattern, text):
                    current_section_for_clean = section
                    is_header = True
                    elements_to_remove.append(element)
                    break
            
            if is_header:
                continue

            if current_section_for_clean:
                elements_to_remove.append(element)

        for elem in elements_to_remove:
            if elem.parent:
                elem.decompose()

        clean_description = desc_clean.get_text(separator="\n", strip=True)
        clean_description = re.sub(r'\n\s*\n', '\n\n', clean_description).strip()

        return result['requirements'], result['responsibilities'], result['conditions'], clean_description
   
    @staticmethod
    def parse_experience_to_years(exp_text):
        if not exp_text or exp_text == "Не указан":
            return None
        
        text = exp_text.lower().replace("–", "-").replace("—", "-")
        
        if any(w in text for w in ["без опыта", "нет опыта", "не требуется", "не нужен"]):
            return 0
        
        match = re.search(r'\d+', text)
        if match:
            return int(match.group())
        
        return None

    @staticmethod
    def is_valid_skill(skill_name):
        if not skill_name:
            return False
        
        skill_name = skill_name.strip()
        
        if len(skill_name) > 30:
            return False
        
        clean = skill_name.rstrip('.,;:')
        
        if not re.search(r'[a-zA-Zа-яА-Я]', clean):
            return False
        
        stop_words = (
            "навыки ", "опыт ", "знание ", "умение ", "понимание ",
            "работа с ", "работы с ", "владение ", "владения ",
            "желание ", "готовность ", "способность ",
        )
        lower = clean.lower()
        for stop in stop_words:
            if lower.startswith(stop):
                return False
        
        words_count = len(clean.split())
        if words_count > 4:
            return False
        
        if re.search(r'[.,;:!?]{2,}', clean):
            return False
        
        return True

    @staticmethod
    def normalize_skill_name(skill_name):
        if not skill_name:
            return ""
        
        skill_name = skill_name.strip()
        if not skill_name:
            return ""

        exceptions = {
            "fastapi": "FastAPI",
            "postgresql": "PostgreSQL",
            "mysql": "MySQL",
            "mongodb": "MongoDB",
            "graphql": "GraphQL",
            "javascript": "JavaScript",
            "typescript": "TypeScript",
            "nodejs": "Node.js",
            "node.js": "Node.js",
            "ios": "iOS",
            "macos": "macOS",
            "github": "GitHub",
            "gitlab": "GitLab",
            "rabbitmq": "RabbitMQ",
            "kubernetes": "Kubernetes",
            "k8s": "K8s",
            "ci/cd": "CI/CD",
            "html": "HTML",
            "css": "CSS",
            "sql": "SQL",
            "nosql": "NoSQL",
            "rest": "REST",
            "grpc": "gRPC",
            "openai": "OpenAI",
            "pytorch": "PyTorch",
            "tensorflow": "TensorFlow",
            "numpy": "NumPy",
            "pandas": "Pandas",
            "scikit-learn": "Scikit-learn",
            "rag": "RAG",
            "llm": "LLM",
            "nlp": "NLP",
            "cv": "CV",
            "ui": "UI",
            "ux": "UX",
            "c++": "C++",
            "c#": "C#",
            "c": "C",
        }

        lower_name = skill_name.lower()
        if lower_name in exceptions:
            return exceptions[lower_name]

        return skill_name[0].upper() + skill_name[1:]