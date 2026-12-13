from celery import shared_task
import logging
from django.utils import timezone
from .models import CrawlJob
import re
from .models import Mail

@shared_task
def crawl_url(job_id):
    result = []
    answer = ""
    try :
        from .views import (
            get_page_text,
            normalize_url,
            hashing,
            check_hashing,
            extract_key_sentences,
        )
        get_job = CrawlJob.objects.get(id=job_id)
        get_job.status = "running"
        get_job.started_at = timezone.now()
        get_job.save()
        
        url = get_job.url
        page_text = get_page_text(url)

        if page_text == "Crawling this URL is not allowed by robot.txt" or page_text == "Unable to access robots.txt":
            get_job.status = "failed"
            get_job.error_message = page_text
            get_job.finished_at = timezone.now()
            get_job.save()
            return None

        elif not page_text:
            answer = """ **خطا در دریافت محتوا**
                    ممکن است دلایل زیر باعث این مشکل شده باشد:
                    • اتصال اینترنت خود را بررسی کنید
                    • وب‌سایت ممکن است موقتاً در دسترس نباشد
                    • آدرس URL را مجدداً بررسی کنید

                     لطفاً دوباره تلاش کنید. """
            get_job.status = "failed"
            get_job.error_message = answer
            get_job.finished_at = timezone.now()
            get_job.save()
            return None
        
        else :
            words = extract_key_sentences(page_text, 10)

            if words:
                answer = "\n"
                for i, sentence in enumerate(words, 1):
                    clean_sentence = re.sub(r'http\S+', '', sentence)
                    clean_sentence = re.sub(r'\s+', ' ', clean_sentence).strip()
                    result.append(clean_sentence)

                word_count = len(page_text.split())
                char_count = len(page_text)
                answer = f"---\n **آمار:** {word_count} کلمه | {char_count}  کاراکتر | خلاصه جملات کلیدی {len(result)}"
                get_job.answer = answer
                get_job.save()

            else :
                first_para = page_text.split('.')[:3]
                preview = '. '.join(first_para) + '.'
                result.append(preview)
                answer = f" **پیش‌نمایش خودکار (امکان استخراج خلاصه نبود):**\n\n{preview}\n\n---\n💡 صفحه مورد نظر ساختار استانداردی ندارد."
                get_job.answer = answer
                get_job.save()

            existing_mail = Mail.objects.filter(url=normalize_url(url=url)).first()
            if existing_mail:
                check = check_hashing(url, result)
                if check:
                    error_url = "url وارد شده قبلا ثبت شده است"
                    logging.warning(f"URL Already exists and content is unchanged {url}")
                    get_job.status = "failed"
                    get_job.mail = existing_mail
                    get_job.finished_at = timezone.now()
                    get_job.save()
                    return None
                            
                else :
                    success = "تغییرات جدید ذخیره شد"
                    logging.info(f"Content updated for url {url}")
                    get_job.status = "completed"
                    get_job.mail = existing_mail
                    get_job.finished_at = timezone.now()
                    get_job.save()
                    return None

            else :
                normal_url = normalize_url(url)
                result_hash = hashing("\n".join(result))
                new_mail = Mail.objects.create(url=normal_url, words=result, content_hash=result_hash)
                get_job.mail = new_mail
                get_job.status = "completed"
                get_job.finished_at = timezone.now()
                get_job.save()

    except CrawlJob.DoesNotExist:
        logging.error(f"Crawljob with id {job_id} does not exist")
        return None

    except Exception as e:
        get_job.status = "failed"
        get_job.finished_at = timezone.now()
        get_job.error_message = str(e)
        get_job.save()
        logging.exception("The mail is failed.")    