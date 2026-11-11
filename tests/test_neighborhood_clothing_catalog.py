import unittest
import zlib
import copy
from tools.scripts.neighborhood_clothing_catalog import add_shoe_store_layout
from tools.scripts.neighborhood_clothing_catalog import extend_native_socks, extend_native_accessories
from tools.scripts.neighborhood_clothing_catalog import extend_neighborhood_tops, extend_neighborhood_clothing, extend_native_sneakers, organize_sneaker_brands, bind_installed_category_images


class NeighborhoodClothingCatalogTests(unittest.TestCase):
    def test_accessory_groups_preserve_native_side_and_slot(self):
        for group, name, slot in (
                ('HEADBANDS', 'acc_headband_synthetic', 'HEAD'),
                ('ARM SLEEVES', 'acc_armsleeve_full_synthetic_left', 'ARM_LEFT'),
                ('ARM SLEEVES', 'acc_armsleeve_full_synthetic_right', 'ARM_RIGHT'),
                ('WRISTBANDS', 'acc_wristband_short_synthetic_left', 'WRIST_LEFT'),
                ('WRISTBANDS', 'acc_wristband_short_synthetic_right', 'WRIST_RIGHT'),
                ('LEG SLEEVES', 'acc_legsleeve_synthetic_left', 'LEG_LEFT'),
                ('LEG SLEEVES', 'acc_leglseeve_synthetic_right', 'LEG_RIGHT')):
            definitions = [{'cname': name, 'name_crc': zlib.crc32(name.encode()),
                            'slot_crc': zlib.crc32(slot.encode())}]
            products = [{'cname': name, 'item_id': 987, 'embedded_item_id': 987, 'flags': 0x4004}]
            result, layout = extend_native_accessories(self.items, self.layout, definitions,
                [name], products, group=group, logo_guid='store/image/accessories.png')
            self.assertEqual(layout['SWAGS'][0][0][0]['title'], group)
            self.assertEqual(result[-1]['cname'], name)
            event_product = [dict(products[0], flags=0x544004)]
            if group == 'LEG SLEEVES':
                extend_native_accessories(self.items, self.layout, definitions,
                    [name], event_product, group=group, logo_guid='store/image/accessories.png')
            else:
                with self.assertRaises(ValueError):
                    extend_native_accessories(self.items, self.layout, definitions,
                        [name], event_product, group=group, logo_guid='store/image/accessories.png')
            with self.assertRaises(ValueError):
                extend_native_accessories(self.items, self.layout,
                    [dict(definitions[0], slot_crc=zlib.crc32(b'SOCKS'))], [name], products,
                    group=group, logo_guid='store/image/accessories.png')
        with self.assertRaises(ValueError):
            extend_native_accessories(self.items, self.layout, [], [], [],
                group='UNKNOWN', logo_guid='store/image/accessories.png')

    def test_socks_require_native_slot_product_and_ordinary_flags(self):
        name = 'acc_sock_synthetic_crew'
        definitions = [{'cname': name, 'name_crc': zlib.crc32(name.encode()),
                        'slot_crc': zlib.crc32(b'SOCKS')}]
        products = [{'cname': name, 'item_id': 567, 'embedded_item_id': 567, 'flags': 0x4004}]
        before = copy.deepcopy((self.items, self.layout))
        args = (self.items, self.layout, definitions, [name], products)
        result, layout = extend_native_socks(*args, logo_guid='store/image/socks.png')
        self.assertEqual((self.items, self.layout), before)
        self.assertEqual(result[-1]['item_id'], 567)
        self.assertEqual(result[-1]['price'], 0)
        self.assertEqual(layout['SWAGS'][0][0][0]['title'], 'SOCKS')
        self.assertNotIn(12345, result[-1]['tag_crcs'])
        for flags in (0x544004, 0x4003, None):
            with self.assertRaises(ValueError):
                extend_native_socks(*args[:-1], [dict(products[0], flags=flags)],
                                    logo_guid='store/image/socks.png')
        for slot in (b'TOP', b'SHOES'):
            with self.assertRaises(ValueError):
                extend_native_socks(self.items, self.layout,
                    [dict(definitions[0], slot_crc=zlib.crc32(slot))], [name], products,
                    logo_guid='store/image/socks.png')
        with self.assertRaises(ValueError):
            extend_native_socks(result, layout, definitions, [name], products,
                                logo_guid='store/image/socks.png')

    def test_shoe_directory_reuses_brands_without_changing_swags(self):
        source = {'version': 4, 'SWAGS': [[[dict(title=name, tag='STORE_CATEGORY:SHOES_'+name,
                     logo_guid='store/image/'+name) for name in ('NIKE','ADIDAS','JORDAN')]]]}
        before = copy.deepcopy(source)
        result = add_shoe_store_layout(source)
        self.assertEqual(source, before)
        self.assertEqual(result['SWAGS'], source['SWAGS'])
        self.assertEqual(result['FOOTLOCKER'], source['SWAGS'])
        self.assertEqual(result['version'], 5)
        with self.assertRaises(ValueError):
            add_shoe_store_layout(result)
        source['SWAGS'][0][0].pop()
        with self.assertRaises(ValueError):
            add_shoe_store_layout(source)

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

    def test_bottoms_use_bottom_template_and_preserve_slot_tags(self):
        old_category='STORE_CATEGORY:OLD_BOTTOMS'
        bottom={'item_id':2,'cname':'old_bottom','tag_crcs':[54321,zlib.crc32(old_category.encode())]}
        layout={'version':1,'SWAGS':self.layout['SWAGS']+[[[dict(self.layout['SWAGS'][0][0][0],
            tag=old_category,store_type='SWAG_PANTS_AND_SHORTS',title='BOTTOMS')]]]}
        definitions=self.definitions+[
            {'cname':name,'name_crc':zlib.crc32(name.encode()),'slot_crc':zlib.crc32(b'BOTTOMS')}
            for name in ('old_bottom','new_bottom')]
        products=[{'cname':'new_bottom','name_crc':zlib.crc32(b'new_bottom'),
                   'item_id':789,'embedded_item_id':789}]
        result,directory=extend_neighborhood_clothing(self.items+[bottom],layout,definitions,
            ['new_bottom'],products,slot='BOTTOMS',category='STORE_CATEGORY:SHORTS',title='SHORTS')
        self.assertIn(54321,result[-1]['tag_crcs'])
        self.assertNotIn(12345,result[-1]['tag_crcs'])
        self.assertNotIn(zlib.crc32(old_category.encode()),result[-1]['tag_crcs'])
        self.assertEqual(directory['SWAGS'][0][0][0]['store_type'],'SWAG_PANTS_AND_SHORTS')
        with self.assertRaises(ValueError):
            extend_neighborhood_clothing(self.items,layout,definitions,['new_bottom'],products,
                slot='SHOES',category='STORE_CATEGORY:SHOES',title='SHOES')
        with self.assertRaises(ValueError):
            extend_neighborhood_clothing(self.items,layout,definitions,['new_bottom'],products,
                slot='SOCKS',category='STORE_CATEGORY:SOCKS',title='SOCKS')

    def test_native_sneakers_preserve_colorway_ids_and_exclude_dress_shoes(self):
        fallback=[{'_item_id':987,'item_id':987,'_type':'STORE','price':50,'tag_crcs':[98765]}]
        product={'item_id':987,'embedded_item_id':987,'cname':'synthetic_shoe','flags':0x4a001}
        result,layout=extend_native_sneakers(self.items,self.layout,fallback,[product])
        self.assertEqual(result[-1]['item_id'],987)
        self.assertIn(98765,result[-1]['tag_crcs'])
        self.assertEqual(result[-1]['price'],0)
        self.assertEqual(layout['SWAGS'][0][0][0]['title'],'SNEAKERS')
        self.assertEqual(fallback[0]['price'],50)
        for products in ([dict(product,flags=0x4003)],[dict(product,embedded_item_id=988)],[product,product]):
            with self.assertRaises(ValueError):extend_native_sneakers(self.items,self.layout,fallback,products)

    def test_brand_sections_preserve_purchase_ids_and_require_complete_partition(self):
        tag='STORE_CATEGORY:SERVER_SNEAKERS'
        items=[{'item_id':i,'price':0,'tag_crcs':[123,zlib.crc32(tag.encode())]} for i in (10,20)]
        layout={'version':1,'SWAGS':[[[dict(self.layout['SWAGS'][0][0][0],tag=tag)]]]}
        result,directory=organize_sneaker_brands(items,layout,[('BRAND A',[10]),('BRAND B',[20])])
        self.assertEqual([x['item_id'] for x in result],[10,20])
        self.assertEqual([x['price'] for x in result],[0,0])
        self.assertIn(123,result[0]['tag_crcs'])
        self.assertEqual([x['title'] for x in directory['SWAGS'][0][0]],['BRAND A SNEAKERS','BRAND B SNEAKERS'])
        self.assertNotEqual(result[0]['tag_crcs'],result[1]['tag_crcs'])
        for groups in ([('BRAND A',[10])],[('BRAND A',[10,20]),('BRAND B',[20])],[('BRAND A',[99])]):
            with self.assertRaises(ValueError):organize_sneaker_brands(items,layout,groups)

    def test_category_art_requires_complete_installed_mapping(self):
        tag=self.layout['SWAGS'][0][0][0]['tag'];asset='store/thumbnails/synthetic.iff'
        result=bind_installed_category_images(self.layout,{tag:asset},{asset})
        self.assertEqual(result['SWAGS'][0][0][0]['logo_guid'],asset)
        self.assertEqual(result['version'],2)
        self.assertEqual(self.layout['version'],1)
        for mapping,assets in (({},set()),({tag:asset},set()),({tag:'store/image/missing'},{'store/image/missing'})):
            with self.assertRaises(ValueError):bind_installed_category_images(self.layout,mapping,assets)
