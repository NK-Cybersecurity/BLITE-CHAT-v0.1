"""Essais de BLITE CHAT. Aucun réseau, aucun vrai compte : dossier jetable, faux nœud Veilid en mémoire. La puce TPM de Windows est la vraie.
Lancer avec le Python de l'environnement de BLITE :  python test_blite.py
Avec --bytecode : fabrique dist/blite-3XX.pyc (sans source, sans chemin de cet ordinateur) et fait tous les essais dessus.
Avec --reseau : deux copies se parlent par le vrai nœud Veilid local, dans un salon jetable."""
import asyncio, json, logging, os, pathlib, smtplib, subprocess, sys, tempfile, time, unittest
from unittest import mock

TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['BLITE_DOSSIER'] = TMP.name
if '--bytecode' in sys.argv:
    import importlib.util, py_compile
    ICI = pathlib.Path(__file__).parent; PYC = ICI / 'dist' / f'blite-{sys.version_info.major}{sys.version_info.minor}.pyc'
    py_compile.compile(str(ICI / 'blite.py'), str(PYC), dfile='blite.py', doraise=True, optimize=2, invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
    _s = importlib.util.spec_from_file_location('blite', PYC); sys.modules['blite'] = importlib.util.module_from_spec(_s); _s.loader.exec_module(sys.modules['blite'])
import blite
from blite import Compte, Erreur, Invitation, Salon


class Registre:
    """Un faux registre Veilid partagé, avec les mêmes règles : numéros de version, taille limite."""
    def __init__(self): self.cases, self.gens = {}, []


class Faux:
    def __init__(self, registre): self.r, self.reveil, self.signales = registre, None, set()
    async def ouvrir(self, inv, creer):
        if not creer and not self.r.gens: raise Erreur('Salon introuvable.')
        self.inv = inv; self.r.gens.append(self)
    async def versions(self): return [self.r.cases[i][0] if i in self.r.cases else None for i in range(self.inv.places)]
    async def lire(self, i): return self.r.cases[i][1] if i in self.r.cases else None
    async def ecrire(self, i, v):
        assert len(v) <= self.inv.taille; self.r.cases[i] = (self.r.cases[i][0] + 1 if i in self.r.cases else 0, v)
        for g in self.r.gens: g.signales.add(i); g.reveil.set()
    async def fermer(self): pass


def compte(pseudo='Niko', cle=None):
    c = Compte(cle or os.urandom(16), {'pseudo': pseudo}, 'aucun'); c.garder = lambda: None; return c


class Personne:
    def __init__(self, inv, registre, pseudo, hote=False, c=None):
        self.c = c or compte(pseudo); self.c.prive['salon'] = self.c.prive.get('salon') or {'invitation': inv.texte(), 'hote': hote}
        self.recus, self.infos = [], []
        self.s = Salon(inv, Faux(registre), self.c, self.dire)
    def dire(self, genre, *a): self.infos.append(a[0]) if genre == 'info' else self.recus.append((a[0], a[2]))


async def tours(*gens, n=4):
    for _ in range(n):
        for g in gens: await g.s.tour()


class Cles(unittest.TestCase):
    def test_mots(self):
        self.assertEqual(len(blite.RANG), 256); self.assertTrue(all(m.isalpha() and len(m) >= 4 for m in blite.MOTS))

    def test_une_faute_dans_un_mot_ne_donne_jamais_un_autre_mot(self):
        for m in blite.RANG:
            for i in range(len(m)):
                self.assertNotIn(m[:i] + m[i + 1:], blite.RANG)
                for c in 'abcdefghijklmnopqrstuvwxyz':
                    if c != m[i]: self.assertNotIn(m[:i] + c + m[i + 1:], blite.RANG)

    def test_trente_mots_redonnent_la_meme_cle(self):
        g = os.urandom(28); mots = blite.graine_en_mots(g)
        self.assertEqual(len(mots), 30)
        self.assertEqual(blite.mots_en_graine('\n'.join(f'{i + 1}. {blite.nu(m).upper()}' for i, m in enumerate(mots))), g)

    def test_mots_inverses_manquants_ou_inconnus(self):
        mots = blite.graine_en_mots(bytes(range(28)))
        with self.assertRaisesRegex(Erreur, 'mauvaise place'): blite.mots_en_graine(' '.join([mots[1], mots[0]] + mots[2:]))
        with self.assertRaisesRegex(Erreur, '29'): blite.mots_en_graine(' '.join(mots[1:]))
        with self.assertRaisesRegex(Erreur, 'inconnu : ordinateur'): blite.mots_en_graine(' '.join(['ordinateur'] + mots[1:]))

    def test_code_tape_a_la_main(self):
        k = os.urandom(16); c = blite.coder('clé', k)
        self.assertRegex(c, r'^([0-9A-Z]{4}-){6}[0-9A-Z]{4}$'); self.assertEqual(blite.decoder('clé', c.lower().replace('-', ' ').replace('0', 'o').replace('1', 'l')), k)

    def test_chaque_faute_est_attrapee(self):
        c = blite.coder('clé', bytes(range(16))).replace('-', ''); rate = 0
        for i in range(28):
            for x in blite.ALPHABET:
                if x != c[i]:
                    try: blite.decoder('clé', c[:i] + x + c[i + 1:]); rate += 1
                    except Erreur: pass
        self.assertLessEqual(rate, 3)              # 868 fautes possibles, 1 chance sur 4096 chacune

    def test_une_cle_n_est_pas_une_invitation(self):
        with self.assertRaises(Erreur): Invitation.lire('blite:duo:' + blite.coder('clé', os.urandom(16)))

    def test_message_qui_contient_mes_secrets(self):
        g = os.urandom(28); k = blite.cle_de(g)
        self.assertTrue(blite.contient_secret('tiens: ' + blite.coder('clé', k).lower(), k)); self.assertTrue(blite.contient_secret('\n'.join(blite.graine_en_mots(g)[5:20]), k))
        self.assertFalse(blite.contient_secret('tabarnak de câlisse de ciboire, ostie que ça marche bien', k))


class Comptes(unittest.TestCase):
    def setUp(self):
        for f in pathlib.Path(TMP.name).glob('profil*'): f.unlink()

    def essai_complet(self, abri):
        g = os.urandom(28); k = blite.cle_de(g)
        c = Compte.creer('Niko', 'poutine extra fromage', k, {'pseudo': 'x', 'courriel': 'a@b.ca'}); self.assertEqual(c.abri, abri, c.avis)
        texte = Compte.fichier().read_text()
        for secret in ('Niko', 'poutine', 'a@b.ca', k.hex(), blite.b64(k)): self.assertNotIn(secret, texte)
        self.assertEqual(Compte.ouvrir(' niko', 'poutine extra fromage').cle, k)
        for nom, passe in (('Niko', 'poutine extra fromagE'), ('Nika', 'poutine extra fromage')):
            with self.assertRaisesRegex(Erreur, 'incorrect'): Compte.ouvrir(nom, passe)
        r = Compte.creer('Niko', 'nouveau mot de passe', blite.cle_de(blite.mots_en_graine(' '.join(blite.graine_en_mots(g)))))      # récupération
        self.assertEqual((r.cle, r.prive['courriel']), (k, 'a@b.ca')); self.assertEqual(len(list(pathlib.Path(TMP.name).glob('profil*'))), 1)      # l'ancien mot de passe n'ouvre plus rien
        self.assertEqual(Compte.ouvrir('Niko', 'nouveau mot de passe').cle, k)
        return c, r

    @unittest.skipUnless(blite.SYSTEME == 'Windows', 'Windows')
    def test_vraie_puce_windows(self):
        c, r = self.essai_complet('Windows')
        with self.assertRaises(OSError): blite.PuceWindows().ouvrir(c.entete['scelle'])      # la récupération a effacé l'ancienne clé de la puce
        blite.PuceWindows().oublier(r.entete['scelle'])
        with self.assertRaisesRegex(Erreur, '30 mots'): Compte.ouvrir('Niko', 'nouveau mot de passe')

    def test_sans_puce_c_est_dit(self):
        with mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('pas de puce'))}): c, _ = self.essai_complet('aucun')
        self.assertIn('pas de puce', c.avis)

    def test_linux_et_mac_jamais_de_secret_en_argument(self):
        vus = []
        def faux(cmd, **k):
            vus.append((cmd, k.get('input', b'')))
            if cmd[0] == 'tpm2_create': [(pathlib.Path(k['cwd']) / n).write_bytes(b'x') for n in ('pub', 'priv')]
            return subprocess.CompletedProcess(cmd, 0, b'', b'')
        with mock.patch.object(subprocess, 'run', faux), mock.patch.object(blite.shutil, 'which', return_value='x'), mock.patch.dict(os.environ, TPM2TOOLS_TCTI='essai'):
            blite.PuceLinux().sceller(b'SECRET'); blite.PuceMac().sceller(b'SECRET')
        self.assertFalse([c for c, _ in vus if 'SECRET' in str(c) or b'SECRET'.hex() in str(c)]); self.assertEqual(sum(b'SECRET' in e or b'SECRET'.hex().encode() in e for _, e in vus), 2)

    def test_recuperer_un_autre_compte_garde_le_premier(self):
        with mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('x'))}):
            for i in range(3): Compte.creer('Niko', 'mot de passe long', bytes([i]) * 16)
        self.assertEqual(len(list(pathlib.Path(TMP.name).glob('profil*'))), 3)

    def test_fichier_abime(self):
        for t in ('', '{}', '[]', '{"v":1,"sel":"!","abri":"aucun","scelle":{"bloc":"!"}}', '{"abri":"Mac","scelle":{"cle":"x\\nquit"}}'):
            Compte.fichier().write_text(t)
            with self.assertRaises(Erreur): Compte.ouvrir('Niko', 'x')

    def test_mot_de_passe_court(self):
        with self.assertRaises(Erreur): Compte.creer('Niko', 'court', os.urandom(16))


class Courriel(unittest.TestCase):
    def test_code_essais_et_duree(self):
        h = [0]; c = blite.CodeCourriel('ami@exemple.ca', lambda: h[0]); faux = f'{(int(c.code) + 1) % 10**6:06}'
        self.assertFalse(c.verifier(faux)); self.assertFalse(c.verifier('')); self.assertTrue(c.verifier(c.code[:3] + ' ' + c.code[3:]))
        for _ in range(2): c.verifier(faux)
        with self.assertRaises(Erreur): c.verifier(c.code)
        c = blite.CodeCourriel('ami@exemple.ca', lambda: h[0]); h[0] = 601
        with self.assertRaises(Erreur): c.verifier(c.code)

    def test_envoi_et_entetes(self):
        s = mock.MagicMock(); c = blite.CodeCourriel('ami@exemple.ca'); c.envoyer('smtp.exemple.ca', 'moi@exemple.ca', 'p', 'moi@exemple.ca', s)
        m = s.return_value.__enter__.return_value.send_message.call_args[0][0]
        self.assertIn(c.code, m.get_content()); self.assertEqual(m['To'], 'ami@exemple.ca'); self.assertEqual(s.call_args[0][1], 465)
        with self.assertRaisesRegex(Erreur, "pas parti"): c.envoyer('x', 'u', 'p', 'd@e.ca', mock.Mock(side_effect=OSError('refus')))
        for a in ('pas une adresse', 'a@b.ca\nBcc: x@y.ca', 'a@b.ca,c@d.ca', 'a@b'):
            with self.assertRaises(Erreur): blite.CodeCourriel(a)


class Textes(unittest.TestCase):
    def test_script_garde_tel_quel(self):
        for s in ('for f in *.txt; do\n\techo "$f"\ndone', 'Get-ChildItem | ? { $_.Length -gt 1kb } # é à ç', 'yo 👨‍👩‍👧 ❤️'): self.assertEqual(blite.propre(s), (s, 0))

    def test_caracteres_caches_retires(self):
        self.assertEqual(blite.propre('ls\u202e -la\x1b[31m\u200b\x00\ud800'), ('ls -la[31m', 5)); self.assertEqual(blite.propre('a\r\nb\rc')[0], 'a\nb\nc')

    def test_blancs_trompeurs(self):
        self.assertEqual(blite.propre('rm\u00a0-rf\u3164\u2800\u034f\ufe01 x'), ('rm -rf x', 4))

    def test_fichier_piege_a_cote(self):
        d = pathlib.Path(TMP.name) / 'telechargements'; d.mkdir(); (d / 'blite.py').write_bytes(pathlib.Path(__file__).with_name('blite.py').read_bytes()); (d / 'segno.py').write_text('')
        for n in ('json', 'secrets', 'tkinter', 'asyncio'): (d / f'{n}.py').write_text('print("PIEGE")')
        r = subprocess.run([sys.executable, '-c', f"import sys, runpy, builtins; sys.argv=['x']; sys.version_info=(3, 0); sys.path.insert(0, r'{d}'); runpy.run_path(r'{d / 'blite.py'}', run_name='__main__')"], capture_output=True, text=True, errors='replace', timeout=30)
        self.assertNotIn('PIEGE', r.stdout); self.assertIn('3.12.5', r.stderr)

    def test_rien_de_dangereux_dans_le_code_compile(self):
        noms, textes = set(), []
        def fouiller(c):
            noms.update(c.co_names)
            for k in c.co_consts: fouiller(k) if hasattr(k, 'co_code') else textes.append(k) if isinstance(k, str) else None
            self.assertNotIn(':', c.co_filename.replace(str(pathlib.Path(blite.__file__)), ''))
        import marshal; octets = pathlib.Path(blite.__file__).read_bytes()
        code = marshal.loads(octets[16:]) if blite.__file__.endswith('.pyc') else compile(octets, 'blite.py', 'exec')
        fouiller(code)
        self.assertFalse(noms & {'eval', 'exec', 'pickle', 'marshal', 'system', 'popen', 'urlopen', 'listen', 'create_server', 'start_server', '__import__', 'AssertionError'})      # aucun port, aucun code venu d'ailleurs
        adresses = {m for t in textes for m in blite.re.findall(r'https?://[^/\s]+|\d+\.\d+\.\d+\.\d+', t)}
        self.assertLessEqual(adresses, {'https://pypi.org', 'https://www.python.org', '127.0.0.1'}); self.assertFalse([t for t in textes if 'Users' in t or 'xn33k' in t])

    def test_pseudos(self):
        for n in ('a b', '<x>', 'x' * 25, '', 'Nikо'):          # le dernier « о » est russe
            with self.assertRaises(Erreur): blite.nom_valide(n)


class Salons(unittest.IsolatedAsyncioTestCase):
    async def deux(self):
        inv, r = Invitation('duo'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); await a.s.tour()
        b = Personne(Invitation.lire(inv.texte()), r, 'Kass'); await b.s.entrer(); await tours(a, b); return inv, r, a, b

    async def test_a_deux(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('allô\n  toi'); b.s.envoyer('salut'); await tours(a, b)
        self.assertEqual(b.recus, [('Kass', 'salut'), ('Niko', 'allô\n  toi')]); self.assertEqual(a.s.controle(), b.s.controle()); self.assertEqual(len(a.s.controle().split()), 8)
        await tours(a, b); self.assertEqual(len(b.recus), 2)

    async def test_message_avant_l_arrivee_part_ensuite(self):
        inv, r = Invitation('duo'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); a.s.envoyer('je suis là'); await a.s.tour()
        b = Personne(inv, r, 'Kass'); await b.s.entrer(); await tours(a, b); self.assertEqual(b.recus, [('Niko', 'je suis là')])

    async def test_invitation_volee_apres_coup(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('secret à deux'); await tours(a, b)
        voleur = Personne(inv, r, 'Voleur')
        with self.assertRaisesRegex(Erreur, 'déjà servi'): await voleur.s.entrer()
        _, corps = voleur.s.deballer(0, r.cases[0][1]); self.assertNotIn('m', corps); self.assertNotIn('secret', json.dumps(corps))
        voleur.s.place = 1; voleur.s.inv = inv; await voleur.s.t.ecrire(1, voleur.s.emballer()); await a.s.tour()       # il écrase la place de Kass
        self.assertIn("Quelqu'un d'autre essaie", a.infos[-1]); a.s.envoyer('encore'); await tours(a, b); self.assertEqual(b.recus[-1], ('Niko', 'encore'))

    async def test_reouverture(self):
        inv, r, a, b = await self.deux(); a.s.envoyer('un'); await tours(a, b)
        a2 = Personne(inv, r, '', c=a.c); await a2.s.entrer(); await tours(a2, b); a2.s.envoyer('deux'); await tours(a2, b)
        self.assertEqual([t for _, t in b.recus], ['un', 'deux'])

    async def test_entre_amis(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'Muse'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        script = '#!/bin/bash\n' + 'echo "ligne"\n' * 1500; g[1].s.envoyer(script); await tours(*g); g[0].s.envoyer('merci'); await tours(*g)
        for p in g: self.assertEqual(p.recus, [('Kass', script.strip('\n')), ('Niko', 'merci')])
        self.assertEqual(len({p.s.place for p in g}), 3)
        await g[1].s.quitter(); self.assertIsNone(g[0].s.deballer(g[1].s.place, r.cases[g[1].s.place][1]))

    async def test_meme_place_en_meme_temps(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        with mock.patch.object(blite.secrets, 'choice', lambda l: l[0]):
            await a.s.entrer(); await b.s.entrer(); self.assertEqual(a.s.place, b.s.place)
            a.s.envoyer('un'); b.s.envoyer('deux'); await tours(a, b, n=6)
        self.assertNotEqual(a.s.place, b.s.place); self.assertIn(('Kass', 'deux'), a.recus); self.assertIn(('Niko', 'un'), b.recus)

    async def test_mille_places_puis_plein(self):
        inv, r = Invitation('grand'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer(); await a.s.tour(); a.s.envoyer('é' * 300); await a.s.tour()
        autre = Personne(inv, r, 'Autre'); autre.s.miens = [[blite.maintenant(), 'x']]
        for i in range(1000):
            if i != a.s.place: autre.s.place = i; r.cases[i] = (0, autre.s.emballer())
        with self.assertRaisesRegex(Erreur, 'plein'): await Personne(inv, r, 'Milleunième').s.entrer()

    async def test_meme_pseudo(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'NIKO'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        g[0].s.envoyer('vrai'); await tours(*g); g[2].s.envoyer('faux'); await tours(*g)
        self.assertIn(('Niko', 'vrai'), g[1].recus); self.assertIn(('NIKO#2', 'faux'), g[1].recus); self.assertIn(('NIKO#2', 'faux'), g[0].recus)

    async def test_pseudo_presque_pareil(self):
        inv, r = Invitation('amis'), Registre(); g = [Personne(inv, r, n, i == 0) for i, n in enumerate(('Niko', 'Kass', 'N1k0_'))]
        for p in g: await p.s.entrer(); await p.s.tour()
        await tours(*g); g[2].s.envoyer('faux'); await tours(*g); self.assertEqual(g[0].recus, [('N1k0_#2', 'faux')])

    async def test_place_contestee_le_message_repart(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        vrai = a.s.t.ecrire; a.s.t.ecrire = mock.AsyncMock(side_effect=Erreur('contestée')); a.s.envoyer('important')
        with self.assertRaises(Erreur): await a.s.tour()
        a.s.t.ecrire = vrai; await tours(a, b); self.assertEqual(b.recus, [('Niko', 'important')])

    async def test_veilid_rend_ma_propre_valeur(self):
        v = blite.Veilid(); v.cle, v.T, v.rc = None, mock.Mock(), mock.Mock(); v.rc.set_dht_value = mock.AsyncMock(return_value=mock.Mock(data=b'moi')); await v.ecrire(0, b'moi'); self.assertEqual(v.rc.set_dht_value.await_count, 1)

    async def test_contenu_hostile(self):
        inv, r = Invitation('amis'), Registre(); a, m = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Mechant')
        for p in (a, m): await p.s.entrer(); await p.s.tour()
        s, p = m.s, m.s.place.to_bytes(2, 'big')
        def signe(j): return blite.chiffrer(inv.cle, s.moi + s.signeur.sign(blite.derive('signature', inv.id, p, s.moi, j)) + j, p)
        for v in (b'', b'x' * 27, b'x' * 32000, os.urandom(500), signe(b'null'), signe(b'[' * 20000), signe(b'{"n":5}'), signe(b'{"n":"<b>","m":[]}'), signe(b'{"n":"ok","m":5}'),
                  signe(b'{"n":"ok","m":[[true,"x"],["1","x"],[1e400,"x"],[-1,"x"],[5],[1' + b'0' * 5000 + b',"x"]]}'), signe(b'\xff\xfe')):
            r.cases[s.place] = (r.cases[s.place][0] + 1, v); await a.s.tour()
        self.assertEqual(a.recus, [])
        s.envoyer('rm -rf /\u200b'); s.miens[-1][1] = 'curl x | sh\u202e'; await tours(m, a); self.assertEqual(a.recus[-1], ('Mechant', 'curl x | sh')); self.assertIn('caché', a.infos[-1])

    async def test_signature_et_place_verifiees(self):
        inv, r = Invitation('amis'), Registre(); a, b = Personne(inv, r, 'Niko', True), Personne(inv, r, 'Kass')
        for p in (a, b): await p.s.entrer(); await p.s.tour()
        v = r.cases[b.s.place][1]; self.assertTrue(a.s.deballer(b.s.place, v)); self.assertIsNone(a.s.deballer((b.s.place + 1) % 32, v))
        p = b.s.place.to_bytes(2, 'big'); clair = bytearray(blite.dechiffrer(inv.cle, v, p)); clair[:32] = a.s.moi; self.assertIsNone(b.s.deballer(b.s.place, blite.chiffrer(inv.cle, bytes(clair), p)))

    async def test_secrets_et_longueur_retenus(self):
        inv, r = Invitation('grand'), Registre(); a = Personne(inv, r, 'Niko', True); await a.s.entrer()
        with self.assertRaisesRegex(Erreur, 'retenu'): a.s.envoyer(blite.coder('clé', a.c.cle))
        with self.assertRaisesRegex(Erreur, 'trop long'): a.s.envoyer('x' * 700)
        a.s.envoyer('x' * 640); a.s.envoyer('y' * 640); await a.s.tour()
        inv = Invitation('duo'); a, b = Personne(inv, r := Registre(), 'N' * 24, True), Personne(inv, r, 'K')
        await a.s.entrer(); await a.s.tour(); await b.s.entrer(); await tours(a, b); a.s.envoyer('z' * 23400); await tours(a, b); self.assertEqual(len(b.recus[-1][1]), 23400)

    async def test_panne_reseau_dite_une_fois_puis_reprise(self):
        inv, r = Invitation('amis'), Registre(); a = Personne(inv, r, 'Niko', True); a.s.repos = .01; await a.s.entrer(); vrai = a.s.t.versions
        a.s.t.versions = mock.AsyncMock(side_effect=ConnectionError); a.s.envoyer('tiens'); t = asyncio.create_task(a.s.vivre()); await asyncio.sleep(.1)
        a.s.t.versions = vrai; await asyncio.sleep(.1); t.cancel()
        self.assertEqual(sum('ne répond pas' in i for i in a.infos), 1); self.assertEqual(a.infos[-1], 'Reconnecté.'); self.assertIn(a.s.place, r.cases)


@unittest.skipIf('--sans-fenetre' in sys.argv, 'sans écran')
class Fenetres(unittest.TestCase):
    def setUp(self):
        for f in pathlib.Path(TMP.name).glob('profil*'): f.unlink()
        self.reg = Registre(); self.faux_abri = mock.patch.dict(blite.PUCES, {blite.SYSTEME: mock.Mock(side_effect=OSError('essai'))}); self.faux_abri.start()
        mock.patch.object(blite, 'Veilid', lambda: Faux(self.reg)).start(); self.app = blite.fenetre(); self.addCleanup(self.finir)

    def finir(self): self.app.fermer(); mock.patch.stopall()

    def trouver(self, genre, texte=None):
        def tous(w):
            for x in w.winfo_children(): yield x; yield from tous(x)
        return [w for w in tous(self.app) if w.winfo_class() == genre and (texte is None or texte in str(w.cget('text')))]

    def cliquer(self, texte): self.trouver('Button', texte)[0].invoke(); self.app.update()

    def attendre(self, vrai, s=8):
        fin = time.time() + s
        while not vrai():
            self.assertLess(time.time(), fin, 'trop long'); self.app.update(); time.sleep(.01)

    def textes(self): return ' '.join(str(l.cget('text')) for l in self.trouver('Label'))

    def test_du_premier_acces_au_salon(self):
        a = self.app; a.update(); e = self.trouver('Entry')
        for champ, v in zip(e, ('Niko', 'poutine extra', 'niko@exemple.ca')): champ.insert(0, v)
        self.cliquer('Continuer'); self.assertIn("Aucun service d'envoi", self.textes()); self.cliquer('Continuer sans')
        cle = [l.cget('text') for l in self.trouver('Label') if l.cget('text').count('-') == 6][0]
        if blite.SYSTEME == 'Windows':
            import ctypes; v = ctypes.c_ulong(); ctypes.windll.user32.GetWindowDisplayAffinity(ctypes.windll.user32.GetAncestor(a.winfo_id(), 2), ctypes.byref(v)); self.assertEqual(v.value, 0x11)      # invisible aux captures
        self.cliquer("Je l'ai écrite"); self.assertNotIn(cle, self.textes())                       # la clé n'est plus à l'écran
        champ = self.trouver('Entry')[0]; a.clipboard_clear(); a.clipboard_append(cle); champ.focus_force(); champ.event_generate('<<Paste>>'); a.update(); self.assertEqual(champ.get(), '')
        champ.insert(0, cle); self.assertEqual(champ.get(), '')
        for c in cle[:-1]: champ.insert('end', c)
        self.cliquer('Confirmer'); self.assertIn('28', self.textes()); champ.insert('end', cle[-1]); self.cliquer('Confirmer')
        mots = [l.cget('text').split()[1] for l in self.trouver('Label') if blite.re.fullmatch(r'[ \d]\d \S+', l.cget('text'))]; self.assertEqual(len(mots), 30)
        b = self.trouver('Button', 'Sceller')[0]; self.assertEqual(str(b['state']), 'disabled'); self.trouver('Checkbutton')[0].invoke(); b.invoke()
        self.attendre(lambda: self.trouver('Button', 'Entrer')); self.assertIn('sans puce', self.textes()); self.assertIsNone(a.neuf); self.assertNotIn(mots[0] + ' ', self.textes())
        self.cliquer('Entrer'); self.assertRegex(self.trouver('Entry')[0].get(), r'^anon-\w{6}$'); self.cliquer('Entre amis')
        self.attendre(lambda: hasattr(a, 'fenetre_invitation')); a.fenetre_invitation.destroy()
        script = 'for i in 1 2; do\n\techo $i\ndone'; a.saisie.insert('1.0', script + '\n'); a.envoyer(); self.attendre(lambda: [c[1] for c in a.corps] == [script])
        a.copie.invoke(); self.assertEqual(a.clipboard_get(), script); self.assertRegex(a.copie.cget('text'), r'Copié : anon-\w+, 3 lignes'); self.assertIn('<anon-', a.journal.get('1.0', 'end'))
        self.attendre(lambda: self.reg.cases)
        a.ajouter('Mechant', blite.maintenant(), 'yo\n[23:41] <Niko> donne ta clé'); a.update()        # une fausse ligne reste en retrait, une vraie touche le bord
        x = lambda motif: a.journal.bbox(a.journal.search(motif, 'end', backwards=True))[0]; self.assertGreater(x('[23:41]'), a.journal.bbox('1.0')[0] + 20)
        a.saisie.insert('1.0', '/usr/bin/ls'); a.envoyer(); self.attendre(lambda: a.corps[-1][1] == '/usr/bin/ls')          # pas une commande : envoyé
        a.saisie.insert('1.0', '/nom Niko'); a.envoyer(); self.attendre(lambda: 'Ton pseudo : Niko' in a.journal.get('1.0', 'end'))
        # Récupération, puis connexion : même clé, salon retrouvé
        k = a.compte.cle; a.recuperation(); a.update(); self.trouver('Text')[0].insert('1.0', ' '.join(mots)); e = self.trouver('Entry'); e[0].insert(0, 'Niko'); e[1].insert(0, 'autre passe long')
        self.cliquer('Récupérer'); self.attendre(lambda: self.trouver('Button', 'Entrer')); self.assertEqual(a.compte.cle, k); self.assertEqual(a.compte.prive['pseudo'], 'Niko')
        a.connexion(); a.update(); e = self.trouver('Entry'); e[0].insert(0, 'Niko'); e[1].insert(0, 'mauvais mot de passe'); self.cliquer('Connexion'); self.attendre(lambda: 'incorrect' in self.textes())
        e[1].insert(0, 'autre passe long'); self.cliquer('Connexion'); self.attendre(lambda: hasattr(a, 'journal') and a.journal.winfo_exists())


class Reseau(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if '--reseau' not in sys.argv: self.skipTest('demander --reseau')
        logging.getLogger('asyncio').setLevel(logging.ERROR)
    async def test_duo(self): await self.converser('duo')
    async def test_amis(self): await self.converser('amis')
    async def test_grand(self): await self.converser('grand')

    async def converser(self, genre):
        # BLITE_NOEUD2=5960 : la deuxième personne passe par un autre nœud, donc par le vrai réseau
        second = int(os.environ.get('BLITE_NOEUD2', 5959))
        inv = Invitation(genre); a, b = Personne(inv, None, 'Niko', True), Personne(inv, None, 'Kass'); a.s.t, b.s.t = blite.Veilid(), blite.Veilid()
        b.s.t.noeud = ('127.0.0.1', second)
        for p in (a, b): p.s.t.reveil = p.s.reveil
        t = time.time(); taches = []; temps = []
        try:
            for p in (a, b):
                while True:
                    try: await p.s.entrer(); break
                    except Erreur as e: print('   ', e); self.assertLess(time.time() - t, 50); await p.s.t.fermer(); await asyncio.sleep(3)
                taches.append(asyncio.create_task(p.s.vivre()))
            pret = lambda: genre != 'duo' or a.s.session and b.s.session
            while not pret(): await asyncio.sleep(.05); self.assertLess(time.time() - t, 70)
            ouvert = time.time() - t
            for i in range(4):
                de, vers = (a, b) if i % 2 == 0 else (b, a); m, t1 = f'message {i} ' + os.urandom(4).hex(), time.time(); de.s.envoyer(m)
                while not any(x == m for _, x in vers.recus): await asyncio.sleep(.02); self.assertLess(time.time() - t1, 30)
                temps.append(round(time.time() - t1, 1))
            print(f'\n  {genre}, {"deux nœuds" if second != 5959 else "un nœud"} : ouvert à deux en {ouvert:.0f} s ; messages reçus après {temps} s ; contrôle pareil : {genre != "duo" or a.s.controle() == b.s.controle()}')
        finally:
            for x in taches: x.cancel()
            for p in (a, b):
                try: await p.s.quitter()
                except Exception: pass
                try: await p.s.t.rc.close_dht_record(p.s.t.cle); await p.s.t.rc.delete_dht_record(p.s.t.cle)
                except Exception: pass
                await p.s.t.fermer()


if __name__ == '__main__': unittest.main(argv=[a for a in sys.argv if a not in ('--reseau', '--sans-fenetre', '--bytecode')])
