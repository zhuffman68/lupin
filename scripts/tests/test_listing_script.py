"""Check the shared C/JS price parser using source-only QtQml support."""
import json
from pathlib import Path
import unittest

from PySide6.QtWidgets import QApplication


class ListingScriptTests(unittest.TestCase):
    def test_fractional_bundle_requires_the_displayed_whole_amount(self):
        # Run the actual shared JS expression without a site request.
        header = Path(__file__).resolve().parents[2] / 'native/market-fetch/listing_script.h'
        if not header.is_file():
            self.skipTest('Native source checks require a source checkout')
        try:
            from PySide6.QtQml import QJSEngine
        except ImportError:
            self.skipTest('The source-only JavaScript check needs QtQml')
        app = QApplication.instance() or QApplication([])
        script = header.read_text().split('#define LISTING_PRICE_SCRIPT', 1)[1].split('#define', 1)[0]
        code = ''.join(json.loads(line.rstrip(' \\')) for line in script.splitlines()
                       if line.startswith('"'))
        engine = QJSEngine()
        function = engine.evaluate('(() => {' + code + 'return listingPrice})()')
        self.assertTrue(function.isCallable(), function.toString())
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
