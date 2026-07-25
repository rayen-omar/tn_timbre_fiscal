# -*- coding: utf-8 -*-
# Application automatique du timbre fiscal tunisien sur factures clients et fournisseurs.
# Utilise le moteur de taxe natif d'Odoo pour gérer l'ensemble des écritures et des totaux.
# Ajoute un commutateur d'activation/désactivation par document.
{
    'name': 'Timbre Fiscal - Facturation Tunisie',
    'summary': 'Application automatique du timbre fiscal sur factures clients et fournisseurs',
    'category': 'Accounting/Localizations',
    'author': 'BenAmor',
    'version': '19.0.1.0.0',
    'depends': ['account'],
    'data': [
        'data/account_account_data.xml',
        'views/res_config_settings_views.xml',
        'views/account_move_views.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
