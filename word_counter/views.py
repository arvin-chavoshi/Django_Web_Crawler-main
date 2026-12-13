from django.shortcuts import render, get_object_or_404
from .forms import inputform
from .models import Mail, CrawlJob, MailHistory
import requests, re, time, hashlib, logging, csv, ast
from bs4 import BeautifulSoup
from collections import Counter
from urllib.parse import urlparse, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser
from rest_framework.viewsets import ModelViewSet
from .serializer import MailSerializer
from .pagination import MailPagination
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
from .filters import MailFilter
from django.utils import timezone
from django.http import HttpResponse, JsonResponse
from .tasks import crawl_url

logging.basicConfig(
    filename="crewler.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

#-------------------------- استخراج جملات کلیدی --------------------------#
def extract_key_sentences(text, num_sentences=4):
    """
    استخراج جملات کلیدی و مهم از متن (بدون نیاز به AI)
    """
    # تقسیم به جملات
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    # فیلتر جملات مفید (حداقل 40 و حداکثر 400 کاراکتر، بدون کلمات خاص)
    valid_sentences = []
    for sent in sentences:
        sent = sent.strip()
        # حذف جملات خیلی کوتاه، خیلی بلند، یا حاوی کاراکترهای خاص
        if 40 < len(sent) < 400 and not sent.startswith(('#', '-', '*', '|')):
            # حذف جملاتی که کلمات کلیدی مهم ندارند
            if any(word in sent.lower() for word in ['authentication', 'token', 'user', 'api', 'docker', 'container', 'service', 'platform', 'linux', 'server', 'application', 'deploy', 'manage', 'config']):
                valid_sentences.append(sent)
    
    # اگر با کلمات کلیدی چیزی پیدا نشد، از جملات اول استفاده کن
    if len(valid_sentences) < 3:
        valid_sentences = [s for s in sentences if 40 < len(s.strip()) < 400][:5]
    
    # امتیازدهی بر اساس طول و کلمات مهم
    important_words = ['authentication', 'authorization', 'token', 'user', 'permission', 'api', 'request', 
                       'docker', 'container', 'image', 'kubernetes', 'cluster', 'service', 'deployment',
                       'server', 'linux', 'ubuntu', 'centos', 'redhat', 'platform', 'infrastructure']
    
    sentence_scores = []
    for sent in valid_sentences:
        score = 0
        sent_lower = sent.lower()
        for word in important_words:
            if word in sent_lower:
                score += 3
        # جملات خیلی کوتاه یا خیلی بلند جریمه شوند
        word_count = len(sent.split())
        if 15 < word_count < 40:
            score += 2
        sentence_scores.append((sent, score))
    
    # انتخاب بهترین جملات
    sentence_scores.sort(key=lambda x: x[1], reverse=True)
    best_sentences = [sent for sent, score in sentence_scores[:num_sentences]]
    
    # مرتب‌سازی بر اساس ترتیب اصلی در متن
    ordered_sentences = [s for s in valid_sentences if s in best_sentences]

    return ordered_sentences


CRAWLER_USER_AGENT = "MyCrawler"

def check_robot(url):
    try :
        #-------------------- split and unsplit url --------------------------#
        url_split = urlsplit(url)
        base_url = urlunsplit((url_split.scheme, url_split.netloc, "", "", ""))
        
        #-------------------- url check robot --------------------------------#
        robot_url = f"{base_url}/robots.txt"
        robot = RobotFileParser()
        robot.set_url(robot_url)
        robot.read()

        is_allowed = robot.can_fetch(CRAWLER_USER_AGENT, url)
        logging.info(f"Crawling this url {url} allowed by robot.txt {is_allowed}")
        return is_allowed
    
    except Exception as e:
        logging.error(f"Robots : {e}")
        return None

def get_page_text(url):
    robot_status = check_robot(url)

    if robot_status is False:
        logging.warning("Crawling this url is not allowed by robot.txt")
        return "Crawling this URL is not allowed by robot.txt"

    if robot_status is None:
        return "Unable to access robots.txt"

    try:
        headers = {
            'User-Agent': CRAWLER_USER_AGENT,
        }

        for attempt in range(1,4):
            try :
                time.sleep(3)
                logging.info(f"starting request for {url} attempt {attempt}")
                    
                response = requests.get(
                    url,
                    timeout=15,
                    headers=headers
                ) 
                response.raise_for_status()
                logging.info(f"{url} status {response.status_code}")
                break

            except requests.exceptions.Timeout as e:
                logging.error(f"Reauest is time out {e}")
                continue

            except requests.exceptions.ConnectionError as e:
                logging.error(f"connection erron for {url} {e}")
                continue
            
            except Exception as e:
                logging.error(f"The reauests for url {url} is breaked {e}")
                return None
        else :
            return None


        response.raise_for_status()
        logging.info(f"{url} status {response.status_code}")

        soup = BeautifulSoup(response.content, 'html.parser')

        # حذف قسمت های غیرضروری
        unwanted_tags = [
            'script', 'style', 'nav', 'footer',
            'aside', 'header', 'meta', 'link',
            'form', 'button', 'noscript'
        ]

        for tag in soup(unwanted_tags):
            tag.decompose()

        # حذف کدهای برنامه نویسی برای جلوگیری
        # از ورود کدها به خلاصه
        for tag in soup(['pre', 'code']):
            tag.decompose()

        # پیدا کردن محتوای اصلی
        selectors = [
            'main',
            'article',
            '.document',
            '.content',
            '.main-content',
            '#content',
            '.post-content',
            '.entry-content'
        ]

        main_content = None

        for selector in selectors:
            main_content = soup.select_one(selector)

            if main_content:
                break

        if main_content:
            text = main_content.get_text(
                separator=' ',
                strip=True
            )
        else:
            text = soup.get_text(
                separator=' ',
                strip=True
            )

        # پاکسازی متن
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'¶', '', text)
        text = text.strip()

        return text

    except requests.exceptions.Timeout as e:
        logging.error(f"Error for url {url}: {e}")
        return None

    except requests.exceptions.ConnectionError as e:
        logging.error(f"Connection Error for url {url}: {e}")
        return None
    
    except requests.exceptions.HTTPError as e:
        logging.error(f"HTTPError for url {url} : {response.status_code} - {e}")
        return None

    except requests.exceptions.RequestException as e:
        logging.error(f"Request Error: {e}")
        return None


    except Exception as e:
        logging.exception(f"Unexpected Error: {e}")
        return None

#------------------ url split and unsplit --------------------#
def normalize_url(url):
    now_url = urlsplit(url)
    new_url = urlunsplit((now_url.scheme, now_url.netloc.lower(), now_url.path, now_url.query, ""))
    return new_url

#------------------ hashing url and check object hash and new url ----------------------#
def hashing(text):
    hashing_text = hashlib.sha256(text.encode()).hexdigest()
    return hashing_text

def check_hashing(url, result):
    get_object = Mail.objects.get(url=normalize_url(url=url))
    word = hashing("\n".join(result))
    
    if get_object.content_hash == word:
        return True
    
    else :
        MailHistory.objects.create(mail=get_object, words=get_object.words, content_hash=get_object.content_hash)
        Mail.objects.filter(url=normalize_url(url=url)).update(
            url=normalize_url(url=url),
            words=result,
            content_hash=word,
        )
        return False

def index(request):
    form = inputform()
    
    if request.method == "POST":
        url = request.POST.get('url')
        job = create_crawljob(url, None, "", "pending")

        check_crawl = crawl_url.delay(job.id)
        message = "درخواست خزش ثبت شد و در صف پردازش قرار گرفت"
        print(job.status)


        return render(request, "home.html", {"form" : form, "message" : message, "job_id" : job.id})    
    return render(request, 'home.html', {'form': form})


#------------------------- Mail Api ---------------------------#
class MailApi(ModelViewSet):

    queryset = Mail.objects.all().order_by("-created_at")
    serializer_class = MailSerializer
    pagination_class = MailPagination
    filter_backends = [SearchFilter,DjangoFilterBackend]
    search_fields = ['url']
    filterset_class = MailFilter


def send(request):
    job_id = request.GET.get("job_id")

    # اگر job_id وجود داشته باشد، فقط نتیجه همان خزش را نمایش بده
    if job_id:
        job = get_object_or_404(CrawlJob, id=job_id)
        result = []
        answer = ""

        if job.status == "completed":
            result = ast.literal_eval(job.mail.words)
            answer = job.answer

        return render(request, "send.html", {"job": job, "result": result, "answer": answer, "error": job.error_message,})

    # در غیر این صورت، رفتار قبلی API حفظ شود
    page = request.GET.get("page", 1)
    search = request.GET.get("search", "")
    created_after = request.GET.get("created_after")
    created_before = request.GET.get("created_before")

    try:
        response = requests.get("http://127.0.0.1:8000/api/mail/", params={"page": page, "search": search, "created_after": created_after, "created_before": created_before,}, timeout=10)
        response.raise_for_status()
        data = response.json()

        next_page = (data["next"].split("page=")[-1] if data["next"] and "page" in data["next"] else 2 if data["next"] else None)

        previous_page = (data["previous"].split("page=")[-1] if data["previous"] and "page" in data["previous"] else 1 if data["previous"] else None)

        return render(request, "send.html", {"mails": data["results"], "previous_page": previous_page, "next_page": next_page, "search": search, "created_after": created_after, "created_before": created_before,})

    except requests.RequestException as e:
        logging.error(f"failed: {e}")
        return render(request, "send.html", {"error": "url not found"})


def create_crawljob(url, mail, message, status):
    job = CrawlJob.objects.create(url=url, mail=mail, error_message=message, status=status)
    return job

def csv_file(request):
    mails = Mail.objects.all().order_by("-created_at","-id")
    response = HttpResponse(content_type="text/csv")
    response.write("\ufeff")
    response["Content-Disposition"] = 'attachment; filename="mails.csv"'
    writer = csv.writer(response)
    writer.writerow(["id","url","words","created_at"])
    for i in mails:
        writer.writerow([
            i.id,
            i.url,
            i.words,
            i.created_at
        ])
    return response

def json_file(request):
    mails = Mail.objects.all().order_by("-created_at","-id").values()
    response = JsonResponse(list(mails), safe=False)
    response["Content-Disposition"] = 'attachment; filename="mails.json"'
    return response

def check_obj(request, job_id):
    job = get_object_or_404(CrawlJob, id=job_id)

    data = {
        "status" : job.status,
        "message" : job.error_message if job.status == "failed" else "",
    }

    if job.status == "completed":
        result = ast.literal_eval(job.mail.words) if job.mail and job.mail.words else []
        data['result'] = result
        data['answer'] = job.answer 

    return JsonResponse(data)