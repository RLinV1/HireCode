"""Local accounts, account-owned checkpoints, and Stripe subscription state."""

from contextlib import contextmanager
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


SESSION_SECONDS = 30 * 24 * 60 * 60
ATTEMPT_WINDOW = 300
BILLING_LOCK = threading.Lock()
EMAIL = re.compile(r'[A-Za-z0-9.!#$%&\'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+')


class AccountError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def credentials(email, password):
    email = email.strip().lower() if isinstance(email, str) else ''
    if len(email) > 254 or not EMAIL.fullmatch(email):
        raise AccountError(400, 'Enter a valid email address.')
    if not isinstance(password, str) or not 12 <= len(password) <= 256:
        raise AccountError(400, 'Use a password between 12 and 256 characters.')
    return email, password.encode('utf-8')


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password, salt, 600_000)


def token_hash(token):
    return hashlib.sha256(token.encode('ascii')).digest()


def stripe_id(value, prefix):
    return isinstance(value, str) and re.fullmatch(prefix + r'[a-zA-Z0-9_]{1,150}', value)


class Stripe:
    def __init__(self, secret, price, label, origin):
        self.secret = secret
        self.price = price
        self.label = label
        self.origin = origin
        self.live = secret.startswith('sk_live_')

    @classmethod
    def configured(cls):
        secret = os.getenv('LAB_STRIPE_SECRET_KEY', '').strip()
        price = os.getenv('LAB_STRIPE_PRICE_ID', '').strip()
        label = os.getenv('LAB_STRIPE_PRICE_LABEL', '').strip()
        origin = os.getenv('LAB_STRIPE_RETURN_ORIGIN', '').strip().rstrip('/')
        loopback = re.fullmatch(r'http://(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})', origin)
        if (not re.fullmatch(r'sk_(?:test|live)_[A-Za-z0-9_]+', secret)
                or not stripe_id(price, 'price_') or not 0 < len(label) <= 80
                or not loopback or int(loopback[1]) > 65535):
            return None
        return cls(secret, price, label, origin)

    def request(self, path, fields=None, attempt=None):
        headers = {'Authorization': 'Bearer ' + self.secret,
                   'Stripe-Version': '2025-03-31.basil'}
        if attempt:
            headers['Idempotency-Key'] = attempt
        body = urlencode(fields).encode() if fields is not None else None
        try:
            with urlopen(Request('https://api.stripe.com/v1' + path, body, headers), timeout=5) as response:
                payload = json.load(response)
            if not isinstance(payload, dict):
                raise ValueError('Expected a Stripe object.')
            return payload
        except (HTTPError, URLError, OSError, ValueError) as error:
            raise AccountError(502, 'Stripe billing is unavailable. Try again shortly.') from error

    def subscription_is_pro(self, subscription, customer, subscription_id):
        if (subscription.get('id') != subscription_id or subscription.get('customer') != customer
                or subscription.get('livemode') is not self.live or subscription.get('status') != 'active'):
            return False
        items = subscription.get('items')
        if not isinstance(items, dict) or items.get('has_more'):
            return False
        data = items.get('data')
        if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
            return False
        item = data[0]
        price = item.get('price')
        period_end = item.get('current_period_end')
        cancel_at = subscription.get('cancel_at')
        return (
            isinstance(price, dict) and price.get('id') == self.price and item.get('quantity') == 1
            and type(period_end) is int and period_end > time.time()
            and (cancel_at is None or type(cancel_at) is int and cancel_at > time.time())
            and subscription.get('pause_collection') is None
        )


class Accounts:
    def __init__(self, directory):
        self.directory = directory

    @contextmanager
    def database(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.directory / 'accounts.sqlite3')
        connection.row_factory = sqlite3.Row
        try:
            connection.execute('PRAGMA foreign_keys = ON')
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL,
                    salt BLOB NOT NULL, password BLOB NOT NULL,
                    customer TEXT UNIQUE, subscription TEXT UNIQUE,
                    checkout_id TEXT UNIQUE, checkout_attempt TEXT
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token BLOB PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
                    expires INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS checkpoints (
                    user_id TEXT NOT NULL REFERENCES users(id), exercise_id TEXT NOT NULL,
                    files TEXT NOT NULL, PRIMARY KEY (user_id, exercise_id)
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    scope TEXT NOT NULL, email TEXT NOT NULL, ip TEXT NOT NULL, attempted INTEGER NOT NULL
                );
            """)
            with connection:
                yield connection
        finally:
            connection.close()

    def limit_attempt(self, scope, email, ip):
        with self.database() as db:
            now = int(time.time())
            db.execute('DELETE FROM attempts WHERE attempted <= ?', (now - ATTEMPT_WINDOW,))
            by_ip = db.execute('SELECT count(*) FROM attempts WHERE scope = ? AND ip = ?', (scope, ip)).fetchone()[0]
            by_email = db.execute('SELECT count(*) FROM attempts WHERE scope = ? AND email = ?', (scope, email)).fetchone()[0]
            if by_ip >= 20 or by_email >= 5:
                raise AccountError(429, 'Too many attempts. Try again in a few minutes.')
            db.execute('INSERT INTO attempts VALUES (?, ?, ?, ?)', (scope, email, ip, now))

    def signup(self, email, password, ip):
        email, password = credentials(email, password)
        self.limit_attempt('signup', email, ip)
        salt = secrets.token_bytes(16)
        account_id = secrets.token_hex(16)
        encoded = password_hash(password, salt)
        with self.database() as db:
            result = db.execute('INSERT INTO users (id, email, salt, password) VALUES (?, ?, ?, ?) '
                                'ON CONFLICT(email) DO NOTHING', (account_id, email, salt, encoded))
            if result.rowcount != 1:
                raise AccountError(409, 'An account already exists for this email.')
            account = db.execute('SELECT * FROM users WHERE id = ?', (account_id,)).fetchone()
            return account, self.create_session(db, account_id)

    def login(self, email, password, ip):
        email, password = credentials(email, password)
        self.limit_attempt('login', email, ip)
        with self.database() as db:
            account = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
            actual = password_hash(password, account['salt'] if account else bytes(16))
            if not hmac.compare_digest(actual, account['password'] if account else bytes(32)) or not account:
                raise AccountError(401, 'Email or password is incorrect.')
            db.execute("DELETE FROM attempts WHERE scope = 'login' AND email = ? AND ip = ?", (email, ip))
            return account, self.create_session(db, account['id'])

    def create_session(self, db, account_id):
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        db.execute('DELETE FROM sessions WHERE expires <= ?', (now,))
        db.execute('INSERT INTO sessions VALUES (?, ?, ?)', (token_hash(token), account_id, now + SESSION_SECONDS))
        return token

    def user(self, token):
        if not re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
            return None
        with self.database() as db:
            return db.execute('SELECT users.* FROM users JOIN sessions ON users.id = sessions.user_id '
                              'WHERE token = ? AND expires > ?', (token_hash(token), int(time.time()))).fetchone()

    def logout(self, token):
        if re.fullmatch(r'[A-Za-z0-9_-]{43}', token):
            with self.database() as db:
                db.execute('DELETE FROM sessions WHERE token = ?', (token_hash(token),))

    def checkpoint(self, account_id, exercise_id):
        with self.database() as db:
            record = db.execute('SELECT files FROM checkpoints WHERE user_id = ? AND exercise_id = ?',
                                (account_id, exercise_id)).fetchone()
            return {'files': json.loads(record['files'])} if record else None

    def save_checkpoint(self, account_id, exercise_id, files):
        with self.database() as db:
            db.execute('INSERT INTO checkpoints VALUES (?, ?, ?) '
                       'ON CONFLICT(user_id, exercise_id) DO UPDATE SET files = excluded.files',
                       (account_id, exercise_id, json.dumps(files)))

    def refresh_checkout(self, account, stripe):
        session_id = account['checkout_id']
        if not stripe_id(session_id, 'cs_'):
            return None
        session = stripe.request('/checkout/sessions/' + session_id)
        customer = session.get('customer')
        subscription = session.get('subscription')
        if (session.get('id') != session_id or session.get('livemode') is not stripe.live
                or session.get('mode') != 'subscription' or session.get('client_reference_id') != account['id']
                or account['customer'] is not None and customer != account['customer']):
            raise AccountError(502, 'The Stripe checkout could not be verified.')
        if session.get('status') == 'complete' and session.get('payment_status') == 'paid':
            if not stripe_id(customer, 'cus_') or not stripe_id(subscription, 'sub_'):
                raise AccountError(502, 'The Stripe subscription could not be verified.')
            with self.database() as db:
                db.execute('UPDATE users SET customer = ?, subscription = ?, checkout_id = NULL, checkout_attempt = NULL '
                           'WHERE id = ? AND checkout_id = ?', (customer, subscription, account['id'], session_id))
        return session

    def plan(self, account, stripe):
        if not account or not stripe or not (account['checkout_id'] or account['subscription']):
            return 'free'
        with BILLING_LOCK:
            try:
                return self.refresh_plan(account, stripe)
            except AccountError:
                return 'free'

    def refresh_plan(self, account, stripe):
        self.refresh_checkout(account, stripe)
        with self.database() as db:
            current = db.execute('SELECT customer, subscription FROM users WHERE id = ?', (account['id'],)).fetchone()
        if current['subscription'] and current['customer']:
            result = stripe.request('/subscriptions/' + current['subscription'])
            if stripe.subscription_is_pro(result, current['customer'], current['subscription']):
                return 'pro'
        return 'free'

    def checkout(self, account, stripe):
        with BILLING_LOCK:
            with self.database() as db:
                account = db.execute('SELECT * FROM users WHERE id = ?', (account['id'],)).fetchone()
            existing = self.refresh_checkout(account, stripe)
            if existing and existing.get('status') == 'open':
                return billing_url(existing, 'checkout.stripe.com')
            if existing and existing.get('status') not in ('complete', 'expired'):
                raise AccountError(409, 'Finish the current checkout before starting another.')
            if existing and existing.get('status') == 'complete' and existing.get('payment_status') != 'paid':
                raise AccountError(409, 'Stripe has not finished processing your payment.')
            with self.database() as db:
                account = db.execute('SELECT * FROM users WHERE id = ?', (account['id'],)).fetchone()
            if account['subscription']:
                subscription = stripe.request('/subscriptions/' + account['subscription'])
                if (subscription.get('id') != account['subscription'] or subscription.get('customer') != account['customer']
                        or subscription.get('livemode') is not stripe.live):
                    raise AccountError(502, 'The Stripe subscription could not be verified.')
                if subscription.get('status') not in ('canceled', 'incomplete_expired'):
                    raise AccountError(409, 'Manage your existing subscription in Stripe.')
            attempt = (None if existing else account['checkout_attempt']) or secrets.token_hex(24)
            with self.database() as db:
                db.execute('UPDATE users SET checkout_id = NULL, checkout_attempt = ? WHERE id = ?', (attempt, account['id']))
            fields = {
                'mode': 'subscription', 'client_reference_id': account['id'],
                'line_items[0][price]': stripe.price, 'line_items[0][quantity]': '1',
                'payment_method_types[0]': 'card',
                'success_url': stripe.origin + '/?billing=success',
                'cancel_url': stripe.origin + '/?billing=cancel',
            }
            if account['customer']:
                fields['customer'] = account['customer']
            else:
                fields['customer_email'] = account['email']
            session = stripe.request('/checkout/sessions', fields, attempt)
            if not stripe_id(session.get('id'), 'cs_'):
                raise AccountError(502, 'The Stripe checkout could not be initialized.')
            with self.database() as db:
                db.execute('UPDATE users SET checkout_id = ? WHERE id = ?', (session['id'], account['id']))
            return billing_url(session, 'checkout.stripe.com')

    def billing_portal(self, account, stripe):
        with BILLING_LOCK:
            self.refresh_checkout(account, stripe)
            with self.database() as db:
                current = db.execute('SELECT customer FROM users WHERE id = ?', (account['id'],)).fetchone()
            if not stripe_id(current['customer'], 'cus_'):
                raise AccountError(409, 'Start a Stripe subscription to manage billing.')
            customer = stripe.request('/customers/' + current['customer'])
            if (customer.get('id') != current['customer'] or customer.get('livemode') is not stripe.live
                    or customer.get('deleted')):
                raise AccountError(502, 'The Stripe customer could not be verified.')
            portal = stripe.request('/billing_portal/sessions', {
                'customer': current['customer'], 'return_url': stripe.origin + '/?billing=return',
            })
            return billing_url(portal, 'billing.stripe.com')


def billing_url(response, host):
    url = response.get('url')
    if isinstance(url, str) and urlsplit(url).scheme == 'https' and urlsplit(url).netloc == host:
        return url
    raise AccountError(502, 'Stripe did not return a valid billing link.')
