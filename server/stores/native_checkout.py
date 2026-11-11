"""Native permanent-clothing checkout and owned-item response adapters.

Single local account only. Native request builder: 1331D50 / 132D5A0.
No consumables, coupons, custom items or save-bound equipment are supported.
"""
import gzip
import json
import struct
import zlib

from server.stores.inventory import StoreInventory, MAX_CART_ITEMS
from server.stores.catalog import SAVE_ID, QUERY
from tools.scripts.response_fixture import _unwrap, inspect_response_fixture
from tools.scripts.profile_sync_fixture import result_records,qword

BLOB=0x3D366503
ITEM_TYPE=0x298EC8AA


def _inflate(data):
    decoder=zlib.decompressobj()
    try:raw=decoder.decompress(data,65537)
    except zlib.error as error:raise ValueError('invalid compressed clothing cart') from error
    if len(raw)>65536 or not decoder.eof or decoder.unconsumed_tail or decoder.unused_data:
        raise ValueError('invalid compressed clothing cart')
    return raw


class NativeClothingCheckout:
    def __init__(self,ledger,catalog_path,verified_career_id=None,*,verify_career=None,tattoo_checkout=False,wheels_checkout=False):
        if type(wheels_checkout) is not bool:raise ValueError('invalid wheels checkout mode')
        if type(tattoo_checkout) is not bool:raise ValueError('invalid tattoo checkout mode')
        if verify_career is not None and (not callable(verify_career) or verified_career_id is not None):
            raise ValueError('choose one store career authorization mode')
        if verify_career is None and (type(verified_career_id) is not int or not 0<verified_career_id<2**64):
            raise ValueError('verified store career required')
        from server.stores.catalog import NativeStoreCatalog
        catalog = catalog_path if isinstance(catalog_path,NativeStoreCatalog) else NativeStoreCatalog(catalog_path)
        self.prices={identity:price for identity,price in catalog.prices.items()
                     if (wheels_checkout or identity not in catalog.wheels_ids) and (tattoo_checkout or identity not in catalog.tattoo_ids)}
        self.tattoo_ids = catalog.tattoo_ids if tattoo_checkout else frozenset()
        self.wheels_ids = catalog.wheels_ids if wheels_checkout else frozenset()
        self.inventory=StoreInventory(ledger,{identity:(price,'unmapped') for identity,price in self.prices.items()})
        self.ledger=ledger;self.verified_career_id=verified_career_id
        self.verify_career=verify_career
        self.account='local-research-player'
        self.inventory_filter_shape=None

    def _authorize(self,raw,save,label):
        if save['kind']!='unsigned-qword':
            raise ValueError(label+' career mismatch')
        career_id=struct.unpack_from('>Q',raw,save['offset']+8)[0]
        if not 0<career_id<2**64:
            raise ValueError(label+' career mismatch')
        if self.verify_career is not None:
            # Trusted server callback must reject unknown or foreign careers.
            self.verify_career(career_id)
        elif career_id!=self.verified_career_id:
            raise ValueError(label+' career mismatch')

    def parse(self,request):
        if len(request)>65536:raise ValueError('clothing request exceeds bound')
        raw,_=_unwrap(request)
        if len(raw)>65536:raise ValueError('clothing request exceeds bound')
        report=inspect_response_fixture(raw)
        fields={int(record['field_id'],16):record for record in report['records']}
        if len(fields)!=2 or len(report['records'])!=2 or set(fields)!={SAVE_ID,BLOB}:
            raise ValueError('unexpected clothing checkout fields')
        save=fields[SAVE_ID];blob=fields[BLOB]
        self._authorize(raw,save,'clothing')
        if blob['kind']!='bytes' or blob['payload_bytes']>65536:
            raise ValueError('invalid clothing cart blob')
        start=blob['payload_offset'];expanded=_inflate(raw[start:start+blob['payload_bytes']])
        if expanded.endswith(b'\0'):expanded=expanded[:-1]
        try:cart=json.loads(expanded)
        except (ValueError,UnicodeError) as error:raise ValueError('invalid clothing cart JSON') from error
        if not isinstance(cart,list) or not 1<=len(cart)<=MAX_CART_ITEMS:raise ValueError('invalid clothing cart count')
        identities=[]
        seen=set()
        for item in cart:
            if not isinstance(item,dict) or set(item)!={'item_crc','item_type','savebound','count','expected_price'}:
                raise ValueError('unsupported clothing cart item')
            identity=item['item_crc']
            if type(identity) is not int or identity not in self.prices or identity in seen:
                raise ValueError('unknown or duplicate clothing item')
            if type(item['item_type']) is not int or item['item_type']!=ITEM_TYPE or item['savebound'] is not False:
                raise ValueError('unsupported clothing type')
            maximum = 99 if identity in self.tattoo_ids else 1
            if type(item['count']) is not int or not 1 <= item['count'] <= maximum:
                raise ValueError('invalid clothing quantity')
            if type(item['expected_price']) is not int or item['expected_price']!=self.prices[identity]:
                raise ValueError('clothing price mismatch')
            seen.add(identity)
            identities.extend([identity] * item['count'])
            if len(identities) > MAX_CART_ITEMS + 99:raise ValueError('invalid clothing quantity')
        if sum(identity in self.tattoo_ids for identity in identities) > 99:
            raise ValueError('invalid clothing quantity')
        return identities

    def purchase(self,request):
        identities=self.parse(request)
        receipt=self.inventory.purchase(account=self.account,item_ids=sorted(set(identities)))
        records=result_records()+qword(0x93B1E1E4,receipt['balance_vc'])
        # One permanent copy per item/account. The server assigns the native
        # instance ID deterministically from its reviewed item ID, stable on retry.
        copies={}
        for identity in sorted(identities):
            ordinal=copies.get(identity,0)
            copies[identity]=ordinal+1
            records+=struct.pack('>IIII',0xFD76CFBD,0x1423ADD2,identity,0)
            records+=qword(0x8F1FA615,identity | (ordinal << 32))
        return gzip.compress(records+bytes(16),mtime=0)

    def owned_response(self,request):
        if len(request)>65536:raise ValueError('inventory request exceeds bound')
        raw,_=_unwrap(request)
        report=inspect_response_fixture(raw,allow_unterminated_wide=True)
        if len(raw)>65536 or len(report['records']) not in (2,3):raise ValueError('invalid inventory request')
        fields={int(record['field_id'],16):record for record in report['records']}
        if len(fields)!=len(report['records']) or set(fields) not in ({SAVE_ID,QUERY},{SAVE_ID,QUERY,0x35E1174C}):
            raise ValueError('invalid inventory request fields')
        # The wardrobe adds a native check-inventory flag. It never authorizes
        # grants: this endpoint only reads durable ownership for the bound save.
        if 0x35E1174C in fields:
            flag=fields[0x35E1174C]
            if flag['kind']!='boolean-dword' or struct.unpack_from('>I',raw,flag['offset']+8)[0] not in (0,1):
                raise ValueError('invalid inventory check flag')
        save,query=fields[SAVE_ID],fields[QUERY]
        self._authorize(raw,save,'inventory')
        if query['kind']!='wide-string' or query['payload_bytes']<2:raise ValueError('invalid inventory filter')
        start=query['payload_offset']
        try:page=raw[start:start+query['payload_bytes']-2].decode('utf-16be')
        except UnicodeError as error:raise ValueError('invalid inventory filter') from error
        # Only fixed vocabulary and structural facts are exposed, never the
        # request string, save identity or other player data.
        self.inventory_filter_shape={
            'characters':len(page),
            'leading_nul':page.startswith('\0'),'trailing_nul':page.endswith('\0'),
            'tokens':[token for token in ('PAGE:','TYPE:','STORE','CLOSET','NBA','PARK','PROAM','CLOTHING','LOOK_CATEGORY:','CUTSCENE') if token in page],
            'ascii_only':page.isascii(),
            'checksum':f'{zlib.crc32(page.encode("utf-16be")):08x}',
        }
        if page not in {'TYPE:STORE','PAGE:CLOSET_PARK_CLOTHING',
                        'PAGE:CLOSET_NBA_CLOTHING','PAGE:CLOSET_PROAM_CLOTHING',
                        'LOOK_CATEGORY:CUTSCENE','CATEGORY:FIREWORK','PAGE:MYPLAYER_EQUIPMENT'}:
            raise ValueError('unsupported inventory filter')
        # FIREWORK is a separate native category query observed on tattoo entry.
        # No fireworks are offered by this catalog; never return tattoos there.
        items=[{'item_id':identity,'instance_id':identity} for identity in self.inventory.owned(account=self.account)
               if identity in self.prices and page != 'CATEGORY:FIREWORK'
               and (identity in self.wheels_ids if page == 'PAGE:MYPLAYER_EQUIPMENT'
                    else page == 'TYPE:STORE' or identity not in self.wheels_ids)]
        expanded=json.dumps(items,separators=(',',':')).encode()+b'\0'
        blob=zlib.compress(expanded)
        records=result_records()+qword(0x5AB6FDF4,len(expanded))
        records+=struct.pack('>IIII',0x603BD442,0x36182E83,0,len(blob))
        return gzip.compress(records+bytes(16)+blob,mtime=0)
