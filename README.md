# Projet Carson

Carson est un agent IA local hybride conçu pour fonctionner en tandem avec ChatGPT.

Son but :
- Fournir une mémoire longue, locale, sécurisée
- Gérer la continuité de projets complexes
- Stocker les règles, protocoles, logs et évolutions
- Permettre une interaction fluide avec ChatGPT via un protocole défini

Le projet Carson se veut évolutif, transparent, et piloté par l'utilisateur.

## Composition

- `00_ARCHITECTURE/` : Protocoles de dialogue, structures de données, règles
- `01_CARSON_CORE/` : Code source du moteur Carson
- `02_MEMOIRE/` : Historique des échanges et logs
- `03_GPT_INTERACTION/` : Interface de communication vers ChatGPT
- `04_PROJETS/` : Espaces dédiés aux projets gérés par Carson

---

## Lancement
Activez l'environnement Python, puis lancez Carson avec :

python 01_CARSON_CORE/carson.py


---

## État actuel : Version 0.1 (base fonctionnelle sans LLM)

