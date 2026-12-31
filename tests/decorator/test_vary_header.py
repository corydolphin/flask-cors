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
from flask import Flask, Response

from flask_cors import *
from flask_cors.core import *


class VaryHeaderTestCase(FlaskCorsTestCase):
    def setUp(self):
        self.app = Flask(__name__)

        @self.app.route('/')
        @cross_origin()
        def wildcard():
            return 'Welcome!'

        @self.app.route('/test_consistent_origin')
        @cross_origin(origins='http://foo.com')
        def test_consistent():
            return 'Welcome!'

        @self.app.route('/test_vary')
        @cross_origin(origins=["http://foo.com", "http://bar.com"])
        def test_vary():
            return 'Welcome!'

        @self.app.route('/test_existing_vary_headers')
        @cross_origin(origins=["http://foo.com", "http://bar.com"])
        def test_existing_vary_headers():
            return Response('', status=200,
                            headers={'Vary': 'Accept-Encoding'})

        @self.app.route('/test_regex')
        @cross_origin(origins=r"https://.*\.foo\.com")
        def test_regex():
            return 'Welcome!'

        @self.app.route('/test_wildcard_credentials')
        @cross_origin(supports_credentials=True)
        def test_wildcard_credentials():
            return 'Welcome!'

        @self.app.route('/test_not_always_send')
        @cross_origin(origins='http://foo.com', always_send=False)
        def test_not_always_send():
            return 'Welcome!'

        @self.app.route('/test_vary_disabled')
        @cross_origin(origins=["http://foo.com", "http://bar.com"], vary_header=False)
        def test_vary_disabled():
            return 'Welcome!'

    def test_default(self):
        '''
            By default, allow all domains, which means the Vary:Origin header
            should be set.
        '''
        for resp in self.iter_responses('/', origin="http://foo.com"):
            self.assertTrue('Vary' in resp.headers)

    def test_consistent_origin(self):
        '''
            If the Access-Control-Allow-Origin header will change dynamically,
            the Vary:Origin header should be set.
        '''
        for resp in self.iter_responses('/test_consistent_origin', origin="http://foo.com"):
            self.assertFalse('Vary' in resp.headers)

    def test_varying_origin(self):
        ''' Resources that wish to enable themselves to be shared with
            multiple Origins but do not respond uniformly with "*" must
            in practice generate the Access-Control-Allow-Origin header
            dynamically in response to every request they wish to allow.

            As a consequence, authors of such resources should send a Vary:
            Origin HTTP header or provide other appropriate control directives
            to prevent caching of such responses, which may be inaccurate if
            re-used across-origins.
        '''
        example_origin = 'http://foo.com'
        for resp in self.iter_responses('/test_vary', origin=example_origin):
            self.assertHasACLOrigin(resp)
            self.assertEqual(resp.headers.get('Vary'), 'Origin')

    def test_consistent_origin_concat(self):
        '''
            If Flask-Cors adds a Vary header and there is already a Vary
            header set, the headers should be combined and comma-separated.
        '''

        resp = self.get('/test_existing_vary_headers', origin="http://foo.com")
        self.assertEqual(set(resp.headers.getlist('Vary')),
                         {'Origin', 'Accept-Encoding'})

    def test_origin_not_allowed(self):
        '''
            A response without CORS headers must not be reused by a cache for
            an allowed origin, so it needs the Vary:Origin header as well.
        '''
        for path in '/test_consistent_origin', '/test_vary', '/test_regex':
            for resp in self.iter_responses(path, origin="http://evil.com"):
                self.assertFalse(ACL_ORIGIN in resp.headers)
                self.assertEqual(resp.headers.getlist('Vary'), ['Origin'])

    def test_no_origin(self):
        '''
            If the CORS headers are only left out because the request has no
            Origin header, the Vary:Origin header should be set.
        '''
        for path in '/test_regex', '/test_wildcard_credentials', '/test_not_always_send':
            for resp in self.iter_responses(path):
                self.assertFalse(ACL_ORIGIN in resp.headers)
                self.assertEqual(resp.headers.getlist('Vary'), ['Origin'])

    def test_no_origin_static_header(self):
        '''
            If the same Access-Control-Allow-Origin header is sent with and
            without an Origin header, no Vary:Origin header is needed.
        '''
        for resp in self.iter_responses('/test_consistent_origin'):
            self.assertEqual(resp.headers.get(ACL_ORIGIN), 'http://foo.com')
            self.assertFalse('Vary' in resp.headers)

    def test_vary_header_disabled(self):
        for origin in None, "http://foo.com", "http://evil.com":
            for resp in self.iter_responses('/test_vary_disabled', origin=origin):
                self.assertFalse('Vary' in resp.headers)

    def test_not_allowed_origin_concat(self):
        resp = self.get('/test_existing_vary_headers', origin="http://evil.com")
        self.assertEqual(set(resp.headers.getlist('Vary')),
                         {'Origin', 'Accept-Encoding'})

if __name__ == "__main__":
    unittest.main()
