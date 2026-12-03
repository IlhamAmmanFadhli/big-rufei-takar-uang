
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    model = User

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'is_staff',
        'is_active',
    )

    list_filter = (
        'role',
        'is_staff',
        'is_active',
    )

    fieldsets = UserAdmin.fieldsets + (
        ('Informasi Aplikasi', {
            'fields': (
                'role',
                'must_change_password',
            ),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {
            'classes': ('wide',),
            'fields': (
                'role',
                'must_change_password',
            ),
        }),
    )

    # Batasi akses perubahan hak istimewa.
    def get_fieldsets(self, request, obj=None):

        fieldsets = super().get_fieldsets(request, obj)

        if request.user.is_superuser:
            return fieldsets

        protected_fields = {
            'role',
            'must_change_password',
            'is_staff',
            'is_superuser',
            'groups',
            'user_permissions',
        }

        result = []

        for name, options in fieldsets:

            new_options = options.copy()

            fields = tuple(
                field
                for field in options.get('fields', ())
                if field not in protected_fields
            )

            if fields:
                new_options['fields'] = fields
                result.append((name, new_options))

        return result

    # Cegah perubahan akun Owner dan Superuser oleh Staff biasa.
    def has_change_permission(self, request, obj=None):

        if obj and not request.user.is_superuser:

            if obj.role == User.Role.OWNER or obj.is_superuser:
                return False

        return super().has_change_permission(request, obj)

    # Cegah penghapusan akun Owner dan Superuser oleh Staff biasa.
    def has_delete_permission(self, request, obj=None):

        if obj and not request.user.is_superuser:

            if obj.role == User.Role.OWNER or obj.is_superuser:
                return False

        return super().has_delete_permission(request, obj)

    # Paksa akun yang dibuat oleh Staff biasa menjadi Kasir.
    def save_model(self, request, obj, form, change):

        if not request.user.is_superuser:

            if change:

                original = User.objects.get(pk=obj.pk)

                obj.role = original.role
                obj.is_staff = original.is_staff
                obj.is_superuser = original.is_superuser
                obj.must_change_password = original.must_change_password

            else:

                obj.role = User.Role.KASIR
                obj.is_staff = False
                obj.is_superuser = False
                obj.must_change_password = True

        super().save_model(request, obj, form, change)
