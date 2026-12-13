from rest_framework.pagination import PageNumberPagination

class MailPagination(PageNumberPagination):
    page_size = 4