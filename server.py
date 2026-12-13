"""HireCode: loopback-only, standard-library HTTP service."""
import argparse
import hashlib
from http.cookies import CookieError, SimpleCookie
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit, unquote

from accounts import AccountError, Accounts, SESSION_SECONDS, Stripe

ROOT = Path(__file__).resolve().parent
MAX_BODY = 2 * 1024 * 1024
MAX_FILES = 200
MAX_FILE = 256 * 1024
DATA = Path(os.environ.get('LAB_DATA_DIR', str(ROOT / '.lab-data'))).resolve()
ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,90}')
CHECKPOINT = re.compile(r'/api/checkpoints/([^/]+)')
SIGNED_IN_EXERCISES = {'python-transfers', 'typescript-search', 'java-delivery'}
DIFFICULTY = {
    'python-checkout': 'Easy',
    'python-directory': 'Medium',
    'python-inventory': 'Medium',
    'python-transfers': 'Hard',
    'typescript-logging': 'Medium',
    'typescript-queue': 'Easy',
    'typescript-search': 'Medium',
    'typescript-usage': 'Hard',
    'java-bookings': 'Easy',
    'java-delivery': 'Medium',
    'java-members': 'Hard',
    'java-tickets': 'Medium',
}
MIME_TYPES = {
    '.woff2': 'font/woff2',
    '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml',
    '.json': 'application/json; charset=utf-8', '.png': 'image/png',
    '.webp': 'image/webp', '.mp4': 'video/mp4', '.webm': 'video/webm',
    '.vtt': 'text/vtt; charset=utf-8',
}


class ImportIntegrityError(ValueError):
    def __init__(self):
        super().__init__('Imported exercise failed its content integrity check.')


def validate_files(files):
    if not isinstance(files, dict) or not files or len(files) > MAX_FILES:
        raise ValueError('Provide between 1 and 200 text files.')
    total = 0
    for path, value in files.items():
        if not isinstance(path, str) or not path or len(path) > 240 or '\\' in path:
            raise ValueError('File paths must be relative POSIX paths.')
        parts = path.split('/')
        if any(p in ('', '.', '..') or ':' in p or any(ord(c) < 32 for c in p) for p in parts):
            raise ValueError('Unsafe file path.')
        if PurePosixPath(path).is_absolute() or not isinstance(value, str) or '\x00' in value:
            raise ValueError('Only relative paths and text files are supported.')
        length = len(value.encode('utf-8'))
        if length > MAX_FILE:
            raise ValueError('A file exceeds 256 KiB.')
        total += length
    if total > MAX_BODY:
        raise ValueError('Files exceed 2 MiB.')
    return files


def normalize(payload):
    if not isinstance(payload, dict):
        raise ValueError('Expected a JSON object.')
    result = {}
    for key, default, limit in [('title', '', 200), ('language', 'Other', 60), ('summary', '', 2000), ('kind', 'Practice', 60), ('readme', '', 50000), ('entry', '', 240)]:
        value = payload.get(key, default)
        if not isinstance(value, str) or len(value) > limit:
            raise ValueError('Invalid ' + key)
        result[key] = value
    if not result['title'].strip():
        raise ValueError('A title is required.')
    if 'difficulty' in payload:
        difficulty = payload['difficulty']
        if difficulty not in ('Easy', 'Medium', 'Hard', 'Unranked'):
            raise ValueError('Invalid difficulty.')
        result['difficulty'] = difficulty
    result['files'] = validate_files(payload.get('files'))
    if not result['readme'].strip():
        result['readme'] = result['files'].get('README.md', '')
    if not result['readme'].strip() or len(result['readme']) > 50000:
        raise ValueError('Include a candidate README of up to 50,000 characters.')
    if not result['entry']:
        result['entry'] = next(iter(result['files']))
    if result['entry'] and result['entry'] not in result['files']:
        raise ValueError('Entry must name an included file.')
    steps = payload.get('steps', [])
    if not isinstance(steps, list) or len(steps) > 50:
        raise ValueError('Invalid walkthrough steps.')
    result['steps'] = []
    for step in steps:
        if not isinstance(step, dict) or any(not isinstance(step.get(k), str) or len(step[k]) > 12000 for k in ('title', 'body')):
            raise ValueError('Steps require title and body text.')
        result['steps'].append({k: step[k] for k in ('title', 'body')})
    return result


BUILD_DIRS = {'target', 'dist', 'build', '__pycache__', 'node_modules', '.git', '.venv', 'venv', '.pytest_cache'}


def iter_starter_files(starter):
    for path in sorted(starter.rglob('*')):
        if any(part in BUILD_DIRS for part in path.relative_to(starter).parts):
            continue
        if path.is_symlink():
            raise ValueError('Starter symlinks are not supported.')
        if path.is_file():
            yield path


def builtin_ids():
    directory = ROOT / 'exercises'
    return sorted(p.name for p in directory.iterdir() if p.is_dir() and ID.fullmatch(p.name) and (p / 'exercise.json').is_file()) if directory.exists() else []


def load_exercise(exercise_id):
    if not ID.fullmatch(exercise_id):
        raise FileNotFoundError('Unknown exercise.')
    if exercise_id.startswith('import-'):
        try:
            payload = json.loads((DATA / (exercise_id + '.json')).read_text(encoding='utf-8'))
            expected = 'import-' + hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            result = normalize(payload)
        except FileNotFoundError:
            raise
        except (ValueError, OSError, RecursionError) as error:
            raise ImportIntegrityError() from error
        if expected != exercise_id:
            raise ImportIntegrityError()
        result.setdefault('difficulty', 'Unranked')
        reason = 'Community exercises support editing and agent practice. Run their tests in your own environment.'
    else:
        exercise_id = exercise_id.lower()
        base = ROOT / 'exercises' / exercise_id
        payload = json.loads((base / 'exercise.json').read_text(encoding='utf-8'))
        starter = base / 'starter'
        files = {}
        for path in iter_starter_files(starter):
            files[path.relative_to(starter).as_posix()] = path.read_text(encoding='utf-8')
        payload['files'] = files
        payload.setdefault('readme', files.get('README.md', ''))
        result = normalize(payload)
        result['difficulty'] = DIFFICULTY.get(exercise_id, 'Unranked')
        from runner import unavailable_reason
        reason = unavailable_reason(exercise_id)
    return dict(result, id=exercise_id, runnable=not reason, runnerUnavailableReason=reason)


def save_import(payload):
    result = normalize(payload)
    raw = json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    exercise_id = 'import-' + hashlib.sha256(raw).hexdigest()
    DATA.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=DATA, prefix='.import-', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, DATA / (exercise_id + '.json'))
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return exercise_id


def candidate_context(files, question, active):
    terms = set(re.findall(r'[a-zA-Z_][a-zA-Z0-9_]{2,}', question.lower())) - {'the', 'what', 'where', 'how', 'this', 'that', 'and', 'for', 'with', 'can', 'you'}
    ranked = []
    for path, text in files.items():
        for line, content in enumerate(text.splitlines(), 1):
            score = sum(2 if term in path.lower() else 1 for term in terms if term in (path + ' ' + content).lower())
            if score:
                ranked.append((score, path, line, content))
    ranked.sort(key=lambda row: (-row[0], row[1], row[2]))
    if not ranked:
        preferred = [active] if active in files else list(files)[:1]
        ranked = [(0, path, line, content) for path in preferred for line, content in enumerate(files[path].splitlines()[:8], 1)]
    hits = ranked[:8]
    return hits


def ask_repo(question, files, active):
    hits = candidate_context(files, question, active)
    citations = [{'path': row[1], 'line': row[2]} for row in hits]
    local = 'Local repository search (no language model). These lines in your current working copy match your question:\n\n' + '\n'.join(f'{path}:{line} — {content.strip()[:220]}' for _, path, line, content in hits)
    local += '\n\nTrace callers and compare the README contract with the tests before choosing a change. This search does not infer program behavior or run code.'
    return {'answer': local, 'citations': citations}


def selected_provider():
    name = os.getenv('REPO_LAB_PROVIDER', '').strip().lower() or 'codex'
    if name == 'local':
        import local_provider
        return local_provider
    if name == 'codex':
        import agent_provider
        return agent_provider
    raise ValueError('Set REPO_LAB_PROVIDER to codex or local.')


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, cookie=None):
        raw = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if cookie is not None:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(raw)

    def guarded(self, landing_navigation=False):
        allowed = {f'localhost:{self.server.server_port}', f'127.0.0.1:{self.server.server_port}'}
        if self.headers.get('Host', '').lower() not in allowed:
            self.reply(403, {'error': 'Unrecognized Host.'})
            return False
        origin = self.headers.get('Origin')
        if origin and origin not in {'http://' + host for host in allowed}:
            self.reply(403, {'error': 'Cross-origin requests are not allowed.'})
            return False
        if self.headers.get('Sec-Fetch-Site') == 'cross-site' and not (
                landing_navigation and self.headers.get('Sec-Fetch-Mode') == 'navigate'
                and self.headers.get('Sec-Fetch-Dest') == 'document'):
            self.reply(403, {'error': 'Cross-site requests are not allowed.'})
            return False
        return True

    def cookie_name(self):
        return f'repo_lab_session_{self.server.server_port}'

    def session_token(self):
        try:
            cookie = SimpleCookie(self.headers.get('Cookie', '')).get(self.cookie_name())
        except CookieError:
            return ''
        return cookie.value if cookie else ''

    def session_cookie(self, token):
        age = SESSION_SECONDS if token else 0
        return f'{self.cookie_name()}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={age}'

    def account_state(self, store, account, stripe, token=''):
        user = None
        if account:
            plan = store.plan(account, stripe)
            if account['checkout_id']:
                account = store.user(token) or account
            user = {'email': account['email'], 'plan': plan, 'canManageBilling': bool(stripe and account['customer'])}
        return {'user': user, 'billingEnabled': stripe is not None, 'priceLabel': stripe.label if stripe else None}

    def require_account(self, store):
        account = store.user(self.session_token())
        if not account:
            raise AccountError(401, 'Log in to continue.')
        return account

    def account_post(self, path, payload):
        store = Accounts(DATA)
        stripe = Stripe.configured()
        token = self.session_token()
        if path == '/api/logout':
            store.logout(token)
            return self.reply(200, self.account_state(store, None, stripe), self.session_cookie(''))
        if path in ('/api/signup', '/api/login'):
            signup = path == '/api/signup'
            action = store.signup if signup else store.login
            account, new_token = action(payload.get('email'), payload.get('password'), self.client_address[0])
            store.logout(token)
            return self.reply(201 if signup else 200, self.account_state(store, account, stripe, new_token),
                              self.session_cookie(new_token))
        account = self.require_account(store)
        if not stripe:
            raise AccountError(503, 'Stripe billing is unavailable on this installation.')
        action = store.checkout if path == '/api/checkout' else store.billing_portal
        return self.reply(200, {'url': action(account, stripe)})

    def checkpoint(self, exercise_id, expected_email, payload=None):
        store = Accounts(DATA)
        account = self.require_account(store)
        if expected_email is not None and expected_email != account['email']:
            raise AccountError(409, 'The signed-in account changed. Refresh the workbench to continue.')
        if store.plan(account, Stripe.configured()) != 'pro':
            raise AccountError(403, 'An active Pro subscription is required for account checkpoints.')
        exercise = load_exercise(exercise_id)
        if payload is None:
            return self.reply(200, {'checkpoint': store.checkpoint(account['id'], exercise_id)})
        files = validate_files(payload.get('files'))
        if files.keys() - exercise['files'].keys():
            raise ValueError('Checkpoint files must belong to this exercise.')
        store.save_checkpoint(account['id'], exercise_id, files)
        return self.reply(200, {'saved': True})

    def serve_static(self, url):
        web = (ROOT / 'web').resolve()
        path = unquote(url.path)
        if path == '/':
            path = '/index.html' if 'exercise' in parse_qs(url.query) else '/landing.html'
        elif path in ('/workbench', '/workbench/'):
            path = '/index.html'
        elif path in ('/exercises', '/exercises/'):
            path = '/catalog.html'
        target = (web / path.lstrip('/')).resolve()
        if not target.is_relative_to(web):
            return self.reply(403, {'error': 'Unsafe path.'})
        if not target.is_file():
            raise FileNotFoundError
        mime = MIME_TYPES.get(target.suffix, 'application/octet-stream')
        with target.open('rb') as source:
            size = os.fstat(source.fileno()).st_size
            start, end = 0, size - 1
            code = 200
            video = mime.startswith('video/')
            requested_range = self.headers.get('Range') if video and self.command == 'GET' else None
            if requested_range is not None:
                match = re.fullmatch(r'bytes=([0-9]{0,20})-([0-9]{0,20})', requested_range)
                if match and match[1]:
                    start = int(match[1])
                    end = min(int(match[2]), end) if match[2] else end
                elif match and match[2]:
                    start = max(0, size - int(match[2]))
                else:
                    start = size
                code = 206 if start <= end else 416
            remaining = end - start + 1 if code != 416 else 0
            self.send_response(code)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(remaining))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
            if video:
                self.send_header('Accept-Ranges', 'bytes')
            if code == 206:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            elif code == 416:
                self.send_header('Content-Range', f'bytes */{size}')
            self.end_headers()
            if self.command == 'HEAD' or not remaining:
                return
            source.seek(start)
            while remaining > 0:
                chunk = source.read(min(remaining, 64 * 1024))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_HEAD(self):
        url = urlsplit(self.path)
        if self.guarded(landing_navigation=url.path.rstrip('/') in ('', '/exercises', '/workbench')):
            try:
                self.serve_static(url)
            except FileNotFoundError:
                self.reply(404, {'error': 'Not found.'})
            except (ValueError, UnicodeError) as error:
                self.reply(400, {'error': str(error)})

    def do_GET(self):
        try:
            url = urlsplit(self.path)
            path = url.path
            if not self.guarded(landing_navigation=path.rstrip('/') in ('', '/exercises', '/workbench')):
                return
            if path == '/api/account':
                store = Accounts(DATA)
                token = self.session_token()
                return self.reply(200, self.account_state(store, store.user(token), Stripe.configured(), token))
            checkpoint = CHECKPOINT.fullmatch(path)
            if checkpoint:
                expected_email = parse_qs(url.query).get('expectedEmail', [None])[0]
                return self.checkpoint(checkpoint[1], expected_email)
            if path == '/api/agent':
                return self.reply(200, selected_provider().provider_status())
            if path == '/api/exercises':
                imported = sorted(p.stem for p in DATA.glob('import-*.json')) if DATA.exists() else []
                exercises = []
                signed_in = bool(Accounts(DATA).user(self.session_token()))
                for exercise_id in builtin_ids() + imported:
                    try:
                        item = load_exercise(exercise_id)
                    except (ImportIntegrityError, FileNotFoundError):
                        if exercise_id.startswith('import-'):
                            continue
                        raise
                    metadata = {k: item[k] for k in ('id', 'title', 'language', 'summary', 'kind', 'difficulty')}
                    metadata['locked'] = exercise_id.lower() in SIGNED_IN_EXERCISES and not signed_in
                    exercises.append(metadata)
                return self.reply(200, {'exercises': exercises})
            if path.startswith('/api/exercises/'):
                exercise_id = path[len('/api/exercises/'):]
                if exercise_id.lower() in SIGNED_IN_EXERCISES:
                    self.require_account(Accounts(DATA))
                exercise = load_exercise(exercise_id)
                if parse_qs(url.query).get('mode') == ['guide']:
                    exercise.pop('steps', None)
                return self.reply(200, exercise)
            return self.serve_static(url)
        except (BrokenPipeError, ConnectionResetError):
            return
        except AccountError as error:
            self.reply(error.status, {'error': str(error)})
        except FileNotFoundError:
            self.reply(404, {'error': 'Not found.'})
        except (ValueError, UnicodeError) as error:
            self.reply(400, {'error': str(error)})

    def do_POST(self):
        if not self.guarded():
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length <= 0 or length > MAX_BODY:
                return self.reply(413, {'error': 'JSON body must be at most 2 MiB.'})
            if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
                return self.reply(415, {'error': 'Use application/json.'})
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError('Expected a JSON object.')
            path = urlsplit(self.path).path
            if path in ('/api/signup', '/api/login', '/api/logout', '/api/checkout', '/api/billing-portal'):
                return self.account_post(path, payload)
            checkpoint = CHECKPOINT.fullmatch(path)
            if checkpoint:
                return self.checkpoint(checkpoint[1], payload.get('expectedEmail'), payload)
            if path == '/api/agent/check':
                from agent_provider import ProviderError
                from local_provider import check_settings
                try:
                    return self.reply(200, check_settings(payload))
                except ProviderError as error:
                    return self.reply(200, {'connected': False, 'message': str(error)})
            if path == '/api/exercises':
                return self.reply(201, {'id': save_import(payload)})
            match = re.fullmatch(r'/api/exercises/([^/]+)/(test|ask|edit)', path)
            if not match:
                return self.reply(404, {'error': 'Not found.'})
            exercise_id, action = match.groups()
            if exercise_id.lower() in SIGNED_IN_EXERCISES:
                self.require_account(Accounts(DATA))
            exercise = load_exercise(exercise_id)
            exercise_id = exercise['id']
            if payload.get('guideOnly') is True:
                if action == 'edit':
                    raise ValueError('Guide mode supports coaching questions only.')
                if action == 'ask':
                    action = 'guide'
            files = validate_files(payload.get('files'))
            if action == 'test':
                if not exercise['runnable'] or exercise_id.startswith('import-'):
                    from runner import unavailable_reason
                    reason = 'Imported code is never executed on the host.' if exercise_id.startswith('import-') else unavailable_reason(exercise_id)
                    return self.reply(200, {'status': 'unavailable', 'output': reason})
                from runner import run_tests
                return self.reply(200, run_tests(exercise_id, files))
            question = payload.get('question', '')
            if not isinstance(question, str) or not question.strip() or len(question) > 8000:
                raise ValueError('Question must contain 1–8000 characters.')
            active = payload.get('activeFile', '')
            if not isinstance(active, str):
                raise ValueError('Invalid activeFile.')
            last_test = payload.get('lastTest')
            if last_test is not None:
                if (not isinstance(last_test, dict) or
                        last_test.get('status') not in ('passed', 'failed', 'unavailable') or
                        not isinstance(last_test.get('output'), str) or len(last_test['output']) > 6000 or
                        type(last_test.get('stale')) is not bool):
                    raise ValueError('Invalid recent test output.')
                last_test = {key: last_test[key] for key in ('status', 'output', 'stale')}
            from agent_provider import ProviderError
            from guide import sanitize
            try:
                if 'settings' in payload:
                    from local_provider import respond_with_settings
                    result = respond_with_settings(payload['settings'], action, question, files, active, last_test)
                    return self.reply(200, result)
                provider = selected_provider()
                connection = provider.provider_status()
                if connection['connected']:
                    return self.reply(200, provider.respond(action, question, files, active, last_test))
            except ProviderError as error:
                result = sanitize(None) if action == 'guide' else {'answer': str(error), 'citations': [], 'changes': []}
                return self.reply(200, result)
            if action == 'guide':
                return self.reply(200, sanitize(None))
            if action == 'edit':
                return self.reply(200, {'answer': connection['message'], 'citations': [], 'changes': []})
            self.reply(200, ask_repo(question, files, active))
        except AccountError as error:
            self.reply(error.status, {'error': str(error)})
        except FileNotFoundError:
            self.reply(404, {'error': 'Unknown exercise.'})
        except (ValueError, UnicodeError) as error:
            self.reply(400, {'error': str(error)})
        except Exception:
            self.reply(500, {'error': 'The request failed. Check the local service configuration.'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', choices=['127.0.0.1', 'localhost'], default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--run-trusted', action='store_true', help='Allow trusted bundled Python, TypeScript and Java test execution')
    args = parser.parse_args()
    try:
        selected_provider()
    except ValueError as error:
        parser.error(str(error))
    if args.run_trusted:
        os.environ['REPO_LAB_RUN_TRUSTED'] = '1'
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f'HireCode: http://127.0.0.1:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
