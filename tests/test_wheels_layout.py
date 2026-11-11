import unittest
from server.stores.catalog import validate_wheels_layout


def category(children=None):
    value = dict(cell_size='ONE_BY_ONE', cell_type='TAG', store_type='WHEELZ',
                 description='', title='Skateboard', flag='NONE',
                 tag='STORE_CATEGORY:SKATEBOARD_BODY', logo_guid='iconstore_skateboard_01')
    if children is not None:
        value['children'] = children
    return value


class WheelsLayoutTests(unittest.TestCase):
    def test_native_nested_parts(self):
        validate_wheels_layout([[[category([category([category()])])]]])

    def test_missing_active_category_rejected(self):
        for pages in ([], [[]], [[[]]], [[[category([])]]]):
            with self.subTest(pages=pages), self.assertRaises(ValueError):
                validate_wheels_layout(pages)

    def test_wrong_type_and_excessive_nesting_rejected(self):
        wrong = category()
        wrong['store_type'] = 'TATTOOS'
        for value in (wrong, category([category([category([category()])])])):
            with self.assertRaises(ValueError):
                validate_wheels_layout([[[value]]])
