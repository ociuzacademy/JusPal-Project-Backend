from django.db import models

# Create your models here.

class tbl_admin(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Admin"
        verbose_name_plural = "Admins"

    def __str__(self):
        return self.name

# Alias for backwards compatibility
AdminLogin = tbl_admin


class Category(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Officer(models.Model):
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('other','Other')
    ]

    Fullname = models.CharField(max_length=50)
    Email = models.EmailField()
    Password = models.CharField(max_length=50)
    Phone = models.CharField(max_length=10)
    Gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    id_card = models.ImageField(null=True, blank=True, upload_to='id_cards/')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='officers')
    officer_id = models.CharField(max_length=255)
    profile = models.ImageField(null=True, blank=True, upload_to='profiles/')
    class Meta:
        verbose_name = "Officer"
        verbose_name_plural = "Officers"

    def __str__(self):
        return self.Fullname

# ==============================================================================
# Legal Awareness Content (managed by admin, read by app users)
# ==============================================================================

class ContentLanguage(models.TextChoices):
    ENGLISH = 'English', 'English'
    MALAYALAM = 'Malayalam', 'Malayalam'


class Article(models.Model):
    """A full written legal guide, e.g. 'What to do if you are falsely accused'."""
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True,
                            help_text="Auto-generated from the title; used in the app's article URL")
    summary = models.CharField(max_length=300, help_text="Short preview shown on article cards")
    content = models.TextField()
    cover_image = models.ImageField(upload_to='awareness/articles/', null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='articles')
    language = models.CharField(max_length=10, choices=ContentLanguage.choices,
                                default=ContentLanguage.ENGLISH)
    is_published = models.BooleanField(default=False)
    views = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'awareness_articles'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def _unique_slug(self):
        from django.utils.text import slugify
        base = slugify(self.title)[:200] or 'article'  # e.g. a Malayalam-only title slugifies to ''
        slug, n = base, 2
        while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f"{base}-{n}"
            n += 1
        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)


class FAQ(models.Model):
    """A short question and answer, e.g. 'Is legal aid really free?'."""
    question = models.CharField(max_length=300)
    answer = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='faqs')
    language = models.CharField(max_length=10, choices=ContentLanguage.choices,
                                default=ContentLanguage.ENGLISH)
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers are shown first")
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'awareness_faqs'
        ordering = ['order', 'id']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


class Infographic(models.Model):
    """An image that explains a legal topic visually, e.g. 'Steps to file an FIR'."""
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='awareness/infographics/')
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='infographics')
    language = models.CharField(max_length=10, choices=ContentLanguage.choices,
                                default=ContentLanguage.ENGLISH)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'awareness_infographics'
        ordering = ['-created_at']

    def __str__(self):
        return self.title
