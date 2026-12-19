import re
import unittest
from src.paths import APP_ROOT
from ui.navigation import LINKS, with_navigation

class GlobalNavigation(unittest.TestCase):
    def test_all_pages(self):
        for route,_ in LINKS:
            filename='index' if route=='/' else 'composition' if route in ('/materials','/decals','/meshes','/components','/specimens') else route[1:]
            page=with_navigation((APP_ROOT/'ui'/f'{filename}.html').read_text(),route)
            self.assertEqual(page.count('id="global-navigation"'),1)
            nav=re.search(r'<body[^>]*>\s*(<nav id="global-navigation".*?</nav>)',page,re.S)
            self.assertIsNotNone(nav,route)
            self.assertIn('position:sticky;top:0',nav[1])
            self.assertIn('<hr>',nav[1])
            self.assertEqual(nav[1].count('aria-current="page"'),1)
            self.assertIn(f'href="{route}" aria-current="page"',nav[1])
            for url,_ in LINKS:self.assertIn(f'href="{url}"',nav[1])
