from abc import ABC, abstractmethod


class BasePaymentProvider(ABC):
    """
    Interface abstraite pour les fournisseurs de paiement.
    Changer d'agrégateur = ajouter un fichier sans toucher au reste de l'application.
    """

    @abstractmethod
    def initiate(self, order, return_url):
        """
        Initie un paiement pour la commande donnée.
        Renvoie (Payment instance, checkout_url).
        """
        pass

    @abstractmethod
    def verify(self, transaction_id):
        """
        Vérifie l'état d'une transaction auprès de l'API de l'agrégateur.
        Renvoie un dictionnaire avec :
        {
            'status': 'reussi' | 'echoue' | 'en_attente' | 'annule',
            'amount': int,
            'currency': 'XOF',
            'ref': str (order_ref)
        }
        """
        pass

    @abstractmethod
    def parse_webhook(self, request):
        """
        Valide l'authenticité du webhook et extrait l'identifiant de transaction.
        Renvoie (is_valid, transaction_id, raw_payload)
        """
        pass
