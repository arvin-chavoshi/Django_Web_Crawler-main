Django Web Crawler

A Django-based web crawler that extracts and analyzes webpage content, detects content changes, and processes crawling tasks asynchronously using Celery and Redis.

Features

- URL Normalization: Normalizes URLs and prevents duplicate entries.
- Robots.txt Compliance: Checks crawling permissions before accessing a website.
- Web Scraping: Extracts and cleans webpage text using Requests and BeautifulSoup.
- Content Analysis: Calculates word and character counts and extracts key sentences.
- Change Detection: Uses SHA-256 hashing to detect webpage content changes.
- Content History: Stores previous content versions when changes are detected.
- Error Handling: Handles request failures, timeouts, and retries.
- REST API: Supports URL search, date filtering, and pagination.
- Background Tasks: Uses Celery and Redis to process crawling jobs asynchronously.
- Job Tracking: Tracks crawling job status, results, and errors.
- Frontend Integration: Uses JavaScript polling to monitor background task progress and display results.

Technologies Used

- Python
- Django
- Django REST Framework
- Celery
- Redis
- SQLite
- Requests
- BeautifulSoup
- JavaScript
- HTML / CSS

Project Structure

Django_Web_Crawler/
├── core/
│   ├── celery.py
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── word_counter/
│   ├── migrations/
│   ├── templates/
│   ├── models.py
│   ├── tasks.py
│   ├── views.py
│   ├── serializer.py
│   └── ...
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore

Installation

1. Clone the repository:

git clone <repository-url>
cd Django_Web_Crawler

2. Create and activate a virtual environment:

python -m venv .venv

Windows PowerShell:

.venv\Scripts\Activate.ps1

3. Install dependencies:

pip install -r requirements.txt

Environment Configuration

Create a ".env" file in the project root and configure your Redis connection:

REDIS_HOST=your-redis-host
REDIS_PASSWORD=your-redis-password

Do not commit your ".env" file or expose your Redis credentials.

Database Setup

Apply database migrations:

python manage.py migrate

Running the Application

Start the Django development server:

python manage.py runserver

Start the Celery worker in a separate terminal:

celery -A core worker -l info --pool=solo --without-mingle --without-gossip --without-heartbeat

Make sure Redis is running and accessible before starting the Celery worker.

Database

The project uses SQLite as its default database.

Notes

- Redis is used as the Celery message broker.
- Crawling tasks run in the background, allowing the application to remain responsive.
- The ".env" file contains local configuration and must remain private.

License

This project is available for educational and development purposes.