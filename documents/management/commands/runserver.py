from django.core.management.commands.runserver import Command as RunserverCommand


class Command(RunserverCommand):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.default_addr = '0.0.0.0'
        self.default_port = '8000'

