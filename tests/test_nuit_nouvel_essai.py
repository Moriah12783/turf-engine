"""Calcul de nuit : nouvel essai quand daily_sync a écrit la base entre le pull
et l'envoi (BASE_DISTANTE_MODIFIEE, 4 refus en décembre 2026). L'étape du
workflow est jouée telle quelle (bash -e) avec un faux python qui note chaque
appel ; le motif attendu et la conservation des deux écritures sont vérifiés
sur le vrai r2_store.
"""
import os
import shutil
import sqlite3
import subprocess
import sys

import pytest

yaml = pytest.importorskip("yaml")

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from tests.test_r2_store import BUCKET, FakeS3, _make_db
from turf_lab import r2_store

CONCURRENCE = 'R2_GUARD_REFUSED {"action": "push", "motif": "BASE_DISTANTE_MODIFIEE depuis le pull (écriture concurrente)"}'
UN_ESSAI = ["envoi", "push"]
REPRISE = ["pull", "nuit"]

# Chaque action lit sa réponse dans <action>.<n° d'appel>, sinon <action>.defaut : code, puis texte.
FAUX_PYTHON = r'''#!/bin/bash
case "$2" in
  turf_lab.plancher_matin) a=envoi;;
  turf_lab.r2_store) a=$3;;
  turf_lab.fondamental_nuit) a=$3;;
  *) a=inconnu;;
esac
echo "$a" >> "$ETAT/appels"
n=0; while read -r l; do [ "$l" = "$a" ] && n=$((n+1)); done < "$ETAT/appels"
f="$ETAT/$a.$n"; [ -f "$f" ] || f="$ETAT/$a.defaut"
{ read -r code; while IFS= read -r l; do echo "$l"; done; } < "$f"
exit "$code"
'''


def _etape():
    doc = yaml.safe_load(open(os.path.join(RACINE, ".github", "workflows", "fondamental_nuit.yml"), encoding="utf-8"))
    return [e for e in doc["jobs"]["nuit"]["steps"] if str(e.get("name", "")).startswith("Push the bench to R2")][0]["run"]


def _jouer(tmp_path, **reponses):
    """reponses : action_n=(code, texte) pour le n-ième appel, action=(code, texte) par défaut."""
    if shutil.which("bash") is None:
        pytest.skip("bash indisponible")
    defaut = {"envoi": (0, "ENVOI_AUTORISE maintenant=05:50 UTC"), "push": (0, "R2_PUSH_OK {}"),
              "pull": (0, "R2_PULL_OK {}"), "nuit": (0, "NUIT_FONDAMENTAL {}")}
    fichiers = {f"{a}.defaut": r for a, r in defaut.items()}
    for cle, r in reponses.items():
        a, _, n = cle.partition("_")
        fichiers[f"{a}.{n or 'defaut'}"] = r
    for nom, (code, texte) in fichiers.items():
        (tmp_path / nom).write_text(f"{code}\n{texte}\n", encoding="utf-8")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "python").write_text(FAUX_PYTHON, encoding="utf-8")
    (bindir / "python").chmod(0o755)
    os.symlink(shutil.which("bash"), bindir / "bash")
    p = subprocess.run([shutil.which("bash"), "-e", "-c", _etape()], capture_output=True, text=True, timeout=30,
                       env={"PATH": f"{bindir}", "ETAT": str(tmp_path), "LC_ALL": "C.UTF-8"})
    return p.returncode, p.stdout, (tmp_path / "appels").read_text().split()


def test_sans_concurrence_un_seul_envoi(tmp_path):
    code, sortie, appels = _jouer(tmp_path)
    assert code == 0 and appels == UN_ESSAI and "R2_PUSH_OK" in sortie and "NUIT_NOUVEL_ESSAI" not in sortie


def test_concurrence_repart_de_la_base_a_jour(tmp_path):
    """Le cas des 21, 22, 25 et 29/12 : un refus, puis pull, calcul et envoi."""
    code, sortie, appels = _jouer(tmp_path, push_1=(3, CONCURRENCE))
    assert code == 0 and appels == UN_ESSAI + REPRISE + UN_ESSAI
    assert "essai 1 sur 3" in sortie and "R2_GUARD_REFUSED" in sortie and "R2_PUSH_OK" in sortie


def test_trois_essais_au_plus(tmp_path):
    code, sortie, appels = _jouer(tmp_path, push=(3, CONCURRENCE))
    assert code == 3 and appels == (UN_ESSAI + REPRISE) * 2 + UN_ESSAI
    assert "NUIT_ESSAIS_EPUISES" in sortie and "R2_PUSH_OK" not in sortie


@pytest.mark.parametrize("code_push,texte", [
    (3, 'R2_GUARD_REFUSED {"motif": "RETRECISSEMENT_REFUSE : {}"}'),
    (3, 'R2_GUARD_REFUSED {"motif": "BASE_DISTANTE_DISPARUE pendant la passe"}'),
    (3, 'R2_GUARD_REFUSED {"motif": "VERIFICATION_ECRITURE : l\'objet relu ne porte pas l\'empreinte envoyée"}'),
    (2, 'R2_CONFIG_ERROR {}'),
    (1, 'Traceback BASE_DISTANTE_MODIFIEE'),
])
def test_tout_autre_refus_arrete_sans_nouvel_essai(tmp_path, code_push, texte):
    code, _, appels = _jouer(tmp_path, push=(code_push, texte))
    assert code == code_push and appels == UN_ESSAI


@pytest.mark.parametrize("reponse", [(1, "ENVOI_REFUSE maintenant=07:29 UTC"), (0, "???"), (1, "")])
def test_limite_du_jour_relue_avant_chaque_envoi(tmp_path, reponse):
    code, sortie, appels = _jouer(tmp_path, push_1=(3, CONCURRENCE), envoi_2=reponse)
    assert code == 1 and "PUSH_REFUSE_HEURE" in sortie and appels == UN_ESSAI + REPRISE + ["envoi"]


@pytest.mark.parametrize("panne,attendu", [("pull", ["pull"]), ("nuit", ["pull", "nuit"])])
def test_reprise_en_erreur_n_envoie_rien(tmp_path, panne, attendu):
    code, sortie, appels = _jouer(tmp_path, push_1=(3, CONCURRENCE), **{panne: (2, "ERREUR")})
    assert code == 2 and appels == UN_ESSAI + attendu and "R2_PUSH_OK" not in sortie


# ── Sur le vrai r2_store ─────────────────────────────────────────────────
def _ajouter(path, table, valeur):
    conn = sqlite3.connect(path)
    conn.execute(f"INSERT INTO {table} VALUES (?)", (valeur,))
    conn.commit()
    conn.close()


def test_le_motif_est_celui_de_r2_store_et_rien_n_est_perdu(tmp_path, monkeypatch, capsys):
    for k, v in {"CLOUDFLARE_ACCOUNT_ID": "c", "R2_ACCESS_KEY_ID": "k", "R2_SECRET_ACCESS_KEY": "s", "R2_BUCKET": BUCKET}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("GITHUB_ENV", raising=False)
    s3, nuit, sync = FakeS3(), str(tmp_path / "nuit.db"), str(tmp_path / "sync.db")
    _make_db(nuit, predictions=5)
    conn = sqlite3.connect(nuit)
    conn.execute("CREATE TABLE fundamental_probs (jour TEXT)")
    conn.commit()
    conn.close()

    def r2(action, db):
        code = r2_store.main([action, "--db", db], client_factory=lambda cfg: s3)
        return code, capsys.readouterr().out

    assert r2("pull", nuit)[0] == 0 and r2("push", nuit)[0] == 0                 # amorçage
    assert r2("pull", sync)[0] == 0 and r2("pull", nuit)[0] == 0
    _ajouter(nuit, "fundamental_probs", "calcul 1")
    _ajouter(sync, "predictions", "P99")
    assert r2("push", sync)[0] == 0                                              # daily_sync passe le premier
    code, sortie = r2("push", nuit)
    assert code == 3 and "BASE_DISTANTE_MODIFIEE" in sortie and "BASE_DISTANTE_MODIFIEE" in _etape()
    assert r2("pull", nuit)[0] == 0                                              # reprise du workflow
    _ajouter(nuit, "fundamental_probs", "calcul 2")
    assert r2("push", nuit)[0] == 0
    fin = str(tmp_path / "fin.db")
    assert r2("fetch", fin)[0] == 0
    conn = sqlite3.connect(fin)
    assert conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 6   # la ligne de daily_sync est là
    assert [r[0] for r in conn.execute("SELECT jour FROM fundamental_probs")] == ["calcul 2"]
    conn.close()
