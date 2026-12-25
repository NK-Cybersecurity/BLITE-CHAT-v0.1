"""BLITE CHAT (Blake Light Chat) · chat personnel entre amis, par Veilid. PROTOTYPE, jamais audité.

Lancer : py blite.py (Windows)   python3 blite.py (Linux, Mac)
Au premier lancement, il demande la permission d'installer ses bibliothèques dans son propre dossier. Il lui faut un nœud Veilid
sur le même ordinateur (127.0.0.1:5959). Il n'ouvre aucun port. Limites : LISEZ-MOI-TABARNAK.
"""
import sys
if __name__ == '__main__' and not sys.flags.isolated: sys.path.pop(0)       # pas de fichier piégé (json.py, segno.py…) chargé à partir du dossier où se trouve BLITE
import asyncio, base64, hashlib, json, os, pathlib, queue, re, secrets, shutil, smtplib, ssl, subprocess, tempfile, threading, time, unicodedata
from email.message import EmailMessage

VERSION = '0.3-prototype'
NOEUD = ('127.0.0.1', 5959)                      # cet ordinateur seulement, jamais une autre adresse
SYSTEME = {'win32': 'Windows', 'darwin': 'Mac'}.get(sys.platform, 'Linux')
MAISON = pathlib.Path.home()
DOSSIER = pathlib.Path(os.environ.get('BLITE_DOSSIER') or {'Windows': pathlib.Path(os.environ.get('LOCALAPPDATA', MAISON)) / 'BLITE',
                       'Mac': MAISON / 'Library/Application Support/BLITE', 'Linux': MAISON / '.local/share/blite'}[SYSTEME])


class Erreur(Exception):
    """Un refus à montrer tel quel à la personne."""


# ───────────────────────────── Langues : py blite.py lang=en ─────────────────────────────
# Le français sert de clé. Jamais traduits : les commandes, les 30 mots, les 8 mots de contrôle, et tout ce que les gens écrivent.
ANGLAIS = {
    # installation
    "Il faut Python 3.12.5 ou plus récent : https://www.python.org/downloads/": "You need Python 3.12.5 or newer: https://www.python.org/downloads/",
    'Il manque Tkinter. Installe-le puis relance :\n  sudo apt install python3-tk python3-venv': 'Tkinter is missing. Install it, then start again:\n  sudo apt install python3-tk python3-venv',
    'Il manque Tkinter. Installe-le puis relance :\n  brew install python-tk': 'Tkinter is missing. Install it, then start again:\n  brew install python-tk',
    'Il manque Tkinter : réinstalle Python depuis python.org.': 'Tkinter is missing: reinstall Python from python.org.',
    "Premier lancement sur {systeme}.\n\nJe dois télécharger ces bibliothèques depuis pypi.org et les mettre dans\n{env}\n\n{noms}\n\nContinuer ?":
        "First start on {systeme}.\n\nI need to download these libraries from pypi.org and put them in\n{env}\n\n{noms}\n\nContinue?",
    'Installation, une minute environ…': 'Installing, about a minute…',
    "L'installation a échoué. Vérifie Internet, puis relance.\n\n{e}": "The installation failed. Check your Internet connection, then start again.\n\n{e}",
    'BLITE CHAT est déjà ouvert.': 'BLITE CHAT is already open.',
    'BLITE ne roule pas sur un téléphone. Il lui faut un ordinateur Windows, Linux ou Mac.': 'BLITE does not run on a phone. It needs a Windows, Linux or Mac computer.',
    # essai entre deux ordinateurs
    'Essai de BLITE CHAT {version} sur {systeme}.': 'Testing BLITE CHAT {version} on {systeme}.',
    "1. Aucun nœud Veilid ne répond sur cet ordinateur (127.0.0.1:5959). C'est ça qui bloque : démarre le nœud, puis relance l'essai.":
        '1. No Veilid node answers on this computer (127.0.0.1:5959). This is the problem: start the node, then run the test again.',
    '1. Nœud Veilid {version} trouvé : {etat}, {pairs} voisins.': '1. Veilid node {version} found: {etat}, {pairs} peers.',
    "   Il n'est pas encore relié à Internet. Si ça reste comme ça, c'est la connexion ou le pare-feu de cet ordinateur.":
        "   It is not connected to the Internet yet. If it stays like this, it is this computer's connection or firewall.",
    "2. Le salon d'essai ne s'ouvre pas. C'est ça qui bloque. {e}": '2. The test room does not open. This is the problem. {e}',
    "2. Salon d'essai ouvert.": '2. Test room open.',
    "   Sur l'autre ordinateur, tape :\n\n   python3 blite.py essai {code}\n\n   (sous Windows : py blite.py …) J'attends l'autre 10 minutes.":
        '   On the other computer, type:\n\n   python3 blite.py essai {code}\n\n   (on Windows: py blite.py …) I wait 10 minutes for the other one.',
    "3. Rien reçu de l'autre ordinateur. Regarde ce que l'essai dit de son côté.": '3. Nothing received from the other computer. Look at what the test says over there.',
    "3. Je reçois l'autre ordinateur ({s} s), mais il ne reçoit pas le mien.": '3. I receive the other computer ({s} s), but it does not receive mine.',
    '3. Message reçu et réponse reçue ({s} s). Tout marche entre ces deux ordinateurs.': '3. Message received and answer received ({s} s). Everything works between these two computers.',
    # clés, mots, puce, compte
    'Il faut 28 caractères : 7 groupes de 4.': 'It takes 28 characters: 7 groups of 4.',
    'Il y a une faute de frappe.': 'There is a typo.',
    'Mot inconnu : {mot}': 'Unknown word: {mot}',
    'Il faut 30 mots, il y en a {n}.': 'It takes 30 words, there are {n}.',
    'Un mot est faux ou à la mauvaise place.': 'A word is wrong or in the wrong place.',
    'installe tpm2-tools (sudo apt install tpm2-tools)': 'install tpm2-tools (sudo apt install tpm2-tools)',
    "pas d'accès à /dev/tpmrm0 (sudo usermod -aG tss $USER, puis rouvre ta session)": 'no access to /dev/tpmrm0 (sudo usermod -aG tss $USER, then log in again)',
    'Trousseau : commande refusée': 'Keychain: command refused',
    'Trousseau : {e}': 'Keychain: {e}',
    'la puce TPM': 'the TPM chip',
    'le Trousseau de macOS': 'the macOS Keychain',
    'la relecture ne correspond pas': 'what was read back does not match',
    "Choisis un nom d'utilisateur.": 'Choose a username.',
    'Mot de passe : 10 caractères au moins.': 'Password: at least 10 characters.',
    'Le fichier du compte est abîmé. Récupère-le avec tes 30 mots.': 'The account file is damaged. Recover it with your 30 words.',
    "La puce refuse d'ouvrir ce compte. Récupère-le avec tes 30 mots. ({e})": 'The chip refuses to open this account. Recover it with your 30 words. ({e})',
    'Nom ou mot de passe incorrect.': 'Wrong name or password.',
    'Adresse de courriel invalide.': 'Invalid email address.',
    'Ton code BLITE CHAT': 'Your BLITE CHAT code',
    "Ton code : {code}\n\nIl est bon 10 minutes. Si tu n'as rien demandé, ignore ce message.\n": "Your code: {code}\n\nIt is good for 10 minutes. If you did not ask for it, ignore this message.\n",
    "Le courriel n'est pas parti : {e}": 'The email was not sent: {e}',
    "Ce code n'est plus bon. Demandes-en un autre.": 'This code is no longer good. Ask for another one.',
    # salon
    'Une invitation commence par « blite: ».': 'An invitation starts with "blite:".',
    "La clé de root dans l'invitation fait 54 caractères.": 'The root key in the invitation is 54 characters.',
    "Il y a une faute dans l'invitation.": 'There is a mistake in the invitation.',
    "Ce salon n'a pas de rôles.": 'This room has no roles.',
    'Réservé à root et aux quantops.': 'Only root and the quantops can do that.',
    'Réservé à root.': 'Only root can do that.',
    'On ne met pas root ni soi-même en sourdine.': 'You cannot mute root or yourself.',
    'Un quantop ne peut rien contre root ni un autre quantop.': 'A quantop can do nothing against root or another quantop.',
    'Dix quantops au plus.': 'Ten quantops at most.',
    "{nom} n'a encore rien écrit ici : je ne connais pas sa clé.": "{nom} has not written anything here yet: I do not know their key.",
    'Tu es en sourdine encore {s} s. Tu ne vois rien d\'ici là.': 'You are muted for {s} more s. You see nothing until then.',
    'La sourdine est levée.': 'The mute is lifted.',
    '/silence NOM SECONDES · /quantop NOM · /dequantop NOM — réservé à root et aux quantops.': '/silence NAME SECONDS · /quantop NAME · /dequantop NAME — root and quantops only.',
    '{nom} en sourdine {s} s.': '{nom} muted for {s} s.',
    '{nom} est quantop.': '{nom} is a quantop.',
    "{nom} n'est plus quantop.": '{nom} is no longer a quantop.',
    'Nom : 1 à 24 lettres, chiffres, _ ou -.': 'Name: 1 to 24 letters, digits, _ or -.',
    'Message trop long.': 'Message too long.',
    "Cette invitation a déjà servi à quelqu'un d'autre. Demandes-en une nouvelle.": 'Someone else already used this invitation. Ask for a new one.',
    'Salon plein ({places} personnes).': 'Room full ({places} people).',
    'Le salon est plein et ma place est prise. Je lis encore, et je réessaie chaque minute.': 'The room is full and my seat is taken. I can still read, and I try again every minute.',
    "Une place s'est libérée : tu peux écrire.": 'A seat is free: you can write.',
    'Reconnecté.': 'Connected again.',
    'Le réseau Veilid ne répond pas, je réessaie. ({e})': 'The Veilid network does not answer, trying again. ({e})',
    '{n} caractère(s) caché(s) retiré(s) du message de {nom}. Relis avant de coller dans un terminal.': '{n} hidden character(s) removed from the message by {nom}. Read it again before you paste it in a terminal.',
    "Une ancienne version de ma page a été remise, par quelqu'un ou par mon autre ordinateur. J'ai rétabli mes messages.":
        'An old version of my page was put back, by someone or by my other computer. I restored my messages.',
    '{nom} envoie trop de messages. Je les montre plus lentement.': '{nom} is sending too many messages. I am showing them more slowly.',
    "Quelqu'un d'autre essaie d'utiliser cette invitation. Je l'ignore.": 'Someone else is trying to use this invitation. I am ignoring them.',
    "{nom} est là. Pour être sûr que c'est la bonne personne : /controle": "{nom} is here. To be sure it is the right person: /controle",
    "Le contrôle sert à deux, une fois l'autre arrivé.": 'The check is for one-on-one rooms, once the other person is here.',
    "Le salon est plein : je ne peux pas écrire pour l'instant.": 'The room is full: I cannot write for now.',
    'Message retenu : il contient ta clé Blake ou tes mots de récupération.': 'Message held back: it contains your Blake key or your recovery words.',
    'Message trop long pour ce salon (environ {n} caractères au plus).': 'Message too long for this room (about {n} characters at most).',
    "L'autre n'est pas encore arrivé. Le message partira à son arrivée.": 'The other person is not here yet. The message will go when they arrive.',
    'Aucun nœud Veilid sur cet ordinateur (127.0.0.1:5959). Voir LISEZ-MOI-TABARNAK, « Le nœud ».': 'No Veilid node on this computer (127.0.0.1:5959). See the README, "The node".',
    "Salon introuvable. L'autre personne doit l'avoir ouvert au moins une fois ; réessaie dans une minute.": 'Room not found. The other person must have opened it at least once; try again in a minute.',
    "Le réseau Veilid n'est pas prêt. Réessaie dans une minute.": 'The Veilid network is not ready. Try again in a minute.',
    'Ma place est contestée, je réessaie.': 'Someone wants my seat, trying again.',
    # premier accès
    'BLITE CHAT · prototype': 'BLITE CHAT · prototype',
    'Erreur imprévue : {e}': 'Unexpected error: {e}',
    'Premier accès': 'First time here',
    "Ton nom d'utilisateur et ton courriel restent sur cet ordinateur. Dans le salon, on voit seulement ton pseudo.": 'Your username and your email stay on this computer. In the room, people see only your nickname.',
    "Nom d'utilisateur": 'Username',
    'Mot de passe (10 caractères au moins)': 'Password (at least 10 characters)',
    'Courriel': 'Email',
    'Continuer': 'Continue',
    "J'ai déjà mes 30 mots": 'I already have my 30 words',
    'Vérifier ton courriel': 'Check your email address',
    "Aucun service d'envoi n'est fourni avec ce prototype. Pour envoyer le code à {adresse}, donne les accès d'une boîte d'envoi (SMTP). Ils servent une fois et ne sont pas gardés.":
        'This prototype comes with no mail service. To send the code to {adresse}, give the login of an outgoing mailbox (SMTP). It is used once and not kept.',
    'Serveur SMTP (TLS, port 465)': 'SMTP server (TLS, port 465)',
    'Utilisateur SMTP (adresse complète)': 'SMTP user (full address)',
    'Mot de passe SMTP': 'SMTP password',
    'Code envoyé à {adresse}. Il est bon 10 minutes.': 'Code sent to {adresse}. It is good for 10 minutes.',
    'Code à 6 chiffres': '6-digit code',
    "Ce n'est pas le bon code.": 'That is not the right code.',
    'Confirmer': 'Confirm',
    'Remplis les trois champs, ou continue sans vérifier.': 'Fill in the three fields, or continue without checking.',
    'Envoi…': 'Sending…',
    'Envoyer le code': 'Send the code',
    'Continuer sans vérifier mon courriel': 'Continue without checking my email',
    'Ta clé Blake': 'Your Blake key',
    "Écris-la sur papier et range-la hors ligne. Pas de photo, pas de courriel, pas de clavardage. À l'étape suivante, elle disparaît et tu la tapes à partir du papier.":
        'Write it on paper and keep it offline. No photo, no email, no chat. At the next step it disappears and you type it from the paper.',
    "Je l'ai écrite": 'I wrote it down',
    'Tape ta clé Blake': 'Type your Blake key',
    'À la main, à partir de ton papier. Le collage est désactivé. Les tirets sont facultatifs.': 'By hand, from your paper. Pasting is off. The dashes are optional.',
    'Clé Blake': 'Blake key',
    "Ce n'est pas cette clé.": 'That is not the key.',
    'Revoir la clé': 'See the key again',
    'Tes 30 mots de récupération': 'Your 30 recovery words',
    "Même secret que ta clé. Ils servent si cet ordinateur brise ou si tu oublies ton mot de passe. Écris-les dans l'ordre : ils ne seront plus jamais affichés.":
        'Same secret as your key. You need them if this computer breaks or if you forget your password. Write them in order: they will never be shown again.',
    "J'ai écrit mes 30 mots sur papier": 'I wrote my 30 words on paper',
    'Scellement dans la puce…': 'Sealing in the chip…',
    "Sceller et effacer de l'écran": 'Seal and clear the screen',
    'Compte créé, sans puce': 'Account created, without a chip',
    "Je n'ai pas pu utiliser {abri} de cet ordinateur. Ta clé est protégée par ton mot de passe seulement : quelqu'un qui copie le fichier peut essayer des mots de passe.\n\n{avis}":
        'I could not use {abri} of this computer. Your key is protected by your password only: someone who copies the file can try passwords.\n\n{avis}',
    'Clé scellée': 'Key sealed',
    "Ta clé est scellée par {abri} de cet ordinateur, et effacée de l'écran. Il te faudra ton mot de passe à chaque ouverture.":
        'Your key is sealed by {abri} of this computer, and cleared from the screen. You will need your password every time.',
    'Entrer': 'Enter',
    # retours
    'Connexion': 'Log in',
    'Mot de passe': 'Password',
    'Vérification…': 'Checking…',
    'Récupérer avec mes 30 mots': 'Recover with my 30 words',
    'Récupération': 'Recovery',
    "Tape tes 30 mots dans l'ordre. Les accents sont facultatifs. Ta clé sera scellée de nouveau sur cet ordinateur.": 'Type your 30 words in order. Accents are optional. Your key will be sealed again on this computer.',
    'Nouveau mot de passe (10 caractères au moins)': 'New password (at least 10 characters)',
    'Scellement…': 'Sealing…',
    'Récupérer': 'Recover',
    'Retour': 'Back',
    # fenêtre du salon
    'Un seul salon à la fois': 'One room at a time',
    'Ton pseudo dans le salon': 'Your nickname in the room',
    'Un autre au hasard': 'Another random one',
    'Invitation reçue': 'Invitation you received',
    'Rejoindre': 'Join',
    'Ou crée le tien :': 'Or create your own:',
    'À deux': 'One-on-one',
    'Entre amis · 32 personnes, longs messages': 'Friends · 32 people, long messages',
    'Grand salon · 1000 personnes, 650 caractères par message': 'Large room · 1000 people, 650 characters per message',
    'Copier le dernier message': 'Copy the last message',
    'Inviter': 'Invite',
    'Quitter le salon': 'Leave the room',
    'Connexion au salon… /aide pour les commandes.': 'Connecting to the room… /aide for the commands.',
    'Connexion impossible, je réessaie. ({e})': 'Cannot connect, trying again. ({e})',
    'Salon à deux ouvert. Entrée envoie, Maj+Entrée change de ligne.': 'One-on-one room open. Enter sends, Shift+Enter starts a new line.',
    'Salon ouvert. Entrée envoie, Maj+Entrée change de ligne.': 'Room open. Enter sends, Shift+Enter starts a new line.',
    'Grand salon ouvert. Entrée envoie, Maj+Entrée change de ligne.': 'Large room open. Enter sends, Shift+Enter starts a new line.',
    'Copié : {nom}, {n} ligne': 'Copied: {nom}, {n} line',
    'Copié : {nom}, {n} lignes': 'Copied: {nom}, {n} lines',
    '/nom NOUVEAU (ou /nom seul : au hasard) · /controle · /inviter · /quitter\n-- Clic droit sur un message : copie son texte seul.':
        '/nom NEW (or /nom alone: random) · /controle · /inviter · /quitter\n-- Right-click a message: copies only its text.',
    'Ton pseudo : {nom}': 'Your nickname: {nom}',
    'Compare ces 8 mots de vive voix, ils doivent être pareils : {mots}': 'Compare these 8 words out loud, they must be the same: {mots}',
    'Invitation': 'Invitation',
    "Pour une seule personne. La première qui l'utilise prend la place.\nDonne-la en main propre, ou par un canal que tu crois sûr.": 'For one person only. The first one who uses it takes the seat.\nGive it in person, or through a channel you trust.',
    "Toute personne qui l'a peut entrer et tout lire ({places} places).\nDonne-la en main propre, ou par un canal que tu crois sûr.": 'Anyone who has it can enter and read everything ({places} seats).\nGive it in person, or through a channel you trust.',
    'Copiée': 'Copied',
    "Copier l'invitation": 'Copy the invitation',
    'Fermer': 'Close',
    "Quitter ce salon ? Tes messages en seront retirés. Garde l'invitation si tu veux y revenir.": 'Leave this room? Your messages will be removed from it. Keep the invitation if you want to come back.',
}


def T(texte, **valeurs):
    """La phrase dans la langue choisie. Les valeurs entrent après la traduction, et un texte sans valeurs n'est jamais lu comme un modèle."""
    texte = ANGLAIS.get(texte, texte) if LANGUE == 'en' else texte
    return texte.format(**valeurs) if valeurs else texte


def choisir_langue(arguments, fichier=DOSSIER / 'langue'):
    """lang=en ou lang=fr au lancement. Le choix est gardé pour les fois suivantes."""
    voulue = next((a[5:].lower() for a in arguments if a.startswith('lang=')), None)
    if voulue not in (None, 'fr', 'en'): sys.exit('lang=fr, lang=en')
    try:
        if voulue: fichier.parent.mkdir(parents=True, exist_ok=True, mode=0o700); fichier.write_text(voulue)
        return voulue or ('en' if fichier.read_bytes()[:9].strip() == b'en' else 'fr')
    except OSError: return voulue or 'fr'


LANGUE = choisir_langue(sys.argv[1:]) if __name__ == '__main__' else 'fr'


# ───────────────────────────── Installation (bibliothèque standard seulement) ─────────────────────────────
# Versions fixes. Après chaque nom : les empreintes SHA-256 acceptées (base64) pour Python 3.12 à 3.14. pip refuse tout autre fichier.
PAQUETS = """
veilid==0.6.0 NPU/JPbnYJRaBKf3Jg2FIyjvgIioq9Umr2/DtCSr2gA
appdirs==1.4.4 qEHazWuZMYp0GxZq2wfhnucaJ0RQ5oI3tGUMoQVasSg
jsonschema==4.26.0 1InxUmO40gD4OH5ktMOnXwZilVn7c964/ftSXy2rUM4
attrs==26.1.0 xkeqShLfutkzPKTnH+Yt3Db05jstJgo3qLg9LwQ6wwk
referencing==0.37.0 OBMpqfmWKMkGk2FxaJHTStlK925GHcsDNYJa7MdpIjE
jsonschema-specifications==2025.9.1 mIAv7joR7nbsrKREKf2opBv/mLAKDyg4FRsRPyEMxv4
rpds-py==2026.9.1 UJBvWuoktahly9CliWmCiGMdnzpUw6k3yDrvqVoNFK8 4hwUKeIFgo6ohqIpOkosjgH0wl2Yk8ozDpemz3P1Lns JpOycou8xI0JqYGjVpVLDEfFP/JbVFhW8oqInqYZ9po rd7aUVVtrHwaLxTNpi24tiHNEq+6MJHQOpbHKTI4fqs XOiUP3nCIQ96vMKOhjZ7A7KNlQJ/0BxG0kcjc65wyG8 UBkJ8uSh4t7lKO92b+PEaQYOvBflSoOD1AS6B6gabwI o2twWWQHY0yoLUuYmjcpB0oAhTegUi5MgEamfHKRA+k 66XRc/fVcIsiqTgVAXpGEYc+1U258mgHfA3R7ZnPyFg RXhmuF2vUDQpZmYWi4SmngsuidxPGvECtG9kSKYLkGM eGi4UiQpHGy2dZ+bWtuXRfSG0ib2KxamFN1aKlqys1s PpOyzWmpgwvjPgOUXNfNqUCgqL/Pv/QdYUTwyw09i9k 0VHhSBFylBM7+K9+6s4IXn6HQy2xWrat9kAzApikf28 ydGsoB9JFw/c9cknYbH6/pf1VLchykVwxZSf/3ePDUs Pw6awo/AZ9TTS4iuQ8SOlIlFXJf+6WM9hR9+7tWgXTU B97sv86Ux4RzAYvH0QszfMZR0S34eh6yyz5AJLycM9A 6sL126/Vhd/jH4aiPr8NO6SAqdSevIeUcme1YI1OoM0 g3xrMF4m/g91sVySzzsrop4K4Z3ECxxVewJstCY0fQw /OS4UjSgy61nv45uEgHugV0XLJrrrXXyVkW8TYNPjjE
typing-extensions==4.16.0 SByqSBN06BPBsXatoU6X8fZ6RTnOnP6z81DXjWNwwug
blake3==1.0.12 2oSLmlcM0c3W2PtC2ygch5NgsJyaSJa/5CoyzrKBbNc biYMfCdXtEPfQmlse/GtcPo64OqbUL+6wGjWu2CJQv8 LmFrdbyNS69xFvxbxCF9FRG3TPN9HmCtqOwGyFW9GtM 621U7k53DW5IbMWho9mJTAeJsZ6pYcBJVtbTiR572ns JgHh6omUw0A9wNJJwIwCwb3Sixuk82ymHOGapk0gO3s 9aR+M3oSPEXEI80IkrXUciKHbEc3CjOKRICx9BH7PWA 7G9wMc7BlMSbURv1XSQ7CrqV5zpFTIh0ldtiEz39I/4 szdzEvCcYCqRXbaUFBIevxDB+PKIpYQi4rZjT/Zatgs h7yP95LbhscRvzkA5wUnuXrVtqYlY3C5l3hwN05Y/Ys /hYbVVNxGi/g8q2nugqkiRp5v0g3i6gW4iZRCy9pzfw oLJ+f7keoTmyl6YmARl65yjL96njza4U7Wg1Mro23I8 vhrsYe3+mTpF0+iZs4f0fE5gwkUkyPavl79Q9W1Op1s 3SQqVxWLCjkhs8jR/DhA6aYPyIL1LbpHsu11ldmTlbA m5xqfAgmXutn8Bo5jCDWU2NZXMWsvNAWJAAef45mYHc PSgRsB792MonEKvXem1w/k8NUK5c79RNCnxmL6JZbI0 n/R4lXHpJUtcxoLogHWiG7NFXSZKzrJPrVesImL9aLw X/p/ga8Xp55t/dD8blU5CtF6CxvQnQU/CcMGqc62rVM GZn2/jefXQL6w4iEVDThiP8YbVBYT7tqmDebNtPzjAo
cryptography==50.0.2 +o9e+zRNaQihzmL0ok4uV4D4Jdb1P19Q7F/6yscpNss ed740Fk2LngxOJ7Tvg7N9YqJOG4SceNd2fWvhOgb/9A Yw6/6jv2idB1+CMWMk/3Qz3ER/5rwb/HZSS3S0qVZ9I +fYUOox1lF65YNnrmJBaRBOUq/okr6riOdUU/7JYZIA QGHAB5EgIF+3YMWKyrZEPiFzB9zwXjcCz5cOBomXKFY h+nOhb62syi6NwzG5q6kg8kmF7TJWx0zpJKX62Yr+wQ natV9Xx0w8rSTDI7rLvQS+RwW6brDZLpILH8SDftUHk evpaZgKp8prx86KWX4MbrnydXVl7fLtxbUGrO32Jh5w DsXwlUF0MmHmbikbSgy/D7KZeuqrbZ6cdAuduhtY0cI xeZxJcfcp40ZnsThFqqT27g0lICOy7ghGiywmxv0Hb0 7iR/XCRcmi/nyOIhTilZGIOOROAKRaZxhFHkAEIZ52c 3+l2NTCZQUfZrx3vBXpblliwDo+P6HQ9FE0eCRHC5FQ 8h6KIshgV1DHr4hrqymaNjchJkBhtKwKMO+3PP1Y78U DdySTARZHCgRygJNYuytT39vCK+JOcIRQ49IoWvSNgI GYHx20YwiJue94A/re8SsFb0KMtrhcJ7pXt3R5O2CTw ToHZXluvwtbjTkvteA5T5NW5ovkoVzQoqk01++wesN4
cffi==2.1.1 yMaVdVaAhboLGxDAJJ13miFK6m9lIulJoPyfsPy0SdA +Bs7jz1ONDVQ+kuqDkebup8tKc6cLptR0c4XGNdEL88 aOYv4R8w1cqCiSQoZvClKRQC2FKcoheKuK/FyWlK6JA wUUwIvSQ0kWaEYGdg60dWG6f9loSrD5wX/69RtNoXc8 9T5EKwhEnUKCH6Sk+6AACVr59idCpQD5eKn1V+xEM5o e95eTMXBAUCFmEK504OvKSsiY5pN/7clMUuvRZaM74A nSBVBQ6nFr04t/fxV5wnU4Zka0iUwVWj4vPNYu1Bt8Y Ge5hJ+403n2Dzj03Hrxe2Rrdvcw5+asVzk6zWk5TSXE 8WxwloanjHJ7u/BZ+SsL9Bxvxg3uxwbS3Bn1KRdaYSU qTEHlQTsxJ7+13RMR2pcNDqS+r9m3sLble2xsv3HcOI GqVkXDBGmwlTDE68p36/jxdhgpPFj4VJyxpUOlAjbn0 Y7v9Xe0XxIQKwHzY8cIbqdlwgUH4QLMk9CL0GyB+OXM 0oYw9YVKsHqx/Uq6dW3lIybILmvhXUFLEnk/GXUEi1Q Zhwpi0gh7evq0Mke3SsAN01nrXxaH3qR1EQmM7edanI WKy4q44pXmxeoS+IjLsTzyFRHvKjMDoj9DJcKdF/5cE sEMTA6yuoQia1LPpzk5lGBk97xEY1Ac8qEhjXuTqLpY MiK6XWePgKAw5q+8wz3Brly0X6yrthzuLHAWuEMv3kg qzbVX57S0GcydmfC/qGN2gGOtijdY0eqAd2mzx9dODY
pycparser==3.12 oHbz9Imzm0PtE1Y6Ha/kJEdEW+wuKUFU7FxX/N2kyF4
segno==1.6.6 KMfQge0M+TXgQRKTpGXv1NUAcEByzbA5d4oquHNhkMc
"""


def exigences():
    lignes = []
    for ligne in PAQUETS.strip().splitlines():
        nom, *empreintes = ligne.split()
        lignes.append(nom + ''.join(' --hash=sha256:' + base64.b64decode(e + '=').hex() for e in empreintes))
    return '\n'.join(lignes) + '\n'


def preparer():
    """Relance le programme dans son environnement privé ; l'installe d'abord si la personne accepte."""
    if sys.platform in ('ios', 'android'): sys.exit(T('BLITE ne roule pas sur un téléphone. Il lui faut un ordinateur Windows, Linux ou Mac.'))
    if sys.version_info < (3, 12, 5):
        sys.exit(T("Il faut Python 3.12.5 ou plus récent : https://www.python.org/downloads/"))
    try: import tkinter
    except ImportError: sys.exit(T({'Linux': 'Il manque Tkinter. Installe-le puis relance :\n  sudo apt install python3-tk python3-venv',
                                  'Mac': 'Il manque Tkinter. Installe-le puis relance :\n  brew install python-tk'}.get(SYSTEME, 'Il manque Tkinter : réinstalle Python depuis python.org.')))
    env = DOSSIER / ('env-' + hashlib.sha256((PAQUETS + sys.version[:4]).encode()).hexdigest()[:8])
    if pathlib.Path(sys.prefix).resolve() == env.resolve(): return
    executable = lambda nom: env / ('Scripts' if SYSTEME == 'Windows' else 'bin') / (nom + ('.exe' if SYSTEME == 'Windows' else ''))
    if not (env / 'pret').exists():
        import tkinter.messagebox as boite
        racine = tkinter.Tk(); racine.withdraw()
        noms = ', '.join(l.split()[0].replace('==', ' ') for l in PAQUETS.strip().splitlines())
        if not boite.askyesno('BLITE CHAT', T("Premier lancement sur {systeme}.\n\nJe dois télécharger ces bibliothèques depuis pypi.org et les mettre dans\n{env}\n\n{noms}\n\nContinuer ?", systeme=SYSTEME, env=env, noms=noms)): sys.exit()
        racine.destroy()
        print(T('Installation, une minute environ…'), flush=True)
        try:
            import venv
            shutil.rmtree(env, ignore_errors=True)
            venv.create(env, with_pip=True)
            (env / 'exigences.txt').write_text(exigences())
            subprocess.run([executable('python'), '-I', '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '--require-hashes', '--no-deps',
                            '--only-binary', ':all:', '--index-url', 'https://pypi.org/simple', '-r', env / 'exigences.txt'], check=True)
            (env / 'pret').touch()
        except (OSError, subprocess.CalledProcessError) as e:
            boite.showerror('BLITE CHAT', T("L'installation a échoué. Vérifie Internet, puis relance.\n\n{e}", e=e)); sys.exit(1)
    essai = 'essai' in sys.argv[1:]               # il écrit dans le terminal : il lui faut python, pas pythonw
    commande = [executable('pythonw' if SYSTEME == 'Windows' and not essai else 'python'), '-I', os.path.abspath(__file__), 'lang=' + LANGUE, *(a for a in sys.argv[1:] if not a.startswith('lang='))]
    if essai: sys.exit(subprocess.run(commande).returncode)
    if SYSTEME == 'Windows': subprocess.Popen(commande); sys.exit()
    os.execv(commande[0], [str(c) for c in commande])


if __name__ == '__main__': preparer()

import segno
from blake3 import blake3
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

# ───────────────────────────── Clés, codes et mots ─────────────────────────────
MOTS = """
tabarnak tabarnouche tabarouette câlisse câline crisse ostie ciboire cibolac viarge baptême calvaire torrieu maudit simonaque sapristi saperlipopette
mautadit batinse sacrement calvince caltor fesse prout caca pipi crotte marde chiotte bécosse morve crachat vomi bobette culotte bedaine bourrelet
nombril orteil aisselle sueur puant guedille dentier verrue furoncle hémorroïde diarrhée constipé suppositoire pisse flatulence foufoune derrière
croupion péteux braguette caleçon brassière moumoute moustache bidet couche fumier purin rognure pustule bajoue goitre gargouillis niaiseux nono
nounoune tarla toton gnochon cabochon crétin andouille cornichon nouille patate banane citrouille navet concombre courge couillon imbécile abruti
bouffon clown zigoto morpion vaurien ivrogne chialeux braillard pouilleux crasseux grippette bougon ratoureux snoreau tannant quétaine nigaud ahuri
zouf gourde mollusque pleutre gredin malotru fripouille canaille chenapan polisson patente gogosse bébelle cossin pantoufle gougoune poutine saucisse
boudin cretons pogo jujube ketchup fromage raclette moutarde binette débarbouillette ventouse poubelle balai brouette casserole spatule trombone
klaxon flûte cacahuète pistache beigne galette gaufre guimauve biscotte tourtière cipaille ragoût pouding cataplasme bigoudi bretelle tutu charrue
bricole cornemuse accordéon kazou pétard minoune moufette raton maringouin bibitte crapaud pélican dindon pingouin chameau lama bouc cochon truie
babouin ouistiti wombat ornithorynque hippopotame limace escargot blaireau orignal caribou marmotte belette furet hamster coquerelle asticot sangsue
cafard crevette calmar pieuvre tatou phacochère dromadaire perruche zébu yack loutre chicane broue bisou galipette cabriole culbute pirouette
chatouille zigzag patatras badaboum patapouf zizi zigounette quéquette bizoune nichon tétine bedon ronflement hoquet flafla tralala froufrou charabia
baragouin turlututu abracadabra gribouillis chabada youpelaï cocorico miaou gnagnagna plouf splash pouet cuite bagosse robine gueuleton brosse pinotte
gigot jambon rillettes choucroute anchois
""".split()
ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'         # sans I, L, O, U : rien à confondre sur papier


def derive(usage, *parties, n=32):
    """BLAKE3 en mode dérivation : une clé par usage, et des longueurs écrites pour que deux entrées différentes ne se confondent jamais."""
    return blake3(b''.join(len(p).to_bytes(4, 'big') + p for p in parties), derive_key_context='BLITE CHAT 2026-12 ' + usage).digest(n)


def chiffrer(cle, clair, lien=b''):
    nonce = secrets.token_bytes(12)
    return nonce + ChaCha20Poly1305(cle).encrypt(nonce, clair, lien)


def dechiffrer(cle, chiffre, lien=b''):
    if len(chiffre) < 28: raise InvalidTag
    return ChaCha20Poly1305(cle).decrypt(chiffre[:12], chiffre[12:], lien)


def coder(genre, secret):
    """16 octets -> 28 caractères faciles à taper. Les 12 derniers bits attrapent une faute, ou une clé mise à la mauvaise place."""
    n = int.from_bytes(secret, 'big') << 12 | int.from_bytes(derive('contrôle ' + genre, secret, n=2), 'big') >> 4
    c = ''.join(ALPHABET[n >> 5 * i & 31] for i in reversed(range(28)))
    return '-'.join(c[i:i + 4] for i in range(0, 28, 4))


def simplifier(texte): return re.sub(r'[^0-9A-Z]', '', texte.upper()).replace('O', '0').replace('I', '1').replace('L', '1')


def decoder(genre, texte):
    c = simplifier(texte)
    if len(c) != 28 or not set(c) <= set(ALPHABET): raise Erreur('Il faut 28 caractères : 7 groupes de 4.')
    n = 0
    for x in c: n = n << 5 | ALPHABET.index(x)
    secret = (n >> 12).to_bytes(16, 'big')
    if coder(genre, secret).replace('-', '') != c: raise Erreur('Il y a une faute de frappe.')
    return secret


def coder_cle(data):
    """32 octets -> 54 caractères, avec 14 bits de contrôle. Pour la clé publique de root dans l'invitation ; mêmes lettres sûres que le reste."""
    n = int.from_bytes(data, 'big') << 14 | int.from_bytes(derive('contrôle clé', data, n=2), 'big') >> 2
    c = ''.join(ALPHABET[n >> 5 * i & 31] for i in reversed(range(54)))
    return '-'.join(c[i:i + 4] for i in range(0, 54, 4))


def decoder_cle(texte):
    c = simplifier(texte)
    if len(c) != 54 or not set(c) <= set(ALPHABET): raise Erreur("La clé de root dans l'invitation fait 54 caractères.")
    n = 0
    for x in c: n = n << 5 | ALPHABET.index(x)
    data = ((n >> 14) & (2**256 - 1)).to_bytes(32, 'big')
    if coder_cle(data).replace('-', '') != c: raise Erreur("Il y a une faute dans l'invitation.")
    return data


def nouvelle_racine():
    """Une identité root : paire Ed25519 tirée au hasard, jamais dérivée du secret du salon. Rend (privée 32 o, publique 32 o)."""
    p = Ed25519PrivateKey.generate()
    return p.private_bytes_raw(), p.public_key().public_bytes_raw()


# ── Registre d'ordres : root, et les quantops qu'il nomme, publient des ordres signés et numérotés. Remettre un vieux numéro ne fait rien. ──
def signer_ordres(prive, numero, contenu):
    """Les octets à publier dans le record d'un registre. `contenu` : un dictionnaire d'ordres (ex. {'quantops': [...], 'silence': {...}})."""
    corps = json.dumps({'n': numero, 'c': contenu}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
    k = Ed25519PrivateKey.from_private_bytes(prive)
    return k.sign(derive('registre', k.public_key().public_bytes_raw(), corps)) + corps


def lire_ordres(pub, v):
    """(numéro, contenu) si c'est bien signé par `pub` et bien formé, sinon None."""
    try:
        sig, corps = v[:64], v[64:]
        Ed25519PublicKey.from_public_bytes(pub).verify(sig, derive('registre', pub, corps))
        d = json.loads(corps)
        if type(d.get('n')) is int and isinstance(d.get('c'), dict): return d['n'], d['c']
    except (InvalidSignature, ValueError, TypeError, KeyError): pass
    return None


def silence_jusqu(moi_b64, root_b64, root_contenu, ordres_quantops):
    """Instant (ms) jusqu'où `moi` est en sourdine. Root silence tout le monde sauf lui-même ; un quantop nommé par root silence
    seulement ceux qui ne sont ni root ni quantop. `ordres_quantops` : liste de (clé publique b64, contenu) déjà vérifiés."""
    quantops = set(root_contenu.get('quantops') or [])
    jusqu = 0 if moi_b64 == root_b64 else int((root_contenu.get('silence') or {}).get(moi_b64, 0) or 0)
    if moi_b64 != root_b64 and moi_b64 not in quantops:
        for pub_b64, c in ordres_quantops:
            if pub_b64 in quantops: jusqu = max(jusqu, int((c.get('silence') or {}).get(moi_b64, 0) or 0))
    return jusqu


def nu(mot): return ''.join(c for c in unicodedata.normalize('NFD', mot.lower()) if c.isalpha())


RANG = {nu(m): i for i, m in enumerate(MOTS)}


def graine_en_mots(graine): return [MOTS[o] for o in graine + derive('contrôle mots', graine, n=2)]


def mots_en_graine(texte):
    """28 mots tirés au hasard + 2 mots de contrôle, qui attrapent une faute ou deux mots inversés."""
    mots = [m for m in map(nu, re.split(r'[\s\d.,;:]+', texte)) if m]
    inconnus = [m for m in mots if m not in RANG]
    if inconnus: raise Erreur(T('Mot inconnu : {mot}', mot=inconnus[0]))
    if len(mots) != 30: raise Erreur(T('Il faut 30 mots, il y en a {n}.', n=len(mots)))
    o = bytes(RANG[m] for m in mots)
    if derive('contrôle mots', o[:28], n=2) != o[28:]: raise Erreur('Un mot est faux ou à la mauvaise place.')
    return o[:28]


def cle_de(graine): return derive('clé Blake', graine, n=16)


def contient_secret(texte, cle):
    """Vrai si le message contient ma clé Blake, ou une longue suite de mots de récupération."""
    if coder('clé', cle).replace('-', '') in simplifier(texte): return True
    suite = 0
    for m in re.split(r'[\s\d.,;:]+', texte):
        suite = suite + 1 if nu(m) in RANG else 0 if nu(m) else suite
        if suite >= 12: return True
    return False


# ───────────────────────────── Puce TPM ─────────────────────────────
class PuceWindows:
    """Clé RSA créée dans la puce par Windows (CNG, Microsoft Platform Crypto Provider). Elle ne peut pas en sortir."""
    def __init__(self):
        import ctypes; from ctypes import wintypes as w
        self.c, self.n = ctypes, ctypes.WinDLL('ncrypt')
        class Oaep(ctypes.Structure): _fields_ = [('algo', w.LPCWSTR), ('label', ctypes.c_void_p), ('taille', w.ULONG)]
        self.oaep = Oaep('SHA256', None, 0)
        self.fournisseur = ctypes.c_void_p()
        self.faire('NCryptOpenStorageProvider', ctypes.byref(self.fournisseur), 'Microsoft Platform Crypto Provider', 0)

    def faire(self, nom, *a):
        f = getattr(self.n, nom); f.restype = self.c.c_long
        if code := f(*a): raise OSError(f'{nom} 0x{code & 0xffffffff:08x}')

    def appliquer(self, nom, h, donnees):
        sortie, taille = self.c.create_string_buffer(512), self.c.c_ulong()
        self.faire(nom, h, donnees, len(donnees), self.c.byref(self.oaep), sortie, 512, self.c.byref(taille), 0x4 | 0x40)      # OAEP, sans fenêtre
        return sortie.raw[:taille.value]

    def cle(self, nom):
        h = self.c.c_void_p(); self.faire('NCryptOpenKey', self.fournisseur, self.c.byref(h), nom, 0, 0x40); return h

    def sceller(self, donnees):
        nom, h, bits = 'BLITE-CHAT-' + secrets.token_hex(4), self.c.c_void_p(), self.c.c_ulong(2048)
        self.faire('NCryptCreatePersistedKey', self.fournisseur, self.c.byref(h), 'RSA', nom, 0, 0)
        self.faire('NCryptSetProperty', h, 'Length', self.c.byref(bits), 4, 0)
        self.faire('NCryptFinalizeKey', h, 0x40)
        try: return {'cle': nom, 'bloc': b64(self.appliquer('NCryptEncrypt', h, donnees))}
        finally: self.n.NCryptFreeObject(h)

    def ouvrir(self, s):
        h = self.cle(s['cle'])
        try: return self.appliquer('NCryptDecrypt', h, db64(s['bloc']))
        finally: self.n.NCryptFreeObject(h)

    def oublier(self, s): self.faire('NCryptDeleteKey', self.cle(s['cle']), 0)


class PuceLinux:
    """tpm2-tools. Le secret passe par l'entrée standard, jamais dans la ligne de commande."""
    def __init__(self):
        if not shutil.which('tpm2_create'): raise OSError(T('installe tpm2-tools (sudo apt install tpm2-tools)'))
        if not os.environ.get('TPM2TOOLS_TCTI') and not os.access('/dev/tpmrm0', os.R_OK | os.W_OK):
            raise OSError(T('pas d\'accès à /dev/tpmrm0 (sudo usermod -aG tss $USER, puis rouvre ta session)'))

    def dans(self, travail):
        with tempfile.TemporaryDirectory() as t:
            def tpm(outil, *a, entree=b''):
                r = subprocess.run([outil, *a], cwd=t, input=entree, capture_output=True, timeout=60)
                if r.returncode: raise OSError(outil + ' : ' + r.stderr.decode('utf-8', 'replace')[-200:])
                return r.stdout
            tpm('tpm2_createprimary', '-Q', '-C', 'o', '-g', 'sha256', '-G', 'ecc', '-c', 'p.ctx')
            return travail(tpm, pathlib.Path(t))

    def sceller(self, donnees):
        def travail(tpm, t):
            tpm('tpm2_create', '-Q', '-C', 'p.ctx', '-g', 'sha256', '-u', 'pub', '-r', 'priv', '-i', '-', entree=donnees)
            return {'pub': b64((t / 'pub').read_bytes()), 'priv': b64((t / 'priv').read_bytes())}
        return self.dans(travail)

    def ouvrir(self, s):
        def travail(tpm, t):
            (t / 'pub').write_bytes(db64(s['pub'])); (t / 'priv').write_bytes(db64(s['priv']))
            tpm('tpm2_load', '-Q', '-C', 'p.ctx', '-u', 'pub', '-r', 'priv', '-c', 's.ctx')
            return tpm('tpm2_unseal', '-Q', '-c', 's.ctx')
        return self.dans(travail)

    def oublier(self, s): pass                   # rien ne reste dans la puce


class PuceMac:
    """Trousseau de macOS. Un script Python n'a pas droit au Secure Enclave : c'est le Trousseau, pas la puce directement."""
    def trousseau(self, commande):
        if not re.fullmatch(r'[\w -]+', commande): raise OSError(T('Trousseau : commande refusée'))
        r = subprocess.run(['security', '-i'], input=commande.encode() + b'\n', capture_output=True, timeout=60)
        if r.returncode or r.stderr.strip(): raise OSError(T('Trousseau : {e}', e=r.stderr.decode('utf-8', 'replace')[-200:]))
        return r.stdout.decode().strip()

    def sceller(self, donnees):
        nom = 'BLITE-CHAT-' + secrets.token_hex(4)
        self.trousseau(f'add-generic-password -a blite -s {nom} -w {donnees.hex()}')
        return {'cle': nom}

    def ouvrir(self, s): return bytes.fromhex(self.trousseau(f"find-generic-password -a blite -s {s['cle']} -w"))
    def oublier(self, s): self.trousseau(f"delete-generic-password -a blite -s {s['cle']}")


PUCES = {'Windows': PuceWindows, 'Linux': PuceLinux, 'Mac': PuceMac}
ABRI = {'Windows': 'la puce TPM', 'Linux': 'la puce TPM', 'Mac': 'le Trousseau de macOS'}


def b64(o): return base64.b64encode(o).decode()
def db64(t): return base64.b64decode(t, validate=True)


# ───────────────────────────── Compte ─────────────────────────────
class Compte:
    """Le compte de cet ordinateur. La clé Blake est chiffrée par le mot de passe (Argon2id), puis scellée par la puce."""
    VERROU = threading.Lock()                     # l'écran et le salon écrivent tous les deux
    def __init__(self, cle, prive, abri, avis=''): self.cle, self.prive, self.abri, self.avis = cle, prive, abri, avis

    @staticmethod
    def fichier(): return DOSSIER / 'profil.json'

    @staticmethod
    def verrou(nom, passe, sel):
        texte = unicodedata.normalize('NFKC', nom.strip().casefold() + '\0' + passe).encode()
        return Argon2id(salt=sel, length=32, iterations=3, lanes=4, memory_cost=65536).derive(texte)

    @classmethod
    def creer(cls, nom, passe, cle, prive=None):
        """Scelle la clé et remplace le compte. Celui de quelqu'un d'autre est gardé à côté, jamais écrasé."""
        if not nom.strip(): raise Erreur("Choisis un nom d'utilisateur.")
        if len(passe) < 10: raise Erreur('Mot de passe : 10 caractères au moins.')
        sel, avis = secrets.token_bytes(16), ''
        interieur = chiffrer(cls.verrou(nom, passe, sel), cle)
        try:
            puce = PUCES[SYSTEME](); scelle = puce.sceller(interieur)
            if puce.ouvrir(scelle) != interieur: raise OSError(T('la relecture ne correspond pas'))
            abri = SYSTEME
        except (OSError, ValueError, subprocess.TimeoutExpired) as e:
            scelle, abri, avis = {'bloc': b64(interieur)}, 'aucun', str(e)
        ancien = cls.fichier().read_bytes() if cls.fichier().exists() else None
        vieux = None                              # le même compte, s'il était déjà ici (même clé : il se relit)
        if ancien:
            try: vieux = json.loads(ancien); garde = json.loads(dechiffrer(derive('compte', cle), db64(vieux['prive']))); prive = garde if prive is None else prive
            except (InvalidTag, ValueError, KeyError, TypeError): vieux = None; ecrire(cls.fichier().with_name(f'profil-ancien-{secrets.token_hex(4)}.json'), ancien)      # un autre compte : gardé à côté
        c = cls(cle, prive or {}, abri, avis)
        c.entete = {'v': 1, 'sel': b64(sel), 'abri': abri, 'scelle': scelle}
        c.garder()
        if vieux and vieux.get('abri') in PUCES:  # l'ancien mot de passe ne doit plus rien ouvrir
            try: PUCES[vieux['abri']]().oublier(vieux['scelle'])
            except (OSError, KeyError): pass
        return c

    @classmethod
    def ouvrir(cls, nom, passe):
        try: d = json.loads(cls.fichier().read_text('utf-8')); sel, prive = db64(d['sel']), db64(d['prive'])
        except (OSError, ValueError, KeyError, TypeError): raise Erreur('Le fichier du compte est abîmé. Récupère-le avec tes 30 mots.')
        try: interieur = db64(d['scelle']['bloc']) if d['abri'] == 'aucun' else PUCES[d['abri']]().ouvrir(d['scelle'])
        except (OSError, KeyError, ValueError, TypeError, subprocess.TimeoutExpired) as e:
            raise Erreur(T("La puce refuse d'ouvrir ce compte. Récupère-le avec tes 30 mots. ({e})", e=e))
        try: cle = dechiffrer(cls.verrou(nom, passe, sel), interieur)
        except InvalidTag: raise Erreur('Nom ou mot de passe incorrect.')
        c = cls(cle, json.loads(dechiffrer(derive('compte', cle), prive)), d['abri'])
        c.entete = {k: d[k] for k in ('v', 'sel', 'abri', 'scelle')}
        return c

    def garder(self):
        with self.VERROU: ecrire(self.fichier(), json.dumps({**self.entete, 'prive': b64(chiffrer(derive('compte', self.cle), json.dumps(self.prive).encode()))}).encode())


def ecrire(chemin, octets):
    chemin.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    t = chemin.with_name(chemin.name + '.tmp')
    with open(os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'wb') as f: f.write(octets); f.flush(); os.fsync(f.fileno())
    os.replace(t, chemin)


class CodeCourriel:
    """Un code de 6 chiffres : 10 minutes, 5 essais. Il prouve que la personne lit cette adresse, rien de plus."""
    def __init__(self, adresse, horloge=time.monotonic):
        if not re.fullmatch(r'[^@\s<>,;"]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+', adresse): raise Erreur('Adresse de courriel invalide.')
        self.adresse, self.horloge, self.fin, self.essais, self.code = adresse, horloge, horloge() + 600, 5, f'{secrets.randbelow(10**6):06}'

    def envoyer(self, serveur, utilisateur, passe, de, smtp=smtplib.SMTP_SSL):
        """Toujours chiffré (TLS, port 465). Les accès servent une fois et ne sont pas gardés."""
        m = EmailMessage(); m['Subject'], m['From'], m['To'] = T('Ton code BLITE CHAT'), de, self.adresse
        m.set_content(T('Ton code : {code}\n\nIl est bon 10 minutes. Si tu n\'as rien demandé, ignore ce message.\n', code=self.code))
        try:
            with smtp(serveur, 465, timeout=20, context=ssl.create_default_context()) as s: s.login(utilisateur, passe); s.send_message(m)
        except (OSError, smtplib.SMTPException) as e: raise Erreur(T("Le courriel n'est pas parti : {e}", e=e))

    def verifier(self, texte):
        if self.horloge() > self.fin or self.essais <= 0: raise Erreur('Ce code n\'est plus bon. Demandes-en un autre.')
        self.essais -= 1
        return secrets.compare_digest(re.sub(r'\D', '', texte).encode(), self.code.encode())


# ───────────────────────────── Invitations ─────────────────────────────
class Invitation:
    """Tout le salon se calcule à partir d'un secret de 16 octets : c'est lui qui est dans le code QR."""
    PLACES = {'duo': 2, 'amis': 32, 'grand': 1000}
    TAILLE = {'duo': 32000, 'amis': 32000, 'grand': 1000}          # Veilid : 32 Ko par place, 1 Mo par salon

    def __init__(self, genre, secret=None, root=None):
        self.genre, self.secret = genre, secret or secrets.token_bytes(16)
        self.root = root if genre != 'duo' else None      # les salons « à deux » restent sans rôles
        self.places, self.taille = self.PLACES[genre], self.TAILLE[genre]
        self.id, self.cle, self.proprietaire, self.registre = (derive(u, genre.encode(), self.secret) for u in ('salon id', 'salon clé', 'salon propriétaire', 'salon registre'))

    def texte(self):
        base = f'blite:{self.genre}:{coder(self.genre, self.secret)}'
        return base + (f':{coder_cle(self.root)}' if self.root else '')

    @classmethod
    def lire(cls, texte):
        parts = texte.strip().lower().split(':')
        if len(parts) not in (3, 4) or parts[0] != 'blite' or parts[1] not in cls.PLACES: raise Erreur('Une invitation commence par « blite: ».')
        return cls(parts[1], decoder(parts[1], parts[2]), decoder_cle(parts[3]) if len(parts) == 4 else None)


# ───────────────────────────── Textes venus des autres ─────────────────────────────
INVISIBLES = '\u034f\u115f\u1160\u2800\u3164\uffa0'     # comptés comme des lettres ou des signes, mais vides à l'écran


def propre(texte):
    """Retire ce qui ne se voit pas et pourrait tromper au collage dans un terminal. Rend (texte, nombre de caractères retirés)."""
    texte, garde, avant = texte.replace('\r\n', '\n').replace('\r', '\n'), [], ''
    for c in texte:
        if unicodedata.category(c) == 'Zs': c = ' '       # les espaces spéciales cassent une commande sans se voir
        if c in INVISIBLES or '\ufe00' <= c <= '\ufe0e' or '\U000e0100' <= c <= '\U000e01ef': continue
        if c in '\n\t' or unicodedata.category(c) not in ('Cc', 'Cf', 'Cs', 'Co', 'Cn', 'Zl', 'Zp') or (c == '\u200d' and unicodedata.category(avant or 'a') in ('So', 'Mn', 'Sk')):
            garde.append(c); avant = c
    return ''.join(garde), len(texte) - len(garde)


def nom_valide(nom):
    nom = unicodedata.normalize('NFC', nom.strip())
    if not re.fullmatch(r'[A-Za-z0-9À-ÖØ-öø-ÿ_-]{1,24}', nom): raise Erreur('Nom : 1 à 24 lettres, chiffres, _ ou -.')
    return nom


def nom_au_hasard(): return 'anon-' + ''.join(secrets.choice('abcdefghjkmnpqrstvwxyz23456789') for _ in range(6))


# ───────────────────────────── Salon ─────────────────────────────
class Salon:
    """Chacun écrit seulement à sa place et relit celles des autres. Chaque place : clé publique + signature + {nom, messages}, chiffrés.

    À deux, les messages ont en plus une clé d'échange X25519 : une invitation volée après coup ne permet pas de les lire."""
    OUBLI = 30 * 86400 * 1000                     # une place muette depuis 30 jours est libre
    RAFALE = 30                                   # messages montrés d'un coup par place (chacun en garde 20), puis un par seconde
    RETARD = 600 * 1000                           # un message plus vieux que ça, arrivé après un plus récent, est une vieille page remise

    def __init__(self, invitation, transport, compte, dire, repos=None):
        self.inv, self.t, self.compte, self.dire = invitation, transport, compte, dire
        self.etat = compte.prive['salon']
        self.signeur_prive = derive('identité', compte.cle, invitation.id)      # différente dans chaque salon
        self.signeur = Ed25519PrivateKey.from_private_bytes(self.signeur_prive)
        self.moi = self.signeur.public_key().public_bytes_raw(); self.moi_b64 = b64(self.moi)
        self.x = X25519PrivateKey.from_private_bytes(derive('échange', compte.cle, invitation.id))
        self.place, self.miens, self.attente, self.dernier = None, [], [], 0
        self.vus, self.lus, self.noms, self.session, self.sale, self.alerte = {}, {}, {nu_nom(self.nom): [self.moi]}, None, False, False
        self.debits, self.bavards, self.titulaires = {}, set(), {}
        self.rival = self.debout = self.ancien = None; self.efface = False
        self.racine = invitation.root            # clé publique de root (None : vieux salon, sans rôles)
        self.suis_root = False
        rp = self.etat.get('root_prive')
        if self.racine and rp:
            try: self.suis_root = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(rp)).public_key().public_bytes_raw() == self.racine
            except (ValueError, TypeError): pass
        # registre d'ordres : ce que je lis des autres, et le mien si je suis root ou quantop
        self.sourdine_jusqu, self.en_sourdine, self.registre_sale = 0, False, False
        self.ordres_num, self.root_contenu, self.quantops = {}, {}, {}
        self.mon_num = self.etat.get('ordres_num', 0); self.mon_contenu = dict(self.etat.get('ordres') or {})
        self.repos = repos or (20 if invitation.genre == 'grand' else 5)
        self.reveil, self.prochain = asyncio.Event(), 0; transport.reveil = self.reveil

    @property
    def nom(self): return self.compte.prive['pseudo']

    # — ce qui est écrit à une place —
    def emballer(self):
        while True:
            if self.inv.genre == 'duo':
                corps = {'n': self.nom, 'x': b64(self.x.public_key().public_bytes_raw())}
                if self.session: corps['s'] = b64(chiffrer(self.session, json.dumps(self.miens, ensure_ascii=False).encode()))
                elif self.ancien: corps['s'] = self.ancien      # pas encore lu par l'autre : je le garde tel quel en attendant sa clé
            else: corps = {'n': self.nom, 'm': self.miens}
            j = json.dumps(corps, ensure_ascii=False, separators=(',', ':')).encode()
            p = self.place.to_bytes(2, 'big')
            v = chiffrer(self.inv.cle, self.moi + self.signeur.sign(derive('signature', self.inv.id, p, self.moi, j)) + j, p)
            if len(v) <= self.inv.taille: return v
            if len(self.miens) <= 1: raise Erreur('Message trop long.')
            self.miens.pop(0)

    def deballer(self, place, v):
        """(clé publique, corps), ou None si ce n'est pas signé et bien formé."""
        p = place.to_bytes(2, 'big')
        try:
            clair = dechiffrer(self.inv.cle, v, p)
            pub, sig, j = clair[:32], clair[32:96], clair[96:]
            Ed25519PublicKey.from_public_bytes(pub).verify(sig, derive('signature', self.inv.id, p, pub, j))
            corps = json.loads(j); nom_valide(corps['n'])
            return pub, corps
        except (InvalidTag, InvalidSignature, ValueError, KeyError, TypeError, AttributeError, RecursionError, Erreur): return None

    # — arriver —
    async def entrer(self):
        await self.t.ouvrir(self.inv, creer=self.etat.get('hote', False))
        if self.inv.genre == 'duo':
            self.place = 0 if self.etat.get('hote') else 1
            v = await self.t.lire(self.place)
            deja = v and self.deballer(self.place, v)
            if deja and deja[0] != self.moi: raise Erreur('Cette invitation a déjà servi à quelqu\'un d\'autre. Demandes-en une nouvelle.')
            if deja and isinstance(deja[1].get('s'), str): self.ancien = deja[1]['s']
        else: await self.s_asseoir()
        self.sale = True

    async def regarder_la_salle(self):
        occupees = {}
        async def regarder(i): occupees[i] = self.deballer(i, await self.t.lire(i) or b'')
        prises = [i for i, s in enumerate(await self.t.versions()) if s is not None]
        for k in range(0, len(prises), 16): await asyncio.gather(*map(regarder, prises[k:k + 16]))
        return occupees

    def libres(self, occupees):
        limite = maintenant() - self.OUBLI
        def libre(i):
            d = occupees.get(i)
            return not d or not d[1].get('m') or max((m[0] for m in messages_valides(d[1]['m'])), default=0) < limite
        # Une place vide jamais utilisée d'abord ; une place muette seulement s'il n'y a plus rien d'autre.
        return [i for i in range(self.inv.places) if not occupees.get(i)] or [i for i in range(self.inv.places) if libre(i)]

    async def s_asseoir(self):
        occupees = await self.regarder_la_salle()
        for i, d in occupees.items():
            if d and d[0] == self.moi: self.place = i; self.reprendre(d[1]); return
        vides = self.libres(occupees)
        if not vides: raise Erreur(T('Salon plein ({places} personnes).', places=self.inv.places))
        debut = [i for i in vides if i < 512]      # le grand salon se remplit par le début : Veilid.versions() lit la suite seulement s'il le faut
        self.place = secrets.choice(debut if len(debut) > 100 else vides)

    async def se_deplacer(self):
        """Quelqu'un est assis à ma place : je regarde la salle et j'en prends une vraiment libre. S'il n'y en a pas, la plus petite clé
        garde la place et l'autre lit seulement ; sinon les deux se réécriraient sans fin."""
        rival, self.rival = self.rival, None
        autres = [i for i in self.libres(await self.regarder_la_salle()) if i != self.place]
        if autres: self.place = secrets.choice(autres)
        elif rival < self.moi:
            self.place, self.debout = None, time.monotonic() + 60
            self.dire('info', 'Le salon est plein et ma place est prise. Je lis encore, et je réessaie chaque minute.')

    async def se_rasseoir(self):
        libres = self.libres(await self.regarder_la_salle())
        if libres: self.place, self.debout, self.sale = secrets.choice(libres), None, True; self.dire('info', "Une place s'est libérée : tu peux écrire.")
        else: self.debout = time.monotonic() + 60

    def reprendre(self, corps):
        self.miens = messages_valides(corps.get('m')); self.dernier = max([self.dernier] + [m[0] for m in self.miens])

    def montrer_les_miens(self, nom):
        """Ceux que cette fenêtre n'a pas encore montrés : écrits avant de la rouvrir, ou sur mon autre ordinateur, avec le même compte."""
        for m in self.miens:
            if not self.deja_vu(self.moi, m): self.noter(self.moi, m); self.montrer(self.nom_affiche(nom, self.moi), *m)
        self.dernier = max([self.dernier] + [m[0] for m in self.miens])

    @staticmethod
    def marque(m): return m[0], blake3(m[1].encode('utf-8', 'surrogatepass')).digest(8)      # l'heure ne suffit pas : deux ordinateurs peuvent écrire à la même milliseconde

    def deja_vu(self, pub, m):
        vus, m = self.lus.get(pub), self.marque(m)
        return bool(vus) and (m in vus or m[0] < max(vus)[0] - self.RETARD or len(vus) >= 200 and m < min(vus))

    def noter(self, pub, m):
        vus = self.lus.setdefault(pub, set()); vus.add(self.marque(m))
        if len(vus) > 200: vus.remove(min(vus))

    def montrer(self, nom, t, texte):
        if maintenant() < self.sourdine_jusqu: return          # en sourdine : je ne vois rien pendant ce temps
        corps_propre, retires = propre(texte)
        self.dire('message', nom, min(t, maintenant()), corps_propre)
        if retires: self.dire('info', T('{n} caractère(s) caché(s) retiré(s) du message de {nom}. Relis avant de coller dans un terminal.', n=retires, nom=nom))

    # — vivre —
    async def vivre(self):
        """Tourne jusqu'à l'annulation. Une panne du réseau se dit une fois, puis on réessaie."""
        panne = False
        while True:
            try:
                await self.tour()
                if panne: self.dire('info', 'Reconnecté.')
                panne = False
            except Erreur as e: self.dire('info', str(e))
            except Exception as e:
                if not panne: self.dire('info', T('Le réseau Veilid ne répond pas, je réessaie. ({e})', e=type(e).__name__))
                panne = True
            try: await asyncio.wait_for(self.reveil.wait(), self.repos)
            except TimeoutError: pass
            self.reveil.clear()

    async def tour(self):
        await self.publier(); await self.publier_ordres()      # d'abord ce que j'ai à dire
        await self.appliquer_ordres()                          # et ce que root ou les quantops ont ordonné
        signales = sorted(self.t.signales); self.t.signales.clear()
        if signales and time.monotonic() < self.prochain:      # Veilid a dit quelles places ont changé : je lis celles-là seulement
            for i, v in zip(signales, await asyncio.gather(*map(self.t.lire, signales))): self.recevoir(i, v or b'')
        else:
            if self.debout is not None and time.monotonic() >= self.debout: await self.se_rasseoir()
            await self.tout_relire(); self.prochain = time.monotonic() + self.repos
        await self.publier(); await self.publier_ordres()

    async def tout_relire(self):
        versions = await self.t.versions()
        changees = [i for i, s in enumerate(versions) if s is not None and s != self.vus.get(i)]
        for k in range(0, len(changees), 16):
            lot = changees[k:k + 16]
            for i, v in zip(lot, await asyncio.gather(*map(self.t.lire, lot))):
                if self.recevoir(i, v or b''): self.vus[i] = versions[i]      # sinon il reste des messages à montrer : à relire

    async def publier(self):
        if self.rival: await self.se_deplacer()
        if self.sale and self.place is not None:
            self.sale = False; v = self.emballer()
            try: await self.t.ecrire(self.place, v)
            except Exception: self.sale = True; raise

    def recevoir(self, place, v):
        """Faux s'il reste des messages retenus à cette place."""
        d = self.deballer(place, v)
        if place == self.place:
            if d and d[0] == self.moi: self.reconnaitre(d[1]); return True
            self.sale = True
            if self.inv.genre != 'duo' and d:       # deux personnes ont pris la même place en même temps : je change, et je lis quand même l'autre
                self.rival = d[0]
        if not d: return True
        pub, corps = d
        if self.inv.genre == 'duo':
            if not self.rencontrer(pub, corps): return True
        for m in self.messages(corps):
            if self.deja_vu(pub, m): continue
            if not self.laisser_passer(place, pub, corps['n']): return False
            self.noter(pub, m); self.montrer(self.nom_affiche(corps['n'], pub), *m)
        return True

    def messages(self, corps):
        if self.inv.genre != 'duo': return messages_valides(corps.get('m'))
        try: return messages_valides(json.loads(dechiffrer(self.session, db64(corps['s'])))) if self.session and 's' in corps else []
        except (InvalidTag, ValueError, TypeError, RecursionError): return []

    def reconnaitre(self, corps):
        """C'est bien ma signature, mais peut-être une ancienne page remise par quelqu'un d'autre pour effacer la suite, ou mon autre ordinateur.
        Je réunis les deux, et je réécris seulement s'il manque un de mes messages."""
        la = self.messages(corps); tous = sorted(self.miens + [m for m in la if m not in self.miens])[-20:]
        if any(m not in la for m in tous):
            if not self.sale and not self.efface and all(self.deja_vu(self.moi, m) for m in la):        # rien de neuf dedans : ce n'est pas mon autre ordinateur qui écrit
                self.efface = True; self.dire('info', "Une ancienne version de ma page a été remise, par quelqu'un ou par mon autre ordinateur. J'ai rétabli mes messages.")
            self.sale = True
        self.miens = tous; self.montrer_les_miens(corps['n'])

    def laisser_passer(self, place, pub, nom):
        """La première personne lue à une place a son propre compte ; toutes les autres à cette place s'en partagent un : changer d'identité ne redonne
        rien, et inonder la place de quelqu'un ne le fait pas taire. Ce qui dépasse attend, et c'est dit une fois."""
        qui = place, self.titulaires.setdefault(place, pub) == pub
        reste, avant = self.debits.get(qui, (self.RAFALE, time.monotonic())); t = time.monotonic()
        reste = min(self.RAFALE, reste + t - avant); ok = reste >= 1
        self.debits[qui] = (reste - ok, t)
        if not ok and qui not in self.bavards:
            self.bavards.add(qui); self.dire('info', T('{nom} envoie trop de messages. Je les montre plus lentement.', nom=self.nom_affiche(nom, pub)))
        return ok

    def rencontrer(self, pub, corps):
        """À deux : la première personne arrivée est la bonne, pour toujours. Une autre est ignorée."""
        if self.etat.get('pair') not in (None, b64(pub)):
            if not self.alerte: self.dire('info', "Quelqu'un d'autre essaie d'utiliser cette invitation. Je l'ignore.")
            self.alerte = True; return False
        if self.session: return True
        try: autre = db64(corps['x']); commun = self.x.exchange(X25519PublicKey.from_public_bytes(autre))
        except (KeyError, ValueError, TypeError): return False
        x = self.x.public_key().public_bytes_raw()
        a, b = (self.moi + x, pub + autre) if self.etat.get('hote') else (pub + autre, self.moi + x)
        self.session, self.entente = derive('duo', commun, self.inv.secret, a, b), a + b
        if not self.etat.get('pair'): self.etat['pair'] = b64(pub); self.compte.garder()
        self.dire('info', T("{nom} est là. Pour être sûr que c'est la bonne personne : /controle", nom=self.nom_affiche(corps['n'], pub)))
        if self.ancien: self.miens, self.ancien = self.messages({'s': self.ancien}), None
        self.miens = (self.miens + self.attente)[-20:]; self.attente = []; self.montrer_les_miens(self.nom); self.sale = True; self.reveil.set()
        return True

    def controle(self):
        """8 mots à comparer de vive voix. Argon2id rend trop long de fabriquer une fausse clé qui donne les mêmes."""
        if not self.session: raise Erreur("Le contrôle sert à deux, une fois l'autre arrivé.")
        o = Argon2id(salt=self.inv.id[:16], length=8, iterations=3, lanes=4, memory_cost=65536).derive(self.entente)
        return ' '.join(MOTS[i] for i in o)

    def nom_affiche(self, nom, pub):
        """Le premier arrivé garde le nom ; une autre personne avec le même nom devient nom#2."""
        rang = self.noms.setdefault(nu_nom(nom), [])
        if pub not in rang: rang.append(pub)
        return nom if rang[0] == pub else f'{nom}#{rang.index(pub) + 1}'

    def envoyer(self, texte):
        texte = propre(texte)[0].strip('\n')
        if not texte.strip(): return
        if self.debout is not None: raise Erreur("Le salon est plein : je ne peux pas écrire pour l'instant.")
        if contient_secret(texte, self.compte.cle): raise Erreur('Message retenu : il contient ta clé Blake ou tes mots de récupération.')
        self.dernier = max(self.dernier + 1, maintenant())
        m = [self.dernier, texte]
        cout = len(json.dumps(m, ensure_ascii=False).encode()) * (4 / 3 if self.inv.genre == 'duo' else 1)
        if cout > self.inv.taille - 330: raise Erreur(T('Message trop long pour ce salon (environ {n} caractères au plus).', n=int((self.inv.taille - 330) * (.74 if self.inv.genre == 'duo' else 1))))
        if self.inv.genre == 'duo' and not self.session:
            self.attente.append(m); self.dire('info', "L'autre n'est pas encore arrivé. Le message partira à son arrivée.")
        else: self.miens = (self.miens + [m])[-20:]; self.sale = True
        self.noter(self.moi, m); self.dire('message', self.nom, m[0], texte); self.reveil.set()

    def renommer(self, nom):
        self.compte.prive['pseudo'] = nom_valide(nom); self.compte.garder()
        rang = self.noms.setdefault(nu_nom(nom), [])
        if self.moi not in rang: rang.append(self.moi)
        self.sale = True; self.reveil.set()

    # — registre d'ordres : rôles et /silence —
    def _pub_de(self, nom):
        base, _, rang = nom.strip().partition('#')
        pubs = self.noms.get(nu_nom(base)); i = int(rang) - 1 if rang.isdigit() else 0
        if not pubs or not 0 <= i < len(pubs): raise Erreur(T("{nom} n'a encore rien écrit ici : je ne connais pas sa clé.", nom=nom.strip()))
        return pubs[i]

    def _ma_cle_registre(self):
        """(privée, publique) du registre que je peux écrire : celui de root, ou le mien si root m'a nommé quantop. Sinon None."""
        if self.suis_root:
            try: return bytes.fromhex(self.etat['root_prive']), self.racine
            except (KeyError, ValueError): return None
        return (self.signeur_prive, self.moi) if self.moi_b64 in (self.root_contenu.get('quantops') or []) else None

    def _exige_role(self):
        if self.racine is None: raise Erreur("Ce salon n'a pas de rôles.")
        cle = self._ma_cle_registre()
        if not cle: raise Erreur('Réservé à root et aux quantops.')
        return cle

    def silence(self, nom, secondes):
        self._exige_role()
        cb = b64(self._pub_de(nom))
        if cb == self.moi_b64: raise Erreur('On ne met pas root ni soi-même en sourdine.')
        if not self.suis_root and (cb == self.root_contenu.get('root') or cb in (self.root_contenu.get('quantops') or [])):
            raise Erreur('Un quantop ne peut rien contre root ni un autre quantop.')
        secondes = max(1, min(int(secondes or 0), 7 * 86400))
        sil = dict(self.mon_contenu.get('silence') or {}); sil[cb] = maintenant() + secondes * 1000
        self.mon_contenu['silence'] = sil; self.registre_sale = True; self.reveil.set()

    def nommer_quantop(self, nom, enlever=False):
        if self.racine is None: raise Erreur("Ce salon n'a pas de rôles.")
        if not self.suis_root: raise Erreur('Réservé à root.')
        b = b64(self._pub_de(nom)); qs = list(self.mon_contenu.get('quantops') or [])
        if enlever: qs = [x for x in qs if x != b]
        elif b not in qs:
            if len(qs) >= 10: raise Erreur('Dix quantops au plus.')
            qs.append(b)
        self.mon_contenu['quantops'] = qs; self.registre_sale = True; self.reveil.set()

    async def appliquer_ordres(self):
        """Lit le registre de root, puis ceux des quantops qu'il nomme, et calcule jusqu'où je suis en sourdine. Un vieux numéro ne change rien."""
        if self.racine is None or not hasattr(self.t, 'lire_registre'): return
        cle_registre = b64(self.racine)              # le record de root est repéré par sa clé (séparée) ; son contenu dit quelle identité de message est root
        v = await self.t.lire_registre(self.racine); r = v and lire_ordres(self.racine, v)
        if r and r[0] > self.ordres_num.get(cle_registre, 0): self.ordres_num[cle_registre], self.root_contenu = r[0], r[1]
        actifs = []
        for qb in (self.root_contenu.get('quantops') or []):
            try: qpub = db64(qb)
            except (ValueError, TypeError): continue
            vv = await self.t.lire_registre(qpub); rr = vv and lire_ordres(qpub, vv)
            if rr and rr[0] > self.ordres_num.get(qb, 0): self.ordres_num[qb], self.quantops[qb] = rr[0], rr[1]
            if qb in self.quantops: actifs.append((qb, self.quantops[qb]))
        self.sourdine_jusqu = silence_jusqu(self.moi_b64, self.root_contenu.get('root', ''), self.root_contenu, actifs)
        sourd = maintenant() < self.sourdine_jusqu
        if sourd and not self.en_sourdine: self.en_sourdine = True; self.dire('info', T('Tu es en sourdine encore {s} s. Tu ne vois rien d\'ici là.', s=round((self.sourdine_jusqu - maintenant()) / 1000)))
        elif not sourd and self.en_sourdine: self.en_sourdine = False; self.dire('info', 'La sourdine est levée.')

    async def publier_ordres(self):
        cle = self._ma_cle_registre()
        if self.registre_sale and cle and hasattr(self.t, 'ecrire_registre'):
            if self.suis_root: self.mon_contenu['root'] = self.moi_b64      # root publie son identité de message, pour qu'on le protège
            self.registre_sale = False; self.mon_num += 1
            self.etat['ordres_num'], self.etat['ordres'] = self.mon_num, self.mon_contenu; self.compte.garder()
            try: await self.t.ecrire_registre(cle[0], signer_ordres(cle[0], self.mon_num, self.mon_contenu))
            except Exception: self.registre_sale = True; raise

    async def quitter(self):
        """Vide ma place : mes messages disparaissent du salon (pas des écrans des autres)."""
        if self.place is not None: await self.t.ecrire(self.place, b'\0')


def nu_nom(nom): return nu(nom.lower().translate(str.maketrans('01i', 'oll'))) + re.sub(r'\D', '', nom.translate(str.maketrans('', '', '01')))      # Niko, N1k0 et Nlko : même nom
def maintenant(): return int(time.time() * 1000)


def messages_valides(liste):
    if not isinstance(liste, list): return []
    return sorted([m for m in liste[-50:] if isinstance(m, list) and len(m) == 2 and type(m[0]) is int and 0 < m[0] < 2**53 and isinstance(m[1], str)], key=lambda m: m[0])


class Veilid:
    """Le salon dans un registre Veilid. Le nœud ne voit que du chiffré ; les messages des autres programmes du nœud sont ignorés."""
    api = rc = None; noeud = NOEUD
    def __init__(self): self.reveil, self.signales = None, set()

    async def ouvrir(self, inv, creer):
        import veilid; from veilid import types as T
        self.T, self.inv = T, inv
        async def nouvelle(u):
            if u.kind == veilid.VeilidUpdateKind.VALUE_CHANGE and u.detail.key == self.cle:
                self.signales.update(i for a, b in u.detail.subkeys for i in range(a, min(b, inv.places - 1) + 1)); self.reveil.set()
        try: self.api = await veilid.json_api_connect(*self.noeud, nouvelle)
        except OSError: raise Erreur("Aucun nœud Veilid sur cet ordinateur (127.0.0.1:5959). Voir LISEZ-MOI-TABARNAK, « Le nœud ».")
        K = T.CryptoKind.CRYPTO_KIND_VLD0
        pub = Ed25519PrivateKey.from_private_bytes(inv.proprietaire).public_key().public_bytes_raw()
        paire = T.KeyPair.from_value(K, T.BareKeyPair.from_parts(T.BarePublicKey.from_bytes(pub), T.BareSecretKey.from_bytes(inv.proprietaire)))
        plan = T.DHTSchema.dflt(inv.places)
        self.cle = await self.api.get_dht_record_key(plan, paire.key(), T.SharedSecret.from_value(K, T.BareSharedSecret.from_bytes(inv.registre)))
        self.rc = await self.api.new_routing_context()
        try:
            if creer:                             # le créateur fabrique le registre ; s'il existe déjà, Veilid refuse et on l'ouvre
                try: d = await self.rc.create_dht_record(K, plan, paire); await self.rc.close_dht_record(d.key)
                except veilid.VeilidAPIError: pass
            await self.rc.open_dht_record(self.cle, paire)
        except veilid.VeilidAPIErrorKeyNotFound: raise Erreur("Salon introuvable. L'autre personne doit l'avoir ouvert au moins une fois ; réessaie dans une minute.")
        except (veilid.VeilidAPIErrorTryAgain, veilid.VeilidAPIErrorTimeout): raise Erreur("Le réseau Veilid n'est pas prêt. Réessaie dans une minute.")
        await self.rc.watch_dht_values(self.cle)

    async def lire(self, i):
        v = await self.rc.get_dht_value(self.cle, self.T.ValueSubkey(i), True)
        return v and v.data

    async def versions(self):
        async def bout(a, b): return (await self.rc.inspect_dht_record(self.cle, [(self.T.ValueSubkey(a), self.T.ValueSubkey(b))], self.T.DHTReportScope.UPDATE_GET)).network_seqs
        n = self.inv.places; debut = await bout(0, min(511, n - 1))
        if n <= 512: return debut
        return debut + (await bout(512, n - 1) if sum(x is not None for x in debut) > 400 else [None] * (n - 512))

    async def ecrire(self, i, octets):
        for _ in range(4):                        # une valeur plus récente existait (ancienne session) : la suivante passe devant
            r = await self.rc.set_dht_value(self.cle, self.T.ValueSubkey(i), octets)
            if r is None or r.data == octets: return
        raise Erreur("Ma place est contestée, je réessaie.")

    # — registre d'ordres : un record Veilid séparé par identité (root, chaque quantop). Repéré par la clé publique + un secret tiré du salon :
    #   tout le monde peut lire, seul le propriétaire (celui qui a la clé privée) peut écrire. Chemin vérifié uniquement par --reseau (deux nœuds).
    async def _record_registre(self, pub, prive=None):
        import veilid; T = self.T; K = T.CryptoKind.CRYPTO_KIND_VLD0
        self.records = getattr(self, 'records', {})
        if bytes(pub) in self.records: return self.records[bytes(pub)]
        ss = T.SharedSecret.from_value(K, T.BareSharedSecret.from_bytes(derive('registre ordres', self.inv.secret)))
        plan = T.DHTSchema.dflt(1)
        try:
            if prive is not None:
                paire = T.KeyPair.from_value(K, T.BareKeyPair.from_parts(T.BarePublicKey.from_bytes(pub), T.BareSecretKey.from_bytes(prive)))
                cle = await self.api.get_dht_record_key(plan, paire.key(), ss)
                try: d = await self.rc.create_dht_record(K, plan, paire); await self.rc.close_dht_record(d.key)
                except veilid.VeilidAPIError: pass
                await self.rc.open_dht_record(cle, paire)
            else:
                cle = await self.api.get_dht_record_key(plan, T.TypedKey.from_value(K, T.BarePublicKey.from_bytes(pub)), ss)
                await self.rc.open_dht_record(cle, None)
        except veilid.VeilidAPIError:
            self.records[bytes(pub)] = None; return None
        self.records[bytes(pub)] = cle; return cle

    async def lire_registre(self, pub):
        cle = await self._record_registre(pub)
        if cle is None: return None
        v = await self.rc.get_dht_value(cle, self.T.ValueSubkey(0), True)
        return v and v.data

    async def ecrire_registre(self, prive, v):
        pub = Ed25519PrivateKey.from_private_bytes(prive).public_key().public_bytes_raw()
        cle = await self._record_registre(pub, prive)
        if cle is not None: await self.rc.set_dht_value(cle, self.T.ValueSubkey(0), v)

    async def fermer(self):
        fins = [lambda c=c: self.rc and self.rc.close_dht_record(c) for c in getattr(self, 'records', {}).values() if c is not None]
        for faire in fins + [lambda: self.rc and self.rc.close_dht_record(self.cle), lambda: self.rc and self.rc.release(), lambda: self.api and self.api.release()]:
            try: await asyncio.wait_for(faire() or asyncio.sleep(0), 10)
            except Exception: pass


# ───────────────────────────── Essai entre deux ordinateurs : py blite.py essai ─────────────────────────────
async def etat_du_noeud():
    import veilid
    async def rien(_): pass
    api = await veilid.json_api_connect(*Veilid.noeud, rien)
    try: a = (await api.get_state()).attachment; return await api.veilid_version_string(), str(getattr(a.state, 'value', a.state)), a.public_internet_ready, a.live_peer_count
    finally: await api.release()


async def essai(code='', ecrire=lambda l: print(l, flush=True), patience=600, adieu=15):
    """Sans compte ni fenêtre, dans un salon jetable : dit à quelle étape ça bloque. Rend 0 si les deux ordinateurs se parlent.
    À la fin, il reste encore `adieu` secondes : l'autre attend peut-être ma réponse."""
    ecrire(T('Essai de BLITE CHAT {version} sur {systeme}.', version=VERSION, systeme=SYSTEME))
    try: version, etat, pret, pairs = await etat_du_noeud()
    except OSError: ecrire(T("1. Aucun nœud Veilid ne répond sur cet ordinateur (127.0.0.1:5959). C'est ça qui bloque : démarre le nœud, puis relance l'essai.")); return 1
    ecrire(T('1. Nœud Veilid {version} trouvé : {etat}, {pairs} voisins.', version=version, etat=etat, pairs=pairs))
    if not pret: ecrire(T("   Il n'est pas encore relié à Internet. Si ça reste comme ça, c'est la connexion ou le pare-feu de cet ordinateur."))
    try: inv = Invitation.lire(code) if code else Invitation('amis')
    except Erreur as e: ecrire(T(str(e))); return 1
    c = Compte(secrets.token_bytes(16), {'pseudo': SYSTEME, 'salon': {'invitation': inv.texte(), 'hote': not code}}, 'aucun'); c.garder = lambda: None
    recus, moi, debut = {}, secrets.token_hex(4), time.monotonic()
    def dire(genre, *a):
        if genre == 'info': ecrire('   ' + T(a[0])); return
        mot, _, reste = a[2].partition(' ')
        if mot == 'bonjour' and reste != moi and 'bonjour' not in recus: recus['bonjour'] = time.monotonic(); s.envoyer('reçu ' + reste)
        elif mot == 'reçu' and reste == moi: recus['reçu'] = time.monotonic()
    s = Salon(inv, Veilid(), c, dire); vie = None
    try:
        while True:
            try: await s.entrer(); break
            except Exception as e:
                await s.t.fermer()
                if time.monotonic() - debut > min(90, patience): ecrire(T("2. Le salon d'essai ne s'ouvre pas. C'est ça qui bloque. {e}", e=T(str(e)) if isinstance(e, Erreur) else type(e).__name__)); return 1
                await asyncio.sleep(3)
        ecrire(T("2. Salon d'essai ouvert."))
        if not code: ecrire(T("   Sur l'autre ordinateur, tape :\n\n   python3 blite.py essai {code}\n\n   (sous Windows : py blite.py …) J'attends l'autre 10 minutes.", code=inv.texte()))
        s.envoyer('bonjour ' + moi); vie, debut = asyncio.create_task(s.vivre()), time.monotonic()
        while len(recus) < 2 and time.monotonic() - debut < (patience if not code else min(120, patience)): await asyncio.sleep(.05)
        if len(recus) == 2: await asyncio.sleep(adieu); ecrire(T('3. Message reçu et réponse reçue ({s} s). Tout marche entre ces deux ordinateurs.', s=round(max(recus.values()) - debut))); return 0
        ecrire(T("3. Je reçois l'autre ordinateur ({s} s), mais il ne reçoit pas le mien.", s=round(recus['bonjour'] - debut)) if recus else T("3. Rien reçu de l'autre ordinateur. Regarde ce que l'essai dit de son côté.")); return 1
    finally:
        if vie: vie.cancel()
        try: await asyncio.wait_for(s.quitter(), 10)
        except Exception: pass
        await s.t.fermer()


# ───────────────────────────── Fenêtre ─────────────────────────────
def fenetre():
    import tkinter as tk
    from tkinter import messagebox, ttk
    NOIR, FOND, CHAMP, VERT, PALE, SOMBRE, ALERTE = '#000000', '#000a00', '#001500', '#00ff41', '#d6ffd9', '#6fdc87', '#ffd166'
    POLICE = {'Windows': 'Consolas', 'Mac': 'Menlo', 'Linux': 'DejaVu Sans Mono'}[SYSTEME]

    class Pluie(tk.Canvas):
        """La pluie de caractères derrière la connexion. Elle s'arrête dès qu'on entre dans le salon."""
        SIGNES = 'アイウエオカキクケコ0123456789BLITECHAT$#@'
        def __init__(self, parent):
            super().__init__(parent, bg=NOIR, highlightthickness=0)
            self.colonnes, self.minuterie = [], None
            self.bind('<Configure>', self.refaire); self.bind('<Destroy>', lambda e: self.minuterie and self.after_cancel(self.minuterie)); self.tomber()

        def refaire(self, e):
            self.delete('all'); self.colonnes = []
            for x in range(8, e.width, 18):
                y = secrets.randbelow(max(e.height, 1)) - 200
                corps = self.create_text(x, y, anchor='s', fill='#0a5a1f', font=(POLICE, 11), text='\n'.join(secrets.choice(self.SIGNES) for _ in range(6 + secrets.randbelow(12))))
                self.colonnes.append([corps, self.create_text(x, y + 16, anchor='s', fill=VERT, font=(POLICE, 11), text='0'), 7 + secrets.randbelow(11)])

        def tomber(self):
            bas = self.winfo_height()
            for corps, tete, pas in self.colonnes:
                self.move(corps, 0, pas); self.move(tete, 0, pas); self.itemconfigure(tete, text=secrets.choice(self.SIGNES))
                if self.coords(corps)[1] > bas + 300:
                    d = -bas - 300 - secrets.randbelow(200); self.move(corps, 0, d); self.move(tete, 0, d)
            self.minuterie = self.after(70, self.tomber)

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title(T('BLITE CHAT · prototype')); self.configure(bg=NOIR); self.geometry('980x740'); self.minsize(720, 620)
            self.boite, self.compte, self.salon, self.tache, self.rapport, self.corps = queue.Queue(), None, None, None, None, []
            self.boucle = asyncio.new_event_loop(); threading.Thread(target=self.boucle.run_forever, daemon=True).start()
            self.protocol('WM_DELETE_WINDOW', self.fermer); self.relever()
            self.connexion() if Compte.fichier().exists() else self.inscription()

        # — outils —
        def relever(self):
            while not self.boite.empty(): f = self.boite.get(); f()
            self.minuterie = self.after(50, self.relever)

        def loin(self, travail, suite, bouton=None):
            """Fait le travail long hors de l'écran, puis la suite sur l'écran. Une Erreur s'affiche dans la carte."""
            if bouton: bouton.configure(state='disabled')
            carte = self.carte_
            def finir(f):
                if carte.winfo_exists():
                    if bouton: bouton.configure(state='normal')
                    f()
            def fil():
                try: r = travail()
                except Erreur as e: m = str(e); self.boite.put(lambda: finir(lambda: self.dire(m)))
                except Exception as e: m = T('Erreur imprévue : {e}', e=f'{type(e).__name__} {e}'); self.boite.put(lambda: finir(lambda: self.dire(m)))
                else: self.boite.put(lambda: finir(lambda: suite(r)))
            threading.Thread(target=fil, daemon=True).start()

        def carte(self, titre, texte='', largeur=520):
            for w in self.winfo_children(): w.destroy()
            self.unbind('<Return>'); self.cacher_captures(False)
            Pluie(self).place(relwidth=1, relheight=1)
            self.carte_ = c = tk.Frame(self, bg=FOND, highlightbackground=VERT, highlightthickness=1, padx=30, pady=22)
            c.place(relx=.5, rely=.5, anchor='center', width=largeur)
            tk.Label(c, text='BLITE CHAT_', bg=FOND, fg=VERT, font=(POLICE, 26, 'bold')).pack(anchor='w')
            tk.Label(c, text=T(titre), bg=FOND, fg=VERT, font=(POLICE, 13)).pack(anchor='w', pady=(2, 8))
            if texte: self.texte(texte)
            return c

        def texte(self, texte, couleur=PALE):
            l = tk.Label(self.carte_, text=T(texte), bg=FOND, fg=couleur, font=(POLICE, 10), justify='left', wraplength=self.carte_.place_info()['width'] and int(self.carte_.place_info()['width']) - 64)
            l.pack(anchor='w', pady=4); return l

        def champ(self, nom, cache=False, valeur='', a_la_main=False):
            tk.Label(self.carte_, text=T(nom), bg=FOND, fg=SOMBRE, font=(POLICE, 10)).pack(anchor='w', pady=(8, 2))
            e = tk.Entry(self.carte_, show='•' if cache else '', bg=CHAMP, fg=VERT, insertbackground=VERT, relief='flat', font=(POLICE, 13), highlightthickness=1,
                         highlightbackground='#00aa2a', highlightcolor=VERT)
            e.insert(0, valeur); e.pack(fill='x', ipady=6)
            if a_la_main:                          # une lettre à la fois : collage, glisser-déposer et clic du milieu sont refusés
                e.configure(validate='key', validatecommand=(self.register(lambda ajout, genre: genre != '1' or len(ajout) == 1), '%S', '%d'))
            return e

        def bouton(self, texte, action, plein=True, parent=None, **place):
            b = tk.Button(parent or self.carte_, text=T(texte), command=action, relief='flat', cursor='hand2', font=(POLICE, 11, 'bold'), padx=12, pady=7, bg=VERT if plein else CHAMP,
                          fg=NOIR if plein else VERT, activebackground=PALE, activeforeground=NOIR, disabledforeground='#2c6b3a', highlightthickness=0 if plein else 1, highlightbackground='#00aa2a')
            b.pack(**(place or {'fill': 'x', 'pady': (12, 0)})); return b

        def dire(self, texte):
            if not self.carte_.winfo_exists(): return
            if not getattr(self, 'message', None) or not self.message.winfo_exists() or self.message.master is not self.carte_: self.message = self.texte('', ALERTE)
            self.message.configure(text=T(texte))

        def cacher_captures(self, oui):
            """Windows : la fenêtre n'apparaît pas dans les captures d'écran pendant que la clé ou les mots sont affichés."""
            if SYSTEME != 'Windows': return
            import ctypes
            self.update_idletasks()
            ctypes.windll.user32.SetWindowDisplayAffinity(ctypes.windll.user32.GetAncestor(self.winfo_id(), 2), 0x11 if oui else 0)

        # — premier accès —
        def inscription(self):
            self.carte('Premier accès', "Ton nom d'utilisateur et ton courriel restent sur cet ordinateur. Dans le salon, on voit seulement ton pseudo.")
            nom, passe, courriel = self.champ("Nom d'utilisateur"), self.champ('Mot de passe (10 caractères au moins)', True), self.champ('Courriel')
            def suite():
                if not nom.get().strip(): return self.dire("Choisis un nom d'utilisateur.")
                if len(passe.get()) < 10: return self.dire('Mot de passe : 10 caractères au moins.')
                try: code = CodeCourriel(courriel.get().strip())
                except Erreur as e: return self.dire(str(e))
                self.neuf = {'nom': nom.get(), 'passe': passe.get(), 'courriel': code.adresse, 'verifie': False}; self.courriel(code)
            self.bouton('Continuer', suite); self.bouton("J'ai déjà mes 30 mots", self.recuperation, False)
            self.bind('<Return>', lambda e: suite()); nom.focus_set()

        def courriel(self, code):
            self.carte('Vérifier ton courriel', T("Aucun service d'envoi n'est fourni avec ce prototype. Pour envoyer le code à {adresse}, donne les accès d'une boîte d'envoi (SMTP). Ils servent une fois et ne sont pas gardés.", adresse=code.adresse))
            serveur, usager, passe = self.champ('Serveur SMTP (TLS, port 465)'), self.champ('Utilisateur SMTP (adresse complète)'), self.champ('Mot de passe SMTP', True)
            def parti(_):
                self.carte('Vérifier ton courriel', T('Code envoyé à {adresse}. Il est bon 10 minutes.', adresse=code.adresse))
                saisie = self.champ('Code à 6 chiffres')
                def confirmer():
                    try: bon = code.verifier(saisie.get())
                    except Erreur as e: return self.dire(str(e))
                    if not bon: return self.dire('Ce n\'est pas le bon code.')
                    self.neuf['verifie'] = True; self.montrer_cle()
                self.bouton('Confirmer', confirmer); self.bind('<Return>', lambda e: confirmer()); saisie.focus_set()
            def envoyer():
                a = serveur.get().strip(), usager.get().strip(), passe.get(), usager.get().strip()
                if not all(a): return self.dire('Remplis les trois champs, ou continue sans vérifier.')
                self.dire('Envoi…'); self.loin(lambda: code.envoyer(*a), parti, b)
            b = self.bouton('Envoyer le code', envoyer); self.bouton('Continuer sans vérifier mon courriel', self.montrer_cle, False)

        def montrer_cle(self):
            graine = self.neuf.setdefault('graine', secrets.token_bytes(28)); cle = cle_de(graine)
            self.carte('Ta clé Blake', "Écris-la sur papier et range-la hors ligne. Pas de photo, pas de courriel, pas de clavardage. À l'étape suivante, elle disparaît et tu la tapes à partir du papier.")
            self.cacher_captures(True)
            tk.Label(self.carte_, text=coder('clé', cle), bg=CHAMP, fg=VERT, font=(POLICE, 15), pady=14, wraplength=440).pack(fill='x', pady=8)
            self.bouton("Je l'ai écrite", self.taper_cle)

        def taper_cle(self):
            self.carte('Tape ta clé Blake', 'À la main, à partir de ton papier. Le collage est désactivé. Les tirets sont facultatifs.')
            saisie = self.champ('Clé Blake', a_la_main=True)
            def verifier():
                try: bon = decoder('clé', saisie.get()) == cle_de(self.neuf['graine'])
                except Erreur as e: return self.dire(str(e))
                if not bon: return self.dire("Ce n'est pas cette clé.")
                saisie.delete(0, 'end'); self.montrer_mots()
            self.bouton('Confirmer', verifier); self.bouton('Revoir la clé', self.montrer_cle, False)
            self.bind('<Return>', lambda e: verifier()); saisie.focus_set()

        def montrer_mots(self):
            self.carte('Tes 30 mots de récupération', "Même secret que ta clé. Ils servent si cet ordinateur brise ou si tu oublies ton mot de passe. Écris-les dans l'ordre : ils ne seront plus jamais affichés.", 720)
            self.cacher_captures(True); g = tk.Frame(self.carte_, bg=CHAMP, padx=10, pady=10); g.pack(fill='x', pady=8)
            for i, m in enumerate(graine_en_mots(self.neuf['graine'])):
                tk.Label(g, text=f'{i + 1:2} {m}', bg=CHAMP, fg=VERT, font=(POLICE, 11), anchor='w').grid(row=i % 10, column=i // 10, sticky='w', padx=8, pady=1)
            for k in range(3): g.columnconfigure(k, weight=1)
            fait = tk.BooleanVar(self)
            tk.Checkbutton(self.carte_, text=T("J'ai écrit mes 30 mots sur papier"), variable=fait, command=lambda: b.configure(state='normal' if fait.get() else 'disabled', bg=VERT if fait.get() else CHAMP),
                           bg=FOND, fg=PALE, selectcolor=CHAMP, activebackground=FOND, activeforeground=PALE, font=(POLICE, 11)).pack(anchor='w', pady=4)
            def sceller():
                n = self.neuf; prive = {'courriel': n['courriel'], 'verifie': n['verifie'], 'pseudo': nom_au_hasard()}
                self.dire('Scellement dans la puce…'); self.loin(lambda: Compte.creer(n['nom'], n['passe'], cle_de(n['graine']), prive), self.scelle, b)
            b = self.bouton('Sceller et effacer de l\'écran', sceller); b.configure(state='disabled', bg=CHAMP)

        def scelle(self, compte):
            self.compte, self.neuf = compte, None
            if compte.abri == 'aucun':
                self.carte('Compte créé, sans puce', T("Je n'ai pas pu utiliser {abri} de cet ordinateur. Ta clé est protégée par ton mot de passe seulement : quelqu'un qui copie le fichier peut essayer des mots de passe.\n\n{avis}", abri=T(ABRI[SYSTEME]), avis=compte.avis))
            else: self.carte('Clé scellée', T("Ta clé est scellée par {abri} de cet ordinateur, et effacée de l'écran. Il te faudra ton mot de passe à chaque ouverture.", abri=T(ABRI[SYSTEME])))
            self.bouton('Entrer', self.choix)

        # — retours —
        def connexion(self):
            self.carte('Connexion')
            nom, passe = self.champ("Nom d'utilisateur"), self.champ('Mot de passe', True)
            def entrer():
                a = nom.get(), passe.get(); passe.delete(0, 'end'); self.dire('Vérification…')
                def ouvert(c): self.compte = c; self.choix() if not c.prive.get('salon') else self.ouvrir_salon()
                self.loin(lambda: Compte.ouvrir(*a), ouvert, b)
            b = self.bouton('Connexion', entrer); self.bouton('Récupérer avec mes 30 mots', self.recuperation, False)
            self.bind('<Return>', lambda e: str(b['state']) == 'normal' and entrer()); nom.focus_set()

        def recuperation(self):
            self.carte('Récupération', "Tape tes 30 mots dans l'ordre. Les accents sont facultatifs. Ta clé sera scellée de nouveau sur cet ordinateur.", 640); self.cacher_captures(True)
            mots = tk.Text(self.carte_, height=5, wrap='word', bg=CHAMP, fg=VERT, insertbackground=VERT, relief='flat', font=(POLICE, 12), padx=8, pady=8); mots.pack(fill='x')
            nom, passe = self.champ("Nom d'utilisateur"), self.champ('Nouveau mot de passe (10 caractères au moins)', True)
            def recuperer():
                try: cle = cle_de(mots_en_graine(mots.get('1.0', 'end')))
                except Erreur as e: return self.dire(str(e))
                a = nom.get(), passe.get(); self.dire('Scellement…'); self.loin(lambda: Compte.creer(*a, cle), fini, b)
            def fini(c): c.prive.setdefault('pseudo', nom_au_hasard()); c.garder(); self.scelle(c)
            b = self.bouton('Récupérer', recuperer); self.bouton('Retour', self.connexion if Compte.fichier().exists() else self.inscription, False); mots.focus_set()

        # — salon —
        def choix(self):
            self.carte('Un seul salon à la fois')
            pseudo = self.champ('Ton pseudo dans le salon', valeur=self.compte.prive['pseudo'])
            def hasard(): pseudo.delete(0, 'end'); pseudo.insert(0, nom_au_hasard())
            self.bouton('Un autre au hasard', hasard, False)
            colle = self.champ('Invitation reçue')
            def aller(fabrique, hote):
                try: self.compte.prive['pseudo'] = nom_valide(pseudo.get()); i, racine = fabrique()
                except Erreur as e: return self.dire(str(e))
                salon = {'invitation': i.texte(), 'hote': hote}
                if racine: salon['root_prive'] = racine            # je suis root de ce salon : ma clé privée reste ici, jamais dans l'invitation
                self.compte.prive['salon'] = salon; self.compte.garder(); self.ouvrir_salon()
            def creer(genre):                                      # amis/grand : je crée une identité root ; duo reste sans rôles
                def f():
                    prive, pub = nouvelle_racine(); return Invitation(genre, root=pub), prive.hex()
                return f
            self.bouton('Rejoindre', lambda: aller(lambda: (Invitation.lire(colle.get()), None), False))
            self.texte('Ou crée le tien :', SOMBRE)
            self.bouton('À deux', lambda: aller(lambda: (Invitation('duo'), None), True), False)
            self.bouton('Entre amis · 32 personnes, longs messages', lambda: aller(creer('amis'), True), False)
            self.bouton('Grand salon · 1000 personnes, 650 caractères par message', lambda: aller(creer('grand'), True), False)

        def ouvrir_salon(self):
            try: inv = Invitation.lire(self.compte.prive['salon']['invitation'])
            except Erreur: self.compte.prive.pop('salon'); return self.choix()
            for w in self.winfo_children(): w.destroy()
            self.unbind('<Return>'); self.cacher_captures(False); self.corps = []
            bas = tk.Frame(self, bg=NOIR); bas.pack(side='bottom', fill='x', padx=12, pady=(0, 12))
            barre = tk.Frame(bas, bg=NOIR); barre.pack(side='bottom', fill='x', pady=(8, 0))
            self.copie = self.bouton('Copier le dernier message', self.copier_dernier, False, barre, side='left')
            self.bouton('Inviter', lambda: self.inviter(inv), False, barre, side='left', padx=8); self.bouton('Quitter le salon', self.quitter, False, barre, side='right')
            self.saisie = s = tk.Text(bas, height=1, wrap='word', bg=CHAMP, fg=VERT, insertbackground=VERT, relief='flat', font=(POLICE, 12), padx=10, pady=8, undo=True,
                                      highlightthickness=1, highlightbackground='#00aa2a', highlightcolor=VERT); s.pack(fill='x')
            cadre = tk.Frame(self, bg=NOIR); cadre.pack(fill='both', expand=True, padx=12, pady=(12, 8))
            style = ttk.Style(self); style.theme_use('clam'); style.configure('Vertical.TScrollbar', background='#0a5a1f', troughcolor=NOIR, bordercolor=NOIR, lightcolor='#0a5a1f', darkcolor='#0a5a1f', arrowcolor=VERT)
            style.map('Vertical.TScrollbar', background=[('disabled', CHAMP)]); defile = ttk.Scrollbar(cadre); defile.pack(side='right', fill='y')
            self.journal = j = tk.Text(cadre, state='disabled', wrap='word', bg=NOIR, fg=PALE, relief='flat', font=(POLICE, 11), padx=6, spacing1=3, yscrollcommand=defile.set,
                                       selectbackground='#0a5a1f', selectforeground=PALE, inactiveselectbackground='#0a5a1f', cursor='xterm', highlightthickness=0); j.pack(fill='both', expand=True); defile.configure(command=j.yview)
            for nom, couleur in (('heure', '#4f8f60'), ('nom', VERT), ('info', ALERTE)): j.tag_configure(nom, foreground=couleur)
            j.tag_configure('corps', lmargin1=48, lmargin2=48)      # la suite d'un message est en retrait : elle ne peut pas imiter le message de quelqu'un d'autre
            j.bind('<Button-3>' if SYSTEME != 'Mac' else '<Button-2>', self.copier_ici)
            s.bind('<Return>', self.envoyer); s.bind('<Shift-Return>', lambda e: None); s.bind('<KeyRelease>', self.grandir); s.focus_set()
            self.info('Connexion au salon… /aide pour les commandes.')
            self.entrer(inv)

        def entrer(self, inv):
            dire = lambda genre, *a: self.boite.put(lambda: self.info(*a) if genre == 'info' else self.ajouter(*a))
            self.salon = salon = Salon(inv, Veilid(), self.compte, dire)
            async def vie():
                try:
                    while True:
                        try: await salon.entrer(); break
                        except Erreur as e: dire('info', str(e))
                        except Exception as e: dire('info', T('Connexion impossible, je réessaie. ({e})', e=type(e).__name__))
                        await salon.t.fermer(); await asyncio.sleep(20)
                    dire('info', {'duo': 'Salon à deux ouvert. Entrée envoie, Maj+Entrée change de ligne.', 'amis': 'Salon ouvert. Entrée envoie, Maj+Entrée change de ligne.',
                                  'grand': 'Grand salon ouvert. Entrée envoie, Maj+Entrée change de ligne.'}[inv.genre])
                    await salon.vivre()
                finally: await asyncio.shield(salon.t.fermer())
            self.tache = asyncio.run_coroutine_threadsafe(vie(), self.boucle)
            if self.compte.prive['salon'].get('hote') and not self.compte.prive['salon'].get('vu'):
                self.compte.prive['salon']['vu'] = True; self.compte.garder(); self.after(300, lambda: self.inviter(inv))

        def ecrire_journal(self, *morceaux):
            j = self.journal
            if not j.winfo_exists(): return
            en_bas = j.yview()[1] > .98; j.configure(state='normal')
            for texte, tag in morceaux: j.insert('end', texte, tag)
            if int(j.index('end').split('.')[0]) > 6000: j.delete('1.0', '1000.0')
            j.configure(state='disabled')
            if en_bas: j.see('end')

        def info(self, texte): self.ecrire_journal((f'-- {T(texte)}\n', 'info'))

        def ajouter(self, nom, t, texte):
            self.corps.append((nom, texte)); self.corps[:-3000] = [None] * max(0, len(self.corps) - 3000)
            self.ecrire_journal((time.strftime('[%H:%M] ', time.localtime(t / 1000)), 'heure'), (f'<{nom}> ', 'nom'), (texte, ('corps', f'm{len(self.corps) - 1}')), ('\n', ''))

        def copier(self, message):
            if not message: return
            nom, texte = message
            self.clipboard_clear(); self.clipboard_append(texte.rstrip('\n'))      # sans retour final : rien ne s'exécute tout seul au collage
            n = texte.rstrip('\n').count('\n') + 1
            self.copie.configure(text=T('Copié : {nom}, {n} lignes' if n > 1 else 'Copié : {nom}, {n} ligne', nom=nom, n=n)); self.after(2500, lambda: self.copie.winfo_exists() and self.copie.configure(text=T('Copier le dernier message')))

        def copier_dernier(self): self.corps and self.copier(self.corps[-1])

        def copier_ici(self, e):
            for tag in self.journal.tag_names(f'@{e.x},{e.y}'):
                if re.fullmatch(r'm\d+', tag): self.copier(self.corps[int(tag[1:])])

        def grandir(self, _=None): self.saisie.configure(height=min(8, max(1, self.saisie.count('1.0', 'end', 'displaylines')[0] if self.saisie.get('1.0', 'end-1c') else 1)))

        def envoyer(self, _=None):
            texte = self.saisie.get('1.0', 'end-1c'); s = self.salon
            def sur_reseau(f):
                async def faire():
                    try: r = f(); r and self.boite.put(lambda: self.info(r))
                    except Erreur as e: m = str(e); self.boite.put(lambda: (self.info(m), texte and not self.saisie.get('1.0', 'end-1c') and self.saisie.insert('1.0', texte)))
                asyncio.run_coroutine_threadsafe(faire(), self.boucle)
            commande, _, reste = texte.strip().partition(' ')
            if commande == '/aide':
                self.info('/nom NOUVEAU (ou /nom seul : au hasard) · /controle · /inviter · /quitter\n-- Clic droit sur un message : copie son texte seul.')
                if s.racine: self.info('/silence NOM SECONDES · /quantop NOM · /dequantop NOM — réservé à root et aux quantops.')
            elif commande == '/nom':
                def renommer(n=reste.strip() or nom_au_hasard()): s.renommer(n); return T('Ton pseudo : {nom}', nom=n)
                sur_reseau(renommer)
            elif commande == '/controle': sur_reseau(lambda: T('Compare ces 8 mots de vive voix, ils doivent être pareils : {mots}', mots=s.controle()))
            elif commande == '/silence':
                bout = reste.strip().rsplit(' ', 1)
                avec = len(bout) == 2 and bout[1].isdigit()
                nom, sec = (bout[0], int(bout[1])) if avec else (reste.strip(), 300)
                sur_reseau(lambda n=nom, x=sec: (s.silence(n, x), T('{nom} en sourdine {s} s.', nom=n, s=max(1, x)))[1])
            elif commande == '/quantop': sur_reseau(lambda n=reste.strip(): (s.nommer_quantop(n), T('{nom} est quantop.', nom=n))[1])
            elif commande == '/dequantop': sur_reseau(lambda n=reste.strip(): (s.nommer_quantop(n, enlever=True), T("{nom} n'est plus quantop.", nom=n))[1])
            elif commande == '/inviter': self.inviter(s.inv)
            elif commande == '/quitter': self.quitter()
            else: sur_reseau(lambda: s.envoyer(texte))
            if self.saisie.winfo_exists(): self.saisie.delete('1.0', 'end'); self.grandir()
            return 'break'

        def inviter(self, inv):
            f = tk.Toplevel(self, bg=FOND, padx=24, pady=20); f.title(T('Invitation')); f.transient(self); f.resizable(False, False)
            tk.Label(f, text=T('Pour une seule personne. La première qui l\'utilise prend la place.\nDonne-la en main propre, ou par un canal que tu crois sûr.' if inv.genre == 'duo' else
                                'Toute personne qui l\'a peut entrer et tout lire ({places} places).\nDonne-la en main propre, ou par un canal que tu crois sûr.', places=inv.places), bg=FOND, fg=PALE, font=(POLICE, 10), justify='left', wraplength=440).pack(anchor='w')
            m = [list(l) for l in segno.make(inv.texte(), error='m', micro=False).matrix]; n = len(m) + 8; pas = 300 // n
            q = tk.Canvas(f, width=n * pas, height=n * pas, bg='white', highlightthickness=0); q.pack(pady=14)
            for y, ligne in enumerate(m):
                for x, noir in enumerate(ligne):
                    if noir: q.create_rectangle((x + 4) * pas, (y + 4) * pas, (x + 5) * pas, (y + 5) * pas, fill='black', width=0)
            tk.Label(f, text=inv.texte(), bg=FOND, fg=VERT, font=(POLICE, 10)).pack()
            def copier(): self.clipboard_clear(); self.clipboard_append(inv.texte()); b.configure(text=T('Copiée'))
            b = self.bouton("Copier l'invitation", copier, True, f); self.bouton('Fermer', f.destroy, False, f); f.bind('<Escape>', lambda e: f.destroy())
            self.fenetre_invitation = f

        def quitter(self):
            if not messagebox.askyesno('BLITE CHAT', T("Quitter ce salon ? Tes messages en seront retirés. Garde l'invitation si tu veux y revenir."), parent=self): return
            salon, tache = self.salon, self.tache
            async def partir():
                try: await asyncio.wait_for(salon.quitter(), 10)
                except Exception: pass
                tache.cancel()
            asyncio.run_coroutine_threadsafe(partir(), self.boucle)
            self.compte.prive.pop('salon', None); self.compte.garder(); self.choix()

        def fermer(self):
            self.after_cancel(self.minuterie)
            if self.tache:
                self.tache.cancel(); fin = asyncio.run_coroutine_threadsafe(asyncio.sleep(.5), self.boucle)
                try: fin.result(3)
                except Exception: pass
            self.destroy()

        def report_callback_exception(self, genre, e, trace): messagebox.showerror('BLITE CHAT', T('Erreur imprévue : {e}', e=f'{genre.__name__} {e}'))

    return App()


def une_seule_fois():
    """Deux fenêtres du même compte se marcheraient dessus."""
    DOSSIER.mkdir(parents=True, exist_ok=True, mode=0o700); f = open(DOSSIER / 'verrou', 'w')
    try:
        if SYSTEME == 'Windows': import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return None
    return f


if __name__ == '__main__':
    if 'essai' in sys.argv[1:]: sys.exit(asyncio.run(essai(next((a for a in sys.argv[1:] if a.startswith('blite:')), ''))))
    verrou = une_seule_fois()
    if not verrou:
        import tkinter.messagebox; tkinter.Tk().withdraw(); tkinter.messagebox.showinfo('BLITE CHAT', T('BLITE CHAT est déjà ouvert.')); sys.exit()
    fenetre().mainloop()
