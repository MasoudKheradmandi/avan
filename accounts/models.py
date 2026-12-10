from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from config.jalali import JalaliDateField, JalaliDateTimeField, jalali_now

from .validators import normalize_phone, validate_iran_phone


class UserManager(BaseUserManager):
    """Custom manager for phone-authenticated users."""

    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('Phone number is required.')
        normalized = normalize_phone(phone)
        validate_iran_phone(normalized)
        user = self.model(phone=normalized, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(phone, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Store user identified by Iranian mobile phone number."""

    phone = models.CharField(
        max_length=15,
        unique=True,
        validators=[validate_iran_phone],
    )
    full_name = models.CharField(max_length=120, blank=True)
    birth_date = JalaliDateField(blank=True, null=True, verbose_name='تاریخ تولد')
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    last_login = JalaliDateTimeField('last login', blank=True, null=True)
    date_joined = JalaliDateTimeField(default=jalali_now)

    objects = UserManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ('-date_joined',)

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.full_name} ({self.phone})' if self.full_name else self.phone
