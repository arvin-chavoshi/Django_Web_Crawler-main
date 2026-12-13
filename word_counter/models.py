from django.db import models

class Mail(models.Model):
    url = models.URLField(max_length=252, blank=False)
    words = models.TextField(max_length=7000, blank=True, null=True)
    content_hash = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True) 
    updated_at = models.DateTimeField(auto_now=True)      
    class Meta:
        ordering = ['-created_at']  
        verbose_name = 'Sentence'
        verbose_name_plural = 'Sentences'

    def __str__(self):
        return f"{self.url} -  {self.created_at}"

class CrawlJob(models.Model):
    STATUS = [("pending","Pending"),("running","Running"),("completed","Completed"),("failed","Failed")]

    url = models.URLField(max_length=252)
    mail = models.ForeignKey(Mail,on_delete=models.SET_NULL, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    error_message = models.TextField(blank=True, null=True)
    answer = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(blank=True, null=True)
    finished_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.url} - {self.status} - {self.created_at}"

class MailHistory(models.Model):
    mail = models.ForeignKey(
        Mail,
        on_delete=models.CASCADE,
    )
    words = models.TextField(max_length=7000, blank=True, null=True)
    content_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.mail.url} - {self.content_hash}"