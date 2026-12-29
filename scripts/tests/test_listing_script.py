"""Check the shared C/JS listing parser using source-only QtQml support."""
import json
from pathlib import Path
import unittest

from PySide6.QtWidgets import QApplication


class ListingScriptTests(unittest.TestCase):
    def javascript(self, macro, expression):
        # Run the actual shared JS expression without a site request.
        header = Path(__file__).resolve().parents[2] / 'native/market-fetch/listing_script.h'
        if not header.is_file():
            self.skipTest('Native source checks require a source checkout')
        try:
            from PySide6.QtQml import QJSEngine
        except ImportError:
            self.skipTest('The source-only JavaScript check needs QtQml')
        app = QApplication.instance() or QApplication([])
        script = header.read_text().split('#define ' + macro, 1)[1].split('#define', 1)[0]
        code = ''.join(json.loads(line.rstrip(' \\')) for line in script.splitlines()
                       if line.startswith('"'))
        self.app = app
        self.engine = engine = QJSEngine()
        function = engine.evaluate('(() => {' + code + 'return ' + expression + '})()')
        self.assertTrue(function.isCallable(), function.toString())
        return function

    def test_pagination_uses_two_consistent_prefixes_and_exact_final_length(self):
        function = self.javascript('LISTING_COUNT_SCRIPT',
            'steps=>{const job={};return steps.map(a=>offerCount(job,...a))}')
        def verify(steps, expected):
            result = function.call([self.engine.toScriptValue(steps)])
            self.assertFalse(result.isError(), result.toString())
            self.assertEqual(result.toVariant(), expected)
        # Badge, seller rows, Show more present, remaining, known row types.
        a = [320, 29, True, 290, True]
        b = [320, 309, True, 10, True]
        final = [320, 319, False, None, True]
        verify([a, b, final], [319, 319, 319])
        verify([[321, 188, True, 131, True], [321, 308, True, 11, True],
                [321, 319, False, None, True]], [319, 319, 319])
        verify([[319, 319, False, None, True]], [319])
        verify([[0, 0, False, None, True]], [0])
        for steps in ([final], [b, final], [b, b, final],
                      [a, b, [320, 318, False, None, True]],
                      [a, b, [320, 319, False, None, False]],
                      [a, b, [321, 319, False, None, True]],
                      [a, [320, 309, True, 11, True], final],
                      [a, b, [320, 309, True, None, True], final],
                      [a, b, [320, 309, True, 10, False], final]):
            with self.subTest(steps=steps):
                result = function.call([self.engine.toScriptValue(steps)])
                self.assertFalse(result.isError(), result.toString())
                self.assertIsNone(result.toVariant()[-1])

    def test_fractional_bundle_requires_the_displayed_whole_amount(self):
        function = self.javascript('LISTING_PRICE_SCRIPT', 'listingPrice')
        engine = self.engine
        for value, shown, quantity, basis, expected in (
                (None, '5.4', 7, 'item', 5.4), (5.43, '5.4', 7, 'item', 5.4),
                (5.6, '5.4', 7, 'item', None), (None, '5.4', 1, 'item', None),
                (None, '5.4', 7, 'set', None), (None, '5.4k', 7, 'item', None),
                (41.5, '42', 2, 'item', 42), (41.5, '41', 2, 'item', 41),
                (12000.4, '12,000', 5, 'item', 12000), (41.51, '41', 2, 'item', None),
                (41.5, '', 2, 'item', None), (41.5, '42', 1, 'item', None),
                (41.5, '42', 2, 'set', None), (41.5, '42', 2.5, 'item', None),
                (41.5, '4,2', 2, 'item', None), (41.5, '42x', 2, 'item', None),
                ('41.5', '42', 2, 'item', None), (42, '', 1, 'item', 42)):
            with self.subTest(value=value, shown=shown, quantity=quantity, basis=basis):
                args = [engine.toScriptValue(arg) for arg in (value, shown, quantity, basis)]
                result = function.call(args)
                self.assertFalse(result.isError(), result.toString())
                self.assertEqual(result.toVariant(), expected)
