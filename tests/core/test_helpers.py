# -*- coding: utf-8 -*-
"""
    Tests for helper and utility methods
    TODO: move integration tests (e.g. all that test a full request cycle)
    into smaller, broken-up unit tests to simplify testing.
    ~~~~
    Flask-CORS is a simple extension to Flask allowing you to support cross
    origin resource sharing (CORS) using a simple decorator.

    :copyright: (c) 2016 by Cory Dolphin.
    :license: MIT, see LICENSE for more details.
"""

import unittest

from flask_cors.core import *


class InternalsTestCase(unittest.TestCase):
    def test_try_match_pattern(self):
        # Literal comparisons: caseSensitive controls casefolding.
        self.assertFalse(try_match_pattern('www.com/foo', 'www.com/fo', caseSensitive=True))
        self.assertTrue(try_match_pattern('www.com', 'WwW.CoM', caseSensitive=False))
        # Resolved (compiled) regex patterns: case-sensitivity is baked in.
        self.assertTrue(try_match_pattern('www.com/foo', re.compile('www.com/fo*')))
        self.assertTrue(try_match_pattern('/foo', re.compile('/fo*')))
        self.assertFalse(try_match_pattern('/foo', re.compile('/Fo*')))
        # Default (fullmatch=False) allows prefix matching (needed for resource paths).
        self.assertTrue(try_match_pattern('/api/v1/users', re.compile(r'/api/*')))
        # fullmatch=True requires the regex to match the entire value (used for origins).
        origin_re = re.compile(r'https?://example\.com', re.IGNORECASE)
        self.assertTrue(try_match_pattern('https://example.com', origin_re, fullmatch=True))
        self.assertTrue(try_match_pattern('HTTPS://EXAMPLE.COM', origin_re, fullmatch=True))
        self.assertFalse(try_match_pattern('https://example.com.evil.test', origin_re, fullmatch=True))
        self.assertFalse(try_match_pattern('https://example.com\n', origin_re, fullmatch=True))
        # Alternations must anchor every branch under fullmatch.
        alt_re = re.compile(r'https://a\.example\.com|https://b\.example\.com', re.IGNORECASE)
        self.assertTrue(try_match_any_pattern('https://a.example.com', [alt_re], fullmatch=True))
        self.assertTrue(try_match_any_pattern('https://b.example.com', [alt_re], fullmatch=True))
        self.assertFalse(try_match_any_pattern('https://a.example.com.evil.test', [alt_re], fullmatch=True))
        self.assertFalse(try_match_any_pattern('https://b.example.com.evil.test', [alt_re], fullmatch=True))

    def test_flexible_str_str(self):
        self.assertEqual(flexible_str('Bar, Foo, Qux'), 'Bar, Foo, Qux')

    def test_flexible_str_set(self):
        self.assertEqual(flexible_str({'Foo', 'Bar', 'Qux'}),
                          'Bar, Foo, Qux')

    def test_serialize_options(self):
        try:
            serialize_options({
                'origins': r'*',
                'allow_headers': True,
                'supports_credentials': True,
                'send_wildcard': True
            })
            self.assertFalse(True, "A Value Error should have been raised.")
        except ValueError:
            pass

    def test_get_allow_headers_empty(self):
        options = serialize_options({'allow_headers': r'*'})

        self.assertEqual(get_allow_headers(options, ''), None)
        self.assertEqual(get_allow_headers(options, None), None)

    def test_get_allow_headers_matching(self):
        options = serialize_options({'allow_headers': r'*'})

        self.assertEqual(get_allow_headers(options, 'X-FOO'), 'X-FOO')
        self.assertEqual(
            get_allow_headers(options, 'X-Foo, X-Bar'),
            'X-Bar, X-Foo'
        )

    def test_get_allow_headers_matching_none(self):
        options = serialize_options({'allow_headers': r'X-FLASK-.*'})

        self.assertEqual(get_allow_headers(options, 'X-FLASK-CORS'),
                          'X-FLASK-CORS')
        self.assertEqual(
            get_allow_headers(options, 'X-NOT-FLASK-CORS'),
            ''
        )

    def test_parse_resources_sorted(self):
        resources = parse_resources({
            '/foo': {'origins': 'http://foo.com'},
            re.compile(r'/.*'): {
                'origins': 'http://some-domain.com'
            },
            re.compile(r'/api/v1/.*'): {
                'origins': 'http://specific-domain.com'
            }
        })

        self.assertEqual(
            [r[0] for r in resources],
            ['/foo', re.compile(r'/api/v1/.*'), re.compile(r'/.*')]
        )

    def test_parse_resources_mixed_compiled_and_string_regexes(self):
        resources = parse_resources({
            re.compile(r'/.*'): {'origins': '*'},
            r'/api/v1/admin/*': {'origins': 'https://admin.example.com'},
            re.compile(r'/api/.*'): {'origins': 'https://api.example.com'},
            '/api/v1/admin/exact': {'origins': 'https://exact.example.com'},
        })

        self.assertEqual(
            [get_regexp_pattern(r[0]) for r in resources],
            ['/api/v1/admin/exact', r'/api/v1/admin/*', r'/api/.*', r'/.*'],
        )

    def test_probably_regex(self):
        self.assertTrue(probably_regex("http://*.example.com"))
        self.assertTrue(probably_regex("*"))
        self.assertFalse(probably_regex("http://example.com"))
        self.assertTrue(probably_regex(r"http://[\w].example.com"))
        self.assertTrue(probably_regex(r"http://\w+.example.com"))
        self.assertTrue(probably_regex("https?://example.com"))
