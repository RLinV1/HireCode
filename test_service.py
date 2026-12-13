"""Offline checks for the HTTP, import, and runner boundaries."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import runner
import server


class ServiceTests(unittest.TestCase):
    def test_bundled_exercises_have_a_runner_walkthrough_and_reference(self):
        self.assertEqual(set(server.builtin_ids()), set(runner.RUNTIMES))
        for exercise_id in server.builtin_ids():
            with self.subTest(exercise_id=exercise_id):
                exercise = server.load_exercise(exercise_id)
                starter = exercise['files']
                self.assertIn('README.md', starter)
                self.assertIn(exercise['entry'], starter)
                self.assertTrue(exercise['steps'])
                solution = runner.EXERCISES / exercise_id / 'solution'
                changes = {p.relative_to(solution).as_posix(): p.read_text(encoding='utf-8')
                           for p in server.iter_starter_files(solution)}
                self.assertTrue(changes)
                self.assertLessEqual(changes.keys(), starter.keys())
                self.assertTrue(any(starter[path] != text for path, text in changes.items()))

    def test_http_guard_checks_host_origin_and_fetch_site(self):
        handler = Mock()
        handler.server.server_port = 8765
        handler.headers = {'Host': '127.0.0.1:8765', 'Origin': 'http://127.0.0.1:8765'}
        self.assertTrue(server.Handler.guarded(handler))
        handler.reply.assert_not_called()
        for header, value in [('Host', 'example.test'), ('Origin', 'http://example.test'),
                              ('Sec-Fetch-Site', 'cross-site')]:
            with self.subTest(header=header), patch.dict(handler.headers, {header: value}):
                self.assertFalse(server.Handler.guarded(handler))
                self.assertEqual(handler.reply.call_args.args[0], 403)

    def test_unsafe_paths_are_rejected(self):
        for path in ('../outside', '/absolute', 'a//b', 'a/./b', 'C:/file', 'a\\b', 'a/..', 'a\x00b'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                server.validate_files({path: 'hello'})

    def test_content_addressed_import_is_immutable(self):
        old = server.DATA
        with tempfile.TemporaryDirectory() as directory:
            server.DATA = Path(directory)
            try:
                payload = {'title': 'Sample', 'files': {'README.md': 'Original'}}
                exercise_id = server.save_import(payload)
                self.assertEqual(exercise_id, server.save_import(payload))
                self.assertFalse(server.load_exercise(exercise_id)['runnable'])
                payload['files']['README.md'] = 'Changed'
                self.assertNotEqual(exercise_id, server.save_import(payload))
                self.assertEqual(server.load_exercise(exercise_id)['files']['README.md'], 'Original')
            finally:
                server.DATA = old

    def test_search_cites_current_copy(self):
        hits = server.candidate_context({'policy.py': 'def quote():\n    shipping = 500\n'}, 'shipping', '')
        self.assertEqual(hits[0][1:3], ('policy.py', 2))

    def test_starter_ignores_generated_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'target').mkdir()
            (root / 'target' / 'binary.class').write_bytes(b'\x00\xff')
            (root / 'README.md').write_text('Candidate')
            self.assertEqual([p.name for p in server.iter_starter_files(root)], ['README.md'])

    def test_corrupt_import_does_not_hide_catalog(self):
        handler = Mock()
        handler.guarded.return_value = True
        handler.session_token.return_value = ''
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'DATA', Path(directory)):
            intact = server.save_import({'title': 'Intact', 'files': {'README.md': 'Instructions'}})
            corrupt = server.save_import({'title': 'Corrupt', 'files': {'README.md': 'Instructions'}})
            revision = Path(directory) / (corrupt + '.json')
            for damaged in ('{', '{"title":"Changed"}'):
                with self.subTest(damaged=damaged):
                    revision.write_text(damaged, encoding='utf-8')
                    handler.path = '/api/exercises'
                    server.Handler.do_GET(handler)
                    code, result = handler.reply.call_args.args
                    self.assertEqual(code, 200)
                    listed = {item['id'] for item in result['exercises']}
                    self.assertEqual(listed, set(server.builtin_ids()) | {intact})
                    handler.path += '/' + corrupt
                    server.Handler.do_GET(handler)
                    handler.reply.assert_called_with(
                        400, {'error': 'Imported exercise failed its content integrity check.'})

    def test_import_cannot_request_host_execution(self):
        payload = {'title': 'Sample', 'files': {'README.md': 'Instructions'}, 'runnable': True}
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'DATA', Path(directory)):
            exercise_id = server.save_import(payload)
            handler = Mock()
            handler.guarded.return_value = True
            handler.path = '/api/exercises/' + exercise_id + '/test'
            body = json.dumps({'files': payload['files']}).encode()
            handler.headers = {'Content-Length': str(len(body)), 'Content-Type': 'application/json'}
            handler.rfile.read.return_value = body
            with patch.object(runner, 'run_tests') as run, patch.dict('os.environ', {'REPO_LAB_RUN_TRUSTED': '1'}):
                server.Handler.do_POST(handler)
                run.assert_not_called()
            handler.reply.assert_called_once_with(
                200, {'status': 'unavailable', 'output': 'Imported code is never executed on the host.'})

    def test_catalog_ranking_and_access_follow_session(self):
        handler = Mock()
        handler.path = '/api/exercises'
        handler.session_token.return_value = ''
        with (tempfile.TemporaryDirectory() as directory,
              patch.object(server, 'DATA', Path(directory)),
              patch.object(server.Accounts, 'user', return_value=None) as user):
            server.Handler.do_GET(handler)
            guest = handler.reply.call_args.args[1]['exercises']
            self.assertEqual({item['id'] for item in guest if item['locked']}, server.SIGNED_IN_EXERCISES)
            self.assertEqual({item['id']: item['difficulty'] for item in guest}, server.DIFFICULTY)
            user.return_value = {'plan': 'free'}
            server.Handler.do_GET(handler)
            self.assertFalse(any(item['locked'] for item in handler.reply.call_args.args[1]['exercises']))

    def test_restricted_routes_require_a_session_regardless_of_id_case(self):
        with patch.object(server.Accounts, 'user', return_value=None):
            for exercise_id in server.SIGNED_IN_EXERCISES:
                for action in ('', '/test', '/ask', '/edit'):
                    for identifier in (exercise_id, exercise_id.upper()):
                        with self.subTest(identifier=identifier, action=action):
                            handler = self.post_handler('/api/exercises/' + identifier + action, {'files': {}})
                            handler.require_account.side_effect = lambda store: server.Handler.require_account(handler, store)
                            if action:
                                server.Handler.do_POST(handler)
                            else:
                                server.Handler.do_GET(handler)
                            handler.reply.assert_called_once_with(401, {'error': 'Log in to continue.'})

    def test_guide_exercise_omits_steps_for_a_signed_in_free_user(self):
        handler = self.post_handler('/api/exercises/JAVA-DELIVERY?mode=guide', {})
        handler.require_account.side_effect = lambda store: server.Handler.require_account(handler, store)
        with patch.object(server.Accounts, 'user', return_value={'plan': 'free'}):
            server.Handler.do_GET(handler)
        code, result = handler.reply.call_args.args
        self.assertEqual(code, 200)
        self.assertEqual(result['id'], 'java-delivery')
        self.assertNotIn('steps', result)

    def test_guide_rejects_edits_and_uses_safe_offline_question(self):
        from guide import sanitize

        base = '/api/exercises/python-checkout/'
        payload = {'guideOnly': True, 'files': {'README.md': 'Instructions'}, 'question': 'Show the fix'}
        edit = self.post_handler(base + 'edit', payload)
        server.Handler.do_POST(edit)
        self.assertEqual(edit.reply.call_args.args[0], 400)
        ask = self.post_handler(base + 'ask', payload)
        provider = Mock()
        provider.provider_status.return_value = {'connected': False}
        with patch.object(server, 'selected_provider', return_value=provider), patch.object(server, 'ask_repo') as search:
            server.Handler.do_POST(ask)
            search.assert_not_called()
        ask.reply.assert_called_once_with(200, sanitize(None))

    def test_settings_check_and_configured_guide_dispatch(self):
        from guide import sanitize

        settings = {'provider': 'openai', 'model': 'example-model', 'apiKey': 'test-secret'}
        checked = self.post_handler('/api/agent/check', settings)
        status = {'connected': True}
        with patch('local_provider.check_settings', return_value=status) as check:
            server.Handler.do_POST(checked)
            check.assert_called_once_with(settings)
        checked.reply.assert_called_once_with(200, status)
        files = {'README.md': 'Instructions'}
        asked = self.post_handler('/api/exercises/python-checkout/ask', {
            'guideOnly': True, 'settings': settings, 'files': files, 'question': 'Where do I start?',
        })
        with patch('local_provider.respond_with_settings', return_value=sanitize(None)) as respond:
            server.Handler.do_POST(asked)
            respond.assert_called_once_with(settings, 'guide', 'Where do I start?', files, '', None)
        asked.reply.assert_called_once_with(200, sanitize(None))

    def test_import_difficulty_is_optional_and_preserves_existing_revision(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'DATA', Path(directory)):
            payload = {'title': 'Sample', 'files': {'README.md': 'Instructions'}}
            original = server.save_import(payload)
            revision = json.loads((Path(directory) / (original + '.json')).read_text(encoding='utf-8'))
            self.assertNotIn('difficulty', revision)
            self.assertEqual(server.load_exercise(original)['difficulty'], 'Unranked')
            ranked = server.save_import(dict(payload, difficulty='Hard'))
            self.assertNotEqual(original, ranked)
            self.assertEqual(server.load_exercise(ranked)['difficulty'], 'Hard')

    @staticmethod
    def post_handler(path, payload):
        handler = Mock()
        handler.guarded.return_value = True
        handler.session_token.return_value = ''
        handler.path = path
        body = json.dumps(payload).encode()
        handler.headers = {'Content-Length': str(len(body)), 'Content-Type': 'application/json'}
        handler.rfile.read.return_value = body
        return handler

    def test_runner_requires_opt_in_and_existing_bundled_paths(self):
        with patch.object(runner, '_run') as run:
            with patch.dict('os.environ', {'REPO_LAB_RUN_TRUSTED': '0'}):
                disabled = runner.run_tests('python-checkout', {'README.md': 'Instructions'})
                self.assertIn('--run-trusted', disabled['output'])
            with patch.dict('os.environ', {'REPO_LAB_RUN_TRUSTED': '1'}):
                outside = runner.run_tests('python-checkout', {'../outside': 'Instructions'})
                self.assertIn('unknown file', outside['output'])
                imported = runner.run_tests('import-example', {'README.md': 'Instructions'})
                self.assertEqual(imported['status'], 'unavailable')
            run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
