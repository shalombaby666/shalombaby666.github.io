"""Synchronize existing resume formats and expose the churn dashboard aggregates."""
from pathlib import Path
import re, json, csv, sqlite3, html
from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
intro = 'Студент второго курса СЗИУ РАНХиГС, направление — бизнес-аналитика. Ищу стажировку или первую работу бизнес-аналитиком. Работаю с SQL и Python/pandas: проверяю данные, сравниваю показатели и разбираю бизнес-задачи. Капитан команды на двух хакатонах.'
replacements = {
 'Бизнес-аналитик / аналитик данных': 'Бизнес-аналитик · стажёр / junior',
 'Студент второго курса СЗИУ РАНХиГС, направление — бизнес-аналитика. Ищу стажировку или первую работу в бизнес-аналитике или анализе данных. Был капитаном команды на двух хакатонах. Английский — B2.': intro,
 'Разрабатывал ML-модель и бэкенд сайта. Командный результат — прототип подачи кредитной заявки и рабочего места сотрудника.': 'Разрабатывал ML-модель и бэкенд кредитного кабинета. Команда собрала прототип: подача заявки клиентом, проверки и обработка сотрудником.',
 '<strong>Вывод:</strong> качество модели и правила принятия решения нужно проверять отдельно. Прототип не подтверждает точность скоринга или готовность к выдаче кредитов.': 'Кейс показывает путь заявки и разделение клиентского и внутреннего сценариев. Качество скоринга отдельно не подтверждено.',
 'Занимался ML, данными и организацией командной работы. Команда создала прототип расчёта материалов для ремонта; на сайте есть демонстрация.': 'Занимался ML, данными и организацией команды. Командный результат — прототип расчёта материалов для ремонта и подбора товаров из каталога.',
 '<strong>Вывод:</strong> смета зависит от полноты каталога и правил совместимости. Для проверки расчёта важны состав корзины и исходные допущения.': 'В портфолио доступны демонстрация и продолжение FeedCalc: импорт каталога, состав сметы и проверка расчётов на тестовых товарах.',
 'Учебная работа на Loginom; в портфолио — независимый пересчёт на Python. 270 товаров: 19 / 45 / 206 в группах A / B / C. При учёте всех 12 месяцев все товары попали в Z.': 'Учебный анализ 270 товаров в Loginom, дополненный пересчётом в Python. Проверены группы A / B / C: 19 / 45 / 206 товаров.',
 '<strong>Вывод:</strong> период агрегации меняет классификацию. Для решений о запасах нужны остатки, маржа и сроки поставок.': 'При учёте всех 12 месяцев каждый товар попал в Z. Показано, как агрегация меняет выводы; для решения о запасах нужны остатки и маржа.',
 'Был капитаном команды на двух хакатонах. Есть опыт организации командной работы в условиях ограниченного времени.': 'Капитан команды на двух хакатонах: организация совместной работы над прототипами в ограниченное время.',
 'SQL-модель продаж, анализ оттока клиентов, проверка банковских показателей и ML-кейс возврата пользователей.': 'SQL-модель продаж, анализ оттока 10 000 клиентов и ML-кейс возврата пользователей.',
 'HTML / CSS — хороший уровень. Java / C# — рабочий уровень, практики меньше. R / dplyr / ggplot2 — учебные задачи.': 'HTML / CSS, JavaScript — браузерные проекты. Java / C# — учебная практика. R / dplyr / ggplot2 — анализ таблиц и графики.',
 'SQL, Python, HTML / CSS — хороший уровень. Java / C# — рабочий уровень, практики меньше. Английский — B2.': 'HTML / CSS, JavaScript — браузерные проекты. Java / C# — учебная практика. Английский — B2.'
}
audit = '<article class="project"><h3><a href="https://shalombaby666.github.io/#project=bank-audit">Сверка банковских показателей</a></h3><p>Сопоставлены 28 пар значений на листах учебного Excel. Найдены семь расхождений; прогнозы отделены от фактических рядов.</p><p>Для одной контрольной точки проверен источник Банка России. В кейсе предложен единый реестр показателей, дат, единиц и источников.</p><small>Excel · контроль качества данных · проверка источников</small></article>'
for name in ['resume.html', 'resume-simple.html']:
    p = ROOT / name
    s = p.read_text(encoding='utf-8')
    for old, new in replacements.items():
        s = s.replace(old, new)
    if 'Сверка банковских показателей</a></h3>' not in s:
        s = s.replace('<h2>Организация и коммуникация</h2>', audit + '<h2>Организация и коммуникация</h2>')
    s = s.replace('Денис Петров — бизнес-аналитик и аналитик данных', 'Денис Петров — бизнес-аналитик')
    if 'resume-print-fit' not in s:
        s = s.replace('</head>', '<style id="resume-print-fit">@media print{.sheet{line-height:1.45}.sheet footer{margin-top:8px}}</style></head>')
    p.write_text(s, encoding='utf-8')
main = re.search(r'<main class="sheet">.*?</main>', (ROOT/'resume.html').read_text(encoding='utf-8'), re.S).group()
p = ROOT/'print-data.js'
suffix = p.read_text(encoding='utf-8').split('export const certificates=', 1)[1]
p.write_text('export const resumeMarkup='+json.dumps(main, ensure_ascii=False)+';\nexport const certificates='+suffix, encoding='utf-8')
# Keep current Word page setup/styles while rebuilding the matching single-column content.
from html.parser import HTMLParser
class Blocks(HTMLParser):
    def __init__(self): super().__init__(); self.blocks=[]; self.tag=None; self.buf=[]
    def handle_starttag(self, tag, attrs):
        if tag in ['h1','h2','h3','p','small']: self.tag=tag; self.buf=[]
        if tag=='br': self.buf.append(' ')
    def handle_data(self, data):
        if self.tag: self.buf.append(data)
    def handle_endtag(self, tag):
        if tag==self.tag:
            self.blocks.append((tag, ''.join(self.buf))); self.tag=None
word_main = re.sub(r'(<div class="layout">)(<aside>.*?</aside>)(<section>.*?</section>)', r'\1\3\2', main, flags=re.S)
parser=Blocks(); parser.feed(word_main.replace('<div class="links">','<p>').replace('</a></div><p class="availability">','</a></p><p class="availability">'))
for name in ['denis-resume-editable.docx','denis-resume.docx']:
    doc=Document(ROOT/name)
    body=doc._element.body
    for child in list(body):
        if not child.tag.endswith('}sectPr'): body.remove(child)
    for tag,text in parser.blocks:
        if text.startswith('Портфолио'):
            text='dpetrov-25@ranepa.ru; Telegram: @shalombaby777; портфолио: shalombaby666.github.io'
        p=doc.add_paragraph(text)
        p.paragraph_format.space_after=Pt(3)
        p.paragraph_format.keep_with_next=tag in ['h1','h2','h3']
        p.paragraph_format.line_spacing=1.05
        for r in p.runs:
            r.font.name='Arial'; r.font.size=Pt({'h1':22,'h2':11,'h3':10,'small':8}.get(tag,9))
            r.bold=tag in ['h1','h2','h3']
    doc.save(ROOT/name)
# Clarify the same verified role in the catalog.
p=ROOT/'projects.js'; s=p.read_text(encoding='utf-8')
s=s.replace('Командный проект; личный вклад уточняется.', 'Разработка ML-модели и бэкенда; командный прототип кредитного кабинета.')
p.write_text(s, encoding='utf-8')
p=ROOT/'index.html'; s=p.read_text(encoding='utf-8')
s=s.replace('Ищу стажировку или первую работу бизнес-аналитиком или аналитиком данных. В портфолио — разборы бизнес-задач, процессов и данных. Использую SQL, Python/pandas и DataLens.', 'Ищу стажировку или первую работу бизнес-аналитиком. Проверяю данные, сравниваю показатели и разбираю процессы. В портфолио — SQL, Python/pandas, аналитические отчёты и командные прототипы.')
s=s.replace('Игры, данные, автоматизация и командные прототипы. Открывайте проекты и пробуйте демо.', 'Бизнес-аналитика: проверка данных, SQL, Python, разборы процессов и командные прототипы.')
s=s.replace('print-data.js?v=availability22','print-data.js?v=analyst26')
p.write_text(s,encoding='utf-8')
p=ROOT/'print.js'; p.write_text(p.read_text(encoding='utf-8').replace('print-data.js?v=availability22','print-data.js?v=analyst26'),encoding='utf-8')

# Publish the exact existing grouped data, not invented customer-level records.
p=ROOT/'dashboards/bank-churn.html'; s=p.read_text(encoding='utf-8')
cells=json.loads(re.search(r'const CELLS = (\[.*?\]);',s).group(1))
out=ROOT/'dashboards/data'; out.mkdir(exist_ok=True)
with (out/'bank-churn-aggregates.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f, fieldnames=['geo','gender','active','prod','age','n','x']); w.writeheader(); w.writerows(cells)
def sql_value(v): return str(v) if isinstance(v,int) else "'"+v.replace("'","''")+"'"
sql='-- SQLite. Exact grouped cells from the existing dashboard; not individual clients.\nBEGIN;\nCREATE TABLE churn_cells (geo TEXT NOT NULL, gender TEXT NOT NULL, active INTEGER CHECK(active IN (0,1)), prod INTEGER CHECK(prod BETWEEN 1 AND 4), age TEXT NOT NULL, n INTEGER CHECK(n>0), x INTEGER CHECK(x>=0 AND x<=n), PRIMARY KEY(geo,gender,active,prod,age));\n'
sql+='INSERT INTO churn_cells VALUES\n'+',\n'.join('('+','.join(sql_value(c[k]) for k in ['geo','gender','active','prod','age','n','x'])+')' for c in cells)+';\nCOMMIT;\n'
sql+='-- Overall churn rate, weighted by clients.\nSELECT SUM(n) AS clients, SUM(x) AS exited, ROUND(100.0*SUM(x)/SUM(n),2) AS churn_pct FROM churn_cells;\n'
sql+="-- Candidate pilot segment; descriptive association, not causal effect.\nSELECT SUM(n) AS clients, SUM(x) AS exited, ROUND(100.0*SUM(x)/SUM(n),2) AS churn_pct FROM churn_cells WHERE active=0 AND age IN ('41–50','51–60');\n"
(out/'bank-churn.sql').write_text(sql,encoding='utf-8')
db=sqlite3.connect(':memory:'); db.executescript(sql)
assert db.execute('SELECT SUM(n),SUM(x) FROM churn_cells').fetchone()==(10000,2037)
assert db.execute("SELECT SUM(n),SUM(x) FROM churn_cells WHERE active=0 AND age IN ('41–50','51–60')").fetchone()==(1562,798)
s=s.replace('Фильтры меняют все показатели ниже.', 'Фильтры меняют KPI, графики и таблицу. Выводы и план проверки ниже относятся ко всей базе.')
brief='''<section class="card insights" aria-labelledby="pilot-title"><h2 id="pilot-title">Как проверить гипотезу удержания</h2><p>Вопрос: какой сегмент стоит изучить первым? Неактивные клиенты 41–60 лет — 1 562 человека (15,6% базы), из них ушли 798 (51,1% сегмента и 39,2% всех уходов).</p><p>Следующий шаг: выяснить причины ухода через обращения и интервью. Затем случайно разделить подходящих клиентов на контрольную и тестовую группы. Основная метрика — разница доли уходов за одинаковый период; дополнительно — стоимость удержания, маржа и жалобы. Размер выборки и период определяются до запуска.</p><p>Сегмент выделен на всей учебной базе: это исследовательская гипотеза, которую нужно проверить на новых данных. Эффект программы удержания по этому набору не измерен.</p><p><a href="data/bank-churn-aggregates.csv" download>Скачать агрегаты CSV</a> · <a href="data/bank-churn.sql" download>Воспроизвести расчёт в SQLite</a></p><details><summary>Как устроен расчёт</summary><p>Каждая строка CSV — сочетание страны, пола, активности, числа продуктов и возрастной группы. n — число клиентов, x — число уходов. Доля оттока = SUM(x) / SUM(n), а не среднее процентов строк. CSV и SQL воспроизводят сохранённые агрегаты дашборда; исходные записи клиентов в репозитории отсутствуют. По агрегатам нельзя проверить пропуски и дубли исходного файла.</p></details></section>'''
if 'pilot-title' not in s: s=s.replace('  <details class="card">',brief+'\n  <details class="card">',1)
s=s.replace('Возраст сильнее всего связан с уходом: в группе ', 'Среди возрастных групп с численностью от 200 клиентов самая высокая доля оттока — в группе ')
s=s.replace('не навязывают ли банку третий и четвёртый продукт.', 'чем отличаются клиенты с тремя и четырьмя продуктами.')
p.write_text(s,encoding='utf-8')
print('Synchronized HTML, print data, Word and catalog; verified SQLite totals: 10000/2037 and 1562/798.')
