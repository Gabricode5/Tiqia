"""Interface web de la passerelle : assistant d'installation et page de réglages.

    /installation   assistant en 5 étapes, au premier lancement (code d'installation exigé)
                    1. compte administrateur   2. base de données   3. GLPI
                    4. intelligence artificielle   5. documentation et mise en service
    /reglages       les mêmes réglages ensuite, protégés par le mot de passe admin

Chaque connexion (base, GLPI, IA) est TESTÉE avant d'être enregistrée. Rendu HTML côté
serveur sans dépendance ajoutée ; toute valeur affichée passe par html.escape ; formulaires
lus en application/x-www-form-urlencoded.
"""
from __future__ import annotations

import html
import logging
import os
import re
import shutil
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from glpi_connector import ai_settings, config, licensing, runtime_config, store, web_auth

logger = logging.getLogger(__name__)
router = APIRouter()
throttle = web_auth.LoginThrottle()
_sync_thread: threading.Thread | None = None
_sync_lock = threading.Lock()

STEPS = [
    ("licence", "Licence"),
    ("emplacement", "Emplacement"),
    ("compte", "Compte administrateur"),
    ("base", "Base de données"),
    ("glpi", "Connexion à GLPI"),
    ("ia", "Intelligence artificielle"),
    ("documentation", "Documentation et mise en service"),
]
TEST_PROMPT = "Réponds uniquement par le mot OK."
LOCAL_TIMEOUT = 120.0   # un modèle local peut être lent à charger au premier appel
e = html.escape


# ======================================================================================
# Utilitaires
# ======================================================================================
async def _form(request: Request) -> dict[str, str]:
    body = (await request.body()).decode("utf-8", errors="replace")
    return {k: v[-1].strip() for k, v in parse_qs(body, keep_blank_values=True).items()}


def _same_origin(request: Request) -> bool:
    """Refuse un POST venu d'un autre site (complément du cookie SameSite=Strict)."""
    origin = request.headers.get("origin") or request.headers.get("referer")
    if not origin:
        return True
    return urlparse(origin).netloc == request.headers.get("host", "")


def _logged_in(request: Request) -> bool:
    return web_auth.check_session(request.cookies.get(web_auth.SESSION_COOKIE), config.GATEWAY_ADMIN_KEY)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnue"


def _with_session(resp: Response) -> Response:
    resp.set_cookie(
        web_auth.SESSION_COOKIE, web_auth.make_session(config.GATEWAY_ADMIN_KEY),
        max_age=web_auth.SESSION_TTL_SECONDS, httponly=True, samesite="strict", path="/",
    )
    return resp


def _container_url(url: str) -> str:
    """« localhost » saisi par l'utilisateur = le serveur ; vu depuis le conteneur, c'est
    host.docker.internal (cf. extra_hosts du docker-compose)."""
    parsed = urlparse(url)
    if parsed.hostname in ("localhost", "127.0.0.1"):
        netloc = parsed.netloc.replace(parsed.hostname, "host.docker.internal", 1)
        return parsed._replace(netloc=netloc).geturl()
    return url


def friendly_error(exc: Exception) -> str:
    """Explication lisible d'un échec de connexion, suivie du détail technique."""
    raw = str(exc)
    low = raw.lower()
    if "initsession -> 401" in low or "error_glpi_login" in low or "user_token" in low and "incorrect" in low:
        hint = ("GLPI a refusé les jetons : vérifiez l'App-Token, le jeton d'API du compte, et que "
                "la connexion avec un jeton externe est activée dans GLPI.")
    elif "-> 400" in low and "app_token" in low or "error_wrong_app_token" in low:
        hint = "GLPI a refusé le jeton d'application (App-Token)."
    elif "401" in low or "403" in low or "unauthorized" in low or "api key" in low or "permission" in low:
        hint = "Le service a refusé l'accès : clé ou jeton incorrect, ou droits insuffisants."
    elif "password authentication failed" in low:
        hint = "PostgreSQL a refusé l'utilisateur ou le mot de passe."
    elif "pgvector" in low:
        hint = "L'extension pgvector manque sur ce serveur PostgreSQL (paquet postgresql-XX-pgvector)."
    elif "timed out" in low or "timeout" in low:
        hint = "Le serveur n'a pas répondu à temps."
    elif any(k in low for k in ("connection refused", "max retries", "name or service not known",
                                "could not connect", "failed to establish", "no route to host")):
        hint = "Serveur injoignable à cette adresse : vérifiez l'adresse, le port et le pare-feu."
    elif "404" in low or "not found" in low:
        hint = "Adresse ou modèle introuvable : vérifiez l'adresse et le nom exact du modèle."
    else:
        hint = "La connexion a échoué."
    return f"{hint} (Détail technique : {raw[:240]})"


def start_background_sync() -> bool:
    """Indexe la documentation dans un fil séparé (une synchronisation à la fois)."""
    global _sync_thread
    with _sync_lock:
        if _sync_thread is not None and _sync_thread.is_alive():
            return False

        def _run():
            from glpi_connector.kb_sync import run_full_sync
            try:
                run_full_sync(Path(config.KB_DOCS_DIR), category=config.KB_CATEGORY)
            except Exception:  # noqa: BLE001 -- statut "error" déjà enregistré par run_full_sync
                logger.exception("Synchronisation de la documentation en échec")

        _sync_thread = threading.Thread(target=_run, name="kb-sync", daemon=True)
        _sync_thread.start()
        return True


def _schedule_restart(delay: float = 1.5) -> None:
    """Après un changement de base : le processus s'arrête, Docker le relance
    (restart: unless-stopped) et il se connecte alors à la nouvelle base."""
    def _exit():
        time.sleep(delay)
        logger.info("Redémarrage pour appliquer la nouvelle base de données.")
        os._exit(0)
    threading.Thread(target=_exit, daemon=True).start()


def _count_documents() -> int:
    from glpi_connector.kb_sync import list_documents
    path = Path(config.KB_DOCS_DIR)
    return len(list_documents(path)) if path.is_dir() else 0


# ======================================================================================
# Tests de connexion (appelés avant tout enregistrement)
# ======================================================================================
def test_database(url: str) -> str:
    from sqlalchemy import create_engine, text

    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SHOW server_version")).scalar()
            available = conn.execute(text("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")).scalar()
            if not available:
                raise RuntimeError("l'extension pgvector n'est pas installée sur ce serveur PostgreSQL.")
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
    finally:
        engine.dispose()
    return f"Connexion réussie (PostgreSQL {version}, pgvector disponible)."


def test_glpi(url: str, app_token: str, user_token: str) -> str:
    from glpi_connector.glpi_client import GlpiClient

    client = GlpiClient(url, app_token, user_token)
    client.init_session()
    try:
        tickets = client.list_tickets(limit=1)
    finally:
        client.kill_session()
    return f"Connexion réussie. Lecture des tickets autorisée ({'au moins un ticket visible' if tickets else 'aucun ticket pour l’instant'})."


def test_ai(settings: ai_settings.AiSettings) -> tuple[ai_settings.AiSettings, str]:
    """Génération + embedding réels. Mesure la dimension pour le serveur local."""
    from rag_core.llm.factory import probe_dimension

    timeout = LOCAL_TIMEOUT if settings.mode == ai_settings.MODE_LOCAL else None
    if settings.mode == ai_settings.MODE_LOCAL:
        settings.embedding_dimension = probe_dimension(
            "local", settings.embedding_model, api_key=settings.local_api_key or None,
            api_url=settings.local_url, timeout=timeout,
        )
    embedder, generator = ai_settings.build_ai(settings, timeout=timeout)
    started = time.monotonic()
    embedder.embed_one("Mon ordinateur est très lent depuis ce matin.")
    reply = generator.generate(TEST_PROMPT).strip()
    return settings, (
        f"Connexion réussie en {time.monotonic() - started:.1f} s. Réponse du modèle : « {reply[:80]} ». "
        f"Vecteurs de dimension {embedder.dimension}."
    )


# ======================================================================================
# Lecture des formulaires
# ======================================================================================
def _ai_from_form(form: dict[str, str], current: ai_settings.AiSettings) -> ai_settings.AiSettings:
    mode = form.get("mode", "")
    if mode == ai_settings.MODE_LOCAL:
        url = _container_url(form.get("local_url", "").rstrip("/"))
        s = ai_settings.AiSettings(
            mode=mode, local_url=url,
            local_api_key=form.get("local_api_key") or (current.local_api_key if current.local_url == url else ""),
            generation_model=form.get("local_generation_model", ""),
            embedding_model=form.get("local_embedding_model", ""),
        )
        if not (s.local_url and s.generation_model and s.embedding_model):
            raise ValueError("Renseignez l'adresse du serveur et les deux modèles.")
        return s
    if mode == ai_settings.MODE_API:
        provider = form.get("provider", "")
        if provider not in ai_settings.API_PROVIDERS:
            raise ValueError("Fournisseur inconnu.")
        default_gen, default_emb = ai_settings.API_PROVIDERS[provider]
        s = ai_settings.AiSettings(
            mode=mode, provider=provider,
            api_key=form.get("api_key") or (current.api_key if current.provider == provider else ""),
            generation_model=form.get(f"{provider}_generation_model") or default_gen,
            embedding_model=form.get(f"{provider}_embedding_model") or default_emb,
        )
        if not s.api_key:
            raise ValueError("La clé API est obligatoire.")
        return s
    raise ValueError("Choisissez un mode : fournisseur par API ou serveur IA local.")


def _glpi_from_form(form: dict[str, str], current: dict) -> dict:
    url = form.get("glpi_url", "").rstrip("/")
    if not url:
        raise ValueError("L'adresse de GLPI est obligatoire.")
    if not url.endswith("/apirest.php"):
        url += "/apirest.php"
    url = _container_url(url)
    g = {
        "url": url,
        "app_token": form.get("app_token") or current.get("app_token", ""),
        "user_token": form.get("user_token") or current.get("user_token", ""),
    }
    if not (g["app_token"] and g["user_token"]):
        raise ValueError("Les deux jetons GLPI sont obligatoires.")
    return g


# ======================================================================================
# Rendu
# ======================================================================================
_CSS = """
:root{color-scheme:light dark;--fg:#1d2433;--muted:#5b6474;--line:#d9dde4;--bg:#f6f7f9;--card:#fff;--accent:#2f5bd3;--ok:#1f7a45;--err:#b42318}
@media (prefers-color-scheme:dark){:root{--fg:#e7eaf0;--muted:#a3abb9;--line:#343a46;--bg:#15181e;--card:#1d2129;--accent:#7fa2ff;--ok:#5cc38a;--err:#ff8a7a}}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,sans-serif;color:var(--fg);background:var(--bg)}
main{max-width:760px;margin:0 auto;padding:32px 20px 64px}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:0 0 12px}
.sub{color:var(--muted);margin:0 0 24px}section{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:20px;margin:0 0 16px}
dl{display:grid;grid-template-columns:200px 1fr;gap:6px 16px;margin:0}dt{color:var(--muted)}dd{margin:0;word-break:break-word}
label{display:block;margin:12px 0 4px;font-weight:600}textarea{width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);font:13px ui-monospace,monospace}input,select{width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);font:inherit}
.radio{display:flex;gap:24px;margin:4px 0 8px;flex-wrap:wrap}.radio label,.check{font-weight:400;display:flex;gap:8px;align-items:center;margin:0}.radio input,.check input{width:auto}
.hint{color:var(--muted);font-size:13px;margin:4px 0 0}table.topics{width:100%;border-collapse:collapse;font-size:14px;margin-top:12px}table.topics th,table.topics td{text-align:left;padding:8px 6px;border-bottom:1px solid #e3e7ee}table.topics th{color:var(--muted);font-weight:500;font-size:13px}table.topics td.n{text-align:right;font-variant-numeric:tabular-nums}.row{display:flex;gap:12px;margin-top:20px;flex-wrap:wrap;align-items:center}
button{padding:9px 16px;border-radius:6px;border:1px solid var(--accent);background:var(--accent);color:#fff;font:inherit;font-weight:600;cursor:pointer}
button.secondary{background:transparent;color:var(--accent)}a{color:var(--accent)}.msg{padding:12px 14px;border-radius:6px;margin:0 0 16px;border:1px solid}
.msg.ok{border-color:var(--ok);color:var(--ok)}.msg.err{border-color:var(--err);color:var(--err)}.topbar{display:flex;justify-content:space-between;align-items:start;gap:16px}
ol.steps{display:flex;gap:6px;list-style:none;padding:0;margin:0 0 20px;flex-wrap:wrap}ol.steps li{font-size:13px;padding:4px 10px;border-radius:999px;border:1px solid var(--line);color:var(--muted)}
ol.steps li.done{color:var(--ok);border-color:var(--ok)}ol.steps li.current{color:var(--fg);border-color:var(--accent);font-weight:600}
code{font-size:13px}
"""

_AI_SCRIPT = """<script>
(function(){var f=document.getElementById("ai-form");if(!f)return;
function sync(){var r=f.querySelector("input[name=mode]:checked"),m=r?r.value:"api",p=f.querySelector("#provider").value;
f.querySelector("#mode-api").hidden=m!=="api";f.querySelector("#mode-local").hidden=m!=="local";
f.querySelectorAll(".prov").forEach(function(d){d.hidden=d.dataset.prov!==p;d.querySelectorAll("select").forEach(function(s){s.disabled=d.hidden})});}
f.querySelectorAll("input[name=mode]").forEach(function(x){x.addEventListener("change",sync)});
f.querySelector("#provider").addEventListener("change",sync);sync();})();
(function(){var f=document.getElementById("db-form");if(!f)return;
function sync(){var r=f.querySelector("input[name=db_mode]:checked");f.querySelector("#db-external").hidden=!r||r.value!=="external";}
f.querySelectorAll("input[name=db_mode]").forEach(function(x){x.addEventListener("change",sync)});sync();})();
</script>"""


def _page(title: str, body: str, *, refresh: int | None = None) -> HTMLResponse:
    meta = f"<meta http-equiv='refresh' content='{refresh}'>" if refresh else ""
    return HTMLResponse(
        f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"{meta}<title>{e(title)}</title><style>{_CSS}</style></head><body><main>{body}</main>{_AI_SCRIPT}</body></html>",
        headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin"},
    )


def _message(kind: str, text: str) -> str:
    return f"<div class='msg {kind}'>{e(text)}</div>" if text else ""


def _options(values: list[str], selected: str) -> str:
    return "".join(f"<option value='{e(v)}'{' selected' if v == selected else ''}>{e(v)}</option>" for v in values)


def _catalogue_models(provider: str, kind: str) -> list[str]:
    from rag_core.llm.catalogue import catalogue
    return [m.name for m in catalogue() if m.provider == provider and m.kind.value == kind]


def _db_fields(data: dict) -> str:
    db = data.get("database") or {}
    external = db.get("mode") == "external"
    return f"""
<div class='radio'>
<label><input type='radio' name='db_mode' value='bundled'{'' if external else ' checked'}> Base intégrée (recommandé)</label>
<label><input type='radio' name='db_mode' value='external'{' checked' if external else ''}> PostgreSQL existant</label></div>
<p class='hint'>Base intégrée : installée avec Tiqia, données dans le dossier <code>{e(os.getenv('TIQIA_DATA_DIR_HOST', './donnees'))}</code> du serveur.</p>
<div id='db-external'>
<label for='db_url'>Adresse de connexion</label>
<input id='db_url' name='db_url' type='password' autocomplete='off' placeholder="{'•••••••• (enregistrée)' if external else 'postgresql://utilisateur:motdepasse@serveur:5432/tiqia'}">
<p class='hint'>Le serveur doit disposer de l'extension pgvector. Si PostgreSQL tourne sur cette même machine, utilisez « localhost » : il sera traduit automatiquement.</p>
</div>"""


def _glpi_fields(glpi: dict) -> str:
    url = glpi.get("url", "").replace("host.docker.internal", "localhost")
    has_tokens = bool(glpi.get("app_token"))
    saved = "•••••••• (enregistré)"
    return f"""
<label for='glpi_url'>Adresse de votre GLPI</label>
<input id='glpi_url' name='glpi_url' value='{e(url)}' placeholder='https://glpi.entreprise.local'>
<p class='hint'>L'adresse que vous ouvrez dans votre navigateur. Tiqia se connecte à votre GLPI existant, il n'en installe pas.</p>
<label for='app_token'>Jeton d'application (App-Token)</label>
<input id='app_token' name='app_token' type='password' autocomplete='off' placeholder='{saved if has_tokens else ''}'>
<p class='hint'>GLPI : Configuration › Générale › API. Activez l'API REST et la connexion avec un jeton externe, puis ajoutez un client API.</p>
<label for='user_token'>Jeton d'API du compte utilisé par Tiqia</label>
<input id='user_token' name='user_token' type='password' autocomplete='off' placeholder='{saved if has_tokens else ''}'>
<p class='hint'>GLPI : Préférences du compte › Clés d'accès distant. Ce compte doit pouvoir lire les tickets et ajouter des suivis.</p>"""


def _ai_fields(shown: ai_settings.AiSettings, current: ai_settings.AiSettings) -> str:
    mode = shown.mode or ai_settings.MODE_API
    blocks = []
    for prov, (default_gen, default_emb) in ai_settings.API_PROVIDERS.items():
        mine = shown.mode == ai_settings.MODE_API and shown.provider == prov
        gen = shown.generation_model if mine else default_gen
        emb = shown.embedding_model if mine else default_emb
        blocks.append(
            f"<div class='prov' data-prov='{prov}'>"
            f"<label for='{prov}_gen'>Modèle de rédaction</label><select id='{prov}_gen' name='{prov}_generation_model'>{_options(_catalogue_models(prov, 'generate'), gen)}</select>"
            f"<label for='{prov}_emb'>Modèle de recherche (vecteurs)</label><select id='{prov}_emb' name='{prov}_embedding_model'>{_options(_catalogue_models(prov, 'embed'), emb)}</select></div>"
        )
    local = shown.mode == ai_settings.MODE_LOCAL
    local_url = (shown.local_url or ai_settings.LOCAL_DEFAULT_URL).replace("host.docker.internal", "localhost")
    return f"""
<div class='radio'>
<label><input type='radio' name='mode' value='api'{' checked' if mode == 'api' else ''}> Fournisseur par API</label>
<label><input type='radio' name='mode' value='local'{' checked' if mode == 'local' else ''}> Serveur IA local</label></div>
<div id='mode-api'>
<p class='hint'>Le texte des tickets et les extraits de documentation utiles sont envoyés au fournisseur.</p>
<label for='provider'>Fournisseur</label>
<select id='provider' name='provider'><option value='mistral' selected>Mistral (UE)</option></select>
<label for='api_key'>Clé API</label><input id='api_key' name='api_key' type='password' autocomplete='off' placeholder='{'•••••••• (enregistrée, laisser vide pour la conserver)' if current.api_key else ''}'>
{''.join(blocks)}
</div>
<div id='mode-local'>
<p class='hint'>Aucune donnée ne quitte votre réseau. Le serveur doit exposer une API compatible OpenAI (Ollama, vLLM, LM Studio…).</p>
<label for='local_url'>Adresse du serveur IA</label><input id='local_url' name='local_url' value='{e(local_url)}' placeholder='http://serveur-ia:11434/v1'>
<p class='hint'>Ollama : http://adresse:11434/v1 (« localhost » si c'est cette machine).</p>
<label for='local_generation_model'>Modèle de rédaction</label><input id='local_generation_model' name='local_generation_model' value='{e(shown.generation_model if local else '')}' placeholder='ex. mistral-nemo, llama3.1, qwen2.5'>
<label for='local_embedding_model'>Modèle de recherche (vecteurs)</label><input id='local_embedding_model' name='local_embedding_model' value='{e(shown.embedding_model if local else '')}' placeholder='ex. nomic-embed-text, bge-m3'>
<label for='local_api_key'>Clé d'accès (facultatif)</label><input id='local_api_key' name='local_api_key' type='password' autocomplete='off'>
</div>"""


def _steps_bar(current_index: int, reached: int) -> str:
    items = []
    for i, (_slug, label) in enumerate(STEPS):
        cls = "current" if i == current_index else ("done" if i < reached else "")
        items.append(f"<li class='{cls}'>{i + 1}. {e(label)}</li>")
    return f"<ol class='steps'>{''.join(items)}</ol>"


# ======================================================================================
# Assistant d'installation
# ======================================================================================
# Les deux premières étapes (licence, emplacement) sont servies par l'INSTALLATEUR
# (TIQIA_PREINSTALL=1, lancé par install.sh avant le logiciel) : les dossiers doivent être
# connus avant de démarrer les conteneurs. L'installateur enregistre ses choix dans le
# fichier de configuration puis s'arrête ; install.sh les recopie dans le .env, démarre le
# logiciel, qui reprend l'assistant à l'étape 3 dans le même onglet du navigateur.
PREINSTALL = os.getenv("TIQIA_PREINSTALL") == "1"
INSTALL_DIR = Path(os.getenv("TIQIA_INSTALL_DIR", "/install"))
PREINSTALL_STEPS = ("licence", "emplacement")


def _i(slug: str) -> int:
    return [s for s, _ in STEPS].index(slug)


def _reached(data: dict) -> int:
    return int(data.get("setup_step", 0))


def _go(slug: str) -> RedirectResponse:
    return RedirectResponse(f"/installation?etape={_i(slug) + 1}", status_code=303)


def _licence_file_text() -> str | None:
    path = INSTALL_DIR / "licence.tiqia"
    try:
        return path.read_text(encoding="utf-8") if path.is_file() else None
    except OSError:
        return None


def _licence_summary(lic: licensing.Licence) -> str:
    state = {"valid": f"valable jusqu'au {lic.expires_on:%d/%m/%Y}",
             "grace": f"EXPIRÉE le {lic.expires_on:%d/%m/%Y} (délai de grâce en cours)",
             "expired": f"EXPIRÉE le {lic.expires_on:%d/%m/%Y}"}[lic.state()]
    return (f"<dl><dt>Client</dt><dd>{e(lic.client)}</dd><dt>Formule</dt><dd>{e(lic.formule_label)}</dd>"
            f"<dt>Validité</dt><dd>{e(state)}</dd><dt>Numéro</dt><dd><code>{e(lic.licence_id)}</code></dd></dl>")


_SAFE_PATH = re.compile(r"^[\w./ @+-]+$")


def _clean_dir(value: str, default: str) -> str:
    value = (value or default).strip().rstrip("/") or default
    if not _SAFE_PATH.match(value) or ".." in value.split("/"):
        raise ValueError(f"Chemin refusé : « {value} ». Lettres, chiffres, espaces et . / _ - uniquement.")
    if not (value.startswith("/") or value.startswith("./")):
        value = "./" + value
    return value


def _wizard_page(index: int, *, ok: str = "", error: str = "", ai_draft: ai_settings.AiSettings | None = None,
                 form: dict | None = None) -> HTMLResponse:
    data = runtime_config.load()
    slug, label = STEPS[index]
    form = form or {}
    back = f"<a href='/installation?etape={index}'>← Étape précédente</a>" if index > _i("compte") else ""
    head = (f"<h1>Installation de Tiqia</h1><p class='sub'>Passerelle d'assistance pour GLPI · étape {index + 1} sur {len(STEPS)}</p>"
            + _steps_bar(index, _reached(data)) + _message("ok", ok) + _message("err", error))

    if slug == "licence":
        found = _licence_file_text()
        lic_block = ""
        if found:
            try:
                lic_block = ("<p>Licence trouvée dans le dossier d'installation :</p>" + _licence_summary(licensing.verify_licence(found))
                             + "<p class='hint'>Pour en utiliser une autre, collez-la ci-dessous.</p>")
            except licensing.LicenceError as exc:
                lic_block = _message("err", f"Le fichier licence.tiqia du dossier est refusé : {exc}")
        body = f"""<section><h2>{e(label)}</h2>
<p>Bienvenue. Cet assistant installe Tiqia sur ce serveur et le connecte à votre GLPI.</p>
<form method='post' action='/installation/licence'>
<label for='code'>Code d'installation</label><input id='code' name='code' inputmode='numeric' autocomplete='one-time-code' required autofocus>
<p class='hint'>Affiché sur le serveur par <code>./install.sh</code>.</p>
{lic_block}
<label for='licence'>Licence{' (facultatif)' if found else ''}</label>
<textarea id='licence' name='licence' rows='4' placeholder='TIQIA-LICENCE-1 …' spellcheck='false'></textarea>
<p class='hint'>Licence reçue par e-mail après votre commande : collez le texte qui commence par <code>TIQIA-LICENCE-1</code>, ou déposez le fichier joint <code>licence.tiqia</code> dans le dossier d'installation.</p>
<div class='row'><button type='submit'>Continuer</button></div></form></section>"""
    elif slug == "emplacement":
        data_dir = form.get("data_dir") or os.getenv("TIQIA_DATA_DIR_HOST", "./donnees")
        docs_dir = form.get("docs_dir") or os.getenv("TIQIA_DOCS_DIR_HOST", "./documentation")
        free = ""
        try:
            usage = shutil.disk_usage(INSTALL_DIR if INSTALL_DIR.exists() else "/")
            free = f" Espace libre sur le disque d'installation : {usage.free / 1e9:.0f} Go (prévoir au moins 5 Go)."
        except OSError:
            pass
        if PREINSTALL:
            fields = f"""<label for='data_dir'>Dossier des données</label><input id='data_dir' name='data_dir' value='{e(data_dir)}'>
<p class='hint'>Base de connaissances et suivi des tickets. Chemin absolu (ex. /srv/tiqia/donnees) ou relatif au dossier d'installation.{e(free)}</p>
<label for='docs_dir'>Dossier de la documentation</label><input id='docs_dir' name='docs_dir' value='{e(docs_dir)}'>
<p class='hint'>Vos procédures et FAQ (.txt, .pdf, .docx). Peut être un partage réseau monté sur le serveur (ex. /mnt/procedures-it).</p>"""
            button = "Installer le logiciel"
        else:
            fields = (f"<dl><dt>Données</dt><dd><code>{e(data_dir)}</code></dd><dt>Documentation</dt><dd><code>{e(docs_dir)}</code></dd></dl>"
                      "<p class='hint'>Fixés à l'installation (fichier .env du dossier d'installation).</p>")
            button = "Continuer"
        body = f"""<section><h2>{e(label)}</h2><p>Où Tiqia range-t-il ses fichiers sur ce serveur ?</p>
<form method='post' action='/installation/emplacement'>{fields}
<div class='row'><button type='submit'>{button}</button></div></form></section>"""
    elif slug == "compte":
        body = f"""<section><h2>{e(label)}</h2>
<form method='post' action='/installation/compte'>
<label for='password'>Mot de passe administrateur</label><input id='password' name='password' type='password' autocomplete='new-password' minlength='{web_auth.MIN_PASSWORD_LENGTH}' required autofocus>
<label for='password2'>Confirmation</label><input id='password2' name='password2' type='password' autocomplete='new-password' required>
<p class='hint'>{web_auth.MIN_PASSWORD_LENGTH} caractères minimum. Il protège la page des réglages.</p>
<div class='row'><button type='submit'>Continuer</button></div></form></section>"""
    elif slug == "base":
        body = f"""<section><h2>{e(label)}</h2><p>Où Tiqia doit-il stocker sa base de connaissances et le suivi des tickets traités ?</p>
<form id='db-form' method='post' action='/installation/base'>{_db_fields(data)}
<div class='row'><button type='submit'>Tester et continuer</button>{back}</div></form></section>"""
    elif slug == "glpi":
        body = f"""<section><h2>{e(label)}</h2>
<form method='post' action='/installation/glpi'>{_glpi_fields(runtime_config.glpi_settings(data))}
<div class='row'><button type='submit'>Tester et continuer</button>{back}</div></form></section>"""
    elif slug == "ia":
        current = ai_settings.load_ai_settings()
        body = f"""<section><h2>{e(label)}</h2><p>Quel modèle rédige les suggestions ?</p>
<form id='ai-form' method='post' action='/installation/ia'>{_ai_fields(ai_draft or current, current)}
<div class='row'><button type='submit'>Tester et continuer</button>{back}</div></form></section>"""
    else:
        docs = _count_documents()
        body = f"""<section><h2>{e(label)}</h2>
<p><strong>{docs} document(s)</strong> trouvé(s) dans le dossier de documentation
(<code>{e(os.getenv('TIQIA_DOCS_DIR_HOST', './documentation'))}</code>). Formats acceptés : .txt, .pdf, .docx.</p>
<p class='hint'>Vous pourrez en ajouter à tout moment puis cliquer sur « Resynchroniser » dans les réglages.</p>
<form method='post' action='/installation/documentation'>
<label class='check'><input type='checkbox' name='write_glpi' value='1'> Écrire les suggestions dans GLPI dès maintenant</label>
<p class='hint'>Recommandé : laissez décoché pour démarrer en mode à blanc (suggestions préparées et visibles dans les journaux, rien n'est écrit dans GLPI). Vous l'activerez dans les réglages une fois satisfait. Les suggestions sont toujours déposées en suivi privé, visible des techniciens uniquement.</p>
<div class='row'><button type='submit'>Terminer l'installation</button>{back}</div></form></section>"""
    return _page(f"Installation : {label}", head + body)


def _waiting_page(next_step: str) -> HTMLResponse:
    return _page("Installation en cours", (
        "<h1>Installation de Tiqia</h1>"
        "<section><h2>Installation du logiciel en cours…</h2>"
        "<p>Les conteneurs démarrent avec vos choix. Cette page se recharge toute seule et passe à l'étape "
        f"suivante dès que le logiciel est prêt (en général moins d'une minute).</p>"
        f"<p class='hint'>Si rien ne se passe après deux minutes : <a href='/installation?etape={_i(next_step) + 1}'>continuer</a>, "
        "ou consultez le terminal où <code>./install.sh</code> a été lancé.</p></section>"), refresh=6)


def _wizard_guard(request: Request, slug: str) -> Response | None:
    """Accès à une étape : installation non terminée, étape déjà atteinte, étape servie
    par le bon programme (installateur ou logiciel), session admin après l'étape 1."""
    if runtime_config.setup_complete():
        return RedirectResponse("/reglages", status_code=303)
    index = _i(slug)
    if PREINSTALL and slug not in PREINSTALL_STEPS:
        return _waiting_page(slug)
    if index > _reached(runtime_config.load()):
        return RedirectResponse("/installation", status_code=303)
    if index > 0 and not _logged_in(request):
        return RedirectResponse("/installation?etape=1", status_code=303)
    if request.method == "POST" and not _same_origin(request):
        return Response("Origine refusée.", status_code=403)
    return None


def _advance(slug: str) -> None:
    index = _i(slug)
    if _reached(runtime_config.load()) <= index:
        runtime_config.update(setup_step=index + 1)


@router.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/reglages" if runtime_config.setup_complete() else "/installation", status_code=303)


@router.get("/installation", response_class=HTMLResponse)
def wizard_home(request: Request, etape: int | None = None):
    if runtime_config.setup_complete():
        return RedirectResponse("/reglages", status_code=303)
    reached = _reached(runtime_config.load())
    index = min(reached, len(STEPS) - 1)
    if etape is not None:
        index = max(0, min(etape - 1, reached, len(STEPS) - 1))
    if index > 0 and not _logged_in(request):
        index = 0
    if PREINSTALL and STEPS[index][0] not in PREINSTALL_STEPS:
        return _waiting_page(STEPS[index][0])
    return _wizard_page(index)


@router.post("/installation/licence")
async def wizard_licence(request: Request):
    if (blocked := _wizard_guard(request, "licence")) is not None:
        return blocked
    ip = _client_ip(request)
    if throttle.blocked(ip):
        return _wizard_page(_i("licence"), error="Trop d'essais. Réessayez dans quelques minutes.")
    form = await _form(request)
    code = runtime_config.ensure_setup_code()
    if form.get("code", "").replace(" ", "") != code:
        throttle.failure(ip)
        logger.warning("Code d'installation erroné depuis %s", ip)
        return _wizard_page(_i("licence"), error="Code d'installation incorrect.")
    throttle.success(ip)
    text = form.get("licence") or _licence_file_text() or ""
    if not text:
        return _wizard_page(_i("licence"), error="Collez votre licence (fichier licence.tiqia).")
    try:
        lic = licensing.verify_licence(text)
    except licensing.LicenceError as exc:
        return _wizard_page(_i("licence"), error=str(exc))
    if not lic.usable():
        return _wizard_page(_i("licence"), error=f"Licence expirée le {lic.expires_on:%d/%m/%Y}.")
    runtime_config.update(licence=text.strip() + "\n")
    logger.info("Licence %s acceptée (%s, %s).", lic.licence_id, lic.client, lic.formule)
    _advance("licence")
    return _with_session(_go("emplacement"))


@router.post("/installation/emplacement")
async def wizard_location(request: Request):
    if (blocked := _wizard_guard(request, "emplacement")) is not None:
        return blocked
    form = await _form(request)
    if PREINSTALL:
        try:
            data_dir = _clean_dir(form.get("data_dir", ""), "./donnees")
            docs_dir = _clean_dir(form.get("docs_dir", ""), "./documentation")
        except ValueError as exc:
            return _wizard_page(_i("emplacement"), error=str(exc), form=form)
        # install.sh (propriétaire du dossier d'installation) recopie ces choix dans .env.
        runtime_config.update(locations={"data_dir": data_dir, "docs_dir": docs_dir})
        _advance("emplacement")
        logger.info("Emplacements retenus : données=%s documentation=%s. Démarrage du logiciel.", data_dir, docs_dir)
        _schedule_restart(1.0)   # l'installateur s'arrête : install.sh démarre le logiciel
        return _waiting_page("compte")
    _advance("emplacement")
    return _go("compte")


@router.post("/installation/compte")
async def wizard_account(request: Request):
    if (blocked := _wizard_guard(request, "compte")) is not None:
        return blocked
    form = await _form(request)
    password = form.get("password", "")
    if len(password) < web_auth.MIN_PASSWORD_LENGTH:
        return _wizard_page(_i("compte"), error=f"Le mot de passe doit faire au moins {web_auth.MIN_PASSWORD_LENGTH} caractères.")
    if password != form.get("password2", ""):
        return _wizard_page(_i("compte"), error="Les deux mots de passe ne correspondent pas.")
    runtime_config.update(admin_password_hash=web_auth.hash_password(password))
    _advance("compte")
    return _with_session(_go("base"))


@router.post("/installation/base")
async def wizard_database(request: Request):
    if (blocked := _wizard_guard(request, "base")) is not None:
        return blocked
    form = await _form(request)
    data = runtime_config.load()
    previous_url = runtime_config.external_database_url(data)
    if form.get("db_mode") == "external":
        url = form.get("db_url") or previous_url or ""
        if not url:
            return _wizard_page(_i("base"), error="Renseignez l'adresse de connexion PostgreSQL.")
        url = _container_url(url)
        try:
            message = test_database(url)
        except Exception as exc:  # noqa: BLE001
            return _wizard_page(_i("base"), error=f"Rien n'a été enregistré. {friendly_error(exc)}")
        runtime_config.update(database={"mode": "external", "url": url})
    else:
        message = "Base intégrée retenue."
        url = None
        runtime_config.update(database={"mode": "bundled"})
    _advance("base")
    if url != previous_url:
        # Les connexions sont ouvertes au démarrage : on redémarre pour basculer de base.
        _schedule_restart()
        return _page("Redémarrage", (
            "<h1>Installation de Tiqia</h1>" + _message("ok", message)
            + "<section><p>Bascule sur la nouvelle base de données : la passerelle redémarre. "
              "Cette page se recharge toute seule dans quelques secondes.</p>"
              f"<p><a href='/installation?etape={_i('glpi') + 1}'>Continuer</a></p></section>"), refresh=8)
    return _go("glpi")


@router.post("/installation/glpi")
async def wizard_glpi(request: Request):
    if (blocked := _wizard_guard(request, "glpi")) is not None:
        return blocked
    form = await _form(request)
    try:
        glpi = _glpi_from_form(form, runtime_config.glpi_settings())
        test_glpi(glpi["url"], glpi["app_token"], glpi["user_token"])
    except Exception as exc:  # noqa: BLE001
        return _wizard_page(_i("glpi"), error=f"Rien n'a été enregistré. {friendly_error(exc)}")
    runtime_config.update(glpi=glpi)
    _advance("glpi")
    return _go("ia")


@router.post("/installation/ia")
async def wizard_ai(request: Request):
    if (blocked := _wizard_guard(request, "ia")) is not None:
        return blocked
    form = await _form(request)
    current = ai_settings.load_ai_settings()
    try:
        candidate = _ai_from_form(form, current)
    except ValueError as exc:
        return _wizard_page(_i("ia"), error=str(exc))
    try:
        candidate, _report = test_ai(candidate)
    except Exception as exc:  # noqa: BLE001
        return _wizard_page(_i("ia"), error=f"Rien n'a été enregistré. {friendly_error(exc)}", ai_draft=candidate)
    ai_settings.save_ai_settings(candidate)
    _advance("ia")
    return _go("documentation")


@router.post("/installation/documentation")
async def wizard_finish(request: Request):
    if (blocked := _wizard_guard(request, "documentation")) is not None:
        return blocked
    form = await _form(request)
    data = runtime_config.load()
    data.update(dry_run=form.get("write_glpi") != "1", followup_private=True, setup_complete=True)
    data.pop("setup_code", None)   # usage unique
    runtime_config.save(data)
    start_background_sync()
    logger.info("Installation terminée depuis le navigateur.")
    return RedirectResponse("/reglages?installe=1", status_code=303)


# ======================================================================================
# Page de réglages (après installation)
# ======================================================================================
def _login_page(error: str = "") -> HTMLResponse:
    body = ("<h1>Réglages Tiqia</h1><p class='sub'>Passerelle GLPI : accès administrateur.</p>" + _message("err", error)
            + "<section><form method='post' action='/reglages/connexion'>"
              "<label for='password'>Mot de passe</label>"
              "<input id='password' name='password' type='password' autocomplete='current-password' required autofocus>"
              "<div class='row'><button type='submit'>Se connecter</button></div></form>"
              "<p class='hint'>Mot de passe oublié : sur le serveur, <code>./install.sh --reinitialiser-admin</code>.</p></section>")
    return _page("Connexion : réglages Tiqia", body)


def _settings_page(*, ok: str = "", error: str = "", ai_draft: ai_settings.AiSettings | None = None) -> HTMLResponse:
    from rag_core.db import SessionLocal as RagSession
    from rag_core.models import KnowledgeChunk
    from sqlalchemy import func

    from glpi_connector.db import SessionLocal
    from glpi_connector.models import IngestedSource

    data = runtime_config.load()
    current = ai_settings.load_ai_settings()
    glpi = runtime_config.glpi_settings(data)
    dry = runtime_config.dry_run(data)
    with SessionLocal() as db:
        status = ai_settings.get_kb_status(db)
        documents = db.query(func.count(IngestedSource.source)).scalar() or 0
        topics = store.uncovered_summary(db)
    with RagSession() as rag_db:
        chunks = rag_db.query(func.count(KnowledgeChunk.id)).scalar() or 0
    state_label = {"running": "Indexation en cours…", "error": "Erreur", "idle": "À jour"}.get(status.get("state"), "—")
    db_label = "PostgreSQL existant" if runtime_config.external_database_url(data) else "Base intégrée"
    running = status.get("state") == "running"
    lic = licensing.current_licence(data)
    problem = licensing.licence_problem(data)
    banner = _message("err", problem + " La passerelle ne traite plus les tickets.") if problem else ""
    if lic and lic.state() == "grace":
        banner = _message("err", f"Licence expirée le {lic.expires_on:%d/%m/%Y} : le service s'arrêtera "
                                 f"{licensing.GRACE_DAYS} jours après. Importez votre licence renouvelée ci-dessous.")
    elif lic and lic.state() == "valid" and lic.days_left() <= 30:
        banner = _message("err", f"Votre licence expire dans {lic.days_left()} jour(s), le {lic.expires_on:%d/%m/%Y}.")

    body = f"""
<div class='topbar'><div><h1>Réglages Tiqia</h1><p class='sub'>Passerelle d'assistance pour GLPI</p></div>
<form method='post' action='/reglages/deconnexion'><button class='secondary' type='submit'>Se déconnecter</button></form></div>
{banner}{_message('ok', ok)}{_message('err', error)}
<section><h2>État</h2><dl>
<dt>Écriture dans GLPI</dt><dd>{'Mode à blanc : rien n’est écrit' if dry else 'Active : suggestions en suivi privé'}</dd>
<dt>GLPI</dt><dd>{e(glpi['url'].replace('host.docker.internal', 'localhost') or 'non configuré')}</dd>
<dt>IA</dt><dd>{e(current.label())}</dd>
<dt>Base de données</dt><dd>{e(db_label)}</dd>
<dt>Documentation</dt><dd>{documents} document(s), {chunks} passage(s) indexé(s)</dd>
<dt>Indexation</dt><dd>{e(state_label)}{(' : ' + e(status.get('message', ''))) if status.get('message') else ''}</dd>
</dl></section>

<section><h2>Licence</h2>{_licence_summary(lic) if lic else '<p>Aucune licence valide.</p>'}
<form method='post' action='/reglages/licence'>
<label for='licence'>Importer une licence (renouvellement, changement de formule)</label>
<textarea id='licence' name='licence' rows='3' placeholder='TIQIA-LICENCE-1 …' spellcheck='false'></textarea>
<div class='row'><button class='secondary' type='submit'>Importer</button></div></form></section>

<section><h2>Mise en service</h2>
<form method='post' action='/reglages/mode'>
<label class='check'><input type='checkbox' name='write_glpi' value='1'{'' if dry else ' checked'}> Écrire les suggestions dans GLPI (suivi privé, visible des techniciens uniquement)</label>
<p class='hint'>Décoché : mode à blanc, les suggestions sont seulement préparées. En activant l'écriture, les tickets préparés à blanc reçoivent leur suggestion.</p>
<div class='row'><button type='submit'>Enregistrer</button></div></form></section>

<section><h2>Intelligence artificielle</h2>
<form id='ai-form' method='post' action='/reglages/ia'>{_ai_fields(ai_draft or current, current)}
<p class='hint'>Changer de modèle de recherche réindexe toute la documentation (tickets mis en attente pendant l'opération).</p>
<div class='row'><button type='submit' name='action' value='save'>Tester et enregistrer</button>
<button class='secondary' type='submit' name='action' value='test'>Tester seulement</button></div></form></section>

<section><h2>Connexion à GLPI</h2>
<form method='post' action='/reglages/glpi'>{_glpi_fields(glpi)}
<p class='hint'>Laissez les jetons vides pour conserver ceux enregistrés.</p>
<div class='row'><button type='submit'>Tester et enregistrer</button></div></form></section>

<section><h2>Documentation</h2>
<p>{_count_documents()} fichier(s) dans le dossier <code>{e(os.getenv('TIQIA_DOCS_DIR_HOST', './documentation'))}</code> du serveur. Après un ajout, une modification ou une suppression :</p>
<form method='post' action='/reglages/documentation'><div class='row'><button type='submit'{' disabled' if running else ''}>Resynchroniser maintenant</button></div></form>
</section>
{_uncovered_section(topics, current.embedding_model)}"""
    return _page("Réglages Tiqia", body, refresh=10 if running else None)


def _uncovered_section(topics: list[dict], embedding_model: str = "") -> str:
    """Sujets des tickets laissés sans suggestion faute de procédure : à documenter."""
    threshold = config.relevance_threshold(embedding_model)
    judge_below = config.relevance_judge_below(embedding_model)
    if threshold and judge_below:
        rule = (f"(seuil de pertinence {threshold:.2f} ; entre {threshold:.2f} et {judge_below:.2f}, "
                "l'IA vérifie d'abord que la procédure trouvée répond bien au ticket)")
    elif threshold:
        rule = f"(seuil de pertinence {threshold:.2f})"
    else:
        rule = ("(filtrage désactivé : aucun seuil n'est calibré pour le modèle de recherche "
                f"{embedding_model or 'actuel'}, chaque ticket reçoit une suggestion)")
    if not topics:
        rows = "<p>Aucun pour l'instant : chaque ticket traité correspondait à votre documentation.</p>"
    else:
        lines = "".join(
            f"<tr><td>{e(t['title'])}</td><td>{e(t['category']) or '—'}</td><td class='n'>{t['count']}</td>"
            f"<td>{t['last_seen'].strftime('%d/%m/%Y') if t['last_seen'] else '—'}</td></tr>"
            for t in topics
        )
        rows = (f"<table class='topics'><thead><tr><th>Sujet</th><th>Catégorie</th><th>Tickets</th>"
                f"<th>Dernier</th></tr></thead><tbody>{lines}</tbody></table>")
    return (f"<section><h2>Sujets non couverts par la documentation</h2>"
            f"<p class='hint'>Tickets laissés sans suggestion : votre documentation ne traitait pas leur sujet "
            f"{rule}. Écrivez en priorité une procédure pour les "
            f"plus fréquents, puis resynchronisez la documentation.</p>{rows}</section>")


def _settings_guard(request: Request) -> Response | None:
    if not runtime_config.setup_complete():
        return RedirectResponse("/installation", status_code=303)
    if request.method == "POST" and not _same_origin(request):
        return Response("Origine refusée.", status_code=403)
    if not _logged_in(request):
        return RedirectResponse("/reglages", status_code=303) if request.method == "POST" else _login_page()
    return None


@router.get("/reglages", response_class=HTMLResponse)
def settings_home(request: Request, installe: int | None = None):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    ok = "Installation terminée. La documentation est en cours d'indexation." if installe else ""
    return _settings_page(ok=ok)


@router.post("/reglages/connexion")
async def login(request: Request):
    if not runtime_config.setup_complete():
        return RedirectResponse("/installation", status_code=303)
    if not _same_origin(request):
        return Response("Origine refusée.", status_code=403)
    ip = _client_ip(request)
    if throttle.blocked(ip):
        resp = _login_page("Trop d'essais. Réessayez dans quelques minutes.")
        resp.status_code = 429
        return resp
    form = await _form(request)
    stored = runtime_config.admin_password_hash()
    if not stored or not web_auth.verify_password(form.get("password", ""), stored):
        throttle.failure(ip)
        logger.warning("Échec de connexion aux réglages depuis %s", ip)
        resp = _login_page("Mot de passe incorrect.")
        resp.status_code = 401
        return resp
    throttle.success(ip)
    return _with_session(RedirectResponse("/reglages", status_code=303))


@router.post("/reglages/deconnexion")
def logout():
    resp = RedirectResponse("/reglages", status_code=303)
    resp.delete_cookie(web_auth.SESSION_COOKIE, path="/")
    return resp


@router.post("/reglages/mode")
async def settings_mode(request: Request):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    form = await _form(request)
    write = form.get("write_glpi") == "1"
    runtime_config.update(dry_run=not write, followup_private=True)
    logger.info("Écriture dans GLPI %s depuis les réglages.", "activée" if write else "désactivée")
    return _settings_page(ok="Écriture dans GLPI activée." if write else "Mode à blanc activé : rien n'est écrit dans GLPI.")


@router.post("/reglages/glpi")
async def settings_glpi(request: Request):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    form = await _form(request)
    try:
        glpi = _glpi_from_form(form, runtime_config.glpi_settings())
        message = test_glpi(glpi["url"], glpi["app_token"], glpi["user_token"])
    except Exception as exc:  # noqa: BLE001
        return _settings_page(error=f"Rien n'a été enregistré. {friendly_error(exc)}")
    runtime_config.update(glpi=glpi)
    return _settings_page(ok=f"GLPI enregistré. {message}")


@router.post("/reglages/ia")
async def settings_ai(request: Request):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    form = await _form(request)
    current = ai_settings.load_ai_settings()
    try:
        candidate = _ai_from_form(form, current)
    except ValueError as exc:
        return _settings_page(error=str(exc))
    try:
        candidate, report = test_ai(candidate)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Test de l'IA en échec : %s", exc)
        return _settings_page(error=f"Rien n'a été enregistré. {friendly_error(exc)}", ai_draft=candidate)
    if form.get("action") != "save":
        return _settings_page(ok=report, ai_draft=candidate)

    from glpi_connector.db import SessionLocal
    with SessionLocal() as db:
        new_sig = ai_settings.embedding_signature(candidate, ai_settings.build_ai(candidate)[0].dimension)
        reindex = ai_settings.current_signature(db) != new_sig
    ai_settings.save_ai_settings(candidate)
    logger.info("Réglage IA enregistré : %s", candidate.label())
    start_background_sync()
    suffix = (" Nouveau modèle de recherche : la documentation est réindexée, "
              "les tickets reprendront ensuite.") if reindex else ""
    return _settings_page(ok=f"Réglage enregistré. {report}{suffix}")


@router.post("/reglages/licence")
async def settings_licence(request: Request):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    text = (await _form(request)).get("licence", "")
    try:
        lic = licensing.verify_licence(text)
    except licensing.LicenceError as exc:
        return _settings_page(error=f"Licence refusée : {exc}")
    if not lic.usable():
        return _settings_page(error=f"Cette licence est expirée depuis le {lic.expires_on:%d/%m/%Y}.")
    runtime_config.update(licence=text.strip() + "\n")
    logger.info("Nouvelle licence importée : %s (%s, jusqu'au %s).", lic.licence_id, lic.formule, lic.expires_on)
    return _settings_page(ok=f"Licence importée : {lic.formule_label}, valable jusqu'au {lic.expires_on:%d/%m/%Y}.")


@router.post("/reglages/documentation")
def settings_resync(request: Request):
    if (blocked := _settings_guard(request)) is not None:
        return blocked
    started = start_background_sync()
    return _settings_page(ok="Synchronisation lancée." if started else "Une synchronisation est déjà en cours.")
