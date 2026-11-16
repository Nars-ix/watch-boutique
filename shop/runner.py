from django.conf import settings
from django.test.runner import DiscoverRunner


class Py314DiscoverRunner(DiscoverRunner):
    """
    Runner compatible avec Python 3.14 qui garantit que si aucun label
    n'est spécifié, les tests de 'shop.tests' sont exécutés directement.
    """
    def __init__(self, *args, **kwargs):
        if kwargs.get('top_level') is None:
            kwargs['top_level'] = str(settings.BASE_DIR)
        super().__init__(*args, **kwargs)

    def build_suite(self, test_labels=None, **kwargs):
        if not test_labels:
            test_labels = ['shop.tests']
        elif test_labels == ['shop'] or test_labels == ('shop',):
            test_labels = ['shop.tests']
        return super().build_suite(test_labels, **kwargs)
