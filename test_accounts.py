from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from http.cookies import SimpleCookie
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from accounts import AccountError, Accounts, Stripe
import server


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = Accounts(Path(self.directory.name))

    def test_credentials_sessions_and_checkpoints(self):
        account, token = self.store.signup(' First@Example.com ', 'passphrase one', '127.0.0.1')
        second, _ = self.store.signup('second@example.com', 'passphrase two', '127.0.0.1')
        self.assertEqual(self.store.user(token)['email'], 'first@example.com')
        self.assertEqual(self.store.login('first@example.com', 'passphrase one', '127.0.0.1')[0]['id'], account['id'])
        self.store.save_checkpoint(account['id'], 'exercise', {'solution.py': 'pass'})
        self.assertEqual(self.store.checkpoint(account['id'], 'exercise'), {'files': {'solution.py': 'pass'}})
        self.assertIsNone(self.store.checkpoint(second['id'], 'exercise'))
        self.store.logout(token)
        self.assertIsNone(self.store.user(token))

    def test_wrong_credentials_throttled(self):
        for _ in range(5):
            with self.assertRaises(AccountError) as error:
                self.store.login('no@example.com', 'bad password', '127.0.0.1')
            self.assertEqual(error.exception.status, 401)
        with self.assertRaises(AccountError) as error:
            self.store.login('no@example.com', 'bad password', '127.0.0.1')
        self.assertEqual(error.exception.status, 429)

    def test_out_of_range_return_port_disables_billing(self):
        settings = {'LAB_STRIPE_SECRET_KEY': 'sk_test_fake', 'LAB_STRIPE_PRICE_ID': 'price_example',
                    'LAB_STRIPE_PRICE_LABEL': '$8/month', 'LAB_STRIPE_RETURN_ORIGIN': 'http://localhost:65536'}
        with patch.dict('os.environ', settings):
            self.assertIsNone(Stripe.configured())

    def test_stripe_verifies_customer_price_status_and_period(self):
        stripe = Stripe('sk_test_fake', 'price_example', '$8/month', 'http://127.0.0.1:8765')
        account, token = self.store.signup('payer@example.com', 'passphrase one', '127.0.0.1')
        session = {'id': 'cs_test_example', 'url': 'https://checkout.stripe.com/example',
                   'mode': 'subscription', 'livemode': False, 'client_reference_id': account['id'],
                   'customer': 'cus_example', 'subscription': 'sub_example',
                   'status': 'complete', 'payment_status': 'paid'}
        subscription = {'id': 'sub_example', 'livemode': False, 'status': 'active', 'customer': 'cus_example',
                        'items': {'data': [{'price': {'id': 'price_example'}, 'quantity': 1,
                                            'current_period_end': int(time.time()) + 600}]}}
        with patch.object(stripe, 'request', side_effect=[session, session, subscription]):
            self.assertEqual(self.store.checkout(account, stripe), session['url'])
            self.assertEqual(self.store.plan(self.store.user(token), stripe), 'pro')
        account = self.store.user(token)
        for changed in ({'customer': 'cus_other'}, {'status': 'canceled'}, {'livemode': True},
                        {'items': {'data': [{'price': {'id': 'price_other'}, 'quantity': 1,
                                             'current_period_end': int(time.time()) + 600}]}},
                        {'items': {'data': [{'price': {'id': 'price_example'}, 'quantity': 1,
                                             'current_period_end': int(time.time()) - 1}]}},
                        {'items': None}, {'items': {'data': [None]}}):
            with patch.object(stripe, 'request', return_value={**subscription, **changed}):
                self.assertEqual(self.store.plan(account, stripe), 'free')


class AccountHTTPTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(server, 'DATA', Path(directory)))
        self.stripe = self.enterContext(patch.object(Stripe, 'configured', return_value=None))
        self.http = self.enterContext(ThreadingHTTPServer(('127.0.0.1', 0), server.Handler))
        self.enterContext(patch.object(server.Handler, 'log_message'))
        worker = threading.Thread(target=self.http.serve_forever, kwargs={'poll_interval': 0.01})
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.http.shutdown)

    def request(self, method, path, payload=None, cookie='', headers=None):
        connection = HTTPConnection('127.0.0.1', self.http.server_port, timeout=3)
        fields = dict(headers or {})
        if cookie:
            fields['Cookie'] = cookie
        if payload is not None:
            fields['Content-Type'] = 'application/json'
        try:
            connection.request(method, path, json.dumps(payload) if payload is not None else None, fields)
            response = connection.getresponse()
            body = response.read()
            if response.getheader('Content-Type', '').startswith('application/json'):
                body = json.loads(body)
            return response.status, body, response.headers
        finally:
            connection.close()

    def signed_up(self, email):
        status, body, headers = self.request('POST', '/api/signup', {'email': email, 'password': 'test passphrase'})
        self.assertEqual(status, 201)
        self.assertEqual(body['user'], {'email': email, 'plan': 'free', 'canManageBilling': False})
        return self.session_cookie(headers)

    def session_cookie(self, headers):
        cookies = SimpleCookie(headers['Set-Cookie'])
        session, = cookies.values()
        self.assertTrue(session['httponly'])
        self.assertEqual(session['samesite'], 'Lax')
        return session.key + '=' + session.value

    def test_sessions_and_unconfigured_billing(self):
        self.assertEqual(self.request('GET', '/api/account')[:2],
                         (200, {'user': None, 'billingEnabled': False, 'priceLabel': None}))
        guest_checkout = self.request('POST', '/api/checkout', {})
        self.assertEqual(guest_checkout[0], 401)
        cookie = self.signed_up('test@example.com')
        self.assertEqual(self.request('POST', '/api/checkout', {}, cookie)[0], 503)
        self.assertEqual(self.request('POST', '/api/billing-portal', {}, cookie)[0], 503)
        self.assertEqual(self.request('POST', '/api/logout', {}, cookie)[0], 200)
        self.assertIsNone(self.request('GET', '/api/account', cookie=cookie)[1]['user'])
        status, result, headers = self.request('POST', '/api/login', {
            'email': 'test@example.com', 'password': 'test passphrase'})
        self.assertEqual(status, 200)
        self.assertEqual(result['user']['email'], 'test@example.com')
        self.assertNotEqual(self.session_cookie(headers), cookie)

    def test_verified_subscription_gates_account_owned_checkpoints(self):
        path = '/api/checkpoints/python-checkout'
        files = {'README.md': 'checkpoint'}
        self.assertEqual(self.request('GET', path)[0], 401)
        first = self.signed_up('first@example.com')
        second = self.signed_up('second@example.com')
        self.assertEqual(self.request('POST', path, {'files': files}, first)[0], 403)
        stripe = Stripe('sk_test_fake', 'price_example', '$8/month', 'http://localhost:8765')
        self.stripe.return_value = stripe
        with patch.object(stripe, 'request', side_effect=AccountError(502, 'Stripe billing is unavailable.')):
            self.assertEqual(self.request('GET', '/api/account', cookie=first)[0], 200)

        active = {'status': 'active', 'livemode': False, 'items': {'data': [
            {'price': {'id': 'price_example'}, 'quantity': 1, 'current_period_end': int(time.time()) + 600}]}}
        sessions = {}
        subscriptions = {}

        def stripe_response(path, fields=None, attempt=None):
            if path == '/checkout/sessions':
                index = str(len(sessions))
                session = {'id': 'cs_test_' + index, 'customer': 'cus_' + index, 'subscription': 'sub_' + index,
                           'status': 'complete', 'payment_status': 'paid', 'livemode': False,
                           'mode': 'subscription', 'client_reference_id': fields['client_reference_id'],
                           'url': 'https://checkout.stripe.com/example'}
                sessions[session['id']] = session
                subscriptions[session['subscription']] = dict(active, id=session['subscription'], customer=session['customer'])
                return session
            if path.startswith('/checkout/sessions/'):
                return sessions[path.rsplit('/', 1)[1]]
            if path.startswith('/subscriptions/'):
                return subscriptions[path.rsplit('/', 1)[1]]
            if path.startswith('/customers/'):
                return {'id': path.rsplit('/', 1)[1], 'livemode': False}
            return {'url': 'https://billing.stripe.com/example'}

        with patch.object(stripe, 'request', side_effect=stripe_response):
            self.assertEqual(self.request('POST', '/api/checkout', {}, first)[:2],
                             (200, {'url': 'https://checkout.stripe.com/example'}))
            with patch.object(stripe, 'request', side_effect=AccountError(502, 'Stripe billing is unavailable.')):
                account_status, account_state, _ = self.request('GET', '/api/account', cookie=first)
                self.assertEqual((account_status, account_state['user']['plan']), (200, 'free'))
            self.assertEqual(self.request('GET', '/api/account', cookie=first)[1]['user'],
                             {'email': 'first@example.com', 'plan': 'pro', 'canManageBilling': True})
            self.assertEqual(self.request('POST', '/api/billing-portal', {}, first)[:2],
                             (200, {'url': 'https://billing.stripe.com/example'}))
            self.assertEqual(self.request('POST', path, {'files': files}, first)[0], 200)
            self.assertEqual(self.request('POST', path, {'files': files, 'expectedEmail': 'second@example.com'}, first)[0], 409)
            self.assertEqual(self.request('GET', path, cookie=first)[:2], (200, {'checkpoint': {'files': files}}))
            self.assertEqual(self.request('GET', path, cookie=second)[0], 403)
            self.assertEqual(self.request('POST', '/api/checkout', {}, second)[0], 200)
            self.assertEqual(self.request('GET', path, cookie=second)[:2], (200, {'checkpoint': None}))

    def test_landing_workbench_and_legacy_deep_link(self):
        self.assertIn(b'id="hero-title"', self.request('GET', '/')[1])
        for path in ('/workbench', '/?exercise=python-checkout'):
            self.assertIn(b'id="account-link"', self.request('GET', path)[1])
        navigation = {'Sec-Fetch-Site': 'cross-site', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'document'}
        self.assertEqual(self.request('GET', '/?billing=success', headers=navigation)[0], 200)
        self.assertEqual(self.request('GET', '/api/account', headers=navigation)[0], 403)

    def test_media_ranges_and_content_types(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            web = Path(directory) / 'web'
            web.mkdir()
            (web / 'demo.mp4').write_bytes(b'0123456789')
            (web / 'demo.vtt').write_text('WEBVTT', encoding='utf-8')
            status, body, headers = self.request('GET', '/demo.mp4', headers={'Range': 'bytes=2-5'})
            self.assertEqual((status, body), (206, b'2345'))
            self.assertEqual(headers['Content-Type'], 'video/mp4')
            self.assertEqual(headers['Content-Range'], 'bytes 2-5/10')
            self.assertEqual(self.request('GET', '/demo.mp4', headers={'Range': 'bytes=-2'})[:2], (206, b'89'))
            self.assertEqual(self.request('GET', '/demo.mp4', headers={'Range': 'bytes=9-99'})[:2], (206, b'9'))
            status, _, headers = self.request('GET', '/demo.mp4', headers={'Range': 'bytes=10-'})
            self.assertEqual(status, 416)
            self.assertEqual(headers['Content-Range'], 'bytes */10')
            self.assertEqual(self.request('HEAD', '/demo.mp4')[:2], (200, b''))
            self.assertEqual(self.request('GET', '/demo.vtt')[2]['Content-Type'], 'text/vtt; charset=utf-8')


if __name__ == '__main__':
    unittest.main()
