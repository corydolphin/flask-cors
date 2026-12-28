# -*- coding: utf-8 -*-
"""
    test
    ~~~~
    Flask-CORS is a simple extension to Flask allowing you to support cross
    origin resource sharing (CORS) using a simple decorator.

    :copyright: (c) 2016 by Cory Dolphin.
    :license: MIT, see LICENSE for more details.
"""

from ..base_test import FlaskCorsTestCase
from flask import Flask
import re
from flask_cors import *
from flask_cors.core import *

letters = 'abcdefghijklmnopqrstuvwxyz'  # string.letters is not PY3 compatible

class OriginsTestCase(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)

        @self.app.route('/')
        @cross_origin()
        def wildcard():
            return 'Welcome!'

        @self.app.route('/test_always_send')
        @cross_origin(always_send=True)
        def test_always_send():
            return 'Welcome!'

        @self.app.route('/test_always_send_no_wildcard')
        @cross_origin(always_send=True, send_wildcard=False)
        def test_always_send_no_wildcard():
            return 'Welcome!'

        @self.app.route('/test_send_wildcard_with_origin')
        @cross_origin(send_wildcard=True)
        def test_send_wildcard_with_origin():
            return 'Welcome!'

        @self.app.route('/test_list')
        @cross_origin(origins=["http://foo.com", "http://bar.com"])
        def test_list():
            return 'Welcome!'

        @self.app.route('/test_string')
        @cross_origin(origins="http://foo.com")
        def test_string():
            return 'Welcome!'

        @self.app.route('/test_set')
        @cross_origin(origins={"http://foo.com", "http://bar.com"})
        def test_set():
            return 'Welcome!'

        @self.app.route('/test_subdomain_regex')
        @cross_origin(origins=r"http?://\w*\.?example\.com:?\d*/?.*")
        def test_subdomain_regex():
            return ''

        @self.app.route('/test_compiled_subdomain_regex')
        @cross_origin(origins=re.compile(r"http?://\w*\.?example\.com:?\d*/?.*"))
        def test_compiled_subdomain_regex():
            return ''

        @self.app.route('/test_regex_list')
        @cross_origin(origins=[r".*.example.com", r".*.otherexample.com"])
        def test_regex_list():
            return ''

        @self.app.route('/test_regex_mixed_list')
        @cross_origin(origins=["http://example.com", r".*.otherexample.com"])
        def test_regex_mixed_list():
            return ''

        @self.app.route('/test_multiple_protocols')
        @cross_origin(origins="https?://example.com")
        def test_multiple_protocols():
            return ''

    def test_defaults_no_origin(self):
        ''' If there is no Origin header in the request, the
            Access-Control-Allow-Origin header should be '*' by default.
        '''
        for resp in self.iter_responses('/'):
            self.assertEqual(resp.headers.get(ACL_ORIGIN), '*')

    def test_defaults_with_origin(self):
        ''' If there is an Origin header in the request, the
            Access-Control-Allow-Origin header should be included.
        '''
        for resp in self.iter_responses('/', origin='http://example.com'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://example.com')

    def test_always_send_no_wildcard(self):
        '''
            If send_wildcard=False, but the there is '*' in the
            allowed origins, we should send it anyways.
        '''
        for resp in self.iter_responses('/'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), '*')

    def test_always_send_no_wildcard_origins(self):
        for resp in self.iter_responses('/'):
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers.get(ACL_ORIGIN), '*')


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
        for sub in letters:
            domain = "http://%s.example.com" % sub
            for resp in self.iter_responses('/test_compiled_subdomain_regex',
                                            headers={'origin': domain}):
                self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))

    def test_regex_list(self):
        for parent in 'example.com', 'otherexample.com':
            for sub in letters:
                domain = "http://{}.{}".format(sub, parent)
                for resp in self.iter_responses('/test_regex_list',
                                                headers={'origin': domain}):
                    self.assertEqual(domain, resp.headers.get(ACL_ORIGIN))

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

    def test_multiple_protocols(self):
        import logging
        logging.getLogger('flask_cors').level = logging.DEBUG
        resp = self.get('test_multiple_protocols', origin='https://example.com')
        self.assertEqual('https://example.com', resp.headers.get(ACL_ORIGIN))

    def test_regex_matches_whole_origin(self):
        '''
            Regression test for CVE-2026-160572: origin regular expressions
            must match the entire Origin header, not merely a prefix of it.
        '''
        for path, origin in (
            ('/test_multiple_protocols', 'https://example.com.evil.test'),
            ('/test_multiple_protocols', 'https://example.com:8443'),
            ('/test_regex_list', 'http://a.example.com.evil.test'),
            ('/test_regex_mixed_list', 'http://a.otherexample.com.evil.test'),
        ):
            for resp in self.iter_responses(path, origin=origin):
                self.assertIsNone(resp.headers.get(ACL_ORIGIN))

    def test_regex_fullmatch_with_credentials_and_alternation(self):
        '''
            Verify credentialed routes, alternations, pre-compiled regexes,
            and explicitly anchored regexes all enforce whole-origin matching.
        '''
        app = Flask(__name__)

        @app.route('/cred')
        @cross_origin(origins=r"https?://example\.com", supports_credentials=True)
        def cred():
            return 'secret'

        @app.route('/alt')
        @cross_origin(origins=r"https://a\.example\.com|https://b\.example\.com", supports_credentials=True)
        def alt():
            return 'alt'

        @app.route('/compiled')
        @cross_origin(origins=re.compile(r"https://sub\d+\.example\.com"), supports_credentials=True)
        def compiled():
            return 'compiled'

        @app.route('/anchored')
        @cross_origin(origins=r"^https://example\.com$")
        def anchored():
            return 'anchored'

        client = app.test_client()

        # Allowed exact matches still succeed.
        ok_cred = client.get('/cred', headers={'Origin': 'https://example.com'})
        self.assertEqual(ok_cred.headers.get(ACL_ORIGIN), 'https://example.com')
        self.assertEqual(ok_cred.headers.get(ACL_CREDENTIALS), 'true')

        for good_alt in ('https://a.example.com', 'https://b.example.com'):
            resp = client.get('/alt', headers={'Origin': good_alt})
            self.assertEqual(resp.headers.get(ACL_ORIGIN), good_alt)
            self.assertEqual(resp.headers.get(ACL_CREDENTIALS), 'true')

        ok_compiled = client.get('/compiled', headers={'Origin': 'https://sub42.example.com'})
        self.assertEqual(ok_compiled.headers.get(ACL_ORIGIN), 'https://sub42.example.com')

        ok_anchored = client.get('/anchored', headers={'Origin': 'https://example.com'})
        self.assertEqual(ok_anchored.headers.get(ACL_ORIGIN), 'https://example.com')

        # Look-alike suffix origins must be rejected with no CORS or credential headers.
        for path, evil_origin in (
            ('/cred', 'https://example.com.evil.test'),
            ('/alt', 'https://a.example.com.evil.test'),
            ('/alt', 'https://b.example.com.evil.test'),
            ('/compiled', 'https://sub42.example.com.evil.test'),
            ('/anchored', 'https://example.com.evil.test'),
        ):
            resp = client.get(path, headers={'Origin': evil_origin})
            self.assertIsNone(resp.headers.get(ACL_ORIGIN))
            self.assertIsNone(resp.headers.get(ACL_CREDENTIALS))


if __name__ == "__main__":
    unittest.main()
