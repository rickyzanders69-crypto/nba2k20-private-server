"""Build browsing-only tattoo prices from verified installed product metadata."""
import copy
from pathlib import PurePosixPath
import re
import zlib
from server.stores.catalog import TATTOOS_PAGE,valid_layout_image


def extend_tattoo_catalog(catalog,products):
    if not isinstance(products,list) or not 1<=len(products)<=1000:
        raise ValueError('bounded tattoo records required')
    result=copy.deepcopy(catalog);seen={x['item_id'] for x in result}
    for product in products:
        identity=product.get('item_id');thumbnail=product.get('thumbnail')
        if (type(identity) is not int or not 0<identity<=0xffffffff or identity in seen or
                product.get('embedded_item_id')!=identity or product.get('flags')!=0x10000 or
                not valid_layout_image(thumbnail)):
            raise ValueError('unverified installed tattoo')
        name=PurePosixPath(thumbnail).stem
        if not re.fullmatch(r'[A-Z0-9_]+',name) or zlib.crc32(name.encode())!=identity:
            raise ValueError('tattoo asset identity mismatch')
        price=product.get('price')
        if type(price) is not int or not 0<=price<=1000000:
            raise ValueError('verified tattoo price required')
        seen.add(identity)
        result.append(dict(_item_id=identity,item_id=identity,_type='STORE',price=price,cname=name,
                           tag_crcs=[zlib.crc32(t.encode()) for t in ('TYPE:STORE',TATTOOS_PAGE,'STORE_CATEGORY:SERVER_TATTOO_DESIGNS')]))
    return result
