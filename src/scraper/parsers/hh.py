import asyncio
from playwright.async_api import async_playwright
from asgiref.sync import sync_to_async
from bs4 import BeautifulSoup
from vacancie.models import Vacancy
import logging
import random
import re
import os
from .base import BaseParser 

logger = logging.getLogger(__name__)


class HHParser(BaseParser):
    source_name = "hh.ru"
    def run(self, *args, **kwargs):
        logger.info(f"[{self.source_name}] Запуск парсера HH...")
        asyncio.run(self._async_run(*args, **kwargs))
        logger.info(f"[{self.source_name}] Парсер HH завершил работу.")

    async def _async_run(self, *args, **kwargs):
        new = kwargs.get("new", False)
        temp_dir = os.path.join(os.getcwd(), "playwright_temp")
        os.makedirs(temp_dir, exist_ok=True)
        os.environ["TEMP"] = temp_dir
        os.environ["TMP"] = temp_dir
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"]
        )

        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1440, "height": 900},
            locale="ru-RU",
        )
        
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            Object.defineProperty(navigator, 'languages', {get: () => ['ru-RU', 'ru', 'en']});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
        """)

        async def _route_handler(route):
            url = route.request.url.lower()
            
            if "captcha" in url:
                await route.continue_()
                return

            blocked_domains = (
                "mc.yandex.ru", "top-fwz1.mail.ru", "vk.com", "hybrid.ai", 
                "mts.ru", "yadro.ru", "google-analytics", "googletagmanager",
                "api-maps.yandex.ru", "adfox"
            )
            if any(domain in url for domain in blocked_domains):
                await route.abort()
                return

            if route.request.resource_type in ("image", "media", "font", "stylesheet"):
                await route.abort()
                return

            await route.continue_()

        await context.route("**/*", _route_handler)
        
        page = await context.new_page()

        try:
            links = await self._get_vacancy_links(page, new=new)
            logger.info(f"Собрано ссылок: {len(links)}")

            external_ids = [link.split('/')[-1] for link in links]
            existing_ids = await sync_to_async(list)(
                Vacancy.objects.filter(
                    source=self.source_name,
                    external_id__in=external_ids
                ).values_list('external_id', flat=True)
            )
            if existing_ids:
                logger.info(f"Отфильтровано уже существующих вакансий: {len(existing_ids)}")
                links_to_parse = [link for link in links if link.split('/')[-1] not in existing_ids]
            else:
                links_to_parse = links

            for i, link in enumerate(links_to_parse, 1):
                logger.info(f"--- Вакансия {i} из {len(links_to_parse)} ---")
                details = await self._parse_vacancy_details(page, link)
                
                if details:
                    await sync_to_async(self.save)([details]) 
                    
                delay = random.uniform(4.0, 7.0)
                await asyncio.sleep(delay)

        finally:
            await browser.close()
            await playwright.stop()

    async def _get_vacancy_links(self, page, query="Python разработчик", area=1, max_pages=1000, new=False):
        links = set()
        page_num = 1
        period_param = "&search_period=1&order_by=publication_time" if new else ""
        start_url = f"https://hh.ru/search/vacancy?text={query}&area={area}&items_on_page=20{period_param}"
        
        await page.goto(start_url, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_selector('article[data-qa="vacancy-serp__vacancy"]', timeout=15000)
        
        while page_num <= max_pages:
            logger.info(f"Сбор ссылок со страницы {page_num}...")
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(random.uniform(2.0, 4.0))

            html = await page.content()
            soup = BeautifulSoup(html, "html.parser")
            
            cards = soup.find_all('article', {'data-qa': 'vacancy-serp__vacancy'})
            for card in cards:
                title_elem = card.find('a', {'data-qa': 'serp-item__title'})
                if title_elem and title_elem.get('href'):
                    links.add(title_elem['href'].split('?')[0])

            next_button = await page.query_selector('a[data-qa="pager-next"]')
            if not next_button:
                break
            
            try:
                await next_button.click()
                await page.wait_for_function("() => window.location.href.includes('page=')", timeout=15000)
                await page.wait_for_selector('article[data-qa="vacancy-serp__vacancy"]', timeout=15000)
                await asyncio.sleep(random.uniform(2.0, 4.0))
            except Exception as e:
                logger.error(f"Ошибка при переходе на следующую страницу: {e}")
                break
                
            page_num += 1

        return list(links)

    async def _parse_vacancy_details(self, page, url):
        try:
            await page.goto(url, wait_until="commit", timeout=30000)
            await page.wait_for_selector(
                'div[data-qa="vacancy-description"], h1[data-qa="vacancy-title"]',
                state="attached",
                timeout=10000
            )
            await page.evaluate("window.stop()")
            page_text = await page.content()
            soup = BeautifulSoup(page_text, "html.parser")

            title_elem = soup.find('h1', {'data-qa': 'vacancy-title'})
            if not title_elem: return None
            title = title_elem.get_text(strip=True)

            company_elem = soup.find('a', {'data-qa': 'vacancy-company-name'}) or soup.find('span', {'data-qa': 'bloko-header-2'})
            company = company_elem.get_text(strip=True) if company_elem else "Не указана"

            salary_elem = soup.find('span', {'data-qa': 'vacancy-salary-compensation-type-net'}) or soup.find('span', {'data-qa': 'vacancy-salary-compensation-type-gross'})
            salary_raw = salary_elem.get_text(strip=True) if salary_elem else ""
            salary_clean = super().clean_salary(salary_raw)
            salary_min, salary_max = super().extract_salary_numbers(salary_raw)

            exp_elem = soup.find('span', {'data-qa': 'vacancy-experience'})
            experience_text = exp_elem.get_text(strip=True) if exp_elem else "Не указан"
            experience_years = super().parse_experience_to_years(experience_text)

            city_elem = soup.find('div', {'data-qa': 'vacancy-address-with-map'})
            city = city_elem.get_text(strip=True) if city_elem else "Не указан"

            format_elem = soup.find('div', {'data-qa': 'work-formats-text'})
            work_format = ""
            if format_elem:
                dd = format_elem.find('dd')
                work_format = dd.get_text(strip=True) if dd else format_elem.get_text(strip=True)
            is_remote = "удалённо" in work_format.lower() or "удаленно" in work_format.lower()

            desc_elem = soup.find('div', {'data-qa': 'vacancy-description'})
            requirements, responsibilities, conditions, desc = super().extract_sections_from_html(soup)
            description = desc if desc else (desc_elem.get_text(separator="\n", strip=True) if desc_elem else "")

            skills = []
            ul_skills = soup.find('ul', class_=re.compile(r'vacancy-skill-list'))
            
            if ul_skills:
                for li in ul_skills.find_all('li'):
                    label_div = li.find('div', class_=re.compile(r'magritte-tag__label'))
                    
                    if label_div:
                        raw_skill = label_div.get_text(separator=",", strip=True)
                    else:
                        raw_skill = li.get_text(separator=",", strip=True)
                    
                    for part in raw_skill.split(','):
                        clean_part = part.strip()
                        if clean_part and len(clean_part) > 1:
                            skills.append(clean_part)
            
            skills = list(dict.fromkeys(skills))

            return {
                "external_id": url.split('/')[-1],
                "title": title,
                "company_name": company,
                "city": city,
                "description": description,
                "requirements": requirements,
                "responsibilities": responsibilities,
                "conditions": conditions,
                "salary_min": salary_min,
                "salary_max": salary_max,
                "is_remote": is_remote,
                "experience_years_min": experience_years,
                "skills": skills,
            }
        except Exception as e:
            logger.error(f"Ошибка парсинга {url}: {e}")
            return None