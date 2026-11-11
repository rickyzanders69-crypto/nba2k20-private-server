import copy
import unittest
import zlib
from tools.scripts.nba_store_catalog import extend_nba_store_apparel

class NBAApparelTests(unittest.TestCase):
    def data(self):
        groups={'CLASSIC JERSEYS':'jersey_test','TEAM SHIRTS':'tshirt_ls_team_slogan_test','TEAM BEANIES':'hat_beanie_express_test'}
        products=[];definitions=[]
        for identity,(title,name) in enumerate(groups.items(),1):
            products.append(dict(cname=name,item_id=identity,embedded_item_id=identity,flags=0x404004 if identity==1 else 0x4004,thumbnail='store/thumbnails/test.iff'))
            definitions.append(dict(cname=name,name_crc=zlib.crc32(name.encode()),slot_crc=zlib.crc32(b'HEAD' if identity==3 else b'TOP')))
        return [],{'version':1,'NBASTORE':[]},definitions,products,{k:[v] for k,v in groups.items()},{k:'store/image/test.png' for k in groups}

    def test_categories_ids_and_preservation(self):
        args=self.data();before=copy.deepcopy(args)
        catalog,layout=extend_nba_store_apparel(*args)
        self.assertEqual(args,before)
        self.assertEqual(len(catalog),3);self.assertEqual(len(layout['NBASTORE']),3)
        self.assertEqual([x['item_id'] for x in catalog],[1,2,3])
        for x in catalog:self.assertIn(zlib.crc32(b'PAGE:TKWORLD_NBA_STORE'),x['tag_crcs'])

    def test_unverified_products_rejected(self):
        for key,value in (('embedded_item_id',99),('flags',0),('thumbnail','../bad')):
            args=self.data();args[3][0][key]=value
            with self.assertRaises(ValueError):extend_nba_store_apparel(*args)
        args=self.data();args[2][2]['slot_crc']=zlib.crc32(b'TOP')
        with self.assertRaises(ValueError):extend_nba_store_apparel(*args)
