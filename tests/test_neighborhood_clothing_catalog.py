import unittest
import zlib
from tools.scripts.neighborhood_clothing_catalog import extend_neighborhood_tops


class NeighborhoodClothingCatalogTests(unittest.TestCase):
    def setUp(self):
        self.items=[{'item_id':1,'cname':'old','tag_crcs':[12345,zlib.crc32(b'STORE_CATEGORY:OLD')]}]
        self.layout={'version':1,'SWAGS':[[[{'title':'old','tag':'STORE_CATEGORY:OLD',
                       'store_type':'SWAG_PREMIUM_SHIRTS','description':'','cell_size':'TWO_BY_ONE',
                       'flag':'NONE','logo_guid':'store/image/synthetic'}]]]}
        self.definitions=[{'cname':'synthetic_top','name_crc':zlib.crc32(b'synthetic_top'),'slot_crc':zlib.crc32(b'TOP')},
                          {'cname':'old','name_crc':zlib.crc32(b'old'),'slot_crc':zlib.crc32(b'TOP')}]
        self.products=[{'cname':'synthetic_top','name_crc':zlib.crc32(b'synthetic_top'),'item_id':123,'embedded_item_id':123}]

    def test_native_product_id_street_binding_and_originals_preserved(self):
        result,layout=extend_neighborhood_tops(self.items,self.layout,self.definitions,['synthetic_top'],self.products)
        self.assertEqual(result[0],self.items[0]);self.assertEqual(len(self.items),1)
        self.assertEqual(result[1]['price'],0)
        self.assertEqual(result[1]['item_id'],123)
        self.assertIn(zlib.crc32(b'LOOK_CATEGORY:STREET'),result[1]['tag_crcs'])
        self.assertIn(12345,result[1]['tag_crcs'])
        self.assertNotIn(zlib.crc32(b'STORE_CATEGORY:OLD'),result[1]['tag_crcs'])
        self.assertEqual(layout['version'],2);self.assertEqual(len(layout['SWAGS']),2)
        self.assertEqual(extend_neighborhood_tops(self.items,self.layout,self.definitions,['synthetic_top'],self.products),(result,layout))

    def test_unverified_wrong_slot_and_duplicate_definitions_rejected(self):
        for definitions,names in ((self.definitions,['unknown']),
                                 ([dict(self.definitions[0],slot_crc=1)],['synthetic_top']),
                                 ([dict(self.definitions[0],name_crc=1)],['synthetic_top']),
                                 (self.definitions,['synthetic_top','synthetic_top'])):
            with self.assertRaises(ValueError):extend_neighborhood_tops(self.items,self.layout,definitions,names,self.products)

    def test_missing_ambiguous_or_mismatched_native_product_rejected(self):
        for products in ([],self.products*2,[dict(self.products[0],embedded_item_id=456)],
                         [dict(self.products[0],name_crc=1)]):
            with self.assertRaises(ValueError):
                extend_neighborhood_tops(self.items,self.layout,self.definitions,['synthetic_top'],products)

    def test_separate_groups_keep_items_in_their_own_category(self):
        first,layout=extend_neighborhood_tops(self.items,self.layout,self.definitions,
            ['synthetic_top'],self.products,category='STORE_CATEGORY:HOODIES',title='HOODIES')
        name='another_top'
        definitions=self.definitions+[{'cname':name,'name_crc':zlib.crc32(name.encode()),'slot_crc':zlib.crc32(b'TOP')}]
        products=self.products+[{'cname':name,'name_crc':zlib.crc32(name.encode()),'item_id':456,'embedded_item_id':456}]
        second,directory=extend_neighborhood_tops(first,layout,definitions,[name],products,
            category='STORE_CATEGORY:TEES',title='T-SHIRTS')
        self.assertEqual(second[:2],first)
        self.assertIn(zlib.crc32(b'STORE_CATEGORY:TEES'),second[-1]['tag_crcs'])
        self.assertNotIn(zlib.crc32(b'STORE_CATEGORY:HOODIES'),second[-1]['tag_crcs'])
        self.assertEqual(directory['SWAGS'][0][0][0]['title'],'T-SHIRTS')
        self.assertEqual(len(directory['SWAGS']),3)
        with self.assertRaises(ValueError):
            extend_neighborhood_tops(first,layout,definitions,[name],products,
                category='STORE_CATEGORY:HOODIES',title='HOODIES')

    def test_invalid_group_metadata_rejected(self):
        for category,title in [('unscoped','TOPS'),('STORE_CATEGORY:','TOPS'),
                               ('STORE_CATEGORY:TOPS',''),('STORE_CATEGORY:TOPS','x'*64)]:
            with self.assertRaises(ValueError):
                extend_neighborhood_tops(self.items,self.layout,self.definitions,
                    ['synthetic_top'],self.products,category=category,title=title)
