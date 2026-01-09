


class DatabaseRouter(object):
    def db_for_read(self, model, **hints):
        if model._meta.app_label in ['contenttypes', 'sessions', 'django_migrations', 'auth', 'django_cache']:
            return 'contenttypes_session_db'
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label in ['contenttypes', 'sessions', 'django_migrations', 'auth', 'django_cache']:
            return 'contenttypes_session_db'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        if obj1._meta.app_label in ['contenttypes', 'sessions', 'django_migrations', 'auth', 'django_cache'] or \
                obj2._meta.app_label in ['contenttypes', 'sessions', 'django_migrations', 'auth', 'django_cache']:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label in ['contenttypes', 'sessions', 'django_migrations', 'auth', "django_cache"]:
            return db == 'contenttypes_session_db'
        return None






