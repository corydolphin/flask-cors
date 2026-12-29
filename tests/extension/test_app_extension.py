# -*- coding: utf-8 -*-
"""
    test
    ~~~~
    Flask-CORS is a simple extension to Flask allowing you to support cross
    origin resource sharing (CORS) using a simple decorator.

    :copyright: (c) 2016 by Cory Dolphin.
    :license: MIT, see LICENSE for more details.
"""

import re
from ..base_test import FlaskCorsTestCase
from flask import Flask, jsonify

from flask_cors import *
from flask_cors.core import *

letters = 'abcdefghijklmnopqrstuvwxyz'  # string.letters is not PY3 compatible

class AppExtensionRegexp(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app, resources={
            r'/test_list': {'origins': ["http://foo.com", "http://bar.com"]},
            r'/test_string': {'origins': 'http://foo.com'},
            r'/test_set': {
                'origins': {"http://foo.com", "http://bar.com"}
            },
            r'/test_subdomain_regex': {
                'origins': r"http?://\w*\.?example\.com:?\d*/?.*"
            },
            r'/test_regex_list': {
                'origins': [r".*.example.com", r".*.otherexample.com"]
            },
            r'/test_regex_mixed_list': {
                'origins': ["http://example.com", r".*.otherexample.com"]
            },
            r'/test_send_wildcard_with_origin' : {
                'send_wildcard':True
            },
            re.compile(r'/test_compiled_subdomain_\w*'): {
                'origins': re.compile(r"http://example\d+.com")
            },
            r'/test_defaults':{}
        })

        @self.app.route('/test_defaults')
        def wildcard():
            return 'Welcome!'

        @self.app.route('/test_send_wildcard_with_origin')
        def send_wildcard_with_origin():
            return 'Welcome!'

        @self.app.route('/test_list')
        def test_list():
            return 'Welcome!'

        @self.app.route('/test_string')
        def test_string():
            return 'Welcome!'

        @self.app.route('/test_set')
        def test_set():
            return 'Welcome!'

    def test_defaults_no_origin(self):
        ''' If there is no Origin header in the request,
            by default the '*' should be sent
        '''
        for resp in self.iter_responses('/test_defaults'):
            self.assertEqual(resp.headers.get(ACL_ORIGIN), '*')

    def test_defaults_with_origin(self):
        ''' If there is an Origin header in the request, the
            Access-Control-Allow-Origin header should be included.
        '''
        for resp in self.iter_responses('/test_defaults', origin='http://example.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://example.com')

    def test_send_wildcard_with_origin(self):
        ''' If there is an Origin header in the request, the
            Access-Control-Allow-Origin header should be included.
        '''
        for resp in self.iter_responses('/test_send_wildcard_with_origin', origin='http://example.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), '*')

    def test_list_serialized(self):
        ''' If there is an Origin header in the request, the
            Access-Control-Allow-Origin header should be echoed.
        '''
        resp = self.get('/test_list', origin='http://bar.com')
        self.assertEqual(resp.headers.get(ACL_ORIGIN),'http://bar.com')

    def test_string_serialized(self):
        ''' If there is an Origin header in the request,
            the Access-Control-Allow-Origin header should be echoed back.
        '''
        resp = self.get('/test_string', origin='http://foo.com')
        self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://foo.com')

    def test_set_serialized(self):
        ''' If there is an Origin header in the request,
            the Access-Control-Allow-Origin header should be echoed back.
        '''
        resp = self.get('/test_set', origin='http://bar.com')

        allowed = resp.headers.get(ACL_ORIGIN)
        # Order is not guaranteed
        self.assertEqual(allowed, 'http://bar.com')

    def test_not_matching_origins(self):
        for resp in self.iter_responses('/test_list',origin="http://bazz.com"):
            self.assertFalse(ACL_ORIGIN in resp.headers)

    def test_subdomain_regex(self):
        for sub in letters:
            domain = "http://%s.example.com" % sub
            for resp in self.iter_responses('/test_subdomain_regex',
                                            headers={'origin': domain}):
                self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))

    def test_compiled_subdomain_regex(self):
        for sub in [1, 100, 200]:
            domain = "http://example%s.com" % sub
            for resp in self.iter_responses('/test_compiled_subdomain_regex',
                                            headers={'origin': domain}):
                self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))
        for resp in self.iter_responses('/test_compiled_subdomain_regex',
                                        headers={'origin': "http://examplea.com"}):
            self.assertEqual(None, resp.headers.get(ACL_ORIGIN))

    def test_regex_list(self):
        for parent in 'example.com', 'otherexample.com':
            for sub in letters:
                domain = "http://{}.{}".format(sub, parent)
                for resp in self.iter_responses('/test_regex_list',
                                                headers={'origin': domain}):
                    self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))

    def test_regex_matches_whole_origin(self):
        '''
            Regression test for CVE-2026-160572: origin regular expressions
            must match the entire Origin header, not merely a prefix of it.
        '''
        for path, origin in (
            ('/test_regex_list', 'http://a.example.com.evil.test'),
            ('/test_regex_mixed_list', 'http://a.otherexample.com.evil.test'),
            ('/test_compiled_subdomain_regex', 'http://example1.com.evil.test'),
        ):
            for resp in self.iter_responses(path, origin=origin):
                self.assertIsNone(resp.headers.get(ACL_ORIGIN))

    def test_regex_mixed_list(self):
        '''
            Tests  the corner case occurs when the send_always setting is True
            and no Origin header in the request, it is not possible to match
            the regular expression(s) to determine the correct
            Access-Control-Allow-Origin header to be returned. Instead, the
            list of origins is serialized, and any strings which seem like
            regular expressions (e.g. are not a '*' and contain either '*'
            or '?') will be skipped.

            Thus, the list of returned Access-Control-Allow-Origin header
            is guaranteed to be 'null', the origin or "*", as per the w3
            http://www.w3.org/TR/cors/#access-control-allow-origin-response-header

        '''
        for sub in letters:
            domain = "http://%s.otherexample.com" % sub
            for resp in self.iter_responses('/test_regex_mixed_list',
                                            origin=domain):
                self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))

        self.assertEqual("http://example.com",
            self.get('/test_regex_mixed_list', origin='http://example.com').headers.get(ACL_ORIGIN))


class AppExtensionList(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app, resources=[r'/test_exposed', r'/test_other_exposed'],
             origins=['http://foo.com', 'http://bar.com'])

        @self.app.route('/test_unexposed')
        def unexposed():
            return 'Not exposed over CORS!'

        @self.app.route('/test_exposed')
        def exposed1():
            return 'Welcome!'

        @self.app.route('/test_other_exposed')
        def exposed2():
            return 'Welcome!'

    def test_exposed(self):
        for resp in self.iter_responses('/test_exposed', origin='http://foo.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN),'http://foo.com')

    def test_other_exposed(self):
        for resp in self.iter_responses('/test_other_exposed', origin='http://bar.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://bar.com')

    def test_unexposed(self):
        for resp in self.iter_responses('/test_unexposed', origin='http://foo.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(ACL_ORIGIN in resp.headers)


class AppExtensionString(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app, resources=r'/api/*',
             allow_headers='Content-Type',
             expose_headers='X-Total-Count',
             origins='http://bar.com')

        @self.app.route('/api/v1/foo')
        def exposed1():
            return jsonify(success=True)

        @self.app.route('/api/v1/bar')
        def exposed2():
            return jsonify(success=True)

        @self.app.route('/api/v1/special')
        @cross_origin(origins='http://foo.com')
        def overridden():
            return jsonify(special=True)

        @self.app.route('/')
        def index():
            return 'Welcome'

        @self.app.route('/foo.txt')
        def foo_txt():
            return 'Welcome'

    def test_exposed(self):
        for path in '/api/v1/foo', '/api/v1/bar':
            for resp in self.iter_responses(path, origin='http://bar.com'):
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://bar.com')
                self.assertEqual(resp.headers.get(ACL_EXPOSE_HEADERS),
                                 'X-Total-Count')
            for resp in self.iter_responses(path, origin='http://foo.com'):
                self.assertEqual(resp.status_code, 200)
                self.assertFalse(ACL_ORIGIN in resp.headers)
                self.assertFalse(ACL_EXPOSE_HEADERS in resp.headers)

    def test_unexposed(self):
        for resp in self.iter_responses('/', origin='http://bar.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(ACL_ORIGIN in resp.headers)
            self.assertFalse(ACL_EXPOSE_HEADERS in resp.headers)

    def test_override(self):
        for resp in self.iter_responses('/api/v1/special', origin='http://foo.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://foo.com')

            self.assertFalse(ACL_EXPOSE_HEADERS in resp.headers)

        for resp in self.iter_responses('/api/v1/special', origin='http://bar.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(ACL_ORIGIN in resp.headers)
            self.assertFalse(ACL_EXPOSE_HEADERS in resp.headers)


class AppExtensionError(FlaskCorsTestCase):
    def test_value_error(self):
        app = Flask(__name__)
        with self.assertRaises(ValueError):
            CORS(app, resources=5)


class AppExtensionDefault(FlaskCorsTestCase):
    def test_default(self):
        '''
            By default match all.
        '''

        self.app = Flask(__name__)
        CORS(self.app)

        @self.app.route('/')
        def index():
            return 'Welcome'

        for resp in self.iter_responses('/', origin='http://foo.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(ACL_ORIGIN in resp.headers)


class AppExtensionExampleApp(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app, resources={
            r'/api/*': {'origins': ['http://blah.com', 'http://foo.bar']}
        })

        @self.app.route('/')
        def index():
            return ''

        @self.app.route('/api/foo')
        def test_wildcard():
            return ''

        @self.app.route('/api/')
        def test_exact_match():
            return ''

    def test_index(self):
        '''
            If regex does not match, do not set CORS
        '''
        for resp in self.iter_responses('/', origin='http://foo.bar'):
            self.assertFalse(ACL_ORIGIN in resp.headers)

    def test_wildcard(self):
        '''
            Match anything matching the path /api/* with an origin
            of 'http://blah.com' or 'http://foo.bar'
        '''
        for origin in ['http://foo.bar', 'http://blah.com']:
            for resp in self.iter_responses('/api/foo', origin=origin):
                self.assertTrue(ACL_ORIGIN in resp.headers)
                self.assertEqual(origin, resp.headers.get(ACL_ORIGIN))

    def test_exact_match(self):
        '''
            Match anything matching the path /api/* with an origin
            of 'http://blah.com' or 'http://foo.bar'
        '''
        for origin in ['http://foo.bar', 'http://blah.com']:
            for resp in self.iter_responses('/api/', origin=origin):
                self.assertTrue(ACL_ORIGIN in resp.headers)
                self.assertEqual(origin, resp.headers.get(ACL_ORIGIN))


class AppExtensionCompiledRegexp(FlaskCorsTestCase):
    def test_compiled_regex(self):
        '''
            Ensure we do not error if the user specifies an bad regular
            expression.
        '''
        import re
        self.app = Flask(__name__)
        CORS(self.app, resources=re.compile('/api/.*'))

        @self.app.route('/')
        def index():
            return 'Welcome'

        @self.app.route('/api/v1')
        def example():
            return 'Welcome'

        for resp in self.iter_responses('/'):
            self.assertFalse(ACL_ORIGIN in resp.headers)

        for resp in self.iter_responses('/api/v1', origin='http://foo.com'):
            self.assertTrue(ACL_ORIGIN in resp.headers)


class AppExtensionBadRegexp(FlaskCorsTestCase):
    def test_value_error(self):
        '''
            Ensure we do not error if the user specifies an bad regular
            expression.
        '''

        self.app = Flask(__name__)
        CORS(self.app, resources="}")

        @self.app.route('/')
        def index():
            return 'Welcome'

        for resp in self.iter_responses('/'):
            self.assertEqual(resp.status_code, 200)


class AppExtensionPlusInPath(FlaskCorsTestCase):
    '''
        Regression test for CVE-2024-6844:
        Ensures that we correctly differentiate '+' from ' ' in URL paths.
    '''

    def setUp(self):
        self.app = Flask(__name__)
        CORS(self.app, resources={
            r'/service\+path': {'origins': ['http://foo.com']},
            r'/service path': {'origins': ['http://bar.com']},
        })

        @self.app.route('/service+path')
        def plus_path():
            return 'plus'

        @self.app.route('/service path')
        def space_path():
            return 'space'

        self.client = self.app.test_client()

    def test_plus_path_origin_allowed(self):
        '''
        Ensure that CORS matches + literally and allows the correct origin
        '''
        response = self.client.get('/service+path', headers={'Origin': 'http://foo.com'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get(ACL_ORIGIN), 'http://foo.com')

    def test_space_path_origin_allowed(self):
        '''
        Ensure that CORS treats /service path differently and allows correct origin
        '''
        response = self.client.get('/service%20path', headers={'Origin': 'http://bar.com'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get(ACL_ORIGIN), 'http://bar.com')

    def test_plus_path_rejects_other_origin(self):
        '''
        Origin not allowed for + path should be rejected
        '''
        response = self.client.get('/service+path', headers={'Origin': 'http://bar.com'})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.headers.get(ACL_ORIGIN))

    def test_space_path_rejects_other_origin(self):
        '''
        Origin not allowed for space path should be rejected
        '''
        response = self.client.get('/service%20path', headers={'Origin': 'http://foo.com'})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.headers.get(ACL_ORIGIN))


class AppExtensionOriginFullmatch(FlaskCorsTestCase):
    '''
        Regression test for CVE-2026-160572:
        Ensures origin regular expressions match the entire Origin header
        while resource path regexes continue to allow prefix matching.
    '''

    def setUp(self):
        self.app = Flask(__name__)
        CORS(
            self.app,
            resources={
                r'/api/*': {
                    'origins': [
                        r'https?://example\.com',
                        r'https://.*\.example\.com',
                        r'http://localhost:\d+',
                    ],
                    'supports_credentials': True,
                },
                r'/glob-like': {
                    'origins': 'http://localhost:*',
                    'supports_credentials': True,
                },
            },
        )

        @self.app.route('/api/v1/secret')
        def secret():
            return 'secret'

        @self.app.route('/glob-like')
        def glob_like():
            return 'glob'

        self.client = self.app.test_client()

    def test_exact_matching_origins_allowed(self):
        for origin in (
            'https://example.com',
            'http://example.com',
            'https://app.example.com',
            'http://localhost:5000',
        ):
            response = self.client.get('/api/v1/secret', headers={'Origin': origin})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers.get(ACL_ORIGIN), origin)
            self.assertEqual(response.headers.get(ACL_CREDENTIALS), 'true')

    def test_lookalike_prefix_origins_rejected(self):
        for origin in (
            'https://example.com.evil.test',
            'https://app.example.com.evil.test',
            'http://localhost:5000.evil.test',
            'https://example.com:8443',
        ):
            response = self.client.get('/api/v1/secret', headers={'Origin': origin})
            self.assertEqual(response.status_code, 200)
            self.assertIsNone(response.headers.get(ACL_ORIGIN))
            self.assertIsNone(response.headers.get(ACL_CREDENTIALS))

    def test_glob_like_pattern_does_not_accept_lookalike(self):
        for origin in ('http://localhost.evil.com', 'http://localhost:5000'):
            response = self.client.get('/glob-like', headers={'Origin': origin})
            self.assertEqual(response.status_code, 200)
            self.assertIsNone(response.headers.get(ACL_ORIGIN))
            self.assertIsNone(response.headers.get(ACL_CREDENTIALS))


class AppExtensionMixedResourceRegexSorting(FlaskCorsTestCase):
    '''
        Ensures a broad compiled regex resource pattern cannot shadow a more
        specific string regex resource pattern.
    '''

    def setUp(self):
        self.app = Flask(__name__)
        CORS(
            self.app,
            resources={
                re.compile(r'/.*'): {'origins': '*'},
                r'/api/v1/admin/*': {'origins': 'https://admin.example.com'},
            },
        )

        @self.app.route('/api/v1/admin/users')
        def admin_users():
            return 'admin'

        @self.app.route('/public')
        def public():
            return 'public'

        self.client = self.app.test_client()

    def test_specific_string_regex_beats_broad_compiled_regex(self):
        evil_resp = self.client.get('/api/v1/admin/users', headers={'Origin': 'https://evil.test'})
        self.assertIsNone(evil_resp.headers.get(ACL_ORIGIN))

        admin_resp = self.client.get('/api/v1/admin/users', headers={'Origin': 'https://admin.example.com'})
        self.assertEqual(admin_resp.headers.get(ACL_ORIGIN), 'https://admin.example.com')

        public_resp = self.client.get('/public', headers={'Origin': 'https://evil.test'})
        self.assertEqual(public_resp.headers.get(ACL_ORIGIN), 'https://evil.test')


class AppExtensionNoDoubleDecoding(FlaskCorsTestCase):
    '''
        Werkzeug already percent-decodes request.path once; flask-cors must
        not unquote it a second time and mismatch Flask's routing.
    '''

    def setUp(self):
        self.app = Flask(__name__)
        CORS(
            self.app,
            resources={
                r'/api/public/*': {'origins': '*'},
            },
        )

        @self.app.route('/api/<section>/<path:rest>')
        def handler(section, rest):
            return f'{section}:{rest}'

        self.client = self.app.test_client()

    def test_double_encoded_path_does_not_match_public_policy(self):
        # Single-encoded /api/%70ublic/ok decodes once to /api/public/ok in both Flask and Flask-CORS.
        resp_single = self.client.get('/api/%70ublic/ok', headers={'Origin': 'https://evil.test'})
        self.assertEqual(resp_single.status_code, 200)
        self.assertEqual(resp_single.get_data(as_text=True), 'public:ok')
        self.assertEqual(resp_single.headers.get(ACL_ORIGIN), 'https://evil.test')

        # Double-encoded /api/%2570ublic/secret decodes once in Flask to section='%70ublic',
        # so it must NOT match /api/public/* in Flask-CORS.
        resp_double = self.client.get('/api/%2570ublic/secret', headers={'Origin': 'https://evil.test'})
        self.assertEqual(resp_double.status_code, 200)
        self.assertEqual(resp_double.get_data(as_text=True), '%70ublic:secret')
        self.assertIsNone(resp_double.headers.get(ACL_ORIGIN))


class AppExtensionDotSegmentNormalization(FlaskCorsTestCase):
    '''
        Regression test completing CVE-2020-25032:
        Both forward dot-segment traversal (e.g. static files) and reverse
        traversal (e.g. <path:...> routes) must fail closed when raw and
        normalized paths match different CORS resource rules.
    '''

    def test_encoded_dot_segments_cannot_read_private_static_file_with_cors(self):
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            os.makedirs(os.path.join(tmpdir, 'public'))
            os.makedirs(os.path.join(tmpdir, 'private'))
            with open(os.path.join(tmpdir, 'public', 'ok.txt'), 'w', encoding='utf-8') as f:
                f.write('PUBLIC')
            with open(os.path.join(tmpdir, 'private', 'secret.txt'), 'w', encoding='utf-8') as f:
                f.write('TOPSECRET')

            app = Flask(__name__, static_folder=tmpdir, static_url_path='/files')
            CORS(
                app,
                resources={
                    r'/files/public/*': {'origins': 'https://evil.test', 'supports_credentials': True},
                },
            )
            client = app.test_client()

            # Legitimate public file still gets CORS headers.
            ok_resp = client.get('/files/public/ok.txt', headers={'Origin': 'https://evil.test'})
            self.assertEqual(ok_resp.status_code, 200)
            self.assertEqual(ok_resp.headers.get(ACL_ORIGIN), 'https://evil.test')
            self.assertEqual(ok_resp.headers.get(ACL_CREDENTIALS), 'true')

            # Traversal via literal or percent-encoded dot segments resolves to
            # /files/private/secret.txt and must NOT receive /files/public/* CORS headers.
            for traversal_path in (
                '/files/public/../private/secret.txt',
                '/files/public/%2e%2e/private/secret.txt',
                '/files/public/%2E%2E/private/secret.txt',
                '/files/public/./../private/secret.txt',
                '//files/public/%2e%2e/private/secret.txt',
            ):
                resp = client.get(traversal_path, headers={'Origin': 'https://evil.test'})
                self.assertIsNone(resp.headers.get(ACL_ORIGIN), f'unexpected ACAO for {traversal_path}')
                self.assertIsNone(resp.headers.get(ACL_CREDENTIALS), f'unexpected ACAC for {traversal_path}')

                preflight = client.options(
                    traversal_path,
                    headers={
                        'Origin': 'https://evil.test',
                        'Access-Control-Request-Method': 'GET',
                    },
                )
                self.assertIsNone(preflight.headers.get(ACL_ORIGIN), f'unexpected preflight ACAO for {traversal_path}')
                self.assertIsNone(preflight.headers.get(ACL_CREDENTIALS), f'unexpected preflight ACAC for {traversal_path}')

    def test_reverse_traversal_on_private_path_route_fails_closed(self):
        app = Flask(__name__)
        CORS(
            app,
            resources={
                r'/api/public/*': {'origins': 'https://evil.test', 'supports_credentials': True},
                r'/api/private/*': {'origins': 'https://trusted.example'},
            },
        )

        @app.route('/api/private/<path:sub>')
        def private_handler(sub):
            return f'private:{sub}'

        @app.route('/api/public/<path:sub>')
        def public_handler(sub):
            return f'public:{sub}'

        client = app.test_client()

        # Flask routes /api/private/%2e%2e/public/anything to private_handler,
        # while the normalized path is /api/public/anything. Because raw and
        # normalized paths resolve to different CORS rules, CORS must fail closed.
        resp = client.get('/api/private/%2e%2e/public/anything', headers={'Origin': 'https://evil.test'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_data(as_text=True), 'private:../public/anything')
        self.assertIsNone(resp.headers.get(ACL_ORIGIN))
        self.assertIsNone(resp.headers.get(ACL_CREDENTIALS))

    def test_normalize_path_edge_cases(self):
        from flask_cors.extension import _normalize_path

        self.assertEqual(_normalize_path(''), '')
        self.assertEqual(_normalize_path('/'), '/')
        self.assertEqual(_normalize_path('//'), '/')
        self.assertEqual(_normalize_path('/api/'), '/api/')
        self.assertEqual(_normalize_path('/api/./'), '/api/')
        self.assertEqual(_normalize_path('/api/..'), '/')
        self.assertEqual(_normalize_path('/api/../'), '/')
        self.assertEqual(_normalize_path('/files/public/../private/secret.txt'), '/files/private/secret.txt')
        self.assertEqual(_normalize_path('//files/public/../private/secret.txt'), '/files/private/secret.txt')
        self.assertEqual(_normalize_path('/files/public/../private/'), '/files/private/')


class AppExtensionWildcardCredentialsWarning(FlaskCorsTestCase):
    '''
        Log a warning when a resolved resource combines wildcard origins with
        supports_credentials=True, without false positives when every resource
        specifies explicit origins.
    '''

    def test_warns_for_default_wildcard_with_credentials(self):
        app = Flask(__name__)
        with self.assertLogs('flask_cors.extension', level='WARNING') as cm:
            CORS(app, supports_credentials=True)
        self.assertTrue(any('supports_credentials=True' in msg for msg in cm.output))

    def test_no_warning_when_per_resource_origins_are_explicit(self):
        import logging

        records = []

        class _Capture(logging.Handler):
            def emit(self, record):
                records.append(record)

        logger = logging.getLogger('flask_cors.extension')
        handler = _Capture(level=logging.WARNING)
        logger.addHandler(handler)
        try:
            CORS(
                Flask(__name__),
                supports_credentials=True,
                resources={r'/api/*': {'origins': ['https://example.com']}},
            )
        finally:
            logger.removeHandler(handler)
        self.assertEqual(records, [])


if __name__ == "__main__":
    unittest.main()
